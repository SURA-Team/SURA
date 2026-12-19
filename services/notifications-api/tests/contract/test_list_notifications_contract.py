"""Contrato de `listNotifications` (SPEC-040, T062; cenarios 2.2 e 2.6; D10).

O corpo segue `NotificationPageEnvelope`: os campos de cada aviso, `actor` so quando ha
autor, `nextCursor` ausente na ultima pagina e a lista vazia sem aviso (40.04). Cursor e
`limit` invalidos sao 400 sem ecoar o valor. E as recusas de identidade: 401, 403 e 503.
"""

from __future__ import annotations

import uuid
from datetime import timedelta

import pytest
from notification_seed import seed_notification
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from stubs import user_token

from notifications_api.domain.notification import card_key_for

pytestmark = requires_postgres

PATH = "/api/v1/notifications"
ME = "user-1"


def test_lista_vazia(notifications_app: NotificationsTestApp) -> None:
    response = notifications_app.client.get(PATH, headers=user_token(ME))

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"items": []}}


def test_campos_do_aviso(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    occurred_at = app.clock.now - timedelta(minutes=5)
    first = seed_notification(
        app.session_factory,
        ME,
        occurred_at,
        item_id="file-123",
        actor_id="user-7",
        actor_name="Ana Souza",
        notification_id=uuid.UUID("018f2b1e-5c1a-7d11-9a2e-0d8a2f6f1c01"),
    )
    seed_notification(
        app.session_factory,
        ME,
        occurred_at - timedelta(minutes=1),
        item_id="file-9",
        actor_id="user-8",
        read_at=app.clock.now,
    )

    response = app.client.get(PATH, headers=user_token(ME))

    assert response.status_code == 200
    items = response.json()["data"]["items"]
    assert items[0] == {
        "id": str(first),
        "type": "files.fileReleased",
        "module": "files",
        "title": "Arquivo liberado",
        "summary": '"Planta" já aparece em Ver arquivos.',
        "actor": {"id": "user-7", "name": "Ana Souza"},
        "occurredAt": "2026-12-14T11:55:00Z",
        "isRead": False,
        "itemId": "file-123",
        "target": {"screen": "file", "params": {"fileId": "file-123"}},
        # Grupo do push (DEC-115, q2): a chave do cartao do modulo com a chave do grupo.
        "groupId": card_key_for("files", "files.fileReleased:file-123"),
    }
    # Autor sem nome cadastrado: so o id. Aviso lido: `isRead`.
    assert items[1]["actor"] == {"id": "user-8"}
    assert items[1]["isRead"] is True
    assert "nextCursor" not in response.json()["data"]


def test_aviso_sem_autor_nao_traz_actor(notifications_app: NotificationsTestApp) -> None:
    seed_notification(notifications_app.session_factory, ME, notifications_app.clock.now)

    [item] = notifications_app.client.get(PATH, headers=user_token(ME)).json()["data"]["items"]

    assert "actor" not in item


def test_padrao_de_30_por_pagina_e_cursor_na_pagina_cheia(
    notifications_app: NotificationsTestApp,
) -> None:
    for n in range(31):
        seed_notification(
            notifications_app.session_factory, ME, notifications_app.clock.now - timedelta(minutes=n)
        )

    data = notifications_app.client.get(PATH, headers=user_token(ME)).json()["data"]

    assert len(data["items"]) == 30
    assert 1 <= len(data["nextCursor"]) <= 256


@pytest.mark.parametrize(
    ("query", "field"),
    [
        ("?cursor=nao-e-um-cursor", "cursor"),
        ("?cursor=", "cursor"),
        (f"?cursor={'a' * 257}", "cursor"),
        ("?limit=0", "limit"),
        ("?limit=101", "limit"),
        ("?limit=abc", "limit"),
        ("?limit=10&limit=20", "limit"),
        ("?pagina=2", "pagina"),
    ],
    ids=[
        "cursor-invalido",
        "cursor-vazio",
        "cursor-longo",
        "limit-zero",
        "limit-alto",
        "limit-texto",
        "limit-repetido",
        "parametro-desconhecido",
    ],
)
def test_consulta_invalida_e_400(
    notifications_app: NotificationsTestApp, query: str, field: str
) -> None:
    response = notifications_app.client.get(f"{PATH}{query}", headers=user_token(ME))

    assert response.status_code == 400, response.text
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"]["field"] == field
    assert "nao-e-um-cursor" not in response.text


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
    notifications_app: NotificationsTestApp, headers: dict[str, str], status: int, code: str
) -> None:
    response = notifications_app.client.get(PATH, headers=headers)

    assert response.status_code == status
    assert response.json()["error"]["code"] == code


def test_auth_api_fora_e_503(notifications_app: NotificationsTestApp) -> None:
    notifications_app.identity.down = True

    response = notifications_app.client.get(PATH, headers=user_token(ME))

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
