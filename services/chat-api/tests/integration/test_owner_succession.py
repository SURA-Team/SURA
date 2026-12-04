"""Inativacao do dono por `syncChatMember` (T061; cenario 3.7, FR-010b).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from chat_app import ChatTestApp, token
from chat_database import requires_postgres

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
