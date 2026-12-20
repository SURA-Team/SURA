"""Respostas de autenticacao e autorizacao e catalogo de codigos (TASK-AUTH-028, ADR-019).

A Auth API e Estrutura Organizacional respondem por `httpx.MockTransport`, atras dos
clientes reais do servico: o que se prova e o que o users-api faz com cada resposta. Quem
decide se o token expirou ou se a sessao foi encerrada e a Auth API, que responde 401 nos
dois casos (provado no contrato da auth-api).
"""

from __future__ import annotations

import base64
import importlib
import inspect
import json
import pkgutil
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import users_api
from users_api.api.dependencies import (
    get_audit_trail,
    get_authorization_cache_invalidator,
    get_job_title_directory,
    get_job_title_roles_repository,
    get_permission_resolver,
    get_users_settings,
)
from users_api.domain.audit import AuditAction, AuditCategory
from users_api.domain.permissions import JOB_TITLE_ROLES_UPDATE, ROLES_READ
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    AuthApiPermissionResolver,
)
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.org_api_job_title_directory import (
    OrgApiJobTitleDirectory,
)
from users_api.infrastructure.database import (
    Base,
    JobTitleRoleModel,
    RoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_job_title_roles_repository import (
    PostgresJobTitleRolesRepository,
)
from users_api.main import app

JOB_TITLE_ID = "job-title-receptionist"
PATH = f"/api/v1/job-title-roles/{JOB_TITLE_ID}"
USER_ID = "user-admin"

# Catalogo vigente: ADR-019 (revisao de 2026-10-15), ADR-026 e o contrato de Usuarios, com
# as convencoes dos contratos OpenAPI (decisao de Joao Emanuel Danielski, 2026-10-23).
ERROR_CODE_CATALOG = frozenset(
    {
        # Transversais
        "VALIDATION_ERROR",
        "FORBIDDEN",
        "PRECONDITION_FAILED",
        "PRECONDITION_REQUIRED",
        "SERVICE_UNAVAILABLE",
        # Autenticacao e primeiro acesso (ADR-026)
        "AUTH_ACCESS_TOKEN_FAILED",
        "AUTH_PASSWORD_CHANGE_REQUIRED",
        # Usuarios (ADR-019 e contrato de Usuarios)
        "USER_NOT_FOUND",
        "USER_ALREADY_INACTIVE",
        "USER_IS_LAST_PROPERTY_MANAGER",
        "USER_EMAIL_ALREADY_IN_USE",
        "USER_INVITATION_ALREADY_PENDING",
        "USER_EMAIL_BELONGS_TO_INACTIVE_USER",
        "USER_CPF_ALREADY_IN_USE",
        # Limite de recusas por CPF em uso (ADR-057, plano da SPEC-017, D4)
        "USER_CPF_ATTEMPTS_EXCEEDED",
        "USER_INVALID_STATE",
        "ADDRESS_NOT_FOUND",
        # `transferUser` no contrato de Usuarios (TASK-USER-017)
        "TRANSFER_SAME_DESTINATION",
        # `transferUser` com `expectedLink` no contrato de Usuarios (SPEC-018)
        "USER_LINK_CHANGED",
        # `reactivateUser` no contrato de Usuarios (SPEC-016, ADR-056)
        "IDEMPOTENCY_KEY_REUSED",
        # `transferUser` e `inactivateUser` no contrato de Usuarios (SPEC-013, ADR-040)
        "USER_IS_PRIMARY_PROPERTY_MANAGER",
        # `cancelPendingInvitations` no contrato de Usuarios (SPEC-010)
        "IDEMPOTENCY_KEY_CONFLICT",
        # Perfis e permissoes (contrato de Usuarios e ADR-030)
        "ROLE_NOT_FOUND",
        "ROLE_ALREADY_EXISTS",
        "ROLE_IN_USE",
        "ROLE_IS_PROTECTED",
        "JOB_TITLE_WITHOUT_ROLES",
        "USER_ADMIN_MINIMUM",
        "USER_WITHOUT_ROLES",
        # Estrutura Organizacional: lidos nas respostas dela, nunca devolvidos ao cliente.
        "PROPERTY_NOT_FOUND",
        "SECTOR_NOT_FOUND",
        "JOB_TITLE_NOT_FOUND",
        # `applyUserPropertyManagerChange` (SPEC-013): vira indisponibilidade.
        "OPERATION_ID_CONFLICT",
    }
)

DISCONTINUED_CODES = ("AUTH_CONFIRM_ACTIVITY_FAILED", "AUTH_PERMISSION_RESOLUTION_UNAVAILABLE")
ERROR_CODE_PATTERN = re.compile(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*")


def _access_token(subject: str = USER_ID) -> str:
    """JWT sem assinatura valida: so a Auth API o valida, e aqui ela e simulada."""

    def encode(part: dict) -> str:
        return base64.urlsafe_b64encode(json.dumps(part).encode()).rstrip(b"=").decode()

    return f"{encode({'alg': 'HS256', 'typ': 'JWT'})}.{encode({'sub': subject})}.assinatura"


TOKEN = _access_token()


@dataclass
class FakeAuthApi:
    """`getCurrentUserPermissions`: o que a Auth API responderia a cada chamada."""

    status_code: int = 200
    error_code: str = "AUTH_ACCESS_TOKEN_FAILED"
    permissions: list[dict] = field(default_factory=lambda: [{"code": ROLES_READ}])
    calls: int = 0

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.calls += 1
        if self.status_code != 200:
            return httpx.Response(
                self.status_code,
                json={"success": False, "error": {"code": self.error_code, "message": "x"}},
            )
        return httpx.Response(200, json={"success": True, "data": {"permissions": self.permissions}})


@dataclass
class FakeOrgApi:
    """`getJobTitle` de Estrutura Organizacional."""

    status_code: int = 200
    calls: int = 0

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.calls += 1
        if self.status_code != 200:
            return httpx.Response(self.status_code, json={"success": False, "error": {"code": "X"}})
        return httpx.Response(
            200, json={"success": True, "data": {"id": JOB_TITLE_ID, "status": "active"}}
        )


class NoopInvalidator:
    def invalidate_all(self, correlation_id: str | None) -> None:
        del correlation_id


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    auth: FakeAuthApi
    org: FakeOrgApi
    audit: InMemoryAuditTrail

    def get(self, headers: dict[str, str] | None = None):
        return self.client.get(PATH, headers=_bearer() if headers is None else headers)

    def put(self, headers: dict[str, str] | None = None):
        return self.client.put(
            PATH, json={"roles": ["caixa"]}, headers=_bearer() if headers is None else headers
        )

    def stored(self) -> list[str]:
        with self.factory() as session:
            return sorted(
                session.scalars(
                    select(JobTitleRoleModel.role_code).where(
                        JobTitleRoleModel.job_title_id == JOB_TITLE_ID
                    )
                )
            )


def _bearer(token: str = TOKEN) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _breaker() -> CircuitBreaker:
    return CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30)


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
                RoleModel(code="recepcao", name="Recepção", protected=False),
                RoleModel(code="caixa", name="Caixa", protected=False),
            ]
        )
        session.flush()
        session.add(JobTitleRoleModel(job_title_id=JOB_TITLE_ID, role_code="recepcao"))

    auth = FakeAuthApi()
    org = FakeOrgApi()
    audit = InMemoryAuditTrail()
    resolver = AuthApiPermissionResolver(
        httpx.Client(base_url="http://auth/api/v1/", transport=httpx.MockTransport(auth.handle)),
        _breaker(),
        max_retries=0,
    )
    directory = OrgApiJobTitleDirectory(
        httpx.Client(base_url="http://org/api/v1/", transport=httpx.MockTransport(org.handle)),
        _breaker(),
        max_retries=0,
    )
    app.dependency_overrides[get_permission_resolver] = lambda: resolver
    app.dependency_overrides[get_job_title_directory] = lambda: directory
    app.dependency_overrides[get_job_title_roles_repository] = (
        lambda: PostgresJobTitleRolesRepository(factory)
    )
    app.dependency_overrides[get_audit_trail] = lambda: audit
    app.dependency_overrides[get_authorization_cache_invalidator] = NoopInvalidator

    try:
        yield Api(TestClient(app), factory, auth, org, audit)
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def _assert_access_token_failed(response) -> None:
    assert response.status_code == 401
    assert response.json() == {
        "success": False,
        "error": {
            "code": "AUTH_ACCESS_TOKEN_FAILED",
            "message": "Sessão inválida ou expirada.",
            "details": {},
        },
    }


