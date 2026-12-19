"""Alcance da consulta de visibilidade das pastas e dos arquivos delas (SPEC-002, R4)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from files_api.domain.access import AccessContext


@dataclass(frozen=True, slots=True)
class VisibilityScope:
    """Quem consulta e quando: o repositorio traduz a regra do `AccessEvaluator` em SQL.

    A validade da concessao individual e do acesso de emergencia e conferida contra
    `now`, na propria consulta (T11).
    """

    context: AccessContext
    now: datetime
