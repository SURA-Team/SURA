"""Ports dos perfis do cargo (TASK-USER-010)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from users_api.domain.job_title_roles import RoleRef


class JobTitleRolesRepository(Protocol):
    def list_roles(self, job_title_id: str) -> tuple[RoleRef, ...]: ...

    def existing_role_codes(self, codes: Sequence[str]) -> set[str]: ...

    def replace(self, job_title_id: str, codes: Sequence[str]) -> tuple[RoleRef, ...]: ...


class JobTitleDirectoryUnavailableError(Exception):
    """Estrutura Organizacional nao respondeu de forma utilizavel."""


class JobTitleDirectory(Protocol):
    def get_status(
        self, job_title_id: str, access_token: str, correlation_id: str | None
    ) -> str | None:
        """Situacao do cargo em Estrutura Organizacional, ou None se ele nao existe.

        Lanca JobTitleDirectoryUnavailableError quando nao ha resposta utilizavel.
        """
        ...
