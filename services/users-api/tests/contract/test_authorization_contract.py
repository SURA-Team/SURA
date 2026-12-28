"""getUserAuthorization e registerPermissionCatalog do contrato de Usuarios (TASK-USER-004).

`includedInAdmin` no catalogo e o efeito dele em `getUserAuthorization` (SPEC-002, T014).
"""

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
    get_user_repository,
)
from users_api.application.errors import AuthorizationCacheUnavailableError
from users_api.domain.audit import AuditAction
from users_api.domain.permissions import ROLES_READ, GrantedPermission, Principal
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    PermissionModel,
    RoleModel,
    RolePermissionModel,
    UserModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_authorization_repository import (
    PostgresAuthorizationRepository,
)
from users_api.infrastructure.postgres_user_repository import PostgresUserRepository
from users_api.main import app

SCOPES = {"self", "team", "sector", "property", "managementChain"}
CATALOG_PATH = "/api/v1/permission-catalogs/users"
UNAVAILABLE = {
    "success": False,
    "error": {
        "code": "SERVICE_UNAVAILABLE",
        "message": "Serviço temporariamente indisponível. Tente novamente.",
        "details": {},
    },
}
INVALID_STATE = {
    "success": False,
    "error": {
        "code": "USER_INVALID_STATE",
        "message": "Esta ação não está disponível para a situação atual do usuário.",
        "details": {},
    },
}


@dataclass
class FakeInvalidator:
    available: bool = True
    # Numero de chamadas que ainda respondem; depois, a Auth API cai.
    successes_left: int | None = None
    calls: list[str | None] = field(default_factory=list)
    # Invalidacoes por usuario: os identificadores e o correlation id de cada chamada.
    user_calls: list[tuple[tuple[str, ...], str | None]] = field(default_factory=list)

    def invalidate_all(self, correlation_id: str | None) -> None:
        self.calls.append(correlation_id)
        self._respond()

    def invalidate_users(self, user_ids: Sequence[str], correlation_id: str | None) -> None:
        self.user_calls.append((tuple(user_ids), correlation_id))
        self._respond()

    def _respond(self) -> None:
        if self.successes_left is not None:
            if self.successes_left == 0:
                raise AuthorizationCacheUnavailableError
            self.successes_left -= 1
        if not self.available:
            raise AuthorizationCacheUnavailableError


@dataclass
class Harness:
    client: TestClient
    factory: sessionmaker[Session]
    invalidator: FakeInvalidator
    audit: InMemoryAuditTrail

    def register(self, permissions: list[dict], service: str = "users", **kwargs):
        return self.client.put(
            f"/api/v1/permission-catalogs/{service}", json={"permissions": permissions}, **kwargs
        )

    def active_codes(self) -> set[str]:
        with self.factory() as session:
            return set(
                session.scalars(
                    select(PermissionModel.code).where(PermissionModel.discontinued.is_(False))
                )
            )

    def grant(self, role: str, code: str, scope: str | None = None) -> None:
        with self.factory.begin() as session:
            if session.get(RoleModel, role) is None:
                session.add(RoleModel(code=role, name=role, protected=False))
            session.add(RolePermissionModel(role_code=role, permission_code=code, scope=scope))

    def assign(self, user_id: str, *roles: str) -> None:
        with self.factory.begin() as session:
            session.add_all(UserRoleModel(user_id=user_id, role_code=role) for role in roles)


def _item(code: str, scopes: list[str] | None = None, **extra) -> dict:
    return {
        "code": code,
        "description": f"Descricao de {code}.",
        "allowedScopes": scopes or [],
        **extra,
    }


