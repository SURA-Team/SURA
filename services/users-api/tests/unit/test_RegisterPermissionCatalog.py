"""Catalogo de permissoes de Usuarios e o comando que o registra (TASK-USER-014)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api.application.authorization_queries import AuthorizationQueries
from users_api.application.errors import (
    AuthorizationCacheUnavailableError,
    InvalidFieldError,
)
from users_api.application.permission_catalog_service import PermissionCatalogService
from users_api.application.role_service import RoleService
from users_api.domain.audit import AuditAction
from users_api.domain.authorization import Grant, PermissionScope
from users_api.domain.permissions import (
    CATALOG_SERVICE,
    PERMISSION_CATALOG,
    ROLES_UPDATE,
    USERS_REACTIVATE,
    GrantedPermission,
    Principal,
)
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
from users_api.register_permission_catalog import LOGGER_NAME, main
from users_api.settings import UsersSettings

LOCAL = UsersSettings(sura_env="local")

# As 13 permissoes da TASK-USER-014 e a da reativacao (SPEC-016, ADR-056).
CONTRACT_CODES = {
    "users.users.read",
    "users.users.inactivate",
    "users.users.reactivate",
    "users.users.transfer",
    "users.invitations.create",
    "users.personalData.read",
    "users.links.read",
    "users.roles.read",
    "users.roles.create",
    "users.roles.update",
    "users.roles.delete",
    "users.jobTitleRoles.update",
    "users.userRoles.update",
    "users.adminRole.assign",
}
# SPEC-020, modelo de dados (FR-007).
SCOPED = {
    "users.users.read": {"property", "sector"},
    "users.invitations.create": {"property", "sector"},
    "users.users.transfer": {"property", "sector"},
    "users.links.read": {"property"},
}


@dataclass
class FakeInvalidator:
    available: bool = True
    calls: list[str | None] = field(default_factory=list)

    def invalidate_all(self, correlation_id: str | None) -> None:
        self.calls.append(correlation_id)
        if not self.available:
            raise AuthorizationCacheUnavailableError


@dataclass
class Harness:
    factory: sessionmaker[Session]
    invalidator: FakeInvalidator
    audit: InMemoryAuditTrail

    def run(self) -> int:
        return main(
            LOCAL,
            service_factory=lambda settings: PermissionCatalogService(
                PostgresAuthorizationRepository(self.factory), self.invalidator, self.audit
            ),
        )

    def permissions(self) -> dict[str, tuple[set[str], bool]]:
        with self.factory() as session:
            return {
                model.code: (set(model.allowed_scopes), model.discontinued)
                for model in session.scalars(
                    select(PermissionModel).where(PermissionModel.service == CATALOG_SERVICE)
                )
            }


@pytest.fixture
def harness() -> Harness:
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
        session.add(UserModel(id="dev-user-local", email="admin@sura.local", status="active"))
        session.add(UserRoleModel(user_id="dev-user-local", role_code="admin"))

    return Harness(factory, FakeInvalidator(), InMemoryAuditTrail())


def _log_records(caplog: pytest.LogCaptureFixture) -> list[dict]:
    return [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.name == LOGGER_NAME
    ]


# Catalogo declarado


def test_CatalogoTemAsQuatorzePermissoesDoContrato() -> None:
    codes = [permission.code for permission in PERMISSION_CATALOG]

    assert len(codes) == len(set(codes)) == 14
    assert set(codes) == CONTRACT_CODES
    assert all(code.split(".", 1)[0] == CATALOG_SERVICE for code in codes)


def test_EscoposAceitosSeguemAsDecisoes() -> None:
    for permission in PERMISSION_CATALOG:
        scopes = {scope.value for scope in permission.allowed_scopes}
        assert scopes == SCOPED.get(permission.code, set()), permission.code


def test_DescricaoDosDadosPessoaisSegueAMatrizDePermissoes() -> None:
    # ADR-055; Matriz de Permissoes de Usuarios, secao 2.
    [description] = [
        permission.description
        for permission in PERMISSION_CATALOG
        if permission.code == "users.personalData.read"
    ]

    assert description == (
        "Ver CPF, e-mail, telefone, endereço e documentos de outros usuários, e buscar "
        "usuários pelo e-mail."
    )


def test_ReativacaoSegueAMatrizDePermissoesSemEscopo() -> None:
    """Cenarios 2.3 e 2.5 da SPEC-016: a permissao nao aceita escopo (ADR-056, item 6)."""

    [permission] = [p for p in PERMISSION_CATALOG if p.code == USERS_REACTIVATE]

    assert permission.code == "users.users.reactivate"
    assert permission.description == (
        "Reativar o usuário inativo com um novo vínculo oficial, para qualquer cargo, em "
        "qualquer propriedade e setor."
    )
    assert permission.allowed_scopes == ()


def test_TodaPermissaoTemDescricao() -> None:
    assert all(permission.description.strip() for permission in PERMISSION_CATALOG)
    assert all(
        isinstance(scope, PermissionScope)
        for permission in PERMISSION_CATALOG
        for scope in permission.allowed_scopes
    )


# Comando de registro


def test_RegistraOCatalogoComOsEscoposAceitos(harness: Harness) -> None:
    assert harness.run() == 0

    permissions = harness.permissions()
    assert set(permissions) == CONTRACT_CODES
    # Gravado no banco como declarado (SPEC-020, FR-007).
    for code, scopes in SCOPED.items():
        assert permissions[code] == (scopes, False), code
    assert permissions["users.adminRole.assign"] == (set(), False)
    assert harness.invalidator.calls == []


def test_RepetirNaoMudaNadaENaoInvalida(harness: Harness) -> None:
    assert harness.run() == 0
    before = harness.permissions()
    harness.audit.events.clear()

    assert harness.run() == 0

    assert harness.permissions() == before
    assert harness.invalidator.calls == []
    [event] = harness.audit.events
    assert event.metadata == {"included": [], "discontinued": []}


def test_RegistroGeraEventoDeAuditoriaComAsIncluidas(harness: Harness) -> None:
    assert harness.run() == 0

    [event] = harness.audit.events
    assert event.action is AuditAction.PERMISSION_CATALOG_REGISTERED
    assert event.resource_id == CATALOG_SERVICE
    assert set(event.metadata["included"]) == CONTRACT_CODES
    assert event.metadata["discontinued"] == []


def test_AdminRecebeAsPermissoesDeUsuariosSemEscopo(harness: Harness) -> None:
    assert harness.run() == 0

    authorization = AuthorizationQueries(
        PostgresUserRepository(harness.factory), PostgresAuthorizationRepository(harness.factory)
    ).get("dev-user-local")

    assert authorization.roles == ("admin",)
    assert set(authorization.permissions) == {Grant(code) for code in CONTRACT_CODES}


@pytest.mark.parametrize("scope", list(PermissionScope))
def test_ConcederAReativacaoComEscopoERecusado(harness: Harness, scope: PermissionScope) -> None:
    """Cenario 2.3 da SPEC-016: como nas demais permissoes sem escopo."""

    assert harness.run() == 0
    with harness.factory.begin() as session:
        session.add(RoleModel(code="rh", name="RH", protected=False))
    roles = RoleService(
        PostgresAuthorizationRepository(harness.factory), harness.invalidator, harness.audit
    )
    principal = Principal((GrantedPermission(ROLES_UPDATE),), user_id="admin")

    with pytest.raises(InvalidFieldError) as error:
        roles.replace_permissions(principal, "rh", [Grant(USERS_REACTIVATE, scope)], None)
    assert error.value.field == USERS_REACTIVATE


def test_PermissaoAusenteEDescontinuadaComInvalidacao(harness: Harness) -> None:
    with harness.factory.begin() as session:
        session.add(
            PermissionModel(
                code="users.legacy.read",
                service=CATALOG_SERVICE,
                description="Permissao antiga.",
                allowed_scopes=[],
                discontinued=False,
            )
        )
        session.add(RoleModel(code="rh", name="RH", protected=False))
        session.add(RolePermissionModel(role_code="rh", permission_code="users.legacy.read"))

    assert harness.run() == 0

    assert harness.permissions()["users.legacy.read"] == (set(), True)
    assert len(harness.invalidator.calls) == 2
    with harness.factory() as session:
        assert session.scalars(select(RolePermissionModel)).all() == []


def test_AuthApiForaNaDescontinuacaoTerminaComErroENadaMuda(
    harness: Harness, caplog: pytest.LogCaptureFixture
) -> None:
    with harness.factory.begin() as session:
        session.add(
            PermissionModel(
                code="users.legacy.read",
                service=CATALOG_SERVICE,
                description="Permissao antiga.",
                allowed_scopes=[],
                discontinued=False,
            )
        )
    harness.invalidator.available = False

    assert harness.run() == 1

    assert harness.permissions() == {"users.legacy.read": (set(), False)}
    assert harness.audit.events == []
    [record] = _log_records(caplog)
    assert record["level"] == "ERROR"
    assert record["reason"] == "AuthorizationCacheUnavailableError"


def test_FalhaDoBancoTerminaComErroNoLog(caplog: pytest.LogCaptureFixture) -> None:
    settings = UsersSettings(
        sura_env="local",
        database_url="sqlite+pysqlite:///diretorio-que-nao-existe/banco.db",
    )

    assert main(settings) == 1

    [record] = _log_records(caplog)
    assert record["level"] == "ERROR"
    assert record["service"] == "users-api"
    assert record["eventType"] == "permission_catalog_registration"
    assert record["catalogService"] == "users"
    assert record["reason"] == "OperationalError"
    assert "diretorio-que-nao-existe" not in json.dumps(record)


def test_SucessoVaiParaOLogEmJson(harness: Harness, caplog: pytest.LogCaptureFixture) -> None:
    assert harness.run() == 0

    [record] = _log_records(caplog)
    assert record["level"] == "INFO"
    assert record["registered"] == 14
    assert record["discontinued"] == []
    assert record["permissionsCount"] == 14
