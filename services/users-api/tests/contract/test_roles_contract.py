"""`listRoles`, `getRole`, `listPermissions` e `replaceRolePermissions` do contrato de
Usuarios (TASK-USER-015)."""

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
from users_api.domain.permissions import PERMISSION_CATALOG as USERS_PERMISSION_CATALOG
from users_api.domain.permissions import (
    ROLES_CREATE,
    ROLES_DELETE,
    ROLES_READ,
    ROLES_UPDATE,
    GrantedPermission,
    Principal,
)
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    JobTitleRoleModel,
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
from users_api.main import app

PERMISSIONS = {
    "pode-tudo": (GrantedPermission(ROLES_READ), GrantedPermission(ROLES_UPDATE)),
    "so-le": (GrantedPermission(ROLES_READ),),
    # Permissao condicional nao autoriza: a avaliacao de escopo ainda nao existe.
    "le-com-escopo": (GrantedPermission(ROLES_READ, "property"),),
    "cria": (GrantedPermission(ROLES_CREATE),),
    "exclui": (GrantedPermission(ROLES_DELETE),),
    # Condicional nao autoriza (fail closed), como `le-com-escopo`.
    "cria-com-escopo": (GrantedPermission(ROLES_CREATE, "property"),),
}

CATALOG = [
    ("auth.audit.read", "auth", "Consultar e exportar a auditoria.", [], False),
    ("structures.jobTitles.read", "structures", "Consultar cargos.", [], False),
    (
        "structures.properties.read",
        "structures",
        "Consultar propriedades.",
        ["property"],
        False,
    ),
    ("structures.sectors.legacy", "structures", "Permissao antiga.", [], True),
    (
        "users.adminRole.assign",
        "users",
        "Atribuir e remover o perfil admin.",
        [],
        False,
    ),
    (
        "users.invitations.create",
        "users",
        "Convidar funcionários.",
        ["property", "sector"],
        False,
    ),
    ("users.users.read", "users", "Listar, buscar e consultar usuários.", [], False),
]


class FakeResolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        return Principal(
            permissions=PERMISSIONS.get(access_token, ()), user_id="user-admin"
        )


@dataclass
class SpyInvalidator:
    """Registra as invalidacoes; `failures` faz as proximas chamadas falharem."""

    calls: list[tuple[tuple[str, ...], str | None]] = field(default_factory=list)
    all_calls: list[str | None] = field(default_factory=list)
    failures: int = 0

    def invalidate_all(self, correlation_id: str | None) -> None:
        self.all_calls.append(correlation_id)

    def invalidate_users(
        self, user_ids: Sequence[str], correlation_id: str | None
    ) -> None:
        if self.failures:
            self.failures -= 1
            raise AuthorizationCacheUnavailableError
        if user_ids:
            self.calls.append((tuple(user_ids), correlation_id))


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    audit: InMemoryAuditTrail
    invalidator: SpyInvalidator

    def get(self, path: str, token: str = "pode-tudo"):
        return self.client.get(path, headers={"Authorization": f"Bearer {token}"})

    def put(self, code: str, permissions, token: str = "pode-tudo"):
        return self.client.put(
            f"/api/v1/roles/{code}/permissions",
            json={"permissions": permissions},
            headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"},
        )

    def stored(self, code: str = "recepcao") -> list[tuple[str, str | None]]:
        with self.factory() as session:
            return sorted(
                (
                    (permission_code, scope)
                    for permission_code, scope in session.execute(
                        select(
                            RolePermissionModel.permission_code,
                            RolePermissionModel.scope,
                        ).where(RolePermissionModel.role_code == code)
                    )
                ),
                key=lambda row: (row[0], row[1] or ""),
            )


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
            [
                RoleModel(code="admin", name="Administrador", protected=True),
                RoleModel(code="recepcao", name="Recepção", protected=False),
                RoleModel(code="cozinha", name="Cozinha", protected=False),
                RoleModel(
                    code="gerente-de-hotel", name="Gerente de hotel", protected=False
                ),
                UserModel(id="user-1", email="user-1@exemplo.com", status="active"),
                UserModel(id="user-2", email="user-2@exemplo.com", status="invited"),
                UserModel(id="user-3", email="user-3@exemplo.com", status="active"),
            ]
        )
        session.add_all(
            PermissionModel(
                code=code,
                service=service,
                description=description,
                allowed_scopes=scopes,
                discontinued=discontinued,
            )
            for code, service, description, scopes, discontinued in CATALOG
        )
        session.flush()
        session.add_all(
            [
                RolePermissionModel(
                    role_code="recepcao", permission_code="users.users.read"
                ),
                RolePermissionModel(
                    role_code="gerente-de-hotel",
                    permission_code="users.invitations.create",
                    scope="property",
                ),
                RolePermissionModel(
                    role_code="gerente-de-hotel", permission_code="users.users.read"
                ),
                UserRoleModel(user_id="user-1", role_code="recepcao"),
                UserRoleModel(user_id="user-2", role_code="recepcao"),
                UserRoleModel(user_id="user-3", role_code="cozinha"),
                UserRoleModel(user_id="user-3", role_code="admin"),
                # `cozinha` fica vinculada a um cargo e atribuida a um usuario (ROLE_IN_USE).
                JobTitleRoleModel(job_title_id="jt-cozinha", role_code="cozinha"),
            ]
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


# listRoles


def test_lista_os_perfis_por_nome_com_o_admin_protegido(api: Api) -> None:
    response = api.get("/api/v1/roles")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "items": [
                {
                    "code": "admin",
                    "name": "Administrador",
                    "protected": True,
                    "permissions": [],
                },
                {
                    "code": "cozinha",
                    "name": "Cozinha",
                    "protected": False,
                    "permissions": [],
                },
                {
                    "code": "gerente-de-hotel",
                    "name": "Gerente de hotel",
                    "protected": False,
                    "permissions": [
                        {"code": "users.invitations.create", "scope": "property"},
                        {"code": "users.users.read"},
                    ],
                },
                {
                    "code": "recepcao",
                    "name": "Recepção",
                    "protected": False,
                    "permissions": [{"code": "users.users.read"}],
                },
            ],
            "pagination": {"page": 1, "pageSize": 20, "totalItems": 4, "totalPages": 1},
        },
    }


