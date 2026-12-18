"""Autorizacao das cinco operacoes do historico (SPEC-012, T030; ADR-007).

Cenarios 2.4 e 2.7 (FR-006, SC-003; DEC-016, q1): sem alcance, a resposta e o mesmo 403
para o registro de outra propriedade e para o identificador que nao existe.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from contract_schema import assert_matches_response
from history_reading_support import (
    EXPORT,
    MISSING,
    OPERATIONS,
    HistoryReading,
    history_reading,
)

from org_api.domain.audit import AuditAction

OF_PROPERTY = ("listPropertyHistory", "listPropertySectorHistory", EXPORT)
WITHOUT_PROPERTY = ("listSectorHistory", "listJobTitleHistory")


@pytest.fixture
def reading() -> Iterator[HistoryReading]:
    yield from history_reading()


def _assert_forbidden(reading: HistoryReading, operation: str, url: str, profile: str) -> None:
    response = reading.get(url, profile=profile)

    assert response.status_code == 403, response.text
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert_matches_response(response.json(), operation, 403)


@pytest.mark.parametrize("operation", OPERATIONS)
def test_SemAPermissaoRetorna403ExistaOuNao(reading: HistoryReading, operation: str) -> None:
    missing = reading.url(
        operation, property_id=MISSING, sector_id=MISSING, job_title_id=MISSING
    )

    existing_response = reading.get(reading.url(operation), profile="NO")
    missing_response = reading.get(missing, profile="NO")

    _assert_forbidden(reading, operation, reading.url(operation), "NO")
    assert missing_response.status_code == 403
    assert missing_response.json()["error"] == existing_response.json()["error"]
    assert reading.links.calls == []


@pytest.mark.parametrize("operation", OPERATIONS)
def test_SemTokenRetorna401(reading: HistoryReading, operation: str) -> None:
    response = reading.ctx.raw_client.get(reading.url(operation))

    assert response.status_code == 401
    assert_matches_response(response.json(), operation, 401)


@pytest.mark.parametrize("operation", OF_PROPERTY)
def test_ComEscopoRespondeNaPropriaPropriedade(reading: HistoryReading, operation: str) -> None:
    assert reading.get(reading.url(operation), profile="PR").status_code == 200
    assert reading.links.calls == ["user-p1-recepcao"]


@pytest.mark.parametrize("operation", OF_PROPERTY)
@pytest.mark.parametrize("profile", ["PR", "SV"])
def test_ComEscopoOutraPropriedadeEInexistenteDaoOMesmo403(
    reading: HistoryReading, operation: str, profile: str
) -> None:
    urls = [
        reading.url(operation, property_id=reading.other.property_id),
        reading.url(operation, property_id=MISSING),
        reading.url(operation, property_id=MISSING, sector_id=MISSING),
    ]

    for url in urls:
        _assert_forbidden(reading, operation, url, profile)
    assert len({str(reading.get(url, profile=profile).json()["error"]) for url in urls}) == 1


@pytest.mark.parametrize("operation", OF_PROPERTY)
def test_SoComEscopoESemVinculoRetorna403(reading: HistoryReading, operation: str) -> None:
    _assert_forbidden(reading, operation, reading.url(operation), "SV")


@pytest.mark.parametrize("operation", WITHOUT_PROPERTY)
@pytest.mark.parametrize("profile", ["PR", "SV"])
def test_SetorECargoExigemAPermissaoSemEscopo(
    reading: HistoryReading, operation: str, profile: str
) -> None:
    # O vinculo nao muda a resposta, entao nao e consultado nem derruba a recusa.
    reading.links.unavailable = True

    _assert_forbidden(reading, operation, reading.url(operation), profile)
    missing = reading.url(operation, sector_id=MISSING, job_title_id=MISSING)
    _assert_forbidden(reading, operation, missing, profile)
    assert reading.links.calls == []


@pytest.mark.parametrize("operation", OPERATIONS)
@pytest.mark.parametrize("profile", ["SE", "AM"])
def test_SemEscopoAlcancaTudoSemConsultarOVinculo(
    reading: HistoryReading, operation: str, profile: str
) -> None:
    reading.links.unavailable = True

    for property_id in (reading.own.property_id, reading.other.property_id):
        url = reading.url(operation, property_id=property_id)
        assert reading.get(url, profile=profile).status_code == 200
    assert reading.links.calls == []


@pytest.mark.parametrize("operation", OF_PROPERTY)
def test_VinculoIndisponivelRetorna503(reading: HistoryReading, operation: str) -> None:
    reading.links.unavailable = True

    response = reading.get(reading.url(operation), profile="PR")

    assert response.status_code == 503
    assert_matches_response(response.json(), operation, 503)


def test_ExportacaoRecusadaNaoGeraEventoDeExportacao(reading: HistoryReading) -> None:
    reading.get(reading.url(EXPORT), profile="NO")
    reading.get(reading.url(EXPORT, property_id=reading.other.property_id), profile="PR")
    reading.get(reading.url(EXPORT, sector_id=MISSING))

    # A recusa e auditada como em toda operacao; o evento da exportacao nao sai.
    actions = {event.action for event in reading.ctx.audit.list_events()}
    assert AuditAction.ACCESS_FORBIDDEN in actions
    assert AuditAction.PROPERTY_SECTOR_HISTORY_EXPORTED not in actions
