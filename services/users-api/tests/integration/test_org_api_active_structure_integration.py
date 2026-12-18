"""Integracao `users-api` -> `org-api` na estrutura ativa (SPEC-019, T012).

O `org-api` de verdade (rota `getActiveStructureTree`, consulta e repositorios em memoria)
serve a massa de `contracts/casos-de-teste-das-opcoes.md` ao cliente do users-api, em
processo e com o token de servico dispensado em `test` (ADR-031). O resultado passa pelo
corte do dominio. Roda so quando o pacote `org_api` esta instalado no mesmo ambiente.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

# O `org-api` do proprio monorepo, e nao um `org_api` instalado de outro checkout.
_ORG_API_SRC = Path(__file__).resolve().parents[3] / "org-api" / "src"
if _ORG_API_SRC.is_dir():
    sys.path.insert(0, str(_ORG_API_SRC))

org_main = pytest.importorskip("org_api.main")

from fastapi.testclient import TestClient
from org_api.api import dependencies as org_dependencies
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.property import (
    Property,
    PropertyData,
    PropertyStatus,
    PropertyType,
)
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.repositories import (
    InMemoryJobTitleRepository,
    InMemoryPropertyRepository,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorJobTitleRepository,
    InMemorySectorRepository,
)
from org_api.settings import load_org_settings

from users_api.domain.scope import Reach
from users_api.domain.structure_options import build_structure_options
from users_api.domain.user_query import OfficialLinkIds
from users_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
)
from users_api.infrastructure.clients.org_api_active_structure import (
    OrgApiActiveStructure,
)

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


def _property(property_id: str, name: str, property_type: PropertyType, number: int) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{number:04d}",
        data=PropertyData(
            name=name,
            document=f"{number:014d}",
            type=property_type,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def _job_title(job_title_id: str, name: str, number: int, parent: str | None) -> JobTitle:
    created = JobTitle.new(job_title_id, f"CAR-{number:04d}", JobTitleData(name=name), NOW)
    return replace(created, parent_job_title_id=parent)


@pytest.fixture
def org_client() -> Iterator[TestClient]:
    app = org_main.app
    properties = InMemoryPropertyRepository()
    sectors = InMemorySectorRepository()
    job_titles = InMemoryJobTitleRepository()
    type_sectors = InMemoryPropertyTypeSectorRepository(sectors)
    sector_job_titles = InMemorySectorJobTitleRepository(sectors, job_titles)

    for number, (property_id, name, property_type) in enumerate(
        [
            ("p-batel", "Hotel Batel", PropertyType.HOTEL),
            ("p-centro", "Hotel Centro", PropertyType.HOTEL),
            ("p-sede", "Sede", PropertyType.HEADQUARTERS),
            ("p-velha", "Hotel Velho", PropertyType.HOTEL),
        ],
        start=1,
    ):
        properties.save(_property(property_id, name, property_type, number), NO_HISTORY)
    properties.save(properties.get_by_id("p-velha").inactivate(NOW), NO_HISTORY)

    for sector_id, name, sector_type in [
        ("s-recepcao", "Recepção", SectorType.OPERATIONAL),
        ("s-governanca", "Governança", SectorType.OPERATIONAL),
        ("s-antigo", "Setor antigo", SectorType.OPERATIONAL),
        ("s-financeiro", "Financeiro", SectorType.ADMINISTRATIVE),
    ]:
        sectors.save(Sector.new(sector_id, name, sector_type, NOW, code=f"SET-{sector_id}"), NO_HISTORY)

    for number, (job_title_id, name, parent) in enumerate(
        [
            ("c-gerente-hotel", "Gerente de hotel", None),
            ("c-gerente-recepcao", "Gerente de recepção", "c-gerente-hotel"),
            ("c-recepcionista", "Recepcionista", "c-gerente-recepcao"),
            ("c-camareira", "Camareira", "c-gerente-hotel"),
            ("c-diretor", "Diretor", None),
            ("c-analista", "Analista", "c-diretor"),
            ("c-extinto", "Cargo extinto", None),
        ],
        start=1,
    ):
        job_titles.save(_job_title(job_title_id, name, number, parent), NO_HISTORY)

    type_sectors.replace(
        PropertyType.HOTEL,
        ("s-recepcao", "s-governanca", "s-antigo"),
        expected_version=1,
        history=NO_HISTORY,
    )
    type_sectors.replace(PropertyType.HEADQUARTERS, ("s-financeiro",), expected_version=1, history=NO_HISTORY)
    sector_job_titles.replace(
        "s-recepcao",
        ("c-gerente-recepcao", "c-recepcionista", "c-extinto"),
        expected_version=1,
        history=NO_HISTORY,
    )
    sector_job_titles.replace("s-governanca", ("c-camareira",), expected_version=1, history=NO_HISTORY)
    sector_job_titles.replace("s-financeiro", ("c-analista", "c-diretor"), expected_version=1, history=NO_HISTORY)

    sectors.save(sectors.get_by_id("s-antigo").inactivated(NOW), NO_HISTORY)
    job_titles.save(job_titles.get_by_id("c-extinto").inactivate(NOW), NO_HISTORY)

    settings = load_org_settings({"SURA_ENV": "test"})
    overrides = {
        org_dependencies.get_org_settings: lambda: settings,
        org_dependencies.get_property_repository: lambda: properties,
        org_dependencies.get_sector_repository: lambda: sectors,
        org_dependencies.get_job_title_repository: lambda: job_titles,
        org_dependencies.get_property_type_sector_repository: lambda: type_sectors,
        org_dependencies.get_sector_job_title_repository: lambda: sector_job_titles,
    }
    app.dependency_overrides.update(overrides)
    try:
        with TestClient(app, base_url="http://org/api/v1/") as client:
            yield client
    finally:
        for dependency in overrides:
            app.dependency_overrides.pop(dependency, None)


def _reader(client: TestClient) -> OrgApiActiveStructure:
    return OrgApiActiveStructure(
        client,
        CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        max_retries=1,
        env="test",
    )


def test_EstruturaAtivaChegaAoUsersApiSoComOsAtivos(org_client: TestClient) -> None:
    tree = _reader(org_client).active_structure("corr-integracao")

    assert [item.id for item in tree.properties] == ["p-batel", "p-centro", "p-sede"]
    assert tree.property_type_sectors == {
        "hotel": ("s-governanca", "s-recepcao"),
        "headquarters": ("s-financeiro",),
    }
    assert {item.id: item.job_title_ids for item in tree.sectors} == {
        "s-financeiro": ("c-analista", "c-diretor"),
        "s-governanca": ("c-camareira",),
        "s-recepcao": ("c-gerente-recepcao", "c-recepcionista"),
    }
    assert {item.id: item.parent_job_title_id for item in tree.job_titles}[
        "c-recepcionista"
    ] == "c-gerente-recepcao"


def test_BrunoNoConviteVeSoOBatelECargosInferiores(org_client: TestClient) -> None:
    # Caso I1: escopo `property`, gerente de hotel no `p-batel`/`s-recepcao`.
    tree = _reader(org_client).active_structure(None)
    reach = Reach(
        unrestricted=False,
        link=OfficialLinkIds("p-batel", "s-recepcao", "c-gerente-hotel"),
        scopes=frozenset({"property"}),
    )

    options = build_structure_options(tree, reach, restrict_job_titles=True)

    assert options.fixed_property_id == "p-batel"
    assert options.fixed_sector_id is None
    [batel] = options.properties
    assert {sector.id: [jt.id for jt in sector.job_titles] for sector in batel.sectors} == {
        "s-governanca": ["c-camareira"],
        "s-recepcao": ["c-gerente-recepcao", "c-recepcionista"],
    }
