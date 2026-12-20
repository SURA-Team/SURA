"""Reativacao de usuario inativo (SPEC-016, FEAT-USER-015, ADR-056).

A reativacao fica pendente enquanto a Auth API nao confirma a senha temporaria; so na
confirmacao o usuario deixa de estar inativo, com o novo vinculo e os perfis do novo cargo.
Quem concluiu o autocadastro volta `active`; quem nao concluiu, `registration_pending`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from users_api.domain.invitation import OfficialLinkNames
from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds

# So o inativo e reativado (ADR-056, item 1).
REACTIVATABLE_STATUSES = frozenset({UserStatus.INACTIVE})

# Finalidade da emissao da senha temporaria na Auth API (ADR-056, item 3).
REACTIVATION_PURPOSE = "reactivation"

# A pendente vence junto com a senha temporaria que ela emitiu (RN-AUTH-39, research D2).
PENDING_REACTIVATION_VALIDITY = timedelta(hours=24)


@dataclass(frozen=True, slots=True)
class ReactivationRequest:
    """Pedido de reativacao: o usuario, a chave do cliente e o novo vinculo completo."""

    user_id: str
    idempotency_key: str
    link: OfficialLinkIds

    def same_link(self, link: OfficialLinkIds) -> bool:
        """A repeticao so e a do mesmo pedido com o mesmo vinculo; com outro, a chave foi
        reutilizada (`IDEMPOTENCY_KEY_REUSED`)."""

        return self.link == link


@dataclass(frozen=True, slots=True)
class PendingReactivation:
    """Reativacao gravada, com o usuario ainda inativo.

    `reactivation_id` e a chave idempotente da emissao na Auth API. `resumed` indica a
    retomada da mesma chave; `confirmed`, que a chave e de uma reativacao ja concluida, e
    nenhum efeito e refeito.
    """

    reactivation_id: str
    user_id: str
    link: OfficialLinkIds
    resumed: bool
    confirmed: bool = False


@dataclass(frozen=True, slots=True)
class ConfirmedReactivation:
    """O que a confirmacao gravou, para a auditoria e a resposta.

    `repeated` indica que a reativacao ja estava concluida: nada foi gravado agora.
    """

    user_id: str
    # `active` ou, sem o autocadastro concluido, `registration_pending`.
    status: UserStatus
    # Nulo quando o autocadastro nao foi concluido antes da inativacao.
    name: str | None
    roles: tuple[str, ...]
    reactivated_at: datetime
    repeated: bool


@dataclass(frozen=True, slots=True)
class ReactivatedUser:
    """`ReactivatedUser` do contrato: sem e-mail, CPF, telefone ou endereco (ADR-055)."""

    user_id: str
    status: UserStatus
    name: str | None
    link: OfficialLinkNames
    reactivated_at: datetime


def is_reactivatable(status: str) -> bool:
    return status in REACTIVATABLE_STATUSES


def status_after_reactivation(*, registration_completed: bool) -> UserStatus:
    """Situacao de volta (ADR-056, item 2, revisao de 2026-12-14).

    Como `active`, quem foi inativado antes de concluir o autocadastro ficaria sem nome nem
    CPF e sem caminho: `completeMyRegistration` so aceita `registration_pending`.
    """

    return UserStatus.ACTIVE if registration_completed else UserStatus.REGISTRATION_PENDING


def is_expired(requested_at: datetime, now: datetime) -> bool:
    """A pendente com 24 horas ou mais nao e retomada: a senha temporaria dela ja venceu."""

    if requested_at.tzinfo is None:
        requested_at = requested_at.replace(tzinfo=UTC)

    return requested_at + PENDING_REACTIVATION_VALIDITY <= now
