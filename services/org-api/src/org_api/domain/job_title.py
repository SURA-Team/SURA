"""Referencia a cargo organizacional (`JobTitle` no contrato, ADR-020).

Cargo e diferente de perfil de autorizacao (`role`). O catalogo de cargos e a
TASK-ORG-004; aqui so existe a referencia que o setor devolve.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class JobTitleRef:
    """Cargo resolvido pelo catalogo: identificador e nome."""

    job_title_id: str
    name: str
