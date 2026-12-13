"""Perfil restrito em grupos (SPEC-023, T054; cenarios 4.1 e 4.2; DEC-015 q4).

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from sqlalchemy import Engine, text

pytestmark = requires_postgres

BASE = "/api/v1/chat"
RESTRICTED = "chat.restrictedProfile.apply"
CONTACT = "chat.restrictedProfiles.contact"
CREATE = "chat.channels.create"


def _seed(chat_app: ChatTestApp) -> None:
    chat_app.users.put("dono", name="Dora Dona")
    chat_app.users.put("u-2", name="Bruno Costa")
    chat_app.users.put("rh", name="Rita RH", chat_permissions=[RESTRICTED])
    for number in range(25):
        chat_app.users.put(f"r-{number:02d}", name=f"Rosa {number:02d}", chat_permissions=[RESTRICTED])
        chat_app.users.put(f"c-{number:02d}", name=f"Rosa Comum {number:02d}")


def _group(chat_app: ChatTestApp, headers: dict[str, str], *members: str) -> Any:
    return chat_app.client.post(
        f"{BASE}/groups", json={"name": "Equipe", "participantIds": list(members)}, headers=headers
    )


def _groups(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT count(*) FROM conversations WHERE type = 'group'")
        ).scalar_one()


def test_cenario_4_1_sem_a_permissao_a_restrita_nao_aparece_e_a_api_recusa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)
    group_id = _group(chat_app, token("dono"), "u-2").json()["data"]["id"]

    page = chat_app.client.get(
        f"{BASE}/directory",
        params={"search": "rosa", "excludeRestricted": "true", "pageSize": 20},
        headers=token("dono"),
    ).json()["data"]
    # Paginas cheias: so os 25 sem a marcacao, 20 na primeira.
    assert len(page["items"]) == 20
    assert all(item["id"].startswith("c-") for item in page["items"])
    assert page["pagination"]["totalItems"] == 25

    added = chat_app.client.post(
        f"{BASE}/conversations/{group_id}/participants",
        json={"userIds": ["c-00", "rh"]},
        headers=token("dono"),
    )
    assert added.status_code == 403
    with clean_engine.connect() as connection:
        members = connection.execute(
            text(
                "SELECT count(*) FROM conversation_participants"
                " WHERE conversation_id = :c AND left_at IS NULL"
            ),
            {"c": group_id},
        ).scalar_one()
    assert members == 2


def test_cenario_4_2_com_a_permissao_adiciona_a_restrita(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    group_id = _group(chat_app, token("dono", CONTACT), "u-2").json()["data"]["id"]

    added = chat_app.client.post(
        f"{BASE}/conversations/{group_id}/participants",
        json={"userIds": ["rh"]},
        headers=token("dono", CONTACT),
    )

    assert added.status_code == 204


def test_criar_grupo_com_restrita_sem_a_permissao_nao_cria_nada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)

    response = _group(chat_app, token("dono"), "u-2", "rh")

    assert response.status_code == 403
    assert _groups(clean_engine) == 0


def test_canal_manual_nao_muda(chat_app: ChatTestApp) -> None:
    _seed(chat_app)

    response = chat_app.client.post(
        f"{BASE}/channels",
        json={"name": "Avisos", "participantIds": ["u-2", "rh"]},
        headers=token("dono", CREATE),
    )

    # Pendencia da PO no plano: o canal manual segue a regra atual.
    assert response.status_code == 201