def _assert_forbidden(response, required_permission: str) -> None:
    assert response.status_code == 403
    assert response.json() == {
        "success": False,
        "error": {
            "code": "FORBIDDEN",
            "message": "Você não tem permissão para realizar esta ação.",
            "details": {"requiredPermission": required_permission},
        },
    }


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Basic dXNlcjpzZW5oYQ=="}, {"Authorization": "Bearer "}],
    ids=["sem-header", "outro-esquema", "bearer-vazio"],
)
@pytest.mark.parametrize("method", ["get", "put"])
def test_SemCredencialRetorna401SemConsultarAAuthApi(api: Api, method: str, headers: dict) -> None:
    # Criterio 1.
    _assert_access_token_failed(getattr(api, method)(headers))
    assert api.auth.calls == 0


@pytest.mark.parametrize("method", ["get", "put"])
def test_TokenExpiradoOuSessaoEncerradaNaAuthApiRetorna401ENao403(api: Api, method: str) -> None:
    # Criterios 2 e 3: a Auth API recusa a credencial com 401.
    api.auth.status_code = 401

    _assert_access_token_failed(getattr(api, method)())
    assert api.stored() == ["recepcao"]


def test_CredencialRecusadaPorEstruturaRetorna401ENao403(api: Api) -> None:
    # Criterio 2: o token expirou entre a consulta a Auth API e a consulta a Estrutura.
    api.auth.permissions = [{"code": JOB_TITLE_ROLES_UPDATE}]
    api.org.status_code = 401

    _assert_access_token_failed(api.put())
    assert api.org.calls == 1
    assert api.stored() == ["recepcao"]


