"""listPropertyUserLinks e countPropertyUserLinks do contrato de Usuarios (TASK-USER-003).

A Auth API e simulada: `getCurrentUserPermissions` ainda nao esta implementada
(TASK-AUTH-018). O resolvedor real tem testes proprios.
"""

from __future__ import annotations

from collections.abc import Iterator
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_official_link_repository,
    get_permission_resolver,
    get_user_link_repository,
)
from users_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from users_api.domain.permissions import LINKS_READ, GrantedPermission, Principal
from users_api.infrastructure.database import (
    Base,
    UserModel,
    UserOfficialLinkModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.infrastructure.postgres_user_link_repository import (
    PostgresUserLinkRepository,
)
from users_api.main import app

LINKS_PATH = "/api/v1/users/links"
COUNTS_PATH = "/api/v1/users/link-counts"
AUTHORIZED = {"Authorization": "Bearer com-permissao"}
# (id, situacao, nome, sobrenome, propriedade, setor, cargo)
USERS = [
    ("user-1", "active", "Adriana", "Almeida", "property-1", "sector-reception", "job-title-receptionist"),
    ("user-4", "registration_pending", None, None, "property-1", "sector-kitchen", "job-title-cook"),
    ("user-7", "blocked", "Gabriela", "Heck", "property-1", "sector-reception", "job-title-receptionist"),
    ("user-2", "inactive", "Bruno", "Carvalho", "property-1", "sector-reception", "job-title-receptionist"),
    ("user-3", "invited", None, None, "property-1", "sector-kitchen", "job-title-cook"),
    ("user-5", "invitation_expired", None, None, "property-2", "sector-reception", "job-title-receptionist"),
]


class FakeResolver:
    """Permissoes por token, no lugar da Auth API."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str | None]] = []

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        self.calls.append((access_token, correlation_id))
        errors = {
            "recusado": AccessTokenRejectedError,
            "senha-temporaria": PasswordChangeRequiredError,
            "auth-fora": PermissionResolutionUnavailableError,
        }
        if access_token in errors:
            raise errors[access_token]
        granted = {
            "com-permissao": (GrantedPermission(LINKS_READ),),
            # Escopo ainda nao e avaliado: fail closed, como no org-api.
            "com-escopo": (GrantedPermission(LINKS_READ, "property"),),
        }

        return Principal(permissions=granted.get(access_token, ()))


@pytest.fixture
def api() -> Iterator[SimpleNamespace]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)

    with factory.begin() as session:
        for user_id, status, first, last, *_ in USERS:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    first_name=first,
                    last_name=last,
                )
            )
        session.flush()
        for user_id, *_, property_id, sector_id, job_title_id in USERS:
            session.add(
                UserOfficialLinkModel(
                    user_id=user_id,
                    property_id=property_id,
                    sector_id=sector_id,
                    job_title_id=job_title_id,
                )
            )

    resolver = FakeResolver()
    app.dependency_overrides[get_user_link_repository] = lambda: PostgresUserLinkRepository(
        factory
    )
    app.dependency_overrides[get_permission_resolver] = lambda: resolver
    app.dependency_overrides[get_official_link_repository] = lambda: PostgresOfficialLinkRepository(
        factory
    )

    try:
        yield SimpleNamespace(client=TestClient(app), resolver=resolver, factory=factory)
    finally:
        app.dependency_overrides.clear()


def _link(user_id: str, sector_id: str, job_title_id: str, name: str | None = None) -> dict:
    item = {"id": user_id, "name": name} if name else {"id": user_id}

    return item | {
        "email": f"{user_id}@exemplo.com",
        "sectorId": sector_id,
        "jobTitleId": job_title_id,
    }


def _count(property_id: str, collaborators: int, pending: int) -> dict:
    return {
        "propertyId": property_id,
        "collaboratorsCount": collaborators,
        "pendingInvitationsCount": pending,
    }


def _error(code: str, message: str, details: dict | None = None) -> dict:
    return {
        "success": False,
        "error": {"code": code, "message": message, "details": details or {}},
    }


def test_lista_so_os_colaboradores_por_nome_e_sem_nome_por_ultimo(api) -> None:
    response = api.client.get(LINKS_PATH, params={"propertyId": "property-1"}, headers=AUTHORIZED)

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "items": [
                _link("user-1", "sector-reception", "job-title-receptionist", "Adriana Almeida"),
                _link("user-7", "sector-reception", "job-title-receptionist", "Gabriela Heck"),
                # registration_pending conta, mas ainda nao tem nome.
                _link("user-4", "sector-kitchen", "job-title-cook"),
            ],
            "pagination": {"page": 1, "pageSize": 20, "totalItems": 3, "totalPages": 1},
        },
    }


def test_contagem_um_item_por_propriedade_distinta_na_ordem_recebida(api) -> None:
    ids = ["property-2", "property-1", "property-2", "desconhecida"]

    response = api.client.get(COUNTS_PATH, params={"propertyId": ids}, headers=AUTHORIZED)

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "items": [
                # So o convite expirado: convite pendente nao e colaborador (FR-010).
                _count("property-2", 0, 1),
                _count("property-1", 3, 1),
                _count("desconhecida", 0, 0),
            ]
        },
    }


def test_PropriedadeSemConvitesContaZeroConvitesPendentes(api) -> None:
    with api.factory.begin() as session:
        session.get(UserModel, "user-3").status = "invitation_cancelled"

    response = api.client.get(
        COUNTS_PATH, params={"propertyId": "property-1"}, headers=AUTHORIZED
    )

    assert response.json()["data"]["items"] == [_count("property-1", 3, 0)]


@pytest.mark.parametrize("property_id", ["property-1", "property-2", "desconhecida"])
def test_total_da_lista_e_igual_a_contagem_e_vazio_nao_e_erro(api, property_id: str) -> None:
    listed = api.client.get(LINKS_PATH, params={"propertyId": property_id}, headers=AUTHORIZED)
    counted = api.client.get(COUNTS_PATH, params={"propertyId": property_id}, headers=AUTHORIZED)

    assert listed.status_code == counted.status_code == 200
    total = listed.json()["data"]["pagination"]["totalItems"]
    assert total == counted.json()["data"]["items"][0]["collaboratorsCount"]
    assert len(listed.json()["data"]["items"]) == total


def test_pagina_alem_da_ultima_devolve_a_ultima(api) -> None:
    params = {"propertyId": "property-1", "page": 5, "pageSize": 2}

    response = api.client.get(LINKS_PATH, params=params, headers=AUTHORIZED)

    assert response.json()["data"] == {
        "items": [_link("user-4", "sector-kitchen", "job-title-cook")],
        "pagination": {"page": 2, "pageSize": 2, "totalItems": 3, "totalPages": 2},
    }


@pytest.mark.parametrize(
    ("path", "params", "field"),
    [
        (LINKS_PATH, {}, "propertyId"),
        (LINKS_PATH, {"propertyId": ""}, "propertyId"),
        (LINKS_PATH, {"propertyId": "property-1", "pageSize": 101}, "pageSize"),
        (LINKS_PATH, {"propertyId": "property-1", "page": 0}, "page"),
        (LINKS_PATH, {"propertyId": "property-1", "status": "active"}, "status"),
        (LINKS_PATH, {"propertyId": ["property-1", "property-2"]}, "propertyId"),
        (LINKS_PATH, {"propertyId": "property-1", "page": 2**31}, "page"),
        (LINKS_PATH, {"propertyId": "property\x00-1"}, "propertyId"),
        (COUNTS_PATH, {}, "propertyId"),
        (COUNTS_PATH, {"propertyId": [f"p-{i}" for i in range(101)]}, "propertyId"),
        (COUNTS_PATH, {"propertyId": ["property-1", ""]}, "propertyId"),
        (COUNTS_PATH, {"propertyId": ["property-1", "\x01"]}, "propertyId"),
    ],
)
def test_parametro_invalido_ou_desconhecido_devolve_400(api, path, params, field) -> None:
    response = api.client.get(path, params=params, headers=AUTHORIZED)

    assert response.status_code == 400
    assert response.json() == _error(
        "VALIDATION_ERROR", "Um ou mais campos são inválidos.", {"field": field}
    )


@pytest.mark.parametrize("path", [LINKS_PATH, COUNTS_PATH])
@pytest.mark.parametrize(
    "authorization",
    # Nao ASCII: o servidor decodifica o header como latin-1.
    [None, "Basic dXNlcjpzZW5oYQ==", "Bearer ", "Bearer café".encode("latin-1")],
)
def test_sem_bearer_devolve_401_sem_consultar_a_auth_api(api, path, authorization) -> None:
    headers = {"Authorization": authorization} if authorization else {}

    response = api.client.get(path, params={"propertyId": "property-1"}, headers=headers)

    assert response.status_code == 401
    assert response.json() == _error("AUTH_ACCESS_TOKEN_FAILED", "Sessão inválida ou expirada.")
    assert api.resolver.calls == []


@pytest.mark.parametrize("path", [LINKS_PATH, COUNTS_PATH])
@pytest.mark.parametrize("token", ["sem-permissao", "com-escopo"])
def test_sem_a_permissao_devolve_403_forbidden(api, path, token) -> None:
    headers = {"Authorization": f"Bearer {token}"}

    response = api.client.get(path, params={"propertyId": "property-1"}, headers=headers)

    assert response.status_code == 403
    assert response.json() == _error(
        "FORBIDDEN",
        "Você não tem permissão para realizar esta ação.",
        {"requiredPermission": "users.links.read"},
    )


@pytest.mark.parametrize(
    ("token", "status_code", "code"),
    [
        ("recusado", 401, "AUTH_ACCESS_TOKEN_FAILED"),
        ("senha-temporaria", 403, "AUTH_PASSWORD_CHANGE_REQUIRED"),
        ("auth-fora", 503, "SERVICE_UNAVAILABLE"),
    ],
)
def test_resposta_da_auth_api_define_o_erro(api, token, status_code, code) -> None:
    response = api.client.get(
        COUNTS_PATH,
        params={"propertyId": "property-1"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == status_code
    assert response.json()["error"]["code"] == code


def test_correlacao_recebida_segue_para_a_auth_api(api) -> None:
    headers = AUTHORIZED | {"X-Correlation-ID": "corr-abc"}

    api.client.get(COUNTS_PATH, params={"propertyId": "property-1"}, headers=headers)
    api.client.get(
        COUNTS_PATH,
        params={"propertyId": "property-1"},
        headers=AUTHORIZED | {"X-Correlation-ID": "invalida com espaco"},
    )

    assert api.resolver.calls[0] == ("com-permissao", "corr-abc")
    # Invalida: um novo identificador e gerado no lugar do recebido.
    assert api.resolver.calls[1][1] not in (None, "invalida com espaco")


def test_as_consultas_nao_alteram_nenhum_registro(api) -> None:
    def snapshot() -> list:
        with api.factory() as session:
            users = session.execute(select(UserModel.__table__)).all()
            links = session.execute(select(UserOfficialLinkModel.__table__)).all()

        return sorted(users) + sorted(links)

    before = snapshot()
    api.client.get(LINKS_PATH, params={"propertyId": "property-1"}, headers=AUTHORIZED)
    api.client.get(COUNTS_PATH, params={"propertyId": ["property-1", "x"]}, headers=AUTHORIZED)

    assert snapshot() == before


# --- SPEC-009 (T004): filtro por setor e busca por nome em `listPropertyUserLinks` ---

SECTOR_COUNTS_PATH = "/api/v1/users/sector-link-counts"


def _add_users(api, rows: list[tuple]) -> None:
    """Acrescenta usuarios com vinculo oficial: (id, situacao, nome, sobrenome, propriedade,
    setor, cargo)."""

    with api.factory.begin() as session:
        for user_id, status, first, last, *_ in rows:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    first_name=first,
                    last_name=last,
                )
            )
        session.flush()
        for user_id, *_, property_id, sector_id, job_title_id in rows:
            session.add(
                UserOfficialLinkModel(
                    user_id=user_id,
                    property_id=property_id,
                    sector_id=sector_id,
                    job_title_id=job_title_id,
                )
            )


def _ids(response) -> list[str]:
    return [item["id"] for item in response.json()["data"]["items"]]


def test_com_setor_lista_so_os_colaboradores_do_setor_na_propriedade(api) -> None:
    # user-2 esta no setor, mas inativo; user-5 esta no setor, mas em outra propriedade.
    params = {"propertyId": "property-1", "sectorId": "sector-reception"}

    response = api.client.get(LINKS_PATH, params=params, headers=AUTHORIZED)

    assert response.status_code == 200
    assert response.json()["data"] == {
        "items": [
            _link("user-1", "sector-reception", "job-title-receptionist", "Adriana Almeida"),
            _link("user-7", "sector-reception", "job-title-receptionist", "Gabriela Heck"),
        ],
        "pagination": {"page": 1, "pageSize": 20, "totalItems": 2, "totalPages": 1},
    }


@pytest.mark.parametrize(
    "sector_id", ["sector-reception", "sector-kitchen", "setor-desconhecido"]
)
def test_total_com_setor_e_igual_ao_linked_users_count_do_par(api, sector_id: str) -> None:
    listed = api.client.get(
        LINKS_PATH,
        params={"propertyId": "property-1", "sectorId": sector_id},
        headers=AUTHORIZED,
    )
    counted = api.client.get(
        SECTOR_COUNTS_PATH,
        params={"sectorId": sector_id, "propertyId": "property-1"},
        headers=AUTHORIZED,
    )

    assert listed.status_code == counted.status_code == 200
    total = listed.json()["data"]["pagination"]["totalItems"]
    assert total == counted.json()["data"]["items"][0]["linkedUsersCount"]
    assert len(listed.json()["data"]["items"]) == total


@pytest.mark.parametrize("search", ["erica", "ÉRICA", "avila", "Érica Áv", "rica"])
def test_busca_no_nome_sem_diferenciar_maiusculas_e_acentos(api, search: str) -> None:
    _add_users(
        api,
        [("user-8", "active", "Érica", "Ávila", "property-1", "sector-kitchen", "job-title-cook")],
    )

    response = api.client.get(
        LINKS_PATH, params={"propertyId": "property-1", "search": search}, headers=AUTHORIZED
    )

    assert response.status_code == 200
    assert _ids(response) == ["user-8"]
    assert response.json()["data"]["pagination"]["totalItems"] == 1


def test_busca_nao_procura_no_email(api) -> None:
    # Todos os e-mails sao "<id>@exemplo.com"; nenhum nome tem "exemplo" nem "user-".
    for search in ("exemplo", "user-1"):
        response = api.client.get(
            LINKS_PATH, params={"propertyId": "property-1", "search": search}, headers=AUTHORIZED
        )

        assert response.status_code == 200
        assert response.json()["data"] == {
            "items": [],
            "pagination": {"page": 1, "pageSize": 20, "totalItems": 0, "totalPages": 0},
        }


def test_colaborador_sem_nome_fica_fora_da_busca(api) -> None:
    # "a" esta em "Adriana Almeida" e em "Gabriela Heck"; user-4, sem nome, nao aparece.
    response = api.client.get(
        LINKS_PATH, params={"propertyId": "property-1", "search": "a"}, headers=AUTHORIZED
    )

    assert _ids(response) == ["user-1", "user-7"]
    assert response.json()["data"]["pagination"]["totalItems"] == 2


def test_busca_com_setor_e_paginacao_do_resultado(api) -> None:
    _add_users(
        api,
        [
            ("user-8", "active", "Ana", "Souza", "property-1", "sector-reception", "job-title-receptionist"),
            ("user-9", "blocked", "Mariana", "Lima", "property-1", "sector-reception", "job-title-receptionist"),
            # Mesmo nome, outro setor: fica fora pelo setor.
            ("user-10", "active", "Ana", "Paula", "property-1", "sector-kitchen", "job-title-cook"),
            # Mesmo nome e setor, mas inativa: nao e colaboradora.
            ("user-11", "inactive", "Ana", "Reis", "property-1", "sector-reception", "job-title-receptionist"),
        ],
    )
    params = {"propertyId": "property-1", "sectorId": "sector-reception", "search": "ana"}

    first = api.client.get(LINKS_PATH, params=params | {"pageSize": 2}, headers=AUTHORIZED)
    beyond = api.client.get(
        LINKS_PATH, params=params | {"pageSize": 2, "page": 9}, headers=AUTHORIZED
    )

    # "ana" esta em Adriana Almeida, Ana Souza e Mariana Lima, na ordem do nome.
    assert _ids(first) == ["user-1", "user-8"]
    assert first.json()["data"]["pagination"] == {
        "page": 1,
        "pageSize": 2,
        "totalItems": 3,
        "totalPages": 2,
    }
    # Pagina alem da ultima devolve a ultima, como sem a busca.
    assert _ids(beyond) == ["user-9"]
    assert beyond.json()["data"]["pagination"]["page"] == 2


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"propertyId": "property-1", "sectorId": ""}, "sectorId"),
        ({"propertyId": "property-1", "sectorId": "s" * 65}, "sectorId"),
        ({"propertyId": "property-1", "sectorId": ["sector-a", "sector-b"]}, "sectorId"),
        ({"propertyId": "property-1", "search": ""}, "search"),
        ({"propertyId": "property-1", "search": "a" * 101}, "search"),
        ({"propertyId": "property-1", "search": ["ana", "bia"]}, "search"),
    ],
)
def test_setor_ou_busca_invalidos_devolvem_400(api, params, field) -> None:
    response = api.client.get(LINKS_PATH, params=params, headers=AUTHORIZED)

    assert response.status_code == 400
    assert response.json() == _error(
        "VALIDATION_ERROR", "Um ou mais campos são inválidos.", {"field": field}
    )


def test_com_escopo_fora_da_propriedade_o_setor_nao_muda_o_403(api) -> None:
    response = api.client.get(
        LINKS_PATH,
        params={"propertyId": "property-1", "sectorId": "sector-reception", "search": "a"},
        headers={"Authorization": "Bearer com-escopo"},
    )

    assert response.status_code == 403


# --- SPEC-018 (T041): convites fora da lista dos colaboradores que se pode transferir ---


def test_cenario_4_1_convites_pendentes_nao_saem_na_lista_nem_no_total(api) -> None:
    # FR-008: `user-3`, em `USERS`, ja e o convite `invited` da property-1.
    before = api.client.get(LINKS_PATH, params={"propertyId": "property-1"}, headers=AUTHORIZED)
    _add_users(
        api,
        [
            ("user-20", "invitation_expired", None, None, "property-1", "sector-reception", "job-title-receptionist"),
            ("user-21", "invitation_cancelled", None, None, "property-1", "sector-kitchen", "job-title-cook"),
        ],
    )

    response = api.client.get(LINKS_PATH, params={"propertyId": "property-1"}, headers=AUTHORIZED)

    assert response.status_code == 200
    assert _ids(response) == ["user-1", "user-7", "user-4"]
    assert response.json()["data"]["pagination"]["totalItems"] == 3
    assert response.json() == before.json()
