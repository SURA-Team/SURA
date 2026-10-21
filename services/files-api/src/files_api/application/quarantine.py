"""Quarentena e verificacao de conteudo dos arquivos (ADR-023, TASK-ARQ-002).

Etapas, na ordem do ADR-023:

1. conteudo real, pelos bytes, sem confiar na extensao nem no `Content-Type`;
2. tamanho (ADR-015) e dimensoes da imagem (contrato de Arquivos);
3. reprocessamento para JPEG, descartando metadados e carga util embutida;
4. varredura antimalware assincrona do arquivo resultante, pela interface;
5. liberacao, so com aprovacao explicita.

O modo e fail closed: sem resultado em 15 minutos, varredura indisponivel ou sem
implementacao configurada, o arquivo nunca e liberado e acaba removido.

PENDENTE (TASK-ARQ-002): o gatilho que inicia `verify` quando o envio termina. O
binario vai direto ao armazenamento (ADR-015), e nenhum documento aprovado define como
o servico fica sabendo. Ate essa decisao, a rotina `files_api.jobs.verify_quarantine`
procura os envios concluidos a cada execucao.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from files_api.application.errors import (
    FileContentNotReceivedError,
    ImageNotConvertibleError,
    StoredFileNotFoundError,
)
from files_api.application.file_contents import FileContents, reprocessed_key
from files_api.application.file_service import utc_now
from files_api.application.ports.content_inspector import ContentInspector
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.image_converter import ImageConverter
from files_api.application.ports.malware_scanner import (
    MalwareScanner,
    ScannerUnavailableError,
    ScanRequest,
    ScanResult,
    ScanVerdict,
)
from files_api.application.ports.security_event_log import SecurityEventLog
from files_api.domain.file import (
    MAX_IMAGE_DIMENSION_PX,
    MAX_SIZE_BYTES,
    SCAN_RESULT_TIMEOUT,
    FileRecord,
    FileStatus,
    RejectionReason,
)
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
        inspector: ContentInspector,
        converter: ImageConverter,
        scanner: MalwareScanner,
        security_events: SecurityEventLog,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._repository = repository
        self._contents = contents
        self._inspector = inspector
        self._converter = converter
        self._scanner = scanner
        self._security_events = security_events
        self._clock = clock

    def verify(self, file_id: str) -> VerificationReport:
        """Valida, reprocessa e pede a varredura do envio concluido.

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

        reason = self._validate(record, upload)
        reprocessed: bytes | None = None
        if reason is None:
            try:
                reprocessed = self._converter.to_jpeg(upload)
            except ImageNotConvertibleError:
                reason = RejectionReason.NOT_CONVERTIBLE

        if reprocessed is None:
            return self._reject_invalid(file_id, reason or RejectionReason.NOT_CONVERTIBLE)

        # O reprocessado vai para uma chave que a URL de escrita nao alcanca: um novo
        # envio com a mesma URL nao troca o que sera varrido e servido.
        self._contents.write_reprocessed(record.storage_key, reprocessed)

        now = self._clock()
        sent = self._repository.transition(
            file_id,
            lambda current: (
                current.reprocessed_and_sent_to_scan(len(reprocessed), now)
                if current.awaiting_verification
                else None
            ),
        )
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
                self._contents.publish(current.storage_key)
                return current.released(now)
            else:
                removal.append(RejectionReason.MALWARE_DETECTED)
            self._contents.discard_quarantine(current.storage_key)
            return current.removed(now)

        updated = self._repository.transition(result.file_id, decide)
        if updated is None:
            return None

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
                self._record_security_event(updated, RejectionReason.SCAN_TIMEOUT, now)
                expired.append(updated.file_id)

        return expired

    def _validate(self, record: FileRecord, upload: bytes) -> RejectionReason | None:
        if len(upload) > MAX_SIZE_BYTES:
            return RejectionReason.SIZE_EXCEEDED

        inspection = self._inspector.inspect(upload)
        if inspection.dimensions_exceeded:
            return RejectionReason.DIMENSIONS_EXCEEDED
        if inspection.content_type is not record.content_type:
            return RejectionReason.CONTENT_MISMATCH
        if max(inspection.width, inspection.height) > MAX_IMAGE_DIMENSION_PX:
            return RejectionReason.DIMENSIONS_EXCEEDED
        return None

    def _reject_invalid(self, file_id: str, reason: RejectionReason) -> VerificationReport:
        """Conteudo invalido: removido, sem evento de seguranca (ADR-023).

        PENDENTE no contrato de Arquivos: como o motivo chega ao consumidor, ja que a
        reprovacao e assincrona. Por ora ele fica no relatorio e no log tecnico.
        """

        now = self._clock()

        def decide(current: FileRecord) -> FileRecord | None:
            if not current.awaiting_verification:
                return None
            self._contents.discard_quarantine(current.storage_key)
            return current.removed(now)

        if self._repository.transition(file_id, decide) is None:
            return VerificationReport(file_id, VerificationOutcome.ALREADY_HANDLED)
        return VerificationReport(file_id, VerificationOutcome.REJECTED, reason=reason)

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
