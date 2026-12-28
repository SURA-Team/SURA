"""listPropertyManagerCandidates do contrato de Usuarios (TASK-USER-011).

O catalogo de Estrutura Organizacional e registrado no banco de teste por
`registerPermissionCatalog`, como fara a TASK-ORG-020.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_audit_trail,
    get_authorization_cache_invalidator,
    get_authorization_repository,
    get_property_manager_candidate_queries,
    get_user_repository,
)
from users_api.api.routes import router as users_router
from users_api.application.property_manager_candidate_queries import (
    PropertyManagerCandidateQueries,
)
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
from users_api.infrastructure.postgres_user_repository import PostgresUserRepository
from users_api.main import app

PATH = "/api/v1/users/property-manager-candidates"
MANAGE = "structures.properties.manage"
CANDIDATE_FIELDS = {"id", "name", "phone", "email", "propertyId", "jobTitleId"}
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _item(code: str, scopes: list[str] | None = None) -> dict:
    return {"code": code, "description": f"Descricao de {code}.", "allowedScopes": scopes or []}


STRUCTURES_CATALOG = [
    _item("structures.properties.read", ["property"]),
    _item(MANAGE, ["property"]),
]
USERS_CATALOG = [_item("users.users.read", ["property", "sector"])]

# (id, situacao, nome, sobrenome, e-mail, perfis)
USERS = [
    ("user-ana", "active", "Ana", "Prado", "ana.prado@exemplo.com", ["gerente-de-propriedade"]),
    ("user-bruna", "active", "Bruna", "Souza", "bruna.souza@exemplo.com", ["gerente-com-escopo"]),
    ("user-luciana", "active", "Luciana", "Ávila", "luciana.avila@exemplo.com", ["gerente-de-propriedade"]),
    ("user-pedro", "active", "Pedro", "Lima", "pedro.santana@exemplo.com", ["gerente-de-propriedade"]),
    ("user-zelia", "active", "Zélia", "Moura", "zelia.moura@exemplo.com", ["admin"]),
    ("user-mariana", "active", "Mariana", "Lopes", "mariana.lopes@exemplo.com", ["recepcao"]),
    ("user-carlos", "active", "Carlos", "Nunes", "carlos.nunes@exemplo.com", []),
    ("user-sem-nome", "active", None, None, "ana.sem.nome@exemplo.com", ["gerente-de-propriedade"]),
]
# Mesmos perfis do candidato, em situacao que nao e `active`.
NOT_ACTIVE = [
    ("user-inativo", "inactive"),
    ("user-convidado", "invited"),
    ("user-pendente", "registration_pending"),
    ("user-bloqueado", "blocked"),
    ("user-expirado", "invitation_expired"),
    ("user-cancelado", "invitation_cancelled"),
]
CANDIDATES = [
    {"id": "user-ana", "name": "Ana Prado", "email": "ana.prado@exemplo.com"},
    {"id": "user-luciana", "name": "Luciana Ávila", "email": "luciana.avila@exemplo.com"},
    {"id": "user-pedro", "name": "Pedro Lima", "email": "pedro.santana@exemplo.com"},
    {"id": "user-zelia", "name": "Zélia Moura", "email": "zelia.moura@exemplo.com"},
]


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

    def items(self, **params) -> list[dict]:
        response = self.client.get(PATH, params=params)
        assert response.status_code == 200
        return response.json()["data"]["items"]

    def add_candidate(self, user_id: str, first_name: str, status: str = "active") -> None:
        with self.factory.begin() as session:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    first_name=first_name,
                    last_name="Teste",
                )
            )
            session.flush()
            session.add(UserRoleModel(user_id=user_id, role_code="gerente-de-propriedade"))


@pytest.fixture
def harness() -> Iterator[Harness]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    logger = logging.getLogger("test.property_manager_candidates")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logs = ListHandler()
    logger.addHandler(logs)

    app.dependency_overrides[get_user_repository] = lambda: PostgresUserRepository(factory)
    app.dependency_overrides[get_authorization_repository] = (
        lambda: PostgresAuthorizationRepository(factory)
    )
    app.dependency_overrides[get_authorization_cache_invalidator] = NoInvalidation
    app.dependency_overrides[get_audit_trail] = InMemoryAuditTrail
    app.dependency_overrides[get_property_manager_candidate_queries] = (
        lambda: PropertyManagerCandidateQueries(
            PostgresAuthorizationRepository(factory), env="test", logger=logger
        )
    )

    try:
        harness = Harness(TestClient(app), factory, logs)
        harness.register("structures", STRUCTURES_CATALOG)
        harness.register("users", USERS_CATALOG)
        with factory.begin() as session:
            # O `admin` vem da migration; aqui o banco e criado pelos modelos.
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
                    RolePermissionModel(
                        role_code="recepcao", permission_code="users.users.read", scope="sector"
                    ),
                ]
            )
            users = [
                *USERS,
                *(
                    (user_id, status, "Ana", "Fora", f"{user_id}@exemplo.com", ["gerente-de-propriedade", "admin"])
                    for user_id, status in NOT_ACTIVE
                ),
            ]
            session.add_all(
                UserModel(id=i, status=s, first_name=f, last_name=last, email=e)
                for i, s, f, last, e, _ in users
            )
            session.flush()
            session.add_all(
                UserRoleModel(user_id=i, role_code=role) for i, *_, roles in users for role in roles
            )
            # user-bruna tem `structures.properties.manage` so com escopo, e vinculo na
            # property-1 (SPEC-020, D7).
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


def _assert_candidate_schema(item: dict) -> None:
    """`PropertyManagerCandidate`: `id` e `name` obrigatorios, sem campo extra."""

    assert set(item) <= CANDIDATE_FIELDS
    assert isinstance(item["id"], str)
    assert isinstance(item["name"], str)
    assert "phone" not in item
    assert EMAIL_PATTERN.fullmatch(item["email"])
    # `propertyId` e `jobTitleId` vem juntos, so com vinculo oficial (SPEC-013, research D10).
    assert ("propertyId" in item) == ("jobTitleId" in item)


def _snapshot(factory: sessionmaker[Session]) -> dict[str, list[tuple]]:
    with factory() as session:
        return {
            table.name: sorted(tuple(row) for row in session.execute(select(table)))
            for table in Base.metadata.sorted_tables
        }


# Criterio 1: 200, `success`, `data.items` no schema e no maximo 8 itens.


def test_responde_200_no_formato_do_contrato(harness: Harness) -> None:
    response = harness.client.get(PATH)

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"items": CANDIDATES}}
    for item in response.json()["data"]["items"]:
        _assert_candidate_schema(item)


def test_sem_limit_devolve_no_maximo_8_itens(harness: Harness) -> None:
    for number in range(10):
        harness.add_candidate(f"user-extra-{number}", f"Extra{number}")

    items = harness.items()

    assert len(items) == 8
    for item in items:
        _assert_candidate_schema(item)


# Criterio 2: so `active` com a permissao. A concessao so com escopo vale so na propriedade
# do vinculo oficial (SPEC-020, D7; DEC-016, q4).


def test_sem_property_id_so_aparecem_ativos_com_a_permissao_sem_escopo(harness: Harness) -> None:
    ids = {item["id"] for item in harness.items(limit=50)}

    # user-bruna tem a permissao so com escopo; user-mariana e user-carlos, nenhuma.
    assert ids == {candidate["id"] for candidate in CANDIDATES}
    assert "user-bruna" not in ids
    assert {"user-mariana", "user-carlos"}.isdisjoint(ids)


def test_com_escopo_e_candidato_so_na_propriedade_do_vinculo(harness: Harness) -> None:
    in_own = {item["id"] for item in harness.items(limit=50, propertyId="property-1")}
    in_other = {item["id"] for item in harness.items(limit=50, propertyId="property-2")}

    assert in_own == {candidate["id"] for candidate in CANDIDATES} | {"user-bruna"}
    assert in_other == {candidate["id"] for candidate in CANDIDATES}


def test_com_escopo_e_sem_vinculo_nao_e_candidato_em_nenhuma(harness: Harness) -> None:
    with harness.factory.begin() as session:
        session.delete(session.get(UserOfficialLinkModel, "user-bruna"))

    assert "user-bruna" not in {
        item["id"] for item in harness.items(limit=50, propertyId="property-1")
    }


# Propriedade e cargo do vinculo oficial vigente (SPEC-013, research D10).


def test_candidato_com_vinculo_traz_a_propriedade_e_o_cargo(harness: Harness) -> None:
    [bruna] = [item for item in harness.items(limit=50, propertyId="property-1")
               if item["id"] == "user-bruna"]

    assert bruna["propertyId"] == "property-1"
    assert bruna["jobTitleId"] == "jt-gerente"
    _assert_candidate_schema(bruna)


def test_candidato_sem_vinculo_vem_sem_a_propriedade_e_o_cargo(harness: Harness) -> None:
    for item in harness.items(limit=50):
        assert "propertyId" not in item
        assert "jobTitleId" not in item


@pytest.mark.parametrize("value", ["", "x" * 65])
def test_property_id_invalido_retorna_400(harness: Harness, value: str) -> None:
    response = harness.client.get(PATH, params={"propertyId": value})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


# Criterio 3: o `admin` aparece, mesmo sem outro perfil que conceda a permissao.


def test_admin_sem_outro_perfil_aparece(harness: Harness) -> None:
    with harness.factory() as session:
        roles = set(
            session.scalars(select(UserRoleModel.role_code).where(UserRoleModel.user_id == "user-zelia"))
        )

    assert roles == {"admin"}
    assert "user-zelia" in {item["id"] for item in harness.items(query="zelia")}


# Criterio 4: inativo, convidado, `registration_pending` e bloqueado nao aparecem.


@pytest.mark.parametrize(("user_id", "status"), NOT_ACTIVE, ids=[s for _, s in NOT_ACTIVE])
def test_situacao_diferente_de_active_nao_aparece_mesmo_com_a_permissao(
    harness: Harness, user_id: str, status: str
) -> None:
    # Todos se chamam "Ana Fora" e tem o perfil do candidato e o `admin`.
    ids = {item["id"] for item in harness.items(query="fora", limit=50)}

    assert user_id not in ids
    assert ids == set()


# Criterio 5: permissao descontinuada nao conta, nem para o `admin`.


def test_permissao_descontinuada_nao_torna_candidato(harness: Harness) -> None:
    harness.register("structures", STRUCTURES_CATALOG[:1])
    # O registro apaga as concessoes; esta sobra mostra que a consulta tambem as ignora.
    with harness.factory.begin() as session:
        session.add(RolePermissionModel(role_code="gerente-de-propriedade", permission_code=MANAGE))

    assert harness.items(limit=50) == []


# Criterio 6: `query` no nome ou no e-mail, sem caixa e sem acento.


@pytest.mark.parametrize("query", ["ana", "ANA", "Âna", "áNa"])
def test_query_ignora_caixa_e_acento(harness: Harness, query: str) -> None:
    ids = [item["id"] for item in harness.items(query=query)]

    # Ana pelo nome e pelo e-mail, Luciana pelo nome e Pedro so pelo e-mail (santana).
    # Mariana tem "ana" no nome, mas nao e candidata; user-sem-nome fica de fora.
    assert ids == ["user-ana", "user-luciana", "user-pedro"]


def test_query_encontra_nome_gravado_com_acento(harness: Harness) -> None:
    assert [item["id"] for item in harness.items(query="AVILA")] == ["user-luciana"]
    assert [item["id"] for item in harness.items(query="zélia")] == ["user-zelia"]


def test_query_so_no_email(harness: Harness) -> None:
    assert [item["id"] for item in harness.items(query="santana")] == ["user-pedro"]


@pytest.mark.parametrize("params", [{}, {"query": ""}])
def test_query_omitida_ou_vazia_devolve_o_inicio_da_lista(harness: Harness, params) -> None:
    assert harness.items(**params, limit=2) == CANDIDATES[:2]


# Criterio 7: ordem por nome crescente e no maximo `limit` itens.


def test_ordena_por_nome_sem_acento_e_desempata_por_id(harness: Harness) -> None:
    harness.add_candidate("user-b-alvaro", "Álvaro")
    harness.add_candidate("user-a-alvaro", "Alvaro")

    items = harness.items(limit=50)

    # "Álvaro" vem antes de "Ana", e nao depois de "Zélia", como na ordem por ponto de codigo.
    assert [item["id"] for item in items] == [
        "user-a-alvaro",
        "user-b-alvaro",
        *(candidate["id"] for candidate in CANDIDATES),
    ]


@pytest.mark.parametrize("limit", [1, 3, 50])
def test_devolve_no_maximo_limit_itens(harness: Harness, limit: int) -> None:
    assert harness.items(limit=limit) == CANDIDATES[:limit]


# Criterio 8: sem candidatos, 200 com lista vazia.


def test_sem_candidatos_responde_200_com_lista_vazia(harness: Harness) -> None:
    response = harness.client.get(PATH, params={"query": "ninguem-tem-este-texto"})

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"items": []}}


# Criterio 9: 400 `VALIDATION_ERROR`, sem ecoar o valor (ADR-011).


@pytest.mark.parametrize(
    "query_string",
    [
        "limit=0",
        "limit=51",
        "limit=abc",
        "limit=1.5",
        "limit=",
        "desconhecido=valor-secreto",
        "query=ana&query=bruna",
        "limit=2&limit=3",
        "query=" + "x" * 255,
    ],
    ids=[
        "limit-0",
        "limit-51",
        "limit-abc",
        "limit-decimal",
        "limit-vazio",
        "parametro-desconhecido",
        "query-repetida",
        "limit-repetido",
        "query-255",
    ],
)
def test_parametro_invalido_retorna_400_sem_ecoar_o_valor(
    harness: Harness, query_string: str
) -> None:
    response = harness.client.get(f"{PATH}?{query_string}")

    assert response.status_code == 400
    assert response.json()["success"] is False
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    for value in ("abc", "valor-secreto", "bruna", "x" * 255):
        assert value not in response.text


def test_query_com_254_caracteres_e_aceita(harness: Harness) -> None:
    response = harness.client.get(PATH, params={"query": "x" * 254})

    assert response.status_code == 200


# Criterio 10: as demais rotas de `/users` continuam respondendo.


def test_rota_fica_antes_de_qualquer_rota_com_id() -> None:
    # A ordem do router de `/users`: desde o FastAPI 0.159, `app.routes` nao lista as
    # rotas dos routers incluidos.
    paths = [route.path for route in users_router.routes if isinstance(route, APIRoute)]
    position = paths.index(PATH)

    assert all("{id}" not in path for path in paths[:position])
    assert any("{id}" in path for path in paths[position:])


def test_rotas_existentes_de_users_continuam_respondendo(harness: Harness) -> None:
    identity = harness.client.get("/api/v1/users/user-ana/identity")
    by_email = harness.client.get("/api/v1/users/identity", params={"email": "ana.prado@exemplo.com"})
    authorization = harness.client.get("/api/v1/users/user-zelia/authorization")

    assert identity.status_code == 200
    assert identity.json()["data"] == {"id": "user-ana", "email": "ana.prado@exemplo.com", "status": "active"}
    assert by_email.status_code == 200
    assert authorization.status_code == 200
    assert {"code": MANAGE} in authorization.json()["data"]["permissions"]


def test_identificador_igual_ao_nome_da_rota_continua_sendo_identificador(
    harness: Harness,
) -> None:
    response = harness.client.get(f"{PATH}/identity")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "USER_NOT_FOUND"


# Criterio 11: a operacao nao altera nenhum registro.


def test_operacao_nao_altera_nenhum_registro(harness: Harness) -> None:
    before = _snapshot(harness.factory)

    harness.items(query="ana", limit=50)
    harness.items()
    harness.client.get(PATH, params={"limit": "0"})

    assert _snapshot(harness.factory) == before


# Requisitos tecnicos: log com a correlacao e sem o valor de `query`.


def test_log_tem_a_correlacao_e_nao_tem_o_valor_da_query(harness: Harness) -> None:
    response = harness.client.get(
        PATH,
        params={"query": "pedro.santana@exemplo.com", "limit": 3},
        headers={"X-Correlation-ID": "corr-011"},
    )

    assert response.status_code == 200
    [message] = harness.logs.messages
    record = json.loads(message)
    assert record["correlationId"] == "corr-011"
    assert (record["limit"], record["itemsCount"]) == (3, 1)
    assert "santana" not in message
    assert "query" not in record
