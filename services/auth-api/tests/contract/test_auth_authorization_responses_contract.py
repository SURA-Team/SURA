"""Respostas de autenticacao das rotas protegidas e catalogo de codigos (TASK-AUTH-028).

ADR-019: 401 `AUTH_ACCESS_TOKEN_FAILED` para credencial ausente, invalida ou expirada e
para sessao encerrada, nunca 403. A auth-api nao tem rota que exija permissao: o unico 403
dela e o da sessao restrita, excecao do ADR-026.
"""

from __future__ import annotations

import importlib
import pkgutil
import re
from datetime import timedelta
from pathlib import Path

import pytest

import auth_api
from auth_api.api.dependencies import (
    get_auth_service,
    get_authorization_service,
    get_password_change_service,
)
from auth_api.application.ports.authorization import UserNotAuthorizableError
from auth_api.domain.audit import AuditEventType
from auth_api.domain.session import SessionStatus
from auth_api.main import app

ME_PATH = "/api/v1/auth/me"
PERMISSIONS_PATH = "/api/v1/auth/me/permissions"
LOGOUT_PATH = "/api/v1/auth/logout"
CHANGE_PATH = "/api/v1/auth/password/change"

# Toda rota protegida da auth-api, com o metodo e o corpo valido de cada uma.
PROTECTED_ROUTES = [
    pytest.param("GET", ME_PATH, None, id="getCurrentUser"),
    pytest.param("GET", PERMISSIONS_PATH, None, id="getCurrentUserPermissions"),
    pytest.param("POST", LOGOUT_PATH, None, id="logout"),
    pytest.param(
        "POST",
        CHANGE_PATH,
        {"currentPassword": "Atual#2026", "newPassword": "NovaSenha#2026"},
        id="changePassword",
    ),
]

# Catalogo vigente: ADR-019, com a revisao de 2026-10-15, mais os codigos do primeiro
# acesso do ADR-026 e os das operacoes internas declarados no contrato de Autenticacao e
# Acessos (decisao de Joao Emanuel Danielski, 2026-10-23).
ERROR_CODE_CATALOG = frozenset(
    {
        # Transversais
        "VALIDATION_ERROR",
        "FORBIDDEN",
        "PRECONDITION_FAILED",
        "PRECONDITION_REQUIRED",
        "SERVICE_UNAVAILABLE",
        # Autenticacao
        "AUTH_LOGIN_FAILED",
        "AUTH_ACCESS_TOKEN_FAILED",
        "AUTH_REFRESH_FAILED",
        "AUTH_LOGOUT_FAILED",
        # Recusa da emissao do token de servico (ADR-019, revisao de 2026-11-27; SPEC-004)
        "AUTH_SERVICE_TOKEN_FAILED",
        # Primeiro acesso (ADR-026)
        "AUTH_TEMPORARY_PASSWORD_EXPIRED",
        "AUTH_PASSWORD_CHANGE_REQUIRED",
        # Limite de requisicoes
        "AUTH_RATE_LIMIT_EXCEEDED",
        "AUTH_RATE_LIMIT_UNAVAILABLE",
        # Recuperacao de senha
        "PASSWORD_CODE_INVALID",
        "PASSWORD_CODE_EXPIRED",
        "PASSWORD_CODE_ALREADY_USED",
        "PASSWORD_CODE_ATTEMPTS_EXCEEDED",
        "PASSWORD_RESET_TOKEN_INVALID",
        "PASSWORD_RESET_TOKEN_EXPIRED",
        "PASSWORD_RESET_TOKEN_ALREADY_USED",
        # Usuarios: operacoes internas de senha temporaria
        "USER_NOT_FOUND",
        "USER_INVALID_STATE",
    }
)

ERROR_CODE_FORMAT = re.compile(r"[A-Z][A-Z0-9_]*")
DISCONTINUED_CODES = ("AUTH_CONFIRM_ACTIVITY_FAILED", "AUTH_PERMISSION_RESOLUTION_UNAVAILABLE")


class UnreachableService:
    """Servico que a rota so alcancaria depois da autenticacao."""

    def __getattr__(self, name: str):
        raise AssertionError(f"A rota passou da autenticacao e chamou {name}.")


class NotAuthorizableService:
    """Resolucao de permissoes de um usuario que nao existe mais ou nao tem acesso."""

    def resolve(self, user_id: str, **kwargs) -> None:
        raise UserNotAuthorizableError


