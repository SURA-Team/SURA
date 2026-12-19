"""Contrato de `resolveOrganizationalManager` (SPEC-035, T070, D11).

Operacao interna do Servico de Gerenciamento de Tarefas, com o token de servico do
ADR-031. Os campos e os consumidores sao copias do contrato de Estrutura Organizacional
(`OrganizationalManagerResolution` e `x-sura-consumidor`), conferidas aqui.

Sem responsavel especifico do setor (SPEC-009), o `sectorId` informado resolve pela
propriedade; com ele, pelo setor (SPEC-038, T003; `test_organizational_manager_units_contract.py`).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from property_contract_support import ContractContext
from sura_common.service_auth import ServiceTokenVerifier
from sura_common.service_auth.testing import ServiceTokenIssuer

from org_api.api.dependencies import get_org_settings
from org_api.api.internal_auth import (
    INTERNAL_OPERATION_CONSUMERS,
    SERVICE_IDENTIFIER,
    get_service_token_verifier,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.main import app
from org_api.settings import load_org_settings

PATH = "/api/v1/organizational-managers/resolve"
OPERATION = "resolveOrganizationalManager"
# `OrganizationalManagerResolution` (`additionalProperties: false`).
RESOLUTION_FIELDS = {"managerId", "source"}
SOURCES = {"sector", "property", None}
TASKS = "gerenciamento-de-tarefas"
PROTECTED_ENVS = ["development", "production"]
ISSUER = ServiceTokenIssuer()
NOW = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)


@pytest.fixture
def seeded(api: ContractContext) -> ContractContext:
    """Uma propriedade ativa com responsavel e uma inativa."""

    api.repository.save(_property("property-1"), NO_HISTORY)
    api.repository.save(_property("property-2").inactivate(NOW), NO_HISTORY)

    return api


def _property(property_id: str) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id[-1].zfill(4)}",
        data=PropertyData(
            name=f"Hotel {property_id}",
            document=f"4690519300012{property_id[-1]}",
            type=PropertyType.HOTEL,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Avenida Central, 120 — Centro",
            managers=(PropertyManagerAssignment("user-10", primary=True, started_at=NOW),),
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def _resolution(response: Any) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {"success", "data"}
    assert body["success"] is True
    assert set(body["data"]) == RESOLUTION_FIELDS
    assert body["data"]["source"] in SOURCES

    return body["data"]


def _error(response: Any) -> dict[str, Any]:
    body = response.json()
    assert body["success"] is False

    return body["error"]


def test_ConsumidorEOServicoDeTarefas() -> None:
    # `x-sura-consumidor: [gerenciamento-de-tarefas]`.
    assert INTERNAL_OPERATION_CONSUMERS[OPERATION] == {TASKS}


# --- Regra (RN-ORG-113 a RN-ORG-116) ----------------------------------------------------


def test_PropriedadeAtivaDevolveOResponsavelComFontePropriedade(
    seeded: ContractContext,
) -> None:
    data = _resolution(seeded.client.get(PATH, params={"propertyId": "property-1"}))

    assert data == {"managerId": "user-10", "source": "property"}


@pytest.mark.parametrize("property_id", ["property-2", "nao-existe"])
def test_PropriedadeInativaOuInexistenteDevolveNulosCom200(
    seeded: ContractContext, property_id: str
) -> None:
    data = _resolution(seeded.client.get(PATH, params={"propertyId": property_id}))

    assert data == {"managerId": None, "source": None}


def test_SetorInformadoNaoMudaARespostaSemASpec009(seeded: ContractContext) -> None:
    params = {"propertyId": "property-1", "sectorId": "sector-reception"}

    data = _resolution(seeded.client.get(PATH, params=params))

    assert data == {"managerId": "user-10", "source": "property"}


def test_NaoExigeTokenDeUsuarioNemConsultaPermissoes(seeded: ContractContext) -> None:
    _resolution(seeded.raw_client.get(PATH, params={"propertyId": "property-1"}))

    assert seeded.resolver.calls == []


# --- Parametros (ADR-011) ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({}, "propertyId"),
        ({"propertyId": ""}, "propertyId"),
        ({"propertyId": "x" * 65}, "propertyId"),
        ({"propertyId": "property-1", "sectorId": ""}, "sectorId"),
        ({"propertyId": "property-1", "sectorId": "x" * 65}, "sectorId"),
        ({"propertyId": "property-1", "status": "active"}, "status"),
    ],
    ids=[
        "sem-propertyId",
        "propertyId-vazio",
        "propertyId-com-65",
        "sectorId-vazio",
        "sectorId-com-65",
        "parametro-desconhecido",
    ],
)
def test_ForaDosLimitesRetorna400SemEcoarOValor(
    seeded: ContractContext, params: dict[str, str], field: str
) -> None:
    response = seeded.client.get(PATH, params=params)

    assert response.status_code == 400
    error = _error(response)
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": field}
    assert "x" * 65 not in response.text


# --- Token de servico fora de `local` e `test` (ADR-031) --------------------------------


def _use_environment(env: str) -> None:
    # Fora de `local` e `test`, o org-api exige o segredo do token de servico (TASK-USER-034).
    settings = load_org_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": "segredo-de-teste"})
    verifier = ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=settings.jwt_issuer, audience=SERVICE_IDENTIFIER
    )
    app.dependency_overrides[get_org_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: verifier


def _call(seeded: ContractContext, service_token: str | None = None) -> Any:
    headers = (
        {} if service_token is None else {"Authorization": f"Bearer {service_token}"}
    )

    return seeded.raw_client.get(PATH, params={"propertyId": "property-1"}, headers=headers)


@pytest.mark.parametrize("env", ["local", "test"])
def test_EmLocalETestDispensaOTokenDeServico(seeded: ContractContext, env: str) -> None:
    _use_environment(env)

    assert _resolution(_call(seeded))["managerId"] == "user-10"


@pytest.mark.parametrize("env", PROTECTED_ENVS)
def test_ServicoDeTarefasComTokenDeServicoEAtendido(
    seeded: ContractContext, env: str
) -> None:
    _use_environment(env)
    token = ISSUER.issue(caller=TASKS, audience=SERVICE_IDENTIFIER)

    assert _resolution(_call(seeded, token))["managerId"] == "user-10"


@pytest.mark.parametrize("env", PROTECTED_ENVS)
@pytest.mark.parametrize("caller", ["chat", "usuarios", "arquivos"])
def test_OutroConsumidorERecusadoCom403(
    seeded: ContractContext, env: str, caller: str
) -> None:
    _use_environment(env)
    token = ISSUER.issue(caller=caller, audience=SERVICE_IDENTIFIER)

    response = _call(seeded, token)

    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"
    assert "user-10" not in response.text


@pytest.mark.parametrize("env", PROTECTED_ENVS)
def test_SemTokenDeServicoRetorna401(seeded: ContractContext, env: str) -> None:
    _use_environment(env)

    response = _call(seeded)

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_TokenDeServicoEConferidoAntesDaValidacao(seeded: ContractContext) -> None:
    _use_environment("production")

    response = seeded.raw_client.get(PATH)

    assert response.status_code == 401
