"""Exportação do relatório de setores em CSV.

TASK-ORG-003, conforme a operação `exportSectorsReport` do contrato. O formato do arquivo
(BOM, delimitador, aspas) tem testes próprios em `tests/unit/test_CsvReport.py`.
"""

from __future__ import annotations

from typing import Any

from property_contract_support import SCOPED_TOKEN, ContractContext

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
    assert _lines(response.content)[1] == "Recepção;Operacional;;;0;Ativo"


def test_NomeDoArquivoSegueOPadraoDoContrato(api: ContractContext) -> None:
    response = api.client.get("/api/v1/sectors/report", headers=api.headers())

    disposition = response.headers["content-disposition"]
    assert disposition.startswith('attachment; filename="relatorio-setores-')
    assert disposition.endswith('.csv"')


def test_PresencaVemDosVinculosPorTipoDePropriedade(api: ContractContext) -> None:
    reception = _create(api, "Recepção")
    finance = _create(api, "Financeiro", "administrative")
    api.type_sectors.replace(PropertyType.HOTEL, (reception["id"],), 1)
    api.type_sectors.replace(PropertyType.HEADQUARTERS, (finance["id"], reception["id"]), 1)

    response = api.client.get("/api/v1/sectors/report", headers=api.headers())

    assert _lines(response.content)[1:] == [
        "Financeiro;Administrativo;Sedes;;0;Ativo",
        "Recepção;Operacional;Hotéis, Sedes;;0;Ativo",
    ]


def test_FiltrosSaoOsMesmosDaListagem(api: ContractContext) -> None:
    _create(api, "Recepção")
    _create(api, "Financeiro", "administrative")

    response = api.client.get(
        "/api/v1/sectors/report", params={"type": "administrative"}, headers=api.headers()
    )

    assert _lines(response.content)[1:] == ["Financeiro;Administrativo;;;0;Ativo"]


def test_NomeComPontoEVirgulaEAspasVaiEntreAspas(api: ContractContext) -> None:
    _create(api, 'Eventos; "VIP"')

    response = api.client.get("/api/v1/sectors/report", headers=api.headers())

    assert _lines(response.content)[1] == '"Eventos; ""VIP""";Operacional;;;0;Ativo'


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
