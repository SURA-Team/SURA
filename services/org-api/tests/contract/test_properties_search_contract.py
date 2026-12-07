"""Busca, filtros, situacao, ordenacao e paginacao da listagem de propriedades.

TASK-ORG-011 e FEAT-ORG-007, conforme a operacao `listProperties` do contrato.
"""

from __future__ import annotations

from typing import Any

import pytest
from property_contract_support import ContractContext

# CNPJs com digito verificador valido, um por propriedade criada (SPEC-021).
_CNPJS = ["00000000000191", "00000000000272", "00000000000353", "00000000000434", "00000000000515"]


def _list(api: ContractContext, **params: Any) -> dict[str, Any]:
    response = api.client.get("/api/v1/properties", params=params, headers=api.headers())

    assert response.status_code == 200, response.text
    return response.json()["data"]


def _names(data: dict[str, Any]) -> list[str]:
    return [item["name"] for item in data["items"]]


def _inactivate(api: ContractContext, property_id: str) -> None:
    response = api.client.post(
        f"/api/v1/properties/{property_id}/inactivate", headers=api.headers()
    )

    assert response.status_code == 200, response.text


def test_BuscaPorCnpjEncontraAPropriedadeComESemAMascara(api: ContractContext) -> None:
    api.create(name="Hotel Centro", document="46905193000120")
    api.create(name="Hotel Praia", document="11222333000181")

    assert _names(_list(api, search="46905193000120")) == ["Hotel Centro"]
    assert _names(_list(api, search="46.905.193/0001-20")) == ["Hotel Centro"]
    assert _names(_list(api, search="46.905.193")) == ["Hotel Centro"]


def test_BuscaPorNomeNaoDiferenciaMaiusculasNemAcentos(api: ContractContext) -> None:
    api.create(name="Hotel São João", document="46905193000120")
    api.create(name="Hotel Praia", document="11222333000181")

    assert _names(_list(api, search="SAO JOAO")) == ["Hotel São João"]
    assert _names(_list(api, search="são joão")) == ["Hotel São João"]
    assert _names(_list(api, search="hotel")) == ["Hotel Praia", "Hotel São João"]


def test_TextoComLetrasNaoEncontraPropriedadesPeloNumeroDoCnpj(api: ContractContext) -> None:
    api.create(name="Hotel Centro", document="22222222000191")

    assert _names(_list(api, search="Hotel 2")) == []


def test_BuscaTrataPorcentoEUnderlineComoTexto(api: ContractContext) -> None:
    api.create(name="Hotel 50% Praia", document="46905193000120")
    api.create(name="Hotel Centro", document="11222333000181")

    assert _names(_list(api, search="%")) == ["Hotel 50% Praia"]
    assert _names(_list(api, search="_")) == []


def test_SemFiltroDeSituacaoAsInativasNaoSaem(api: ContractContext) -> None:
    api.create(name="Hotel Ativo", document="46905193000120")
    inactive = api.create(name="Hotel Inativo", document="11222333000181")
    _inactivate(api, inactive["id"])

    assert _names(_list(api)) == ["Hotel Ativo"]


def test_ComFiltroInativaSoAsInativasSaem(api: ContractContext) -> None:
    api.create(name="Hotel Ativo", document="46905193000120")
    inactive = api.create(name="Hotel Inativo", document="11222333000181")
    _inactivate(api, inactive["id"])

    assert _names(_list(api, status="inactive")) == ["Hotel Inativo"]


def test_FiltroDeSituacaoEmImplantacaoSoTrazEssas(api: ContractContext) -> None:
    api.create(name="Hotel Ativo", document="46905193000120", status="active")
    api.create(name="Hotel Novo", document="11222333000181", status="implementation")

    assert _names(_list(api, status="implementation")) == ["Hotel Novo"]
    assert _names(_list(api)) == ["Hotel Ativo", "Hotel Novo"]


