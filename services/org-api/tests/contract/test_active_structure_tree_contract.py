"""Contrato de `getActiveStructureTree` (SPEC-019, T003; casos A1 a A4).

Operacao interna, so do Servico de Usuarios (ADR-031). A resposta e conferida contra o
esquema `ActiveStructureTree` do contrato oficial de Estrutura Organizacional.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
import yaml
from property_contract_support import ContractContext
from sura_common.contract_testing import assert_matches_contract
from sura_common.service_auth import ServiceTokenVerifier
from sura_common.service_auth.testing import ServiceTokenIssuer

from org_api.api.dependencies import get_org_settings, get_sector_job_title_repository
from org_api.api.internal_auth import (
    INTERNAL_OPERATION_CONSUMERS,
    SERVICE_IDENTIFIER,
    get_service_token_verifier,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.repositories import InMemorySectorJobTitleRepository
from org_api.main import app
from org_api.settings import load_org_settings

PATH = "/api/v1/structure-tree"
NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
ISSUER = ServiceTokenIssuer()
CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml"
)


def _property(property_id: str, name: str, property_type: PropertyType) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id[-1].zfill(4)}",
        data=PropertyData(
            name=name,
            document=f"4690519300012{property_id[-1]}",
            type=property_type,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Avenida Central, 120",
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def _job_title(job_title_id: str, name: str, parent: str | None = None) -> JobTitle:
    created = JobTitle.new(
        job_title_id=job_title_id,
        code=f"CAR-{job_title_id[-1]}",
        data=JobTitleData(name=name),
        created_at=NOW,
    )
    return replace(created, parent_job_title_id=parent)


@pytest.fixture
def tree(api: ContractContext) -> ContractContext:
    """Massa com um item inativo em cada lista e um cargo com o superior inativo."""

    sector_job_titles = InMemorySectorJobTitleRepository(api.sector_repository, api.job_titles)
    app.dependency_overrides[get_sector_job_title_repository] = lambda: sector_job_titles

    api.repository.save(_property("property-2", "Hotel Batel", PropertyType.HOTEL), NO_HISTORY)
    api.repository.save(_property("property-1", "Sede Curitiba", PropertyType.HEADQUARTERS), NO_HISTORY)
    api.repository.save(
        _property("property-3", "Hotel Antigo", PropertyType.HOTEL).inactivate(NOW), NO_HISTORY)

    for sector_id, name, sector_type in [
        ("sector-reception", "Recepção", SectorType.OPERATIONAL),
        ("sector-housekeeping", "Governança", SectorType.OPERATIONAL),
        ("sector-finance", "Financeiro", SectorType.ADMINISTRATIVE),
        ("sector-laundry", "Lavanderia", SectorType.OPERATIONAL),
    ]:
        api.sector_repository.save(
            Sector.new(sector_id, name, sector_type, NOW, code=f"SET-{sector_id[-3:]}"), NO_HISTORY)

    api.job_titles.save(_job_title("job-title-hotel-manager", "Gerente de hotel"), NO_HISTORY)
    api.job_titles.save(
        _job_title("job-title-reception-manager", "Gerente de recepção", "job-title-hotel-manager"), NO_HISTORY)
    api.job_titles.save(
        _job_title("job-title-receptionist", "Recepcionista", "job-title-reception-manager"), NO_HISTORY)
    api.job_titles.save(_job_title("job-title-old-boss", "Chefe antigo"), NO_HISTORY)
    api.job_titles.save(
        _job_title("job-title-housekeeper", "Camareira", "job-title-old-boss"), NO_HISTORY)
    api.job_titles.save(_job_title("job-title-valet", "Manobrista"), NO_HISTORY)

    api.type_sectors.replace(
        PropertyType.HOTEL,
        ("sector-reception", "sector-laundry", "sector-housekeeping"),
        expected_version=api.type_sectors.get(PropertyType.HOTEL).version,
        history=NO_HISTORY,
    )
    api.type_sectors.replace(
        PropertyType.HEADQUARTERS,
        ("sector-finance",),
        expected_version=api.type_sectors.get(PropertyType.HEADQUARTERS).version,
        history=NO_HISTORY,
    )
    sector_job_titles.replace(
        "sector-reception",
        ("job-title-receptionist", "job-title-valet", "job-title-reception-manager"),
        expected_version=sector_job_titles.get("sector-reception").version,
        history=NO_HISTORY,
    )
    sector_job_titles.replace(
        "sector-housekeeping",
        ("job-title-housekeeper",),
        expected_version=sector_job_titles.get("sector-housekeeping").version,
        history=NO_HISTORY,
    )

    # Inativos depois dos vinculos: setor, cargo e cargo superior.
    laundry = api.sector_repository.get_by_id("sector-laundry")
    api.sector_repository.save(laundry.inactivated(NOW), NO_HISTORY)
    api.job_titles.save(api.job_titles.get_by_id("job-title-valet").inactivate(NOW), NO_HISTORY)
    api.job_titles.save(api.job_titles.get_by_id("job-title-old-boss").inactivate(NOW), NO_HISTORY)

    return api


def _data(response: Any) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {"success", "data"}
    assert body["success"] is True
    return body["data"]


# A1: so ativos, ordem por nome, superior inativo como `null`.


def test_DevolveSoAtivosEmOrdemPeloNome(tree: ContractContext) -> None:
    data = _data(tree.raw_client.get(PATH))

    assert data["properties"] == [
        {"id": "property-2", "name": "Hotel Batel", "type": "hotel"},
        {"id": "property-1", "name": "Sede Curitiba", "type": "headquarters"},
    ]
    assert data["propertyTypeSectors"] == [
        {"type": "hotel", "sectorIds": ["sector-housekeeping", "sector-reception"]},
        {"type": "headquarters", "sectorIds": ["sector-finance"]},
    ]
    assert data["sectors"] == [
        {"id": "sector-finance", "name": "Financeiro", "jobTitleIds": []},
        {"id": "sector-housekeeping", "name": "Governança", "jobTitleIds": ["job-title-housekeeper"]},
        {
            "id": "sector-reception",
            "name": "Recepção",
            "jobTitleIds": ["job-title-reception-manager", "job-title-receptionist"],
        },
    ]
    assert data["jobTitles"] == [
        {"id": "job-title-housekeeper", "name": "Camareira", "parentJobTitleId": None},
        {"id": "job-title-hotel-manager", "name": "Gerente de hotel", "parentJobTitleId": None},
        {
            "id": "job-title-reception-manager",
            "name": "Gerente de recepção",
            "parentJobTitleId": "job-title-hotel-manager",
        },
        {
            "id": "job-title-receptionist",
            "name": "Recepcionista",
            "parentJobTitleId": "job-title-reception-manager",
        },
    ]


def test_RespostaSegueOEsquemaDoContrato(tree: ContractContext) -> None:
    schemas = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))["components"]["schemas"]
    data = _data(tree.raw_client.get(PATH))

    def check(item: dict[str, Any], schema_name: str) -> None:
        schema = schemas[schema_name]
        assert set(schema["required"]) <= set(item)
        assert set(item) <= set(schema["properties"])

    check(data, "ActiveStructureTree")
    for name, schema_name in [
        ("properties", "ActiveStructureProperty"),
        ("propertyTypeSectors", "ActiveStructurePropertyType"),
        ("sectors", "ActiveStructureSector"),
        ("jobTitles", "ActiveStructureJobTitle"),
    ]:
        for item in data[name]:
            check(item, schema_name)


def test_ConsumidorEOServicoDeUsuarios() -> None:
    assert INTERNAL_OPERATION_CONSUMERS["getActiveStructureTree"] == {"usuarios"}
    operation = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))["paths"][
        "/structure-tree"
    ]["get"]
    consumers = INTERNAL_OPERATION_CONSUMERS["getActiveStructureTree"]
    assert_matches_contract(consumers, operation["x-sura-consumidor"], operation)


# A2: qualquer parametro e recusado.


@pytest.mark.parametrize("query", ["?status=all", "?page=1", "?propertyId=property-1"])
def test_ParametroDesconhecidoRetorna400(tree: ContractContext, query: str) -> None:
    response = tree.raw_client.get(f"{PATH}{query}")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


# A3 e A4: token de servico fora de `local` e `test` (ADR-031).


def _use_environment(env: str) -> None:
    settings = load_org_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": "segredo-de-teste"})
    verifier = ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=settings.jwt_issuer, audience=SERVICE_IDENTIFIER
    )
    app.dependency_overrides[get_org_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: verifier


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize("env", ["local", "test"])
def test_EmLocalETestDispensaOToken(tree: ContractContext, env: str) -> None:
    _use_environment(env)

    assert len(_data(tree.raw_client.get(PATH))["properties"]) == 2


@pytest.mark.parametrize("env", ["development", "production"])
def test_SemTokenDeServicoRetorna401(tree: ContractContext, env: str) -> None:
    _use_environment(env)

    response = tree.raw_client.get(PATH)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


@pytest.mark.parametrize("env", ["development", "production"])
def test_ServicoDeUsuariosComTokenEAtendido(tree: ContractContext, env: str) -> None:
    _use_environment(env)
    token = ISSUER.issue(caller="usuarios", audience=SERVICE_IDENTIFIER)

    assert len(_data(tree.raw_client.get(PATH, headers=_bearer(token)))["sectors"]) == 3


@pytest.mark.parametrize("env", ["development", "production"])
@pytest.mark.parametrize("caller", ["chat", "gerenciamento-de-tarefas"])
def test_OutroServicoRetorna403(tree: ContractContext, env: str, caller: str) -> None:
    _use_environment(env)
    token = ISSUER.issue(caller=caller, audience=SERVICE_IDENTIFIER)

    response = tree.raw_client.get(PATH, headers=_bearer(token))

    assert response.status_code == 403


def test_TokenDeServicoEConferidoAntesDosParametros(tree: ContractContext) -> None:
    _use_environment("production")

    response = tree.raw_client.get(f"{PATH}?status=all")

    assert response.status_code == 401