def test_paginacao_segue_page_e_page_size(api: Api) -> None:
    response = api.get("/api/v1/roles?page=2&pageSize=3")

    data = response.json()["data"]
    assert [item["code"] for item in data["items"]] == ["recepcao"]
    assert data["pagination"] == {
        "page": 2,
        "pageSize": 3,
        "totalItems": 4,
        "totalPages": 2,
    }


def test_pagina_alem_da_ultima_devolve_a_ultima(api: Api) -> None:
    data = api.get("/api/v1/roles?page=9&pageSize=3").json()["data"]

    assert [item["code"] for item in data["items"]] == ["recepcao"]
    assert data["pagination"]["page"] == 2


@pytest.mark.parametrize(
    ("query", "field"),
    [("pageSize=101", "pageSize"), ("page=0", "page"), ("extra=1", "extra")],
)
def test_parametro_invalido_retorna_400(api: Api, query: str, field: str) -> None:
    response = api.get(f"/api/v1/roles?{query}")

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"] == {"field": field}


@pytest.mark.parametrize("token", ["sem-nada", "le-com-escopo"])
def test_sem_users_roles_read_retorna_403(api: Api, token: str) -> None:
    response = api.get("/api/v1/roles", token=token)

    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"
    assert _error(response)["details"] == {"requiredPermission": "users.roles.read"}


def test_sem_bearer_retorna_401(api: Api) -> None:
    response = api.client.get("/api/v1/roles")

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"


# getRole


def test_consulta_o_perfil_com_as_permissoes(api: Api) -> None:
    response = api.get("/api/v1/roles/gerente-de-hotel")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "code": "gerente-de-hotel",
            "name": "Gerente de hotel",
            "protected": False,
            "permissions": [
                {"code": "users.invitations.create", "scope": "property"},
                {"code": "users.users.read"},
            ],
        },
    }


def test_admin_sai_com_permissions_vazio_e_protected(api: Api) -> None:
    data = api.get("/api/v1/roles/admin").json()["data"]

    assert data == {
        "code": "admin",
        "name": "Administrador",
        "protected": True,
        "permissions": [],
    }