def test_FiltroDeTipoERegiao(api: ContractContext) -> None:
    api.create(name="Hotel Sul", document="46905193000120", stateCode="PR")
    api.create(
        name="Sede Sudeste", document="11222333000181", type="headquarters", stateCode="SP"
    )

    assert _names(_list(api, type="headquarters")) == ["Sede Sudeste"]
    assert _names(_list(api, region="south")) == ["Hotel Sul"]
    assert _names(_list(api, region="southeast")) == ["Sede Sudeste"]
    assert _names(_list(api, region="north")) == []


# Uma UF de cada regiao (decisao DOC-060): a regiao vem sempre da UF, pelo servidor.
REGION_SAMPLES = [
    ("AM", "north", "12345678000195"),
    ("BA", "northeast", "46905193000120"),
    ("GO", "center_west", "11222333000181"),
    ("SP", "southeast", "11444777000161"),
    ("PR", "south", "27865757000102"),
]


def test_RegiaoEDerivadaDaUfNaListaENoDetalheEFiltraUmaRegiaoPorVez(
    api: ContractContext,
) -> None:
    ids = {}
    for state_code, region, document in REGION_SAMPLES:
        created = api.create(name=f"Hotel {state_code}", document=document, stateCode=state_code)
        ids[region] = created["id"]

    listed = {item["stateCode"]: item["region"] for item in _list(api)["items"]}
    assert listed == {state_code: region for state_code, region, _ in REGION_SAMPLES}

    for state_code, region, _ in REGION_SAMPLES:
        assert _names(_list(api, region=region)) == [f"Hotel {state_code}"]
        detail = api.client.get(f"/api/v1/properties/{ids[region]}", headers=api.headers())
        assert detail.json()["data"]["region"] == region


@pytest.mark.parametrize("region", ["midwest", "inexistente", "SOUTH", "south,north", ""])
def test_RegiaoForaDoVocabularioRetorna400ValidationError(
    api: ContractContext, region: str
) -> None:
    response = api.client.get(
        "/api/v1/properties", params={"region": region}, headers=api.headers()
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert region not in response.text or region == ""


def test_OrdenaPorNomeAscendentePorPadraoEPodeInverter(api: ContractContext) -> None:
    api.create(name="Hotel B", document="46905193000120")
    api.create(name="Hotel A", document="11222333000181")
    api.create(name="Hotel C", document="22333444000181")

    assert _names(_list(api)) == ["Hotel A", "Hotel B", "Hotel C"]
    assert _names(_list(api, sortOrder="desc")) == ["Hotel C", "Hotel B", "Hotel A"]


def test_OrdenaPorDataDeCriacao(api: ContractContext) -> None:
    api.create(name="Hotel Z", document="46905193000120")
    api.create(name="Hotel A", document="11222333000181")

    assert _names(_list(api, sortBy="createdAt")) == ["Hotel Z", "Hotel A"]
    assert _names(_list(api, sortBy="createdAt", sortOrder="desc")) == ["Hotel A", "Hotel Z"]


def test_RespostaInformaPaginaTamanhoTotalDeItensETotalDePaginas(api: ContractContext) -> None:
    for index in range(5):
        api.create(name=f"Hotel {index}", document=_CNPJS[index])

    pagination = _list(api, page=2, pageSize=2)["pagination"]

    assert pagination == {"page": 2, "pageSize": 2, "totalItems": 5, "totalPages": 3}


def test_PaginaAlemDaUltimaDevolveAUltimaPagina(api: ContractContext) -> None:
    for index in range(5):
        api.create(name=f"Hotel {index}", document=_CNPJS[index])

    data = _list(api, page=9, pageSize=2)

    assert _names(data) == ["Hotel 4"]
    assert data["pagination"]["page"] == 3


def test_ParametroDesconhecidoRetorna400ComValidationError(api: ContractContext) -> None:
    for params in ({"foo": "1"}, {"sortBy": "city"}, {"status": "ativo"}, {"type": "casa"}):
        response = api.client.get("/api/v1/properties", params=params, headers=api.headers())

        assert response.status_code == 400, params
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"