def test_TokenValidoSemAPermissaoRetorna403Forbidden(api: Api) -> None:
    # Criterios 4 e 5.
    api.auth.permissions = []

    _assert_forbidden(api.get(), ROLES_READ)


def test_PermissaoSoComEscopoNaoAutorizaOperacaoIrrestrita(api: Api) -> None:
    # Criterio 4: permissao condicional nao vale como irrestrita (ADR-007).
    api.auth.permissions = [{"code": ROLES_READ, "scope": "property"}]

    _assert_forbidden(api.get(), ROLES_READ)


def test_EstruturaRecusaQuemChamaRetorna403ComAPermissaoDela(api: Api) -> None:
    # Criterios 4 e 5.
    api.auth.permissions = [{"code": JOB_TITLE_ROLES_UPDATE}]
    api.org.status_code = 403

    _assert_forbidden(api.put(), "structures.jobTitles.read")
    assert api.stored() == ["recepcao"]


@pytest.mark.parametrize("env", ["production", "development", "test", "local"])
def test_403TrazAPermissaoExigidaEmTodoAmbiente(api: Api, monkeypatch, env: str) -> None:
    # Criterio 5: o corpo do 403 nao varia com o ambiente.
    monkeypatch.setenv("SURA_ENV", env)
    # Fora de local e test, o users-api nao sobe sem o segredo do token de servico (T086).
    monkeypatch.setenv("SERVICE_CLIENT_SECRET", "segredo-de-teste")
    get_users_settings.cache_clear()
    api.auth.permissions = []

    try:
        assert get_users_settings().sura_env == env
        _assert_forbidden(api.get(), ROLES_READ)
    finally:
        monkeypatch.undo()
        get_users_settings.cache_clear()


def test_PermissaoApresentadaPeloClienteNaoDecideOAcesso(api: Api) -> None:
    # Criterio 6: a Auth API e consultada a cada operacao; o que o cliente traz nao conta.
    granted = api.get()
    assert granted.status_code == 200

    api.auth.permissions = []
    stale_permissions = json.dumps({"success": True, "data": {"permissions": [{"code": ROLES_READ}]}})
    response = api.get(
        _bearer()
        | {
            "X-Permissions": ROLES_READ,
            "X-User-Permissions": stale_permissions,
        }
    )

    _assert_forbidden(response, ROLES_READ)
    assert api.auth.calls == 2


def test_TokenComClaimDePermissaoNaoDecideOAcesso(api: Api) -> None:
    # Criterio 6: so a resolucao da Auth API conta, nunca uma claim do token.
    api.auth.permissions = []
    forged = _access_token().split(".")
    claims = base64.urlsafe_b64encode(
        json.dumps({"sub": USER_ID, "permissions": [ROLES_READ]}).encode()
    ).rstrip(b"=")
    forged[1] = claims.decode()

    _assert_forbidden(api.get(_bearer(".".join(forged))), ROLES_READ)


def _security_events(api: Api) -> list:
    return [event for event in api.audit.events if event.category == AuditCategory.SECURITY]


def test_401SemCredencialGeraEventoDeFalhaDeAutenticacao(api: Api) -> None:
    # Criterio 9.
    _assert_access_token_failed(api.get({"X-Correlation-ID": "corr-401"}))

    [event] = _security_events(api)
    assert event.action == AuditAction.ACCESS_TOKEN_VALIDATION_FAILED
    assert event.success is False
    assert (event.resource_type, event.resource_id) == ("route", PATH)
    assert event.user_id is None
    assert event.correlation_id == "corr-401"
    assert event.metadata == {"method": "GET"}


def test_401DaAuthApiGeraEventoSemOToken(api: Api) -> None:
    # Criterio 9.
    api.auth.status_code = 401

    _assert_access_token_failed(api.put())

    [event] = _security_events(api)
    assert event.action == AuditAction.ACCESS_TOKEN_VALIDATION_FAILED
    assert event.metadata == {"method": "PUT"}
    assert TOKEN not in repr(event)


