"""Perfil restrito em grupos (SPEC-023, T054; cenarios 4.1 e 4.2; DEC-015 q4) e em canais
manuais (T078; cenarios 4.7 e 4.8; DEC-121, ADR-064).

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
MANAGE = "chat.channels.manage"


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


def _channel(chat_app: ChatTestApp, headers: dict[str, str], *members: str) -> Any:
    return chat_app.client.post(
        f"{BASE}/channels",
        json={"name": "Avisos", "participantIds": list(members)},
        headers=headers,
    )


def _add(chat_app: ChatTestApp, channel_id: str, headers: dict[str, str], *users: str) -> Any:
    return chat_app.client.post(
        f"{BASE}/conversations/{channel_id}/participants",
        json={"userIds": list(users)},
        headers=headers,
    )


def _members(engine: Engine, conversation_id: str) -> set[str]:
    with engine.connect() as connection:
        return set(
            connection.execute(
                text(
                    "SELECT user_id FROM conversation_participants"
                    " WHERE conversation_id = :c AND left_at IS NULL"
                ),
                {"c": conversation_id},
            ).scalars()
        )


def test_cenario_4_7_canal_manual_com_restrita_sem_a_permissao_nao_cria_nada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)

    response = _channel(chat_app, token("dono", CREATE), "u-2", "rh")

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {"requiredPermission": CONTACT}
    with clean_engine.connect() as connection:
        manual = connection.execute(
            text("SELECT count(*) FROM conversations WHERE channel_kind = 'manual'")
        ).scalar_one()
    assert manual == 0


def test_cenario_4_7_dono_e_quem_gerencia_o_canal_nao_adicionam_a_restrita(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)
    channel_id = _channel(chat_app, token("dono", CREATE), "u-2").json()["data"]["id"]

    # `chat.channels.manage` gerencia o canal de outro dono, mas nao dispensa a permissao.
    for headers in (token("dono", CREATE), token("u-2", MANAGE)):
        response = _add(chat_app, channel_id, headers, "c-00", "rh")
        assert response.status_code == 403
        assert response.json()["error"]["details"] == {"requiredPermission": CONTACT}
    assert _members(clean_engine, channel_id) == {"dono", "u-2"}


def test_cenario_4_8_com_a_permissao_cria_o_canal_e_adiciona_a_restrita(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)

    created = _channel(chat_app, token("dono", CREATE, CONTACT), "u-2", "rh")
    other_id = _channel(chat_app, token("dono", CREATE), "u-2").json()["data"]["id"]
    added = _add(chat_app, other_id, token("u-2", MANAGE, CONTACT), "rh")

    assert created.status_code == 201
    assert _members(clean_engine, created.json()["data"]["id"]) == {"dono", "u-2", "rh"}
    assert added.status_code == 204
    assert _members(clean_engine, other_id) == {"dono", "u-2", "rh"}


def test_quem_ja_esta_no_canal_manual_e_passa_a_ser_restrita_continua(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)
    channel_id = _channel(chat_app, token("dono", CREATE), "u-2").json()["data"]["id"]
    chat_app.users.put("u-2", name="Bruno Costa", chat_permissions=[RESTRICTED])

    # Pedir de novo quem ja participa nao e recusa, e os demais entram (ADR-064, item 4).
    response = _add(chat_app, channel_id, token("dono", CREATE), "u-2", "c-00")

    assert response.status_code == 204
    assert _members(clean_engine, channel_id) == {"dono", "u-2", "c-00"}
