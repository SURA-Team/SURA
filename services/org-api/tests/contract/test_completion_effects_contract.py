"""`effects.cancelledInvitationsCount` na conclusao das cinco operacoes (SPEC-010, T039; D19).

Cenario 2.4: o aplicativo le da resposta a quantidade de convites cancelados.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from inactivation_blocks_support import OPERATIONS, request
from structure_integration_support import IntegrationContext, integration_context

CANCELLING = [name for name in OPERATIONS if name != "deleteJobTitle"]


@pytest.fixture
def integ() -> Iterator[IntegrationContext]:
    yield from integration_context()


def _get(integ: IntegrationContext, path: str) -> dict[str, Any]:
    response = integ.client.get(
        f"/api/v1{path.removesuffix('/inactivate')}", headers=integ.headers
    )
    assert response.status_code == 200, response.text

    return response.json()


@pytest.mark.parametrize("cancelled", [0, 3])
@pytest.mark.parametrize("name", CANCELLING)
def test_Cenario24_AResposta200TrazAQuantidadeRecebida(
    integ: IntegrationContext, name: str, cancelled: int
) -> None:
    operation = OPERATIONS[name](integ)
    integ.users.pending_invitations = cancelled

    response = request(integ, operation, operation.etag)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"success", "data", "effects"}
    assert body["success"] is True
    assert body["effects"] == {"cancelledInvitationsCount": cancelled}


READ_ONLY_AGGREGATES = ("collaboratorsCount", "propertiesCount", "linkedUsers")


@pytest.mark.parametrize("name", CANCELLING)
def test_D19_DataEOMesmoDaLeituraQueNaoTrazEffects(integ: IntegrationContext, name: str) -> None:
    operation = OPERATIONS[name](integ)

    completed = request(integ, operation, operation.etag).json()
    read = _get(integ, operation.path)

    # Os numeros da SPEC-011 vem so nas leituras, pelo contrato.
    expected = {
        field: value
        for field, value in read["data"].items()
        if field in completed["data"] or field not in READ_ONLY_AGGREGATES
    }
    assert completed["data"] == expected
    assert "effects" not in read


def test_D19_ASubstituicaoQueSoAcrescentaTrazZero(integ: IntegrationContext) -> None:
    sector_id = integ.create_sector()["id"]
    job_title_id = integ.create_job_title("Recepcionista")["id"]
    integ.users.pending_invitations = 5

    by_type = integ.replace_type_sectors("hotel", [sector_id])
    by_sector = integ.replace_sector_job_titles(sector_id, [job_title_id])

    for response in (by_type, by_sector):
        assert response.status_code == 200
        assert response.json()["effects"] == {"cancelledInvitationsCount": 0}
    assert integ.users.cancellations == []


def test_D19_AReativacaoNaoTrazEffects(integ: IntegrationContext) -> None:
    sector_id = integ.create_sector()["id"]
    assert integ.inactivate_sector(sector_id).status_code == 200

    response = integ.client.post(
        f"/api/v1/sectors/{sector_id}/activate", headers={**integ.headers, "If-Match": '"v2"'}
    )

    assert response.status_code == 200
    assert "effects" not in response.json()
