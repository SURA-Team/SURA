"""Presenca na inativacao e na reativacao (SPEC-027, T022; cenario 1.5; FR-004, FR-005).

`syncChatMember` com `inactive` apaga as linhas na mesma transacao, e quem assina recebe
`hidden`; a reativacao leva a ausente. Um batimento logo depois da inativacao nao faz o
colaborador reaparecer. Quem assina e e inativado deixa de receber presenca, porque a
SPEC-024 fecha a conexao dele. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, FakeUsers
from chat_database import requires_postgres
from chat_presence import (
    connect_as,
    next_presence,
    presence_app,
    rows,
    subscribe,
    wait_rows,
)
from chat_realtime import receive_json_within, wait_listening
from sqlalchemy import Engine
from starlette.testclient import WebSocketDisconnect

pytestmark = requires_postgres


@pytest.fixture
def app(clean_engine: Engine) -> Iterator[ChatTestApp]:
    users = FakeUsers()
    for user_id in ("u-1", "u-2", "u-3"):
        users.put(user_id)
    instance = presence_app(clean_engine, users)
    with instance.client:
        wait_listening(instance)
        for user_id in ("u-1", "u-2", "u-3"):
            _sync(instance, user_id, "active", "2026-12-18T10:00:00Z")
        yield instance


def _sync(app: ChatTestApp, user_id: str, status: str, at: str) -> None:
    response = app.client.put(
        f"/api/v1/chat/members/{user_id}",
        json={"status": status, "propertyId": None, "effectiveAt": at},
    )
    assert response.status_code == 204, response.text


def test_inativacao_apaga_as_linhas_e_quem_assina_recebe_hidden(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    with connect_as(app, "u-1") as viewer, connect_as(app, "u-2"):
        wait_rows(clean_engine, "u-2", open_rows=1)
        subscribe(viewer, "u-2")
        assert next_presence(viewer) == {"u-2": "online"}
        _sync(app, "u-2", "inactive", "2026-12-18T11:00:00Z")
        assert next_presence(viewer) == {"u-2": "hidden"}
        # Um batimento antes de a conexao fechar nao faz o colaborador reaparecer.
        app.realtime.presence.heartbeat()
        subscribe(viewer, "u-2")
        assert next_presence(viewer) == {"u-2": "hidden"}
    assert all(
        not row["is_open"] or not row["valid"] for row in rows(clean_engine, "u-2")
    )


def test_fora_de_chat_members_e_hidden(app: ChatTestApp) -> None:
    with connect_as(app, "u-1") as viewer:
        subscribe(viewer, "desconhecido")
        assert next_presence(viewer) == {"desconhecido": "hidden"}


def test_reativacao_leva_a_ausente(app: ChatTestApp) -> None:
    _sync(app, "u-2", "inactive", "2026-12-18T11:00:00Z")
    with connect_as(app, "u-1") as viewer:
        subscribe(viewer, "u-2")
        assert next_presence(viewer) == {"u-2": "hidden"}
        _sync(app, "u-2", "active", "2026-12-18T12:00:00Z")
        assert next_presence(viewer) == {"u-2": "away"}


def test_quem_assina_e_e_inativado_deixa_de_receber(app: ChatTestApp) -> None:
    with connect_as(app, "u-1") as viewer:
        subscribe(viewer, "u-3")
        assert next_presence(viewer) == {"u-3": "away"}
        _sync(app, "u-1", "inactive", "2026-12-18T11:00:00Z")
        assert receive_json_within(viewer)["type"] == "connection.closing"
        with pytest.raises(WebSocketDisconnect):
            receive_json_within(viewer)
    assert not app.realtime.registry.has_presence_subscribers("u-3")
