"""Inativacao do dono por `syncChatMember` (T061; cenario 3.7, FR-010b).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from sqlalchemy import text

pytestmark = requires_postgres

BASE = "/api/v1/chat/conversations"


def test_cenario_3_7_inativar_o_dono_passa_ao_participante_mais_antigo(
    chat_app: ChatTestApp,
) -> None:
    for user_id in ("dono", "u-2", "u-3", "u-4"):
        chat_app.users.put(user_id, "active")
    group_id = chat_app.client.post(
        "/api/v1/chat/groups",
        json={"name": "Turno", "participantIds": ["u-2"]},
        headers=token("dono"),
    ).json()["data"]["id"]
    chat_app.client.post(
        f"{BASE}/{group_id}/participants", json={"userIds": ["u-3"]}, headers=token("dono")
    )
    chat_app.client.post(
        f"{BASE}/{group_id}/participants", json={"userIds": ["u-4"]}, headers=token("dono")
    )

    response = chat_app.client.put(
        "/api/v1/chat/members/dono",
        json={"status": "inactive", "propertyId": None, "effectiveAt": "2099-01-01T00:00:00Z"},
    )
    assert response.status_code == 204

    detail = chat_app.client.get(f"{BASE}/{group_id}", headers=token("u-3")).json()["data"]
    assert detail["owner"]["id"] == "u-2"
    assert detail["participantsCount"] == 3

    history = chat_app.client.get(f"{BASE}/{group_id}/history", headers=token("u-3")).json()
    actions = [(i["action"], i.get("reason")) for i in history["data"]["items"]]
    assert ("ownerChanged", "ownerInactivated") in actions
    assert ("participantDeparted", "inactivation") in actions


def test_inativar_o_dono_do_canal_manual_faz_o_sucessor_publicar(
    chat_app: ChatTestApp,
) -> None:
    """No canal manual, o novo dono passa a publicar, mesmo sem ter sido publicador.

    A API deriva o `canPublish` do dono pelo papel; o teste confere tambem o periodo
    gravado, que a promocao precisa deixar com `can_publish` ligado.
    """

    for user_id in ("dono", "u-2", "u-3"):
        chat_app.users.put(user_id, "active")
    response = chat_app.client.post(
        "/api/v1/chat/channels",
        json={"name": "Avisos", "participantIds": ["u-2", "u-3"], "publisherIds": []},
        headers=token("dono", "chat.channels.create"),
    )
    assert response.status_code == 201, response.text
    channel_id = response.json()["data"]["id"]

    response = chat_app.client.put(
        "/api/v1/chat/members/dono",
        json={"status": "inactive", "propertyId": None, "effectiveAt": "2099-01-01T00:00:00Z"},
    )
    assert response.status_code == 204

    detail = chat_app.client.get(f"{BASE}/{channel_id}", headers=token("u-2")).json()["data"]
    assert detail["owner"]["id"] == "u-2"
    assert detail["viewer"]["canPublish"] is True
    outro = chat_app.client.get(f"{BASE}/{channel_id}", headers=token("u-3")).json()["data"]
    assert outro["viewer"]["canPublish"] is False
    with chat_app.session_factory() as session:
        gravado = session.execute(
            text(
                "SELECT role, can_publish FROM conversation_participants"
                " WHERE conversation_id = :id AND user_id = 'u-2' AND left_at IS NULL"
            ),
            {"id": channel_id},
        ).one()
    assert tuple(gravado) == ("owner", True)
