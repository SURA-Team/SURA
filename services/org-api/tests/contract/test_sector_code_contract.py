"""Contrato HTTP do codigo interno do setor (TASK-ORG-019, `RN-ORG-66`)."""

from __future__ import annotations

from typing import Any

import pytest
from property_contract_support import ContractContext


def _create(api: ContractContext, name: str) -> dict[str, Any]:
    response = api.client.post(
        "/api/v1/sectors",
        json={"name": name, "type": "operational", "jobTitleIds": []},
        headers=api.headers(),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def _put(api: ContractContext, sector_id: str, if_match: str, **body: Any):
    return api.client.put(
        f"/api/v1/sectors/{sector_id}",
        json={"name": "Recepção e Concierge", "type": "operational", **body},
        headers={**api.headers(), "If-Match": if_match},
    )


def test_SetorCriadoRecebeSet0001EOSeguinteOProximoNumero(api: ContractContext) -> None:
    first = _create(api, "Recepção")
    second = _create(api, "Governança")

    assert first["code"] == "SET-0001"
    assert second["code"] == "SET-0002"


@pytest.mark.parametrize("code", ["SET-0099", "", None])
def test_CodeNaEntradaDoCadastroRetorna400SemDevolverOValor(
    api: ContractContext, code: object
) -> None:
    response = api.client.post(
        "/api/v1/sectors",
        json={"name": "Recepção", "type": "operational", "jobTitleIds": [], "code": code},
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "SET-0099" not in response.text


def test_CodeNaEntradaDaEdicaoRetorna400ENaoMudaOSetor(api: ContractContext) -> None:
    created = _create(api, "Recepção")

    response = _put(api, created["id"], '"v1"', code="SET-0099")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "SET-0099" not in response.text
    detail = api.client.get(f"/api/v1/sectors/{created['id']}", headers=api.headers())
    assert detail.json()["data"]["code"] == "SET-0001"
    assert detail.headers["ETag"] == '"v1"'


def test_CadastroDetalheListagemEEdicaoDevolvemOCode(api: ContractContext) -> None:
    created = _create(api, "Recepção")

    detail = api.client.get(f"/api/v1/sectors/{created['id']}", headers=api.headers())
    listing = api.client.get("/api/v1/sectors", headers=api.headers())
    edited = _put(api, created["id"], '"v1"', name="Recepção e Concierge")

    assert created["code"] == "SET-0001"
    assert detail.json()["data"]["code"] == "SET-0001"
    assert [item["code"] for item in listing.json()["data"]["items"]] == ["SET-0001"]
    assert edited.status_code == 200, edited.text
    assert edited.json()["data"]["code"] == "SET-0001"


def test_CodeNaoMudaNaEdicaoNemNaInativacao(api: ContractContext) -> None:
    created = _create(api, "Recepção")

    edited = _put(api, created["id"], '"v1"', name="Reservas", type="support")
    inactivated = api.client.post(
        f"/api/v1/sectors/{created['id']}/inactivate",
        headers={**api.headers(), "If-Match": edited.headers["ETag"]},
    )
    detail = api.client.get(f"/api/v1/sectors/{created['id']}", headers=api.headers())

    assert inactivated.status_code == 200, inactivated.text
    assert edited.json()["data"]["code"] == "SET-0001"
    assert inactivated.json()["data"]["code"] == "SET-0001"
    assert detail.json()["data"]["code"] == "SET-0001"
    assert detail.json()["data"]["status"] == "inactive"
