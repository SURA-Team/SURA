"""`cancelPendingInvitations`: falha da Auth API, retomada e conflito da chave.

SPEC-010, cenario 2.5 e D5.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from pending_cancellations_support import Api, running_api


@pytest.fixture
def api() -> Iterator[Api]:
    with running_api() as api:
        yield api


def test_Cenario25_SemAAuthApiRetorna503ENenhumaSituacaoMuda(api: Api) -> None:
    before = api.statuses()
    api.revoker.failing = True

    response = api.cancel()

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert api.statuses() == before


def test_Cenario25_AMesmaChaveRetomaERepeteOResultado(api: Api) -> None:
    api.revoker.failing = True
    api.cancel()
    [(failed_user, failed_key, _)] = api.revoker.calls
    api.revoker.failing = False

    resumed = api.cancel()
    repeated = api.cancel()

    assert resumed.status_code == repeated.status_code == 200
    assert resumed.json() == repeated.json()
    assert resumed.json()["data"]["cancelledCount"] == 2
    # A revogacao retomada usa a mesma `Idempotency-Key`, e a repeticao nao revoga de novo.
    assert api.revoker.calls[1][:2] == (failed_user, failed_key)
    assert len(api.revoker.calls) == 3


@pytest.mark.parametrize(
    "changes",
    [
        {"reason": "sector_inactivated"},
        {
            "origin": {
                "operation": "inactivateProperty",
                "resourceType": "property",
                "resourceId": "property-2",
            }
        },
    ],
    ids=["outro-motivo", "outra-origem"],
)
def test_Cenario25_AMesmaChaveComOutroConteudoRetorna409(api: Api, changes: dict) -> None:
    api.cancel()
    before = api.statuses()

    response = api.cancel(targets=[{"propertyIds": ["property-2"]}], **changes)

    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "IDEMPOTENCY_KEY_CONFLICT"
    assert error["message"] == "A chave da operação já foi usada com outro conteúdo."
    assert api.statuses() == before


def test_D27_AMesmaChaveComOutrosAlvosNaoConflita(api: Api) -> None:
    """So o motivo e a origem sao conferidos; a quantidade soma as chamadas da chave."""

    assert api.cancel().json()["data"]["cancelledCount"] == 2

    response = api.cancel(targets=[{"propertyIds": ["property-2"]}])

    assert response.status_code == 200
    assert response.json()["data"]["cancelledCount"] == 3


def test_OutraOperacaoDepoisDeConcluidaDevolveZero(api: Api) -> None:
    api.cancel()

    response = api.cancel(operationKey="outra-operacao")

    assert response.status_code == 200
    assert response.json()["data"] == {"operationKey": "outra-operacao", "cancelledCount": 0}