def test_perfil_inexistente_retorna_404_role_not_found(api: Api) -> None:
    response = api.get("/api/v1/roles/inexistente")

    assert response.status_code == 404
    assert _error(response)["code"] == "ROLE_NOT_FOUND"
    assert _error(response)["message"] == "Perfil não encontrado."


def test_get_role_sem_permissao_retorna_403(api: Api) -> None:
    response = api.get("/api/v1/roles/recepcao", token="sem-nada")

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.roles.read"}


# listPermissions


def test_lista_so_as_permissoes_ativas_por_codigo(api: Api) -> None:
    response = api.get("/api/v1/permissions")

    assert response.status_code == 200
    items = response.json()["data"]["items"]
    assert [item["code"] for item in items] == [
        "auth.audit.read",
        "structures.jobTitles.read",
        "structures.properties.read",
        "users.adminRole.assign",
        "users.invitations.create",
        "users.users.read",
    ]
    assert items[4] == {
        "code": "users.invitations.create",
        "service": "users",
        "description": "Convidar funcionários.",
        "allowedScopes": ["property", "sector"],
        "status": "active",
    }


def test_include_discontinued_inclui_as_descontinuadas(api: Api) -> None:
    items = api.get("/api/v1/permissions?includeDiscontinued=true").json()["data"][
        "items"
    ]

    legacy = [item for item in items if item["code"] == "structures.sectors.legacy"]
    assert legacy == [
        {
            "code": "structures.sectors.legacy",
            "service": "structures",
            "description": "Permissao antiga.",
            "allowedScopes": [],
            "status": "discontinued",
        }
    ]
    assert len(items) == len(CATALOG)


def test_filtro_service_devolve_so_as_do_servico(api: Api) -> None:
    items = api.get("/api/v1/permissions?service=structures").json()["data"]["items"]

    assert [item["code"] for item in items] == [
        "structures.jobTitles.read",
        "structures.properties.read",
    ]


@pytest.mark.parametrize(
    ("query", "field"),
    [
        ("includeDiscontinued=1", "includeDiscontinued"),
        ("service=Users", "service"),
        ("service=users&service=auth", "service"),
        ("outro=1", "outro"),
    ],
)
def test_parametro_invalido_do_catalogo_retorna_400(
    api: Api, query: str, field: str
) -> None:
    response = api.get(f"/api/v1/permissions?{query}")

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": field}


def test_list_permissions_sem_permissao_retorna_403(api: Api) -> None:
    response = api.get("/api/v1/permissions", token="sem-nada")

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.roles.read"}


# replaceRolePermissions


def test_substitui_as_permissoes_e_devolve_o_perfil(api: Api) -> None:
    response = api.put(
        "recepcao",
        [
            {"code": "users.invitations.create", "scope": "sector"},
            {"code": "structures.jobTitles.read"},
        ],
    )

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "code": "recepcao",
            "name": "Recepção",
            "protected": False,
            "permissions": [
                {"code": "structures.jobTitles.read"},
                {"code": "users.invitations.create", "scope": "sector"},
            ],
        },
    }
    assert api.stored() == [
        ("structures.jobTitles.read", None),
        ("users.invitations.create", "sector"),
    ]
    assert api.get("/api/v1/roles/recepcao").json()["data"] == response.json()["data"]


def test_invalida_o_cache_so_dos_usuarios_com_o_perfil(api: Api) -> None:
    api.put("recepcao", [{"code": "auth.audit.read"}])

    # Antes do commit e, de novo, depois dele; nunca `all`.
    assert api.invalidator.calls == [(("user-1", "user-2"), "corr-1")] * 2
    assert api.invalidator.all_calls == []


def test_perfil_sem_usuarios_nao_chama_a_auth_api(api: Api) -> None:
    response = api.put("gerente-de-hotel", [])

    assert response.status_code == 200
    assert response.json()["data"]["permissions"] == []
    assert api.invalidator.calls == []


def test_lista_vazia_remove_todas(api: Api) -> None:
    response = api.put("recepcao", [])

    assert response.status_code == 200
    assert api.stored() == []


