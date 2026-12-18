"""`history` em `getProperty` (SPEC-012, T053; ADR-035).

Cenarios 3.1 e 3.2 (FR-007, D10): ate 5 itens, do mais novo ao mais antigo, so para quem
pode consultar o historico daquela propriedade. Sem isso, o campo nao existe, e o detalhe
responde do mesmo jeito.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from contract_schema import assert_matches_schema
from history_reading_support import HistoryReading, automatic_change, history_reading
from property_contract_support import property_update_body

OPERATION = "listPropertyHistory"


@pytest.fixture
def reading() -> Iterator[HistoryReading]:
    yield from history_reading()


def _detail(
    reading: HistoryReading, property_id: str | None = None, profile: str = "SE"
) -> dict[str, Any]:
    url = f"/api/v1/properties/{property_id or reading.own.property_id}"
    response = reading.get(url, profile=profile)

    assert response.status_code == 200, response.text
    assert response.headers["ETag"]
    return response.json()["data"]


@pytest.mark.parametrize("profile", ["SE", "AM", "PR"])
def test_TrazOsCincoMaisRecentesDoMaisNovoAoMaisAntigo(
    reading: HistoryReading, profile: str
) -> None:
    reading.record_many(OPERATION, 7)
    reading.record(
        reading.entry("listPropertySectorHistory", "do-setor"),
        reading.entry(OPERATION, "de-outra", property_id=reading.other.property_id),
    )

    body = _detail(reading, profile=profile)

    assert [item["id"] for item in body["history"]] == [
        f"item-{number}" for number in (7, 6, 5, 4, 3)
    ]
    assert_matches_schema(body, "Property")


def test_ItemTemOMesmoFormatoDaConsulta(reading: HistoryReading) -> None:
    reading.record(automatic_change(reading, OPERATION, "efeito"))

    listed = reading.get(reading.url(OPERATION)).json()["data"]["items"]

    assert _detail(reading)["history"] == listed


def test_SemItensTrazListaVazia(reading: HistoryReading) -> None:
    assert _detail(reading)["history"] == []


def test_SemAPermissaoForaDoAlcanceOuSemVinculoOCampoNaoExiste(reading: HistoryReading) -> None:
    reading.record_many(OPERATION, 2)
    reading.record(reading.entry(OPERATION, "outra", property_id=reading.other.property_id))

    assert "history" not in _detail(reading, profile="NO")
    assert "history" not in _detail(reading, reading.other.property_id, profile="PR")
    assert "history" not in _detail(reading, profile="SV")


def test_VinculoIndisponivelOmiteOCampoSemDerrubarODetalhe(reading: HistoryReading) -> None:
    reading.record_many(OPERATION, 2)
    with_history = _detail(reading, profile="PR")
    reading.links.unavailable = True

    body = _detail(reading, profile="PR")

    assert "history" not in body
    assert body == {key: value for key, value in with_history.items() if key != "history"}


def test_PropriedadeInativaTemOCampo(reading: HistoryReading) -> None:
    reading.record_many(OPERATION, 1)
    response = reading.ctx.client.post(
        f"/api/v1/properties/{reading.own.property_id}/inactivate",
        headers={"Authorization": "Bearer SE"},
    )
    assert response.status_code == 200, response.text

    assert [item["id"] for item in _detail(reading)["history"]] == ["item-1"]


def test_ListagemERespostasDeAlteracaoNaoTemOCampo(reading: HistoryReading) -> None:
    reading.record_many(OPERATION, 2)
    headers = {"Authorization": "Bearer SE"}
    url = f"/api/v1/properties/{reading.own.property_id}"
    client = reading.ctx.client

    listing = client.get("/api/v1/properties", headers=headers).json()["data"]
    updated = client.put(url, json=property_update_body(name="Hotel Central"), headers=headers)
    inactivated = client.post(f"{url}/inactivate", headers=headers)

    assert len(listing["items"]) == 2
    assert all("history" not in item for item in listing["items"])
    for response in (updated, inactivated):
        assert response.status_code == 200, response.text
        assert "history" not in response.json()["data"]
