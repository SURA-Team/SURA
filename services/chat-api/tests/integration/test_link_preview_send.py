"""Envio com a previa de link (SPEC-032, T042; cenarios 2.4 e 2.6; FR-006; pesquisa R9).

A previa liga na transacao da mensagem. Sai sem previa, sem erro: o segundo envio com o
mesmo `id`, o `id` de outra pessoa, a previa vencida, a indisponivel e a previa do segundo
link do texto. A repeticao com o mesmo `clientMessageId` devolve a mensagem como foi
gravada. Nenhuma recusa impede o envio. Roda com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import dataclasses
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Any

import pytest
from chat_app import ChatTestApp, FakeFiles, FakeStructure, FakeUsers, token
from chat_database import requires_postgres
from chat_realtime import create_group, now, unit_of_work
from link_preview_fakes import PAGE_WITH_DATA
from sqlalchemy import Engine, text

from chat_api.application.message_service import MessageService
from chat_api.application.ports.repositories import Repositories
from chat_api.application.profile_resolver import FreshUserLookup, ProfileResolver
from chat_api.domain.link_preview import LinkPreview
from chat_api.domain.permissions import Principal

pytestmark = requires_postgres

MESSAGES = "/api/v1/chat/conversations/{}/messages"
URL = "https://exemplo.com.br/escala"
OTHER_URL = "https://outro.exemplo.com.br/pagina"


def _seed(chat_app: ChatTestApp, engine: Engine) -> str:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    return create_group(engine, "u-1", "u-2")


def _preview(
    engine: Engine,
    *,
    user_id: str = "u-1",
    url: str = URL,
    created_at: datetime | None = None,
    ready: bool = True,
) -> str:
    preview_id = str(uuid.uuid4())
    if ready:
        preview = LinkPreview.ready(
            id=preview_id,
            requested_by_user_id=user_id,
            url=url,
            metadata=PAGE_WITH_DATA,
            created_at=created_at or now(),
            ttl_seconds=3600,
        )
    else:
        preview = LinkPreview.unavailable(
            id=preview_id,
            requested_by_user_id=user_id,
            url=url,
            created_at=created_at or now(),
            ttl_seconds=3600,
        )
    with unit_of_work(engine)() as repos:
        repos.link_previews.add(preview)
    return preview_id


def _send(
    chat_app: ChatTestApp,
    conversation_id: str,
    user_id: str,
    body: str,
    link_preview_id: str | None = None,
    client_message_id: str | None = None,
) -> Any:
    payload: dict[str, Any] = {
        "clientMessageId": client_message_id or str(uuid.uuid4()),
        "body": body,
    }
    if link_preview_id is not None:
        payload["linkPreviewId"] = link_preview_id
    return chat_app.client.post(
        MESSAGES.format(conversation_id), json=payload, headers=token(user_id)
    )


def _message_of(engine: Engine, preview_id: str) -> str | None:
    with engine.connect() as connection:
        value = connection.execute(
            text("SELECT message_id FROM link_previews WHERE id = :id"),
            {"id": uuid.UUID(preview_id)},
        ).scalar_one()
    return str(value) if value is not None else None


def test_previa_valida_liga_na_mensagem(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    preview_id = _preview(clean_engine)

    response = _send(chat_app, conversation_id, "u-1", f"Veja **{URL}**", preview_id)

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["linkPreview"]["id"] == preview_id
    assert _message_of(clean_engine, preview_id) == data["id"]


def test_www_do_texto_confere_com_a_previa_em_https(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    preview_id = _preview(clean_engine, url="https://www.exemplo.com.br/escala")

    response = _send(chat_app, conversation_id, "u-1", "www.exemplo.com.br/escala", preview_id)

    assert response.status_code == 201
    assert response.json()["data"]["linkPreview"]["id"] == preview_id


def test_segundo_envio_com_o_mesmo_id_sai_sem_previa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    preview_id = _preview(clean_engine)
    first = _send(chat_app, conversation_id, "u-1", URL, preview_id)

    second = _send(chat_app, conversation_id, "u-1", URL, preview_id)

    assert second.status_code == 201
    assert "linkPreview" not in second.json()["data"]
    assert _message_of(clean_engine, preview_id) == first.json()["data"]["id"]


@pytest.mark.parametrize(
    "case",
    ["de-outra-pessoa", "vencida", "indisponivel", "segundo-link", "sem-link", "inexistente"],
)
def test_previa_que_nao_confere_e_ignorada_sem_impedir_o_envio(
    chat_app: ChatTestApp, clean_engine: Engine, case: str
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    body = URL
    sender = "u-1"
    if case == "de-outra-pessoa":
        preview_id = _preview(clean_engine, user_id="u-1")
        sender = "u-2"
    elif case == "vencida":
        preview_id = _preview(clean_engine, created_at=now() - timedelta(hours=2))
    elif case == "indisponivel":
        preview_id = _preview(clean_engine, ready=False)
    elif case == "segundo-link":
        # Cenario 2.6: so o primeiro link do texto ganha previa.
        preview_id = _preview(clean_engine, url=OTHER_URL)
        body = f"Primeiro {URL} e depois {OTHER_URL}"
    elif case == "sem-link":
        preview_id = _preview(clean_engine)
        body = f"O link era `{URL}`, dentro de codigo"
    else:
        preview_id = str(uuid.uuid4())

    response = _send(chat_app, conversation_id, sender, body, preview_id)

    assert response.status_code == 201
    assert "linkPreview" not in response.json()["data"]
    if case != "inexistente":
        assert _message_of(clean_engine, preview_id) is None


def test_repeticao_pelo_client_message_id_devolve_a_mensagem_como_foi_gravada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    preview_id = _preview(clean_engine)
    other_preview = _preview(clean_engine)
    client_id = str(uuid.uuid4())
    first = _send(chat_app, conversation_id, "u-1", URL, preview_id, client_id)

    # A repeticao nao olha `linkPreviewId`: sem ele, ou com outro, vem a gravada.
    without = _send(chat_app, conversation_id, "u-1", URL, None, client_id)
    with_other = _send(chat_app, conversation_id, "u-1", URL, other_preview, client_id)

    assert first.status_code == 201
    for repeated in (without, with_other):
        assert repeated.status_code == 200
        assert repeated.json()["data"] == first.json()["data"]
    assert _message_of(clean_engine, other_preview) is None

    # E a gravada sem previa continua sem previa na repeticao com um `id` valido.
    plain_client_id = str(uuid.uuid4())
    plain = _send(chat_app, conversation_id, "u-1", URL, None, plain_client_id)
    repeated_plain = _send(chat_app, conversation_id, "u-1", URL, other_preview, plain_client_id)
    assert repeated_plain.status_code == 200
    assert "linkPreview" not in repeated_plain.json()["data"]
    assert repeated_plain.json()["data"]["id"] == plain.json()["data"]["id"]
    assert _message_of(clean_engine, other_preview) is None


class _FailingNotifier:
    def notify_message(self, conversation_id: str, message_id: str, correlation_id: str | None) -> None:
        raise RuntimeError("falha depois da ligacao")

    def notify_close_user(self, user_id: str, reason: str, correlation_id: str | None) -> None:
        raise RuntimeError("nao usado")


def test_ligacao_desfeita_junto_com_a_mensagem(clean_engine: Engine) -> None:
    users = FakeUsers()
    users.put("u-1")
    users.put("u-2")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    preview_id = _preview(clean_engine)
    real = unit_of_work(clean_engine)

    @contextmanager
    def failing_unit_of_work() -> Iterator[Repositories]:
        with real() as repos:
            yield dataclasses.replace(repos, notifier=_FailingNotifier())

    profiles = ProfileResolver(users=users, structure=FakeStructure(), files=FakeFiles())
    service = MessageService(failing_unit_of_work, FreshUserLookup(users, profiles), profiles)

    with pytest.raises(RuntimeError):
        service.send_message(
            Principal(user_id="u-1", permissions=()),
            conversation_id,
            str(uuid.uuid4()),
            URL,
            access_token=None,
            correlation_id=None,
            link_preview_id=preview_id,
        )

    with clean_engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM messages")).scalar_one() == 0
    assert _message_of(clean_engine, preview_id) is None
