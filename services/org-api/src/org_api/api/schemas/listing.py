"""Parametros comuns das listagens (`sortOrder` e `pageSize`), conforme o contrato."""

from __future__ import annotations

from enum import Enum

PAGE_SIZE_MAX = 100


class SortOrder(str, Enum):
    """Sentido da ordenacao (`sortOrder`)."""

    ASC = "asc"
    DESC = "desc"
