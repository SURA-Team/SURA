"""Filtro do log de acesso do uvicorn que omite os valores da query string.

A consulta por e-mail leva o e-mail na URL; o log de acesso nao pode grava-lo
(contrato de Usuarios, `findUserIdentityByEmail`). Os nomes dos parametros ficam.
"""

from __future__ import annotations

import logging
from urllib.parse import parse_qsl, urlencode

ACCESS_LOGGER_NAME = "uvicorn.access"
REDACTED = "***"


class QueryValueRedactingFilter(logging.Filter):
    """Troca os valores da query string do caminho registrado por `***`."""

    def filter(self, record: logging.LogRecord) -> bool:
        # Formato do uvicorn: (client_addr, method, full_path, http_version, status_code).
        if isinstance(record.args, tuple) and len(record.args) >= 3:
            args = list(record.args)
            args[2] = redact_query_values(str(args[2]))
            record.args = tuple(args)

        return True


def redact_query_values(full_path: str) -> str:
    path, separator, query = full_path.partition("?")

    if not separator:
        return full_path

    names = [(name, REDACTED) for name, _ in parse_qsl(query, keep_blank_values=True)]

    return f"{path}?{urlencode(names, safe='*')}"


def install_access_log_filter() -> None:
    logger = logging.getLogger(ACCESS_LOGGER_NAME)

    if not any(isinstance(item, QueryValueRedactingFilter) for item in logger.filters):
        logger.addFilter(QueryValueRedactingFilter())