USERS_CATALOG = [
    _item("users.users.read", ["property", "sector"]),
    _item("users.invitations.create", ["property", "sector"]),
    _item("users.roles.read"),
]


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
        # O `admin` vem da migration; aqui o banco e criado pelos modelos.
        session.add(RoleModel(code="admin", name="Administrador", protected=True))
        session.add_all(
            UserModel(id=i, email=f"{i}@exemplo.com", status=s)
            for i, s in [
                ("user-1", "active"),
                ("user-2", "active"),
                ("user-3", "invited"),
                ("user-4", "active"),
                ("user-5", "invitation_expired"),
                ("user-6", "invitation_cancelled"),
                ("user-7", "inactive"),
                ("user-8", "blocked"),
            ]
        )

    invalidator = FakeInvalidator()
    audit = InMemoryAuditTrail()
    app.dependency_overrides[get_user_repository] = lambda: PostgresUserRepository(factory)
    app.dependency_overrides[get_authorization_repository] = (
        lambda: PostgresAuthorizationRepository(factory)
    )
    app.dependency_overrides[get_authorization_cache_invalidator] = lambda: invalidator
    app.dependency_overrides[get_audit_trail] = lambda: audit

    try:
        harness = Harness(TestClient(app), factory, invalidator, audit)
        assert harness.register(USERS_CATALOG).status_code == 200
        audit.events.clear()
        yield harness
    finally:
        app.dependency_overrides.clear()


# registerPermissionCatalog


def test_registro_grava_o_catalogo_com_os_escopos_aceitos(harness: Harness) -> None:
    response = harness.register([*USERS_CATALOG, _item("users.users.update", ["self"])])

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {"service": "users", "registered": 4, "discontinued": []},
    }
    with harness.factory() as session:
        model = session.get(PermissionModel, "users.users.update")
        assert (model.service, model.allowed_scopes) == ("users", ["self"])


def test_registrar_o_mesmo_catalogo_nao_duplica_nem_invalida(harness: Harness) -> None:
    response = harness.register(USERS_CATALOG)

    assert response.status_code == 200
    assert response.json()["data"] == {"service": "users", "registered": 3, "discontinued": []}
    assert harness.active_codes() == {item["code"] for item in USERS_CATALOG}
    assert harness.invalidator.calls == []


def test_registro_de_outro_servico_nao_toca_no_catalogo_existente(harness: Harness) -> None:
    response = harness.register([_item("auth.audit.read")], service="auth")

    assert response.status_code == 200
    assert harness.active_codes() == {item["code"] for item in USERS_CATALOG} | {"auth.audit.read"}


@pytest.mark.parametrize(
    "permissions",
    [
        [_item("auth.audit.read")],
        [_item("users.users.read"), _item("users.users.read")],
    ],
    ids=["prefixo-divergente", "codigo-repetido"],
)
def test_catalogo_invalido_retorna_400_e_nada_muda(harness: Harness, permissions) -> None:
    response = harness.register(permissions)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "code"}
    assert harness.active_codes() == {item["code"] for item in USERS_CATALOG}


@pytest.mark.parametrize(
    "body",
    [
        {"permissions": [{"code": "users.Users.read", "description": "x", "allowedScopes": []}]},
        {"permissions": [{"code": "users.users.read", "description": "", "allowedScopes": []}]},
        {"permissions": [_item("users.users.read", ["global"])]},
        {"permissions": [_item("users.users.read", ["self", "self"])]},
        {"permissions": [{**_item("users.users.read"), "extra": 1}]},
        {"items": []},
    ],
)
def test_corpo_fora_do_contrato_retorna_400(harness: Harness, body: dict) -> None:
    response = harness.client.put(CATALOG_PATH, json=body)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_prefixo_de_servico_invalido_retorna_400(harness: Harness) -> None:
    response = harness.register([], service="Users")

    assert response.status_code == 400


def test_permissao_ausente_e_descontinuada_e_sai_dos_perfis(harness: Harness) -> None:
    harness.grant("gerente-de-hotel", "users.roles.read")
    harness.grant("gerente-de-hotel", "users.users.read", "property")

    response = harness.register(USERS_CATALOG[:2], headers={"X-Correlation-ID": "corr-9"})

    assert response.status_code == 200
    assert response.json()["data"] == {
        "service": "users",
        "registered": 2,
        "discontinued": ["users.roles.read"],
    }
    # Antes do commit e, como melhor esforco, depois dele.
    assert harness.invalidator.calls == ["corr-9", "corr-9"]
    assert "users.roles.read" not in harness.active_codes()
    with harness.factory() as session:
        remaining = set(session.scalars(select(RolePermissionModel.permission_code)))
    assert remaining == {"users.users.read"}


