"""Consulta de usuarios: detalhe e listagem (FEAT-USER-004, FEAT-USER-008, TASK-USER-006)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from users_api.domain.invitation import Inviter
from users_api.domain.registration import PersonalAddress
from users_api.domain.user import UserStatus

if TYPE_CHECKING:
    # `domain.scope` usa `OfficialLinkIds` deste modulo.
    from users_api.domain.scope import Reach

# Situacoes em que o `User` do contrato traz `invitation`.
INVITATION_STATUSES = frozenset(
    {UserStatus.INVITED, UserStatus.INVITATION_EXPIRED, UserStatus.INVITATION_CANCELLED}
)


@dataclass(frozen=True, slots=True)
class OfficialLinkIds:
    """Identificadores do vinculo oficial guardados no servico (ADR-001)."""

    property_id: str
    sector_id: str
    job_title_id: str


@dataclass(frozen=True, slots=True)
class UserRecord:
    """Usuario guardado no servico, sem os nomes, que vem de Estrutura Organizacional."""

    user_id: str
    email: str
    status: UserStatus
    created_at: datetime
    first_name: str | None
    last_name: str | None
    admission_date: date | None
    # Nulo sem vinculo, como o administrador inicial, e no inativo, porque a inativacao
    # encerra o vinculo (RN-USER-82).
    link: OfficialLinkIds | None
    inviter: Inviter | None
    # Ultimo envio concluido do convite; nulos se nenhum foi concluido.
    sent_at: datetime | None
    expires_at: datetime | None
    # Motivo da inativacao, so no inativo (TASK-USER-007).
    inactivation_reason: str | None = None
    # CPF e endereco: so devolvidos a quem tem `users.personalData.read` (TASK-USER-032).
    cpf: str | None = None
    address: PersonalAddress | None = None


class UserSortField(StrEnum):
    """Campos de ordenacao de `listUsers` (decisao de Eduardo Kipper de 2026-10-06)."""

    NAME = "name"
    CREATED_AT = "createdAt"


@dataclass(frozen=True, slots=True)
class UserSearch:
    """Busca, filtros e ordenacao de `listUsers`; os filtros informados se combinam."""

    # Contido no nome ou no e-mail, sem diferenciar maiusculas.
    text: str | None = None
    # Sem situacao, os inativos ficam de fora (RN-ORG-167 e RN-ORG-168).
    status: UserStatus | None = None
    role: str | None = None
    # Vinculo oficial guardado; o inativo nao tem vinculo e nao e encontrado por eles.
    property_id: str | None = None
    sector_id: str | None = None
    job_title_id: str | None = None
    # Dias em UTC, inclusive nas duas pontas (decisao de 2026-10-21).
    created_from: date | None = None
    created_to: date | None = None
    sort_by: UserSortField = UserSortField.NAME
    descending: bool = False
    # Alcance do escopo de quem consulta (ADR-007, SPEC-020); nulo e irrestrito. Restrito,
    # e uma condicao da consulta, igual na pagina e no total, combinada com os filtros:
    # filtro fora do alcance devolve a lista vazia (DEC-016, q2).
    reach: Reach | None = None


@dataclass(frozen=True, slots=True)
class UserPage:
    items: tuple[UserRecord, ...]
    total_items: int
