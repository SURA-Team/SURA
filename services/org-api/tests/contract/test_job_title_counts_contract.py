"""`listJobTitles` e `getJobTitle` com os numeros da SPEC-011, contra o contrato (T010)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from contract_schema import assert_matches_response, assert_matches_schema
from job_title_counts_support import job_title_counts_context


@pytest.fixture
def api() -> Iterator:
    yield from job_title_counts_context()


def test_1_1_e_1_3_ListaTrazIndicadoresEVinculadosPorCargo(api) -> None:
    filled = api.create("Camareira")
    api.create("Gerente")
    api.users.counts = {filled: (4, 1)}

    body = api.listing()

    assert_matches_response(body, "listJobTitles", 200)
    assert_matches_schema(body["data"]["indicators"], "JobTitleIndicators")
    assert [item["collaboratorsCount"] for item in body["data"]["items"]] == [4, 0]


@pytest.mark.parametrize("mode", ["ok", "down", "scoped"])
def test_1_4_a_1_6_DetalheSegueOContrato(api, mode: str) -> None:
    job_title_id = api.create("Camareira")
    api.users.users[job_title_id] = [("u-1", "Ana", "property-1")]
    api.users.mode = mode

    body = api.detail(job_title_id)

    assert_matches_response(body, "getJobTitle", 200)
    if body["data"].get("linkedUsers") is not None:
        assert_matches_schema(body["data"]["linkedUsers"], "JobTitleLinkedUsers")