@pytest.fixture
def routes_behind_authentication(auth_http_context):
    app.dependency_overrides[get_authorization_service] = UnreachableService
    app.dependency_overrides[get_password_change_service] = UnreachableService

    return auth_http_context


def _call(context, method: str, path: str, body: dict | None, headers: dict[str, str]):
    return context.Client.request(method, path, json=body, headers=headers)


def _bearer(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def _assert_access_token_failed(response) -> None:
    assert response.status_code == 401
    assert response.json() == {
        "success": False,
        "error": {
            "code": "AUTH_ACCESS_TOKEN_FAILED",
            "message": "Nao foi possivel autenticar com o token informado.",
            "details": {},
        },
    }


def _session_id(context, access_token: str) -> str:
    payload = context.TokenService.validate_access_token(
        access_token, current_time=context.Clock.CurrentTime
    )

    assert payload is not None

    return payload["sessionId"]


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Basic dXNlcjpzZW5oYQ=="}, {"Authorization": "Bearer "}],
    ids=["sem-header", "outro-esquema", "bearer-vazio"],
)
@pytest.mark.parametrize(("method", "path", "body"), PROTECTED_ROUTES)
def test_SemCredencialRetorna401AccessTokenFailed(
    routes_behind_authentication, method: str, path: str, body: dict | None, headers: dict
) -> None:
    # Criterio 1.
    _assert_access_token_failed(_call(routes_behind_authentication, method, path, body, headers))


@pytest.mark.parametrize(("method", "path", "body"), PROTECTED_ROUTES)
def test_TokenExpiradoRetorna401ENao403(
    routes_behind_authentication, method: str, path: str, body: dict | None
) -> None:
    # Criterio 2: o access token vale 900 s.
    context = routes_behind_authentication
    access_token = context.login()["accessToken"]
    context.Clock.CurrentTime += timedelta(seconds=901)

    _assert_access_token_failed(_call(context, method, path, body, _bearer(access_token)))


@pytest.mark.parametrize(
    "status",
    [SessionStatus.LOGGED_OUT, SessionStatus.REVOKED, SessionStatus.COMPROMISED],
)
@pytest.mark.parametrize(("method", "path", "body"), PROTECTED_ROUTES)
def test_SessaoEncerradaRetorna401(
    routes_behind_authentication,
    method: str,
    path: str,
    body: dict | None,
    status: SessionStatus,
) -> None:
    # Criterio 3: o access token continua valido; quem recusa e a sessao.
    context = routes_behind_authentication
    access_token = context.login()["accessToken"]
    session = context.SessionRepository.get_by_id(_session_id(context, access_token))
    now = context.Clock.CurrentTime

    if status == SessionStatus.LOGGED_OUT:
        session.mark_logged_out(at=now, reason="teste")
    elif status == SessionStatus.REVOKED:
        session.revoke(at=now, reason="teste")
    else:
        session.mark_compromised(at=now, reason="teste")
    context.SessionRepository.save(session)

    _assert_access_token_failed(_call(context, method, path, body, _bearer(access_token)))


@pytest.mark.parametrize(("method", "path", "body"), PROTECTED_ROUTES)
def test_SessaoExpiradaPorInatividadeRetorna401(
    routes_behind_authentication, method: str, path: str, body: dict | None
) -> None:
    # Criterio 3: 1800 s sem atividade, com um access token recem-emitido para a sessao.
    context = routes_behind_authentication
    session_id = _session_id(context, context.login()["accessToken"])
    context.Clock.CurrentTime += timedelta(seconds=1800)
    fresh_access_token = context.TokenService.generate_access_token(
        context.User, session_id=session_id, issued_at=context.Clock.CurrentTime
    )

    _assert_access_token_failed(_call(context, method, path, body, _bearer(fresh_access_token)))
    assert context.SessionRepository.get_by_id(session_id).status == SessionStatus.EXPIRED


def _authentication_failures(context) -> list:
    return [
        event
        for event in context.AuditRepository.list_events()
        if event.event_type == AuditEventType.ACCESS_TOKEN_VALIDATION_FAILED
    ]


@pytest.mark.parametrize(("method", "path", "body"), PROTECTED_ROUTES)
def test_401SemCredencialGeraEventoDeFalhaDeAutenticacao(
    routes_behind_authentication, method: str, path: str, body: dict | None
) -> None:
    # Criterio 9.
    context = routes_behind_authentication

    _assert_access_token_failed(_call(context, method, path, body, {}))

    [event] = _authentication_failures(context)
    assert event.reason == "missing_access_token"
    assert event.success is False
    assert event.metadata == {"path": path}
    assert event.user_id is None
    assert event.session_id is None


