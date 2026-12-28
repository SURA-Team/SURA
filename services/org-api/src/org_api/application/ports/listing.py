"""Ordenacao comum das listagens de propriedades e setores (TASK-ORG-011)."""

from __future__ import annotations

from enum import Enum


class ListSortBy(str, Enum):
    """Campos de ordenacao aceitos pelo contrato (`sortBy`): `name` ou `createdAt`."""

    NAME = "name"
    CREATED_AT = "createdAt"
