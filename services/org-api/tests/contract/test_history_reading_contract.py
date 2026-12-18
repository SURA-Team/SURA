"""Consultar e exportar nao criam item no historico (SPEC-012, T031).

Cenario 2.5 (FR-009, RN-ORG-153).
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from history_reading_support import (
    EXPORT,
    LISTINGS,
    MISSING,
    OPERATIONS,
    HistoryReading,
    automatic_change,
    history_reading,
)


@pytest.fixture
def reading() -> Iterator[HistoryReading]:
    yield from history_reading()


def test_ConsultarEExportarNaoCriamItem(reading: HistoryReading) -> None:
    for operation in LISTINGS:
        reading.record(automatic_change(reading, operation, f"item-{operation}"))
    recorded = list(reading.history.entries)
    # Os repositorios de escrita gravam no historico do contexto.
    written = list(reading.ctx.history.entries)
    reading.ctx.history_names.calls.clear()
    structure = f"/api/v1/properties/{reading.own.property_id}"

    for operation in OPERATIONS:
        for profile in ("SE", "PR", "NO"):
            reading.get(reading.url(operation), profile=profile)
        reading.get(reading.url(operation), [("page", "0"), ("action", "invalida")])
        reading.get(reading.url(operation, MISSING, MISSING, MISSING))
    assert reading.get(structure).status_code == 200
    assert reading.get("/api/v1/properties").status_code == 200

    assert list(reading.history.entries) == recorded
    assert list(reading.ctx.history.entries) == written
    assert reading.ctx.history_names.calls == []


def test_ExportarDuasVezesDevolveOMesmoArquivo(reading: HistoryReading) -> None:
    reading.record(automatic_change(reading, EXPORT, "item"))

    first = reading.get(reading.url(EXPORT))
    second = reading.get(reading.url(EXPORT))

    assert first.status_code == 200
    assert first.content == second.content


def test_AlteracaoFeitaPelaApiApareceNaConsulta(reading: HistoryReading) -> None:
    """A escrita e a leitura usam o mesmo historico: o cadastro aparece na consulta."""

    reading.history = reading.ctx.history

    response = reading.get(reading.url("listPropertyHistory"))

    assert [item["action"] for item in response.json()["data"]["items"]] == ["created"]
