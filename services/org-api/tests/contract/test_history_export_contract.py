"""Exportacao em CSV do historico do setor na propriedade (SPEC-012, T034).

Cenario 2.6 (FR-005, D9; ADR-018): o arquivo inteiro ou nenhum, com a auditoria antes do
primeiro byte.
"""

from __future__ import annotations

import csv
import io
from collections.abc import Iterator, Sequence
from dataclasses import replace
from datetime import timedelta
from typing import Any

import httpx
import pytest
from contract_schema import assert_matches_response, operation
from fastapi.testclient import TestClient
from history_reading_support import (
    EXPORT,
    NOW,
    HistoryReading,
    automatic_change,
    history_reading,
)

from org_api.api import dependencies
from org_api.api.dependencies import get_audit_trail, get_history_reader
from org_api.application import history_service
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.audit import AuditCategory, AuditEvent
from org_api.domain.history import FieldChange, HistoryAction, HistoryActor
from org_api.infrastructure.repositories import InMemoryHistoryRepository
from org_api.main import app

PAIR = "listPropertySectorHistory"
HEADER = [
    "Data e hora",
    "Ação",
    "Quem alterou",
    "Campo",
    "Valor anterior",
    "Novo valor",
    "Motivo",
]


@pytest.fixture
def reading() -> Iterator[HistoryReading]:
    yield from history_reading()


def _export(
    reading: HistoryReading, params: Sequence[tuple[str, str]] = (), profile: str = "SE"
) -> httpx.Response:
    return reading.get(reading.url(EXPORT), params, profile)


def _rows(response: httpx.Response) -> list[list[str]]:
    assert response.status_code == 200, response.text
    content = response.content.decode("utf-8-sig")
    header, *rows = csv.reader(io.StringIO(content, newline=""), delimiter=";")
    assert header == HEADER

    return rows


def _events(reading: HistoryReading) -> list[AuditEvent]:
    return [
        event
        for event in reading.ctx.audit.list_events()
        if event.action.value == "PropertySectorHistoryExported"
    ]


def test_ArquivoTemOsCabecalhosEAsColunasDoContrato(reading: HistoryReading) -> None:
    reading.record(
        reading.entry(
            "listSectorHistory",
            "do-setor",
            changes=(
                FieldChange("name", "Recepção", "Lobby; térreo"),
                FieldChange("type", "administrative", "operational"),
            ),
            reason="Reforma",
        ),
        automatic_change(reading, PAIR, "do-par"),
        reading.entry(PAIR, "de-outra", property_id=reading.other.property_id),
    )

    response = _export(reading)

    assert response.headers["Content-Type"] == "text/csv; charset=utf-8"
    disposition = response.headers["Content-Disposition"]
    assert disposition.startswith('attachment; filename="historico-setor-recepcao-')
    assert disposition.endswith('.csv"')
    assert response.content.startswith(b"\xef\xbb\xbf")
    example = operation(EXPORT)["responses"]["200"]["content"]["text/csv; charset=utf-8"]
    assert example["example"].splitlines()[0] == ";".join(HEADER)
    unavailable = "Nome indisponível no momento"
    assert _rows(response) == [
        [
            "14/12/2026 10:00",
            "Troca de responsáveis",
            unavailable,
            "Responsáveis",
            "Paulo Lima",
            f"{unavailable}, Paulo Lima",
            "",
        ],
        [
            "14/12/2026 10:00",
            "Edição",
            "Marina Souza",
            "Nome do setor",
            "Recepção",
            "Lobby; térreo",
            "Reforma",
        ],
        [
            "14/12/2026 10:00",
            "Edição",
            "Marina Souza",
            "Tipo do setor",
            "Administrativo",
            "Operacional",
            "Reforma",
        ],
    ]


def test_SemItensTrazSoOCabecalho(reading: HistoryReading) -> None:
    assert _rows(_export(reading)) == []
    assert _events(reading)[0].metadata == {"filters": {}, "rowCount": 0}


def test_FiltrosSaoOsDaConsulta(reading: HistoryReading) -> None:
    reading.record_many(PAIR, 4)
    reading.record(
        reading.entry(
            PAIR, "criado", action=HistoryAction.CREATED, occurred_at=NOW + timedelta(minutes=2)
        )
    )
    params = [
        ("occurredFrom", "2026-12-14T10:02:00-03:00"),
        ("occurredTo", "2026-12-14T13:03:00Z"),
        ("action", "updated"),
    ]

    rows = _rows(_export(reading, params))
    listed = reading.get(reading.url(PAIR), params).json()["data"]["items"]

    assert [row[0] for row in rows] == ["14/12/2026 10:03", "14/12/2026 10:02"]
    assert len(rows) == len(listed)


