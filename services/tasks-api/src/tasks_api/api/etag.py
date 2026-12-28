"""ETag e If-Match do controle otimista de concorrencia (ADR-017).

O `ETag` e a versao inteira do recurso no formato `"v<versao>"`, como no exemplo do
contrato (`"v3"`). O `If-Match` precisa repetir exatamente esse valor. Copiado do org-api
(SPEC-036, D4).
"""

from __future__ import annotations

import re

_ETAG_PATTERN = re.compile(r'^"v([1-9][0-9]{0,9})"$')

# Versao que nenhum recurso tem (as versoes comecam em 1). Um If-Match fora do formato
# vira essa versao e responde HTTP 412, como qualquer versao que nao e a atual.
UNKNOWN_VERSION = 0


def format_etag(version: int) -> str:
    return f'"v{version}"'


def parse_if_match(value: str | None) -> int | None:
    """Versao esperada pelo cliente; None quando o header nao foi enviado."""

    if value is None or not value.strip():
        return None

    match = _ETAG_PATTERN.fullmatch(value.strip())
    if match is None:
        return UNKNOWN_VERSION

    return int(match.group(1))
