"""Apoio aos testes de presenca (SPEC-027).

Os tempos sao encurtados ou alongados por `PRESENCE_SETTINGS`: a carencia e curta, e o
batimento e a varredura so rodam quando o teste chama `heartbeat` e `sweep`, para o
resultado nao depender do relogio. A queda de uma instancia e simulada vencendo as
linhas dela no banco.
"""

from __future__ import annotations

import time
from typing import Any

from chat_app import ChatTestApp, FakeStructure, FakeUsers, build_chat_app, jwt_headers
from chat_database import postgres_url
from chat_realtime import TICKETS, realtime_path, receive_json_within
from sqlalchemy import Engine, text
from starlette.testclient import WebSocketTestSession

GRACE_SECONDS = 0.3
PRESENCE_SETTINGS: dict[str, Any] = {
    "presence_heartbeat_seconds": 1000.0,
    "presence_ttl_seconds": 2000.0,
    "presence_grace_seconds": GRACE_SECONDS,
    "presence_sweep_seconds": 1000.0,
}
QUIET_SECONDS = 0.6


def presence_app(
    engine: Engine,
    users: FakeUsers | None = None,
    structure: FakeStructure | None = None,
) -> ChatTestApp:
    return build_chat_app(
        engine,
        realtime=True,
        database_url=postgres_url(),
        users=users,
        structure=structure,
        settings_overrides=PRESENCE_SETTINGS,
    )


def connect_as(
    app: ChatTestApp, user_id: str, *permissions: str, session_id: str = "sessao-1"
) -> WebSocketTestSession:
    response = app.client.post(
        TICKETS, headers=jwt_headers(user_id, *permissions, session_id=session_id)
    )
    assert response.status_code == 201, response.text
    return app.client.websocket_connect(realtime_path(response.json()["data"]["url"]))


def subscribe(websocket: WebSocketTestSession, *user_ids: str) -> None:
    websocket.send_json({"action": "presence.subscribe", "userIds": list(user_ids)})


def next_presence(websocket: WebSocketTestSession) -> dict[str, str]:
    """O proximo `presence.updated`, como `userId -> status`."""

    event = receive_json_within(websocket)
    assert event["type"] == "presence.updated", event
    return {item["userId"]: item["status"] for item in event["data"]["presences"]}


def no_event(websocket: WebSocketTestSession, seconds: float = QUIET_SECONDS) -> None:
    """Falha se algum evento chegar no prazo."""

    try:
        event = receive_json_within(websocket, seconds)
    except TimeoutError:
        return
    raise AssertionError(f"evento inesperado: {event}")


def rows(engine: Engine, user_id: str) -> list[dict[str, Any]]:
    with engine.connect() as connection:
        return [
            dict(row._mapping)
            for row in connection.execute(
                text(
                    "SELECT connection_id, instance_id, is_open, expires_at > now() AS valid"
                    " FROM chat_presence_connections WHERE user_id = :u"
                ),
                {"u": user_id},
            )
        ]


def wait_rows(
    engine: Engine, user_id: str, *, open_rows: int, seconds: float = 5.0
) -> None:
    """Espera a abertura gravar a linha (ela vem logo depois do `accept`)."""

    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if sum(1 for row in rows(engine, user_id) if row["is_open"]) == open_rows:
            return
        time.sleep(0.02)
    raise AssertionError(
        f"esperava {open_rows} linhas abertas: {rows(engine, user_id)}"
    )


def sweep_after_grace(app: ChatTestApp) -> int:
    time.sleep(GRACE_SECONDS + 0.1)
    return app.realtime.presence.sweep()


def expire_instance(engine: Engine, instance_id: str) -> None:
    """Simula a instancia que caiu sem batimento: as linhas dela vencem."""

    with engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE chat_presence_connections SET expires_at = now() - interval '1 second'"
                " WHERE instance_id = :i"
            ),
            {"i": instance_id},
        )
