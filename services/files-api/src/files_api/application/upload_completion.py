"""Confirmacao do fim do envio (`completeFileUpload`) e verificacao imediata (SPEC-001).

O cliente cria o registro, envia o binario pela URL assinada e confirma por esta
operacao. O servico confere que o conteudo chegou ao bucket de quarentena, responde na
hora e roda a verificacao do ADR-023 e do ADR-053 depois da resposta, no mesmo processo
(pesquisa da SPEC-001, R1). A rotina `files_api.jobs.verify_quarantine` continua como
contingencia para o envio nao confirmado; o prazo de 15 minutos e o *fail closed* nao
mudam.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Protocol

from files_api.application.errors import (
    FileContentNotReceivedError,
    PermissionDeniedError,
    StoredFileNotFoundError,
)
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.object_storage import ObjectStorage
from files_api.application.quarantine import VerificationReport
from files_api.domain.file import FileRecord, FileStatus
from files_api.domain.permissions import (
    FILES_CHAT_ATTACHMENTS_CREATE,
    FILES_CREATE,
    Principal,
    create_permission_for,
)


class UploadEventLog(Protocol):
    """Log tecnico do envio: identificador, finalidade e tipo, nunca o nome do arquivo."""

    def upload_completed(self, record: FileRecord, correlation_id: str) -> None: ...

    def verification_failed(self, file_id: str, error_type: str, correlation_id: str) -> None: ...

    def verification_finished(self, report: VerificationReport, correlation_id: str) -> None: ...

    def verification_skipped(self, file_id: str, reason: str, correlation_id: str) -> None: ...


class Verifier(Protocol):
    def verify(self, file_id: str) -> VerificationReport: ...


@dataclass(frozen=True, slots=True)
class UploadCompletionResult:
    """Arquivo na situacao atual e se a verificacao ainda precisa ser iniciada."""

    record: FileRecord
    verification_needed: bool


def check_uploader(principal: Principal, record: FileRecord) -> None:
    """So quem criou o registro, com a permissao de `createFile` para a finalidade.

    Vale para `completeFileUpload` e `renewFileUploadUrl` (contrato de Arquivos,
    `UploadForbidden`; ADR-054, item 4).
    """

    required = create_permission_for(record.purpose)
    if not principal.has_unrestricted(required) or not record.sent_by(principal.user_id):
        raise PermissionDeniedError(required)


class UploadCompletion:
    """Confere o conteudo recebido e decide se a verificacao precisa comecar."""

    def __init__(
        self,
        repository: FileRepository,
        quarantine: ObjectStorage,
        events: UploadEventLog,
    ) -> None:
        self._repository = repository
        self._quarantine = quarantine
        self._events = events

    def complete(
        self,
        principal: Principal,
        file_id: str,
        correlation_id: str,
    ) -> UploadCompletionResult:
        """Confirma o envio; repetir a chamada devolve a situacao atual (idempotente).

        Levanta `StoredFileNotFoundError` (404) se o registro nao existe,
        `PermissionDeniedError` (403) para quem nao criou o registro ou nao tem a
        permissao da finalidade e `FileContentNotReceivedError` (409) se o conteudo
        ainda nao esta no bucket de quarentena.
        """

        # Sem nenhuma permissao de envio, a recusa vem antes da busca: a resposta nao
        # revela se o arquivo existe (como em `getFile`).
        if not (
            principal.has_unrestricted(FILES_CREATE)
            or principal.has_unrestricted(FILES_CHAT_ATTACHMENTS_CREATE)
        ):
            raise PermissionDeniedError(FILES_CREATE)

        record = self._repository.get_by_id(file_id)
        if record is None:
            raise StoredFileNotFoundError
        check_uploader(principal, record)

        # Verificacao ja pedida ou concluida, ou arquivo removido: so a situacao atual.
        if record.status is FileStatus.REMOVED or not record.awaiting_verification:
            return UploadCompletionResult(record=record, verification_needed=False)

        if not self._quarantine.exists(record.storage_key):
            raise FileContentNotReceivedError

        self._events.upload_completed(record, correlation_id)
        return UploadCompletionResult(record=record, verification_needed=True)


class ImmediateVerification:
    """Roda a verificacao depois da resposta de `completeFileUpload` (R1).

    Uma falha aqui nao muda o arquivo: ele continua em quarentena sem varredura
    pedida, e a rotina de contingencia o verifica na execucao seguinte.

    Confirmar de novo enquanto a verificacao do arquivo ainda roda neste processo nao
    agenda outra (`reserve`): cada uma le ate 25 MB e valida por ate 5 s. Entre
    processos, a verificacao em si ja e segura, porque so uma grava o conteudo
    verificado (`QuarantineVerification.verify`).
    """

    def __init__(self, verification: Verifier, events: UploadEventLog) -> None:
        self._verification = verification
        self._events = events
        self._lock = threading.Lock()
        self._in_flight: set[str] = set()

    def reserve(self, file_id: str) -> bool:
        """Reserva a verificacao do arquivo; falso se ja ha uma agendada ou rodando."""

        with self._lock:
            if file_id in self._in_flight:
                return False
            self._in_flight.add(file_id)
            return True

    def run(self, file_id: str, correlation_id: str) -> None:
        try:
            report = self._verification.verify(file_id)
        except FileContentNotReceivedError:
            # O conteudo sumiu, ou a copia na publicacao falhou: fica para a rotina.
            self._events.verification_skipped(file_id, "content_not_received", correlation_id)
        except StoredFileNotFoundError:
            # O arquivo foi removido entre a resposta e a tarefa.
            self._events.verification_skipped(file_id, "file_not_found", correlation_id)
        except Exception as exc:  # noqa: BLE001
            self._events.verification_failed(file_id, type(exc).__name__, correlation_id)
        else:
            # O motivo da recusa fica so no log tecnico; o cliente ve `removed` (FR-012).
            self._events.verification_finished(report, correlation_id)
        finally:
            with self._lock:
                self._in_flight.discard(file_id)

