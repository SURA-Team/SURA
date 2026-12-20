"""Log tecnico das operacoes de pasta, uma linha JSON por operacao (SPEC-002, T046).

Leva a operacao, os identificadores e a correlacao (principio V da constituicao). Nunca
leva nome de pessoa, nome da pasta nem o motivo da concessao ou da emergencia: esses vao
so para a auditoria.
"""

from __future__ import annotations

import json
import logging
import os

from sura_common.logging import build_log_record

from files_api.infrastructure.json_logging import json_stdout_logger

LOGGER_NAME = "files_api.folders"
SERVICE_NAME = "files-api"


def log_folder_operation(
    operation: str,
    correlation_id: str | None,
    *,
    folder_id: str | None = None,
    file_id: str | None = None,
    grant_id: str | None = None,
    logger: logging.Logger | None = None,
) -> dict:
    fields = {
        key: value
        for key, value in (
            ("folderId", folder_id),
            ("fileId", file_id),
            ("grantId", grant_id),
        )
        if value is not None
    }
    record = build_log_record(
        level="INFO",
        service=SERVICE_NAME,
        env=os.environ.get("SURA_ENV", "local"),
        message="Operacao de pasta concluida",
        eventType="folder_operation",
        operation=operation,
        correlationId=correlation_id,
        **fields,
    )
    (logger or json_stdout_logger(LOGGER_NAME)).info(json.dumps(record, ensure_ascii=False))
    return record
