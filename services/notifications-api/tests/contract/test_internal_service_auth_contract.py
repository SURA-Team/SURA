"""Token de servico na operacao interna `publishNotifications` (SPEC-040, T022; ADR-031).

Sem token de servico, 401; consumidor fora de `x-sura-consumidor`, 403 `FORBIDDEN` sem
`details.requiredPermission`; a lista de consumidores e a do contrato oficial. Em `local`
e `test`, o token nao e exigido.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient
from notifications_app import (
    ISSUER,
    PROTECTED_SETTINGS,
    build_verifier,
    service_headers,
)
from sura_common.contract_testing import assert_matches_contract, implemented_paths
from sura_common.service_auth import SERVICE_TOKEN_USE_CLAIM

from notifications_api.api.dependencies import (
    get_notifications_settings,
    get_session_factory,
)
from notifications_api.api.internal_auth import (
    INTERNAL_OPERATION_CONSUMERS,
    SERVICE_IDENTIFIER,
    get_service_token_verifier,
    require_internal_consumer,
)
from notifications_api.main import create_app
from notifications_api.settings import NotificationsSettings

CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "docs/04-contratos/openapi/notificacoes.openapi.yaml"
)
PATH = "/api/v1/notifications/events"
BODY: dict[str, Any] = {"events": []}


def _client(settings: NotificationsSettings = PROTECTED_SETTINGS) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_notifications_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = build_verifier

    def no_database() -> None:
        raise AssertionError("A autenticacao deve recusar antes de abrir o banco.")

    app.dependency_overrides[get_session_factory] = no_database
    return TestClient(app)


def _internal_operations() -> dict[str, dict]:
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    return {
        operation["operationId"]: operation
        for item in implemented_paths(contract).values()
        for operation in item.values()
        if "x-sura-consumidor" in operation
    }


def test_lista_de_consumidores_igual_a_do_contrato() -> None:
    internal = _internal_operations()
    assert set(INTERNAL_OPERATION_CONSUMERS) == set(internal)
    for operation_id, consumers in INTERNAL_OPERATION_CONSUMERS.items():
        operation = internal[operation_id]
        assert_matches_contract(
            consumers, operation["x-sura-consumidor"], operation, operation_id
        )
    assert SERVICE_IDENTIFIER == "notificacoes"


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer token-invalido"},
        # Token de servico para outro destino (`aud`).
        service_headers("usuarios", audience="chat"),
        # Access token de usuario, sem `tokenUse: service`.
        {
            "Authorization": "Bearer "
            + ISSUER.issue(
                caller="usuarios",
                audience=SERVICE_IDENTIFIER,
                **{SERVICE_TOKEN_USE_CLAIM: None},
            )
        },
    ],
    ids=["sem-token", "token-invalido", "outro-destino", "token-de-usuario"],
)
def test_sem_token_de_servico_valido_e_401(headers: dict[str, str]) -> None:
    response = _client().post(PATH, json=BODY, headers=headers)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


@pytest.mark.parametrize("caller", ["estrutura-organizacional", "autenticacao-e-acessos"])
def test_consumidor_fora_da_lista_e_403(caller: str) -> None:
    response = _client().post(PATH, json=BODY, headers=service_headers(caller))

    assert response.status_code == 403
    error = response.json()["error"]
    assert error["code"] == "FORBIDDEN"
    assert error["message"] == "Você não tem permissão para realizar esta ação."
    assert "requiredPermission" not in (error.get("details") or {})


@pytest.mark.parametrize("caller", sorted(INTERNAL_OPERATION_CONSUMERS["publishNotifications"]))
def test_consumidor_da_lista_passa_pela_autenticacao(caller: str) -> None:
    dependency = require_internal_consumer("publishNotifications")

    assert (
        dependency(
            settings=PROTECTED_SETTINGS,
            verifier=build_verifier(),
            authorization=service_headers(caller)["Authorization"],
        )
        == caller
    )


def test_em_local_e_test_o_token_nao_e_exigido() -> None:
    dependency = require_internal_consumer("publishNotifications")

    for env in ("local", "test"):
        assert (
            dependency(settings=NotificationsSettings(sura_env=env), verifier=build_verifier())
            is None
        )
