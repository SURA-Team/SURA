"""Contrato de `muteConversation` e `unmuteConversation` (SPEC-028, T016; DEC-006 q3).

200 com `ConversationMute`, 204 sem corpo, 400 com período desconhecido ou campo a mais,
401 sem token, 403 com a troca de senha pendente e 404 para quem não participa hoje.
"""

from __future__ import annotations

from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_notifications import CONVERSATIONS, leave, mute, unmute
from chat_realtime import create_group
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

from chat_api.api.dependencies import get_permission_resolver
from chat_api.application.ports.permission_resolver import PasswordChangeRequiredError

pytestmark = requires_postgres


def _seed(chat_app: ChatTestApp, engine: Engine) -> str:
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id)
    return create_group(engine, "u-1", "u-2")


def _error(response: Any, status: int, code: str) -> dict[str, Any]:
    assert response.status_code == status, response.text
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == code
    return body["error"]


@pytest.mark.parametrize("duration", ["eightHours", "oneWeek", "always"])
def test_silenciar_devolve_o_silencio(
    chat_app: ChatTestApp, clean_engine: Engine, duration: str
) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    response = mute(chat_app, conversation_id, "u-1", duration)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert_openapi_schema(body["data"], "ConversationMute")
    assert body["data"]["duration"] == duration
    assert ("until" in body["data"]) is (duration != "always")


def test_tirar_o_silencio_responde_204_sem_corpo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    assert mute(chat_app, conversation_id, "u-1").status_code == 200

    removed = unmute(chat_app, conversation_id, "u-1")
    again = unmute(chat_app, conversation_id, "u-1")

    for response in (removed, again):
        assert response.status_code == 204
        assert response.content == b""


@pytest.mark.parametrize(
    "body",
    [
        {"duration": "twoHours"},
        {},
        {"duration": "always", "extra": True},
        {"duration": None},
    ],
)
def test_periodo_invalido_responde_400(
    chat_app: ChatTestApp, clean_engine: Engine, body: dict[str, Any]
) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    response = chat_app.client.put(
        f"{CONVERSATIONS}/{conversation_id}/mute", json=body, headers=token("u-1")
    )

    _error(response, 400, "VALIDATION_ERROR")
    assert "twoHours" not in response.text


def test_sem_token_responde_401(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    path = f"{CONVERSATIONS}/{conversation_id}/mute"

    _error(
        chat_app.client.put(path, json={"duration": "always"}), 401, "AUTH_ACCESS_TOKEN_FAILED"
    )
    _error(chat_app.client.delete(path), 401, "AUTH_ACCESS_TOKEN_FAILED")


def test_troca_de_senha_pendente_responde_403(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    class PasswordChangeResolver:
        def resolve(self, access_token: str, correlation_id: str | None) -> object:
            raise PasswordChangeRequiredError

    chat_app.client.app.dependency_overrides[get_permission_resolver] = PasswordChangeResolver  # type: ignore[attr-defined]

    _error(mute(chat_app, conversation_id, "u-1"), 403, "AUTH_PASSWORD_CHANGE_REQUIRED")
    _error(unmute(chat_app, conversation_id, "u-1"), 403, "AUTH_PASSWORD_CHANGE_REQUIRED")
    _error(
        chat_app.client.get("/api/v1/chat/unread-summary", headers=token("u-1")),
        403,
        "AUTH_PASSWORD_CHANGE_REQUIRED",
    )


def test_quem_nao_participa_hoje_recebe_404(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    leave(chat_app, conversation_id, "u-2")

    for user_id in ("u-3", "u-2"):
        _error(mute(chat_app, conversation_id, user_id), 404, "CONVERSATION_NOT_FOUND")
        _error(unmute(chat_app, conversation_id, user_id), 404, "CONVERSATION_NOT_FOUND")
    for missing in ("nao-existe", "00000000-0000-4000-8000-0000000000ff"):
        _error(mute(chat_app, missing, "u-1"), 404, "CONVERSATION_NOT_FOUND")
