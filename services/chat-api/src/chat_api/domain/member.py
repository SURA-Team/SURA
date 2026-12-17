"""Estado do colaborador no Chat e decisao dos canais automaticos.

O Servico de Usuarios informa o estado atual (`status`, `propertyId`, `effectiveAt`), e
nao um evento (pesquisa da SPEC-022, R3). Aqui se decide, sem banco, o que muda na
participacao do canal geral e do canal da propriedade, e em grupos e canais manuais na
inativacao (modelo de dados, Transicoes; DEC-007 q2).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class MemberStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class InvalidMemberStateError(ValueError):
    """Inativo com propriedade: o contrato nao admite (`MemberSyncInput`)."""


@dataclass(frozen=True, slots=True)
class MemberState:
    """Situacao e lotacao do colaborador num momento (`chat_members`)."""

    status: MemberStatus
    property_id: str | None
    effective_at: datetime

    def __post_init__(self) -> None:
        if self.status is MemberStatus.INACTIVE and self.property_id is not None:
            raise InvalidMemberStateError


class AutomaticReason(StrEnum):
    """Motivo das entradas e saidas automaticas no historico (`conversation_history.reason`)."""

    ACTIVATION = "activation"
    TRANSFER = "transfer"
    INACTIVATION = "inactivation"
    REACTIVATION = "reactivation"


@dataclass(frozen=True, slots=True)
class MemberSyncDecision:
    """O que a sincronizacao deve fazer com a participacao do colaborador.

    - `ignored`: aviso mais antigo que o ultimo aplicado; nada muda;
    - `join_general`: abrir periodo no canal geral, se nao houver um vigente;
    - `join_property_id`: abrir periodo no canal desta propriedade (criado se preciso);
    - `leave_property_ids`: encerrar o periodo vigente nos canais destas propriedades,
      com o motivo `transferred`;
    - `leave_all`: inativacao; encerrar todos os periodos vigentes em grupos e canais
      (`inactivated`), com a sucessao do dono. As conversas 1 pra 1 ficam como estao;
    - `join_reason`: motivo das entradas automaticas no historico.
    """

    ignored: bool = False
    join_general: bool = False
    join_property_id: str | None = None
    leave_property_ids: tuple[str, ...] = ()
    leave_all: bool = False
    join_reason: AutomaticReason | None = None


def is_older(incoming: MemberState, stored: MemberState | None) -> bool:
    """Aviso com `effectiveAt` mais antigo que o ultimo aplicado e ignorado (R3)."""

    return stored is not None and incoming.effective_at < stored.effective_at


def decide(
    incoming: MemberState,
    stored: MemberState | None,
    current_property_channel_ids: tuple[str, ...] = (),
) -> MemberSyncDecision:
    """Decide a mudanca de participacao a partir do estado recebido e do gravado.

    `current_property_channel_ids` sao as propriedades dos canais em que o colaborador tem
    periodo vigente hoje. Comparar com elas, e nao so com o `property_id` gravado, torna a
    decisao idempotente e corrige uma participacao que ficou para tras.

    Colaborador sem linha gravada e tratado como nao ativo (modelo de dados).
    """

    if is_older(incoming, stored):
        return MemberSyncDecision(ignored=True)

    if incoming.status is MemberStatus.INACTIVE:
        return MemberSyncDecision(leave_all=True)

    was_active = stored is not None and stored.status is MemberStatus.ACTIVE
    if stored is None:
        join_reason = AutomaticReason.ACTIVATION
    elif not was_active:
        # Reativacao: volta so aos canais automaticos; grupos e canais manuais nao
        # voltam (DEC-007 q2).
        join_reason = AutomaticReason.REACTIVATION
    elif stored.property_id != incoming.property_id:
        join_reason = AutomaticReason.TRANSFER
    else:
        join_reason = AutomaticReason.ACTIVATION

    leave = tuple(
        property_id
        for property_id in current_property_channel_ids
        if property_id != incoming.property_id
    )
    join_property = (
        incoming.property_id
        if incoming.property_id is not None
        and incoming.property_id not in current_property_channel_ids
        else None
    )

    return MemberSyncDecision(
        join_general=True,
        join_property_id=join_property,
        leave_property_ids=leave,
        join_reason=join_reason,
    )
