"""Helpers para correlation-id compartilhado entre apps e servicos."""

from __future__ import annotations

from uuid import uuid4

CORRELATION_ID_HEADER = "X-Correlation-ID"


def generate_correlation_id() -> str:
    """Gera um correlation-id novo para requisicoes sem identificador."""

    return str(uuid4())


def get_or_create_correlation_id(correlation_id: str | None) -> str:
    """Normaliza um correlation-id recebido ou gera um novo quando ausente."""

    normalized = (correlation_id or "").strip()
    if normalized:
        return normalized
    return generate_correlation_id()
