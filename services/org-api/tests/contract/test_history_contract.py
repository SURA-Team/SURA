"""As quatro consultas do historico, conferidas com o contrato oficial (SPEC-012, T029).

Cenarios 2.1, 2.2 e 2.3 (FR-004, FR-014; DEC-016, q7).
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import pytest
from contract_schema import assert_matches_response, operation, resolve
from history_reading_support import (
    EXPORT,
    JOB_TITLE_ID,
    LISTINGS,
    MISSING,
    NOW,
    OPERATIONS,
    HistoryReading,
    automatic_change,
    history_reading,
    item_ids,
)
from sura_common.contract_testing import assert_matches_contract

from org_api.api.schemas.history import HistoryExportQuery, HistoryListQuery
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.history import FieldChange, HistoryAction


@pytest.fixture
def reading() -> Iterator[HistoryReading]:
    yield from history_reading()


def _iso(minutes: int) -> str:
    return (NOW + timedelta(minutes=minutes)).isoformat()


@pytest.mark.parametrize("operation_id", LISTINGS)
def test_ItensSeguemOContratoDoMaisNovoAoMaisAntigo(
    reading: HistoryReading, operation_id: str
) -> None:
    reading.record(
        reading.entry(operation_id, "cadastro", action=HistoryAction.CREATED),
        reading.entry(
            operation_id,
            "edicao",
            changes=(FieldChange("name", "Recepção", "Recepção Central"),),
            occurred_at=NOW + timedelta(minutes=5),
        ),
        # O mesmo instante do cadastro, gravado depois: vem antes dele.
        automatic_change(reading, operation_id, "efeito"),
    )

    response = reading.get(reading.url(operation_id))

    assert item_ids(response) == ["edicao", "efeito", "cadastro"]
    body = response.json()
    assert_matches_response(body, operation_id, 200)
    assert body["data"]["pagination"] == {
        "page": 1,
        "pageSize": 20,
        "totalItems": 3,
        "totalPages": 1,
    }
    assert body["data"]["items"][0] == {
        "id": "edicao",
        "occurredAt": "2026-12-14T13:05:00Z",
        "action": "updated",
        "actor": {"id": "user-010", "name": "Marina Souza"},
        "changes": [
            {"field": "name", "previousValue": "Recepção", "newValue": "Recepção Central"}
        ],
        "reason": None,
    }
    effect = body["data"]["items"][1]
    assert effect["origin"] == "userTransferred"
    assert effect["actor"] == {"id": "user-099", "name": None}
    assert effect["changes"][0]["newReferences"] == [
        {"id": "user-010", "name": None},
        {"id": "user-021", "name": "Paulo Lima"},
    ]
    # Quem era o principal vem gravado no item (D17).
    assert effect["changes"][0]["previousPrimaryId"] == "user-021"
    assert effect["changes"][0]["newPrimaryId"] == "user-010"


@pytest.mark.parametrize("operation_id", LISTINGS)
def test_LeituraNaoConsultaOServicoDeUsuarios(
    reading: HistoryReading, operation_id: str
) -> None:
    reading.record(automatic_change(reading, operation_id, "efeito"))
    reading.ctx.managers.lookup_calls.clear()
    reading.ctx.managers.available = False
    reading.ctx.history_names.calls.clear()

    assert item_ids(reading.get(reading.url(operation_id))) == ["efeito"]
    assert reading.ctx.managers.lookup_calls == []
    assert reading.ctx.history_names.calls == []
    assert reading.links.calls == []


@pytest.mark.parametrize("operation_id", LISTINGS)
def test_PaginasNaoRepetemNemPerdemItemDoMesmoInstante(
    reading: HistoryReading, operation_id: str
) -> None:
    reading.record(*(reading.entry(operation_id, f"item-{number}") for number in range(7)))

    pages = [
        item_ids(reading.get(reading.url(operation_id), [("page", str(page)), ("pageSize", "3")]))
        for page in (1, 2, 3)
    ]

    assert pages == [["item-6", "item-5", "item-4"], ["item-3", "item-2", "item-1"], ["item-0"]]
    # Alem da ultima, vem a ultima, com o numero dela (parametro `page` do contrato).
    beyond = reading.get(reading.url(operation_id), [("page", "9"), ("pageSize", "3")])
    assert item_ids(beyond) == ["item-0"]
    assert beyond.json()["data"]["pagination"]["page"] == 3


@pytest.mark.parametrize("operation_id", LISTINGS)
@pytest.mark.parametrize(
    ("params", "expected"),
    [
        # Os dois limites entram.
        ([("occurredFrom", _iso(2))], ["d", "c", "b"]),
        ([("occurredTo", _iso(2))], ["b", "a"]),
        ([("occurredFrom", _iso(2)), ("occurredTo", _iso(3))], ["c", "b"]),
        ([("occurredFrom", _iso(2)), ("occurredTo", _iso(2))], ["b"]),
        # O mesmo instante, em outro fuso.
        ([("occurredFrom", "2026-12-14T10:04:00-03:00")], ["d"]),
        ([("action", "linksChanged")], ["c"]),
        ([("action", "linksChanged"), ("action", "created"), ("action", "created")], ["c", "a"]),
        ([("action", "updated"), ("occurredFrom", _iso(3))], ["d"]),
        ([("action", "inactivated")], []),
    ],
)
def test_FiltrosDePeriodoEDeAcao(
    reading: HistoryReading,
    operation_id: str,
    params: list[tuple[str, str]],
    expected: list[str],
) -> None:
    actions = {
        "a": HistoryAction.CREATED,
        "b": HistoryAction.UPDATED,
        "c": HistoryAction.LINKS_CHANGED,
        "d": HistoryAction.UPDATED,
    }
    reading.record(
        *(
            reading.entry(
                operation_id, name, action=action, occurred_at=NOW + timedelta(minutes=minute)
            )
            for minute, (name, action) in enumerate(actions.items(), start=1)
        )
    )

    response = reading.get(reading.url(operation_id), params)

    assert item_ids(response) == expected
    assert_matches_response(response.json(), operation_id, 200)
    assert response.json()["data"]["pagination"]["totalItems"] == len(expected)


INVALID: dict[str, tuple[list[tuple[str, str]], str]] = {
    "periodo invertido": ([("occurredFrom", _iso(2)), ("occurredTo", _iso(1))], "occurredTo"),
    "inicio sem fuso": ([("occurredFrom", "2026-12-14T13:00:00")], "occurredFrom"),
    "fim sem fuso": ([("occurredTo", "2026-12-14T13:00:00")], "occurredTo"),
    "so a data": ([("occurredFrom", "2026-12-14")], "occurredFrom"),
    "segundos desde 1970": ([("occurredFrom", "1797253200")], "occurredFrom"),
    "data invalida": ([("occurredTo", "2026-13-40T13:00:00Z")], "occurredTo"),
    "data repetida": ([("occurredTo", _iso(1)), ("occurredTo", _iso(2))], "occurredTo"),
    "acao desconhecida": ([("action", "created"), ("action", "excluido")], "action"),
    "acao vazia": ([("action", "")], "action"),
    "parametro desconhecido": ([("userId", "user-010")], "userId"),
}


@pytest.mark.parametrize("operation_id", OPERATIONS)
@pytest.mark.parametrize("case", INVALID)
def test_ParametroInvalidoRetorna400SemOValor(
    reading: HistoryReading, operation_id: str, case: str
) -> None:
    params, field = INVALID[case]

    response = reading.get(reading.url(operation_id), params)

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": field}
    assert_matches_response(response.json(), operation_id, 400)


@pytest.mark.parametrize("operation_id", LISTINGS)
@pytest.mark.parametrize(
    ("name", "value"),
    [("page", "0"), ("page", "2147483648"), ("page", "x"), ("pageSize", "0"), ("pageSize", "101")],
)
def test_PaginaForaDoLimiteRetorna400(
    reading: HistoryReading, operation_id: str, name: str, value: str
) -> None:
    response = reading.get(reading.url(operation_id), [(name, value)])

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": name}


@pytest.mark.parametrize("operation_id", OPERATIONS)
def test_ParametrosSaoOsDoContrato(operation_id: str) -> None:
    declared = operation(operation_id)
    contract_names = {resolve(item)["name"] for item in declared["parameters"]}
    model: Any = HistoryExportQuery if operation_id == EXPORT else HistoryListQuery

    assert_matches_contract(model.model_fields, contract_names, declared, operation_id)


def test_RegistroInativoTemHistorico(reading: HistoryReading) -> None:
    ctx = reading.ctx
    property_, sector, job_title = (
        ctx.repository.get_by_id(reading.own.property_id),
        ctx.sector_repository.get_by_id(reading.own.sector_id),
        ctx.job_titles.get_by_id(JOB_TITLE_ID),
    )
    assert property_ and sector and job_title
    ctx.repository.inactivate(property_.inactivate(NOW), NO_HISTORY)
    ctx.sector_repository.save(sector.inactivated(NOW), NO_HISTORY)
    ctx.job_titles.save(job_title.inactivate(NOW), NO_HISTORY)

    for operation_id in LISTINGS:
        reading.record(reading.entry(operation_id, operation_id))
    for operation_id in LISTINGS:
        assert operation_id in item_ids(reading.get(reading.url(operation_id)))


@pytest.mark.parametrize(
    ("operation_id", "missing", "code"),
    [
        ("listPropertyHistory", {"property_id": MISSING}, "PROPERTY_NOT_FOUND"),
        ("listPropertySectorHistory", {"property_id": MISSING}, "PROPERTY_NOT_FOUND"),
        ("listPropertySectorHistory", {"sector_id": MISSING}, "SECTOR_NOT_FOUND"),
        (EXPORT, {"property_id": MISSING}, "PROPERTY_NOT_FOUND"),
        (EXPORT, {"sector_id": MISSING}, "SECTOR_NOT_FOUND"),
        ("listSectorHistory", {"sector_id": MISSING}, "SECTOR_NOT_FOUND"),
        ("listJobTitleHistory", {"job_title_id": MISSING}, "JOB_TITLE_NOT_FOUND"),
    ],
)
def test_RegistroInexistenteRetorna404(
    reading: HistoryReading, operation_id: str, missing: dict[str, str], code: str
) -> None:
    response = reading.get(reading.url(operation_id, **missing))

    assert response.status_code == 404
    assert response.json()["error"]["code"] == code
    assert_matches_response(response.json(), operation_id, 404)


@pytest.mark.parametrize("operation_id", ["listPropertySectorHistory", EXPORT])
def test_SetorForaDoTipoDaPropriedadeRetorna404(
    reading: HistoryReading, operation_id: str
) -> None:
    response = reading.get(reading.url(operation_id, sector_id=reading.unlinked_sector_id))

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "SECTOR_NOT_FOUND"


def test_CargoExcluidoRetorna404MesmoComItensGravados(reading: HistoryReading) -> None:
    reading.record(reading.entry("listJobTitleHistory", "item", job_title_id="jt-excluido"))

    response = reading.get(reading.url("listJobTitleHistory", job_title_id="jt-excluido"))

    assert response.status_code == 404


def test_SetorNaPropriedadeJuntaOsItensDoSetorESoOsDaquelePar(reading: HistoryReading) -> None:
    pair = "listPropertySectorHistory"
    reading.record(
        reading.entry("listSectorHistory", "do-setor"),
        reading.entry(pair, "do-par"),
        reading.entry(pair, "de-outra-propriedade", property_id=reading.other.property_id),
        reading.entry("listSectorHistory", "de-outro-setor", sector_id="sector-outro"),
        reading.entry("listPropertyHistory", "da-propriedade"),
        reading.entry("listJobTitleHistory", "do-cargo"),
    )

    assert item_ids(reading.get(reading.url(pair))) == ["do-par", "do-setor"]
    other = reading.url(pair, property_id=reading.other.property_id)
    assert item_ids(reading.get(other)) == ["de-outra-propriedade", "do-setor"]
    # O historico do setor nao traz as trocas feitas em cada propriedade.
    assert item_ids(reading.get(reading.url("listSectorHistory"))) == ["do-setor"]