def test_codigo_descontinuado_nao_volta_ao_catalogo(harness: Harness) -> None:
    assert harness.register(USERS_CATALOG[:2]).status_code == 200

    response = harness.register(USERS_CATALOG)

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "code"}
    assert "users.roles.read" not in harness.active_codes()


def test_auth_api_indisponivel_na_descontinuacao_retorna_503_e_nada_muda(
    harness: Harness,
) -> None:
    harness.grant("gerente-de-hotel", "users.roles.read")
    harness.invalidator.available = False

    response = harness.register(USERS_CATALOG[:2])

    assert response.status_code == 503
    assert response.json() == UNAVAILABLE
    assert harness.active_codes() == {item["code"] for item in USERS_CATALOG}
    with harness.factory() as session:
        assert session.scalar(select(RolePermissionModel.permission_code)) == "users.roles.read"
    assert harness.audit.events == []


def test_falha_da_segunda_invalidacao_nao_desfaz_o_registro(harness: Harness) -> None:
    harness.invalidator.successes_left = 1

    response = harness.register(USERS_CATALOG[:2])

    assert response.status_code == 200
    assert response.json()["data"]["discontinued"] == ["users.roles.read"]
    assert len(harness.invalidator.calls) == 2
    assert "users.roles.read" not in harness.active_codes()


def test_registro_gera_evento_de_auditoria(harness: Harness) -> None:
    response = harness.register(
        [*USERS_CATALOG[:2], _item("users.users.update")], headers={"X-Correlation-ID": "corr-1"}
    )

    assert response.status_code == 200
    [event] = harness.audit.events
    assert event.action is AuditAction.PERMISSION_CATALOG_REGISTERED
    assert (event.resource_type, event.resource_id) == ("permissionCatalog", "users")
    assert event.correlation_id == "corr-1"
    assert event.metadata == {
        "included": ["users.users.update"],
        "discontinued": ["users.roles.read"],
    }


# getUserAuthorization


def test_consulta_devolve_perfis_e_a_uniao_das_permissoes(harness: Harness) -> None:
    harness.grant("gerente-de-hotel", "users.users.read", "property")
    harness.grant("gerente-de-hotel", "users.invitations.create", "property")
    harness.grant("auditoria", "users.users.read", "sector")
    harness.grant("auditoria", "users.roles.read")
    harness.assign("user-1", "gerente-de-hotel", "auditoria")

    response = harness.client.get("/api/v1/users/user-1/authorization")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "userId": "user-1",
            "roles": ["auditoria", "gerente-de-hotel"],
            "permissions": [
                {"code": "users.invitations.create", "scope": "property"},
                {"code": "users.roles.read"},
                {"code": "users.users.read", "scope": "property"},
                {"code": "users.users.read", "scope": "sector"},
            ],
        },
    }


def test_permissao_irrestrita_em_algum_perfil_sai_uma_vez_sem_escopo(harness: Harness) -> None:
    harness.grant("gerente-de-hotel", "users.users.read", "property")
    harness.grant("rh", "users.users.read")
    harness.assign("user-1", "gerente-de-hotel", "rh")

    permissions = harness.client.get("/api/v1/users/user-1/authorization").json()["data"][
        "permissions"
    ]

    assert permissions == [{"code": "users.users.read"}]


def test_admin_recebe_todas_as_permissoes_ativas_sem_escopo(harness: Harness) -> None:
    harness.register([_item("auth.audit.read")], service="auth")
    harness.assign("user-2", "admin")

    data = harness.client.get("/api/v1/users/user-2/authorization").json()["data"]

    assert data["roles"] == ["admin"]
    assert data["permissions"] == [
        {"code": "auth.audit.read"},
        {"code": "users.invitations.create"},
        {"code": "users.roles.read"},
        {"code": "users.users.read"},
    ]


def test_permissao_descontinuada_nunca_e_devolvida(harness: Harness) -> None:
    harness.grant("auditoria", "users.roles.read")
    harness.assign("user-1", "auditoria")
    harness.assign("user-2", "admin")
    harness.register(USERS_CATALOG[:2])

    for user_id in ("user-1", "user-2"):
        data = harness.client.get(f"/api/v1/users/{user_id}/authorization").json()["data"]
        assert "users.roles.read" not in {grant["code"] for grant in data["permissions"]}


