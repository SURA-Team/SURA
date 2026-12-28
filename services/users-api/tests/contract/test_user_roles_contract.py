"""`getUserRoles` e `replaceUserRoles` do contrato de Usuarios (TASK-USER-032)."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_audit_trail,
    get_authorization_cache_invalidator,
    get_authorization_repository,
    get_permission_resolver,
)
from users_api.application.errors import AuthorizationCacheUnavailableError
from users_api.domain.audit import AuditAction
from users_api.domain.permissions import (
    ADMIN_ROLE_ASSIGN,
    ROLES_READ,
    USER_ROLES_UPDATE,
    GrantedPermission,
    Principal,
)
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    RoleModel,
    UserModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_authorization_repository import (
    PostgresAuthorizationRepository,
)
from users_api.main import app

PERMISSIONS = {
    "gere": (GrantedPermission(USER_ROLES_UPDATE),),
    "gere-admin": (
        GrantedPermission(USER_ROLES_UPDATE),
        GrantedPermission(ADMIN_ROLE_ASSIGN),
    ),
    "le": (GrantedPermission(ROLES_READ),),
    # Condicional nao autoriza (fail closed).
    "gere-com-escopo": (GrantedPermission(USER_ROLES_UPDATE, "property"),),
}

ROLES = [
    ("admin", "Administrador", True),
    ("recepcao", "Recepção", False),
    ("cozinha", "Cozinha", False),
    ("auditoria", "Auditoria", False),
]

USERS = [
    ("user-active-1", "active"),
    ("user-inactive", "inactive"),
    ("user-cancelled", "invitation_cancelled"),
    ("admin-a", "active"),
    ("admin-b", "active"),
]

USER_ROLES = [
    ("user-active-1", "recepcao"),
    ("user-inactive", "recepcao"),
    ("user-cancelled", "recepcao"),
    ("admin-a", "admin"),
    ("admin-a", "recepcao"),
    ("admin-b", "admin"),
]


class FakeResolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        return Principal(permissions=PERMISSIONS.get(access_token, ()), user_id="user-op")


@dataclass
class SpyInvalidator:
    calls: list[tuple[tuple[str, ...], str | None]] = field(default_factory=list)
    all_calls: list[str | None] = field(default_factory=list)
    failures: int = 0

    def invalidate_all(self, correlation_id: str | None) -> None:
        self.all_calls.append(correlation_id)

    def invalidate_users(self, user_ids: Sequence[str], correlation_id: str | None) -> None:
        if self.failures:
            self.failures -= 1
            raise AuthorizationCacheUnavailableError
        self.calls.append((tuple(user_ids), correlation_id))


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    audit: InMemoryAuditTrail
    invalidator: SpyInvalidator

    def get(self, user_id: str, token: str = "le"):
        return self.client.get(
            f"/api/v1/users/{user_id}/roles",
            headers={"Authorization": f"Bearer {token}"},
        )

    def put(self, user_id: str, roles, token: str = "gere"):
        return self.client.put(
            f"/api/v1/users/{user_id}/roles",
            json={"roles": roles},
            headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"},
        )

    def roles_of(self, user_id: str) -> list[str]:
        with self.factory() as session:
            return sorted(
                session.scalars(
                    select(UserRoleModel.role_code).where(UserRoleModel.user_id == user_id)
                )
            )

    def add_active_admin(self, user_id: str) -> None:
        with self.factory.begin() as session:
            session.add(UserModel(id=user_id, email=f"{user_id}@exemplo.com", status="active"))
            session.add(UserRoleModel(user_id=user_id, role_code="admin"))


@pytest.fixture
def api() -> Iterator[Api]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    with factory.begin() as session:
        session.add_all(
            RoleModel(code=code, name=name, protected=protected)
            for code, name, protected in ROLES
        )
        session.add_all(
            UserModel(id=i, email=f"{i}@exemplo.com", status=s) for i, s in USERS
        )
        session.flush()
        session.add_all(
            UserRoleModel(user_id=u, role_code=r) for u, r in USER_ROLES
        )

    audit = InMemoryAuditTrail()
    invalidator = SpyInvalidator()
    app.dependency_overrides[get_permission_resolver] = lambda: FakeResolver()
    app.dependency_overrides[get_authorization_repository] = lambda: (
        PostgresAuthorizationRepository(factory)
    )
    app.dependency_overrides[get_audit_trail] = lambda: audit
    app.dependency_overrides[get_authorization_cache_invalidator] = lambda: invalidator

    try:
        yield Api(TestClient(app), factory, audit, invalidator)
    finally:
        app.dependency_overrides.clear()


def _error(response) -> dict:
    return response.json()["error"]


# getUserRoles


def test_devolve_os_perfis_do_usuario_com_nome(api: Api) -> None:
    response = api.get("admin-a")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "userId": "admin-a",
            "roles": [
                {"code": "admin", "name": "Administrador"},
                {"code": "recepcao", "name": "Recepção"},
            ],
        },
    }


def test_get_usuario_inexistente_retorna_404(api: Api) -> None:
    response = api.get("nao-existe")

    assert response.status_code == 404
    assert _error(response)["code"] == "USER_NOT_FOUND"


def test_get_sem_users_roles_read_retorna_403(api: Api) -> None:
    response = api.get("user-active-1", token="gere")

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.roles.read"}


def test_get_sem_bearer_retorna_401(api: Api) -> None:
    response = api.client.get("/api/v1/users/user-active-1/roles")

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"


# replaceUserRoles


def test_substitui_os_perfis_e_devolve_a_lista(api: Api) -> None:
    response = api.put("user-active-1", ["cozinha", "auditoria"])

    assert response.status_code == 200
    assert response.json()["data"] == {
        "userId": "user-active-1",
        "roles": [
            {"code": "auditoria", "name": "Auditoria"},
            {"code": "cozinha", "name": "Cozinha"},
        ],
    }
    assert api.roles_of("user-active-1") == ["auditoria", "cozinha"]


def test_invalida_o_cache_do_usuario_antes_de_responder(api: Api) -> None:
    api.put("user-active-1", ["cozinha"])

    assert api.invalidator.calls == [(("user-active-1",), "corr-1")]
    assert api.invalidator.all_calls == []


def test_auth_api_indisponivel_retorna_503_e_nada_muda(api: Api) -> None:
    api.invalidator.failures = 1

    response = api.put("user-active-1", ["cozinha"])

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    assert api.roles_of("user-active-1") == ["recepcao"]
    assert api.audit.events == []


def test_gera_auditoria_por_perfil_incluido_e_retirado(api: Api) -> None:
    api.put("user-active-1", ["cozinha"])

    eventos = {(e.action, e.metadata["role"]) for e in api.audit.events}
    assert eventos == {
        (AuditAction.USER_ROLE_ASSIGNED, "cozinha"),
        (AuditAction.USER_ROLE_REVOKED, "recepcao"),
    }
    for event in api.audit.events:
        assert (event.resource_type, event.resource_id) == ("user", "user-active-1")
        assert event.user_id == "user-op"
        assert event.correlation_id == "corr-1"


def test_mesma_lista_nao_gera_auditoria(api: Api) -> None:
    response = api.put("user-active-1", ["recepcao"])

    assert response.status_code == 200
    assert api.audit.events == []
    assert api.roles_of("user-active-1") == ["recepcao"]


def test_lista_vazia_retorna_409_user_without_roles(api: Api) -> None:
    response = api.put("user-active-1", [])

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_WITHOUT_ROLES"
    assert api.roles_of("user-active-1") == ["recepcao"]
    assert api.invalidator.calls == []


def test_perfil_inexistente_retorna_400_com_field_roles(api: Api) -> None:
    response = api.put("user-active-1", ["recepcao", "nao-existe"])

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"] == {"field": "roles"}
    assert api.roles_of("user-active-1") == ["recepcao"]


def test_incluir_admin_sem_a_permissao_retorna_403(api: Api) -> None:
    response = api.put("user-active-1", ["recepcao", "admin"], token="gere")

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.adminRole.assign"}
    assert api.roles_of("user-active-1") == ["recepcao"]


def test_retirar_admin_sem_a_permissao_retorna_403(api: Api) -> None:
    response = api.put("admin-a", ["recepcao"], token="gere")

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.adminRole.assign"}
    assert api.roles_of("admin-a") == ["admin", "recepcao"]


def test_incluir_admin_com_a_permissao(api: Api) -> None:
    response = api.put("user-active-1", ["recepcao", "admin"], token="gere-admin")

    assert response.status_code == 200
    assert api.roles_of("user-active-1") == ["admin", "recepcao"]


def test_retirar_admin_deixando_menos_de_dois_retorna_409(api: Api) -> None:
    # admin-a e admin-b sao os dois unicos administradores ativos.
    response = api.put("admin-a", ["recepcao"], token="gere-admin")

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_ADMIN_MINIMUM"
    assert api.roles_of("admin-a") == ["admin", "recepcao"]


def test_retirar_admin_mantendo_dois_ativos(api: Api) -> None:
    api.add_active_admin("admin-c")

    response = api.put("admin-a", ["recepcao"], token="gere-admin")

    assert response.status_code == 200
    assert api.roles_of("admin-a") == ["recepcao"]


@pytest.mark.parametrize("user_id", ["user-inactive", "user-cancelled"])
def test_usuario_em_situacao_invalida_retorna_409(api: Api, user_id: str) -> None:
    response = api.put(user_id, ["cozinha"], token="gere-admin")

    assert response.status_code == 409
    assert _error(response)["code"] == "USER_INVALID_STATE"
    assert api.roles_of(user_id) == ["recepcao"]


def test_replace_usuario_inexistente_retorna_404(api: Api) -> None:
    response = api.put("nao-existe", ["cozinha"])

    assert response.status_code == 404
    assert _error(response)["code"] == "USER_NOT_FOUND"


@pytest.mark.parametrize("token", ["le", "gere-com-escopo"])
def test_replace_sem_user_roles_update_retorna_403(api: Api, token: str) -> None:
    response = api.put("user-active-1", ["cozinha"], token=token)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.userRoles.update"}
    assert api.roles_of("user-active-1") == ["recepcao"]


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"roles": ["recepcao", "recepcao"]}, "roles"),
        ({"roles": "recepcao"}, "roles"),
        ({"roles": ["MAIUSCULO"]}, "roles"),
        ({}, "roles"),
        ({"roles": ["recepcao"], "extra": 1}, "extra"),
    ],
)
def test_corpo_fora_do_schema_retorna_400(api: Api, body: dict, field: str) -> None:
    response = api.client.put(
        "/api/v1/users/user-active-1/roles",
        json=body,
        headers={"Authorization": "Bearer gere"},
    )

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": field}
    assert api.roles_of("user-active-1") == ["recepcao"]
