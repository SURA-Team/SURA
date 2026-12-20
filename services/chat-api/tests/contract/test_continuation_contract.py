"""Contrato de `authorizeConversationContinuation` (SPEC-023, T053; DEC-015 q5).

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_realtime import create_group
from sqlalchemy import Engine

pytestmark = requires_postgres

BASE = "/api/v1/chat/conversations"
RESTRICTED = "chat.restrictedProfile.apply"


def _direct(chat_app: ChatTestApp) -> str:
    chat_app.users.put("a")
    chat_app.users.put("rh", chat_permissions=[RESTRICTED])
    response = chat_app.client.post(
        "/api/v1/chat/direct-conversations", json={"userId": "a"}, headers=token("rh", RESTRICTED)
    )
    assert response.status_code == 201
    return response.json()["data"]["id"]


def test_autoriza_com_204_e_repetir_e_idempotente(chat_app: ChatTestApp) -> None:
    conversation_id = _direct(chat_app)

    for _ in range(2):
        response = chat_app.client.post(
            f"{BASE}/{conversation_id}/continuation", headers=token("rh", RESTRICTED)
        )
        assert response.status_code == 204
        assert response.content == b""


def test_sem_perfil_restrito_responde_403(chat_app: ChatTestApp) -> None:
    conversation_id = _direct(chat_app)

    response = chat_app.client.post(f"{BASE}/{conversation_id}/continuation", headers=token("a"))

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {"requiredPermission": RESTRICTED}


def test_quem_nao_participa_responde_404(chat_app: ChatTestApp) -> None:
    conversation_id = _direct(chat_app)

    for target in (conversation_id, str(uuid.uuid4())):
        response = chat_app.client.post(
            f"{BASE}/{target}/continuation", headers=token("outra", RESTRICTED)
        )
        assert response.status_code == 404


def test_grupo_responde_409(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    chat_app.users.put("rh", chat_permissions=[RESTRICTED])
    chat_app.users.put("a")
    group_id = create_group(clean_engine, "rh", "a")

    response = chat_app.client.post(
        f"{BASE}/{group_id}/continuation", headers=token("rh", RESTRICTED)
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"


def test_sem_token_responde_401(chat_app: ChatTestApp) -> None:
    assert chat_app.client.post(f"{BASE}/{uuid.uuid4()}/continuation").status_code == 401