def test_codigos_de_perfil_em_minusculas_sem_repeticao_e_escopos_do_adr_007(
    harness: Harness,
) -> None:
    for scope in sorted(SCOPES & {"property", "sector"}):
        harness.grant("gerente-de-hotel", "users.users.read", scope)
    harness.assign("user-3", "gerente-de-hotel", "admin")

    data = harness.client.get("/api/v1/users/user-3/authorization").json()["data"]

    assert data["roles"] == sorted(set(data["roles"]))
    assert all(role == role.lower() for role in data["roles"])
    assert {grant["scope"] for grant in data["permissions"] if "scope" in grant} <= SCOPES


def test_usuario_inexistente_retorna_404(harness: Harness) -> None:
    response = harness.client.get("/api/v1/users/user-999/authorization")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "USER_NOT_FOUND"


@pytest.mark.parametrize("user_id", ["user-5", "user-6", "user-7", "user-8"])
def test_situacao_que_nao_inicia_sessao_retorna_409(harness: Harness, user_id: str) -> None:
    harness.assign(user_id, "admin")

    response = harness.client.get(f"/api/v1/users/{user_id}/authorization")

    assert response.status_code == 409
    assert response.json() == INVALID_STATE


def test_usuario_sem_perfil_retorna_409_provisoriamente(harness: Harness) -> None:
    # PENDENTE na TASK-USER-004: resposta para usuario sem perfil (RN-AUTH-12).
    response = harness.client.get("/api/v1/users/user-4/authorization")

    assert response.status_code == 409
    assert response.json() == INVALID_STATE


def test_consulta_recusa_parametro_desconhecido(harness: Harness) -> None:
    response = harness.client.get("/api/v1/users/user-1/authorization", params={"x": "1"})

    assert response.status_code == 400


# includedInAdmin (SPEC-002, T014; ADR-054, item 5)

READ_ALL = "files.folders.readAll"
FILES_CATALOG = [_item("files.files.read"), _item(READ_ALL, includedInAdmin=False)]


