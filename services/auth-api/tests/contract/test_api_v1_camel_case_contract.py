"""Criterios de aceite da TASK-AUTH-023: rotas sob /api/v1 e contratos em camelCase.

Fontes: ADR-010 (camelCase), ADR-012 (/api/v1) e o contrato OpenAPI de Autenticacao e
Acessos do docs-sura (`docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml`,
aprovado em 2026-10-15).
"""

from __future__ import annotations

import re
from typing import Any

import pytest

from auth_api.main import API_V1_PREFIX, app

_CAMEL_CASE_KEY = re.compile(r"^[a-z][a-zA-Z0-9]*$")
_PATH_PARAM = re.compile(r"\{[^}]+\}")
REVOKE_PATH = "/api/v1/auth/users/{userId}/sessions/revoke"


def _api_routes() -> list[tuple[str, str]]:
    # Le as rotas pelo schema OpenAPI: a partir do FastAPI 0.14x, routers incluidos
    # aparecem em app.routes como _IncludedRouter, e nao como APIRoute.
    return [
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        for method in operations
    ]


def _keys(value: Any, prefix: str = "") -> set[str]:
    """Caminhos de todas as chaves de um corpo JSON, como `data.user.id`."""

    if isinstance(value, list):
        return {key for item in value for key in _keys(item, prefix)}

    if not isinstance(value, dict):
        return set()

    paths: set[str] = set()
    for key, item in value.items():
        path = f"{prefix}{key}"
        paths.add(path)
        paths |= _keys(item, f"{path}.")

    return paths


def _leaf_names(value: Any) -> set[str]:
    return {path.rsplit(".", 1)[-1] for path in _keys(value)}


def _bearer(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def _public_flow_bodies(auth_http_context) -> dict[str, dict[str, Any]]:
    """Executa os fluxos publicos e devolve o corpo de cada resposta, inclusive de erro."""

    client = auth_http_context.Client
    bodies: dict[str, dict[str, Any]] = {}

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": auth_http_context.User.email,
            "password": "senha-segura",
            "deviceIdentifier": "dispositivo-teste",
        },
    )
    bodies["login"] = login.json()
    tokens = bodies["login"]["data"]

    refresh = client.post("/api/v1/auth/refresh", json={"refreshToken": tokens["refreshToken"]})
    bodies["refresh"] = refresh.json()
    access_token = bodies["refresh"]["data"]["accessToken"]

    bodies["me"] = client.get("/api/v1/auth/me", headers=_bearer(access_token)).json()
    bodies["logout"] = client.post("/api/v1/auth/logout", headers=_bearer(access_token)).json()

    bodies["forgotPassword"] = client.post(
        "/api/v1/auth/password/forgot",
        json={"email": auth_http_context.User.email},
    ).json()
    bodies["verifyPasswordCode"] = client.post(
        "/api/v1/auth/password/verify-code",
        json={
            "email": auth_http_context.User.email,
            "code": auth_http_context.PasswordResetEmailSender.Emails[-1].Code,
        },
    ).json()
    raw_token = bodies["verifyPasswordCode"]["data"]["resetToken"]
    bodies["resetPassword"] = client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": raw_token, "newPassword": "NovaSenha@123"},
    ).json()
    bodies["revokeUserSessions"] = client.post(
        REVOKE_PATH.format(userId=auth_http_context.User.user_id),
        headers={"Idempotency-Key": "inativacao-001"},
    ).json()
    bodies["health"] = client.get("/api/v1/health").json()

    # Respostas de erro e de validacao tambem fazem parte do contrato publico.
    bodies["loginFailed"] = client.post(
        "/api/v1/auth/login",
        json={"email": "nao-existe@example.com", "password": "x", "deviceIdentifier": "d"},
    ).json()
    bodies["refreshFailed"] = client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": "token-invalido"},
    ).json()
    bodies["meWithoutToken"] = client.get("/api/v1/auth/me").json()
    bodies["resetFailed"] = client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": "token-inexistente", "newPassword": "NovaSenha@123"},
    ).json()
    bodies["verifyPasswordCodeFailed"] = client.post(
        "/api/v1/auth/password/verify-code",
        json={"email": "nao-existe@example.com", "code": "123456"},
    ).json()
    bodies["validationError"] = client.post("/api/v1/auth/login", json={}).json()

    return bodies


# Criterio 1 ---------------------------------------------------------------------------


def test_toda_rota_do_auth_api_esta_sob_api_v1() -> None:
    rotas = _api_routes()

    assert len(rotas) >= 10
    for _, path in rotas:
        assert path.startswith(f"{API_V1_PREFIX}/"), path


