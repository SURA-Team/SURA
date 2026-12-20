"""Convite de funcionario (FEAT-USER-012, ADR-026, TASK-USER-005)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from typing import Any

from users_api.domain.user import UserStatus

# Data de admissao aceita: de 2000-01-01 ate a data atual (contrato de Usuarios).
MIN_ADMISSION_DATE = date(2000, 1, 1)

# Situacoes de convite pendente (`USER_INVITATION_ALREADY_PENDING`).
PENDING_INVITATION_STATUSES = frozenset({UserStatus.INVITED, UserStatus.INVITATION_EXPIRED})

# Situacoes que recusam o convite com `USER_EMAIL_ALREADY_IN_USE` (RN-AUTH-02).
EMAIL_IN_USE_STATUSES = frozenset(
    {UserStatus.ACTIVE, UserStatus.REGISTRATION_PENDING, UserStatus.BLOCKED}
)


class InvitationEventType(StrEnum):
    """Tipos do historico do convite (`invitation_events`)."""

    SENT = "sent"
    RESENT = "resent"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


@dataclass(frozen=True, slots=True)
class ExpiredInvitation:
    """Convite que passou a `invitation_expired` nesta deteccao, e so nela."""

    user_id: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class InvitationRequest:
    """`InvitationInput`: e-mail normalizado, vinculo oficial e data de admissao."""

    email: str
    property_id: str
    sector_id: str
    job_title_id: str
    admission_date: date


@dataclass(frozen=True, slots=True)
class NamedRef:
    """`NamedRef` do contrato: identificador e nome vindos de Estrutura Organizacional."""

    id: str
    name: str


@dataclass(frozen=True, slots=True)
class OfficialLinkNames:
    """Vinculo validado em Estrutura Organizacional, com os nomes para a resposta."""

    property: NamedRef
    sector: NamedRef
    job_title: NamedRef


@dataclass(frozen=True, slots=True)
class LinkNames:
    """Nomes de Estrutura Organizacional por identificador, para montar `officialLink`."""

    properties: Mapping[str, str]
    sectors: Mapping[str, str]
    job_titles: Mapping[str, str]
    # Responsavel da propriedade (`managerId` e `managerName`), base do gestor derivado
    # (RN-ORG-115, TASK-USER-006); a propriedade sem responsavel fica de fora.
    managers: Mapping[str, NamedRef] = field(default_factory=dict)

    def link(self, property_id: str, sector_id: str, job_title_id: str) -> OfficialLinkNames:
        return OfficialLinkNames(
            property=NamedRef(property_id, self.properties[property_id]),
            sector=NamedRef(sector_id, self.sectors[sector_id]),
            job_title=NamedRef(job_title_id, self.job_titles[job_title_id]),
        )


@dataclass(frozen=True, slots=True)
class InvitationRecord:
    """Convite guardado no servico, sem os nomes, que vem de Estrutura Organizacional."""

    user_id: str
    email: str
    status: UserStatus
    created_at: datetime
    admission_date: date | None
    property_id: str
    sector_id: str
    job_title_id: str
    invited_by: str | None
    # Nulos enquanto nenhum envio foi concluido.
    sent_at: datetime | None
    expires_at: datetime | None


@dataclass(frozen=True, slots=True)
class InvitationPage:
    items: tuple[InvitationRecord, ...]
    total_items: int


@dataclass(frozen=True, slots=True)
class PreparedInvitation:
    """Convidado registrado com o envio pendente.

    `send_id` e a chave idempotente da emissao da senha temporaria: a repeticao de um
    envio que falhou usa a mesma chave e nao gera duas senhas validas (ADR-026).
    """

    user_id: str
    email: str
    send_id: str
    created_at: datetime
    resumed: bool


@dataclass(frozen=True, slots=True)
class StartedCancellation:
    """Convite ja em `invitation_cancelled`, com a revogacao pendente.

    `cancellation_id` e a chave idempotente da revogacao: a repeticao usa a mesma chave.
    """

    cancellation_id: str
    resumed: bool


class CancellationReason(StrEnum):
    """Motivo do cancelamento em lote (`PendingInvitationCancellationInput.reason`)."""

    PROPERTY_INACTIVATED = "property_inactivated"
    SECTOR_INACTIVATED = "sector_inactivated"
    JOB_TITLE_INACTIVATED = "job_title_inactivated"
    SECTOR_REMOVED_FROM_PROPERTY_TYPE = "sector_removed_from_property_type"
    JOB_TITLE_REMOVED_FROM_SECTOR = "job_title_removed_from_sector"


@dataclass(frozen=True, slots=True)
class CancellationOrigin:
    """Operacao de Estrutura Organizacional que originou o cancelamento em lote."""

    operation: str
    resource_type: str
    resource_id: str


@dataclass(frozen=True, slots=True)
class BatchCancellation:
    """Cancelamento em lote pedido por Estrutura Organizacional (SPEC-010, D3 e D5).

    `operation_key` e a chave idempotente da operacao dela, gravada em cada registro.
    """

    operation_key: str
    reason: CancellationReason
    origin: CancellationOrigin

    def details(self) -> dict[str, Any]:
        """Campos da auditoria e do evento `cancelled` (D13), sem dado pessoal."""

        return {
            "reason": self.reason.value,
            "origin": {
                "operation": self.origin.operation,
                "resourceType": self.origin.resource_type,
                "resourceId": self.origin.resource_id,
            },
            "operationKey": self.operation_key,
        }


@dataclass(frozen=True, slots=True)
class StartedBatchCancellation:
    """Convite do lote, ainda pendente, com o registro do cancelamento a confirmar.

    `cancellation_id` e a chave idempotente da revogacao. `sends` e o retrato dos envios do
    convite (id e se foi concluido): um retrato diferente depois indica que houve reenvio.
    `requested_by` e `requested_at` refazem o registro que outro lote tenha substituido.
    """

    user_id: str
    cancellation_id: str
    sends: frozenset[tuple[str, bool]]
    requested_by: str | None
    requested_at: datetime


@dataclass(frozen=True, slots=True)
class BatchCancellationResult:
    """Convites cancelados nesta chamada e o total confirmado com a chave (D5)."""

    confirmed: tuple[StartedBatchCancellation, ...]
    cancelled_count: int


@dataclass(frozen=True, slots=True)
class Inviter:
    """Quem convidou (`UserRef`). Sem nome, vai o e-mail (decisao de 2026-10-20)."""

    user_id: str
    name: str
    # `name` traz o e-mail, por falta de nome, e segue a regra do e-mail (ADR-055).
    name_is_email: bool = False
