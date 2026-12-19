"""Contrato HTTP dos setores por tipo de propriedade (TASK-ORG-002, ADR-017)."""

from __future__ import annotations

import pytest
from property_type_contract_support import (
    INVALID_TOKEN,
    PASSWORD_CHANGE_TOKEN,
    READER_TOKEN,
    SCOPED_TOKEN,
    UNAVAILABLE_TOKEN,
    UPDATER_TOKEN,
    TypeContractContext,
)

from org_api.application.ports.property_type_sector_inspector import (
    BlockedSector,
    BlockingProperty,
)
from org_api.domain.audit import AuditAction
from org_api.domain.property import PropertyType

URL = "/api/v1/property-types/{type}/sectors"


def _get(pt: TypeContractContext, property_type: str = "hotel", token: str | None = None):
    headers = pt.headers() if token is None else pt.headers(token)
    return pt.client.get(URL.format(type=property_type), headers=headers)


def test_TipoSemVinculoDevolveListaVaziaComEtagVersaoUm(pt: TypeContractContext) -> None:
    response = _get(pt)

    assert response.status_code == 200
    assert response.headers["ETag"] == '"v1"'
    assert response.json() == {"success": True, "data": {"type": "hotel", "sectors": []}}


def test_SubstituirGravaEDevolveAListaComNomesEOEtagNovo(pt: TypeContractContext) -> None:
    response = pt.replace("hotel", ["sector-finance", "sector-reception"], '"v1"')

    assert response.status_code == 200
    assert response.headers["ETag"] == '"v2"'
    assert response.json()["data"] == {
        "type": "hotel",
        "sectors": [
            {"id": "sector-finance", "name": "Financeiro"},
            {"id": "sector-reception", "name": "Recepção"},
        ],
    }
    assert _get(pt).json()["data"] == response.json()["data"]


def test_ListaVaziaESubstituicaoValida(pt: TypeContractContext) -> None:
    pt.replace("hotel", ["sector-finance"], '"v1"')

    response = pt.replace("hotel", [], '"v2"')

    assert response.status_code == 200
    assert response.json()["data"]["sectors"] == []
    assert response.headers["ETag"] == '"v3"'


def test_CadaTipoTemSuaListaESuaVersao(pt: TypeContractContext) -> None:
    pt.replace("hotel", ["sector-finance"], '"v1"')

    other = _get(pt, "headquarters")

    assert other.json()["data"]["sectors"] == []
    assert other.headers["ETag"] == '"v1"'


def test_SemIfMatchRetorna428ENadaMuda(pt: TypeContractContext) -> None:
    response = pt.replace("hotel", ["sector-finance"], None)

    assert response.status_code == 428
    assert response.json()["error"]["code"] == "PRECONDITION_REQUIRED"
    assert pt.repository.get(PropertyType.HOTEL).sector_ids == ()


def test_IfMatchDesatualizadoRetorna412ENadaMuda(pt: TypeContractContext) -> None:
    pt.replace("hotel", ["sector-finance"], '"v1"')

    response = pt.replace("hotel", ["sector-hr"], '"v1"')

    assert response.status_code == 412
    assert response.json()["error"]["code"] == "PRECONDITION_FAILED"
    assert pt.repository.get(PropertyType.HOTEL).sector_ids == ("sector-finance",)


def test_DuasTelasComAMesmaLeituraASegundaFalhaEAPrimeiraPermanece(
    pt: TypeContractContext,
) -> None:
    etag = _get(pt).headers["ETag"]

    first = pt.replace("hotel", ["sector-finance"], etag)
    second = pt.replace("hotel", ["sector-hr"], etag)

    assert (first.status_code, second.status_code) == (200, 412)
    assert pt.repository.get(PropertyType.HOTEL).sector_ids == ("sector-finance",)


@pytest.mark.parametrize("if_match", ["v1", '"1"', '"v0"', '"v9"', "*"])
def test_IfMatchForaDoFormatoOuInventadoRetorna412(
    pt: TypeContractContext, if_match: str
) -> None:
    response = pt.replace("hotel", ["sector-finance"], if_match)

    assert response.status_code == 412


def test_SetorInexistenteRetorna400ENenhumVinculoMuda(pt: TypeContractContext) -> None:
    pt.replace("hotel", ["sector-finance"], '"v1"')

    response = pt.replace("hotel", ["sector-hr", "sector-x"], '"v2"')

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "sectorIds"}
    stored = pt.repository.get(PropertyType.HOTEL)
    assert (stored.sector_ids, stored.version) == (("sector-finance",), 2)


def test_SetoresRepetidosSaoAceitosEOVinculoTemCadaSetorUmaVez(
    pt: TypeContractContext,
) -> None:
    response = pt.replace("hotel", ["sector-hr", "sector-finance", "sector-hr"], '"v1"')

    assert response.status_code == 200
    assert [s["id"] for s in response.json()["data"]["sectors"]] == [
        "sector-hr",
        "sector-finance",
    ]