def test_documentacao_da_api_tambem_esta_sob_api_v1(auth_http_context) -> None:
    client = auth_http_context.Client

    for caminho in ("/openapi.json", "/docs", "/redoc"):
        assert client.get(caminho).status_code == 404, caminho
        assert client.get(f"{API_V1_PREFIX}{caminho}").status_code == 200, caminho


@pytest.mark.parametrize(("method", "path"), _api_routes())
def test_a_mesma_rota_sem_prefixo_retorna_404(auth_http_context, method: str, path: str) -> None:
    caminho_sem_prefixo = _PATH_PARAM.sub("user-001", path.removeprefix(API_V1_PREFIX))

    response = auth_http_context.Client.request(
        method,
        caminho_sem_prefixo,
        json={},
        follow_redirects=False,
    )

    assert response.status_code == 404


# Criterio 2 ---------------------------------------------------------------------------


def test_nenhum_corpo_de_resposta_contem_chave_em_pascal_case(auth_http_context) -> None:
    bodies = _public_flow_bodies(auth_http_context)

    for nome, body in bodies.items():
        pascal = {key for key in _leaf_names(body) if key[:1].isupper()}
        assert not pascal, f"{nome}: {sorted(pascal)}"


def test_respostas_de_sucesso_usam_somente_camel_case(auth_http_context) -> None:
    bodies = _public_flow_bodies(auth_http_context)

    for nome in ("login", "refresh", "me", "logout", "forgotPassword", "resetPassword", "health"):
        body = bodies[nome]
        assert body["success"] is True, nome
        fora_do_padrao = {key for key in _leaf_names(body) if not _CAMEL_CASE_KEY.fullmatch(key)}
        assert not fora_do_padrao, f"{nome}: {sorted(fora_do_padrao)}"


# Criterio 3 ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "corpo_pascal_case"),
    [
        (
            "/api/v1/auth/login",
            {"Email": "alice@example.com", "Password": "senha-segura", "DeviceIdentifier": "d"},
        ),
        ("/api/v1/auth/refresh", {"RefreshToken": "qualquer-valor"}),
        ("/api/v1/auth/password/forgot", {"Email": "alice@example.com"}),
        ("/api/v1/auth/password/verify-code", {"Email": "alice@example.com", "Code": "123456"}),
        ("/api/v1/auth/password/reset", {"ResetToken": "token", "NewPassword": "NovaSenha@123"}),
    ],
)
def test_requisicao_com_chaves_em_pascal_case_e_recusada(
    auth_http_context,
    path: str,
    corpo_pascal_case: dict[str, Any],
) -> None:
    response = auth_http_context.Client.post(path, json=corpo_pascal_case)

    # HTTP 400 com VALIDATION_ERROR, pelo handler global da TASK-AUTH-025 (ADR-011).
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    ("path", "corpo"),
    [
        (
            "/api/v1/auth/login",
            {
                "email": "alice@example.com",
                "password": "senha-segura",
                "deviceIdentifier": "dispositivo-teste",
                "Email": "alice@example.com",
            },
        ),
        ("/api/v1/auth/refresh", {"refreshToken": "qualquer-valor", "RefreshToken": "qualquer-valor"}),
        ("/api/v1/auth/password/forgot", {"email": "alice@example.com", "Email": "alice@example.com"}),
        (
            "/api/v1/auth/password/reset",
            {"resetToken": "token", "newPassword": "NovaSenha@123", "NewPassword": "NovaSenha@123"},
        ),
    ],
)
def test_chave_em_pascal_case_junto_da_camel_case_tambem_e_recusada(
    auth_http_context,
    path: str,
    corpo: dict[str, Any],
) -> None:
    response = auth_http_context.Client.post(path, json=corpo)

    assert response.status_code == 400
    assert response.json()["error"]["details"]["field"][:1].isupper()
    # Nada foi processado: nem sessao criada nem e-mail de recuperacao enviado.
    assert auth_http_context.PasswordService.VerificationCalls == 0
    assert auth_http_context.PasswordResetEmailSender.Emails == []


@pytest.mark.parametrize(
    ("path", "corpo", "segredo"),
    [
        (
            "/api/v1/auth/login",
            {
                "email": "alice@example.com",
                "password": "senha-segura",
                "deviceIdentifier": "d",
                "Password": "MinhaSenha#9",
            },
            "MinhaSenha#9",
        ),
        (
            "/api/v1/auth/password/reset",
            {"resetToken": "token", "newPassword": "Nova@123", "NewPassword": "OutraSenha#7"},
            "OutraSenha#7",
        ),
        ("/api/v1/auth/refresh", {"refreshToken": "a", "RefreshToken": "token-secreto"}, "token-secreto"),
    ],
)
def test_recusa_de_chave_em_pascal_case_nao_devolve_o_valor_recebido(
    auth_http_context,
    path: str,
    corpo: dict[str, Any],
    segredo: str,
) -> None:
    response = auth_http_context.Client.post(path, json=corpo)

    assert response.status_code == 400
    assert segredo not in response.text
    # O campo recusado continua identificado, sem o valor.
    assert response.json()["error"]["details"]["field"] in corpo


