"""Presenca entre duas instancias do chat-api no mesmo banco (SPEC-027, T021; cenario
1.3, FR-006; pesquisa R2 a R4).

O colega conecta na instancia A, e quem assina esta na B. A queda de A, sem batimento, e
simulada vencendo as linhas dela; o desligamento ordenado poe as linhas em carencia, e a
reconexao na B dentro dela nao gera evento. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, FakeStructure, FakeUsers
from chat_database import requires_postgres
from chat_presence import (
    connect_as,
    expire_instance,
    next_presence,
    no_event,
    presence_app,
    rows,
    subscribe,
    sweep_after_grace,
    wait_rows,
)
from chat_realtime import add_active_member, wait_listening
from sqlalchemy import Engine

pytestmark = requires_postgres


@pytest.fixture
def two(clean_engine: Engine) -> Iterator[tuple[ChatTestApp, ChatTestApp]]:
    users, structure = FakeUsers(), FakeStructure()
    for user_id in ("u-1", "u-2"):
        users.put(user_id)
        add_active_member(clean_engine, user_id)
    a = presence_app(clean_engine, users, structure)
    b = presence_app(clean_engine, users, structure)
    with a.client, b.client:
        wait_listening(a)
        wait_listening(b)
        yield a, b


def test_online_e_ausente_entre_instancias(
    two: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, b = two
    with connect_as(b, "u-1") as viewer:
        subscribe(viewer, "u-2")
        assert next_presence(viewer) == {"u-2": "away"}
        with connect_as(a, "u-2"):
            assert next_presence(viewer) == {"u-2": "online"}
        wait_rows(clean_engine, "u-2", open_rows=0)
        sweep_after_grace(b)
        assert next_presence(viewer) == {"u-2": "away"}


def test_instancia_que_cai_sem_batimento_vence_sozinha(
    two: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, b = two
    with connect_as(b, "u-1") as viewer, connect_as(a, "u-2"):
        wait_rows(clean_engine, "u-2", open_rows=1)
        subscribe(viewer, "u-2")
        assert next_presence(viewer) == {"u-2": "online"}
        # A instancia A "caiu": as linhas dela nao sao renovadas e vencem.
        expire_instance(clean_engine, a.realtime.presence.instance_id)
        assert b.realtime.presence.sweep() == 1
        assert next_presence(viewer) == {"u-2": "away"}


def test_batimento_mantem_as_linhas_da_instancia_validas(
    two: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, _ = two
    with connect_as(a, "u-2"):
        wait_rows(clean_engine, "u-2", open_rows=1)
        expire_instance(clean_engine, a.realtime.presence.instance_id)
        a.realtime.presence.heartbeat()
        assert [row["valid"] for row in rows(clean_engine, "u-2")] == [True]


def test_desligamento_ordenado_e_reconexao_na_outra_sem_evento(
    two: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, b = two
    with connect_as(b, "u-1") as viewer, connect_as(a, "u-2"):
        wait_rows(clean_engine, "u-2", open_rows=1)
        subscribe(viewer, "u-2")
        assert next_presence(viewer) == {"u-2": "online"}
        # Reimplantacao: as linhas de A vao a carencia antes de fechar.
        a.realtime.presence.shutdown()
        assert [row["is_open"] for row in rows(clean_engine, "u-2")] == [False]
        with connect_as(b, "u-2", session_id="sessao-2"):
            wait_rows(clean_engine, "u-2", open_rows=1)
            sweep_after_grace(b)
            no_event(viewer)
