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
