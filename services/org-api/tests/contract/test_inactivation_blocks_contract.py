"""As seis operacoes de inativacao e de retirada, com e sem impedimento (SPEC-010, T025).

Cenarios 1.7 e 1.8 e FR-006. Os impedimentos de cada operacao estao nos arquivos dela.
"""

from __future__ import annotations

import pytest
from inactivation_blocks_support import OPERATIONS, VERSIONED_OPERATIONS, request
from structure_integration_support import IntegrationContext


@pytest.mark.parametrize("name", OPERATIONS)
def test_SemImpedimentoAOperacaoEConcluida(integ: IntegrationContext, name: str) -> None:
    """Cenario 1.7."""

    operation = OPERATIONS[name](integ)
    before = operation.state()

    response = request(integ, operation, operation.etag)

    assert response.status_code == operation.success_status, response.text
    assert operation.state() != before


@pytest.mark.parametrize("name", OPERATIONS)
def test_TodaRecusaTrazAsContagensZeradasENaoAlteraORegistro(
    integ: IntegrationContext, name: str
) -> None:
    """Cenario 1.8 e FR-006: so o impedimento tem valor; o resto aparece com zero."""

    operation = OPERATIONS[name](integ)
    operation.block()
    before = operation.state()
    events = len(integ.audit.list_events())

    response = request(integ, operation, operation.etag)

    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == operation.blocked_code
    assert response.json()["error"]["details"] == operation.blocked_details
    assert operation.state() == before
    assert len(integ.audit.list_events()) == events


@pytest.mark.parametrize("name", VERSIONED_OPERATIONS)
@pytest.mark.parametrize(
    ("if_match", "status", "code"),
    [(None, 428, "PRECONDITION_REQUIRED"), ('"v9"', 412, "PRECONDITION_FAILED")],
)
def test_SemIfMatchOuComVersaoAntigaNadaMudaNemHaConsulta(
    integ: IntegrationContext, name: str, if_match: str | None, status: int, code: str
) -> None:
    """FR-006: o controle otimista vem antes da avaliacao dos impedimentos."""

    operation = OPERATIONS[name](integ)
    operation.block()
    before = operation.state()
    integ.users.requests.clear()

    response = request(integ, operation, if_match)

    assert (response.status_code, response.json()["error"]["code"]) == (status, code)
    assert operation.state() == before
    assert integ.users.requests == []