def test_gera_auditoria_com_os_campos_do_adr_008(api: Api) -> None:
    api.put("recepcao", [{"code": "users.invitations.create", "scope": "property"}])

    [event] = api.audit.events
    assert event.user_id == "user-admin"
    assert event.action is AuditAction.ROLE_PERMISSIONS_REPLACED
    assert (event.resource_type, event.resource_id) == ("role", "recepcao")
    assert event.success is True
    assert event.correlation_id == "corr-1"
    assert event.metadata == {
        "permissions": [{"code": "users.invitations.create", "scope": "property"}],
        "invalidatedUsersCount": 2,
    }


@pytest.mark.parametrize(
    ("permissions", "field"),
    [
        ([{"code": "users.nada.existe"}], "users.nada.existe"),
        ([{"code": "structures.sectors.legacy"}], "structures.sectors.legacy"),
        (
            [
                {"code": "users.users.read"},
                {"code": "users.users.read", "scope": "property"},
            ],
            "users.users.read",
        ),
        ([{"code": "users.users.read", "scope": "property"}], "users.users.read"),
        (
            [{"code": "users.invitations.create", "scope": "team"}],
            "users.invitations.create",
        ),
        ([{"code": "users.adminRole.assign"}], "users.adminRole.assign"),
    ],
    ids=[
        "fora-do-catalogo",
        "descontinuada",
        "repetida",
        "escopo-nao-aceito",
        "outro-escopo",
        "admin-only",
    ],
)
def test_lista_invalida_retorna_400_com_o_codigo_e_nada_muda(
    api: Api, permissions: list[dict], field: str
) -> None:
    response = api.put("recepcao", [{"code": "auth.audit.read"}, *permissions])

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"] == {"field": field}
    assert api.stored() == [("users.users.read", None)]
    assert api.invalidator.calls == []
    assert api.audit.events == []


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"permissions": [{"code": "Fora.Do.Padrao"}]}, "code"),
        ({"permissions": [{"code": "users.users.read", "scope": "planeta"}]}, "scope"),
        ({"permissions": [{"code": "users.users.read", "scope": None}]}, "scope"),
        ({"permissions": [{"code": "users.users.read", "extra": 1}]}, "extra"),
        ({}, "permissions"),
        ({"permissions": [], "extra": 1}, "extra"),
    ],
)
def test_corpo_fora_do_schema_retorna_400(api: Api, body: dict, field: str) -> None:
    response = api.client.put(
        "/api/v1/roles/recepcao/permissions",
        json=body,
        headers={"Authorization": "Bearer pode-tudo"},
    )

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": field}
    assert api.stored() == [("users.users.read", None)]


def test_admin_retorna_409_role_is_protected(api: Api) -> None:
    response = api.put("admin", [{"code": "users.users.read"}])

    assert response.status_code == 409
    assert _error(response)["code"] == "ROLE_IS_PROTECTED"
    assert (
        _error(response)["message"]
        == "O perfil de administrador não pode ser alterado desta forma."
    )
    assert api.stored("admin") == []
    assert api.invalidator.calls == []


def test_perfil_inexistente_retorna_404(api: Api) -> None:
    response = api.put("inexistente", [])

    assert response.status_code == 404
    assert _error(response)["code"] == "ROLE_NOT_FOUND"


def test_auth_api_indisponivel_retorna_503_e_nada_muda(api: Api) -> None:
    api.invalidator.failures = 1

    response = api.put("recepcao", [{"code": "auth.audit.read"}])

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    assert api.stored() == [("users.users.read", None)]
    assert api.audit.events == []


def test_falha_da_segunda_invalidacao_nao_desfaz_a_mudanca(api: Api) -> None:
    calls = api.invalidator.calls
    original = api.invalidator.invalidate_users

    def fail_after_commit(user_ids, correlation_id):
        if calls:
            raise AuthorizationCacheUnavailableError
        original(user_ids, correlation_id)

    api.invalidator.invalidate_users = fail_after_commit  # type: ignore[method-assign]

    response = api.put("recepcao", [{"code": "auth.audit.read"}])

    assert response.status_code == 200
    assert api.stored() == [("auth.audit.read", None)]


def test_replace_sem_users_roles_update_retorna_403(api: Api) -> None:
    response = api.put("recepcao", [], token="so-le")

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.roles.update"}
    assert api.stored() == [("users.users.read", None)]


# createRole


def _post(api: Api, body: dict, token: str = "cria"):
    return api.client.post(
        "/api/v1/roles",
        json=body,
        headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"},
    )


