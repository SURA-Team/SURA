"""Contrato de `unreadCount` e `mute` na lista e no detalhe, de `getChatUnreadSummary` e
do evento `notificationState.updated` (SPEC-028, T007; pesquisa R2 e R3)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_notifications import (
    UNREAD_SUMMARY,
    detail,
    list_item,
    mute,
    read,
    send,
    unread_summary,
)
from chat_realtime import create_group
from contract_schemas import assert_asyncapi_schema, assert_openapi_schema
from sqlalchemy import Engine

from chat_api.api.schemas.notifications import notification_state_updated_event
from chat_api.application.notification_state_service import NotificationState
from chat_api.domain.mute import ConversationMute, MuteDuration

pytestmark = requires_postgres


def _seed(chat_app: ChatTestApp, engine: Engine) -> str:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    return create_group(engine, "u-1", "u-2")


def test_lista_e_detalhe_trazem_o_contador(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    for _ in range(3):
        send(chat_app, conversation_id, "u-2")

    item = list_item(chat_app, conversation_id, "u-1")
    data = detail(chat_app, conversation_id, "u-1")

    assert item is not None
    assert_openapi_schema(item, "ConversationSummary")
    assert_openapi_schema(data, "Conversation")
    assert item["unreadCount"] == data["unreadCount"] == 3
    assert "mute" not in item and "mute" not in data


def test_silencio_vigente_vai_na_lista_e_no_detalhe(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    assert mute(chat_app, conversation_id, "u-1", "oneWeek").status_code == 200
    assert mute(chat_app, conversation_id, "u-2", "always").status_code == 200

    item = list_item(chat_app, conversation_id, "u-1")
    data = detail(chat_app, conversation_id, "u-2")

    assert item is not None
    assert_openapi_schema(item, "ConversationSummary")
    assert_openapi_schema(data, "Conversation")
    assert item["mute"]["duration"] == "oneWeek"
    assert set(item["mute"]) == {"duration", "until"}
    assert data["mute"] == {"duration": "always"}


def test_total_de_nao_lidas(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    send(chat_app, conversation_id, "u-2")

    response = unread_summary(chat_app, "u-1")

    assert response.status_code == 200
    body = response.json()
    assert body == {"success": True, "data": {"unreadTotal": 1}}
    assert_openapi_schema(body["data"], "UnreadSummary")


def test_total_exige_autenticacao_e_nao_aceita_parametro(chat_app: ChatTestApp) -> None:
    without_token = chat_app.client.get(UNREAD_SUMMARY)
    unknown = chat_app.client.get(UNREAD_SUMMARY, params={"x": "1"}, headers=token("u-1"))

    assert without_token.status_code == 401
    assert without_token.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert unknown.status_code == 400
    assert unknown.json()["error"]["code"] == "VALIDATION_ERROR"


def test_evento_notification_state_updated_confere_com_o_contrato() -> None:
    until = datetime(2026, 12, 10, 21, 31, tzinfo=UTC)
    muted = notification_state_updated_event(
        NotificationState(
            conversation_id="conv-2",
            unread_count=2,
            last_read_seq=40,
            mute=ConversationMute(MuteDuration.EIGHT_HOURS, until),
            unread_total=1,
        )
    )
    not_muted = notification_state_updated_event(
        NotificationState("conv-2", 0, 42, None, 0)
    )
    always = notification_state_updated_event(
        NotificationState("conv-2", 0, 42, ConversationMute(MuteDuration.ALWAYS, None), 0)
    )

    for event in (muted, not_muted, always):
        assert_asyncapi_schema(event, "NotificationStateUpdatedEvent")
    assert muted["data"]["mute"] == {"duration": "eightHours", "until": "2026-12-10T21:31:00Z"}
    assert "mute" not in not_muted["data"]
    assert always["data"]["mute"] == {"duration": "always"}


def test_leitura_zera_o_contador_da_linha(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    last = send(chat_app, conversation_id, "u-2")

    read(chat_app, conversation_id, "u-1", last["seq"])

    item = list_item(chat_app, conversation_id, "u-1")
    assert item is not None
    assert item["unreadCount"] == 0
    # O silêncio de 8 horas fica com o prazo de 8 horas, pelo relógio do servidor.
    response = mute(chat_app, conversation_id, "u-1")
    until = datetime.fromisoformat(response.json()["data"]["until"])
    assert abs(until - (datetime.now(UTC) + timedelta(hours=8))) < timedelta(minutes=1)
