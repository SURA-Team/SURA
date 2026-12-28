"""Filtro `sectorType` de `GET /job-titles` pelos setores que listam o cargo (TASK-ORG-017).

Usa a ligacao real do `org-api` (servico, repositorios em memoria compartilhados e a lista
de cargos de cada setor da TASK-ORG-010). Os nomes citam o criterio de aceite da
TASK-ORG-017 que comprovam (CA1 a CA5). Base do filtro: os setores ATIVOS que listam o
cargo (decisao de Guilherme Fischer em 2026-10-22).
"""

from __future__ import annotations

import pytest
from structure_integration_support import IntegrationContext

URL = "/api/v1/job-titles"


def _list(integ: IntegrationContext, **params):
    return integ.client.get(URL, params=params, headers=integ.headers)


def _names(response) -> list[str]:
    return [item["name"] for item in response.json()["data"]["items"]]


@pytest.fixture
def catalog(integ: IntegrationContext) -> dict[str, str]:
    """Recepção (operacional) lista Recepcionista e Gerente; Financeiro (administrativo)
    lista Analista e Gerente; Auxiliar não está em nenhum setor."""

    ids = {
        name: integ.create_job_title(name)["id"]
        for name in ("Recepcionista", "Gerente", "Analista", "Auxiliar")
    }
    reception = integ.create_sector("Recepção", type="operational")["id"]
    finance = integ.create_sector("Financeiro", type="administrative")["id"]
    assert (
        integ.replace_sector_job_titles(
            reception, [ids["Recepcionista"], ids["Gerente"]]
        ).status_code
        == 200
    )
    assert (
        integ.replace_sector_job_titles(
            finance, [ids["Analista"], ids["Gerente"]]
        ).status_code
        == 200
    )
    ids["sector:reception"] = reception
    ids["sector:finance"] = finance
    return ids


def test_CA1_ComSectorTypeDevolveSoOsCargosListadosPorSetorDoTipo(
    integ: IntegrationContext, catalog: dict[str, str]
) -> None:
    response = _list(integ, sectorType="operational")

    assert response.status_code == 200
    assert _names(response) == ["Gerente", "Recepcionista"]
    assert _names(_list(integ, sectorType="support")) == []


def test_CA2_CargoEmSetoresDeDoisTiposApareceNosDoisFiltrosUmaVezEmCada(
    integ: IntegrationContext, catalog: dict[str, str]
) -> None:
    operational = _names(_list(integ, sectorType="operational"))
    administrative = _names(_list(integ, sectorType="administrative"))

    assert operational.count("Gerente") == 1
    assert administrative == ["Analista", "Gerente"]


def test_CA3_SemSectorTypeDevolveOsCargosDeTodosOsTiposComoAntes(
    integ: IntegrationContext, catalog: dict[str, str]
) -> None:
    response = _list(integ)

    # Inclui o cargo que nenhum setor lista.
    assert _names(response) == ["Analista", "Auxiliar", "Gerente", "Recepcionista"]
    assert response.json()["data"]["pagination"]["totalItems"] == 4


def test_CA4_FiltroCombinadoComBuscaSituacaoOrdenacaoEPaginacao(
    integ: IntegrationContext, catalog: dict[str, str]
) -> None:
    first = _list(integ, sectorType="operational", pageSize=1, sortOrder="desc")
    second = _list(
        integ, sectorType="operational", pageSize=1, page=2, sortOrder="desc"
    )

    assert _names(first) == ["Recepcionista"]
    assert _names(second) == ["Gerente"]
    assert first.json()["data"]["pagination"] == {
        "page": 1,
        "pageSize": 1,
        "totalItems": 2,
        "totalPages": 2,
    }
    searched = _list(integ, sectorType="operational", search="ger")
    assert _names(searched) == ["Gerente"]
    assert searched.json()["data"]["pagination"]["totalItems"] == 1

    assert integ.inactivate_job_title(catalog["Recepcionista"]).status_code == 200
    assert _names(_list(integ, sectorType="operational")) == ["Gerente"]
    inactive = _list(integ, sectorType="operational", status="inactive")
    assert _names(inactive) == ["Recepcionista"]
    assert inactive.json()["data"]["pagination"]["totalItems"] == 1


@pytest.mark.parametrize("value", ["hotel", "", "OPERATIONAL"])
def test_CA5_SectorTypeForaDosValoresDeSectorTypeRetorna400(
    integ: IntegrationContext, value: str
) -> None:
    response = _list(integ, sectorType=value)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_SetorInativoNaoEntraNaBaseDoFiltro(
    integ: IntegrationContext, catalog: dict[str, str]
) -> None:
    assert integ.inactivate_sector(catalog["sector:finance"]).status_code == 200

    assert _names(_list(integ, sectorType="administrative")) == []
    assert _names(_list(integ, sectorType="operational")) == [
        "Gerente",
        "Recepcionista",
    ]


def test_PaginaAlemDaUltimaComFiltroDevolveAUltimaDoResultadoFiltrado(
    integ: IntegrationContext, catalog: dict[str, str]
) -> None:
    response = _list(integ, sectorType="administrative", pageSize=1, page=9)

    assert _names(response) == ["Gerente"]
    assert response.json()["data"]["pagination"]["page"] == 2
