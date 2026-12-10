"""Contrato HTTP das operacoes de propriedade e criterios de aceite da TASK-ORG-008."""

from __future__ import annotations

import pytest
from property_contract_support import (
    INVALID_TOKEN,
    PASSWORD_CHANGE_TOKEN,
    READER_TOKEN,
    SCOPED_TOKEN,
    UNAVAILABLE_TOKEN,
    ContractContext,
    property_body,
    property_update_body,
)
from property_sector_contract_support import create_sector, link_to_type

from org_api.application.ports.sector_link_counter import SectorLinkCount
from org_api.domain.audit import AuditAction

PROPERTY_REQUIRED_FIELDS = {
    "id",
    "code",
    "name",
    "document",
    "status",
    "type",
    "region",
    "city",
    "state",
    "stateCode",
    "zipCode",
    "addressLine",
    "jobTitlesCount",
}


def test_CadastroComDadosValidosECnpjIneditoCriaEDevolveNoDetalhe(api: ContractContext) -> None:
    response = api.client.post(
        "/api/v1/properties",
        json=property_body(),
        headers=api.headers(),
    )

    assert response.status_code == 201
    created = response.json()
    assert created["success"] is True
    assert PROPERTY_REQUIRED_FIELDS <= created["data"].keys()
    assert created["data"]["state"] == "Paraná"
    assert created["data"]["region"] == "south"

    detail = api.client.get(f"/api/v1/properties/{created['data']['id']}", headers=api.headers())

    assert detail.status_code == 200
    assert detail.json() == {"success": True, "data": created["data"]}


def test_CadastroComCnpjExistenteRetorna409(api: ContractContext) -> None:
    api.create()

    response = api.client.post(
        "/api/v1/properties",
        json=property_body(name="Outra"),
        headers=api.headers(),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "PROPERTY_ALREADY_EXISTS"


def test_ListagemPaginadaTrazContagemQuandoOServicoDeUsuariosResponde(
    api: ContractContext,
) -> None:
    first = api.create(name="Hotel A", document="11111111000191")
    api.create(name="Hotel B", document="22222222000191")
    api.create(name="Hotel C", document="33333333000191")
    api.counter.counts[first["id"]] = 42

    response = api.client.get(
        "/api/v1/properties",
        params={"page": 1, "pageSize": 2},
        headers=api.headers(READER_TOKEN),
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert [item["name"] for item in data["items"]] == ["Hotel A", "Hotel B"]
    assert data["items"][0]["collaboratorsCount"] == 42
    assert data["pagination"] == {"page": 1, "pageSize": 2, "totalItems": 3, "totalPages": 2}


def test_ListagemSemServicoDeUsuariosRespondeSemAContagem(api: ContractContext) -> None:
    api.create()
    api.counter.available = False

    response = api.client.get("/api/v1/properties", headers=api.headers())

    assert response.status_code == 200
    [item] = response.json()["data"]["items"]
    assert "collaboratorsCount" not in item


def test_ListagemSemFiltroDeSituacaoNaoDevolveInativas(api: ContractContext) -> None:
    api.create(name="Hotel Ativo", document="11111111000191")
    inactive = api.create(name="Hotel Inativo", document="22222222000191")
    api.client.post(f"/api/v1/properties/{inactive['id']}/inactivate", headers=api.headers())

    response = api.client.get("/api/v1/properties", headers=api.headers(READER_TOKEN))

    assert response.status_code == 200
    data = response.json()["data"]
    assert [item["name"] for item in data["items"]] == ["Hotel Ativo"]
    assert data["pagination"]["totalItems"] == 1


def test_ListagemComPageSizeAcimaDe100Retorna400(api: ContractContext) -> None:
    response = api.client.get(
        "/api/v1/properties",
        params={"pageSize": 101},
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "pageSize"}


def test_ListagemRecusaParametroDesconhecido(api: ContractContext) -> None:
    response = api.client.get(
        "/api/v1/properties",
        params={"desconhecido": "x"},
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"] == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {"field": "desconhecido"},
    }


def test_EdicaoAlteraOsDadosEOProximoDetalheReflete(api: ContractContext) -> None:
    created = api.create()

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(city="Londrina", name="Rede Andrade Londrina"),
        headers=api.headers(),
    )
    detail = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert response.status_code == 200
    assert detail.json()["data"]["city"] == "Londrina"
    assert detail.json()["data"]["name"] == "Rede Andrade Londrina"


def test_EdicaoComCnpjDeOutraPropriedadeRetorna409(api: ContractContext) -> None:
    api.create(document="11111111000191")
    second = api.create(document="22222222000191")

    response = api.client.put(
        f"/api/v1/properties/{second['id']}",
        json=property_update_body(document="11111111000191"),
        headers=api.headers(),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "PROPERTY_ALREADY_EXISTS"


@pytest.mark.parametrize("new_type", ["headquarters", "hotel"])
def test_EdicaoComTypeRetorna400ENaoAlteraOTipo(api: ContractContext, new_type: str) -> None:
    """O tipo e imutavel depois do cadastro (revisao de 2026-10-05 do ADR-017).

    `type` na edicao e recusado mesmo com o valor atual, como campo desconhecido.
    """

    created = api.create(type="hotel")
    body = {**property_update_body(city="Londrina"), "type": new_type}

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=body,
        headers=api.headers(),
    )
    detail = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert response.status_code == 400
    assert response.json()["error"] == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {"field": "type"},
    }
    assert detail.json()["data"]["type"] == "hotel"
    assert detail.json()["data"]["city"] == "Curitiba"


