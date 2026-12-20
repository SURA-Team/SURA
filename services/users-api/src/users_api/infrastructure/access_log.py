"""Filtro do log de acesso do uvicorn que omite os valores da query string.

A consulta por e-mail leva o e-mail na URL; o log de acesso nao pode grava-lo
(contrato de Usuarios, `findUserIdentityByEmail`). O filtro fica no `sura-common`, dividido
com o `org-api` (TASK-ORG-020).
"""

from __future__ import annotations

from sura_common.logging.access_log import (
    ACCESS_LOGGER_NAME,
    REDACTED,
    QueryValueRedactingFilter,
    install_access_log_filter,
    redact_query_values,
)

__all__ = [
    "ACCESS_LOGGER_NAME",
    "REDACTED",
    "QueryValueRedactingFilter",
    "install_access_log_filter",
    "redact_query_values",
]
