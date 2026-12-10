"""Contrato de `syncChatMember` (`PUT /api/v1/chat/members/{userId}`; T032).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from typing import Any

import pytest
from chat_app import ChatTestApp
from chat_database import requires_postgres
from sqlalchemy import text
from sura_common.service_auth import ServiceTokenError

from chat_api.api.dependencies import get_chat_settings
from chat_api.api.internal_auth import get_service_token_verifier
from chat_api.settings import ChatSettings

pytestmark = requires_postgres

URL = "/api/v1/chat/members/user-1"
T1 = "2026-12-01T12:00:00Z"
T2 = "2026-12-01T13:00:00Z"


def _body(status: str = "active", property_id: str | None = "p-1", at: str = T1) -> dict[str, Any]:
    return {"status": status, "propertyId": property_id, "effectiveAt": at}


def _channels(chat_app: ChatTestApp, user_id: str = "user-1") -> list[tuple[str, str | None]]:
    with chat_app.session_factory() as session:
        rows = session.execute(
            text(
                "SELECT c.channel_kind, c.property_id FROM conversation_participants p"
                " JOIN conversations c ON c.id = p.conversation_id"
                " WHERE p.user_id = :u AND p.left_at IS NULL ORDER BY c.channel_kind"
            ),
            {"u": user_id},
        ).all()
    return [(row[0], row[1]) for row in rows]


def _assert_validation_error(response: Any, field: str | None, secret: str | None = None) -> None:
    assert response.status_code == 400
    body = response.json()
    assert body["success"] is False and body["error"]["code"] == "VALIDATION_ERROR"
    if field is not None:
        assert body["error"]["details"]["field"] == field
    if secret is not None:
        assert secret not in response.text


def test_ativo_com_propriedade_responde_204(chat_app: ChatTestApp) -> None:
    response = chat_app.client.put(URL, json=_body())
    assert response.status_code == 204
    assert response.content == b""
    assert _channels(chat_app) == [("general", None), ("property", "p-1")]


def test_ativo_sem_propriedade_responde_204(chat_app: ChatTestApp) -> None:
    response = chat_app.client.put(URL, json=_body(property_id=None))
    assert response.status_code == 204
    assert _channels(chat_app) == [("general", None)]


def test_inativo_responde_204(chat_app: ChatTestApp) -> None:
    chat_app.client.put(URL, json=_body())
    response = chat_app.client.put(URL, json=_body("inactive", None, T2))
    assert response.status_code == 204
    assert _channels(chat_app) == []


def test_inativo_com_propriedade_responde_400(chat_app: ChatTestApp) -> None:
    response = chat_app.client.put(URL, json=_body("inactive", "propriedade-secreta"))
    _assert_validation_error(response, "propertyId", "propriedade-secreta")


def test_campo_desconhecido_responde_400(chat_app: ChatTestApp) -> None:
    response = chat_app.client.put(URL, json={**_body(), "email": "segredo@exemplo.com"})
    _assert_validation_error(response, "email", "segredo@exemplo.com")


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"status": "active", "effectiveAt": T1}, "propertyId"),
        ({"status": "blocked", "propertyId": None, "effectiveAt": T1}, "status"),
        ({"status": "active", "propertyId": None, "effectiveAt": "2026-12-01T12:00:00"}, "effectiveAt"),
        ({"status": "active", "propertyId": "", "effectiveAt": T1}, "propertyId"),
        ({"status": "active", "propertyId": "x" * 65, "effectiveAt": T1}, "propertyId"),
    ],
)
def test_corpo_invalido_responde_400(
    chat_app: ChatTestApp, body: dict[str, Any], field: str
) -> None:
    _assert_validation_error(chat_app.client.put(URL, json=body), field)


def test_parametro_de_consulta_desconhecido_responde_400(chat_app: ChatTestApp) -> None:
    _assert_validation_error(chat_app.client.put(f"{URL}?x=1", json=_body()), "x")


def test_repeticao_e_idempotente(chat_app: ChatTestApp) -> None:
    for _ in range(3):
        assert chat_app.client.put(URL, json=_body()).status_code == 204
    assert _channels(chat_app) == [("general", None), ("property", "p-1")]
    with chat_app.session_factory() as session:
        periods = session.execute(
            text("SELECT count(*) FROM conversation_participants WHERE user_id = 'user-1'")
        ).scalar()
        history = session.execute(text("SELECT count(*) FROM conversation_history")).scalar()
    assert periods == 2
    assert history == 2


def test_aviso_mais_antigo_e_ignorado_com_204(chat_app: ChatTestApp) -> None:
    chat_app.client.put(URL, json=_body(property_id="p-2", at=T2))
    response = chat_app.client.put(URL, json=_body(property_id="p-1", at=T1))
    assert response.status_code == 204
    assert _channels(chat_app) == [("general", None), ("property", "p-2")]


# Autenticacao do servico chamador (ADR-031)


class FakeVerifier:
    def __init__(self, caller: str | None) -> None:
        self._caller = caller

    def verify(self, service_token: str) -> str:
        if self._caller is None:
            raise ServiceTokenError("invalido")
        return self._caller


def _outside_local(chat_app: ChatTestApp, caller: str | None) -> None:
    app = chat_app.client.app
    app.dependency_overrides[get_chat_settings] = lambda: ChatSettings(sura_env="staging")
    app.dependency_overrides[get_service_token_verifier] = lambda: FakeVerifier(caller)


def test_fora_de_local_e_test_aceita_so_o_usuarios(chat_app: ChatTestApp) -> None:
    _outside_local(chat_app, "usuarios")
    response = chat_app.client.put(
        URL, json=_body(), headers={"Authorization": "Bearer token-de-servico"}
    )
    assert response.status_code == 204


def test_fora_de_local_e_test_outro_servico_recebe_403(chat_app: ChatTestApp) -> None:
    _outside_local(chat_app, "estrutura-organizacional")
    response = chat_app.client.put(
        URL, json=_body(), headers={"Authorization": "Bearer token-de-servico"}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert _channels(chat_app) == []


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer invalido"}])
def test_fora_de_local_e_test_sem_token_valido_recebe_401(
    chat_app: ChatTestApp, headers: dict[str, str]
) -> None:
    _outside_local(chat_app, None)
    response = chat_app.client.put(URL, json=_body(), headers=headers)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_em_local_e_test_dispensa_o_token_de_servico(chat_app: ChatTestApp) -> None:
    for env in ("local", "test"):
        chat_app.client.app.dependency_overrides[get_chat_settings] = (
            lambda env=env: ChatSettings(sura_env=env)
        )
        assert chat_app.client.put(URL, json=_body()).status_code == 204
