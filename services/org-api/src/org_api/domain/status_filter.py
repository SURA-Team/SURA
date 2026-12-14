"""Filtro de situacao das listas de Estrutura Organizacional (`StatusFilter` do contrato).

`all` e um valor de filtro, e nao uma situacao gravada, por isso fica separado de
`PropertyStatus`. Mesmo nome, membros e valores da SPEC-006 e da SPEC-007, que
acrescentam neste arquivo as funcoes de setor e de cargo (SPEC-019, research D1).
"""

from __future__ import annotations

from enum import Enum


class StatusFilter(str, Enum):
    """Valores aceitos em `status` de `listProperties` (DEC-012 e ADR-048, item 2)."""

    ALL = "all"
    ACTIVE = "active"
    INACTIVE = "inactive"
