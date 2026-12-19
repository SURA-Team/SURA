"""`lookupUsersByIds` do contrato de Usuarios (SPEC-013, T003; TASK-DOC-084).

Estrutura Organizacional confere os responsaveis da propriedade e busca os nomes deles
por esta operacao (pesquisa D3 e D4 da SPEC-013). `managerCandidate` segue o criterio de
`listPropertyManagerCandidates`, inclusive o escopo por `propertyId` (SPEC-020).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from sura_common.service_auth import ServiceTokenVerifier
from sura_common.service_auth.testing import ServiceTokenIssuer

from users_api.api.dependencies import (
    get_audit_trail,
    get_authorization_cache_invalidator,
    get_authorization_repository,
    get_property_manager_candidate_queries,
    get_user_lookup_queries,
    get_user_repository,
    get_users_settings,
)
from users_api.api.internal_auth import SERVICE_IDENTIFIER, get_service_token_verifier
from users_api.api.routes import router as users_router
from users_api.application.property_manager_candidate_queries import (
    PropertyManagerCandidateQueries,
)
from users_api.application.user_lookup_queries import UserLookupQueries
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    RoleModel,
    RolePermissionModel,
    UserModel,
    UserOfficialLinkModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_authorization_repository import (
    PostgresAuthorizationRepository,
)
from users_api.infrastructure.postgres_user_lookup_repository import (
    PostgresUserLookupRepository,
)
from users_api.infrastructure.postgres_user_repository import PostgresUserRepository
from users_api.main import app
from users_api.settings import load_users_settings

PATH = "/api/v1/users/lookup"
CANDIDATES_PATH = "/api/v1/users/property-manager-candidates"
MANAGE = "structures.properties.manage"
LOOKUP_FIELDS = {
    "id",
    "name",
    "managerCandidate",
    "status",
    "sectorCollaborator",
    "propertyId",
    "jobTitleId",
}
STATUSES = {
    "invited",
    "invitation_expired",
    "invitation_cancelled",
    "registration_pending",
    "active",
    "blocked",
    "inactive",
}
ISSUER = ServiceTokenIssuer()


def _item(code: str, scopes: list[str] | None = None) -> dict:
    return {"code": code, "description": f"Descricao de {code}.", "allowedScopes": scopes or []}


STRUCTURES_CATALOG = [
    _item("structures.properties.read", ["property"]),
    _item(MANAGE, ["property"]),
]

# (id, situacao, nome, sobrenome, perfis)
USERS = [
    ("user-ana", "active", "Ana", "Prado", ["gerente-de-propriedade"]),
    ("user-bruna", "active", "Bruna", "Souza", ["gerente-com-escopo"]),
    ("user-zelia", "active", "Zélia", "Moura", ["admin"]),
    ("user-mariana", "active", "Mariana", "Lopes", ["recepcao"]),
    ("user-sem-nome", "active", None, None, ["gerente-de-propriedade"]),
    ("user-inativo", "inactive", "Ivo", "Inativo", ["gerente-de-propriedade"]),
    ("user-convidado", "invited", None, None, ["gerente-de-propriedade"]),
    ("user-pendente", "registration_pending", None, None, ["gerente-de-propriedade"]),
    ("user-bloqueado", "blocked", "Beto", "Bloqueado", ["gerente-de-propriedade", "admin"]),
]
ALL_IDS = [user_id for user_id, *_ in USERS]


class NoInvalidation:
    def invalidate_all(self, correlation_id: str | None) -> None:
        pass


class ListHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


@dataclass
class Harness:
    client: TestClient
    factory: sessionmaker[Session]
    logs: ListHandler

    def register(self, service: str, permissions: list[dict]) -> None:
        response = self.client.put(
            f"/api/v1/permission-catalogs/{service}", json={"permissions": permissions}
        )
        assert response.status_code == 200

    def lookup(self, *ids: str, **params: Any):
        return self.client.get(PATH, params=[("id", user_id) for user_id in ids] + list(params.items()))

    def items(self, *ids: str, **params: Any) -> list[dict]:
        response = self.lookup(*ids, **params)
        assert response.status_code == 200
        return response.json()["data"]["items"]

    def candidates(self, **params: Any) -> set[str]:
        response = self.client.get(CANDIDATES_PATH, params={"limit": 50, **params})
        assert response.status_code == 200
        return {item["id"] for item in response.json()["data"]["items"]}


@pytest.fixture
def harness() -> Iterator[Harness]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    logger = logging.getLogger("test.users_lookup")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logs = ListHandler()
    logger.addHandler(logs)

    def candidate_queries() -> PropertyManagerCandidateQueries:
        return PropertyManagerCandidateQueries(
            PostgresAuthorizationRepository(factory), env="test", logger=logging.getLogger("x")
        )

    app.dependency_overrides[get_user_repository] = lambda: PostgresUserRepository(factory)
    app.dependency_overrides[get_authorization_repository] = (
        lambda: PostgresAuthorizationRepository(factory)
    )
    app.dependency_overrides[get_authorization_cache_invalidator] = NoInvalidation
    app.dependency_overrides[get_audit_trail] = InMemoryAuditTrail
    app.dependency_overrides[get_property_manager_candidate_queries] = candidate_queries
    app.dependency_overrides[get_user_lookup_queries] = lambda: UserLookupQueries(
        PostgresUserLookupRepository(factory), candidate_queries(), env="test", logger=logger
    )

    try:
        harness = Harness(TestClient(app), factory, logs)
        harness.register("structures", STRUCTURES_CATALOG)
        with factory.begin() as session:
            session.add(RoleModel(code="admin", name="Administrador", protected=True))
            for code in ("gerente-de-propriedade", "gerente-com-escopo", "recepcao"):
                session.add(RoleModel(code=code, name=code, protected=False))
            session.flush()
            session.add_all(
                [
                    RolePermissionModel(role_code="gerente-de-propriedade", permission_code=MANAGE),
                    RolePermissionModel(
                        role_code="gerente-com-escopo", permission_code=MANAGE, scope="property"
                    ),
                ]
            )
            session.add_all(
                UserModel(
                    id=user_id,
                    status=status,
                    first_name=first,
                    last_name=last,
                    email=f"{user_id}@exemplo.com",
                )
                for user_id, status, first, last, _ in USERS
            )
            session.flush()
            session.add_all(
                UserRoleModel(user_id=user_id, role_code=role)
                for user_id, *_, roles in USERS
                for role in roles
            )
            # user-bruna tem `structures.properties.manage` so com o escopo `property`, com
            # vinculo oficial na property-1 (SPEC-020).
            session.add(
                UserOfficialLinkModel(
                    user_id="user-bruna",
                    property_id="property-1",
                    sector_id="sector-reception",
                    job_title_id="jt-gerente",
                )
            )
        yield harness
    finally:
        logger.removeHandler(logs)
        app.dependency_overrides.clear()


def _assert_lookup_schema(item: dict) -> None:
    """`UserLookupItem`: `id`, `managerCandidate` e `status` obrigatorios, `name`,
    `sectorCollaborator`, `propertyId` e `jobTitleId` opcionais, sem extra (`status` desde a
    SPEC-009; o vinculo desde a SPEC-013)."""

    assert set(item) <= LOOKUP_FIELDS
    assert isinstance(item["id"], str)
    assert isinstance(item["managerCandidate"], bool)
    assert item["status"] in STATUSES
    # `propertyId` e `jobTitleId` vem juntos, so com vinculo oficial (SPEC-013, research D10).
    assert ("propertyId" in item) == ("jobTitleId" in item)
    if "name" in item:
        assert isinstance(item["name"], str) and item["name"]
    if "sectorCollaborator" in item:
        assert isinstance(item["sectorCollaborator"], bool)


def _snapshot(factory: sessionmaker[Session]) -> dict[str, list[tuple]]:
    with factory() as session:
        return {
            table.name: sorted(tuple(row) for row in session.execute(select(table)))
            for table in Base.metadata.sorted_tables
        }


# Resposta: um item por usuario encontrado, na ordem dos identificadores informados.


def test_responde_200_no_formato_do_contrato_sem_os_inexistentes(harness: Harness) -> None:
    response = harness.lookup("user-ana", "user-mariana", "user-999")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "items": [
                {"id": "user-ana", "name": "Ana Prado", "managerCandidate": True, "status": "active"},
                {
                    "id": "user-mariana",
                    "name": "Mariana Lopes",
                    "managerCandidate": False,
                    "status": "active",
                },
            ]
        },
    }
    for item in response.json()["data"]["items"]:
        _assert_lookup_schema(item)


def test_itens_seguem_a_ordem_dos_identificadores_informados(harness: Harness) -> None:
    ids = [item["id"] for item in harness.items("user-zelia", "user-mariana", "user-ana")]

    assert ids == ["user-zelia", "user-mariana", "user-ana"]


def test_identificador_repetido_volta_uma_vez_na_posicao_da_primeira_ocorrencia(
    harness: Harness,
) -> None:
    ids = [item["id"] for item in harness.items("user-mariana", "user-ana", "user-mariana")]

    assert ids == ["user-mariana", "user-ana"]


def test_nenhum_usuario_encontrado_responde_200_com_lista_vazia(harness: Harness) -> None:
    response = harness.lookup("user-998", "user-999")

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"items": []}}


@pytest.mark.parametrize(
    "user_id",
    ["user-inativo", "user-convidado", "user-pendente", "user-bloqueado"],
)
def test_usuario_em_qualquer_situacao_volta_sem_ser_candidato(
    harness: Harness, user_id: str
) -> None:
    [item] = harness.items(user_id)

    # Todos tem um perfil com `structures.properties.manage`, mas nao estao `active`.
    assert item["id"] == user_id
    assert item["managerCandidate"] is False
    _assert_lookup_schema(item)


def test_usuario_sem_nome_volta_sem_name_e_nao_e_candidato(harness: Harness) -> None:
    [item] = harness.items("user-sem-nome")

    assert item == {"id": "user-sem-nome", "managerCandidate": False, "status": "active"}


def test_inativo_volta_com_o_nome(harness: Harness) -> None:
    [item] = harness.items("user-inativo")

    assert item == {
        "id": "user-inativo",
        "name": "Ivo Inativo",
        "managerCandidate": False,
        "status": "inactive",
    }


def test_com_vinculo_traz_a_propriedade_e_o_cargo_do_vinculo(harness: Harness) -> None:
    [item] = harness.items("user-bruna")

    assert item == {
        "id": "user-bruna",
        "name": "Bruna Souza",
        "managerCandidate": False,
        "status": "active",
        "propertyId": "property-1",
        "jobTitleId": "jt-gerente",
    }
    _assert_lookup_schema(item)


def test_vinculo_de_quem_nao_esta_ativo_tambem_vem(harness: Harness) -> None:
    with harness.factory.begin() as session:
        session.add(
            UserOfficialLinkModel(
                user_id="user-inativo",
                property_id="property-2",
                sector_id="sector-kitchen",
                job_title_id="jt-cozinheiro",
            )
        )

    [item] = harness.items("user-inativo")

    assert item["propertyId"] == "property-2"
    assert item["jobTitleId"] == "jt-cozinheiro"


def test_admin_e_candidato_mesmo_sem_outro_perfil(harness: Harness) -> None:
    [item] = harness.items("user-zelia")

    assert item == {
        "id": "user-zelia",
        "name": "Zélia Moura",
        "managerCandidate": True,
        "status": "active",
    }


# `managerCandidate` pelo criterio de `listPropertyManagerCandidates`, com o escopo.


def test_com_escopo_e_candidato_so_na_propriedade_do_vinculo(harness: Harness) -> None:
    def candidate(**params: Any) -> bool:
        [item] = harness.items("user-bruna", **params)
        return item["managerCandidate"]

    assert candidate() is False
    assert candidate(propertyId="property-1") is True
    assert candidate(propertyId="property-2") is False


def test_com_escopo_e_sem_vinculo_nao_e_candidato_em_nenhuma(harness: Harness) -> None:
    with harness.factory.begin() as session:
        session.delete(session.get(UserOfficialLinkModel, "user-bruna"))

    [item] = harness.items("user-bruna", propertyId="property-1")

    assert item["managerCandidate"] is False


@pytest.mark.parametrize("params", [{}, {"propertyId": "property-1"}, {"propertyId": "property-2"}])
def test_mesmo_criterio_de_list_property_manager_candidates(
    harness: Harness, params: dict
) -> None:
    expected = harness.candidates(**params)

    items = harness.items(*ALL_IDS, **params)

    assert {item["id"] for item in items if item["managerCandidate"]} == expected
    assert [item["id"] for item in items] == ALL_IDS


def test_permissao_descontinuada_nao_torna_candidato(harness: Harness) -> None:
    harness.register("structures", STRUCTURES_CATALOG[:1])
    with harness.factory.begin() as session:
        session.add(RolePermissionModel(role_code="gerente-de-propriedade", permission_code=MANAGE))

    items = harness.items("user-ana", "user-zelia")

    assert [item["managerCandidate"] for item in items] == [False, False]


# Situacao e setor (SPEC-009, T008): `status` sempre; `sectorCollaborator` so com `sectorId`.


@pytest.mark.parametrize(("user_id", "status"), [(user_id, status) for user_id, status, *_ in USERS])
def test_cada_item_traz_a_situacao_do_usuario(harness: Harness, user_id: str, status: str) -> None:
    [item] = harness.items(user_id)

    assert item["status"] == status
    assert "sectorCollaborator" not in item


def _link(harness: Harness, user_id: str, property_id: str, sector_id: str) -> None:
    with harness.factory.begin() as session:
        session.merge(
            UserOfficialLinkModel(
                user_id=user_id,
                property_id=property_id,
                sector_id=sector_id,
                job_title_id="jt-recepcionista",
            )
        )


def test_colaborador_do_setor_so_com_vinculo_no_par_e_situacao_de_colaborador(
    harness: Harness,
) -> None:
    # user-bruna ja tem vinculo na property-1, sector-reception.
    _link(harness, "user-ana", "property-1", "sector-kitchen")
    _link(harness, "user-mariana", "property-2", "sector-reception")
    for user_id in ("user-pendente", "user-bloqueado", "user-inativo", "user-convidado"):
        _link(harness, user_id, "property-1", "sector-reception")
    ids = [
        "user-bruna",
        "user-pendente",
        "user-bloqueado",
        "user-ana",
        "user-mariana",
        "user-inativo",
        "user-convidado",
        "user-zelia",
    ]

    items = harness.items(*ids, propertyId="property-1", sectorId="sector-reception")

    assert {item["id"]: item["sectorCollaborator"] for item in items} == {
        "user-bruna": True,
        # Colaborador e quem esta em `active`, `registration_pending` ou `blocked`.
        "user-pendente": True,
        "user-bloqueado": True,
        # Outro setor na mesma propriedade, e o mesmo setor em outra propriedade.
        "user-ana": False,
        "user-mariana": False,
        # No par, mas sem situacao de colaborador; e sem vinculo nenhum.
        "user-inativo": False,
        "user-convidado": False,
        "user-zelia": False,
    }
    for item in items:
        _assert_lookup_schema(item)


def test_setor_nao_muda_o_calculo_de_manager_candidate(harness: Harness) -> None:
    without = harness.items(*ALL_IDS, propertyId="property-1")
    with_sector = harness.items(*ALL_IDS, propertyId="property-1", sectorId="sector-reception")

    assert [item["managerCandidate"] for item in with_sector] == [
        item["managerCandidate"] for item in without
    ]


def test_setor_sem_propriedade_retorna_400_no_campo_property_id(harness: Harness) -> None:
    response = harness.lookup("user-ana", sectorId="sector-reception")

    assert response.status_code == 400
    assert response.json()["error"] == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {"field": "propertyId"},
    }


@pytest.mark.parametrize(
    "query_string",
    [
        "id=user-ana&propertyId=property-1&sectorId=",
        "id=user-ana&propertyId=property-1&sectorId=" + "s" * 65,
        "id=user-ana&propertyId=property-1&sectorId=sector-a&sectorId=sector-b",
    ],
    ids=["sector-id-vazio", "sector-id-65", "sector-id-repetido"],
)
def test_setor_invalido_retorna_400_no_campo_sector_id(harness: Harness, query_string: str) -> None:
    response = harness.client.get(f"{PATH}?{query_string}")

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "sectorId"}
    assert "s" * 65 not in response.text


# Identificadores: de 1 a 100, contados com os repetidos, cada um com ate 64 caracteres.


def test_aceita_100_identificadores_contando_os_repetidos(harness: Harness) -> None:
    ids = ["user-ana"] * 99 + ["user-mariana"]

    assert [item["id"] for item in harness.items(*ids)] == ["user-ana", "user-mariana"]


def test_identificador_com_64_caracteres_e_aceito(harness: Harness) -> None:
    assert harness.items("x" * 64) == []


@pytest.mark.parametrize(
    "query_string",
    [
        "",
        "propertyId=property-1",
        "&".join(["id=user-ana"] * 101),
        "id=",
        "id=" + "x" * 65,
        "id=user-ana&propertyId=",
        "id=user-ana&propertyId=" + "p" * 65,
        "id=user-ana&propertyId=property-1&propertyId=property-2",
        "id=user-ana&desconhecido=valor-secreto",
    ],
    ids=[
        "sem-id",
        "so-property-id",
        "101-ids",
        "id-vazio",
        "id-65",
        "property-id-vazio",
        "property-id-65",
        "property-id-repetido",
        "parametro-desconhecido",
    ],
)
def test_parametro_invalido_retorna_400_sem_ecoar_o_valor(
    harness: Harness, query_string: str
) -> None:
    response = harness.client.get(f"{PATH}?{query_string}")

    assert response.status_code == 400
    assert response.json()["success"] is False
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    for value in ("valor-secreto", "x" * 65, "p" * 65):
        assert value not in response.text


# Rota fixa antes das rotas com `{id}`.


def test_rota_fica_antes_de_qualquer_rota_com_id() -> None:
    paths = [route.path for route in users_router.routes if isinstance(route, APIRoute)]
    position = paths.index(PATH)

    assert all("{id}" not in path for path in paths[:position])
    assert any("{id}" in path for path in paths[position:])


def test_identificador_igual_ao_nome_da_rota_continua_sendo_identificador(
    harness: Harness,
) -> None:
    response = harness.client.get(f"{PATH}/identity")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "USER_NOT_FOUND"


# Somente leitura.


def test_operacao_nao_altera_nenhum_registro(harness: Harness) -> None:
    before = _snapshot(harness.factory)

    harness.items(*ALL_IDS)
    harness.items("user-bruna", propertyId="property-1")
    harness.client.get(PATH)

    assert _snapshot(harness.factory) == before


def test_log_tem_a_correlacao_e_as_contagens_sem_os_identificadores(harness: Harness) -> None:
    response = harness.client.get(
        PATH,
        params=[("id", "user-ana"), ("id", "user-999"), ("id", "user-ana")],
        headers={"X-Correlation-ID": "corr-013"},
    )

    assert response.status_code == 200
    [message] = harness.logs.messages
    record = json.loads(message)
    assert record["correlationId"] == "corr-013"
    assert (record["idsCount"], record["itemsCount"]) == (3, 1)
    assert "user-ana" not in message


# Token de servico (ADR-031), como em `test_internal_service_auth_contract.py`.


def _use_environment(env: str) -> None:
    settings = load_users_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": "segredo-de-teste"})
    verifier = ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=settings.jwt_issuer, audience=SERVICE_IDENTIFIER
    )
    app.dependency_overrides[get_users_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: verifier


def _with_service_token(harness: Harness, caller: str | None) -> Any:
    headers = {}
    if caller is not None:
        token = ISSUER.issue(caller=caller, audience=SERVICE_IDENTIFIER)
        headers["Authorization"] = f"Bearer {token}"

    return harness.client.get(PATH, params={"id": "user-ana"}, headers=headers)


@pytest.mark.parametrize("env", ["development", "production"])
def test_sem_token_de_servico_fora_de_local_e_test_retorna_401(harness: Harness, env: str) -> None:
    _use_environment(env)

    response = _with_service_token(harness, None)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_servico_que_nao_consome_a_operacao_retorna_403(harness: Harness) -> None:
    _use_environment("production")

    response = _with_service_token(harness, "chat")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_arquivos_com_token_valido_consulta(harness: Harness) -> None:
    # SPEC-002: o nome de quem recebeu ou abriu o acesso a pasta.
    _use_environment("production")

    response = _with_service_token(harness, "arquivos")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["data"]["items"]] == ["user-ana"]


def test_estrutura_organizacional_com_token_valido_consulta(harness: Harness) -> None:
    _use_environment("production")

    response = _with_service_token(harness, "estrutura-organizacional")

    assert response.status_code == 200
    assert response.json()["data"]["items"] == [
        {"id": "user-ana", "name": "Ana Prado", "managerCandidate": True, "status": "active"}
    ]


@pytest.mark.parametrize("env", ["local", "test"])
def test_em_local_e_test_o_token_de_servico_nao_e_exigido(harness: Harness, env: str) -> None:
    _use_environment(env)

    assert _with_service_token(harness, None).status_code == 200
