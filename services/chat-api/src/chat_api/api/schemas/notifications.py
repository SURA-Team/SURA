"""Entradas e saídas do total de não lidas e do silêncio (SPEC-028), em camelCase
(ADR-010), como no contrato de Chat: `MuteConversationInput`, `ConversationMute`,
`UnreadSummary` e o evento `notificationState.updated` do contrato WebSocket."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from chat_api.api.validation import StrictModel
from chat_api.application.notification_state_service import NotificationState
from chat_api.domain.mute import ConversationMute, MuteDuration

NOTIFICATION_STATE_UPDATED = "notificationState.updated"


class MuteConversationInput(StrictModel):
    """`MuteConversationInput`: o período, só com os valores de `MuteDuration`."""

    duration: MuteDuration


def present_mute(mute: ConversationMute) -> dict[str, Any]:
    """`ConversationMute`: `until` ausente em `always`."""

    body: dict[str, Any] = {"duration": mute.duration.value}
    if mute.until is not None:
        body["until"] = _datetime(mute.until)
    return body


def present_unread_summary(unread_total: int) -> dict[str, Any]:
    return {"unreadTotal": unread_total}


def notification_state_updated_event(state: NotificationState) -> dict[str, Any]:
    """`notificationState.updated` (pesquisa R3): `mute` ausente sem silêncio vigente."""

    data: dict[str, Any] = {
        "conversationId": state.conversation_id,
        "unreadCount": state.unread_count,
        "lastReadSeq": state.last_read_seq,
        "unreadTotal": state.unread_total,
    }
    if state.mute is not None:
        data["mute"] = present_mute(state.mute)
    return {
        "type": NOTIFICATION_STATE_UPDATED,
        "eventId": str(uuid.uuid4()),
        "occurredAt": _datetime(datetime.now(UTC)),
        "data": data,
    }


def _datetime(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
