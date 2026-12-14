"""Respostas de autenticacao e autorizacao e catalogo de codigos (TASK-AUTH-028, ADR-019).

A Auth API responde por `httpx.MockTransport`, atras do resolver real do servico: o que se
prova e o que o org-api faz com cada resposta. Quem decide se o token expirou ou se a sessao
foi encerrada e a Auth API, que responde 401 nos dois casos (provado no contrato da auth-api).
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
from property_contract_support import ContractContext, contract_context, property_body
from users_api_official_link_stub import OfficialLinkStub

import org_api
from org_api.api.dependencies import (
    get_audit_trail,
    get_official_link_reader,
    get_org_settings,
    get_permission_resolver,
)
from org_api.api.errors import AUTH_ACCESS_TOKEN_FAILED_MESSAGE, FORBIDDEN_MESSAGE
from org_api.domain.audit import AuditAction, AuditCategory
from org_api.domain.permissions import PROPERTIES_CREATE, PROPERTIES_READ
from org_api.infrastructure.clients.auth_api_permission_resolver import (
    AuthApiPermissionResolver,
)
from org_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from org_api.main import app

PATH = "/api/v1/properties"
USER_ID = "user-admin"

# Catalogo vigente: ADR-019 (revisao de 2026-10-15), ADR-026 e o contrato de Estrutura
# Organizacional, com as convencoes dos contratos OpenAPI (decisao de Joao Emanuel
# Danielski, 2026-10-23).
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
        # Estrutura Organizacional (ADR-019)
        "PROPERTY_NOT_FOUND",
        "PROPERTY_ALREADY_EXISTS",
        "PROPERTY_ALREADY_INACTIVE",
        "PROPERTY_HAS_LINKED_USERS",
        "SECTOR_ALREADY_EXISTS",
        "SECTOR_HAS_LINKED_USERS",
        "SECTOR_NOT_FOUND",
        "SECTOR_ALREADY_INACTIVE",
        "JOB_TITLE_NOT_FOUND",
        "JOB_TITLE_ALREADY_EXISTS",
        "JOB_TITLE_ALREADY_ACTIVE",
        "JOB_TITLE_ALREADY_INACTIVE",
        "JOB_TITLE_HAS_LINKED_USERS",
        "JOB_TITLE_IN_USE",
        # Reativacao de setor e de propriedade: contrato de Estrutura Organizacional,
        # TASK-DOC-047 (docs-sura#175) e TASK-ORG-023 (docs-sura#185).
        "PROPERTY_NOT_INACTIVE",
        "SECTOR_ALREADY_ACTIVE",
        # Arvore de cargos: contrato de Estrutura Organizacional e ADR-030 (TASK-ORG-057).
        "JOB_TITLE_HIERARCHY_CYCLE",
        # Consulta de empresa por CNPJ: contrato de Estrutura Organizacional e ADR-033
        # (TASK-ORG-054). A entrada no catalogo do ADR-019 e pendencia do contrato.
        "COMPANY_NOT_FOUND",
        # Operacoes internas de transferencia e inativacao (SPEC-013, ADR-040).
        # `USER_IS_LAST_PROPERTY_MANAGER` esta na classe Usuarios do ADR-019; os outros
        # dois vem dos contratos de Estrutura Organizacional e de Usuarios.
        "USER_IS_LAST_PROPERTY_MANAGER",
        "USER_IS_PRIMARY_PROPERTY_MANAGER",
        "OPERATION_ID_CONFLICT",
        # Consulta de endereco por CEP: contrato de Estrutura Organizacional e ADR-027
        # (SPEC-005). A entrada no catalogo do ADR-019 e pendencia do contrato.
        "ADDRESS_NOT_FOUND",
        # Gravacao que falha depois do cancelamento dos convites: contrato de Estrutura
        # Organizacional (SPEC-010, D1). A entrada no catalogo do ADR-019 e pendencia.
        "INTERNAL_ERROR",
    }
)

DISCONTINUED_CODES = ("AUTH_CONFIRM_ACTIVITY_FAILED", "AUTH_PERMISSION_RESOLUTION_UNAVAILABLE")
ERROR_CODE_PATTERN = re.compile(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*")


def _access_token(claims: dict) -> str:
    """JWT sem assinatura valida: so a Auth API o valida, e aqui ela e simulada."""

    def encode(part: dict) -> str:
        return base64.urlsafe_b64encode(json.dumps(part).encode()).rstrip(b"=").decode()

    return f"{encode({'alg': 'HS256', 'typ': 'JWT'})}.{encode(claims)}.assinatura"


TOKEN = _access_token({"sub": USER_ID})


@dataclass
class FakeAuthApi:
    """`getCurrentUserPermissions`: o que a Auth API responderia a cada chamada."""

    status_code: int = 200
    error_code: str = "AUTH_ACCESS_TOKEN_FAILED"
    permissions: list[dict] = field(
        default_factory=lambda: [{"code": PROPERTIES_READ}, {"code": PROPERTIES_CREATE}]
    )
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
class Api:
    context: ContractContext
    auth: FakeAuthApi

    def get(self, headers: dict[str, str] | None = None):
        return self.context.raw_client.get(PATH, headers=_bearer() if headers is None else headers)

    def post(self, headers: dict[str, str] | None = None):
        return self.context.raw_client.post(
            PATH, json=property_body(), headers=_bearer() if headers is None else headers
        )


def _bearer(token: str = TOKEN) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def api() -> Iterator[Api]:
    auth = FakeAuthApi()
    resolver = AuthApiPermissionResolver(
        httpx.Client(base_url="http://auth/api/v1/", transport=httpx.MockTransport(auth.handle)),
        CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=0,
    )
    for context in contract_context():
        app.dependency_overrides[get_permission_resolver] = lambda: resolver
        # Vinculo de quem chama, para o escopo `property` (SPEC-020): stub sem rede.
        app.dependency_overrides[get_official_link_reader] = lambda: OfficialLinkStub()
        yield Api(context, auth)


def _assert_access_token_failed(response) -> None:
    assert response.status_code == 401
    assert response.json() == {
        "success": False,
        "error": {
            "code": "AUTH_ACCESS_TOKEN_FAILED",
            "message": AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
            "details": {},
        },
    }


def _assert_forbidden(response, required_permission: str) -> None:
    assert response.status_code == 403
    assert response.json() == {
        "success": False,
        "error": {
            "code": "FORBIDDEN",
            "message": FORBIDDEN_MESSAGE,
            "details": {"requiredPermission": required_permission},
        },
    }


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Basic dXNlcjpzZW5oYQ=="}, {"Authorization": "Bearer "}],
    ids=["sem-header", "outro-esquema", "bearer-vazio"],
)
@pytest.mark.parametrize("method", ["get", "post"])
def test_SemCredencialRetorna401SemConsultarAAuthApi(api: Api, method: str, headers: dict) -> None:
    # Criterio 1.
    _assert_access_token_failed(getattr(api, method)(headers))
    assert api.auth.calls == 0


@pytest.mark.parametrize("method", ["get", "post"])
def test_TokenExpiradoOuSessaoEncerradaNaAuthApiRetorna401ENao403(api: Api, method: str) -> None:
    # Criterios 2 e 3: a Auth API recusa a credencial com 401.
    api.auth.status_code = 401

    _assert_access_token_failed(getattr(api, method)())
    assert api.context.repository.list_selectable() == ()


@pytest.mark.parametrize(
    ("method", "granted", "required"),
    [("get", PROPERTIES_CREATE, PROPERTIES_READ), ("post", PROPERTIES_READ, PROPERTIES_CREATE)],
)
def test_TokenValidoSemAPermissaoRetorna403Forbidden(
    api: Api, method: str, granted: str, required: str
) -> None:
    # Criterios 4 e 5.
    api.auth.permissions = [{"code": granted}]

    _assert_forbidden(getattr(api, method)(), required)


def test_PermissaoSoComEscopoESemVinculoRecusa(api: Api) -> None:
    # Com escopo e sem vinculo oficial, 403 (ADR-007; SPEC-020, FR-011). O alcance com
    # vinculo esta em `test_properties_scope_contract.py`.
    api.auth.permissions = [{"code": PROPERTIES_READ, "scope": "property"}]

    _assert_forbidden(api.get(), PROPERTIES_READ)


@pytest.mark.parametrize("env", ["production", "development", "test", "local"])
def test_403TrazAPermissaoExigidaEmTodoAmbiente(api: Api, monkeypatch, env: str) -> None:
    # Criterio 5: o corpo do 403 nao varia com o ambiente.
    monkeypatch.setenv("SURA_ENV", env)
    # Fora de local e test, o org-api nao sobe sem o segredo do token de servico (SPEC-010).
    monkeypatch.setenv("SERVICE_CLIENT_SECRET", "segredo-de-teste")
    get_org_settings.cache_clear()
    api.auth.permissions = []

    try:
        assert get_org_settings().sura_env == env
        _assert_forbidden(api.get(), PROPERTIES_READ)
    finally:
        monkeypatch.undo()
        get_org_settings.cache_clear()


def test_PermissaoApresentadaPeloClienteNaoDecideOAcesso(api: Api) -> None:
    # Criterio 6: a Auth API e consultada a cada operacao; o que o cliente traz nao conta.
    assert api.get().status_code == 200

    api.auth.permissions = []
    stale = json.dumps({"success": True, "data": {"permissions": [{"code": PROPERTIES_READ}]}})
    response = api.get(_bearer() | {"X-Permissions": PROPERTIES_READ, "X-User-Permissions": stale})

    _assert_forbidden(response, PROPERTIES_READ)
    assert api.auth.calls == 2


def test_TokenComClaimDePermissaoNaoDecideOAcesso(api: Api) -> None:
    # Criterio 6: so a resolucao da Auth API conta, nunca uma claim do token.
    api.auth.permissions = []
    forged = _access_token({"sub": USER_ID, "permissions": [PROPERTIES_READ]})

    _assert_forbidden(api.get(_bearer(forged)), PROPERTIES_READ)


def _security_events(api: Api) -> list:
    return [
        event
        for event in api.context.audit.list_events()
        if event.category == AuditCategory.SECURITY
    ]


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

    _assert_access_token_failed(api.post())

    [event] = _security_events(api)
    assert event.action == AuditAction.ACCESS_TOKEN_VALIDATION_FAILED
    assert event.metadata == {"method": "POST"}
    assert TOKEN not in repr(event)


def test_403GeraEventoDeFaltaDePermissaoComUsuarioEPermissao(api: Api) -> None:
    # Criterio 9.
    api.auth.permissions = [{"code": PROPERTIES_READ}]

    _assert_forbidden(api.post(), PROPERTIES_CREATE)

    [event] = _security_events(api)
    assert event.action == AuditAction.ACCESS_FORBIDDEN
    assert event.success is False
    assert event.user_id == USER_ID
    assert event.resource_id == PATH
    assert event.metadata == {"method": "POST", "requiredPermission": PROPERTIES_CREATE}
    assert TOKEN not in repr(event)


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

    _assert_forbidden(api.get(), PROPERTIES_READ)


def _emitted_error_codes() -> dict[str, str]:
    """Todo codigo de erro do servico: constantes `*_CODE` e o `code` dos erros de dominio."""

    codes: dict[str, str] = {}
    for module_info in pkgutil.walk_packages(org_api.__path__, f"{org_api.__name__}."):
        # O seed local so grava dados de exemplo, como a UF em `LOCAL_STATE_CODE`.
        if module_info.name.endswith(".seed_local"):
            continue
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

    return {code: origin for code, origin in codes.items() if ERROR_CODE_PATTERN.fullmatch(code)}


def test_TodoCodigoEmitidoConstaDoCatalogo() -> None:
    # Criterio 8.
    codes = _emitted_error_codes()

    assert "FORBIDDEN" in codes and "PROPERTY_NOT_FOUND" in codes
    assert {code: origin for code, origin in codes.items() if code not in ERROR_CODE_CATALOG} == {}


def test_RespostasDeErroUsamAsConstantesDeCodigo() -> None:
    # Criterio 8: um `code=` com literal escaparia da lista acima.
    package_dir = Path(org_api.__file__).parent
    literal_codes = [
        f"{path.relative_to(package_dir)}:{number}"
        for path in package_dir.rglob("*.py")
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if 'code="' in line or "code='" in line
    ]

    assert literal_codes == []


def test_NenhumaRespostaEmiteCodigoDescontinuado() -> None:
    # Criterio 7.
    package_dir = Path(org_api.__file__).parent
    sources = {
        path.relative_to(package_dir).as_posix(): path.read_text(encoding="utf-8")
        for path in package_dir.rglob("*.py")
    }
    codes = _emitted_error_codes()

    for code in DISCONTINUED_CODES:
        assert code not in codes
        assert [name for name, source in sources.items() if code in source] == []
