"""Contrato de `markNotificationsAsRead` e `markAllNotificationsAsRead` (T064; D11).

200 com o contador ja atualizado; corpo com exatamente uma das duas formas
(`notificationIds` ou `items`); identificador que nao e UUID, lista vazia, modulo
desconhecido e campo extra sao 400 sem ecoar o valor; o aviso inexistente e ignorado sem
erro. E as recusas de identidade: 401, 403 e 503.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from notification_seed import seed_notification
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from stubs import user_token

pytestmark = requires_postgres

READ = "/api/v1/notifications/read"
READ_ALL = "/api/v1/notifications/read-all"
ME = "user-1"


def _post(app: NotificationsTestApp, path: str, body: Any = None, headers: Any = None) -> Any:
    return app.client.post(path, json=body, headers=headers or user_token(ME))


def test_marcar_responde_o_contador_atualizado(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    first = seed_notification(app.session_factory, ME, app.clock.now, item_id="file-1")
    seed_notification(app.session_factory, ME, app.clock.now, item_id="file-2")

    response = _post(app, READ, {"notificationIds": [str(first)]})

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"unreadCount": 1}}


def test_marcar_por_item(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    seed_notification(app.session_factory, ME, app.clock.now, module="tasks", item_id="task-12")

    response = _post(app, READ, {"items": {"module": "tasks", "itemIds": ["task-12"]}})

    assert response.json()["data"] == {"unreadCount": 0}


def test_aviso_inexistente_e_ignorado_sem_erro(notifications_app: NotificationsTestApp) -> None:
    response = _post(notifications_app, READ, {"notificationIds": [str(uuid.uuid4())]})

    assert response.status_code == 200
    assert response.json()["data"] == {"unreadCount": 0}


def test_marcar_todos_sem_corpo(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    seed_notification(app.session_factory, ME, app.clock.now)

    response = app.client.post(READ_ALL, headers=user_token(ME))

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"unreadCount": 0}}


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({}, "notificationIds"),
        (
            {"notificationIds": [str(uuid.uuid4())], "items": {"module": "tasks", "itemIds": ["t"]}},
            "items",
        ),
        ({"notificationIds": []}, "notificationIds"),
        ({"notificationIds": ["nao-e-uuid"]}, "notificationIds[0]"),
        ({"notificationIds": [str(uuid.uuid4())] * 101}, "notificationIds"),
        ({"notificationIds": None}, "notificationIds"),
        ({"items": {"module": "agenda", "itemIds": ["x"]}}, "items.module"),
        ({"items": {"module": "tasks", "itemIds": []}}, "items.itemIds"),
        ({"items": {"module": "tasks", "itemIds": ["x" * 65]}}, "items.itemIds[0]"),
        ({"items": {"module": "tasks"}}, "items.itemIds"),
        ({"items": {"module": "tasks", "itemIds": ["x"], "extra": 1}}, "items.extra"),
        ({"todos": True}, "todos"),
    ],
    ids=[
        "sem-nenhum",
        "com-os-dois",
        "lista-vazia",
        "nao-e-uuid",
        "mais-de-100",
        "nulo",
        "modulo-desconhecido",
        "itens-vazios",
        "item-longo",
        "sem-itens",
        "campo-extra-em-items",
        "campo-desconhecido",
    ],
)
def test_corpo_invalido_e_400(
    notifications_app: NotificationsTestApp, body: dict[str, Any], field: str
) -> None:
    response = _post(notifications_app, READ, body)

    assert response.status_code == 400, response.text
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"]["field"] == field
    assert "nao-e-uuid" not in response.text
    assert "agenda" not in response.text


@pytest.mark.parametrize(
    ("path", "body"),
    [(READ, {"notificationIds": [str(uuid.uuid4())]}), (READ_ALL, None)],
    ids=["marcar", "marcar-todos"],
)
@pytest.mark.parametrize(
    ("headers", "status", "code"),
    [
        ({"X-Teste": "sem-token"}, 401, "AUTH_ACCESS_TOKEN_FAILED"),
        (user_token("recusado"), 401, "AUTH_ACCESS_TOKEN_FAILED"),
        (user_token("senha-temporaria"), 403, "AUTH_PASSWORD_CHANGE_REQUIRED"),
    ],
    ids=["sem-token", "token-recusado", "senha-temporaria"],
)
def test_identidade_recusada(
    notifications_app: NotificationsTestApp,
    path: str,
    body: Any,
    headers: dict[str, str],
    status: int,
    code: str,
) -> None:
    response = _post(notifications_app, path, body, headers)

    assert response.status_code == status
    assert response.json()["error"]["code"] == code


@pytest.mark.parametrize(
    ("path", "body"),
    [(READ, {"notificationIds": [str(uuid.uuid4())]}), (READ_ALL, None)],
    ids=["marcar", "marcar-todos"],
)
def test_auth_api_fora_e_503(notifications_app: NotificationsTestApp, path: str, body: Any) -> None:
    notifications_app.identity.down = True

    response = _post(notifications_app, path, body)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
