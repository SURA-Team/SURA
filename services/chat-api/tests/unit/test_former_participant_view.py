"""Regras puras da leitura por quem nao participa mais (SPEC-026, T044 e T047; D9).

O teste com o banco esta em `tests/integration` e `tests/contract`.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import yaml
from contract_schemas import OPENAPI_PATH
from sura_common.contract_testing import assert_matches_contract

from chat_api.api.schemas.conversations import (
    present_conversation,
    present_history_item,
)
from chat_api.application.conversation_queries import (
    _LEFT_REASONS,
    ConversationView,
    HistoryItemView,
    PropertyView,
    _activity_at,
    _listed_period,
)
from chat_api.application.ports.repositories import ConversationMessageFacts
from chat_api.domain.conversation import (
    ConversationType,
    ConversationViewer,
    ParticipantRole,
)
from chat_api.domain.message import Message
from chat_api.domain.participation import LeftReason, Participation

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


def _period(joined: int, left: int | None, reason: LeftReason | None = None) -> Participation:
    return Participation(
        user_id="u-1",
        role=ParticipantRole.MEMBER,
        can_publish=False,
        joined_at=T0 + timedelta(hours=joined),
        left_at=None if left is None else T0 + timedelta(hours=left),
        left_reason=reason,
    )


def test_periodo_da_lista_e_o_vigente_ou_o_ultimo_encerrado() -> None:
    first = _period(0, 1, LeftReason.REMOVED)
    second = _period(2, 3, LeftReason.LEFT)
    current = _period(4, None)
    assert _listed_period([first, second, current]) is current
    assert _listed_period([second, first]) is second


def _facts(at: datetime | None) -> ConversationMessageFacts:
    message = (
        None
        if at is None
        else Message(
            id="m-1",
            conversation_id="c-1",
            seq=3,
            author_user_id="u-2",
            client_message_id="x",
            body="oi",
            created_at=at,
        )
    )
    return ConversationMessageFacts(last_message=message, has_unread=False)


def test_last_activity_at_de_quem_saiu_nao_revela_o_que_veio_depois() -> None:
    conversation_activity = T0 + timedelta(days=10)
    left = _period(0, 5, LeftReason.LEFT)
    message_at = T0 + timedelta(hours=2)

    assert _activity_at(conversation_activity, left, _facts(message_at)) == message_at
    assert _activity_at(conversation_activity, left, _facts(None)) == left.left_at
    assert _activity_at(conversation_activity, left, None) == left.left_at
    # Quem participa ve a atividade da conversa.
    assert _activity_at(conversation_activity, _period(0, None), _facts(message_at)) == (
        conversation_activity
    )


def test_viewer_de_quem_saiu_traz_o_fim_e_o_motivo() -> None:
    view = ConversationView(
        id="c-1",
        type=ConversationType.GROUP,
        read_only=False,
        last_activity_at=T0,
        viewer=ConversationViewer(ParticipantRole.MEMBER, False, False, False, False),
        name="Turno",
        viewer_joined_at=T0,
        viewer_left_at=T0 + timedelta(hours=1),
        viewer_left_reason="removed",
    )
    body = present_conversation(view)
    assert body["viewer"] == {
        "role": "member",
        "canPublish": False,
        # SPEC-034: sempre presente; falso para quem nao participa mais (T072).
        "canPinMessages": False,
        "canManageParticipants": False,
        "canLeave": False,
        "canModerateMessages": False,
        "joinedAt": "2026-12-01T12:00:00Z",
        "leftAt": "2026-12-01T13:00:00Z",
        "leftReason": "removed",
    }


def test_todo_motivo_de_saida_tem_valor_no_contrato() -> None:
    # `inactivated` entrou pela decisao da Tech Lead de 2026-12-14: quem foi inativado e
    # reativado recebe `leftReason`, e nao so `leftAt`.
    contract = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
    schema = contract["components"]["schemas"]["ConversationViewer"]["properties"]["leftReason"]
    reasons = {_LEFT_REASONS[reason] for reason in LeftReason}
    assert_matches_contract(reasons, schema["enum"], schema, "leftReason")
    assert _LEFT_REASONS[LeftReason.INACTIVATED] == "inactivated"


def test_item_do_historico_com_destino() -> None:
    item = HistoryItemView(
        id="h-1",
        action="participantDeparted",
        occurred_at=T0,
        reason="transfer",
        to_property=PropertyView(id="p-2", name="Hotel Centro", status="active"),
    )
    assert present_history_item(item)["toProperty"] == {
        "id": "p-2",
        "name": "Hotel Centro",
        "status": "active",
    }
    plain = HistoryItemView(id="h-2", action="propertyInactivated", occurred_at=T0)
    assert present_history_item(plain) == {
        "id": "h-2",
        "action": "propertyInactivated",
        "occurredAt": "2026-12-01T12:00:00Z",
    }
