"""Contrato de `searchChatDirectory` (`GET /api/v1/chat/directory`; T047, cenario 1.1).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres

pytestmark = requires_postgres

URL = "/api/v1/chat/directory"
PROFILE_KEYS = {"id", "name", "status", "photoUrl", "jobTitle", "property", "contactRestricted"}
FORBIDDEN_KEYS = {"email", "phone", "cpf", "address", "birthDate"}


def _keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {k for v in value.values() for k in _keys(v)}
    if isinstance(value, list):
        return {k for v in value for k in _keys(v)}
    return set()


def _seed(chat_app: ChatTestApp) -> None:
    chat_app.structure.put_property("p-1")
    chat_app.users.put("eu", "active", "p-1", name="Ana Souza")
    chat_app.users.put("u-2", "active", "p-1", name="Bruno Costa", photo_file_id="foto-2")
    chat_app.users.put("u-3", "active", None, name="Ângela Lima")
    chat_app.users.put("u-4", "inactive", None, name="Bianca Inativa")


def _search(chat_app: ChatTestApp, **params: Any) -> Any:
    response = chat_app.client.get(URL, params=params, headers=token("eu"))
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body["data"]) == {"items", "pagination"}
    assert set(body["data"]["pagination"]) == {"page", "pageSize", "totalItems", "totalPages"}
    return body["data"]


def test_cenario_1_1_nome_foto_cargo_e_propriedade(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    [bruno] = _search(chat_app, search="bruno")["items"]

    assert bruno == {
        "id": "u-2",
        "name": "Bruno Costa",
        "status": "active",
        "photoUrl": "https://arquivos.local/foto-2?assinatura=x",
        "jobTitle": {"id": "job-1", "name": "Cargo job-1"},
        "property": {"id": "p-1", "name": "Hotel p-1"},
        # SPEC-023: so no diretorio.
        "contactRestricted": False,
    }


def test_sc_003_nenhuma_chave_de_contato_em_nenhum_nivel(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    data = _search(chat_app)
    assert not (_keys(data) & FORBIDDEN_KEYS)
    assert all(set(item) <= PROFILE_KEYS for item in data["items"])


def test_o_proprio_colaborador_e_o_inativo_nao_aparecem(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    data = _search(chat_app)
    assert [item["id"] for item in data["items"]] == ["u-3", "u-2"]
    assert data["pagination"]["totalItems"] == 2


def test_busca_sem_acento_e_sem_diferenca_de_maiusculas(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    assert [i["id"] for i in _search(chat_app, search="ANGELA")["items"]] == ["u-3"]


def test_sem_resultado_lista_vazia(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    data = _search(chat_app, search="ninguem")
    assert data["items"] == []
    assert data["pagination"]["totalItems"] == 0


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"search": "a"}, "search"),
        ({"search": "x" * 101}, "search"),
        ({"page": "0"}, "page"),
        ({"pageSize": "101"}, "pageSize"),
        ({"email": "a@b.c"}, "email"),
    ],
)
def test_parametro_invalido_responde_400(
    chat_app: ChatTestApp, params: dict[str, str], field: str
) -> None:
    response = chat_app.client.get(URL, params=params, headers=token("eu"))
    assert response.status_code == 400
    assert response.json()["error"]["details"]["field"] == field
    for value in params.values():
        assert value not in response.text or len(value) < 2


def test_sem_estrutura_os_itens_saem_sem_cargo_e_propriedade(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    chat_app.structure.down = True
    [bruno] = _search(chat_app, search="bruno")["items"]
    assert "jobTitle" not in bruno and "property" not in bruno
    assert bruno["name"] == "Bruno Costa"


def test_sem_usuarios_responde_503(chat_app: ChatTestApp) -> None:
    chat_app.users.down = True
    response = chat_app.client.get(URL, headers=token("eu"))
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_sem_token_responde_401(chat_app: ChatTestApp) -> None:
    assert chat_app.client.get(URL).status_code == 401


# `contactRestricted` (SPEC-023, T037; cenario 2.1).

RESTRICTED = "chat.restrictedProfile.apply"
CONTACT = "chat.restrictedProfiles.contact"


def test_pessoa_restrita_aparece_com_contact_restricted_para_quem_nao_tem_a_permissao(
    chat_app: ChatTestApp,
) -> None:
    _seed(chat_app)
    chat_app.users.put("rh", "active", None, name="Rita RH", chat_permissions=[RESTRICTED])

    [rita] = _search(chat_app, search="rita")["items"]
    with_contact = chat_app.client.get(
        URL, params={"search": "rita"}, headers=token("eu", CONTACT)
    ).json()["data"]["items"]

    assert rita["contactRestricted"] is True
    assert with_contact[0]["contactRestricted"] is False
    [bruno] = _search(chat_app, search="bruno")["items"]
    assert bruno["contactRestricted"] is False


def test_exclude_restricted_tira_a_pessoa_restrita_so_sem_a_permissao(
    chat_app: ChatTestApp,
) -> None:
    _seed(chat_app)
    chat_app.users.put("rh", "active", None, name="Rita RH", chat_permissions=[RESTRICTED])

    without = _search(chat_app, excludeRestricted="true")["items"]
    with_contact = chat_app.client.get(
        URL, params={"excludeRestricted": "true"}, headers=token("eu", CONTACT)
    ).json()["data"]["items"]

    assert "rh" not in [item["id"] for item in without]
    assert "rh" in [item["id"] for item in with_contact]
    assert chat_app.users.excluded_seen[-2:] == [RESTRICTED, None]


def test_exclude_restricted_invalido_responde_400(chat_app: ChatTestApp) -> None:
    response = chat_app.client.get(URL, params={"excludeRestricted": "talvez"}, headers=token("eu"))
    assert response.status_code == 400
