"""Busca, filtros, situacao, ordenacao e paginacao da listagem de setores.

TASK-ORG-011 e FEAT-ORG-007, conforme a operacao `listSectors` do contrato.
"""

from __future__ import annotations

from typing import Any

from property_contract_support import ContractContext

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import PropertyType


def _create(api: ContractContext, name: str, sector_type: str = "operational") -> dict[str, Any]:
    response = api.client.post(
        "/api/v1/sectors",
        json={"name": name, "type": sector_type},
        headers=api.headers(),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def _inactivate(api: ContractContext, sector_id: str) -> None:
    detail = api.client.get(f"/api/v1/sectors/{sector_id}", headers=api.headers())
    headers = {**api.headers(), "If-Match": detail.headers["ETag"]}
    response = api.client.post(f"/api/v1/sectors/{sector_id}/inactivate", headers=headers)

    assert response.status_code == 200, response.text


def _list(api: ContractContext, **params: Any) -> dict[str, Any]:
    response = api.client.get("/api/v1/sectors", params=params, headers=api.headers())

    assert response.status_code == 200, response.text
    return response.json()["data"]


def _names(data: dict[str, Any]) -> list[str]:
    return [item["name"] for item in data["items"]]


def test_BuscaPorNomeNaoDiferenciaMaiusculasNemAcentos(api: ContractContext) -> None:
    _create(api, "Recepção")
    _create(api, "Governança")

    assert _names(_list(api, search="RECEPCAO")) == ["Recepção"]
    assert _names(_list(api, search="governanca")) == ["Governança"]
    assert _names(_list(api, search="ç")) == ["Governança", "Recepção"]


def test_BuscaTrataPorcentoEUnderlineComoTexto(api: ContractContext) -> None:
    _create(api, "TI 100%")
    _create(api, "Recepção")

    assert _names(_list(api, search="%")) == ["TI 100%"]
    assert _names(_list(api, search="_")) == []


def test_SemFiltroDeSituacaoOsInativosNaoSaem(api: ContractContext) -> None:
    _create(api, "Recepção")
    inactive = _create(api, "Cozinha")
    _inactivate(api, inactive["id"])

    assert _names(_list(api)) == ["Recepção"]


def test_ComFiltroInativoSoOsInativosSaem(api: ContractContext) -> None:
    _create(api, "Recepção")
    inactive = _create(api, "Cozinha")
    _inactivate(api, inactive["id"])

    assert _names(_list(api, status="inactive")) == ["Cozinha"]
    assert _names(_list(api, status="active")) == ["Recepção"]


def test_ComStatusAllAtivosEInativosSaemComOTotalDosDois(api: ContractContext) -> None:
    """"Todas", o padrao da lista do aplicativo (DEC-012; SPEC-006, D1)."""

    _create(api, "Recepção")
    inactive = _create(api, "Governança")
    _inactivate(api, inactive["id"])

    data = _list(api, status="all")

    assert _names(data) == ["Governança", "Recepção"]
    assert data["pagination"]["totalItems"] == 2
    assert {item["status"] for item in data["items"]} == {"active", "inactive"}
    assert _names(_list(api)) == ["Recepção"]


def test_StatusForaDoFiltroRetorna400NoCampoStatus(api: ContractContext) -> None:
    response = api.client.get(
        "/api/v1/sectors", params={"status": "todos"}, headers=api.headers()
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"]["field"] == "status"


def test_FiltroDeTipo(api: ContractContext) -> None:
    _create(api, "Recepção", "operational")
    _create(api, "Financeiro", "administrative")
    _create(api, "Manutenção", "support")

    assert _names(_list(api, type="administrative")) == ["Financeiro"]
    assert _names(_list(api, type="support")) == ["Manutenção"]


def test_OrdenaPorNomeAscendentePorPadraoEPodeInverter(api: ContractContext) -> None:
    for name in ("Cozinha", "Almoxarifado", "Recepção"):
        _create(api, name)

    assert _names(_list(api)) == ["Almoxarifado", "Cozinha", "Recepção"]
    assert _names(_list(api, sortOrder="desc")) == ["Recepção", "Cozinha", "Almoxarifado"]


def test_OrdenaPorDataDeCriacao(api: ContractContext) -> None:
    _create(api, "Zeladoria")
    _create(api, "Almoxarifado")

    assert _names(_list(api, sortBy="createdAt")) == ["Zeladoria", "Almoxarifado"]
    assert _names(_list(api, sortBy="createdAt", sortOrder="desc")) == [
        "Almoxarifado",
        "Zeladoria",
    ]


def test_RespostaInformaPaginaTamanhoTotalDeItensETotalDePaginas(api: ContractContext) -> None:
    for index in range(5):
        _create(api, f"Setor {index}")

    pagination = _list(api, page=2, pageSize=2)["pagination"]

    assert pagination == {"page": 2, "pageSize": 2, "totalItems": 5, "totalPages": 3}


def test_PaginaAlemDaUltimaDevolveAUltimaPagina(api: ContractContext) -> None:
    for index in range(5):
        _create(api, f"Setor {index}")

    data = _list(api, page=9, pageSize=2)

    assert _names(data) == ["Setor 4"]
    assert data["pagination"]["page"] == 3


def test_ParametroDesconhecidoOuInvalidoRetorna400ComValidationError(api: ContractContext) -> None:
    for params in ({"foo": "1"}, {"sortBy": "type"}, {"status": "ativo"}, {"type": "outro"}):
        response = api.client.get("/api/v1/sectors", params=params, headers=api.headers())

        assert response.status_code == 400, params
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_FiltroDePresencaTrazOsSetoresVinculadosAoTipoDePropriedade(
    api: ContractContext,
) -> None:
    reception = _create(api, "Recepção")
    finance = _create(api, "Financeiro", "administrative")
    _create(api, "Cozinha")
    api.type_sectors.replace(PropertyType.HOTEL, (reception["id"],), 1, NO_HISTORY)
    api.type_sectors.replace(PropertyType.HEADQUARTERS, (finance["id"], reception["id"]), 1, NO_HISTORY)

    assert _names(_list(api, presence="hotels")) == ["Recepção"]
    assert _names(_list(api, presence="headquarters")) == ["Financeiro", "Recepção"]


def test_FiltroDePresencaSemSetorVinculadoNaoDevolveNada(api: ContractContext) -> None:
    _create(api, "Recepção")

    data = _list(api, presence="hotels")

    assert data["items"] == []
    assert data["pagination"] == {"page": 1, "pageSize": 20, "totalItems": 0, "totalPages": 0}


def test_FiltroDePresencaSeCombinaComBuscaETipo(api: ContractContext) -> None:
    reception = _create(api, "Recepção")
    finance = _create(api, "Financeiro", "administrative")
    api.type_sectors.replace(PropertyType.HOTEL, (reception["id"], finance["id"]), 1, NO_HISTORY)

    assert _names(_list(api, presence="hotels", type="administrative")) == ["Financeiro"]
    assert _names(_list(api, presence="hotels", search="recepcao")) == ["Recepção"]