def test_MaisDeUmBlocoNaoPerdeNemRepeteItemDoMesmoInstante(
    reading: HistoryReading, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(history_service, "EXPORT_BLOCK_SIZE", 3)
    # Quantidade com resto e multipla do bloco; metade dos itens no mesmo instante.
    for total in (10, 12):
        reading.history = InMemoryHistoryRepository()
        reading.record(
            *(
                reading.entry(
                    PAIR,
                    f"item-{number}",
                    changes=(FieldChange("name", f"antes {number}", f"depois {number}"),),
                    occurred_at=NOW + timedelta(minutes=max(0, number - total // 2)),
                )
                for number in range(total)
            )
        )

        rows = _rows(_export(reading))

        assert [row[4] for row in rows] == [f"antes {n}" for n in range(total - 1, -1, -1)]


def test_AcimaDoTetoRecusaSemArquivoNemEvento(
    reading: HistoryReading, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = replace(dependencies.get_org_settings(), history_export_max_items=3)
    monkeypatch.setattr(dependencies, "get_org_settings", lambda: settings)
    reading.record_many(PAIR, 4)

    refused = _export(reading)

    assert refused.status_code == 400
    assert refused.headers["Content-Type"] == "application/json"
    error = refused.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"reason": "export_limit_exceeded"}
    assert_matches_response(refused.json(), EXPORT, 400)
    assert _events(reading) == []
    # O teto conta os itens do filtro, e ele proprio ainda passa.
    allowed = [("occurredFrom", (NOW + timedelta(minutes=2)).isoformat())]
    assert len(_rows(_export(reading, allowed))) == 3


def test_EventoTemOsFiltrosEAQuantidadeDeLinhas(reading: HistoryReading) -> None:
    changes = (FieldChange("name", "a", "b"), FieldChange("type", "operational", None))
    reading.record(
        reading.entry(PAIR, "dois-campos", changes=changes),
        reading.entry(PAIR, "sem-campos"),
        reading.entry(PAIR, "outra-acao", action=HistoryAction.CREATED),
    )
    params = [
        ("occurredFrom", "2026-12-14T10:00:00-03:00"),
        ("occurredTo", "2026-12-14T13:00:00Z"),
        ("action", "updated"),
    ]

    response = _export(reading, params, profile="PR")

    [event] = _events(reading)
    assert len(_rows(response)) == 3
    assert event.metadata == {
        "filters": {
            "occurredFrom": "2026-12-14T10:00:00-03:00",
            "occurredTo": "2026-12-14T13:00:00+00:00",
            "action": ["updated"],
        },
        "rowCount": 3,
    }
    assert event.category is AuditCategory.SECURITY
    assert event.user_id == "user-p1-recepcao"
    assert event.correlation_id
    assert reading.own.property_id in event.resource_id
    assert reading.own.sector_id in event.resource_id
    # O evento nao leva nome de pessoa nem valor alterado.
    assert "Marina" not in str(event)


def _quiet_client() -> TestClient:
    """Devolve a resposta 500 em vez de levantar o erro do servidor."""

    return TestClient(app, raise_server_exceptions=False)


def test_EventoSaiAntesDoPrimeiroByteESemEleNaoHaArquivo(reading: HistoryReading) -> None:
    class BrokenTrail:
        def record(self, event: AuditEvent) -> None:
            raise RuntimeError("trilha indisponivel")

    reading.record_many(PAIR, 2)
    app.dependency_overrides[get_audit_trail] = BrokenTrail

    response = _quiet_client().get(
        reading.url(EXPORT), headers={"Authorization": "Bearer SE"}
    )

    assert response.status_code == 500
    assert "Content-Disposition" not in response.headers


def test_FalhaNoPrimeiroBlocoViraErroSemEvento(reading: HistoryReading) -> None:
    class BrokenReader(InMemoryHistoryRepository):
        def read_block(self, *args: Any, **kwargs: Any) -> Any:
            raise RuntimeError("banco indisponivel")

    broken = BrokenReader()
    broken.append(None, [reading.entry(PAIR, "item")])
    app.dependency_overrides[get_history_reader] = lambda: broken

    response = _quiet_client().get(
        reading.url(EXPORT), headers={"Authorization": "Bearer SE"}
    )

    assert response.status_code == 500
    assert "Content-Disposition" not in response.headers
    assert _events(reading) == []


def test_FormulaENeutralizada(reading: HistoryReading) -> None:
    reading.record(
        reading.entry(
            PAIR,
            "item",
            changes=(FieldChange("name", "=HYPERLINK(1)", "@cmd"),),
            actor=HistoryActor("user-1", "+Ana"),
            reason="-1",
        )
    )

    [row] = _rows(_export(reading))

    assert row[2:] == ["'+Ana", "Nome do setor", "'=HYPERLINK(1)", "'@cmd", "'-1"]


def test_NomeDoSetorNaoQuebraOCabecalho(reading: HistoryReading) -> None:
    repository = reading.ctx.sector_repository
    sector = repository.get_by_id(reading.own.sector_id)
    assert sector is not None
    renamed = replace(sector, name='Spa"; filename="x.exe', version=sector.version + 1)
    repository.save(renamed, NO_HISTORY)

    disposition = _export(reading).headers["Content-Disposition"]

    assert disposition.startswith('attachment; filename="historico-setor-spa-filename-x-exe-')
    assert disposition.count('"') == 2


def test_PaginaNaoEParametroDaExportacao(reading: HistoryReading) -> None:
    response = _export(reading, [("page", "1")])

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "page"}
