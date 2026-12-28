"""Numero indisponivel ou fora do alcance nas telas de cargos e de setores (SPEC-011,
T024; cenarios 4.1 e 4.3 a 4.6)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from job_title_counts_support import job_title_counts_context
from property_contract_support import ContractContext, contract_context
from property_sector_contract_support import add_job_title, seed_managers, setup_sector

from org_api.application.ports.collaborator_aggregates import (
    AggregateOutOfReachError,
    AggregateUnavailableError,
)


@pytest.fixture
def api() -> Iterator[ContractContext]:
    yield from contract_context()


@pytest.fixture
def titles() -> Iterator:
    yield from job_title_counts_context()


@pytest.mark.parametrize("mode", ["down", "old", "timeout"])
def test_4_1_e_4_4_CargosComUsuariosForaMostramNuloEOsDadosDeEstrutura(titles, mode) -> None:
    job_title_id = titles.create("Camareira")
    titles.users.mode = mode

    data = titles.listing()["data"]
    detail = titles.detail(job_title_id)["data"]

    assert data["indicators"] == {
        "activeCount": 1,
        "inactiveCount": 0,
        "totalCount": 1,
        "collaboratorsCount": None,
    }
    assert data["items"][0]["collaboratorsCount"] is None
    assert (detail["collaboratorsCount"], detail["propertiesCount"]) == (None, None)
    assert detail["linkedUsers"] is None


def test_4_3_NumerosVoltamQuandoOServicoVolta(titles) -> None:
    job_title_id = titles.create("Camareira")
    titles.users.counts = {job_title_id: (2, 1)}
    titles.users.mode = "down"
    assert titles.listing()["data"]["items"][0]["collaboratorsCount"] is None

    titles.users.mode = "ok"

    assert titles.listing()["data"]["items"][0]["collaboratorsCount"] == 2


def test_4_5_EscopoPropertyOmiteOsNumerosDosCargos(titles) -> None:
    job_title_id = titles.create("Camareira")
    titles.users.mode = "scoped"

    data = titles.listing()["data"]
    detail = titles.detail(job_title_id)["data"]

    assert "collaboratorsCount" not in data["indicators"]
    assert "collaboratorsCount" not in data["items"][0]
    assert "collaboratorsCount" not in detail
    assert "propertiesCount" not in detail


@pytest.mark.parametrize(
    ("failure", "expected"),
    [(AggregateUnavailableError, {"collaboratorsCount": None}), (AggregateOutOfReachError, {})],
)
def test_4_1_e_4_5_CargosDoSetor(api, failure, expected) -> None:
    setup = setup_sector(api)
    add_job_title(api, setup.sector_id, "jt-1", "Camareira")
    api.aggregates.failure = failure

    response = api.client.get(
        f"/api/v1/sectors/{setup.sector_id}/job-titles", headers=api.headers()
    )

    [job_title] = response.json()["data"]["jobTitles"]
    assert {k: v for k, v in job_title.items() if k == "collaboratorsCount"} == expected


def test_4_6_EquipeIndisponivelMantemOsResponsaveis(api) -> None:
    setup = setup_sector(api)
    seed_managers(api, setup, ("user-30", True))
    api.sector_link_counts.available = False

    response = api.client.get(
        f"/api/v1/sectors/{setup.sector_id}/property-management", headers=api.headers()
    )

    [unit] = response.json()["data"]["items"]
    assert unit["teamCount"] is None
    assert unit["primaryManager"]["name"] == "Responsável user-30"