def test_EdicaoSemTypePreservaOTipoDoCadastro(api: ContractContext) -> None:
    created = api.create(type="headquarters")

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(name="Sede Curitiba"),
        headers=api.headers(),
    )

    assert response.status_code == 200
    assert response.json()["data"]["type"] == "headquarters"
    assert response.json()["data"]["name"] == "Sede Curitiba"


def test_EdicaoNaoInativaPelaSituacao(api: ContractContext) -> None:
    created = api.create()

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(status="inactive"),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "status"}


def test_InativacaoComUsuariosDeVinculoAtivoRetorna409ComAQuantidade(
    api: ContractContext,
) -> None:
    created = api.create()
    api.counter.counts[created["id"]] = 120

    response = api.client.post(
        f"/api/v1/properties/{created['id']}/inactivate",
        headers=api.headers(),
    )

    assert response.status_code == 409
    assert response.json() == {
        "success": False,
        "error": {
            "code": "PROPERTY_HAS_LINKED_USERS",
            "message": "A propriedade possui colaboradores vinculados.",
            "details": {"linkedUsersCount": 120},
        },
    }


def test_InativacaoDePropriedadeJaInativaRetorna409(api: ContractContext) -> None:
    created = api.create()
    first = api.client.post(f"/api/v1/properties/{created['id']}/inactivate", headers=api.headers())

    response = api.client.post(
        f"/api/v1/properties/{created['id']}/inactivate",
        headers=api.headers(),
    )

    assert first.status_code == 200
    assert first.json()["data"]["status"] == "inactive"
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "PROPERTY_ALREADY_INACTIVE"


def test_InativacaoSemServicoDeUsuariosRetorna503(api: ContractContext) -> None:
    created = api.create()
    api.counter.available = False

    response = api.client.post(
        f"/api/v1/properties/{created['id']}/inactivate",
        headers=api.headers(),
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_PropriedadeInativaSaiDasOpcoesDeSelecaoEContinuaNoDetalhe(
    api: ContractContext,
) -> None:
    active = api.create(name="Hotel Ativo", document="11111111000191")
    inactive = api.create(name="Hotel Inativo", document="22222222000191")
    api.client.post(f"/api/v1/properties/{inactive['id']}/inactivate", headers=api.headers())

    selectable = api.repository.list_selectable()
    detail = api.client.get(f"/api/v1/properties/{inactive['id']}", headers=api.headers())

    assert [prop.property_id for prop in selectable] == [active["id"]]
    assert detail.status_code == 200
    assert detail.json()["data"]["status"] == "inactive"


def test_CadastroEdicaoEInativacaoGeramEventoDeAuditoria(api: ContractContext) -> None:
    created = api.create()
    api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(city="Londrina"),
        headers={**api.headers(), "X-Correlation-ID": "corr-edicao"},
    )
    api.client.post(f"/api/v1/properties/{created['id']}/inactivate", headers=api.headers())

    events = api.audit.list_events()

    assert [event.action for event in events] == [
        AuditAction.PROPERTY_CREATED,
        AuditAction.PROPERTY_UPDATED,
        AuditAction.PROPERTY_INACTIVATED,
    ]
    assert {event.resource_id for event in events} == {created["id"]}
    assert {event.user_id for event in events} == {"admin-1"}
    assert events[1].correlation_id == "corr-edicao"


