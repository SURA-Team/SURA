"""Log tecnico das falhas de entrega do push (D8 e D15).

So identificadores e codigos: plataforma, status, motivo do fornecedor e o resumo do
token (os 12 primeiros caracteres do SHA-256). Nunca o token completo, o titulo nem o
texto do push.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from sura_common.logging import build_log_record

LOGGER_NAME = "notifications_api.push"
SERVICE_NAME = "notifications-api"


class DeliveryLog:
    def __init__(self, env: str, logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or logging.getLogger(LOGGER_NAME)

    def warning(self, message: str, **fields: Any) -> None:
        record = build_log_record(
            level="WARNING", service=SERVICE_NAME, env=self._env, message=message, **fields
        )
        self._logger.warning(json.dumps(record, ensure_ascii=False, default=str))
