"""Contrato HTTP do cadastro de propriedades ajustado as decisoes do MVP (TASK-ORG-014).

Responsavel e situacao obrigatorios (`RN-ORG-198`), cadastro sem propriedade inativa
(`RN-ORG-199`) e codigo interno gerado pelo sistema (`RN-ORG-02`).
"""

from __future__ import annotations

import pytest
from property_contract_support import (
    ContractContext,
    property_body,
    property_update_body,
)


def _post(api: ContractContext, body: dict) -> object:
    return api.client.post("/api/v1/properties", json=body, headers=api.headers())


@pytest.mark.parametrize("field", ["managerId", "status"])
def test_CadastroSemCampoObrigatorioRetorna400(api: ContractContext, field: str) -> None:
    body = property_body()
    del body[field]

    response = _post(api, body)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": field}
    assert api.repository.list_selectable() == ()


def test_CadastroInativoRetorna400MesmoComPermissaoDeEdicao(api: ContractContext) -> None:
    """O token de administrador tem `structures.properties.update`."""

    response = _post(api, property_body(status="inactive"))

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "status"}
    assert "inactive" not in response.text
    assert api.audit.list_events() == []


@pytest.mark.parametrize("status", ["active", "implementation"])
def test_CadastroCriaComASituacaoInformada(api: ContractContext, status: str) -> None:
    response = _post(api, property_body(status=status))

    assert response.status_code == 201
    assert response.json()["data"]["status"] == status


def test_CadastrosSeguidosRecebemCodigosSequenciais(api: ContractContext) -> None:
    first = api.create()
    second = api.create(document="11222333000181")

    assert first["code"] == "PRO-0001"
    assert second["code"] == "PRO-0002"


def test_CadastroComCodeRetorna400SemEcoarOValor(api: ContractContext) -> None:
    response = _post(api, property_body(code="PRO-0099"))

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "code"}
    assert "PRO-0099" not in response.text


def test_EdicaoComCodeRetorna400ENaoAlteraOCodigo(api: ContractContext) -> None:
    created = api.create()

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(code="PRO-0099"),
        headers=api.headers(),
    )
    detail = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "code"}
    assert detail.json()["data"]["code"] == "PRO-0001"


def test_DetalheEListagemDevolvemOCodigo(api: ContractContext) -> None:
    created = api.create()

    detail = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())
    listing = api.client.get("/api/v1/properties", headers=api.headers())

    assert detail.json()["data"]["code"] == "PRO-0001"
    assert [item["code"] for item in listing.json()["data"]["items"]] == ["PRO-0001"]


def test_CodigoNaoMudaNaEdicaoNemNaInativacao(api: ContractContext) -> None:
    created = api.create()

    edited = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(name="Hotel Centro"),
        headers=api.headers(),
    )
    inactive = api.client.post(
        f"/api/v1/properties/{created['id']}/inactivate",
        headers=api.headers(),
    )

    assert edited.status_code == 200
    assert edited.json()["data"]["code"] == "PRO-0001"
    assert inactive.status_code == 200
    assert inactive.json()["data"]["code"] == "PRO-0001"