# Criterio 4 ---------------------------------------------------------------------------


def test_eventos_de_auditoria_emitidos_usam_camel_case(auth_http_context) -> None:
    _public_flow_bodies(auth_http_context)

    eventos = auth_http_context.AuditRepository.list_events()

    assert eventos
    for evento in eventos:
        assert _CAMEL_CASE_KEY.fullmatch(str(evento.event_type.value)), evento.event_type
        fora_do_padrao = {key for key in evento.metadata if not _CAMEL_CASE_KEY.fullmatch(key)}
        assert not fora_do_padrao, f"{evento.event_type.value}: {sorted(fora_do_padrao)}"


# Criterio 7 ---------------------------------------------------------------------------

# Chaves declaradas no contrato OpenAPI vigente para cada resposta exercitada.
_TOKENS = {
    "accessToken",
    "refreshToken",
    "tokenType",
    "expiresIn",
    "refreshExpiresIn",
    "passwordChangeRequired",
    "sessionInactivityTimeout",
    "sessionAbsoluteTimeout",
}
_ERROR = {"success", "error", "error.code", "error.message", "error.details"}
CONTRATO: dict[str, set[str]] = {
    "login": {
        "success",
        "data",
        *(f"data.{key}" for key in _TOKENS),
        "data.user",
        "data.user.id",
        "data.user.email",
        "data.user.roles",
    },
    "refresh": {"success", "data", *(f"data.{key}" for key in _TOKENS)},
    "me": {
        "success",
        "data",
        "data.user",
        "data.user.id",
        "data.user.email",
        "data.user.roles",
        "data.session",
        "data.session.sessionId",
        "data.session.sessionInactivityTimeout",
        "data.session.sessionAbsoluteTimeout",
    },
    "logout": {"success", "data", "data.loggedOut", "data.sessionId"},
    "forgotPassword": {"success", "data", "data.message"},
    "verifyPasswordCode": {"success", "data", "data.resetToken", "data.expiresIn"},
    "resetPassword": {"success", "data", "data.message"},
    "revokeUserSessions": {"success", "data", "data.userId"},
    "health": {"success", "data", "data.service", "data.status"},
    "loginFailed": _ERROR,
    "refreshFailed": _ERROR,
    "meWithoutToken": _ERROR,
    "resetFailed": _ERROR,
    "verifyPasswordCodeFailed": _ERROR,
}

# Campos obrigatorios do contrato que dependem de outras Tasks, e nao do formato. Quando
# forem entregues, este teste falha e a lacuna deve ser removida daqui.
# Vazio desde a TASK-AUTH-036, que entregou `passwordChangeRequired` no login e no refresh.
LACUNAS_FORA_DO_ESCOPO: dict[str, set[str]] = {}


def test_respostas_coincidem_com_o_contrato_openapi(auth_http_context) -> None:
    bodies = _public_flow_bodies(auth_http_context)

    for nome, declaradas in CONTRATO.items():
        implementadas = _keys(bodies[nome])

        nao_declaradas = implementadas - declaradas
        assert not nao_declaradas, f"{nome}: chaves fora do contrato {sorted(nao_declaradas)}"

        ausentes = declaradas - implementadas - {"error.details"}
        assert ausentes == LACUNAS_FORA_DO_ESCOPO.get(nome, set()), f"{nome}: {sorted(ausentes)}"


def test_operacoes_implementadas_estao_nos_caminhos_do_contrato() -> None:
    paths = set(app.openapi()["paths"])

    assert {
        "/api/v1/health",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/me",
        "/api/v1/auth/logout",
        "/api/v1/auth/me/permissions",
        "/api/v1/auth/password/forgot",
        "/api/v1/auth/password/verify-code",
        "/api/v1/auth/password/reset",
        "/api/v1/auth/password/change",
        "/api/v1/auth/authorization-cache/invalidations",
        "/api/v1/auth/users/{userId}/sessions/revoke",
        "/api/v1/auth/users/{userId}/temporary-password",
        "/api/v1/auth/users/{userId}/temporary-password/revoke",
    } <= paths
