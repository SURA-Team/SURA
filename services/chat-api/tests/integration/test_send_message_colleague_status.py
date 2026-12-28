"""Situacao do colega no envio 1 pra 1, sem o cache de perfis (SPEC-024, T073; pesquisa
R11; cenario 2.4, DEC-007 q2).

Na conversa 1 pra 1, com o colega ativo no cache de perfis e inativo no Servico de
Usuarios, `sendMessage` responde 409 e nao grava; com o Servico de Usuarios sem resposta,
503, sem gravar. Em grupo, a mesma situacao de um participante nao muda o envio. Rodam
com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from chat_app import ChatTestApp, FakeFiles, token
from chat_database import requires_postgres
from chat_realtime import create_group
from sqlalchemy import Engine, text

from chat_api.api.dependencies import get_profile_resolver
from chat_api.application.profile_resolver import ProfileResolver

pytestmark = requires_postgres

BASE = "/api/v1/chat"


@pytest.fixture
def shared_cache(chat_app: ChatTestApp) -> ProfileResolver:
    """Um resolvedor so, com o cache de 60 segundos valendo entre requisicoes."""

    resolver = ProfileResolver(
        users=chat_app.users, structure=chat_app.structure, files=FakeFiles()
    )
    chat_app.client.app.dependency_overrides[get_profile_resolver] = lambda: resolver  # type: ignore[attr-defined]
    return resolver


def _send(chat_app: ChatTestApp, conversation_id: str) -> Any:
    return chat_app.client.post(
        f"{BASE}/conversations/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": "oi"},
        headers=token("u-1"),
    )


def _messages(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM messages")).scalar_one()


def _direct(chat_app: ChatTestApp) -> str:
    response = chat_app.client.post(
        f"{BASE}/direct-conversations", json={"userId": "u-2"}, headers=token("u-1")
    )
    assert response.status_code == 201
    return response.json()["data"]["id"]


def test_colega_inativo_no_servico_de_usuarios_recusa_mesmo_com_o_cache_ativo(
    chat_app: ChatTestApp, clean_engine: Engine, shared_cache: ProfileResolver
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    direct_id = _direct(chat_app)
    # O detalhe guarda o colega ativo no cache.
    detail = chat_app.client.get(f"{BASE}/conversations/{direct_id}", headers=token("u-1"))
    assert detail.json()["data"]["counterpart"]["status"] == "active"

    chat_app.users.put("u-2", "inactive")
    response = _send(chat_app, direct_id)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"
    assert ["u-2"] in chat_app.users.lookups
    assert _messages(clean_engine) == 0


def test_servico_de_usuarios_fora_do_ar_responde_503_sem_gravar(
    chat_app: ChatTestApp, clean_engine: Engine, shared_cache: ProfileResolver
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    direct_id = _direct(chat_app)
    chat_app.client.get(f"{BASE}/conversations/{direct_id}", headers=token("u-1"))

    chat_app.users.down = True
    response = _send(chat_app, direct_id)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert _messages(clean_engine) == 0


def test_em_grupo_participante_inativo_nao_muda_o_envio(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2", "inactive")
    group_id = create_group(clean_engine, "u-1", "u-2")

    response = _send(chat_app, group_id)

    assert response.status_code == 201
    assert _messages(clean_engine) == 1