def test_OperacaoSemPermissaoRetorna403ComAPermissaoExigida(api: ContractContext) -> None:
    created = api.create()
    reader = api.headers(READER_TOKEN)
    attempts = [
        api.client.post(
            "/api/v1/properties",
            json=property_body(document="99999999000191"),
            headers=reader,
        ),
        api.client.put(
            f"/api/v1/properties/{created['id']}",
            json=property_update_body(),
            headers=reader,
        ),
        api.client.post(f"/api/v1/properties/{created['id']}/inactivate", headers=reader),
    ]

    assert [response.status_code for response in attempts] == [403, 403, 403]
    assert [response.json()["error"]["details"]["requiredPermission"] for response in attempts] == [
        "structures.properties.create",
        "structures.properties.update",
        "structures.properties.update",
    ]
    assert attempts[0].json()["error"]["code"] == "FORBIDDEN"


def test_PermissaoCondicionalAEscopoAindaNaoAutoriza(api: ContractContext) -> None:
    created = api.create()

    response = api.client.post(
        f"/api/v1/properties/{created['id']}/inactivate",
        headers=api.headers(SCOPED_TOKEN),
    )

    assert response.status_code == 403


def test_SemTokenRetorna401SemConsultarAAuthApi(api: ContractContext) -> None:
    response = api.client.get("/api/v1/properties")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert api.resolver.calls == []


def test_TokenRecusadoPelaAuthApiRetorna401(api: ContractContext) -> None:
    response = api.client.get("/api/v1/properties", headers=api.headers(INVALID_TOKEN))

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_SenhaTemporariaRetorna403ComOCodigoDaAuthApi(api: ContractContext) -> None:
    response = api.client.get("/api/v1/properties", headers=api.headers(PASSWORD_CHANGE_TOKEN))

    assert response.status_code == 403
    assert response.json()["success"] is False
    assert response.json()["error"]["code"] == "AUTH_PASSWORD_CHANGE_REQUIRED"
    assert response.json()["error"]["message"] == "Troque sua senha para continuar."


def test_EdicaoSemSituacaoMantemAEmImplantacao(api: ContractContext) -> None:
    created = api.create(status="implementation")
    body = property_update_body(name="Hotel Centro")
    body.pop("status")

    response = api.client.put(
        f"/api/v1/properties/{created['id']}", json=body, headers=api.headers()
    )

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "implementation"
    assert response.json()["data"]["name"] == "Hotel Centro"


def test_EdicaoSemSituacaoDePropriedadeInativaMantemAInativa(api: ContractContext) -> None:
    created = api.create()
    api.client.post(f"/api/v1/properties/{created['id']}/inactivate", headers=api.headers())
    body = property_update_body(name="Hotel Centro")
    body.pop("status")
    # A propriedade inativa nao recebe responsavel pela edicao (decisao de 2026-11-06).
    body.pop("managers")

    response = api.client.put(
        f"/api/v1/properties/{created['id']}", json=body, headers=api.headers()
    )

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "inactive"


def test_AuthApiIndisponivelRetorna503(api: ContractContext) -> None:
    response = api.client.get("/api/v1/properties", headers=api.headers(UNAVAILABLE_TOKEN))

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_DetalheDePropriedadeInexistenteRetorna404(api: ContractContext) -> None:
    response = api.client.get("/api/v1/properties/property-x", headers=api.headers())

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PROPERTY_NOT_FOUND"


