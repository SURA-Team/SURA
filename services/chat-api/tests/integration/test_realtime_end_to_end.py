"""Ponta a ponta pelo gateway local no Compose (SPEC-024, T032; ADR-043, item 2).

Ticket, conexao, envio por `sendMessage` e evento recebido no socket; o mesmo ticket
recusado na segunda conexao; `ping` respondido com `pong`. Passa pelo gateway de verdade,
com o *upgrade* de WebSocket do `nginx.conf`, e pela Auth API de verdade.

Roda so com o ambiente local no ar (ADR-022) e estas variaveis:

- `CHAT_E2E_GATEWAY_URL`: endereco do gateway local, ex.: `http://localhost:8080`;
- `CHAT_E2E_ACCESS_TOKEN`: access token de um colaborador ativo, obtido pelo login;
- `CHAT_E2E_CONVERSATION_ID`: uma conversa de que esse colaborador participa e em que
  ele publica (grupo, por exemplo).
"""

from __future__ import annotations

import importlib.util
import json
import os
import uuid

import httpx
import pytest

GATEWAY_ENV = "CHAT_E2E_GATEWAY_URL"
TOKEN_ENV = "CHAT_E2E_ACCESS_TOKEN"
CONVERSATION_ENV = "CHAT_E2E_CONVERSATION_ID"
TIMEOUT_SECONDS = 10

pytestmark = pytest.mark.skipif(
    not all(os.environ.get(name) for name in (GATEWAY_ENV, TOKEN_ENV, CONVERSATION_ENV)),
    reason=f"Defina {GATEWAY_ENV}, {TOKEN_ENV} e {CONVERSATION_ENV} com o Compose no ar.",
)


def test_ticket_conexao_envio_e_evento_pelo_gateway() -> None:
    from websockets.exceptions import InvalidStatus
    from websockets.sync.client import connect

    base = os.environ[GATEWAY_ENV].rstrip("/")
    headers = {"Authorization": f"Bearer {os.environ[TOKEN_ENV]}"}
    conversation_id = os.environ[CONVERSATION_ENV]

    with httpx.Client(base_url=base, headers=headers, timeout=TIMEOUT_SECONDS) as client:
        ticket = client.post("/api/v1/chat/realtime/tickets")
        assert ticket.status_code == 201, ticket.text
        assert ticket.headers["Cache-Control"] == "no-store"
        url = ticket.json()["data"]["url"]

        with connect(url, open_timeout=TIMEOUT_SECONDS) as websocket:
            websocket.send(json.dumps({"action": "ping"}))
            assert json.loads(websocket.recv(timeout=TIMEOUT_SECONDS)) == {"type": "pong"}

            client_id = str(uuid.uuid4())
            sent = client.post(
                f"/api/v1/chat/conversations/{conversation_id}/messages",
                json={"clientMessageId": client_id, "body": "Teste de ponta a ponta"},
            )
            assert sent.status_code == 201, sent.text

            event = json.loads(websocket.recv(timeout=TIMEOUT_SECONDS))
            assert event["type"] == "message.created"
            assert event["data"]["message"]["id"] == sent.json()["data"]["id"]
            assert event["data"]["message"]["clientMessageId"] == client_id

            # O mesmo ticket nao abre uma segunda conexao.
            with pytest.raises(InvalidStatus) as refused:
                connect(url, open_timeout=TIMEOUT_SECONDS)
            assert refused.value.response.status_code == 401


# --- SPEC-031 (T031; cenario 1.1, FR-007) ---------------------------------------------

PEER_TOKEN_ENV = "CHAT_E2E_PEER_ACCESS_TOKEN"


@pytest.mark.skipif(
    not os.environ.get(PEER_TOKEN_ENV),
    reason=(
        f"Defina {PEER_TOKEN_ENV}: access token de outro colaborador ativo que participa "
        f"da conversa de {CONVERSATION_ENV}."
    ),
)
@pytest.mark.skipif(
    importlib.util.find_spec("chat_api.application.message_change_service") is None,
    reason="Espera a T037 (edit_message) e a rota PATCH da T038, que esperam o merge do #206.",
)
def test_edicao_de_a_chega_a_conexao_de_b_como_message_updated() -> None:
    from websockets.sync.client import connect

    base = os.environ[GATEWAY_ENV].rstrip("/")
    author = {"Authorization": f"Bearer {os.environ[TOKEN_ENV]}"}
    peer = {"Authorization": f"Bearer {os.environ[PEER_TOKEN_ENV]}"}
    conversation_id = os.environ[CONVERSATION_ENV]
    messages = f"/api/v1/chat/conversations/{conversation_id}/messages"

    with httpx.Client(base_url=base, timeout=TIMEOUT_SECONDS) as client:
        ticket = client.post("/api/v1/chat/realtime/tickets", headers=peer)
        assert ticket.status_code == 201, ticket.text

        with connect(ticket.json()["data"]["url"], open_timeout=TIMEOUT_SECONDS) as websocket:
            sent = client.post(
                messages,
                json={"clientMessageId": str(uuid.uuid4()), "body": "Texto original"},
                headers=author,
            )
            assert sent.status_code == 201, sent.text
            message_id = sent.json()["data"]["id"]
            created = json.loads(websocket.recv(timeout=TIMEOUT_SECONDS))
            assert (created["type"], created["data"]["message"]["id"]) == (
                "message.created",
                message_id,
            )

            edited = client.patch(
                f"{messages}/{message_id}", json={"body": "Texto editado"}, headers=author
            )
            assert edited.status_code == 200, edited.text

            # B recebe a mensagem como ficou, sem nova busca.
            event = json.loads(websocket.recv(timeout=TIMEOUT_SECONDS))
            assert event["type"] == "message.updated"
            message = event["data"]["message"]
            assert (message["id"], message["body"]) == (message_id, "Texto editado")
            assert "editedAt" in message
            # O prazo e o `clientMessageId` sao so do autor.
            assert "editableUntil" not in message
            assert "clientMessageId" not in message
