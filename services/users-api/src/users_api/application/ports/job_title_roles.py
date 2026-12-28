"""Ports dos perfis do cargo (TASK-USER-010)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from users_api.domain.job_title_roles import RoleRef


class JobTitleRolesRepository(Protocol):
    def list_roles(self, job_title_id: str) -> tuple[RoleRef, ...]: ...

    def role_protection(self, codes: Sequence[str]) -> dict[str, bool]:
        """`protected` de cada codigo recebido que existe; o inexistente fica de fora."""
        ...

    def replace(self, job_title_id: str, codes: Sequence[str]) -> tuple[RoleRef, ...]:
        """Lanca InvalidFieldError("roles") se um perfil deixou de existir antes da gravacao."""
        ...


class JobTitleDirectoryUnavailableError(Exception):
    """Estrutura Organizacional nao respondeu de forma utilizavel."""


class JobTitleReadDeniedError(Exception):
    """Estrutura Organizacional recusou a consulta do cargo com HTTP 403; o 401 e `AccessTokenRejectedError`."""


class JobTitleDirectory(Protocol):
    def get_status(
        self, job_title_id: str, access_token: str, correlation_id: str | None
    ) -> str | None:
        """Situacao do cargo em Estrutura Organizacional, ou None se ele nao existe.

        Lanca JobTitleReadDeniedError quando Estrutura recusa quem chama, e
        JobTitleDirectoryUnavailableError quando nao ha resposta utilizavel.
        """
        ...
