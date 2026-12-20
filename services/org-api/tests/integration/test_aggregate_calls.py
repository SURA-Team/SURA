"""Sem consulta por item ao Servico de Usuarios (SPEC-011, T041; SC-002)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from property_contract_support import ContractContext, contract_context
from property_sector_contract_support import OTHER_DOCUMENT, add_job_title, setup_sector


@pytest.fixture
def api() -> Iterator[ContractContext]:
    yield from contract_context()


def test_PaginasEListasFazemUmaConsultaCada(api) -> None:
    setup = setup_sector(api)
    other = api.create(name="Hotel Litoral", document=OTHER_DOCUMENT)["id"]
    api.counter.counts = {setup.property_id: 1, other: 1}
    for number in range(3):
        add_job_title(
            api, setup.sector_id, f"jt-{number}", f"Cargo {number}", f"CAR-000{number + 1}"
        )
    api.aggregates.calls.clear()
    api.counter.calls.clear()
    api.managers.lookup_calls.clear()
    api.sector_link_counts.calls.clear()

    api.client.get("/api/v1/properties", headers=api.headers())
    assert [kind for kind, _, _ in api.aggregates.calls] == ["properties"]
    assert len(api.counter.calls) == 1

    api.aggregates.calls.clear()
    api.client.get(f"/api/v1/sectors/{setup.sector_id}/job-titles", headers=api.headers())
    assert [kind for kind, _, _ in api.aggregates.calls] == ["counts"]

    api.client.get(
        f"/api/v1/sectors/{setup.sector_id}/property-management", headers=api.headers()
    )
    assert len(api.sector_link_counts.calls) == 1