class CatalogReader:
    """No lugar da Auth API em `listPermissions`: quem chama tem `users.roles.read`."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del access_token, correlation_id
        return Principal(permissions=(GrantedPermission(ROLES_READ),), user_id="user-1")


def _codes(harness: Harness, user_id: str) -> list[str]:
    response = harness.client.get(f"/api/v1/users/{user_id}/authorization")
    assert response.status_code == 200
    return [grant["code"] for grant in response.json()["data"]["permissions"]]


def _included_in_admin(harness: Harness, code: str) -> bool:
    with harness.factory() as session:
        return session.get(PermissionModel, code).included_in_admin


def test_included_in_admin_ausente_vale_verdadeiro(harness: Harness) -> None:
    response = harness.register([_item("files.files.read")], service="files")

    assert response.status_code == 200
    assert response.json()["data"] == {"service": "files", "registered": 1, "discontinued": []}
    assert _included_in_admin(harness, "files.files.read") is True


def test_registro_grava_included_in_admin_falso(harness: Harness) -> None:
    response = harness.register(FILES_CATALOG, service="files")

    assert response.status_code == 200
    assert _included_in_admin(harness, READ_ALL) is False
    assert _included_in_admin(harness, "files.files.read") is True
    # Inclusao sem mudanca de `includedInAdmin`: nada a invalidar por isso.
    assert harness.invalidator.user_calls == []


@pytest.mark.parametrize("value", ["false", 0, None, "nao"])
def test_included_in_admin_fora_do_contrato_retorna_400(harness: Harness, value) -> None:
    response = harness.register([_item(READ_ALL, includedInAdmin=value)], service="files")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert harness.active_codes() == {item["code"] for item in USERS_CATALOG}


def test_admin_nao_recebe_a_permissao_com_included_in_admin_falso(harness: Harness) -> None:
    harness.register(FILES_CATALOG, service="files")
    harness.assign("user-2", "admin")

    codes = _codes(harness, "user-2")

    assert READ_ALL not in codes
    assert "files.files.read" in codes


def test_outro_perfil_com_a_permissao_a_recebe_normalmente(harness: Harness) -> None:
    harness.register(FILES_CATALOG, service="files")
    harness.grant("auditoria-de-arquivos", READ_ALL)
    harness.assign("user-1", "auditoria-de-arquivos")

    assert _codes(harness, "user-1") == [READ_ALL]


def test_admin_com_outro_perfil_que_concede_a_permissao_a_recebe(harness: Harness) -> None:
    harness.register(FILES_CATALOG, service="files")
    harness.grant("auditoria-de-arquivos", READ_ALL)
    harness.assign("user-2", "admin", "auditoria-de-arquivos")

    data = harness.client.get("/api/v1/users/user-2/authorization").json()["data"]

    assert data["roles"] == ["admin", "auditoria-de-arquivos"]
    # Uma vez so, sem escopo, junto das permissoes implicitas do `admin`.
    assert data["permissions"] == [
        {"code": "files.files.read"},
        {"code": READ_ALL},
        {"code": "users.invitations.create"},
        {"code": "users.roles.read"},
        {"code": "users.users.read"},
    ]


def test_mudar_included_in_admin_invalida_o_cache_dos_usuarios_com_admin(
    harness: Harness,
) -> None:
    harness.register(FILES_CATALOG, service="files")
    harness.assign("user-2", "admin")
    harness.assign("user-4", "admin")
    # Quem nao tem o `admin` nao tem o cache invalidado.
    harness.grant("auditoria", "users.roles.read")
    harness.assign("user-1", "auditoria")

    response = harness.register(
        [_item("files.files.read"), _item(READ_ALL)],
        service="files",
        headers={"X-Correlation-ID": "corr-7"},
    )

    assert response.status_code == 200
    assert _included_in_admin(harness, READ_ALL) is True
    # Antes do commit e, como melhor esforco, depois dele; so os usuarios com o `admin`.
    assert harness.invalidator.user_calls == [
        (("user-2", "user-4"), "corr-7"),
        (("user-2", "user-4"), "corr-7"),
    ]
    assert harness.invalidator.calls == []
    assert READ_ALL in _codes(harness, "user-2")


def test_repetir_o_mesmo_included_in_admin_nao_invalida(harness: Harness) -> None:
    harness.register(FILES_CATALOG, service="files")
    harness.assign("user-2", "admin")

    response = harness.register(FILES_CATALOG, service="files")

    assert response.status_code == 200
    assert harness.invalidator.user_calls == []
    assert harness.invalidator.calls == []


def test_auth_api_indisponivel_na_mudanca_de_included_in_admin_retorna_503_e_nada_muda(
    harness: Harness,
) -> None:
    harness.register([_item("files.files.read"), _item(READ_ALL)], service="files")
    harness.assign("user-2", "admin")
    harness.audit.events.clear()
    harness.invalidator.available = False

    response = harness.register(FILES_CATALOG, service="files")

    assert response.status_code == 503
    assert response.json() == UNAVAILABLE
    assert _included_in_admin(harness, READ_ALL) is True
    assert harness.audit.events == []


def test_descontinuar_e_mudar_included_in_admin_invalida_todo_o_cache(
    harness: Harness,
) -> None:
    harness.register([_item("files.files.read"), _item(READ_ALL)], service="files")
    harness.assign("user-2", "admin")

    response = harness.register([_item(READ_ALL, includedInAdmin=False)], service="files")

    assert response.status_code == 200
    assert response.json()["data"]["discontinued"] == ["files.files.read"]
    # A invalidacao de todo o cache ja abrange os administradores.
    assert len(harness.invalidator.calls) == 2
    assert harness.invalidator.user_calls == []


def test_listagem_do_catalogo_mostra_included_in_admin_so_quando_falso(
    harness: Harness,
) -> None:
    harness.register(FILES_CATALOG, service="files")
    app.dependency_overrides[get_permission_resolver] = lambda: CatalogReader()

    response = harness.client.get(
        "/api/v1/permissions",
        params={"service": "files"},
        headers={"Authorization": "Bearer leitor"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["items"] == [
        {
            "code": "files.files.read",
            "service": "files",
            "description": "Descricao de files.files.read.",
            "allowedScopes": [],
            "status": "active",
        },
        {
            "code": READ_ALL,
            "service": "files",
            "description": f"Descricao de {READ_ALL}.",
            "allowedScopes": [],
            "status": "active",
            "includedInAdmin": False,
        },
    ]
