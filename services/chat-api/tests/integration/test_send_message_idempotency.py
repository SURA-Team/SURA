"""Uma gravacao por mensagem (SPEC-024, T056; cenario 3.3, FR-004, SC-003; pesquisa R4).

O mesmo `clientMessageId` reenviado responde 200 com a mesma mensagem, sem gravar de novo
nem enviar outro evento; dois envios simultaneos com o mesmo `clientMessageId` gravam uma
vez; o mesmo `clientMessageId` com outro texto ou outra conversa responde 409
`MESSAGE_CLIENT_ID_CONFLICT`. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from chat_app import ChatTestApp, FakeFiles, FakeStructure, FakeUsers, token
from chat_database import requires_postgres
from chat_realtime import connect, create_group, receive_json_within, unit_of_work
from sqlalchemy import Engine, text

from chat_api.application.message_service import MessageService
from chat_api.application.profile_resolver import FreshUserLookup, ProfileResolver
from chat_api.domain.permissions import Principal

pytestmark = requires_postgres


def _send(app: ChatTestApp, conversation_id: str, client_id: str, body: str = "oi") -> Any:
    return app.client.post(
        f"/api/v1/chat/conversations/{conversation_id}/messages",
        json={"clientMessageId": client_id, "body": body},
        headers=token("u-1"),
    )


def _count(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM messages")).scalar_one()


def test_reenvio_responde_200_sem_gravar_nem_enviar_outro_evento(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2"):
        realtime_app.users.put(user_id)
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    client_id = str(uuid.uuid4())

    with connect(realtime_app, "u-2") as member:
        first = _send(realtime_app, conversation_id, client_id)
        again = _send(realtime_app, conversation_id, client_id)
        other = _send(realtime_app, conversation_id, str(uuid.uuid4()), "outra")

        assert (first.status_code, again.status_code, other.status_code) == (201, 200, 201)
        assert again.json()["data"] == first.json()["data"]
        # O proximo evento depois do primeiro e o da outra mensagem, nao uma repeticao.
        assert receive_json_within(member)["data"]["message"]["seq"] == 1
        assert receive_json_within(member)["data"]["message"]["seq"] == 2
    assert _count(clean_engine) == 2


def test_dois_envios_simultaneos_gravam_uma_vez(clean_engine: Engine) -> None:
    users = FakeUsers()
    for user_id in ("u-1", "u-2"):
        users.put(user_id)
    profiles = ProfileResolver(users=users, structure=FakeStructure(), files=FakeFiles())
    service = MessageService(unit_of_work(clean_engine), FreshUserLookup(users, profiles), profiles)
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    client_id = str(uuid.uuid4())

    def send(_: int) -> tuple[bool, str]:
        result = service.send_message(
            Principal(user_id="u-1", permissions=()),
            conversation_id,
            client_id,
            "toque duplo",
            access_token=None,
            correlation_id=None,
        )
        return result.created, result.view.message.id

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(send, range(4)))

    assert sorted(created for created, _ in results) == [False, False, False, True]
    assert len({message_id for _, message_id in results}) == 1
    assert _count(clean_engine) == 1


def test_mesmo_client_id_com_outro_texto_ou_conversa_responde_409(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2"):
        chat_app.users.put(user_id)
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    other_conversation = create_group(clean_engine, "u-1", "u-2", name="Outro")
    client_id = str(uuid.uuid4())
    assert _send(chat_app, conversation_id, client_id, "primeiro").status_code == 201

    for response in (
        _send(chat_app, conversation_id, client_id, "texto diferente"),
        _send(chat_app, other_conversation, client_id, "primeiro"),
    ):
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "MESSAGE_CLIENT_ID_CONFLICT"
    assert _count(clean_engine) == 1
