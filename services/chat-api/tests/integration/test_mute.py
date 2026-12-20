"""Silenciar uma conversa (SPEC-028, T017; cenários 3.1, 3.5 e 3.6; pesquisa R1; decisão
D1; DEC-006 q3).

- 3.1: os três períodos, com o prazo pelo relógio do servidor, na lista e no detalhe;
- silenciar de novo substitui o silêncio anterior, sem segunda linha;
- 3.5: o prazo vencido deixa de valer sem ação, e a conversa volta ao total;
- 3.6: tirar o silêncio vale na hora;
- quem sai e volta à conversa volta sem silêncio.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_notifications import (
    detail,
    expire_mute,
    leave,
    list_item,
    mute,
    mute_rows,
    send,
    unmute,
    unread_total,
)
from chat_realtime import add_member, create_group, db_now
from sqlalchemy import Engine

pytestmark = requires_postgres


@pytest.fixture
def app(chat_app: ChatTestApp) -> ChatTestApp:
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id)
    return chat_app


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value)


@pytest.mark.parametrize(
    ("duration", "interval"),
    [("eightHours", timedelta(hours=8)), ("oneWeek", timedelta(days=7)), ("always", None)],
)
def test_cenario_3_1_silencia_pelo_periodo_escolhido(
    app: ChatTestApp, clean_engine: Engine, duration: str, interval: timedelta | None
) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    before = db_now(clean_engine)

    response = mute(app, conversation_id, "u-1", duration)

    after = db_now(clean_engine)
    data = response.json()["data"]
    assert data["duration"] == duration
    if interval is None:
        assert "until" not in data
    else:
        assert before + interval <= _parse(data["until"]) <= after + interval
    # A indicação "silenciada até …" vem do mesmo silêncio na lista e no detalhe.
    item = list_item(app, conversation_id, "u-1")
    assert item is not None
    assert item["mute"] == data
    assert detail(app, conversation_id, "u-1")["mute"] == data
    # Só para quem silenciou.
    assert "mute" not in detail(app, conversation_id, "u-2")


def test_silenciar_de_novo_substitui(app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    mute(app, conversation_id, "u-1", "always")

    replaced = mute(app, conversation_id, "u-1", "eightHours").json()["data"]

    assert mute_rows(clean_engine) == 1
    assert detail(app, conversation_id, "u-1")["mute"] == replaced
    assert replaced["duration"] == "eightHours"


def test_cenario_3_5_prazo_vencido_deixa_de_valer(app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    mute(app, conversation_id, "u-1", "eightHours")
    send(app, conversation_id, "u-2")
    assert unread_total(app, "u-1") == 0

    expire_mute(clean_engine, conversation_id, "u-1")

    assert "mute" not in detail(app, conversation_id, "u-1")
    item = list_item(app, conversation_id, "u-1")
    assert item is not None and "mute" not in item
    assert unread_total(app, "u-1") == 1
    # O vencido é substituído pelo próximo silêncio.
    assert mute(app, conversation_id, "u-1", "oneWeek").status_code == 200
    assert mute_rows(clean_engine) == 1
    assert unread_total(app, "u-1") == 0


def test_cenario_3_6_tirar_o_silencio_vale_na_hora(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    mute(app, conversation_id, "u-1", "always")
    send(app, conversation_id, "u-2")
    assert unread_total(app, "u-1") == 0

    assert unmute(app, conversation_id, "u-1").status_code == 204

    assert "mute" not in detail(app, conversation_id, "u-1")
    assert unread_total(app, "u-1") == 1
    assert mute_rows(clean_engine) == 0


def test_quem_sai_e_volta_comeca_sem_silencio(app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2", "u-3")
    mute(app, conversation_id, "u-3", "always")
    leave(app, conversation_id, "u-3")

    add_member(clean_engine, conversation_id, "u-3")
    send(app, conversation_id, "u-2")

    assert "mute" not in detail(app, conversation_id, "u-3")
    assert unread_total(app, "u-3") == 1
