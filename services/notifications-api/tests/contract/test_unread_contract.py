"""Contrato de `getNotificationUnreadSummary` e `listUnreadNotificationItems` (T060).

Cenario 2.1, servidor: o resumo traz o total de nao lidos e a divisao por modulo, com os
avisos e os itens distintos; so entram os modulos com nao lidos, os ultimos 30 dias e os
avisos de quem pede. Os itens nao lidos de um modulo vem do aviso mais novo para o mais
antigo. E as recusas de identidade: 401, 403 e 503.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from notification_seed import seed_notification
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from stubs import user_token

pytestmark = requires_postgres

SUMMARY = "/api/v1/notifications/unread-summary"
ITEMS = "/api/v1/notifications/unread-items"
ME = "user-1"


def _seed(app: NotificationsTestApp, minutes_ago: float, **kw: Any) -> None:
    kw.setdefault("notification_type", f"{kw.get('module', 'files')}.teste")
    seed_notification(
        app.session_factory,
        kw.pop("recipient", ME),
        app.clock.now - timedelta(minutes=minutes_ago),
        **kw,
    )


def test_resumo_vazio(notifications_app: NotificationsTestApp) -> None:
    response = notifications_app.client.get(SUMMARY, headers=user_token(ME))

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"unreadCount": 0, "modules": []}}


def test_resumo_conta_avisos_e_itens_por_modulo(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    _seed(app, 1, module="files", item_id="file-1")
    _seed(app, 2, module="files", item_id="file-2")
    _seed(app, 3, module="tasks", item_id="task-1")
    _seed(app, 4, module="tasks", item_id="task-1")
    _seed(app, 5, module="tasks", item_id="task-2")
    _seed(app, 6, module="users", item_id="user-9", read_at=app.clock.now)
    _seed(app, 7, module="users", item_id="user-8", recipient="user-2")
    _seed(app, 31 * 24 * 60, module="users", item_id="user-7")

    response = app.client.get(SUMMARY, headers=user_token(ME))

    assert response.status_code == 200
    assert response.json()["data"] == {
        "unreadCount": 5,
        "modules": [
            {"module": "files", "unreadCount": 2, "unreadItemCount": 2},
            {"module": "tasks", "unreadCount": 3, "unreadItemCount": 2},
        ],
    }


def test_itens_nao_lidos_do_modulo_do_mais_novo_para_o_mais_antigo(
    notifications_app: NotificationsTestApp,
) -> None:
    app = notifications_app
    _seed(app, 10, module="tasks", item_id="task-9")
    _seed(app, 5, module="tasks", item_id="task-12")
    _seed(app, 20, module="tasks", item_id="task-9")
    _seed(app, 1, module="tasks", item_id="task-3", read_at=app.clock.now)
    _seed(app, 1, module="files", item_id="file-1")
    _seed(app, 1, module="tasks", item_id="task-outra", recipient="user-2")

    response = app.client.get(ITEMS, params={"module": "tasks"}, headers=user_token(ME))

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {"module": "tasks", "itemIds": ["task-12", "task-9"], "hasMore": False},
    }


def test_itens_nao_lidos_vao_ate_500(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    for n in range(501):
        _seed(app, n, module="tasks", item_id=f"task-{n}")

    data = app.client.get(ITEMS, params={"module": "tasks"}, headers=user_token(ME)).json()["data"]

    assert len(data["itemIds"]) == 500
    assert data["itemIds"][0] == "task-0"
    assert data["hasMore"] is True


@pytest.mark.parametrize(
    ("query", "field"),
    [("", "module"), ("?module=agenda", "module"), ("?module=tasks&outro=1", "outro")],
    ids=["sem-modulo", "modulo-desconhecido", "parametro-desconhecido"],
)
def test_itens_com_consulta_invalida_e_400(
    notifications_app: NotificationsTestApp, query: str, field: str
) -> None:
    response = notifications_app.client.get(f"{ITEMS}{query}", headers=user_token(ME))

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"]["field"] == field
    assert "agenda" not in response.text


def test_resumo_com_parametro_desconhecido_e_400(notifications_app: NotificationsTestApp) -> None:
    response = notifications_app.client.get(f"{SUMMARY}?x=1", headers=user_token(ME))

    assert response.status_code == 400


@pytest.mark.parametrize("path", [SUMMARY, f"{ITEMS}?module=tasks"], ids=["resumo", "itens"])
@pytest.mark.parametrize(
    ("headers", "status", "code"),
    [
        ({}, 401, "AUTH_ACCESS_TOKEN_FAILED"),
        (user_token("recusado"), 401, "AUTH_ACCESS_TOKEN_FAILED"),
        (user_token("senha-temporaria"), 403, "AUTH_PASSWORD_CHANGE_REQUIRED"),
    ],
    ids=["sem-token", "token-recusado", "senha-temporaria"],
)
def test_identidade_recusada(
    notifications_app: NotificationsTestApp,
    path: str,
    headers: dict[str, str],
    status: int,
    code: str,
) -> None:
    response = notifications_app.client.get(path, headers=headers)

    assert response.status_code == status
    assert response.json()["error"]["code"] == code


@pytest.mark.parametrize("path", [SUMMARY, f"{ITEMS}?module=tasks"], ids=["resumo", "itens"])
def test_auth_api_fora_e_503(notifications_app: NotificationsTestApp, path: str) -> None:
    notifications_app.identity.down = True

    response = notifications_app.client.get(path, headers=user_token(ME))

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
