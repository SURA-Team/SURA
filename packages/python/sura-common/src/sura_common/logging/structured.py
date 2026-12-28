"""Helpers para montar logs estruturados em dicionarios."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any


def build_log_record(
    *,
    level: str,
    service: str,
    env: str,
    message: str,
    **context: Any,
) -> dict[str, Any]:
    """Cria um registro de log JSON-serializavel com campos padronizados."""

    record: dict[str, Any] = {
        "timestamp": datetime.now(UTC).isoformat(),
        "level": level.upper(),
        "service": service,
        "env": env,
        "message": message,
    }
    record.update({key: value for key, value in context.items() if value is not None})
    return record
