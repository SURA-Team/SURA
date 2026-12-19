"""Contrato de `listPropertyDirectory` (SPEC-002, T111; ADR-054, item 8).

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
from org_api.domain.sector import Sector, SectorType
from org_api.main import app
from org_api.settings import load_org_settings

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
ISSUER = ServiceTokenIssuer()
FILES = "arquivos"
PATH = "/api/v1/properties/directory"


def _property(property_id: str, name: str, property_type: PropertyType, digit: str) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-000{digit}",
        data=PropertyData(
            name=name,
            document=f"4690519300012{digit}",
            type=property_type,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Avenida Central, 120",
            managers=(PropertyManagerAssignment("ana", primary=True, started_at=NOW),),
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def _sector(sector_id: str, name: str, digit: str) -> Sector:
    return Sector.new(sector_id, name, SectorType.OPERATIONAL, NOW, f"SET-000{digit}")


@pytest.fixture
def seeded(api: ContractContext) -> ContractContext:
    api.sector_repository.save(_sector("sector-1", "Recepção", "1"), NO_HISTORY)
    api.sector_repository.save(_sector("sector-2", "Governança", "2"), NO_HISTORY)
    api.sector_repository.save(_sector("sector-3", "Antigo", "3"), NO_HISTORY)
    api.type_sectors.replace(
        PropertyType.HOTEL, ("sector-1", "sector-2", "sector-3"), 1, NO_HISTORY
    )
    old_sector = api.sector_repository.get_by_id("sector-3")
    api.sector_repository.save(old_sector.inactivated(NOW), NO_HISTORY)
    api.repository.save(_property("p-2", "Sede", PropertyType.HEADQUARTERS, "2"), NO_HISTORY)
    api.repository.save(_property("p-1", "Hotel Centro", PropertyType.HOTEL, "1"), NO_HISTORY)
    api.repository.save(
        _property("p-3", "Fechado", PropertyType.HOTEL, "3").inactivate(NOW), NO_HISTORY
    )
    return api


def _get(api: ContractContext, token: str | None = None) -> Any:
    return api.raw_client.get(
        PATH, headers={"Authorization": f"Bearer {token}"} if token else {}
    )


def test_ConsumidorEOArquivos() -> None:
    assert INTERNAL_OPERATION_CONSUMERS["listPropertyDirectory"] == {FILES}


def test_SoAtivasOrdenadasPeloNomeSemPaginacao(seeded: ContractContext) -> None:
    response = _get(seeded)

    assert response.status_code == 200, response.text
    assert response.json()["data"] == {
        "items": [
            {
                "id": "p-1",
                "name": "Hotel Centro",
                "type": "hotel",
                "sectors": [
                    {"id": "sector-2", "name": "Governança"},
                    {"id": "sector-1", "name": "Recepção"},
                ],
            },
            {"id": "p-2", "name": "Sede", "type": "headquarters", "sectors": []},
        ]
    }


def test_SemPropriedadesVemListaVazia(api: ContractContext) -> None:
    assert _get(api).json()["data"] == {"items": []}


@pytest.mark.parametrize("env", ["development", "production"])
def test_TokenDeServicoSoDoArquivos(seeded: ContractContext, env: str) -> None:
    settings = load_org_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": "segredo-de-teste"})
    app.dependency_overrides[get_org_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=ISSUER.issuer, audience=SERVICE_IDENTIFIER
    )

    def token(caller: str) -> str:
        return ISSUER.issue(caller=caller, audience=SERVICE_IDENTIFIER)

    assert _get(seeded).status_code == 401
    assert _get(seeded, token("chat")).status_code == 403
    assert _get(seeded, token(FILES)).status_code == 200
