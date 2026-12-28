"""Quarentena e verificacao de conteudo dos arquivos (ADR-023, ADR-053, TASK-ARQ-002).

Etapas, na ordem do ADR-023:

1. tamanho, pelo limite da familia do tipo (ADR-015 e ADR-053);
2. validacao propria da familia, pelos bytes, sem confiar na extensao nem no
   `Content-Type` (porta `ContentValidator`): a imagem e inspecionada e reprocessada
   para JPEG; o documento e o audio sao conferidos e copiados sem reescrita (ADR-053,
   itens 3 e 4);
3. varredura antimalware assincrona do conteudo verificado, pela interface;
4. liberacao, so com aprovacao explicita.

O modo e fail closed: sem resultado em 15 minutos, varredura indisponivel ou sem
implementacao configurada, o arquivo nunca e liberado e acaba removido.

Quem inicia `verify`: a confirmacao do envio (`completeFileUpload`), logo depois da
resposta (SPEC-001, R1). A rotina `files_api.jobs.verify_quarantine` e a rotina de
contingencia: pega o envio que nao foi confirmado e aplica o prazo da varredura.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from files_api.application.errors import (
    FileContentNotReceivedError,
    StoredFileNotFoundError,
)
from files_api.application.file_contents import FileContents, reprocessed_key
from files_api.application.file_notifications import event_keys_for
from files_api.application.file_service import utc_now
from files_api.application.ports.content_validator import (
    ContentRejectedError,
    ContentValidator,
)
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.malware_scanner import (
    MalwareScanner,
    ScannerUnavailableError,
    ScanRequest,
    ScanResult,
    ScanVerdict,
)
from files_api.application.ports.notification_outbox import (
    ImmediateNotificationPublishing,
)
from files_api.application.ports.security_event_log import SecurityEventLog
from files_api.domain.file import (
    SCAN_RESULT_TIMEOUT,
    ContentFamily,
    FileRecord,
    FileStatus,
    RejectionReason,
)
from files_api.domain.upload_policy import FAMILY_MAX_SIZE_BYTES

# Motivo da recusa quando a familia nao tem validacao configurada, ou quando o validador
# falha de um jeito inesperado: nada e liberado sem a validacao propria (ADR-053, item 3).
_INVALID_CONTENT_REASON: dict[ContentFamily, RejectionReason] = {
    ContentFamily.IMAGE: RejectionReason.NOT_CONVERTIBLE,
    ContentFamily.DOCUMENT: RejectionReason.DOCUMENT_NOT_ALLOWED,
    ContentFamily.AUDIO: RejectionReason.AUDIO_NOT_ALLOWED,
}
from files_api.domain.security_event import FileSecurityEvent


class VerificationOutcome(str, Enum):
    SCAN_REQUESTED = "scan_requested"
    SCANNER_UNAVAILABLE = "scanner_unavailable"
    REJECTED = "rejected"
    ALREADY_HANDLED = "already_handled"


@dataclass(frozen=True, slots=True)
class VerificationReport:
    """Resultado de `verify`. `released` indica liberacao ja na mesma chamada."""

    file_id: str
    outcome: VerificationOutcome
    reason: RejectionReason | None = None
    released: bool = False


class QuarantineVerification:
    """Verifica o arquivo em quarentena e decide entre liberar e remover."""

    def __init__(
        self,
        repository: FileRepository,
        contents: FileContents,
        validators: Mapping[ContentFamily, ContentValidator],
        scanner: MalwareScanner,
        security_events: SecurityEventLog,
        clock: Callable[[], datetime] = utc_now,
        notifications: ImmediateNotificationPublishing | None = None,
    ) -> None:
        self._repository = repository
        # Publica o aviso logo depois de cada mudanca confirmada, sem esperar o fim da
        # passagem da rotina (SPEC-040, SC-002). O pedido ja foi gravado em `transition`.
        self._notifications = notifications
        self._contents = contents
        self._validators = validators
        self._scanner = scanner
        self._security_events = security_events
        self._clock = clock

    def verify(self, file_id: str) -> VerificationReport:
        """Valida pela familia do tipo e pede a varredura do envio concluido.

        Levanta `FileContentNotReceivedError` se o envio ainda nao chegou, e
        `StoredFileNotFoundError` se o arquivo nao existe ou ja foi removido. Repetir a
        chamada para um arquivo ja verificado nao faz nada.
        """

        record = self._repository.get_by_id(file_id)
        if record is None or record.status is FileStatus.REMOVED:
            raise StoredFileNotFoundError
        if not record.awaiting_verification:
            return VerificationReport(file_id, VerificationOutcome.ALREADY_HANDLED)

        upload = self._contents.read_upload(record.storage_key)
        if upload is None:
            raise FileContentNotReceivedError

        family = record.content_type.family
        if len(upload) > FAMILY_MAX_SIZE_BYTES[family]:
            return self._reject_invalid(file_id, RejectionReason.SIZE_EXCEEDED)

        validator = self._validators.get(family)
        if validator is None:
            return self._reject_invalid(file_id, _INVALID_CONTENT_REASON[family])
        try:
            verified = validator.validate(record.content_type, upload)
        except ContentRejectedError as exc:
            return self._reject_invalid(file_id, exc.reason)
        except Exception:  # noqa: BLE001
            # Um validador que falha sem decidir tambem recusa (fail closed). Sem isso, o
            # arquivo ficaria em quarentena sem o prazo do ADR-023 correr.
            return self._reject_invalid(file_id, _INVALID_CONTENT_REASON[family])

        now = self._clock()
        size = len(verified.content)

        def send_to_scan(current: FileRecord) -> FileRecord | None:
            if not current.awaiting_verification:
                return None
            # O conteudo verificado vai para uma chave que a URL de escrita nao alcanca, e
            # e gravado com o registro bloqueado: duas verificacoes do mesmo arquivo (a da
            # confirmacao e a da rotina, ou duas confirmacoes) podem ler envios diferentes,
            # mas so a que ganha a transicao grava. O que vai a varredura e o que e
            # publicado e o mesmo conteudo (SPEC-001, R1). Se a gravacao falhar, a
            # transicao nao acontece e o arquivo continua aguardando a verificacao.
            self._contents.write_verified(
                current.storage_key, verified.content, verified.content_type
            )
            if family is ContentFamily.IMAGE:
                return current.reprocessed_and_sent_to_scan(size, now)
            return current.verified_and_sent_to_scan(size, now)

        sent = self._repository.transition(file_id, send_to_scan)
        if sent is None:
            return VerificationReport(file_id, VerificationOutcome.ALREADY_HANDLED)

        # O pedido e registrado antes de chamar a varredura: o prazo de 15 minutos ja
        # corre, e uma varredura indisponivel termina em remocao (fail closed).
        try:
            self._scanner.request_scan(
                ScanRequest(file_id=file_id, storage_key=reprocessed_key(sent.storage_key)),
                self.apply_scan_result,
            )
        except ScannerUnavailableError:
            return VerificationReport(file_id, VerificationOutcome.SCANNER_UNAVAILABLE)

        current = self._repository.get_by_id(file_id)
        released = current is not None and current.status is FileStatus.RELEASED
        return VerificationReport(file_id, VerificationOutcome.SCAN_REQUESTED, released=released)

    def apply_scan_result(self, result: ScanResult) -> FileStatus | None:
        """Aplica o resultado da varredura; devolve a nova situacao, se mudou.

        So uma aprovacao explicita, dentro do prazo, libera o arquivo. Resultado para
        arquivo que nao aguarda varredura (ja liberado, removido ou desconhecido) e
        ignorado. Resultado depois de 15 minutos vale como ausencia de resultado.
        """

        now = self._clock()
        removal: list[RejectionReason] = []

        def decide(current: FileRecord) -> FileRecord | None:
            if not current.awaiting_scan_result:
                return None
            if current.scan_expired(now):
                removal.append(RejectionReason.SCAN_TIMEOUT)
            elif result.verdict is ScanVerdict.APPROVED:
                # Com o registro bloqueado: se a copia falhar, ele continua em
                # quarentena e nada e servido.
                self._contents.publish(current.storage_key, current.content_type)
                return current.released(now)
            else:
                removal.append(RejectionReason.MALWARE_DETECTED)
            self._contents.discard_quarantine(current.storage_key)
            return current.removed(now)

        updated = self._repository.transition(result.file_id, decide)
        if updated is None:
            return None
        self._publish_notifications(updated)

        if updated.status is FileStatus.RELEASED:
            # Depois de confirmada a liberacao, a quarentena nao precisa mais do
            # conteudo. Uma falha aqui so deixa uma copia nao servivel para tras.
            self._discard_quietly(updated.storage_key)
        else:
            self._record_security_event(updated, removal[0], now)
        return updated.status

    def expire_pending_scans(self) -> list[str]:
        """Remove os arquivos sem resultado da varredura em 15 minutos (ADR-023)."""

        now = self._clock()
        cutoff = now - SCAN_RESULT_TIMEOUT
        expired: list[str] = []

        for record in self._repository.list_scan_expired(cutoff):

            def decide(current: FileRecord) -> FileRecord | None:
                if not (current.awaiting_scan_result and current.scan_expired(now)):
                    return None
                self._contents.discard_quarantine(current.storage_key)
                return current.removed(now)

            updated = self._repository.transition(record.file_id, decide)
            if updated is not None:
                self._publish_notifications(updated)
                self._record_security_event(updated, RejectionReason.SCAN_TIMEOUT, now)
                expired.append(updated.file_id)

        return expired

    def _reject_invalid(self, file_id: str, reason: RejectionReason) -> VerificationReport:
        """Conteudo invalido: removido, sem evento de seguranca (ADR-023).

        O motivo fica so no relatorio e no log tecnico; o cliente ve so `removed`
        (SPEC-001, FR-012, e `DEC-065` q2).
        """

        now = self._clock()

        def decide(current: FileRecord) -> FileRecord | None:
            if not current.awaiting_verification:
                return None
            self._contents.discard_quarantine(current.storage_key)
            return current.removed(now)

        updated = self._repository.transition(file_id, decide)
        if updated is None:
            return VerificationReport(file_id, VerificationOutcome.ALREADY_HANDLED)
        self._publish_notifications(updated)
        return VerificationReport(file_id, VerificationOutcome.REJECTED, reason=reason)

    def _publish_notifications(self, record: FileRecord) -> None:
        if self._notifications is not None:
            self._notifications.publish_now(event_keys_for(record))

    def _record_security_event(
        self,
        record: FileRecord,
        reason: RejectionReason,
        now: datetime,
    ) -> None:
        self._security_events.record(
            FileSecurityEvent(
                file_id=record.file_id,
                user_id=record.uploaded_by_id,
                reason=reason,
                occurred_at=now,
            )
        )

    def _discard_quietly(self, storage_key: str) -> None:
        # A liberacao ja esta confirmada. Uma copia que sobrar na quarentena nao e
        # servida e sai pela politica de ciclo de vida do bucket de quarentena, ou na
        # remocao do arquivo, que limpa os dois buckets.
        with suppress(Exception):
            self._contents.discard_quarantine(storage_key)
