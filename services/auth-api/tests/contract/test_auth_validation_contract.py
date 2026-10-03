"""Regressoes do handler global e dos corpos estritos antecipados da TASK-AUTH-025."""

from __future__ import annotations

import json

import pytest

from auth_api.application.auth_service import AuthService

_BODY_ROUTES = (
    "/auth/login",
    "/auth/password/forgot",
    "/auth/password/reset",
    "/auth/refresh",
    "/auth/session/confirm-activity",
)
_SECRET = "SegredoQueNaoPodeVazar@123"


@pytest.fixture
def validation_context(auth_http_context, monkeypatch):
    def nao_deve_processar(*_args, **_kwargs):
        pytest.fail("Requisicao invalida chegou ao servico de autenticacao")

    for method in (
        "login",
        "request_password_reset",
        "confirm_password_reset",
        "refresh",
        "confirm_activity_with_refresh_token",
    ):
        monkeypatch.setattr(AuthService, method, nao_deve_processar)

    return auth_http_context


def _assert_safe_validation(response, context, caplog) -> dict:
    assert response.status_code == 400
    assert response.headers["content-type"] == "application/json"
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "input" not in body["error"]
    assert _SECRET not in response.text
    assert _SECRET not in caplog.text
    assert context.AuditRepository.list_events() == []
    assert context.PasswordResetEmailSender.Emails == []
    return body


@pytest.mark.parametrize("path", _BODY_ROUTES)
def test_toda_rota_com_corpo_rejeita_campos_ausentes(
    validation_context, caplog, path: str
) -> None:
    response = validation_context.Client.post(path, json={})

    body = _assert_safe_validation(response, validation_context, caplog)
    assert "obrigatorio" in body["error"]["message"]
    assert body["error"]["details"]["field"] in {
        "email",
        "refreshToken",
        "Email",
        "ResetToken",
        "RefreshToken",
    }


@pytest.mark.parametrize("path", _BODY_ROUTES)
@pytest.mark.parametrize("content", [json.dumps([_SECRET]), '{"segredo": "' + _SECRET])
def test_toda_rota_com_corpo_rejeita_estrutura_e_json_invalidos(
    validation_context, caplog, path: str, content: str
) -> None:
    response = validation_context.Client.post(
        path, content=content, headers={"Content-Type": "application/json"}
    )

    _assert_safe_validation(response, validation_context, caplog)


@pytest.mark.parametrize(
    ("path", "payload", "field"),
    [
        ("/auth/refresh", {"refreshToken": {"segredo": _SECRET}}, "refreshToken"),
        (
            "/auth/session/confirm-activity",
            {"RefreshToken": {"segredo": _SECRET}},
            "RefreshToken",
        ),
        ("/auth/password/forgot", {"Email": _SECRET}, "Email"),
    ],
)
def test_campos_invalidos_identificados_sem_ecoar_entrada(
    validation_context, caplog, path: str, payload: dict, field: str
) -> None:
    response = validation_context.Client.post(path, json=payload)

    body = _assert_safe_validation(response, validation_context, caplog)
    assert body["error"]["details"] == {"field": field}


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        (
            "/auth/login",
            {
                "email": "alice@example.com",
                "password": "Senha@123",
                "deviceIdentifier": "dispositivo-teste",
            },
        ),
        ("/auth/password/reset", {"ResetToken": "token", "NewPassword": "Senha@123"}),
        ("/auth/refresh", {"refreshToken": "token", "password": _SECRET}),
        ("/auth/session/confirm-activity", {"RefreshToken": "token", "Password": _SECRET}),
        ("/auth/password/forgot", {"Email": "alice@example.com", "ResetToken": _SECRET}),
    ],
)
def test_campos_extras_sao_recusados_sem_processar_nem_expor_nome_arbitrario(
    validation_context, caplog, path: str, payload: dict
) -> None:
    response = validation_context.Client.post(path, json={**payload, _SECRET: _SECRET})

    body = _assert_safe_validation(response, validation_context, caplog)
    assert "desconhecido" in body["error"]["message"]


def test_matriz_de_validacao_cobre_todas_as_rotas_com_corpo(auth_http_context) -> None:
    paths = auth_http_context.Client.app.openapi()["paths"]
    body_routes = {
        path
        for path, operations in paths.items()
        if any("requestBody" in operation for operation in operations.values())
    }

    assert body_routes == set(_BODY_ROUTES)
