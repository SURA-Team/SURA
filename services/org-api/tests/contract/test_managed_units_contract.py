"""Contrato de `getUserManagedUnits` (SPEC-002, T110; ADR-054, item 8).

Operacao interna consumida pelo Servico de Arquivos com o token de servico do ADR-031.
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
from org_api.domain.property_sector_managers import SectorManager
from org_api.main import app
from org_api.settings import load_org_settings

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
ISSUER = ServiceTokenIssuer()
FILES = "arquivos"


def _property(property_id: str, managers: tuple[str, ...], digit: str) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-000{digit}",
        data=PropertyData(
            name=f"Hotel {digit}",
            document=f"4690519300012{digit}",
            type=PropertyType.HOTEL,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Avenida Central, 120",
            managers=tuple(
                PropertyManagerAssignment(user_id, primary=index == 0, started_at=NOW)
                for index, user_id in enumerate(managers)
            ),
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def _manager(user_id: str, position: int = 0) -> SectorManager:
    return SectorManager(user_id, position == 0, position, NOW, "user-admin")


@pytest.fixture
def seeded(api: ContractContext) -> ContractContext:
    api.repository.save(_property("property-1", ("ana", "bia"), "1"), NO_HISTORY)
    api.repository.save(_property("property-2", ("rui",), "2"), NO_HISTORY)
    api.repository.save(_property("property-3", ("bia",), "3").inactivate(NOW), NO_HISTORY)
    api.sector_managers.replace("property-2", "sector-1", (_manager("bia"),), 1, NO_HISTORY)
    api.sector_managers.replace("property-3", "sector-1", (_manager("bia"),), 1, NO_HISTORY)
    return api


def _get(api: ContractContext, user_id: str, token: str | None = None) -> Any:
    return api.raw_client.get(
        f"/api/v1/managed-units/{user_id}",
        headers={"Authorization": f"Bearer {token}"} if token else {},
    )


def _data(response: Any) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {"success", "data"}
    assert set(body["data"]) == {"userId", "properties", "propertySectors"}
    return body["data"]


def test_ConsumidorEOArquivos() -> None:
    assert INTERNAL_OPERATION_CONSUMERS["getUserManagedUnits"] == {FILES}


def test_PropriedadeESetorNaoSeConfundemEInativaNaoAparece(seeded: ContractContext) -> None:
    # `RN-ORG-52`, `RN-ORG-53` e `RN-ORG-40`.
    data = _data(_get(seeded, "bia"))

    assert data == {
        "userId": "bia",
        "properties": [{"propertyId": "property-1"}],
        "propertySectors": [{"propertyId": "property-2", "sectorId": "sector-1"}],
    }


def test_PessoaDesconhecidaTemListasVazias(seeded: ContractContext) -> None:
    data = _data(_get(seeded, "ninguem"))

    assert data["properties"] == []
    assert data["propertySectors"] == []


def test_IdentificadorLongoDemaisE400(seeded: ContractContext) -> None:
    response = _get(seeded, "x" * 65)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("env", ["development", "production"])
def test_TokenDeServicoSoDoArquivos(seeded: ContractContext, env: str) -> None:
    settings = load_org_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": "segredo-de-teste"})
    app.dependency_overrides[get_org_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=ISSUER.issuer, audience=SERVICE_IDENTIFIER
    )

    def token(caller: str) -> str:
        return ISSUER.issue(caller=caller, audience=SERVICE_IDENTIFIER)

    assert _get(seeded, "bia").status_code == 401
    assert _get(seeded, "bia", token("chat")).status_code == 403
    assert _get(seeded, "bia", token(FILES)).status_code == 200


# --- `getUnitManagers` (T101), o sentido inverso ---


def _managers(api: ContractContext, **params: str) -> Any:
    return api.raw_client.get("/api/v1/unit-managers", params=params)


def test_ResponsaveisDaUnidadeSaoOInversoDasResponsabilidades(seeded: ContractContext) -> None:
    def ids(**params: str) -> list[str]:
        response = _managers(seeded, **params)
        assert response.status_code == 200, response.text
        return response.json()["data"]["userIds"]

    assert INTERNAL_OPERATION_CONSUMERS["getUnitManagers"] == {FILES}
    assert ids(propertyId="property-1") == ["ana", "bia"]
    # Com setor, so os do setor, e nao os da propriedade (ADR-054, item 2).
    assert ids(propertyId="property-2", sectorId="sector-1") == ["bia"]
    assert ids(propertyId="property-1", sectorId="sector-1") == []
    assert ids(propertyId="property-3") == []
    assert ids(propertyId="ninguem") == []


def test_ResponsaveisSemPropriedadeE400(seeded: ContractContext) -> None:
    response = _managers(seeded)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