def test_CadastroComCampoDesconhecidoRetorna400SemEcoarOValor(api: ContractContext) -> None:
    response = api.client.post(
        "/api/v1/properties",
        json=property_body(internalCode="VALOR-SECRETO"),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "internalCode"}
    assert "VALOR-SECRETO" not in response.text


# CNPJ da propriedade (SPEC-021, historia 1, cenarios 2, 3 e 5; SC-001 e SC-004)


@pytest.mark.parametrize(
    ("document", "reason"),
    [
        ("46905193000121", "invalid_check_digit"),
        ("46.905.193/0001-21", "invalid_check_digit"),
        ("00000000000000", "invalid_check_digit"),
        ("4690519300012", "invalid_format"),
    ],
)
def test_CadastroComCnpjInvalidoRetorna400ComOMotivoESemOCnpj(
    api: ContractContext, document: str, reason: str
) -> None:
    response = api.client.post(
        "/api/v1/properties",
        json=property_body(document=document),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "document", "reason": reason}
    assert document not in response.text
    assert api.audit.list_events() == []


@pytest.mark.parametrize(
    ("document", "stored"),
    [
        ("46.905.193/0001-20", "46905193000120"),
        ("12.abc.345/01de-35", "12ABC34501DE35"),
    ],
)
def test_CadastroGravaOCnpjSemMascaraEEmMaiusculas(
    api: ContractContext, document: str, stored: str
) -> None:
    created = api.create(document=document)

    assert created["document"] == stored
    detail = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())
    assert detail.json()["data"]["document"] == stored


def test_EdicaoComCnpjInvalidoRetorna400ComOMotivoESemOCnpj(api: ContractContext) -> None:
    created = api.create()

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(document="12ABC34501DE36"),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {
        "field": "document",
        "reason": "invalid_check_digit",
    }
    assert "12ABC34501DE36" not in response.text


def test_EdicaoGravaOCnpjComLetrasEmMaiusculas(api: ContractContext) -> None:
    created = api.create()

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(document="12abc34501de35"),
        headers=api.headers(),
    )

    assert response.status_code == 200, response.text
    assert response.json()["data"]["document"] == "12ABC34501DE35"


# Telefone da propriedade (SPEC-021, historia 2, cenarios 2, 3 e 4)


@pytest.mark.parametrize(
    ("phone", "reason"),
    [
        ("41899998888", "invalid_format"),
        ("(20) 99999-8888", "invalid_area_code"),
    ],
)
def test_CadastroComTelefoneInvalidoRetorna400ComOMotivoESemOValor(
    api: ContractContext, phone: str, reason: str
) -> None:
    response = api.client.post(
        "/api/v1/properties",
        json=property_body(phone=phone),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "phone", "reason": reason}
    assert phone not in response.text
    assert "99998888" not in response.text


def test_CadastroGravaOTelefoneSoComOsDigitos(api: ContractContext) -> None:
    created = api.create(phone="+55 (41) 99999-8888")

    assert created["phone"] == "41999998888"


def test_CadastroSemTelefoneNaoValidaOCampo(api: ContractContext) -> None:
    body = property_body()
    del body["phone"]

    response = api.client.post("/api/v1/properties", json=body, headers=api.headers())

    assert response.status_code == 201, response.text
    assert "phone" not in response.json()["data"]


def test_EdicaoComTelefoneInvalidoRetorna400EComValidoGravaOsDigitos(
    api: ContractContext,
) -> None:
    created = api.create()
    path = f"/api/v1/properties/{created['id']}"

    refused = api.client.put(
        path, json=property_update_body(phone="0133334444"), headers=api.headers()
    )
    saved = api.client.put(
        path, json=property_update_body(phone="(41) 3333-4444"), headers=api.headers()
    )

    assert refused.status_code == 400
    assert refused.json()["error"]["details"] == {
        "field": "phone",
        "reason": "invalid_area_code",
    }
    assert saved.status_code == 200, saved.text
    assert saved.json()["data"]["phone"] == "4133334444"


# CEP da propriedade (SPEC-021, historia 3, cenarios 3 e 4)


