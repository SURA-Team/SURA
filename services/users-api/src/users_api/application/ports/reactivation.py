"""Port da reativacao de usuario (SPEC-016, ADR-056)."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from users_api.domain.reactivation import (
    ConfirmedReactivation,
    PendingReactivation,
    ReactivationRequest,
)


class ReactivationRepository(Protocol):
    def check(self, request: ReactivationRequest, now: datetime) -> PendingReactivation | None:
        """Recusas locais, sem gravar, e a reativacao que a chave ja identifica.

        Lanca UserNotFoundError, IdempotencyKeyReusedError (chave usada com outro vinculo)
        e UserInvalidStateError, nessa ordem. Devolve a reativacao concluida ou pendente da
        mesma chave; None quando o pedido e novo, inclusive com a pendente da chave vencida
        ou substituida.
        """
        ...

    def prepare(
        self, request: ReactivationRequest, requested_by: str, now: datetime
    ) -> PendingReactivation:
        """Grava a reativacao pendente, com o usuario ainda inativo, ou retoma a da chave.

        Repete as recusas de `check` na mesma transacao e recusa o cargo sem perfil
        (JobTitleWithoutRolesError). A pendente de outra chave e marcada como substituida.
        """
        ...

    def confirm(self, pending: PendingReactivation, now: datetime) -> ConfirmedReactivation:
        """Conclui a reativacao numa transacao: vinculo antigo no historico, vinculo novo,
        perfis do cargo e situacao `active`, ou `registration_pending` sem o autocadastro
        concluido.

        Lanca ReactivationSupersededError, sem gravar nada, se a pendente foi substituida ou
        se o usuario ja nao esta inativo. Uma reativacao ja concluida nao muda.
        """
        ...
