"""Contrato de `registerPushDevice` e `removePushDevice` (SPEC-040, T038; D2 e D9).

204 sem corpo; 400 `VALIDATION_ERROR` com `details.field`, sem ecoar o valor; e as
recusas de identidade de toda operacao publica: 401 sem token ou com token recusado, 403
`AUTH_PASSWORD_CHANGE_REQUIRED` e 503 com a Auth API fora.
"""

from __future__ import annotations

from typing import Any

import pytest
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from stubs import user_token

pytestmark = requires_postgres

REGISTER = "/api/v1/notifications/push-device"
REMOVE = "/api/v1/notifications/push-device/remove"
VALID = {"deviceIdentifier": "aparelho-1", "platform": "android", "pushToken": "token-opaco"}


def _register(app: NotificationsTestApp, body: Any, headers: Any = None) -> Any:
    return app.client.put(REGISTER, json=body, headers=headers or user_token("user-1"))


def _remove(app: NotificationsTestApp, body: Any, headers: Any = None) -> Any:
    return app.client.post(REMOVE, json=body, headers=headers or user_token("user-1"))


def _assert_validation(response: Any, field: str | None, secret: str | None = None) -> None:
    assert response.status_code == 400, response.text
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["message"] == "Um ou mais campos são inválidos."
    assert error.get("details", {}).get("field") == field
    if secret is not None:
        assert secret not in response.text


def test_registro_responde_204_sem_corpo(notifications_app: NotificationsTestApp) -> None:
    response = _register(notifications_app, VALID)

    assert response.status_code == 204
    assert response.content == b""


def test_remocao_responde_204_mesmo_sem_registro(notifications_app: NotificationsTestApp) -> None:
    response = _remove(notifications_app, {"deviceIdentifier": "aparelho-inexistente"})

    assert response.status_code == 204
    assert response.content == b""


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({k: v for k, v in VALID.items() if k != "deviceIdentifier"}, "deviceIdentifier"),
        ({**VALID, "deviceIdentifier": ""}, "deviceIdentifier"),
        ({**VALID, "deviceIdentifier": "d" * 257}, "deviceIdentifier"),
        ({**VALID, "platform": "web"}, "platform"),
        ({k: v for k, v in VALID.items() if k != "pushToken"}, "pushToken"),
        ({**VALID, "pushToken": "t" * 4097}, "pushToken"),
        ({**VALID, "pushToken": None}, "pushToken"),
        ({**VALID, "extra": "x"}, "extra"),
    ],
    ids=[
        "sem-aparelho",
        "aparelho-vazio",
        "aparelho-longo",
        "plataforma-desconhecida",
        "sem-token",
        "token-longo",
        "token-nulo",
        "campo-desconhecido",
    ],
)
def test_registro_invalido_e_400_com_o_campo(
    notifications_app: NotificationsTestApp, body: dict[str, Any], field: str
) -> None:
    _assert_validation(_register(notifications_app, body), field)


def test_400_nao_ecoa_o_valor_recebido(notifications_app: NotificationsTestApp) -> None:
    secret = "token-secreto-" + "x" * 4090
    response = _register(notifications_app, {**VALID, "pushToken": secret})

    _assert_validation(response, "pushToken", secret)


def test_parametro_de_consulta_e_recusado(notifications_app: NotificationsTestApp) -> None:
    response = notifications_app.client.put(
        f"{REGISTER}?debug=1", json=VALID, headers=user_token("user-1")
    )

    _assert_validation(response, "debug")


@pytest.mark.parametrize(
    "body",
    [{}, {"deviceIdentifier": ""}, {"deviceIdentifier": "a", "pushToken": "t"}],
    ids=["vazio", "aparelho-vazio", "campo-desconhecido"],
)
def test_remocao_invalida_e_400(notifications_app: NotificationsTestApp, body: Any) -> None:
    response = _remove(notifications_app, body)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("call", [_register, _remove], ids=["registro", "remocao"])
@pytest.mark.parametrize(
    ("token", "status", "code"),
    [
        (None, 401, "AUTH_ACCESS_TOKEN_FAILED"),
        ("recusado", 401, "AUTH_ACCESS_TOKEN_FAILED"),
        ("senha-temporaria", 403, "AUTH_PASSWORD_CHANGE_REQUIRED"),
    ],
    ids=["sem-token", "token-recusado", "senha-temporaria"],
)
def test_identidade_recusada(
    notifications_app: NotificationsTestApp, call: Any, token: str | None, status: int, code: str
) -> None:
    headers = {"X-Teste": "sem-token"} if token is None else user_token(token)

    response = call(notifications_app, VALID, headers)

    assert response.status_code == status
    assert response.json()["error"]["code"] == code


@pytest.mark.parametrize("call", [_register, _remove], ids=["registro", "remocao"])
def test_auth_api_fora_e_503(notifications_app: NotificationsTestApp, call: Any) -> None:
    notifications_app.identity.down = True

    response = call(notifications_app, VALID)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
