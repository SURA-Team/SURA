"""Exportação do relatório de setores em CSV.

TASK-ORG-003, conforme a operação `exportSectorsReport` do contrato. O formato do arquivo
(BOM, delimitador, aspas) tem testes próprios em `tests/unit/test_CsvReport.py`.
"""

from __future__ import annotations

from typing import Any

from property_contract_support import SCOPED_TOKEN, ContractContext

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.audit import AuditAction, AuditCategory
from org_api.domain.property import PropertyType

UTF8_BOM = b"\xef\xbb\xbf"


def _create(api: ContractContext, name: str, sector_type: str = "operational") -> dict[str, Any]:
    response = api.client.post(
        "/api/v1/sectors",
        json={"name": name, "type": sector_type},
        headers=api.headers(),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def _lines(content: bytes) -> list[str]:
    return content.decode("utf-8-sig").split("\r\n")[:-1]


def test_RelatorioComecaComBomEUsaOsCabecalhosDoContrato(api: ContractContext) -> None:
    _create(api, "Recepção")

    response = api.client.get("/api/v1/sectors/report", headers=api.headers())

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert response.content[:3] == UTF8_BOM
    assert _lines(response.content)[0] == "Setor;Tipo;Presença;Propriedades;Colaboradores;Status"
    assert _lines(response.content)[1] == "Recepção;Operacional;;0;0;Ativo"


def test_NomeDoArquivoSegueOPadraoDoContrato(api: ContractContext) -> None:
    response = api.client.get("/api/v1/sectors/report", headers=api.headers())

    disposition = response.headers["content-disposition"]
    assert disposition.startswith('attachment; filename="relatorio-setores-')
    assert disposition.endswith('.csv"')


def test_PresencaVemDosVinculosPorTipoDePropriedade(api: ContractContext) -> None:
    reception = _create(api, "Recepção")
    finance = _create(api, "Financeiro", "administrative")
    api.type_sectors.replace(PropertyType.HOTEL, (reception["id"],), 1, NO_HISTORY)
    api.type_sectors.replace(PropertyType.HEADQUARTERS, (finance["id"], reception["id"]), 1, NO_HISTORY)

    response = api.client.get("/api/v1/sectors/report", headers=api.headers())

    assert _lines(response.content)[1:] == [
        "Financeiro;Administrativo;Sedes;0;0;Ativo",
        "Recepção;Operacional;Hotéis, Sedes;0;0;Ativo",
    ]


def test_FiltrosSaoOsMesmosDaListagem(api: ContractContext) -> None:
    _create(api, "Recepção")
    _create(api, "Financeiro", "administrative")

    response = api.client.get(
        "/api/v1/sectors/report", params={"type": "administrative"}, headers=api.headers()
    )

    assert _lines(response.content)[1:] == ["Financeiro;Administrativo;;0;0;Ativo"]


def test_NomeComPontoEVirgulaEAspasVaiEntreAspas(api: ContractContext) -> None:
    _create(api, 'Eventos; "VIP"')

    response = api.client.get("/api/v1/sectors/report", headers=api.headers())

    assert _lines(response.content)[1] == '"Eventos; ""VIP""";Operacional;;0;0;Ativo'


def _properties_column(content: bytes) -> dict[str, str]:
    """Coluna Propriedades de cada setor do CSV, pelo nome do setor."""

    return {line.split(";")[0]: line.split(";")[3] for line in _lines(content)[1:]}


def _hotels_and_headquarters(api: ContractContext) -> tuple[dict[str, Any], ...]:
    """Recepção em hotéis e sedes, Financeiro só em sedes, Cozinha sem vínculo.

    Dois hotéis ativos, uma sede ativa e um hotel inativo, que não conta.
    """

    reception = _create(api, "Recepção")
    finance = _create(api, "Financeiro", "administrative")
    kitchen = _create(api, "Cozinha")
    api.create(name="Hotel Centro", document="46905193000120")
    api.create(name="Hotel Praia", document="11222333000181")
    api.create(name="Sede Curitiba", document="11444777000161", type="headquarters")
    closed = api.create(name="Hotel Antigo", document="45723174000110")
    api.client.post(
        f"/api/v1/properties/{closed['id']}/inactivate", json={}, headers=api.headers()
    )
    api.type_sectors.replace(PropertyType.HOTEL, (reception["id"],), 1, NO_HISTORY)
    api.type_sectors.replace(PropertyType.HEADQUARTERS, (finance["id"], reception["id"]), 1, NO_HISTORY)

    return reception, finance, kitchen


def test_PropriedadesTrazOMesmoPropertiesCountDoGetSector(api: ContractContext) -> None:
    sectors = _hotels_and_headquarters(api)

    response = api.client.get("/api/v1/sectors/report", headers=api.headers())

    column = _properties_column(response.content)
    expected = {
        sector["name"]: str(
            api.client.get(f"/api/v1/sectors/{sector['id']}", headers=api.headers()).json()[
                "data"
            ]["propertiesCount"]
        )
        for sector in sectors
    }
    assert column == expected
    assert column == {"Cozinha": "0", "Financeiro": "1", "Recepção": "3"}


def test_NenhumaLinhaTrazPropriedadesVazia(api: ContractContext) -> None:
    _hotels_and_headquarters(api)
    _create(api, "Inativo")

    response = api.client.get(
        "/api/v1/sectors/report", params={"status": "active"}, headers=api.headers()
    )

    assert all(value.isdigit() for value in _properties_column(response.content).values())


def test_FiltrosNaoMudamAColunaPropriedades(api: ContractContext) -> None:
    _hotels_and_headquarters(api)
    full = _properties_column(
        api.client.get("/api/v1/sectors/report", headers=api.headers()).content
    )

    for params in (
        {"type": "operational"},
        {"search": "rece"},
        {"presence": "headquarters"},
        {"status": "active"},
    ):
        response = api.client.get("/api/v1/sectors/report", params=params, headers=api.headers())
        filtered = _properties_column(response.content)

        assert filtered, params
        assert filtered == {name: full[name] for name in filtered}, params


def test_SemPermissaoRetorna403EmJsonSemGerarEvento(api: ContractContext) -> None:
    response = api.client.get("/api/v1/sectors/report", headers=api.headers(SCOPED_TOKEN))

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {"requiredPermission": "structures.sectors.read"}
    # Nenhuma exportacao: so o acesso negado e auditado (TASK-AUTH-028).
    assert [event.action for event in api.audit.list_events()] == [AuditAction.ACCESS_FORBIDDEN]


def test_ParametroInvalidoRetorna400EmJson(api: ContractContext) -> None:
    for params in ({"type": "inexistente"}, {"page": "1"}):
        response = api.client.get("/api/v1/sectors/report", params=params, headers=api.headers())

        assert response.status_code == 400, params
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_ExportacaoGeraEventoDeSegurancaComFiltrosELinhas(api: ContractContext) -> None:
    _create(api, "Recepção")
    before = len(api.audit.list_events())

    api.client.get("/api/v1/sectors/report", params={"search": "rece"}, headers=api.headers())

    event = api.audit.list_events()[before]
    assert event.action is AuditAction.SECTORS_REPORT_EXPORTED
    assert event.category is AuditCategory.SECURITY
    assert event.user_id == "admin-1"
    assert event.metadata == {"filters": {"search": "rece"}, "rowCount": 1}
