"""Perfil restrito de ponta a ponta no chat-api (SPEC-023, T038; historia 2).

Cenarios 2.1 a 2.6 e o caso de borda das duas pessoas restritas. As permissoes de quem
age vem do token (Auth API); as do colega, de `chatPermissions` do duble do Servico de
Usuarios. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from sqlalchemy import Engine, text

pytestmark = requires_postgres

BASE = "/api/v1/chat"
RESTRICTED = "chat.restrictedProfile.apply"
CONTACT = "chat.restrictedProfiles.contact"


def _seed(chat_app: ChatTestApp) -> None:
    chat_app.users.put("a", name="Ana Comum")
    chat_app.users.put("lider", name="Lia Lideranca", chat_permissions=[CONTACT])
    chat_app.users.put("rh", name="Rita RH", chat_permissions=[RESTRICTED])


def _open(chat_app: ChatTestApp, headers: dict[str, str], colleague: str) -> Any:
    return chat_app.client.post(
        f"{BASE}/direct-conversations", json={"userId": colleague}, headers=headers
    )


def _send(chat_app: ChatTestApp, conversation_id: str, headers: dict[str, str]) -> Any:
    return chat_app.client.post(
        f"{BASE}/conversations/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": "Oi!"},
        headers=headers,
    )


def _directs(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT count(*) FROM conversations WHERE type = 'direct'")
        ).scalar_one()


def test_cenario_2_1_sem_a_permissao_encontra_na_busca_com_aviso(chat_app: ChatTestApp) -> None:
    _seed(chat_app)

    response = chat_app.client.get(
        f"{BASE}/directory", params={"search": "rita"}, headers=token("a")
    )

    [rita] = response.json()["data"]["items"]
    assert rita["contactRestricted"] is True


def test_cenario_2_2_sem_a_permissao_abrir_e_enviar_recebem_403(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)

    response = _open(chat_app, token("a"), "rh")

    assert response.status_code == 403
    assert response.json()["error"]["details"]["requiredPermission"] == CONTACT
    assert _directs(clean_engine) == 0


def test_cenario_2_3_com_a_permissao_chega_em_solicitacoes_da_restrita(
    chat_app: ChatTestApp,
) -> None:
    _seed(chat_app)
    opened = _open(chat_app, token("lider", CONTACT), "rh")
    assert opened.status_code == 201
    conversation_id = opened.json()["data"]["id"]

    assert _send(chat_app, conversation_id, token("lider", CONTACT)).status_code == 201

    requests = chat_app.client.get(
        f"{BASE}/conversation-requests", headers=token("rh", RESTRICTED)
    ).json()["data"]["items"]
    assert [item["conversationId"] for item in requests] == [conversation_id]


def test_cenario_2_4_lotacao_na_sede_nao_libera(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    chat_app.structure.put_property("sede")
    chat_app.users.put("sede", "active", "sede", name="Sergio Sede")

    response = _open(chat_app, token("sede"), "rh")

    assert response.status_code == 403


def test_cenario_2_5_restrita_inicia_e_o_outro_lado_responde(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    opened = _open(chat_app, token("rh", RESTRICTED), "a")
    assert opened.status_code == 201
    conversation_id = opened.json()["data"]["id"]
    assert _send(chat_app, conversation_id, token("rh", RESTRICTED)).status_code == 201

    # A primeira mensagem da restrita autoriza a continuacao (R8).
    detail = chat_app.client.get(
        f"{BASE}/conversations/{conversation_id}", headers=token("a")
    ).json()["data"]
    assert detail["viewer"]["canPublish"] is True
    assert "publishRestriction" not in detail["viewer"]
    assert _send(chat_app, conversation_id, token("a")).status_code == 201


def test_cenario_2_6_permissao_retirada_vale_na_requisicao_seguinte(
    chat_app: ChatTestApp,
) -> None:
    _seed(chat_app)
    chat_app.users.put("rh2", name="Rosa RH", chat_permissions=[RESTRICTED])
    assert _open(chat_app, token("lider", CONTACT), "rh").status_code == 201

    # O admin retirou a permissao do perfil: o token seguinte ja nao a traz (Auth API).
    assert _open(chat_app, token("lider"), "rh2").status_code == 403


def test_colega_marcado_como_restrito_vale_sem_esperar_o_cache(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    chat_app.users.put("b", name="Beto")
    # A busca guarda Beto ainda sem a marcacao.
    chat_app.client.get(f"{BASE}/directory", params={"search": "beto"}, headers=token("a"))
    chat_app.users.put("b", name="Beto", chat_permissions=[RESTRICTED])

    # A abertura consulta o Servico de Usuarios sem cache (FR-013).
    assert _open(chat_app, token("a"), "b").status_code == 403


def test_duas_restritas_com_as_duas_permissoes(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    chat_app.users.put("rh2", name="Rosa RH", chat_permissions=[RESTRICTED])

    sem_contato = _open(chat_app, token("rh2", RESTRICTED), "rh")
    com_contato = _open(chat_app, token("rh2", RESTRICTED, CONTACT), "rh")

    assert sem_contato.status_code == 403
    assert com_contato.status_code == 201


def _edit(
    chat_app: ChatTestApp, conversation_id: str, message_id: str, headers: dict[str, str]
) -> Any:
    return chat_app.client.patch(
        f"{BASE}/conversations/{conversation_id}/messages/{message_id}",
        json={"body": "Oi, corrigido!"},
        headers=headers,
    )


def test_edicao_segue_a_regra_do_envio_com_o_perfil_restrito(chat_app: ChatTestApp) -> None:
    """SPEC-031 com a SPEC-023: editar exige poder escrever, e a autorizacao conta."""

    _seed(chat_app)
    chat_app.users.put("b", name="Beto")
    conversation_id = _open(chat_app, token("a"), "b").json()["data"]["id"]
    message_id = _send(chat_app, conversation_id, token("a")).json()["data"]["id"]
    chat_app.users.put("b", name="Beto", chat_permissions=[RESTRICTED])

    refused = _edit(chat_app, conversation_id, message_id, token("a"))
    assert refused.status_code == 403
    assert refused.json()["error"]["details"]["requiredPermission"] == CONTACT

    authorized = chat_app.client.post(
        f"{BASE}/conversations/{conversation_id}/continuation", headers=token("b", RESTRICTED)
    )
    assert authorized.status_code == 204
    assert _edit(chat_app, conversation_id, message_id, token("a")).status_code == 200


def test_trecho_da_solicitacao_some_quando_a_mensagem_e_apagada(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    chat_app.users.put("b", name="Beto")
    conversation_id = _open(chat_app, token("a"), "b").json()["data"]["id"]
    message_id = _send(chat_app, conversation_id, token("a")).json()["data"]["id"]

    deleted = chat_app.client.delete(
        f"{BASE}/conversations/{conversation_id}/messages/{message_id}", headers=token("a")
    )
    assert deleted.status_code == 200

    [item] = chat_app.client.get(
        f"{BASE}/conversation-requests", headers=token("b")
    ).json()["data"]["items"]
    assert item["excerpt"] == ""
