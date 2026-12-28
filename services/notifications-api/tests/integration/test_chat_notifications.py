"""Tipos do Chat da publicacao ao push e a central (SPEC-028, T030 e T031; D6 a D8).

- `chat.message` fica fora da central, agrupa por conversa com `pendingCount` e, com
  varias nao lidas no grupo, mostra o nome da conversa (D8);
- a mencao entra na central com o titulo e o resumo do push e abre a conversa.
"""

from __future__ import annotations

from typing import Any

from notification_seed import event, publish, register_device
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from stubs import user_token

pytestmark = requires_postgres

RECIPIENT = "user-3"
ACTOR = "user-7"
ACTOR_NAME = "Ana Souza"
LIST = "/api/v1/notifications"
GROUP = {"conversationType": "group", "conversationName": "Recepção"}


def _setup(app: NotificationsTestApp) -> None:
    app.users.put(RECIPIENT)
    app.users.put(ACTOR, name=ACTOR_NAME)
    register_device(app, RECIPIENT, "aparelho-android", "token-android", "android")


def _center(app: NotificationsTestApp) -> list[dict[str, Any]]:
    return app.client.get(LIST, headers=user_token(RECIPIENT)).json()["data"]["items"]


def test_mensagem_comum_agrupa_por_conversa_com_o_nome_dela(
    dispatch_app: NotificationsTestApp,
) -> None:
    _setup(dispatch_app)

    for number, pending in ((1, 1), (2, 3)):
        publish(
            dispatch_app,
            event(
                f"mensagem-{number}:chat.message:1",
                "chat.message",
                dispatch_app.clock.now,
                [{"userId": RECIPIENT, "pendingCount": pending}],
                "conversa-1",
                params=GROUP,
                actor_id=ACTOR,
            ),
        )

    first, second = dispatch_app.push.messages_for("token-android")
    assert (first.title, first.body, first.with_sound) == (
        "Ana Souza em Recepção",
        "Nova mensagem",
        True,
    )
    assert (second.title, second.body, second.with_sound) == (
        "Recepção",
        "3 novas mensagens",
        False,
    )
    assert first.card_key == second.card_key
    assert second.data["screen"] == "conversation"
    assert second.data["conversationId"] == "conversa-1"
    assert _center(dispatch_app) == []


def test_mencao_entra_na_central_com_o_texto_do_push(dispatch_app: NotificationsTestApp) -> None:
    _setup(dispatch_app)

    publish(
        dispatch_app,
        event(
            "mensagem-9:chat.mention:1",
            "chat.mention",
            dispatch_app.clock.now,
            [RECIPIENT],
            "conversa-1",
            params=GROUP,
            actor_id=ACTOR,
            group_key="mensagem-9",
        ),
    )

    [message] = dispatch_app.push.messages_for("token-android")
    assert (message.title, message.body, message.with_sound) == (
        "Ana Souza mencionou você",
        "em Recepção",
        True,
    )
    [item] = _center(dispatch_app)
    assert (item["title"], item["summary"]) == ("Ana Souza mencionou você", "em Recepção")
    assert item["target"] == {"screen": "conversation", "params": {"conversationId": "conversa-1"}}
    assert message.data["notificationId"] == item["id"]
