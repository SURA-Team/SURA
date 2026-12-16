"""`listUserDirectory` e `lookupUserDirectory` do contrato de Usuarios (SPEC-022, T024;
SPEC-035, T048).

Diretorio de colaboradores consumido pelo Servico de Chat (DEC-003 q3, ADR-042) e pelo
Servico de Gerenciamento de Tarefas (ADR-047): so `id`, `name`, `status`, `photoFileId`,
`propertyId`, `sectorId` e `jobTitleId`, nunca e-mail, telefone, CPF ou endereco. A
autenticacao do servico chamador segue o ADR-031.

A SPEC-023 (T008, ADR-045) acrescenta `chatPermissions` aos itens e o parametro
`excludeChatPermission` a `listUserDirectory`.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from sura_common.service_auth import ServiceTokenVerifier
from sura_common.service_auth.testing import ServiceTokenIssuer

from users_api.api.dependencies import get_chat_directory, get_users_settings
from users_api.api.internal_auth import SERVICE_IDENTIFIER, get_service_token_verifier
from users_api.infrastructure.database import (
    Base,
    PermissionModel,
    RoleModel,
    RolePermissionModel,
    UserModel,
    UserOfficialLinkModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_chat_directory import PostgresChatDirectory
from users_api.main import app
from users_api.settings import load_users_settings

LIST_PATH = "/api/v1/users/directory"
LOOKUP_PATH = "/api/v1/users/directory/lookup"
ENTRY_FIELDS = {
    "id",
    "name",
    "status",
    "photoFileId",
    "propertyId",
    "sectorId",
    "jobTitleId",
    "chatPermissions",
}
CONTACT_FIELDS = {"email", "phone", "cpf", "address"}
ISSUER = ServiceTokenIssuer()

# (id, situacao, nome, sobrenome, foto, vinculo (propriedade, cargo) ou None)
USERS: list[tuple[str, str, str | None, str | None, str | None, tuple[str, str] | None]] = [
    ("user-ana", "active", "Ana", "Prado", "file-ana", ("property-1", "job-recepcao")),
    ("user-alvaro", "active", "Álvaro", "Souza", None, ("property-2", "job-gerente")),
    ("user-bruno", "active", "Bruno", "Costa", None, None),
    ("user-joao", "active", "João", "Ávila", "file-joao", ("property-1", "job-recepcao")),
    ("user-b-ze", "active", "Zé", "Lima", None, None),
    ("user-a-ze", "active", "Ze", "Lima", None, None),
    ("user-sem-nome", "active", None, None, None, None),
    # A inativacao encerra o vinculo (RN-USER-82), embora os ids continuem guardados.
    ("user-inativo", "inactive", "Ana", "Inativa", "file-inativo", ("property-1", "job-recepcao")),
    ("user-convidado", "invited", None, None, None, ("property-1", "job-recepcao")),
    ("user-pendente", "registration_pending", None, None, None, ("property-1", "job-recepcao")),
    ("user-bloqueado", "blocked", "Ana", "Bloqueada", None, ("property-2", "job-gerente")),
]
ACTIVE_ORDER = [
    "user-alvaro",
    "user-ana",
    "user-bruno",
    "user-joao",
    "user-a-ze",
    "user-b-ze",
    "user-sem-nome",
]


@dataclass
class Harness:
    client: TestClient
    factory: sessionmaker[Session]

    def list_items(self, **params: Any) -> list[dict[str, Any]]:
        response = self.client.get(LIST_PATH, params=params)
        assert response.status_code == 200, response.text
        return response.json()["data"]["items"]

    def lookup_ids(self, ids: list[str]) -> list[str]:
        response = self.client.get(LOOKUP_PATH, params={"id": ids})
        assert response.status_code == 200, response.text
        return [item["id"] for item in response.json()["data"]["items"]]

    def add_active(self, user_id: str, first_name: str) -> None:
        with self.factory.begin() as session:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status="active",
                    first_name=first_name,
                    last_name="Extra",
                )
            )


@pytest.fixture
def harness() -> Iterator[Harness]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    with factory.begin() as session:
        for index, (user_id, status, first, last, photo, link) in enumerate(USERS):
            # Todos tem dados de contato, para mostrar que eles nunca saem.
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    first_name=first,
                    last_name=last,
                    photo_file_id=photo,
                    cpf=f"{index:011d}",
                    phone="+5511999990000",
                    address_postal_code="01001000",
                    address_street="Praca da Se",
                    address_district="Se",
                    address_city="Sao Paulo",
                    address_state="SP",
                )
            )
            session.flush()
            if link is not None:
                session.add(
                    UserOfficialLinkModel(
                        user_id=user_id,
                        property_id=link[0],
                        sector_id="sector-1",
                        job_title_id=link[1],
                    )
                )

    app.dependency_overrides[get_chat_directory] = lambda: PostgresChatDirectory(factory)
    try:
        yield Harness(TestClient(app), factory)
    finally:
        app.dependency_overrides.clear()


def _assert_entry_schema(item: dict[str, Any]) -> None:
    """`UserDirectoryEntry`: `id` e `status` obrigatorios, sem campo extra nem contato."""

    assert set(item) <= ENTRY_FIELDS
    assert {"id", "status"} <= set(item)
    assert CONTACT_FIELDS.isdisjoint(item)
    assert all(isinstance(value, str) for key, value in item.items() if key != "chatPermissions")
    # `chatPermissions` vem sempre: so codigos `chat.*`, vazio quando nao ha nenhum.
    assert isinstance(item["chatPermissions"], list)
    assert all(code.startswith("chat.") for code in item["chatPermissions"])


def _assert_validation_error(response: Any, *secrets: str) -> None:
    assert response.status_code == 400
    assert response.json()["success"] is False
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    for secret in secrets:
        assert secret not in response.text


# Campos de `UserDirectoryEntry`, sem chaves de contato.


def test_list_responde_no_formato_do_contrato_sem_contato(harness: Harness) -> None:
    response = harness.client.get(LIST_PATH)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"success", "data"}
    assert body["success"] is True
    assert set(body["data"]) == {"items", "pagination"}
    for item in body["data"]["items"]:
        _assert_entry_schema(item)
    # Nenhum dado de contato aparece em lugar nenhum da resposta.
    for contact in ("@exemplo.com", "+5511999990000", "01001000", "Praca da Se"):
        assert contact not in response.text


def test_list_traz_foto_e_vinculo_oficial_so_quando_existem(harness: Harness) -> None:
    items = {item["id"]: item for item in harness.list_items(pageSize=100)}

    assert items["user-ana"] == {
        "id": "user-ana",
        "name": "Ana Prado",
        "status": "active",
        "photoFileId": "file-ana",
        "propertyId": "property-1",
        "sectorId": "sector-1",
        "jobTitleId": "job-recepcao",
        "chatPermissions": [],
    }
    assert items["user-bruno"] == {
        "id": "user-bruno",
        "name": "Bruno Costa",
        "status": "active",
        "chatPermissions": [],
    }
    # Ativo sem nome: `name` ausente, como em `User`.
    assert items["user-sem-nome"] == {
        "id": "user-sem-nome",
        "status": "active",
        "chatPermissions": [],
    }


def test_lookup_responde_no_formato_do_contrato_sem_contato(harness: Harness) -> None:
    response = harness.client.get(
        LOOKUP_PATH, params={"id": [user_id for user_id, *_ in USERS]}
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"success", "data"}
    assert set(body["data"]) == {"items"}
    for item in body["data"]["items"]:
        _assert_entry_schema(item)
    for contact in ("@exemplo.com", "+5511999990000", "01001000", "Praca da Se"):
        assert contact not in response.text


# `listUserDirectory`: so `active`.


def test_list_so_traz_ativos(harness: Harness) -> None:
    items = harness.list_items(pageSize=100)

    assert {item["status"] for item in items} == {"active"}
    assert {item["id"] for item in items} == set(ACTIVE_ORDER)


# Ordem pelo nome e, no empate, pelo `id`.


def test_list_ordena_pelo_nome_sem_acento_e_desempata_pelo_id(harness: Harness) -> None:
    # "Álvaro" vem antes de "Ana"; "Ze Lima" e "Zé Lima" empatam e saem pelo `id`; quem
    # ainda nao tem nome fica no fim.
    assert [item["id"] for item in harness.list_items(pageSize=100)] == ACTIVE_ORDER


def test_list_ordena_igual_com_busca(harness: Harness) -> None:
    assert [item["id"] for item in harness.list_items(search="ze")] == ["user-a-ze", "user-b-ze"]


# Busca so pelo nome, sem acento e sem diferenca de maiusculas.


@pytest.mark.parametrize("search", ["ana", "ANA", "Âna", "áNA"])
def test_busca_ignora_caixa_e_acento(harness: Harness, search: str) -> None:
    # Inativo e bloqueado tambem se chamam Ana, mas nao sao ativos.
    assert [item["id"] for item in harness.list_items(search=search)] == ["user-ana"]


def test_busca_encontra_nome_gravado_com_acento(harness: Harness) -> None:
    assert [item["id"] for item in harness.list_items(search="AVILA")] == ["user-joao"]
    assert [item["id"] for item in harness.list_items(search="alvaro souza")] == ["user-alvaro"]
    assert [item["id"] for item in harness.list_items(search="joão")] == ["user-joao"]


def test_busca_nunca_compara_com_o_email(harness: Harness) -> None:
    # "exemplo" e "user-" so existem no e-mail e no id.
    assert harness.list_items(search="exemplo") == []
    assert harness.list_items(search="user-ana") == []


def test_busca_sem_resultado_responde_200_com_lista_vazia(harness: Harness) -> None:
    response = harness.client.get(LIST_PATH, params={"search": "ninguem"})

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "items": [],
            "pagination": {"page": 1, "pageSize": 20, "totalItems": 0, "totalPages": 0},
        },
    }


# Paginacao (`Page` e `PageSize`, padrao 20 e maximo 100).


def test_list_pagina_com_padrao_20(harness: Harness) -> None:
    for number in range(20):
        harness.add_active(f"user-extra-{number:02d}", f"Extra{number:02d}")

    response = harness.client.get(LIST_PATH)

    data = response.json()["data"]
    assert len(data["items"]) == 20
    assert data["pagination"] == {
        "page": 1,
        "pageSize": 20,
        "totalItems": 27,
        "totalPages": 2,
    }


def test_list_percorre_as_paginas_sem_repetir(harness: Harness) -> None:
    pages = [harness.list_items(page=page, pageSize=3) for page in (1, 2, 3)]

    assert [item["id"] for page in pages for item in page] == ACTIVE_ORDER


def test_pagina_alem_da_ultima_devolve_a_ultima(harness: Harness) -> None:
    response = harness.client.get(LIST_PATH, params={"page": 50, "pageSize": 3})

    data = response.json()["data"]
    assert [item["id"] for item in data["items"]] == ["user-sem-nome"]
    assert data["pagination"] == {"page": 3, "pageSize": 3, "totalItems": 7, "totalPages": 3}


def test_search_com_2_e_com_100_caracteres_e_aceita(harness: Harness) -> None:
    assert harness.client.get(LIST_PATH, params={"search": "an"}).status_code == 200
    assert harness.client.get(LIST_PATH, params={"search": "x" * 100}).status_code == 200


@pytest.mark.parametrize(
    "query_string",
    [
        "search=a",
        "search=",
        "search=" + "x" * 101,
        "search=ana&search=bruno",
        "page=0",
        "page=abc",
        "pageSize=0",
        "pageSize=101",
        "desconhecido=valor-secreto",
        "email=valor-secreto",
        "propertyId=",
        "propertyId=" + "x" * 65,
        "propertyId=property-1&propertyId=property-2",
    ],
    ids=[
        "search-1",
        "search-vazio",
        "search-101",
        "search-repetido",
        "page-0",
        "page-abc",
        "pageSize-0",
        "pageSize-101",
        "parametro-desconhecido",
        "email",
        "propertyId-vazio",
        "propertyId-65",
        "propertyId-repetido",
    ],
)
def test_list_parametro_invalido_retorna_400_sem_ecoar_o_valor(
    harness: Harness, query_string: str
) -> None:
    response = harness.client.get(f"{LIST_PATH}?{query_string}")

    _assert_validation_error(response, "valor-secreto", "bruno", "x" * 101, "abc")


# `propertyId` em `listUserDirectory` (SPEC-035, T045).


def test_list_com_propertyId_traz_so_os_ativos_da_propriedade(harness: Harness) -> None:
    # Inativo, convidado e com cadastro pendente da property-1 ficam de fora.
    assert [item["id"] for item in harness.list_items(propertyId="property-1")] == [
        "user-ana",
        "user-joao",
    ]


def test_list_com_propertyId_mantem_o_formato_e_traz_o_setor(harness: Harness) -> None:
    for item in harness.list_items(propertyId="property-2"):
        _assert_entry_schema(item)
        assert item["propertyId"] == "property-2"
        assert item["sectorId"] == "sector-1"


@pytest.mark.parametrize("property_id", ["property-inexistente", "x" * 64])
def test_list_com_propertyId_sem_colaboradores_devolve_lista_vazia(
    harness: Harness, property_id: str
) -> None:
    response = harness.client.get(LIST_PATH, params={"propertyId": property_id})

    assert response.status_code == 200
    assert response.json()["data"]["items"] == []
    assert response.json()["data"]["pagination"]["totalItems"] == 0


def test_list_com_propertyId_e_busca_combina_os_dois(harness: Harness) -> None:
    assert [
        item["id"] for item in harness.list_items(propertyId="property-1", search="joao")
    ] == ["user-joao"]
    assert harness.list_items(propertyId="property-2", search="joao") == []


# `lookupUserDirectory`: qualquer situacao, ordem dos identificadores, inexistente fora
# da lista e repetido uma vez so.


def test_lookup_segue_a_ordem_dos_identificadores(harness: Harness) -> None:
    ids = ["user-joao", "user-ana", "user-sem-nome", "user-alvaro"]

    assert harness.lookup_ids(ids) == ids


def test_lookup_traz_qualquer_situacao(harness: Harness) -> None:
    ids = [user_id for user_id, *_ in USERS]
    response = harness.client.get(LOOKUP_PATH, params={"id": ids})

    items = response.json()["data"]["items"]
    assert [item["id"] for item in items] == ids
    assert [item["status"] for item in items] == [status for _, status, *_ in USERS]


def test_lookup_inativo_sai_sem_vinculo(harness: Harness) -> None:
    response = harness.client.get(LOOKUP_PATH, params={"id": "user-inativo"})

    assert response.json()["data"]["items"] == [
        {
            "id": "user-inativo",
            "name": "Ana Inativa",
            "status": "inactive",
            "photoFileId": "file-inativo",
            "chatPermissions": [],
        }
    ]


def test_lookup_identificador_inexistente_fica_fora_da_lista(harness: Harness) -> None:
    assert harness.lookup_ids(["user-999", "user-ana", "user-000"]) == ["user-ana"]


def test_lookup_so_com_inexistentes_responde_200_com_lista_vazia(harness: Harness) -> None:
    response = harness.client.get(LOOKUP_PATH, params={"id": ["user-999", "user-000"]})

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"items": []}}


def test_lookup_repetido_volta_uma_vez_na_primeira_posicao(harness: Harness) -> None:
    ids = ["user-bruno", "user-ana", "user-bruno", "user-ana", "user-joao"]

    assert harness.lookup_ids(ids) == ["user-bruno", "user-ana", "user-joao"]


# Limite de 100 identificadores, contados como enviados, e ate 64 caracteres cada.


def test_lookup_aceita_100_identificadores_contados_com_os_repetidos(harness: Harness) -> None:
    ids = ["user-ana"] * 50 + [f"user-{number}" for number in range(50)]

    assert harness.lookup_ids(ids) == ["user-ana"]


def test_lookup_aceita_identificador_com_64_caracteres(harness: Harness) -> None:
    assert harness.lookup_ids(["u" * 64]) == []


@pytest.mark.parametrize(
    "query_string",
    [
        "&".join(["id=user-ana"] * 101),
        "&".join(f"id=user-{number}" for number in range(101)),
        "",
        "id=",
        "id=" + "u" * 65,
        "id=user-ana&desconhecido=valor-secreto",
        "id=%00",
    ],
    ids=[
        "101-repetidos",
        "101-distintos",
        "sem-id",
        "id-vazio",
        "id-65",
        "parametro-desconhecido",
        "caractere-de-controle",
    ],
)
def test_lookup_parametro_invalido_retorna_400_sem_ecoar_o_valor(
    harness: Harness, query_string: str
) -> None:
    response = harness.client.get(f"{LOOKUP_PATH}?{query_string}")

    _assert_validation_error(response, "valor-secreto", "u" * 65)


# Consumidor diferente de `chat` e de `gerenciamento-de-tarefas` recusado com o token
# exigido (ADR-031).


def _use_environment(env: str) -> None:
    # Fora de local e test, o users-api nao sobe sem o segredo do token de servico (T086).
    settings = load_users_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": "segredo-de-teste"})
    verifier = ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=settings.jwt_issuer, audience=SERVICE_IDENTIFIER
    )
    app.dependency_overrides[get_users_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: verifier


def _bearer(caller: str) -> dict[str, str]:
    token = ISSUER.issue(caller=caller, audience=SERVICE_IDENTIFIER)
    return {"Authorization": f"Bearer {token}"}


REQUESTS = [(LIST_PATH, {}), (LOOKUP_PATH, {"id": "user-ana"})]
REQUEST_IDS = ["listUserDirectory", "lookupUserDirectory"]


@pytest.mark.parametrize("env", ["development", "production"])
@pytest.mark.parametrize(("path", "params"), REQUESTS, ids=REQUEST_IDS)
def test_sem_token_de_servico_retorna_401(
    harness: Harness, env: str, path: str, params: dict[str, str]
) -> None:
    _use_environment(env)

    response = harness.client.get(path, params=params)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


@pytest.mark.parametrize(
    "caller", ["estrutura-organizacional", "autenticacao-e-acessos", "arquivos", "usuarios"]
)
@pytest.mark.parametrize(("path", "params"), REQUESTS, ids=REQUEST_IDS)
def test_consumidor_fora_da_lista_retorna_403(
    harness: Harness, caller: str, path: str, params: dict[str, str]
) -> None:
    _use_environment("production")

    response = harness.client.get(path, params=params, headers=_bearer(caller))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert "user-ana" not in response.text


@pytest.mark.parametrize("caller", ["chat", "gerenciamento-de-tarefas"])
@pytest.mark.parametrize("env", ["development", "production"])
@pytest.mark.parametrize(("path", "params"), REQUESTS, ids=REQUEST_IDS)
def test_consumidor_da_lista_com_token_de_servico_e_atendido(
    harness: Harness, env: str, caller: str, path: str, params: dict[str, str]
) -> None:
    _use_environment(env)

    response = harness.client.get(path, params=params, headers=_bearer(caller))

    assert response.status_code == 200
    assert "user-ana" in {item["id"] for item in response.json()["data"]["items"]}


# `chatPermissions` e `excludeChatPermission` (SPEC-023, T008, ADR-045).

RESTRICTED = "chat.restrictedProfile.apply"
CONTACT = "chat.restrictedProfiles.contact"
CHAT_CODES = (
    "chat.generalChannel.publish",
    "chat.channels.create",
    "chat.channels.manage",
    RESTRICTED,
    CONTACT,
)


def _grant_roles(harness: Harness) -> None:
    """Perfis de teste: restrito, com contato so com escopo, com permissao descontinuada,
    o `admin` e um perfil com permissao de outro modulo."""

    with harness.factory.begin() as session:
        for code in CHAT_CODES:
            session.add(
                PermissionModel(code=code, service="chat", description=code, allowed_scopes=[])
            )
        session.add_all(
            [
                PermissionModel(
                    code="chat.legacy.read",
                    service="chat",
                    description="descontinuada",
                    allowed_scopes=[],
                    discontinued=True,
                ),
                PermissionModel(
                    code="users.users.read",
                    service="users",
                    description="outro modulo",
                    allowed_scopes=["property"],
                ),
            ]
        )
        session.add_all(
            [
                RoleModel(code="admin", name="Administrador", protected=True),
                RoleModel(code="rh", name="RH"),
                RoleModel(code="lideranca", name="Liderança"),
                RoleModel(code="escopo", name="Só com escopo"),
            ]
        )
        session.flush()
        session.add_all(
            [
                RolePermissionModel(role_code="rh", permission_code=RESTRICTED),
                RolePermissionModel(role_code="rh", permission_code="users.users.read"),
                RolePermissionModel(role_code="rh", permission_code="chat.legacy.read"),
                RolePermissionModel(role_code="lideranca", permission_code=CONTACT),
                RolePermissionModel(
                    role_code="lideranca", permission_code="chat.channels.create"
                ),
                RolePermissionModel(
                    role_code="escopo", permission_code=CONTACT, scope="property"
                ),
                # Ana: restrita e lideranca ao mesmo tempo (uniao dos perfis).
                UserRoleModel(user_id="user-ana", role_code="rh"),
                UserRoleModel(user_id="user-ana", role_code="lideranca"),
                UserRoleModel(user_id="user-joao", role_code="rh"),
                UserRoleModel(user_id="user-alvaro", role_code="admin"),
                UserRoleModel(user_id="user-bruno", role_code="escopo"),
                UserRoleModel(user_id="user-inativo", role_code="rh"),
            ]
        )


def _permissions(items: list[dict[str, Any]]) -> dict[str, list[str]]:
    return {item["id"]: item["chatPermissions"] for item in items}


def test_chat_permissions_pela_uniao_dos_perfis_so_sem_escopo(harness: Harness) -> None:
    _grant_roles(harness)

    permissions = _permissions(harness.list_items(pageSize=100))

    # Uniao dos perfis, sem a permissao de outro modulo nem a descontinuada.
    assert permissions["user-ana"] == ["chat.channels.create", RESTRICTED, CONTACT]
    assert permissions["user-joao"] == [RESTRICTED]
    # A concessao so com escopo nao conta (fail closed).
    assert permissions["user-bruno"] == []
    # Sem perfil nenhum: lista vazia.
    assert permissions["user-sem-nome"] == []


def test_admin_recebe_todas_as_permissoes_chat_ativas(harness: Harness) -> None:
    _grant_roles(harness)

    permissions = _permissions(harness.list_items(pageSize=100))

    assert permissions["user-alvaro"] == sorted(CHAT_CODES)
    assert "chat.legacy.read" not in permissions["user-alvaro"]


def test_lookup_traz_chat_permissions_em_qualquer_situacao(harness: Harness) -> None:
    _grant_roles(harness)

    response = harness.client.get(
        LOOKUP_PATH, params={"id": ["user-inativo", "user-joao", "user-bruno"]}
    )

    assert _permissions(response.json()["data"]["items"]) == {
        "user-inativo": [RESTRICTED],
        "user-joao": [RESTRICTED],
        "user-bruno": [],
    }


def test_exclude_chat_permission_tira_antes_da_paginacao(harness: Harness) -> None:
    _grant_roles(harness)

    # Sem ana e joao (restritos) e alvaro (admin, tem todas); as paginas continuam cheias.
    excluded = {"user-ana", "user-joao", "user-alvaro"}
    expected = [user_id for user_id in ACTIVE_ORDER if user_id not in excluded]
    response = harness.client.get(
        LIST_PATH, params={"excludeChatPermission": RESTRICTED, "pageSize": 2}
    )
    data = response.json()["data"]

    assert response.status_code == 200
    assert [item["id"] for item in data["items"]] == expected[:2]
    assert data["pagination"] == {
        "page": 1,
        "pageSize": 2,
        "totalItems": len(expected),
        "totalPages": 2,
    }
    pages = [
        harness.list_items(excludeChatPermission=RESTRICTED, page=page, pageSize=2)
        for page in (1, 2)
    ]
    assert [item["id"] for page in pages for item in page] == expected


def test_exclude_chat_permission_ignora_a_concessao_com_escopo(harness: Harness) -> None:
    _grant_roles(harness)

    ids = [item["id"] for item in harness.list_items(excludeChatPermission=CONTACT, pageSize=100)]

    # Bruno so tem `contact` com escopo: continua na lista; Ana e Alvaro (admin) saem.
    assert "user-bruno" in ids
    assert "user-ana" not in ids
    assert "user-alvaro" not in ids


def test_exclude_chat_permission_combina_com_a_busca(harness: Harness) -> None:
    _grant_roles(harness)

    assert harness.list_items(search="ana", excludeChatPermission=RESTRICTED) == []
    assert [
        item["id"] for item in harness.list_items(search="ana", excludeChatPermission=CONTACT)
    ] == []
    assert [
        item["id"]
        for item in harness.list_items(search="bruno", excludeChatPermission=RESTRICTED)
    ] == ["user-bruno"]


@pytest.mark.parametrize(
    "value",
    [
        "users.users.read",
        "auth.sessions.revoke",
        "chat",
        "chat.restrictedProfile",
        "chat.restricted.profile.apply",
        "Chat.restrictedProfile.apply",
        "",
    ],
)
def test_exclude_chat_permission_com_outro_prefixo_responde_400(
    harness: Harness, value: str
) -> None:
    response = harness.client.get(LIST_PATH, params={"excludeChatPermission": value})

    _assert_validation_error(response)


def test_exclude_chat_permission_repetido_responde_400(harness: Harness) -> None:
    response = harness.client.get(
        f"{LIST_PATH}?excludeChatPermission={RESTRICTED}&excludeChatPermission={CONTACT}"
    )

    _assert_validation_error(response)
