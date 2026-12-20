"""`getSectorJobTitles` e `listSectorPropertyManagement` contra o contrato (SPEC-011, T017)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from contract_schema import assert_matches_response
from property_contract_support import ContractContext, contract_context
from property_sector_contract_support import add_job_title, seed_managers, setup_sector

from org_api.application.ports.collaborator_aggregates import (
    AggregateOutOfReachError,
    AggregateUnavailableError,
)


@pytest.fixture
def api() -> Iterator[ContractContext]:
    yield from contract_context()


@pytest.mark.parametrize("failure", [None, AggregateUnavailableError, AggregateOutOfReachError])
def test_2_1_CargosDoSetorSeguemOContrato(api, failure) -> None:
    setup = setup_sector(api)
    add_job_title(api, setup.sector_id, "jt-1", "Camareira")
    api.aggregates.failure = failure

    response = api.client.get(
        f"/api/v1/sectors/{setup.sector_id}/job-titles", headers=api.headers()
    )

    assert response.status_code == 200
    assert_matches_response(response.json(), "getSectorJobTitles", 200)


@pytest.mark.parametrize("down", [False, True])
def test_2_2_GestaoPorUnidadeSegueOContrato(api, down: bool) -> None:
    setup = setup_sector(api)
    seed_managers(api, setup, ("user-30", True))
    api.managers.lookup_available = not down
    api.sector_link_counts.available = not down

    response = api.client.get(
        f"/api/v1/sectors/{setup.sector_id}/property-management", headers=api.headers()
    )

    assert response.status_code == 200
    assert_matches_response(response.json(), "listSectorPropertyManagement", 200)