def test_403GeraEventoDeFaltaDePermissaoComUsuarioEPermissao(api: Api) -> None:
    # Criterio 9.
    api.auth.permissions = []

    _assert_forbidden(api.get(), ROLES_READ)

    [event] = _security_events(api)
    assert event.action == AuditAction.ACCESS_FORBIDDEN
    assert event.success is False
    assert event.user_id == USER_ID
    assert event.resource_id == PATH
    assert event.metadata == {"method": "GET", "requiredPermission": ROLES_READ}
    assert TOKEN not in repr(event)


def test_403DeEstruturaGeraEventoDeFaltaDePermissao(api: Api) -> None:
    # Criterio 9.
    api.auth.permissions = [{"code": JOB_TITLE_ROLES_UPDATE}]
    api.org.status_code = 403

    _assert_forbidden(api.put(), "structures.jobTitles.read")

    [event] = _security_events(api)
    assert event.action == AuditAction.ACCESS_FORBIDDEN
    assert event.metadata["requiredPermission"] == "structures.jobTitles.read"


def test_401DeEstruturaGeraEventoDeFalhaDeAutenticacaoENaoDe403(api: Api) -> None:
    # Criterio 9.
    api.auth.permissions = [{"code": JOB_TITLE_ROLES_UPDATE}]
    api.org.status_code = 401

    _assert_access_token_failed(api.put())

    assert [event.action for event in _security_events(api)] == [
        AuditAction.ACCESS_TOKEN_VALIDATION_FAILED
    ]


def test_SessaoRestritaNaoGeraEventoDeAcessoNegado(api: Api) -> None:
    # Decisao de Joao Emanuel Danielski, 2026-10-23: o 403 do ADR-026 nao e falta de permissao.
    api.auth.status_code = 403
    api.auth.error_code = "AUTH_PASSWORD_CHANGE_REQUIRED"

    response = api.get()

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "AUTH_PASSWORD_CHANGE_REQUIRED"
    assert _security_events(api) == []


def test_OperacaoPermitidaNaoGeraEventoDeAcessoNegado(api: Api) -> None:
    assert api.get().status_code == 200
    assert _security_events(api) == []


def test_FalhaDaTrilhaNaoMudaO403(api: Api) -> None:
    class BrokenTrail:
        def record(self, event) -> None:
            raise RuntimeError("trilha fora")

    app.dependency_overrides[get_audit_trail] = BrokenTrail
    api.auth.permissions = []

    _assert_forbidden(api.get(), ROLES_READ)


def _emitted_error_codes() -> dict[str, str]:
    """Todo codigo de erro do servico: constantes `*_CODE` e o `code` dos erros de dominio."""

    codes: dict[str, str] = {}
    for module_info in pkgutil.walk_packages(users_api.__path__, f"{users_api.__name__}."):
        module = importlib.import_module(module_info.name)
        for name, value in vars(module).items():
            if name.endswith("_CODE") and isinstance(value, str):
                codes[value] = f"{module_info.name}.{name}"
            if (
                inspect.isclass(value)
                and issubclass(value, Exception)
                and value.__module__ == module_info.name
                and isinstance(vars(value).get("code"), str)
            ):
                codes[vars(value)["code"]] = f"{module_info.name}.{name}.code"

    # Codigos de perfil (`admin`) tambem usam `*_CODE`; codigo de erro e so em maiusculas.
    return {code: origin for code, origin in codes.items() if ERROR_CODE_PATTERN.fullmatch(code)}


def test_TodoCodigoEmitidoConstaDoCatalogo() -> None:
    # Criterio 8.
    codes = _emitted_error_codes()

    assert "FORBIDDEN" in codes and "USER_EMAIL_ALREADY_IN_USE" in codes
    assert {code: origin for code, origin in codes.items() if code not in ERROR_CODE_CATALOG} == {}


def test_RespostasDeErroUsamAsConstantesDeCodigo() -> None:
    # Criterio 8: um `code=` com literal escaparia da lista acima.
    package_dir = Path(users_api.__file__).parent
    literal_codes = [
        f"{path.relative_to(package_dir)}:{number}"
        for path in package_dir.rglob("*.py")
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if 'code="' in line or "code='" in line
    ]

    assert literal_codes == []


def test_NenhumaRespostaEmiteCodigoDescontinuado() -> None:
    # Criterio 7.
    package_dir = Path(users_api.__file__).parent
    sources = {
        path.relative_to(package_dir).as_posix(): path.read_text(encoding="utf-8")
        for path in package_dir.rglob("*.py")
    }
    codes = _emitted_error_codes()

    for code in DISCONTINUED_CODES:
        assert code not in codes
        assert [name for name, source in sources.items() if code in source] == []
