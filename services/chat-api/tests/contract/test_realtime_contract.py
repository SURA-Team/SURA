"""Contrato de `createRealtimeTicket` e da abertura da conexao (SPEC-024, T027; ADR-043,
item 2): o ticket valido abre; ausente, vencido ou ja usado recusa o *handshake* com HTTP
401, sem aceitar a conexao."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from chat_app import REALTIME_PUBLIC_URL, ChatTestApp, jwt_headers, token
from chat_database import requires_postgres
from chat_realtime import TICKETS, open_ticket, realtime_path, receive_json_within
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine, text
from starlette.testclient import WebSocketDenialResponse

from chat_api.domain.member import MemberState, MemberStatus
from chat_api.domain.realtime import hash_ticket

pytestmark = requires_postgres

REALTIME = "/api/v1/chat/realtime"


def test_ticket_tem_o_formato_do_contrato_e_nao_vai_a_cache(realtime_app: ChatTestApp) -> None:
    response = realtime_app.client.post(TICKETS, headers=jwt_headers("u-1", expires_in_seconds=600))

    assert response.status_code == 201
    assert response.headers["Cache-Control"] == "no-store"
    assert_openapi_schema(response.json()["data"], "RealtimeTicket")
    data = response.json()["data"]
    assert data["url"] == f"{REALTIME_PUBLIC_URL}?ticket={data['ticket']}"
    expires_at = datetime.fromisoformat(data["expiresAt"])
    connection_expires_at = datetime.fromisoformat(data["connectionExpiresAt"])
    now = datetime.now(UTC)
    assert timedelta(seconds=55) < expires_at - now <= timedelta(seconds=60)
    # O prazo da conexao e o `exp` do access token do pedido.
    assert timedelta(seconds=590) < connection_expires_at - now <= timedelta(seconds=600)


def test_banco_guarda_so_o_resumo_do_ticket(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    ticket = open_ticket(realtime_app, "u-1")["ticket"]

    with clean_engine.connect() as connection:
        hashes = list(connection.execute(text("SELECT ticket_hash FROM realtime_tickets")).scalars())
    assert hashes == [hash_ticket(ticket)]


def test_ticket_sem_sessao_ou_sem_token_responde_401(realtime_app: ChatTestApp) -> None:
    # O token de teste sem formato JWT nao tem `sessionId` nem `exp`.
    for headers in (token("u-1"), {}, {"Authorization": "Bearer recusado"}):
        response = realtime_app.client.post(TICKETS, headers=headers)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_colaborador_inativo_no_chat_nao_recebe_ticket(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    from chat_realtime import now, unit_of_work

    with unit_of_work(clean_engine)() as repos:
        repos.members.save("u-1", MemberState(MemberStatus.INACTIVE, None, now()), now())

    response = realtime_app.client.post(TICKETS, headers=jwt_headers("u-1"))

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"


def test_ticket_valido_abre_e_ping_recebe_pong(realtime_app: ChatTestApp) -> None:
    path = realtime_path(open_ticket(realtime_app, "u-1")["url"])

    with realtime_app.client.websocket_connect(path) as websocket:
        websocket.send_json({"action": "ping"})
        assert receive_json_within(websocket) == {"type": "pong"}


@pytest.mark.parametrize("ticket", ["", "?ticket=", "?ticket=desconhecido"])
def test_ticket_ausente_ou_desconhecido_recusa_com_401(
    realtime_app: ChatTestApp, ticket: str
) -> None:
    with (
        pytest.raises(WebSocketDenialResponse) as denial,
        realtime_app.client.websocket_connect(REALTIME + ticket),
    ):
        pass

    assert denial.value.status_code == 401
    assert denial.value.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_ticket_ja_usado_recusa_a_segunda_conexao(realtime_app: ChatTestApp) -> None:
    path = realtime_path(open_ticket(realtime_app, "u-1")["url"])

    with (
        realtime_app.client.websocket_connect(path),
        pytest.raises(WebSocketDenialResponse) as denial,
        realtime_app.client.websocket_connect(path),
    ):
        pass

    assert denial.value.status_code == 401


def test_ticket_vencido_recusa_com_401(realtime_app: ChatTestApp, clean_engine: Engine) -> None:
    path = realtime_path(open_ticket(realtime_app, "u-1")["url"])
    with clean_engine.begin() as connection:
        connection.execute(
            text("UPDATE realtime_tickets SET expires_at = now() - interval '1 second'")
        )

    with (
        pytest.raises(WebSocketDenialResponse) as denial,
        realtime_app.client.websocket_connect(path),
    ):
        pass

    assert denial.value.status_code == 401
