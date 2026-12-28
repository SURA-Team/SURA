"""Eventos de presenca do Contrato WebSocket do Chat (SPEC-027, T015).

`presence.updated` montado pelo servidor e os exemplos de `presence.subscribe` sao
conferidos com JSON Schema contra `PresenceUpdatedEvent` e `PresenceSubscribeMessage`.
O evento nao traz data alem de `occurredAt`, a hora do envio (FR-002, D6).
"""

from __future__ import annotations

import pytest
from contract_schemas import assert_asyncapi_payload, assert_asyncapi_schema

from chat_api.api.schemas.presence import presence_updated_event


def test_presence_updated_valida_com_os_tres_estados() -> None:
    event = presence_updated_event({"u-1": "online", "u-2": "away", "u-3": "hidden"})
    assert_asyncapi_payload(event, "presenceUpdated")
    assert_asyncapi_schema(event, "PresenceUpdatedEvent")


def test_presence_updated_sem_data_alem_de_occurred_at() -> None:
    event = presence_updated_event({"u-1": "online"})
    assert set(event) == {"type", "eventId", "occurredAt", "data"}
    assert event["data"] == {"presences": [{"userId": "u-1", "status": "online"}]}


def test_estado_fora_do_enum_nao_valida() -> None:
    with pytest.raises(AssertionError):
        assert_asyncapi_schema(
            presence_updated_event({"u-1": "busy"}), "PresenceUpdatedEvent"
        )


@pytest.mark.parametrize("user_ids", [[], ["u-1"], [f"u-{i}" for i in range(100)]])
def test_presence_subscribe_valida(user_ids: list[str]) -> None:
    assert_asyncapi_payload(
        {"action": "presence.subscribe", "userIds": user_ids}, "presenceSubscribe"
    )


def test_presence_subscribe_com_101_nao_valida() -> None:
    with pytest.raises(AssertionError):
        assert_asyncapi_schema(
            {"action": "presence.subscribe", "userIds": [f"u-{i}" for i in range(101)]},
            "PresenceSubscribeMessage",
        )