def test_RetiradaDeSetorComUsuariosRetorna409ComOsDetalhesDoContrato(
    pt: TypeContractContext,
) -> None:
    pt.replace("headquarters", ["sector-reception", "sector-hr"], '"v1"')
    pt.inspector.blocked["sector-reception"] = BlockedSector(
        "sector-reception",
        "Recepção",
        (BlockingProperty("property-1", "Sede Curitiba", 12, 1),),
    )
    pt.inspector.pending_invitations = 3

    response = pt.replace("headquarters", ["sector-hr"], '"v2"')

    assert response.status_code == 409
    assert response.json()["error"] == {
        "code": "SECTOR_HAS_LINKED_USERS",
        "message": "O setor possui colaboradores vinculados em propriedades do tipo.",
        "details": {
            "sectors": [
                {
                    "id": "sector-reception",
                    "name": "Recepção",
                    "properties": [
                        {
                            "id": "property-1",
                            "name": "Sede Curitiba",
                            "linkedUsersCount": 12,
                            "effects": {"pendingInvitationsCount": 1},
                        }
                    ],
                }
            ],
            "effects": {"pendingInvitationsCount": 3},
        },
    }
    assert pt.repository.get(PropertyType.HEADQUARTERS).version == 2


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({}, "sectorIds"),
        ({"sectorIds": "sector-finance"}, "sectorIds"),
        ({"sectorIds": [1]}, "sectorIds"),
        ({"sectorIds": [""]}, "sectorIds"),
        ({"sectorIds": ["x" * 65]}, "sectorIds"),
        ({"sectorIds": [], "presence": ["hotels"]}, "presence"),
        ({"sectorIds": [], "type": "hotel"}, "type"),
    ],
)
def test_CorpoInvalidoOuComCampoExtraRetorna400(
    pt: TypeContractContext, body: dict[str, object], field: str
) -> None:
    response = pt.client.put(
        URL.format(type="hotel"), json=body, headers=pt.headers(if_match='"v1"')
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": field}


def test_TipoDePropriedadeInvalidoRetorna400(pt: TypeContractContext) -> None:
    assert _get(pt, "resort").status_code == 400
    assert pt.replace("resort", [], '"v1"').status_code == 400


def test_ConsultaSemPermissaoDeLeituraRetorna403ComAPermissaoExigida(
    pt: TypeContractContext,
) -> None:
    response = _get(pt, token=UPDATER_TOKEN)

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {"requiredPermission": "structures.sectors.read"}


def test_SubstituirSemPermissaoPropriaRetorna403MesmoComLeitura(pt: TypeContractContext) -> None:
    response = pt.client.put(
        URL.format(type="hotel"),
        json={"sectorIds": ["sector-finance"]},
        headers=pt.headers(READER_TOKEN, if_match='"v1"'),
    )

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {
        "requiredPermission": "structures.propertyTypeSectors.update"
    }
    assert pt.repository.get(PropertyType.HOTEL).version == 1


def test_PermissaoCondicionalAEscopoNaoAutorizaASubstituicao(pt: TypeContractContext) -> None:
    response = pt.client.put(
        URL.format(type="hotel"),
        json={"sectorIds": []},
        headers=pt.headers(SCOPED_TOKEN, if_match='"v1"'),
    )

    assert response.status_code == 403


def test_SubstituirGeraAuditoriaERecusaNao(pt: TypeContractContext) -> None:
    pt.replace("hotel", ["sector-finance"], '"v1"')
    pt.replace("hotel", ["sector-hr"], '"v1"')  # 412

    [event] = pt.audit.list_events()
    assert event.action is AuditAction.PROPERTY_TYPE_SECTORS_REPLACED
    assert event.resource_id == "hotel"
    assert event.user_id == "admin-1"


def test_SemTokenRetorna401SemConsultarAAuthApi(pt: TypeContractContext) -> None:
    response = pt.client.get(URL.format(type="hotel"))

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert pt.resolver.calls == []


def test_TokenRecusadoSenhaTemporariaEAuthApiIndisponivel(pt: TypeContractContext) -> None:
    refused = _get(pt, token=INVALID_TOKEN)
    password = _get(pt, token=PASSWORD_CHANGE_TOKEN)
    unavailable = _get(pt, token=UNAVAILABLE_TOKEN)

    assert (refused.status_code, refused.json()["error"]["code"]) == (
        401,
        "AUTH_ACCESS_TOKEN_FAILED",
    )
    assert (password.status_code, password.json()["error"]["code"]) == (
        403,
        "AUTH_PASSWORD_CHANGE_REQUIRED",
    )
    assert (unavailable.status_code, unavailable.json()["error"]["code"]) == (
        503,
        "SERVICE_UNAVAILABLE",
    )
