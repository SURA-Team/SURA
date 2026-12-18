"""Limite de recusas por CPF em uso em `completeMyRegistration` (ADR-057, SPEC-017, T024).

Mesmo ambiente do teste de contrato do autocadastro: SQLite em memoria com os
repositorios reais e dubles para os outros servicos. As respostas 409 e 429 sao
conferidas contra o Contrato OpenAPI de Usuarios.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import test_self_registration_contract as self_registration
import yaml
from sqlalchemy.exc import OperationalError
from test_self_registration_contract import VALID, Api

from users_api.domain.audit import AuditAction
from users_api.domain.cpf_refusal_window import CpfRefusalWindow
from users_api.infrastructure.database import UserModel

# O mesmo ambiente do teste de contrato do autocadastro.
api = self_registration.api

CONTRACT = (
    Path(__file__).resolve().parents[4] / "docs/04-contratos/openapi/usuarios.openapi.yaml"
)
# CPF do usuario `ativo` das fixtures; o de VALID esta livre.
TAKEN_CPF = "52998224725"


def _operation() -> dict:
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    return contract, contract["paths"]["/users/me/registration"]["post"]


def _resolve(contract: dict, item: dict) -> dict:
    ref = item.get("$ref")
    if ref is None:
        return item
    node = contract
    for part in ref.removeprefix("#/").split("/"):
        node = node[part]
    return node


def _refuse(api: Api, times: int) -> None:
    for _ in range(times):
        response = api.register("convidado", {**VALID, "cpf": TAKEN_CPF})
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "USER_CPF_ALREADY_IN_USE"


def _window(api: Api, user_id: str, count: int, started_at: datetime) -> None:
    with api.factory.begin() as session:
        user = session.get(UserModel, user_id)
        user.cpf_refusals_count = count
        user.cpf_refusals_window_started_at = started_at


def test_ContratoDeclara409E429ComRetryAfter() -> None:
    contract, operation = _operation()
    responses = operation["responses"]

    conflict = _resolve(contract, responses["409"])
    assert "USER_CPF_ALREADY_IN_USE" in yaml.safe_dump(conflict, allow_unicode=True)

    limit = _resolve(contract, responses["429"])
    assert "USER_CPF_ATTEMPTS_EXCEEDED" in yaml.safe_dump(limit, allow_unicode=True)
    retry_after = limit["headers"]["Retry-After"]["schema"]
    assert retry_after["type"] == "integer"


def test_QuintaRecusaE409ESextaChamadaE429MesmoComCpfLivre(api: Api) -> None:
    api.me("convidado")
    _refuse(api, 5)

    response = api.register("convidado", VALID)

    assert response.status_code == 429
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "USER_CPF_ATTEMPTS_EXCEEDED"
    assert body["error"]["message"] == (
        "Muitas tentativas com CPF já cadastrado. Tente de novo mais tarde."
    )
    # Nada sobre o CPF nem sobre quem o tem.
    assert not body["error"].get("details")
    retry_after = response.headers["Retry-After"]
    assert retry_after.isdigit() and 0 < int(retry_after) <= 24 * 3600
    user = api.user("convidado")
    assert user.status == "registration_pending"
    assert user.cpf is None
    # Bloqueado antes de consultar o CPF e de vincular a foto.
    assert api.links.calls == []


def test_CadaRecusaEAuditadaSemCpf(api: Api) -> None:
    api.me("convidado")
    _refuse(api, 5)
    api.register("convidado", VALID)

    refusals = [
        event for event in api.audit.events
        if event.action == AuditAction.USER_REGISTRATION_CPF_REFUSED
    ]
    assert [event.metadata for event in refusals] == [
        {"refusalsInWindow": count} for count in range(1, 6)
    ]
    [exceeded] = [
        event for event in api.audit.events
        if event.action == AuditAction.USER_REGISTRATION_ATTEMPTS_EXCEEDED
    ]
    assert exceeded.metadata["retryAfterSeconds"] > 0
    for event in [*refusals, exceeded]:
        assert TAKEN_CPF not in repr(event)
        assert VALID["cpf"] not in repr(event)


def test_CorpoInvalidoContinua400DuranteOBloqueio(api: Api) -> None:
    api.me("convidado")
    _refuse(api, 5)

    response = api.register("convidado", {**VALID, "firstName": " "})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_SituacaoVemAntesDoLimite(api: Api) -> None:
    _window(api, "ativo", 5, datetime.now(UTC))

    response = api.register("ativo", VALID)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "USER_INVALID_STATE"


def test_JanelaVencidaLiberaOAutocadastro(api: Api) -> None:
    api.me("convidado")
    _window(api, "convidado", 5, datetime.now(UTC) - timedelta(hours=24, seconds=1))

    response = api.register("convidado", VALID)

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "active"


def test_FalhaAoContarARecusaResponde503SemRevelarOCpf(
    api: Api, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(self, now):
        raise OperationalError("UPDATE users", {}, Exception("banco fora do ar"))

    monkeypatch.setattr(CpfRefusalWindow, "register_refusal", fail)
    api.me("convidado")

    response = api.register("convidado", {**VALID, "cpf": TAKEN_CPF})

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert not any(
        event.action == AuditAction.USER_REGISTRATION_CPF_REFUSED for event in api.audit.events
    )
