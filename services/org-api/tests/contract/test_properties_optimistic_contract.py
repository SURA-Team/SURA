"""Contrato HTTP do controle otimista de propriedade (TASK-ORG-002, ADR-017).

Os testes usam o `raw_client`, que nao completa o `If-Match`, para exercitar o header.
"""

from __future__ import annotations

import pytest
from property_contract_support import (
    ADMIN_TOKEN,
    READER_TOKEN,
    ContractContext,
    property_update_body,
)

PRECONDITION_FAILED_ERROR = {
    "code": "PRECONDITION_FAILED",
    "message": "O registro foi alterado por outra pessoa. Recarregue e tente novamente.",
    "details": {},
}


def _url(property_id: str, suffix: str = "") -> str:
    return f"/api/v1/properties/{property_id}{suffix}"


def _headers(api: ContractContext, if_match: str | None, token: str = ADMIN_TOKEN) -> dict[str, str]:
    headers = api.headers(token)
    if if_match is not None:
        headers["If-Match"] = if_match
    return headers


def test_DetalheDevolveOEtagComAVersaoAtual(api: ContractContext) -> None:
    created = api.create()

    response = api.raw_client.get(_url(created["id"]), headers=api.headers())

    assert response.status_code == 200
    assert response.headers["ETag"] == '"v1"'


def test_EdicaoEInativacaoDevolvemOEtagDaNovaVersao(api: ContractContext) -> None:
    created = api.create()

    edited = api.raw_client.put(
        _url(created["id"]),
        json=property_update_body(city="Londrina"),
        headers=_headers(api, '"v1"'),
    )
    inactivated = api.raw_client.post(
        _url(created["id"], "/inactivate"), headers=_headers(api, edited.headers["ETag"])
    )

    assert edited.status_code == 200
    assert edited.headers["ETag"] == '"v2"'
    assert inactivated.status_code == 200
    assert inactivated.headers["ETag"] == '"v3"'


def test_EtagMudaDepoisDaEdicaoEODetalheAcompanha(api: ContractContext) -> None:
    created = api.create()
    api.raw_client.put(
        _url(created["id"]),
        json=property_update_body(city="Londrina"),
        headers=_headers(api, '"v1"'),
    )

    detail = api.raw_client.get(_url(created["id"]), headers=api.headers())

    assert detail.headers["ETag"] == '"v2"'
    assert detail.json()["data"]["city"] == "Londrina"


def test_EdicaoSemIfMatchRetorna428ComPreconditionRequired(api: ContractContext) -> None:
    created = api.create()

    response = api.raw_client.put(
        _url(created["id"]), json=property_update_body(city="Londrina"), headers=api.headers()
    )

    assert response.status_code == 428
    assert response.json() == {
        "success": False,
        "error": {
            "code": "PRECONDITION_REQUIRED",
            "message": "Informe a versão do registro no header If-Match.",
            "details": {},
        },
    }
    assert api.repository.get_by_id(created["id"]).data.city == "Curitiba"


def test_InativacaoSemIfMatchRetorna428(api: ContractContext) -> None:
    created = api.create()

    response = api.raw_client.post(_url(created["id"], "/inactivate"), headers=api.headers())

    assert response.status_code == 428
    assert response.json()["error"]["code"] == "PRECONDITION_REQUIRED"
    assert api.repository.get_by_id(created["id"]).status.value == "active"


def test_EdicaoComIfMatchDesatualizadoRetorna412ENadaMuda(api: ContractContext) -> None:
    created = api.create()
    api.raw_client.put(
        _url(created["id"]),
        json=property_update_body(city="Londrina"),
        headers=_headers(api, '"v1"'),
    )

    response = api.raw_client.put(
        _url(created["id"]),
        json=property_update_body(city="Maringa"),
        headers=_headers(api, '"v1"'),
    )

    assert response.status_code == 412
    assert response.json() == {"success": False, "error": PRECONDITION_FAILED_ERROR}
    stored = api.repository.get_by_id(created["id"])
    assert (stored.version, stored.data.city) == (2, "Londrina")


def test_DuasTelasComAMesmaLeituraASegundaFalhaEAPrimeiraPermanece(api: ContractContext) -> None:
    created = api.create()
    etag = api.raw_client.get(_url(created["id"]), headers=api.headers()).headers["ETag"]

    first = api.raw_client.put(
        _url(created["id"]),
        json=property_update_body(city="Londrina"),
        headers=_headers(api, etag),
    )
    second = api.raw_client.put(
        _url(created["id"]),
        json=property_update_body(city="Maringa"),
        headers=_headers(api, etag),
    )

    assert (first.status_code, second.status_code) == (200, 412)
    assert api.repository.get_by_id(created["id"]).data.city == "Londrina"


def test_InativacaoComIfMatchDesatualizadoRetorna412(api: ContractContext) -> None:
    created = api.create()
    api.raw_client.put(
        _url(created["id"]),
        json=property_update_body(city="Londrina"),
        headers=_headers(api, '"v1"'),
    )

    response = api.raw_client.post(
        _url(created["id"], "/inactivate"), headers=_headers(api, '"v1"')
    )

    assert response.status_code == 412
    assert api.repository.get_by_id(created["id"]).status.value == "active"


@pytest.mark.parametrize("if_match", ["v1", '"1"', '"v0"', '"v99"', "*", 'W/"v1"', '"abc"'])
def test_IfMatchForaDoFormatoOuInventadoRetorna412(api: ContractContext, if_match: str) -> None:
    created = api.create()

    response = api.raw_client.put(
        _url(created["id"]),
        json=property_update_body(city="Londrina"),
        headers=_headers(api, if_match),
    )

    assert response.status_code == 412
    assert api.repository.get_by_id(created["id"]).version == 1


def test_CorpoInvalidoRetorna400AntesDoIfMatch(api: ContractContext) -> None:
    created = api.create()

    response = api.raw_client.put(
        _url(created["id"]), json={"name": ""}, headers=api.headers()
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_SemPermissaoRetorna403MesmoSemIfMatch(api: ContractContext) -> None:
    created = api.create()

    response = api.raw_client.put(
        _url(created["id"]),
        json=property_update_body(),
        headers=api.headers(READER_TOKEN),
    )

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {
        "requiredPermission": "structures.properties.update"
    }


def test_PropriedadeInexistenteRetorna404ComIfMatch(api: ContractContext) -> None:
    response = api.raw_client.put(
        _url("property-x"), json=property_update_body(), headers=_headers(api, '"v1"')
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PROPERTY_NOT_FOUND"


def test_CadastroEListagemNaoExigemIfMatchENaoMudamAVersao(api: ContractContext) -> None:
    created = api.create()

    listing = api.raw_client.get("/api/v1/properties", headers=api.headers())

    assert listing.status_code == 200
    assert api.repository.get_by_id(created["id"]).version == 1
