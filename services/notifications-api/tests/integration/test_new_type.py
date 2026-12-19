"""Tipo novo so com a entrada no catalogo (SPEC-040, T110; SC-005 e D6).

Os dois tipos de teste de `stubs.py` (T025) e um terceiro, criado aqui, entram no
catalogo dos testes sem mudar a publicacao, o despacho, o push, a central nem as regras:
o de Tarefas vai da publicacao ao push e a central; o do Chat, fora da central, so ao
push. Sem a entrada, o mesmo tipo e recusado na publicacao.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import Any

from notification_seed import event, publish, register_device
from notifications_app import NotificationsTestApp, service_headers
from notifications_database import requires_postgres
from sqlalchemy import select
from stubs import TEST_CATALOG, TEST_CHAT_TYPE, TEST_TASKS_TYPE, user_token

from notifications_api.api.dependencies import get_catalog
from notifications_api.domain.catalog import CATALOG, CatalogEntry, PushText, Target
from notifications_api.infrastructure.database import NotificationModel

pytestmark = requires_postgres

RECIPIENT = "user-3"
ACTOR = "user-7"
ACTOR_NAME = "Ana Souza"
LIST = "/api/v1/notifications"
SUMMARY = "/api/v1/notifications/unread-summary"
PUBLISH = "/api/v1/notifications/events"

# Tipo criado so neste teste: so a entrada, nenhuma outra linha de codigo.
NEW_TYPE = "tasks.testCommented"
NEW_ENTRY = CatalogEntry(
    type=NEW_TYPE,
    module="tasks",
    in_center=True,
    title="Comentário na tarefa",
    summary=lambda params, actor: f"{actor or 'Alguém'} comentou na tarefa.",
    push=lambda context: PushText("Comentário na tarefa", "Há um comentário novo."),
    push_grouped=lambda context: PushText(f"{context.count} comentários", "Há comentários."),
    target=lambda item_id, params: Target("notificationCenter", MappingProxyType({})),
)


def _setup(app: NotificationsTestApp) -> None:
    app.users.put(RECIPIENT)
    app.users.put(ACTOR, name=ACTOR_NAME)
    register_device(app, RECIPIENT, "aparelho-android", "token-android", "android")


def _use_catalog(app: NotificationsTestApp, catalog: Any) -> None:
    app.client.app.dependency_overrides[get_catalog] = lambda: catalog  # type: ignore[attr-defined]


def _center(app: NotificationsTestApp) -> list[dict[str, Any]]:
    return app.client.get(LIST, headers=user_token(RECIPIENT)).json()["data"]["items"]


def test_tipos_de_teste_existem_so_no_catalogo_dos_testes() -> None:
    for notification_type in (TEST_CHAT_TYPE, TEST_TASKS_TYPE, NEW_TYPE):
        assert notification_type not in CATALOG
    assert {TEST_CHAT_TYPE, TEST_TASKS_TYPE} <= TEST_CATALOG.types


def test_tipo_de_tarefas_vai_da_publicacao_ao_push_e_a_central(
    dispatch_app: NotificationsTestApp,
) -> None:
    _setup(dispatch_app)

    publish(
        dispatch_app,
        event(
            "tarefa-1",
            TEST_TASKS_TYPE,
            dispatch_app.clock.now,
            [RECIPIENT],
            "task-1",
            params={"taskTitle": "Trocar lâmpada"},
            actor_id=ACTOR,
        ),
    )

    [message] = dispatch_app.push.messages_for("token-android")
    assert (message.title, message.body) == (
        "Tarefa atribuída",
        "Ana Souza atribuiu uma tarefa a você.",
    )
    [item] = _center(dispatch_app)
    assert item["type"] == TEST_TASKS_TYPE
    assert item["module"] == "tasks"
    assert item["summary"] == "Ana Souza atribuiu: Trocar lâmpada"
    assert message.data["notificationId"] == item["id"]
    summary = dispatch_app.client.get(SUMMARY, headers=user_token(RECIPIENT)).json()["data"]
    assert summary["unreadCount"] == 1


def test_tipo_do_chat_fora_da_central_so_gera_o_push(dispatch_app: NotificationsTestApp) -> None:
    _setup(dispatch_app)

    publish(
        dispatch_app,
        event(
            "mensagem-1",
            TEST_CHAT_TYPE,
            dispatch_app.clock.now,
            [RECIPIENT],
            "conversa-1",
            actor_id=ACTOR,
        ),
    )

    [message] = dispatch_app.push.messages_for("token-android")
    assert (message.title, message.body) == (ACTOR_NAME, "Nova mensagem.")
    assert "notificationId" not in message.data
    assert _center(dispatch_app) == []


def test_tipo_novo_entra_so_com_a_entrada_no_catalogo(
    dispatch_app: NotificationsTestApp,
) -> None:
    _setup(dispatch_app)
    new_event = event(
        "comentario-1",
        NEW_TYPE,
        dispatch_app.clock.now,
        [RECIPIENT],
        "task-9",
        actor_id=ACTOR,
    )

    # Sem a entrada: recusado na publicacao, sem gravar nada.
    refused = dispatch_app.client.post(
        PUBLISH,
        json={"events": [new_event]},
        headers=service_headers("gerenciamento-de-tarefas"),
    )
    assert refused.status_code == 400, refused.text
    with dispatch_app.session_factory() as session:
        assert list(session.scalars(select(NotificationModel))) == []

    # Com a entrada: publicacao, push e central, sem outra mudanca.
    _use_catalog(dispatch_app, TEST_CATALOG.with_entries(NEW_ENTRY))
    publish(dispatch_app, new_event)

    [message] = dispatch_app.push.messages_for("token-android")
    assert (message.title, message.body) == ("Comentário na tarefa", "Há um comentário novo.")
    [item] = _center(dispatch_app)
    assert item["type"] == NEW_TYPE
    assert item["summary"] == "Ana Souza comentou na tarefa."
