"""Helpers para correlation-id compartilhado entre apps e servicos."""

from __future__ import annotations

import re
from uuid import uuid4

CORRELATION_ID_HEADER = "X-Correlation-ID"
# As mesmas regras que o org-api, o users-api e o files-api ja aplicavam por conta propria.
CORRELATION_ID_MAX_LENGTH = 128
_CORRELATION_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]+$")


def generate_correlation_id() -> str:
    """Gera um correlation-id novo para requisicoes sem identificador."""

    return str(uuid4())


def get_or_create_correlation_id(correlation_id: str | None) -> str:
    """Usa o correlation-id recebido quando valido; senao, gera um novo.

    O valor vem do cliente e vai para os logs, para a auditoria e para os outros
    servicos. Fora do tamanho ou do formato aceitos, e descartado e substituido, para
    que um cliente nao infle os registros nem injete caracteres neles.
    """

    normalized = (correlation_id or "").strip()
    if (
        normalized
        and len(normalized) <= CORRELATION_ID_MAX_LENGTH
        and _CORRELATION_ID_PATTERN.fullmatch(normalized)
    ):
        return normalized
    return generate_correlation_id()
