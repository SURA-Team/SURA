"""Acoes e motivos do historico funcional da conversa (ADR-029).

Os valores sao os do modelo de dados da SPEC-022 (`conversation_history.action` e
`.reason`) e os mesmos do CHECK da migracao. Quem consulta ve so os itens dentro dos
proprios periodos de participacao (DEC-017 q3).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class HistoryAction(StrEnum):
    CONVERSATION_CREATED = "conversationCreated"
    PARTICIPANT_ADDED = "participantAdded"
    PARTICIPANT_REMOVED = "participantRemoved"
    PARTICIPANT_LEFT = "participantLeft"
    # Entrada e saida automaticas nos canais geral e da propriedade.
    PARTICIPANT_JOINED = "participantJoined"
    PARTICIPANT_DEPARTED = "participantDeparted"
    OWNER_CHANGED = "ownerChanged"
    PUBLISHER_GRANTED = "publisherGranted"
    PUBLISHER_REVOKED = "publisherRevoked"
    # A propriedade do canal foi inativada (SPEC-026, pesquisa R4; DEC-038 q1).
    PROPERTY_INACTIVATED = "propertyInactivated"


class HistoryReason(StrEnum):
    # Em `participantJoined` e `participantDeparted`.
    ACTIVATION = "activation"
    TRANSFER = "transfer"
    INACTIVATION = "inactivation"
    REACTIVATION = "reactivation"
    # Em `ownerChanged`.
    OWNER_LEFT = "ownerLeft"
    OWNER_INACTIVATED = "ownerInactivated"


AUTOMATIC_ACTIONS = frozenset({HistoryAction.PARTICIPANT_JOINED, HistoryAction.PARTICIPANT_DEPARTED})
MEMBERSHIP_REASONS = frozenset(
    {
        HistoryReason.ACTIVATION,
        HistoryReason.TRANSFER,
        HistoryReason.INACTIVATION,
        HistoryReason.REACTIVATION,
    }
)
OWNER_REASONS = frozenset({HistoryReason.OWNER_LEFT, HistoryReason.OWNER_INACTIVATED})


class InvalidHistoryEntryError(ValueError):
    """Combinacao de acao, autor, afetado e motivo que o modelo de dados nao admite."""


@dataclass(frozen=True, slots=True)
class HistoryEntry:
    """Item do historico, antes de ser gravado."""

    action: HistoryAction
    occurred_at: datetime
    actor_user_id: str | None = None
    subject_user_id: str | None = None
    reason: HistoryReason | None = None
    correlation_id: str | None = None
    # Propriedade de destino, so em `participantDeparted` com `transfer` (SPEC-026, R5).
    target_property_id: str | None = None

    def __post_init__(self) -> None:
        validate_entry(self)


def validate_entry(entry: HistoryEntry) -> None:
    """Regras do modelo de dados para cada acao.

    - `conversationCreated`: sem afetado; com autor, salvo nos canais automaticos;
    - `participantJoined`/`participantDeparted`: automaticas, sem autor, com afetado e um
      motivo de lotacao;
    - `ownerChanged`: afetado e o novo dono, com o motivo `ownerLeft` ou
      `ownerInactivated`;
    - `propertyInactivated`: sem autor, afetado nem motivo (SPEC-026, pesquisa R4);
    - as demais: autor e afetado, sem motivo.

    A propriedade de destino so vale em `participantDeparted` com `transfer` (SPEC-026,
    pesquisa R5), como o CHECK `ck_history_target_property`.
    """

    action = entry.action
    if entry.target_property_id is not None and not (
        action is HistoryAction.PARTICIPANT_DEPARTED and entry.reason is HistoryReason.TRANSFER
    ):
        raise InvalidHistoryEntryError(action.value)
    if action is HistoryAction.PROPERTY_INACTIVATED:
        ok = (
            entry.actor_user_id is None
            and entry.subject_user_id is None
            and entry.reason is None
        )
    elif action is HistoryAction.CONVERSATION_CREATED:
        ok = entry.subject_user_id is None and entry.reason is None
    elif action in AUTOMATIC_ACTIONS:
        ok = (
            entry.actor_user_id is None
            and entry.subject_user_id is not None
            and entry.reason in MEMBERSHIP_REASONS
        )
    elif action is HistoryAction.OWNER_CHANGED:
        ok = entry.subject_user_id is not None and entry.reason in OWNER_REASONS
    else:
        ok = (
            entry.actor_user_id is not None
            and entry.subject_user_id is not None
            and entry.reason is None
        )

    if not ok:
        raise InvalidHistoryEntryError(action.value)
