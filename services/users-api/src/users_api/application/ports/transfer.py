"""Ports da transferencia de usuario (TASK-USER-017)."""

from __future__ import annotations

from collections.abc import Callable, Collection
from datetime import datetime
from typing import Protocol

from users_api.domain.transfer import Requester, TransferResult, TransferSubject
from users_api.domain.user_query import OfficialLinkIds


class TransferRepository(Protocol):
    def subject(self, user_id: str) -> TransferSubject | None:
        """Situacao, vinculo oficial e perfis do usuario; None se nao existe."""
        ...

    def requester(self, user_id: str | None) -> Requester:
        """Vinculo oficial e `admin` de quem transfere; sem usuario no token, sem nada."""
        ...

    def unknown_roles(self, codes: Collection[str]) -> frozenset[str]:
        """Os codigos que nao existem no catalogo de perfis."""
        ...

    def transfer(
        self,
        subject: TransferSubject,
        target: OfficialLinkIds,
        roles: frozenset[str] | None,
        actor_id: str | None,
        now: datetime,
        before_commit: Callable[[TransferResult], None],
    ) -> TransferResult:
        """Encerra o vinculo vigente no historico, grava o novo e, com `roles`, troca os
        perfis, numa so transacao.

        Repete, na transacao, a conferencia de que o usuario continua como em `subject`
        (lanca UserNotFoundError, UserAlreadyInactiveError ou UserInvalidStateError).
        `before_commit` roda antes da confirmacao; se lancar, nada muda.
        """
        ...


class JobTitleHierarchy(Protocol):
    def ancestors(
        self, job_title_id: str, access_token: str, correlation_id: str | None
    ) -> tuple[str, ...]:
        """Cargos superiores na arvore de cargos, do imediato ao topo (`getJobTitleAncestors`).

        Cargo no topo ou desconhecido devolve lista vazia. Lanca StructureReadDeniedError e
        StructureUnavailableError.
        """
        ...