@pytest.mark.parametrize(("method", "path", "body"), PROTECTED_ROUTES)
def test_401ComTokenExpiradoGeraEventoSemOToken(
    routes_behind_authentication, method: str, path: str, body: dict | None
) -> None:
    # Criterio 9.
    context = routes_behind_authentication
    access_token = context.login()["accessToken"]
    context.Clock.CurrentTime += timedelta(seconds=901)

    _assert_access_token_failed(_call(context, method, path, body, _bearer(access_token)))

    [event] = _authentication_failures(context)
    assert event.reason == "invalid_access_token"
    assert event.metadata == {"path": path}
    assert access_token not in repr(event)


def test_401DeUsuarioSemAcessoNoMeGeraEventoComUsuarioESessao(
    routes_behind_authentication, monkeypatch
) -> None:
    # Criterio 9: o token e valido, mas o usuario deixou de ter situacao que permita sessao.
    context = routes_behind_authentication
    access_token = context.login()["accessToken"]
    auth_service = app.dependency_overrides[get_auth_service]()
    monkeypatch.setattr(auth_service, "get_current_user", lambda *args, **kwargs: None)

    _assert_access_token_failed(context.Client.get(ME_PATH, headers=_bearer(access_token)))

    [event] = _authentication_failures(context)
    assert event.reason == "user_not_eligible"
    assert event.user_id == context.User.user_id
    assert event.session_id == _session_id(context, access_token)


def test_401DeUsuarioSemAcessoNasPermissoesGeraEvento(routes_behind_authentication) -> None:
    # Criterio 9.
    context = routes_behind_authentication
    access_token = context.login()["accessToken"]
    app.dependency_overrides[get_authorization_service] = NotAuthorizableService

    _assert_access_token_failed(context.Client.get(PERMISSIONS_PATH, headers=_bearer(access_token)))

    [event] = _authentication_failures(context)
    assert event.reason == "user_not_eligible"
    assert event.metadata == {"path": PERMISSIONS_PATH}
    assert event.user_id == context.User.user_id


def test_RequisicaoAutenticadaNaoGeraEventoDeFalha(routes_behind_authentication) -> None:
    context = routes_behind_authentication
    access_token = context.login()["accessToken"]

    assert context.Client.get(ME_PATH, headers=_bearer(access_token)).status_code == 200
    assert _authentication_failures(context) == []


def _emitted_error_codes() -> dict[str, str]:
    """Todo codigo de erro declarado nos modulos da auth-api, pela convencao `*_CODE`.

    So valores no formato de codigo: textos de e-mail tambem usam o sufixo `_CODE`.
    """

    codes: dict[str, str] = {}
    for module_info in pkgutil.walk_packages(auth_api.__path__, f"{auth_api.__name__}."):
        module = importlib.import_module(module_info.name)
        for name, value in vars(module).items():
            if name.endswith("_CODE") and isinstance(value, str) and ERROR_CODE_FORMAT.fullmatch(value):
                codes[value] = f"{module_info.name}.{name}"

    return codes


def test_TodoCodigoEmitidoConstaDoCatalogo() -> None:
    # Criterio 8.
    codes = _emitted_error_codes()

    assert codes, "Nenhum codigo encontrado: a convencao `*_CODE` mudou?"
    assert {code: origin for code, origin in codes.items() if code not in ERROR_CODE_CATALOG} == {}


def test_RespostasDeErroUsamAsConstantesDeCodigo() -> None:
    # Criterio 8: um `code=` com literal escaparia da lista acima.
    package_dir = Path(auth_api.__file__).parent
    literal_codes = [
        f"{path.relative_to(package_dir)}:{number}"
        for path in package_dir.rglob("*.py")
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if 'code="' in line or "code='" in line
    ]

    assert literal_codes == []


def test_NenhumaRespostaEmiteCodigoDescontinuado() -> None:
    # Criterio 7: nem como constante, nem como texto em qualquer modulo do servico.
    package_dir = Path(auth_api.__file__).parent
    sources = {
        path.relative_to(package_dir).as_posix(): path.read_text(encoding="utf-8")
        for path in package_dir.rglob("*.py")
    }

    for code in DISCONTINUED_CODES:
        assert code not in _emitted_error_codes()
        assert [name for name, source in sources.items() if code in source] == []
