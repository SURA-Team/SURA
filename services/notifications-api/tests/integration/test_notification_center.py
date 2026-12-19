"""Lista da central no banco (SPEC-040, T062; cenarios 2.2 e 2.6; D10 e FR-019).

Ordem do mais novo para o mais antigo; cursor estavel com avisos na mesma hora; aviso
novo durante a leitura nao muda as paginas seguintes; aviso de outra pessoa e o de mais
de 30 dias ficam de fora, mesmo antes da rotina de guarda. Inclui o caminho completo:
publicar, despachar e ler na central.
"""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from notification_seed import event, publish, seed_notification
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from stubs import user_token

pytestmark = requires_postgres

PATH = "/api/v1/notifications"
ME = "user-1"


def _page(app: NotificationsTestApp, **params: Any) -> dict[str, Any]:
    response = app.client.get(PATH, params=params, headers=user_token(ME))
    assert response.status_code == 200, response.text
    return response.json()["data"]


def _read_all(app: NotificationsTestApp, limit: int) -> list[str]:
    ids: list[str] = []
    cursor: str | None = None
    while True:
        params: dict[str, Any] = {"limit": limit}
        if cursor:
            params["cursor"] = cursor
        data = _page(app, **params)
        ids.extend(item["id"] for item in data["items"])
        cursor = data.get("nextCursor")
        if cursor is None:
            return ids


def test_ordem_do_mais_novo_para_o_mais_antigo(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    old = seed_notification(app.session_factory, ME, app.clock.now - timedelta(hours=30))
    new = seed_notification(app.session_factory, ME, app.clock.now - timedelta(minutes=1))
    middle = seed_notification(app.session_factory, ME, app.clock.now - timedelta(hours=2))

    assert [item["id"] for item in _page(app)["items"]] == [str(new), str(middle), str(old)]


def test_cursor_estavel_com_avisos_na_mesma_hora(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    same_time = app.clock.now - timedelta(minutes=10)
    ids = {seed_notification(app.session_factory, ME, same_time) for _ in range(7)}
    ids.add(seed_notification(app.session_factory, ME, same_time - timedelta(seconds=1)))

    read = _read_all(app, limit=3)

    assert len(read) == len(set(read)) == 8
    assert set(read) == {str(i) for i in ids}
    # Na mesma hora, o desempate e o id, do maior para o menor.
    tied = [uuid.UUID(i) for i in read[:7]]
    assert tied == sorted(tied, reverse=True)


def test_aviso_novo_durante_a_leitura_nao_muda_as_paginas_seguintes(
    notifications_app: NotificationsTestApp,
) -> None:
    app = notifications_app
    for n in range(4):
        seed_notification(app.session_factory, ME, app.clock.now - timedelta(minutes=n + 1))
    first = _page(app, limit=2)

    newest = seed_notification(app.session_factory, ME, app.clock.now)
    second = _page(app, limit=2, cursor=first["nextCursor"])

    seen = [item["id"] for item in first["items"] + second["items"]]
    assert str(newest) not in seen
    assert len(set(seen)) == 4
    assert "nextCursor" not in second
    # Pedindo a primeira pagina de novo, o aviso novo aparece no topo.
    assert _page(app, limit=2)["items"][0]["id"] == str(newest)


def test_aviso_de_outra_pessoa_fica_de_fora(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    mine = seed_notification(app.session_factory, ME, app.clock.now)
    seed_notification(app.session_factory, "user-2", app.clock.now)

    assert [item["id"] for item in _page(app)["items"]] == [str(mine)]


def test_aviso_de_mais_de_30_dias_fica_de_fora_antes_da_rotina(
    notifications_app: NotificationsTestApp,
) -> None:
    app = notifications_app
    recent = seed_notification(app.session_factory, ME, app.clock.now - timedelta(days=29))
    seed_notification(app.session_factory, ME, app.clock.now - timedelta(days=30, seconds=1))

    assert [item["id"] for item in _page(app)["items"]] == [str(recent)]


def test_publicar_despachar_e_ler_na_central(dispatch_app: NotificationsTestApp) -> None:
    app = dispatch_app
    app.users.put(ME)
    app.users.put("user-7", name="Ana Souza")

    publish(
        app,
        event(
            "conv-1",
            "users.invitationCancelled",
            app.clock.now,
            [ME],
            "user-91",
            params={
                "invitedEmail": "marina.souza@exemplo.com",
                "reason": "sector_inactivated",
                "propertyName": "Hotel Batel",
                "resourceName": "Recepção",
            },
            actor_id="user-7",
        ),
    )

    [item] = _page(app)["items"]
    assert item["title"] == "Convite cancelado"
    assert item["summary"] == (
        "O convite de marina.souza@exemplo.com para Hotel Batel foi cancelado porque "
        "Ana Souza inativou o setor Recepção."
    )
    assert item["actor"] == {"id": "user-7", "name": "Ana Souza"}
    assert item["target"] == {"screen": "notificationCenter", "params": {}}
    # O grupo do push agrupado, para a central pôr os avisos dele no topo (DEC-115, q2).
    assert len(item["groupId"]) == 64
    assert int(item["groupId"], 16) >= 0
    assert item["isRead"] is False
