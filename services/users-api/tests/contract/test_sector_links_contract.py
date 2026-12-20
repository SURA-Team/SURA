"""countSectorUserLinks e listPropertyJobTitles do contrato de Usuarios (TASK-USER-012).

Os nomes dos testes citam o criterio de aceite da TASK-USER-012 que comprovam (CA1 a CA4,
CA9 e CA10). A Auth API e simulada, como em `test_user_links_contract.py`.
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

SECTOR_COUNTS_PATH = "/api/v1/users/sector-link-counts"
JOB_TITLES_PATH = "/api/v1/users/property-job-titles"
AUTHORIZED = {"Authorization": "Bearer com-permissao"}
# (id, situacao, propriedade, setor, cargo)
USERS = [
    ("u-ativo", "active", "property-1", "sector-reception", "job-title-receptionist"),
    ("u-ativo-2", "active", "property-1", "sector-reception", "job-title-receptionist"),
    ("u-pendente", "registration_pending", "property-1", "sector-reception", "job-title-manager"),
    ("u-bloqueado", "blocked", "property-1", "sector-kitchen", "job-title-cook"),
    ("u-convidado", "invited", "property-1", "sector-reception", "job-title-intern"),
    ("u-expirado", "invitation_expired", "property-2", "sector-kitchen", "job-title-cook"),
    ("u-cancelado", "invitation_cancelled", "property-2", "sector-reception", "job-title-x"),
    ("u-inativo", "inactive", "property-2", "sector-reception", "job-title-y"),
    ("u-outro", "active", "property-3", "sector-finance", "job-title-analyst"),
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
        for user_id, status, *_ in USERS:
            session.add(UserModel(id=user_id, email=f"{user_id}@exemplo.com", status=status))
        session.flush()
        for user_id, _, property_id, sector_id, job_title_id in USERS:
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


def _count(sector_id: str, property_id: str, linked: int, pending: int) -> dict:
    return {
        "sectorId": sector_id,
        "propertyId": property_id,
        "linkedUsersCount": linked,
        "pendingInvitationsCount": pending,
    }


def _error(code: str, message: str, details: dict | None = None) -> dict:
    return {
        "success": False,
        "error": {"code": code, "message": message, "details": details or {}},
    }


def test_CA1_ContagemPorParDeSetorEPropriedadeComUsuariosEConvites(api) -> None:
    params = {
        "sectorId": ["sector-reception", "sector-kitchen"],
        "propertyId": ["property-1", "property-2"],
    }

    response = api.client.get(SECTOR_COUNTS_PATH, params=params, headers=AUTHORIZED)

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "items": [
                # active, active e registration_pending; o convidado e convite pendente.
                _count("sector-reception", "property-1", 3, 1),
                # invitation_cancelled e inactive nao entram em nenhuma das contagens.
                _count("sector-reception", "property-2", 0, 0),
                # blocked conta como usuario com vinculo.
                _count("sector-kitchen", "property-1", 1, 0),
                # invitation_expired conta como convite pendente.
                _count("sector-kitchen", "property-2", 0, 1),
            ]
        },
    }


def test_CA1_UmItemPorParSemRepeticaoNaOrdemDosSetoresEDasPropriedades(api) -> None:
    params = {
        "sectorId": ["sector-kitchen", "sector-reception", "sector-kitchen"],
        "propertyId": ["property-2", "property-1", "property-2"],
    }

    response = api.client.get(SECTOR_COUNTS_PATH, params=params, headers=AUTHORIZED)

    pairs = [(i["sectorId"], i["propertyId"]) for i in response.json()["data"]["items"]]
    assert pairs == [
        ("sector-kitchen", "property-2"),
        ("sector-kitchen", "property-1"),
        ("sector-reception", "property-2"),
        ("sector-reception", "property-1"),
    ]


def test_CA2_SetorOuPropriedadeSemVinculoOuDesconhecidosContamZero(api) -> None:
    params = {
        "sectorId": ["sector-finance", "setor-desconhecido"],
        "propertyId": ["property-1", "propriedade-desconhecida"],
    }

    response = api.client.get(SECTOR_COUNTS_PATH, params=params, headers=AUTHORIZED)

    assert response.status_code == 200
    assert response.json()["data"]["items"] == [
        _count("sector-finance", "property-1", 0, 0),
        _count("sector-finance", "propriedade-desconhecida", 0, 0),
        _count("setor-desconhecido", "property-1", 0, 0),
        _count("setor-desconhecido", "propriedade-desconhecida", 0, 0),
    ]


def test_CA9_CargosDistintosPorPropriedadeContandoUmaVezOCargoRepetido(api) -> None:
    params = {"propertyId": ["property-1", "property-2", "property-1"]}

    response = api.client.get(JOB_TITLES_PATH, params=params, headers=AUTHORIZED)

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "items": [
                # Recepcionista aparece uma vez para duas pessoas; o convidado nao entra.
                {
                    "propertyId": "property-1",
                    "jobTitleIds": [
                        "job-title-cook",
                        "job-title-manager",
                        "job-title-receptionist",
                    ],
                },
                # Convites e inativos nao tem vinculo oficial de colaborador.
                {"propertyId": "property-2", "jobTitleIds": []},
            ]
        },
    }


def test_CA10_PropriedadeSemVinculoOuDesconhecidaDevolveListaVazia(api) -> None:
    params = {"propertyId": ["property-3", "desconhecida"]}

    response = api.client.get(JOB_TITLES_PATH, params=params, headers=AUTHORIZED)

    assert response.status_code == 200
    assert response.json()["data"]["items"] == [
        {"propertyId": "property-3", "jobTitleIds": ["job-title-analyst"]},
        {"propertyId": "desconhecida", "jobTitleIds": []},
    ]


@pytest.mark.parametrize(
    ("path", "params"),
    [
        (SECTOR_COUNTS_PATH, {"sectorId": "sector-reception", "propertyId": "property-1"}),
        (JOB_TITLES_PATH, {"propertyId": "property-1"}),
    ],
)
@pytest.mark.parametrize("token", ["sem-permissao", "com-escopo"])
def test_CA3_SemAPermissaoDevolve403Forbidden(api, path, params, token) -> None:
    response = api.client.get(path, params=params, headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 403
    assert response.json() == _error(
        "FORBIDDEN",
        "Você não tem permissão para realizar esta ação.",
        {"requiredPermission": "users.links.read"},
    )


def test_CA4_AsConsultasNaoAlteramNenhumRegistro(api) -> None:
    def snapshot() -> list:
        with api.factory() as session:
            users = session.execute(select(UserModel.__table__)).all()
            links = session.execute(select(UserOfficialLinkModel.__table__)).all()

        return sorted(users) + sorted(links)

    before = snapshot()
    api.client.get(
        SECTOR_COUNTS_PATH,
        params={"sectorId": ["sector-reception", "x"], "propertyId": ["property-1", "y"]},
        headers=AUTHORIZED,
    )
    api.client.get(JOB_TITLES_PATH, params={"propertyId": ["property-1", "y"]}, headers=AUTHORIZED)

    assert snapshot() == before


@pytest.mark.parametrize(
    ("path", "params", "field"),
    [
        (SECTOR_COUNTS_PATH, {"propertyId": "property-1"}, "sectorId"),
        (SECTOR_COUNTS_PATH, {"sectorId": "sector-reception"}, "propertyId"),
        (
            SECTOR_COUNTS_PATH,
            {"sectorId": [f"s-{i}" for i in range(101)], "propertyId": "property-1"},
            "sectorId",
        ),
        (
            SECTOR_COUNTS_PATH,
            {"sectorId": "sector-reception", "propertyId": [f"p-{i}" for i in range(101)]},
            "propertyId",
        ),
        (SECTOR_COUNTS_PATH, {"sectorId": ["a", ""], "propertyId": "property-1"}, "sectorId"),
        (SECTOR_COUNTS_PATH, {"sectorId": "\x01", "propertyId": "property-1"}, "sectorId"),
        (
            SECTOR_COUNTS_PATH,
            {"sectorId": "a", "propertyId": "property-1", "status": "active"},
            "status",
        ),
        (JOB_TITLES_PATH, {}, "propertyId"),
        (JOB_TITLES_PATH, {"propertyId": [f"p-{i}" for i in range(101)]}, "propertyId"),
        (JOB_TITLES_PATH, {"propertyId": ["property-1", ""]}, "propertyId"),
        (JOB_TITLES_PATH, {"propertyId": "property-1", "sectorId": "a"}, "sectorId"),
    ],
)
def test_ParametroInvalidoOuDesconhecidoDevolve400(api, path, params, field) -> None:
    response = api.client.get(path, params=params, headers=AUTHORIZED)

    assert response.status_code == 400
    assert response.json() == _error(
        "VALIDATION_ERROR", "Um ou mais campos são inválidos.", {"field": field}
    )


def test_CemSetoresECemPropriedadesSaoAceitos(api) -> None:
    params = {
        "sectorId": [f"s-{i}" for i in range(100)],
        "propertyId": [f"p-{i}" for i in range(100)],
    }

    response = api.client.get(SECTOR_COUNTS_PATH, params=params, headers=AUTHORIZED)

    assert response.status_code == 200
    assert len(response.json()["data"]["items"]) == 100 * 100


@pytest.mark.parametrize("path", [SECTOR_COUNTS_PATH, JOB_TITLES_PATH])
def test_SemBearerDevolve401SemConsultarAAuthApi(api, path) -> None:
    response = api.client.get(path, params={"sectorId": "a", "propertyId": "property-1"})

    assert response.status_code == 401
    assert response.json() == _error("AUTH_ACCESS_TOKEN_FAILED", "Sessão inválida ou expirada.")
    assert api.resolver.calls == []


@pytest.mark.parametrize("path", [SECTOR_COUNTS_PATH, JOB_TITLES_PATH])
@pytest.mark.parametrize(
    ("token", "status_code", "code"),
    [
        ("recusado", 401, "AUTH_ACCESS_TOKEN_FAILED"),
        ("senha-temporaria", 403, "AUTH_PASSWORD_CHANGE_REQUIRED"),
        ("auth-fora", 503, "SERVICE_UNAVAILABLE"),
    ],
)
def test_RespostaDaAuthApiDefineOErro(api, path, token, status_code, code) -> None:
    params = {"propertyId": "property-1"}
    if path == SECTOR_COUNTS_PATH:
        params["sectorId"] = "sector-reception"

    response = api.client.get(path, params=params, headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == status_code
    assert response.json()["error"]["code"] == code