@pytest.mark.parametrize("zip_code", ["8001000", "800100000", "8001A000"])
def test_CadastroComCepInvalidoRetorna400ComOMotivoESemOValor(
    api: ContractContext, zip_code: str
) -> None:
    response = api.client.post(
        "/api/v1/properties",
        json=property_body(zipCode=zip_code),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {
        "field": "zipCode",
        "reason": "invalid_format",
    }
    assert zip_code not in response.text


def test_CadastroEEdicaoGravamOCepComOs8Digitos(api: ContractContext) -> None:
    created = api.create(zipCode="80010-000")
    path = f"/api/v1/properties/{created['id']}"

    refused = api.client.put(
        path, json=property_update_body(zipCode="8001-000"), headers=api.headers()
    )
    saved = api.client.put(
        path, json=property_update_body(zipCode="80.420-100"), headers=api.headers()
    )

    assert created["zipCode"] == "80010000"
    assert refused.status_code == 400
    assert refused.json()["error"]["details"] == {"field": "zipCode", "reason": "invalid_format"}
    assert saved.status_code == 200, saved.text
    assert saved.json()["data"]["zipCode"] == "80420100"


def test_CorrelacaoRecebidaERepassadaParaAAuthApi(api: ContractContext) -> None:
    api.client.get(
        "/api/v1/properties",
        headers={**api.headers(), "X-Correlation-ID": "corr-123"},
    )

    assert api.resolver.calls[-1] == ("token-admin", "corr-123")


def test_CadastroComNomeAcimaDoLimiteRetorna400(api: ContractContext) -> None:
    response = api.client.post(
        "/api/v1/properties",
        json=property_body(name="a" * 256),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "name"}


def test_CorrelacaoLongaDemaisESubstituidaAntesDaAuditoria(api: ContractContext) -> None:
    long_id = "c" * 500

    response = api.client.post(
        "/api/v1/properties",
        json=property_body(),
        headers={**api.headers(), "X-Correlation-ID": long_id},
    )

    assert response.status_code == 201
    [event] = api.audit.list_events()
    assert event.correlation_id != long_id
    assert len(event.correlation_id or "") <= 128


# getProperty: `Property.sectors[].linkStatus` (SPEC-009, T023; research D6)


def _sector_statuses(api: ContractContext, property_id: str) -> list[dict[str, str]]:
    response = api.raw_client.get(f"/api/v1/properties/{property_id}", headers=api.headers())
    assert response.status_code == 200, response.text
    return response.json()["data"]["sectors"]


def test_SetoresDoDetalheTrazemASituacaoNumaSoContagem(api: ContractContext) -> None:
    reception = create_sector(api, "Recepção")
    housekeeping = create_sector(api, "Governança")
    finance = create_sector(api, "Financeiro")
    link_to_type(api, reception, housekeeping, finance)
    property_id = api.create()["id"]
    api.sector_link_counts.counts[(reception, property_id)] = SectorLinkCount(4, 0)
    # Convite pendente sem colaborador ativo conta (US1-1).
    api.sector_link_counts.counts[(housekeeping, property_id)] = SectorLinkCount(0, 1)

    sectors = _sector_statuses(api, property_id)

    assert sectors == [
        {"id": reception, "name": "Recepção", "linkStatus": "withCollaborators"},
        {"id": housekeeping, "name": "Governança", "linkStatus": "withCollaborators"},
        {"id": finance, "name": "Financeiro", "linkStatus": "withoutCollaborators"},
    ]
    assert api.sector_link_counts.calls == [((reception, housekeeping, finance), (property_id,))]


def test_SemUsersApiASituacaoEOmitidaEmTodosOsSetores(api: ContractContext) -> None:
    reception = create_sector(api, "Recepção")
    link_to_type(api, reception)
    property_id = api.create()["id"]
    api.sector_link_counts.available = False

    assert _sector_statuses(api, property_id) == [{"id": reception, "name": "Recepção"}]


def test_SituacaoSoNoDetalheENaoNaEdicao(api: ContractContext) -> None:
    reception = create_sector(api, "Recepção")
    link_to_type(api, reception)
    created = api.create()

    # A resposta do cadastro traz os setores sem a situacao, so `getProperty` a calcula.
    assert created["sectors"] == [{"id": reception, "name": "Recepção"}]
    assert api.sector_link_counts.calls == []