def _put_role(api: Api, code: str, body: dict, token: str = "pode-tudo"):
    return api.client.put(
        f"/api/v1/roles/{code}",
        json=body,
        headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"},
    )


def _delete(api: Api, code: str, token: str = "exclui"):
    return api.client.delete(
        f"/api/v1/roles/{code}",
        headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"},
    )


def test_cria_perfil_sem_permissoes_e_devolve_201(api: Api) -> None:
    response = _post(
        api, {"code": "auditoria", "name": "Auditoria", "description": "Acesso de leitura."}
    )

    assert response.status_code == 201
    assert response.json() == {
        "success": True,
        "data": {
            "code": "auditoria",
            "name": "Auditoria",
            "description": "Acesso de leitura.",
            "protected": False,
            "permissions": [],
        },
    }
    assert api.get("/api/v1/roles/auditoria").json()["data"] == response.json()["data"]


def test_cria_sem_descricao_omite_o_campo(api: Api) -> None:
    data = _post(api, {"code": "auditoria", "name": "Auditoria"}).json()["data"]

    assert "description" not in data
    assert data == {
        "code": "auditoria",
        "name": "Auditoria",
        "protected": False,
        "permissions": [],
    }


def test_cria_gera_auditoria(api: Api) -> None:
    _post(api, {"code": "auditoria", "name": "Auditoria"})

    [event] = api.audit.events
    assert event.action is AuditAction.ROLE_CREATED
    assert (event.resource_type, event.resource_id) == ("role", "auditoria")
    assert event.user_id == "user-admin"
    assert event.correlation_id == "corr-1"


def test_codigo_repetido_retorna_409_role_already_exists(api: Api) -> None:
    response = _post(api, {"code": "recepcao", "name": "Outro"})

    assert response.status_code == 409
    assert _error(response)["code"] == "ROLE_ALREADY_EXISTS"
    assert api.audit.events == []


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"name": "Auditoria"}, "code"),
        ({"code": "auditoria"}, "name"),
        ({"code": "Auditoria", "name": "X"}, "code"),
        ({"code": "a", "name": "X"}, "code"),
        ({"code": "auditoria", "name": "  "}, "name"),
        ({"code": "auditoria", "name": "X", "protected": True}, "protected"),
    ],
)
def test_create_corpo_fora_do_schema_retorna_400(api: Api, body: dict, field: str) -> None:
    response = _post(api, body)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": field}


@pytest.mark.parametrize("token", ["sem-nada", "so-le", "cria-com-escopo"])
def test_create_sem_permissao_retorna_403(api: Api, token: str) -> None:
    response = _post(api, {"code": "auditoria", "name": "Auditoria"}, token=token)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.roles.create"}
    assert api.get("/api/v1/roles/auditoria").status_code == 404


# updateRole


def test_edita_nome_e_descricao_sem_mudar_o_codigo(api: Api) -> None:
    response = _put_role(
        api, "recepcao", {"name": "Recepção Geral", "description": "Equipe da recepção."}
    )

    assert response.status_code == 200
    assert response.json()["data"] == {
        "code": "recepcao",
        "name": "Recepção Geral",
        "description": "Equipe da recepção.",
        "protected": False,
        # As permissoes do perfil nao mudam na edicao de nome e descricao.
        "permissions": [{"code": "users.users.read"}],
    }
    assert api.get("/api/v1/roles/recepcao").json()["data"] == response.json()["data"]


def test_edita_o_admin(api: Api) -> None:
    data = _put_role(
        api, "admin", {"name": "Administrador", "description": "Acesso total."}
    ).json()["data"]

    assert data == {
        "code": "admin",
        "name": "Administrador",
        "description": "Acesso total.",
        "protected": True,
        "permissions": [],
    }


def test_edita_sem_descricao_remove_a_anterior(api: Api) -> None:
    _put_role(api, "recepcao", {"name": "Recepção", "description": "Antiga."})
    data = _put_role(api, "recepcao", {"name": "Recepção"}).json()["data"]

    assert "description" not in data


