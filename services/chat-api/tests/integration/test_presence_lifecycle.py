"""Ciclo de vida da presenca numa instancia (SPEC-027, T020; cenarios 1.1 a 1.3 e 2.1;
FR-001, FR-006; casos de borda da queda rapida e dos dois aparelhos).

Tempos curtos: carencia de 0,3 s, e a varredura roda quando o teste chama. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, FakeUsers
from chat_database import requires_postgres
from chat_presence import (
    connect_as,
    next_presence,
    no_event,
    presence_app,
    subscribe,
    sweep_after_grace,
    wait_rows,
)
from chat_realtime import add_active_member, wait_listening
from sqlalchemy import Engine

pytestmark = requires_postgres

COLLEAGUES = ["u-2", "u-3", "u-4", "u-5", "u-6"]


@pytest.fixture
def app(clean_engine: Engine) -> Iterator[ChatTestApp]:
    users = FakeUsers()
    for user_id in ["u-1", *COLLEAGUES]:
        users.put(user_id)
        add_active_member(clean_engine, user_id)
    instance = presence_app(clean_engine, users)
    with instance.client:
        wait_listening(instance)
        yield instance


def test_colega_conectado_aparece_online(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    # Cenario 1.1.
    with connect_as(app, "u-2"), connect_as(app, "u-1") as viewer:
        wait_rows(clean_engine, "u-2", open_rows=1)
        subscribe(viewer, "u-2")
        assert next_presence(viewer) == {"u-2": "online"}


def test_colega_sem_conexao_aparece_ausente(app: ChatTestApp) -> None:
    # Cenario 1.2.
    with connect_as(app, "u-1") as viewer:
        subscribe(viewer, "u-2")
        assert next_presence(viewer) == {"u-2": "away"}


def test_fechamento_vira_ausente_sem_nova_assinatura(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    # Cenario 1.3: troca sem atualizar a tela, depois da carencia e da varredura.
    with connect_as(app, "u-1") as viewer:
        with connect_as(app, "u-2"):
            wait_rows(clean_engine, "u-2", open_rows=1)
            subscribe(viewer, "u-2")
            assert next_presence(viewer) == {"u-2": "online"}
        no_event(viewer, 0.2)
        # O cliente de teste encerra a conexao cancelando o servidor: espera o fechamento
        # gravar a carencia antes de varrer.
        wait_rows(clean_engine, "u-2", open_rows=0)
        assert sweep_after_grace(app) == 1
        assert next_presence(viewer) == {"u-2": "away"}


def test_abertura_avisa_quem_ja_assina(app: ChatTestApp, clean_engine: Engine) -> None:
    with connect_as(app, "u-1") as viewer:
        subscribe(viewer, "u-2")
        assert next_presence(viewer) == {"u-2": "away"}
        with connect_as(app, "u-2"):
            assert next_presence(viewer) == {"u-2": "online"}


def test_reconexao_dentro_da_carencia_nao_gera_evento(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    # FR-006 e caso de borda da queda rapida.
    with connect_as(app, "u-1") as viewer:
        with connect_as(app, "u-2"):
            wait_rows(clean_engine, "u-2", open_rows=1)
            subscribe(viewer, "u-2")
            assert next_presence(viewer) == {"u-2": "online"}
        with connect_as(app, "u-2", session_id="sessao-2"):
            wait_rows(clean_engine, "u-2", open_rows=1)
            sweep_after_grace(app)
            no_event(viewer)


def test_dois_aparelhos_fechar_um_nao_muda(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    # Caso de borda dos dois aparelhos.
    with connect_as(app, "u-1") as viewer, connect_as(app, "u-2"):
        with connect_as(app, "u-2", session_id="sessao-2"):
            wait_rows(clean_engine, "u-2", open_rows=2)
            subscribe(viewer, "u-2")
            assert next_presence(viewer) == {"u-2": "online"}
        wait_rows(clean_engine, "u-2", open_rows=1)
        sweep_after_grace(app)
        no_event(viewer)


def test_assinatura_de_cinco_colegas_devolve_cada_um(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    # Cenario 2.1, pelo servidor: varios colegas numa assinatura.
    with (
        connect_as(app, "u-2"),
        connect_as(app, "u-4"),
        connect_as(app, "u-1") as viewer,
    ):
        wait_rows(clean_engine, "u-2", open_rows=1)
        wait_rows(clean_engine, "u-4", open_rows=1)
        subscribe(viewer, *COLLEAGUES)
        assert next_presence(viewer) == {
            "u-2": "online",
            "u-3": "away",
            "u-4": "online",
            "u-5": "away",
            "u-6": "away",
        }


def test_assinatura_invalida_e_ignorada_sem_resposta(app: ChatTestApp) -> None:
    with connect_as(app, "u-1") as viewer:
        viewer.send_json({"action": "presence.subscribe", "userIds": ["u-2", "u-2"]})
        viewer.send_text("nao e json")
        no_event(viewer)
        viewer.send_json({"action": "ping"})
        assert viewer.receive_json() == {"type": "pong"}


def test_nova_assinatura_substitui_a_anterior(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    with connect_as(app, "u-1") as viewer:
        subscribe(viewer, "u-2")
        assert next_presence(viewer) == {"u-2": "away"}
        subscribe(viewer, "u-3")
        assert next_presence(viewer) == {"u-3": "away"}
        with connect_as(app, "u-2"):
            wait_rows(clean_engine, "u-2", open_rows=1)
            no_event(viewer)
