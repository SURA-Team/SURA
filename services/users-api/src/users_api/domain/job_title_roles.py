"""Perfis do cargo, modelo copiado no convite (ADR-030, TASK-USER-010)."""

from __future__ import annotations

from dataclasses import dataclass

# Situacao do cargo em Estrutura Organizacional que aceita perfis.
ACTIVE_JOB_TITLE_STATUS = "active"


@dataclass(frozen=True, slots=True)
class RoleRef:
    """Perfil com codigo e nome (`RoleRef` do contrato)."""

    code: str
    name: str