def test_update_gera_auditoria(api: Api) -> None:
    _put_role(api, "recepcao", {"name": "Recepção Geral"})

    [event] = api.audit.events
    assert event.action is AuditAction.ROLE_UPDATED
    assert (event.resource_type, event.resource_id) == ("role", "recepcao")


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"description": "Sem nome."}, "name"),
        ({"name": "  "}, "name"),
        ({"name": "Recepção", "code": "outro"}, "code"),
        ({"name": "Recepção", "extra": 1}, "extra"),
    ],
)
def test_update_corpo_fora_do_schema_retorna_400(api: Api, body: dict, field: str) -> None:
    response = _put_role(api, "recepcao", body)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": field}


def test_update_perfil_inexistente_retorna_404(api: Api) -> None:
    response = _put_role(api, "inexistente", {"name": "X"})

    assert response.status_code == 404
    assert _error(response)["code"] == "ROLE_NOT_FOUND"


def test_update_sem_permissao_retorna_403(api: Api) -> None:
    response = _put_role(api, "recepcao", {"name": "X"}, token="so-le")

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.roles.update"}


# deleteRole


def test_exclui_perfil_sem_uso_retorna_204(api: Api) -> None:
    response = _delete(api, "gerente-de-hotel")

    assert response.status_code == 204
    assert response.content == b""
    assert api.get("/api/v1/roles/gerente-de-hotel").status_code == 404
    assert api.stored("gerente-de-hotel") == []


def test_exclui_gera_auditoria(api: Api) -> None:
    _delete(api, "gerente-de-hotel")

    [event] = api.audit.events
    assert event.action is AuditAction.ROLE_DELETED
    assert (event.resource_type, event.resource_id) == ("role", "gerente-de-hotel")


def test_exclui_perfil_em_uso_retorna_409_com_as_contagens(api: Api) -> None:
    response = _delete(api, "cozinha")

    assert response.status_code == 409
    assert _error(response)["code"] == "ROLE_IN_USE"
    assert _error(response)["details"] == {"jobTitlesCount": 1, "usersCount": 1}
    # Nada muda: o perfil continua existindo.
    assert api.get("/api/v1/roles/cozinha").status_code == 200
    assert api.audit.events == []


def test_exclui_perfil_so_com_usuarios_conta_zero_cargos(api: Api) -> None:
    response = _delete(api, "recepcao")

    assert response.status_code == 409
    assert _error(response)["details"] == {"jobTitlesCount": 0, "usersCount": 2}


def test_exclui_admin_retorna_409_role_is_protected(api: Api) -> None:
    response = _delete(api, "admin")

    assert response.status_code == 409
    assert _error(response)["code"] == "ROLE_IS_PROTECTED"
    assert _error(response)["message"] == "O perfil admin não pode ser excluído."


def test_exclui_perfil_inexistente_retorna_404(api: Api) -> None:
    response = _delete(api, "inexistente")

    assert response.status_code == 404
    assert _error(response)["code"] == "ROLE_NOT_FOUND"


@pytest.mark.parametrize("token", ["sem-nada", "so-le"])
def test_delete_sem_permissao_retorna_403(api: Api, token: str) -> None:
    response = _delete(api, "gerente-de-hotel", token=token)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.roles.delete"}
    assert api.get("/api/v1/roles/gerente-de-hotel").status_code == 200


# SPEC-020 (FR-007 e FR-008): com os escopos do catalogo registrado pelo users-api.


@pytest.mark.parametrize("scope", ["property", "sector"])
def test_concede_users_users_read_com_os_escopos_do_catalogo_registrado(
    api: Api, scope: str
) -> None:
    declared = {
        permission.code: [item.value for item in permission.allowed_scopes]
        for permission in USERS_PERMISSION_CATALOG
    }
    with api.factory.begin() as session:
        session.get(PermissionModel, "users.users.read").allowed_scopes = declared[
            "users.users.read"
        ]

    response = api.put("recepcao", [{"code": "users.users.read", "scope": scope}])

    assert response.status_code == 200
    assert api.stored() == [("users.users.read", scope)]


def test_escopo_que_a_permissao_nao_aceita_e_recusado(api: Api) -> None:
    # `structures.jobTitles.read` nao aceita escopo (Matriz de permissoes; FR-008).
    response = api.put("recepcao", [{"code": "structures.jobTitles.read", "scope": "property"}])

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"]["field"] == "structures.jobTitles.read"
