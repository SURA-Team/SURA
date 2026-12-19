"""Marca de lido no banco (SPEC-040, T064; cenarios 2.3, 2.4 e 2.5; D11).

- marcar por aviso e por item; repetir nao muda `read_at`; o aviso de outra pessoa e
  ignorado;
- marcar todos so alcanca os avisos de quem pede (cenario 2.4);
- o contador do modulo e o mesmo da central: marcar por item zera o aviso na central, e
  marcar pela central tira o item da lista do modulo (cenario 2.5);
- o segundo aparelho le o estado novo, porque o lido mora so no servidor (cenario 2.3).
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from notification_seed import seed_notification
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from sqlalchemy import select
from stubs import user_token

from notifications_api.infrastructure.database import NotificationModel

pytestmark = requires_postgres

READ = "/api/v1/notifications/read"
READ_ALL = "/api/v1/notifications/read-all"
SUMMARY = "/api/v1/notifications/unread-summary"
ITEMS = "/api/v1/notifications/unread-items"
ME = "user-1"


def _read_at(app: NotificationsTestApp) -> dict[str, Any]:
    with app.session_factory() as session:
        return {str(row.id): row.read_at for row in session.scalars(select(NotificationModel))}


def _mark(app: NotificationsTestApp, body: dict[str, Any], user: str = ME) -> int:
    response = app.client.post(READ, json=body, headers=user_token(user))
    assert response.status_code == 200, response.text
    return response.json()["data"]["unreadCount"]


def _summary(app: NotificationsTestApp, user: str = ME) -> dict[str, Any]:
    return app.client.get(SUMMARY, headers=user_token(user)).json()["data"]


def test_marcar_por_aviso_grava_a_primeira_leitura(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    first = str(seed_notification(app.session_factory, ME, app.clock.now, item_id="file-1"))
    other = str(seed_notification(app.session_factory, ME, app.clock.now, item_id="file-2"))
    first_reading = app.clock.now

    assert _mark(app, {"notificationIds": [first]}) == 1
    app.clock.advance(minutes=5)
    assert _mark(app, {"notificationIds": [first, first]}) == 1

    read_at = _read_at(app)
    assert read_at[first] == first_reading
    assert read_at[other] is None


def test_aviso_de_outra_pessoa_e_ignorado(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    theirs = str(seed_notification(app.session_factory, "user-2", app.clock.now))

    assert _mark(app, {"notificationIds": [theirs]}) == 0
    assert _read_at(app)[theirs] is None
    assert _summary(app, "user-2")["unreadCount"] == 1


def test_aviso_vencido_nao_e_marcado(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    old = str(seed_notification(app.session_factory, ME, app.clock.now - timedelta(days=31)))

    _mark(app, {"notificationIds": [old]})

    assert _read_at(app)[old] is None


def test_marcar_por_item_marca_todos_os_avisos_do_item(
    notifications_app: NotificationsTestApp,
) -> None:
    app = notifications_app
    for minutes in (1, 2):
        seed_notification(
            app.session_factory,
            ME,
            app.clock.now - timedelta(minutes=minutes),
            module="tasks",
            notification_type="tasks.testAssigned",
            item_id="task-12",
        )
    seed_notification(
        app.session_factory,
        ME,
        app.clock.now,
        module="tasks",
        notification_type="tasks.testAssigned",
        item_id="task-9",
    )
    # Mesmo item em outro modulo nao e alcancado.
    seed_notification(app.session_factory, ME, app.clock.now, module="files", item_id="task-12")

    assert _mark(app, {"items": {"module": "tasks", "itemIds": ["task-12"]}}) == 2

    summary = _summary(app)
    assert summary["modules"] == [
        {"module": "files", "unreadCount": 1, "unreadItemCount": 1},
        {"module": "tasks", "unreadCount": 1, "unreadItemCount": 1},
    ]


def test_contador_do_modulo_e_o_mesmo_da_central(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    by_center = str(
        seed_notification(
            app.session_factory, ME, app.clock.now, module="tasks", item_id="task-1"
        )
    )
    seed_notification(app.session_factory, ME, app.clock.now, module="tasks", item_id="task-2")

    def module_items() -> list[str]:
        response = app.client.get(ITEMS, params={"module": "tasks"}, headers=user_token(ME))
        return response.json()["data"]["itemIds"]

    # Pela central: o item sai da lista do modulo.
    _mark(app, {"notificationIds": [by_center]})
    assert module_items() == ["task-2"]

    # Pelo modulo: o aviso fica lido na central.
    _mark(app, {"items": {"module": "tasks", "itemIds": ["task-2"]}})
    assert module_items() == []
    page = app.client.get("/api/v1/notifications", headers=user_token(ME)).json()["data"]
    assert all(item["isRead"] for item in page["items"])


def test_marcar_todos_so_alcanca_quem_pede(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    for module in ("files", "tasks", "users"):
        seed_notification(app.session_factory, ME, app.clock.now, module=module)
    seed_notification(app.session_factory, "user-2", app.clock.now)

    response = app.client.post(READ_ALL, headers=user_token(ME))

    assert response.json()["data"] == {"unreadCount": 0}
    assert _summary(app) == {"unreadCount": 0, "modules": []}
    assert _summary(app, "user-2")["unreadCount"] == 1


def test_segundo_aparelho_le_o_estado_novo(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    notification = str(seed_notification(app.session_factory, ME, app.clock.now))

    # Primeiro aparelho marca; o segundo, com a mesma pessoa, le o resumo e a lista.
    _mark(app, {"notificationIds": [notification]})

    assert _summary(app)["unreadCount"] == 0
    page = app.client.get("/api/v1/notifications", headers=user_token(ME)).json()["data"]
    assert page["items"][0]["isRead"] is True
