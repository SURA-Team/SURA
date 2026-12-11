"""Log tecnico do envio, uma linha JSON por evento na saida padrao (SPEC-001).

O registro traz o identificador do arquivo, a finalidade, o tipo e a correlacao da
requisicao (principio V da constituicao). Nunca traz o nome do arquivo, o conteudo nem
a chave do objeto.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from sura_common.logging import build_log_record

from files_api.application.quarantine import VerificationOutcome, VerificationReport
from files_api.domain.file import FileRecord
from files_api.infrastructure.json_logging import json_stdout_logger

LOGGER_NAME = "files_api.uploads"
SERVICE_NAME = "files-api"


class StructuredUploadEventLog:
    def __init__(self, env: str, logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(LOGGER_NAME)

    def upload_completed(self, record: FileRecord, correlation_id: str) -> None:
        self._log(
            "INFO",
            "Envio do arquivo confirmado",
            "file_upload_completed",
            correlation_id,
            fileId=record.file_id,
            purpose=record.purpose.value,
            contentType=record.content_type.value,
            sizeBytes=record.size_bytes,
        )

    def verification_failed(self, file_id: str, error_type: str, correlation_id: str) -> None:
        self._log(
            "WARNING",
            "Falha na verificacao imediata; fica para a rotina de contingencia",
            "file_verification_failed",
            correlation_id,
            fileId=file_id,
            errorType=error_type,
        )

    def verification_finished(self, report: VerificationReport, correlation_id: str) -> None:
        # Recusa e varredura indisponivel sao avisos; o resto e o caminho normal.
        warning = report.outcome in {
            VerificationOutcome.REJECTED,
            VerificationOutcome.SCANNER_UNAVAILABLE,
        }
        self._log(
            "WARNING" if warning else "INFO",
            "Verificacao imediata concluida",
            "file_verification_finished",
            correlation_id,
            fileId=report.file_id,
            outcome=report.outcome.value,
            reason=report.reason.value if report.reason else None,
            released=report.released,
        )

    def verification_skipped(self, file_id: str, reason: str, correlation_id: str) -> None:
        self._log(
            "INFO",
            "Verificacao imediata nao rodou; fica para a rotina de contingencia",
            "file_verification_skipped",
            correlation_id,
            fileId=file_id,
            reason=reason,
        )

    def _log(
        self,
        level: str,
        message: str,
        event_type: str,
        correlation_id: str,
        **context: Any,
    ) -> None:
        record = build_log_record(
            level=level,
            service=SERVICE_NAME,
            env=self._env,
            message=message,
            eventType=event_type,
            correlationId=correlation_id,
            **context,
        )
        self._logger.log(logging.getLevelName(level), json.dumps(record, ensure_ascii=False))
