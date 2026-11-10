"""Contrato HTTP de propriedades ajustado pela TASK-ORG-056: `sectors`, `collaboratorsCount`,
`managerId` obrigatorio na edicao e `listPropertyLinkedUsers`."""

from __future__ import annotations

import pytest
from property_contract_support import (
    PERSONAL_DATA_TOKEN,
    READER_TOKEN,
    SCOPED_PERSONAL_DATA_TOKEN,
    WITHOUT_PROPERTY_READ_TOKEN,
    ContractContext,
    property_update_body,
)

from org_api.application.ports.property_user_links import PropertyUserLink
from org_api.domain.property import PropertyType

LINKED_USERS_URL = "/api/v1/properties/{id}/linked-users"


def _create_sector(api: ContractContext, name: str) -> str:
    response = api.client.post(
        "/api/v1/sectors", json={"name": name, "type": "operational"}, headers=api.headers()
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


def _link(user_id: str, sector_id: str, name: str | None = "Adriana Almeida") -> PropertyUserLink:
    return PropertyUserLink(
        user_id=user_id,
        email=f"{user_id}@exemplo.com",
        sector_id=sector_id,
        job_title_id="job-title-receptionist",
        name=name,
    )


# getProperty: sectors (ADR-017)


def test_DetalheDevolveOsSetoresDoTipoComoSectorRef(api: ContractContext) -> None:
    reception = _create_sector(api, "Recepção")
    finance = _create_sector(api, "Financeiro")
    api.type_sectors.replace(PropertyType.HOTEL, (reception, finance), expected_version=1)
    created = api.create(type="hotel")

    response = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert response.status_code == 200
    assert response.json()["data"]["sectors"] == [
        {"id": reception, "name": "Recepção"},
        {"id": finance, "name": "Financeiro"},
    ]


def test_DetalheDeTipoSemSetoresDevolveListaVazia(api: ContractContext) -> None:
    created = api.create(type="headquarters")

    response = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert response.json()["data"]["sectors"] == []


def test_SetoresDoDetalheSaoOsDoProprioTipo(api: ContractContext) -> None:
    reception = _create_sector(api, "Recepção")
    api.type_sectors.replace(PropertyType.HOTEL, (reception,), expected_version=1)
    created = api.create(type="headquarters")

    response = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert response.json()["data"]["sectors"] == []


def test_ListagemOmiteOsSetores(api: ContractContext) -> None:
    api.create()

    response = api.client.get("/api/v1/properties", headers=api.headers())

    assert "sectors" not in response.json()["data"]["items"][0]


# getProperty: managerName, pela lista de listPropertyManagerCandidates


def test_DetalheDevolveOManagerNameDoResponsavel(api: ContractContext) -> None:
    created = api.create(managerId="user-20")
    api.managers.calls.clear()

    response = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert response.json()["data"]["managerId"] == "user-20"
    assert response.json()["data"]["managerName"] == "Responsável user-20"
    assert api.managers.calls == [(None, 50)]


def test_CadastroDevolveOManagerNameSemSegundaConsulta(api: ContractContext) -> None:
    created = api.create(managerId="user-10")

    assert created["managerName"] == "Responsável user-10"
    assert len(api.managers.calls) == 1


def test_ResponsavelForaDaListaSaiSemManagerName(api: ContractContext) -> None:
    created = api.create(managerId="user-30")
    api.managers.candidate_ids = ["user-10", "user-20"]

    response = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert response.status_code == 200
    assert response.json()["data"]["managerId"] == "user-30"
    assert "managerName" not in response.json()["data"]


def test_UsuariosForaDoArDetalheSaiSemManagerName(api: ContractContext) -> None:
    created = api.create()
    api.managers.available = False

    response = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert response.status_code == 200
    assert "managerName" not in response.json()["data"]


def test_ListagemNaoConsultaOsResponsaveis(api: ContractContext) -> None:
    api.create()
    api.managers.calls.clear()

    response = api.client.get("/api/v1/properties", headers=api.headers())

    assert "managerName" not in response.json()["data"]["items"][0]
    assert api.managers.calls == []


def test_PropriedadeInativaNaoConsultaOsResponsaveis(api: ContractContext) -> None:
    created = api.create()
    api.client.post(f"/api/v1/properties/{created['id']}/inactivate", headers=api.headers())
    api.managers.calls.clear()

    response = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert "managerName" not in response.json()["data"]
    assert api.managers.calls == []


# collaboratorsCount obrigatorio no schema Property


def test_ComServicoDeUsuariosDisponivelDetalheEListagemTrazemCollaboratorsCount(
    api: ContractContext,
) -> None:
    with_users = api.create()
    without_users = api.create(document="11222333000181", name="Sede")
    api.counter.counts[with_users["id"]] = 7

    detail = api.client.get(f"/api/v1/properties/{without_users['id']}", headers=api.headers())
    listing = api.client.get("/api/v1/properties", headers=api.headers())

    assert detail.json()["data"]["collaboratorsCount"] == 0
    assert {item["id"]: item["collaboratorsCount"] for item in listing.json()["data"]["items"]} == {
        with_users["id"]: 7,
        without_users["id"]: 0,
    }


# updateProperty: managerId obrigatorio em PropertyUpdateInput


def test_EdicaoSemManagerIdRetorna400SemAlterarAPropriedade(api: ContractContext) -> None:
    created = api.create()
    before = api.repository.get_by_id(created["id"])
    body = property_update_body(name="Outro nome")
    del body["managerId"]

    response = api.client.put(f"/api/v1/properties/{created['id']}", json=body, headers=api.headers())

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "managerId"}
    assert api.repository.get_by_id(created["id"]) == before


@pytest.mark.parametrize("manager_id", [None, ""])
def test_EdicaoComManagerIdNuloOuVazioRetorna400(
    api: ContractContext, manager_id: str | None
) -> None:
    created = api.create()

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(managerId=manager_id),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "managerId"}


def test_EdicaoDeImplantacaoSemManagerIdRetorna400(api: ContractContext) -> None:
    created = api.create(status="implementation")
    body = property_update_body(status="implementation")
    del body["managerId"]

    response = api.client.put(f"/api/v1/properties/{created['id']}", json=body, headers=api.headers())

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "managerId"}


# Propriedade inativa: managerId opcional, por decisao de Eduardo Kipper de 2026-11-05


def _create_inactive(api: ContractContext) -> dict:
    created = api.create()
    inactivated = api.client.post(
        f"/api/v1/properties/{created['id']}/inactivate", headers=api.headers()
    )
    assert inactivated.status_code == 200, inactivated.text
    assert "managerId" not in inactivated.json()["data"]
    return created


@pytest.mark.parametrize("manager_id", ["ausente", None])
def test_EdicaoDePropriedadeInativaSemManagerIdEAceita(
    api: ContractContext, manager_id: str | None
) -> None:
    created = _create_inactive(api)
    body = property_update_body(name="Hotel Antigo", status="inactive")
    if manager_id == "ausente":
        del body["managerId"]
    else:
        body["managerId"] = manager_id
    api.managers.calls.clear()

    response = api.client.put(f"/api/v1/properties/{created['id']}", json=body, headers=api.headers())

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["name"] == "Hotel Antigo"
    assert data["status"] == "inactive"
    assert "managerId" not in data
    assert api.repository.get_by_id(created["id"]).data.manager_id is None
    assert api.managers.calls == []


def test_EdicaoDePropriedadeInativaComManagerIdVazioRetorna400(api: ContractContext) -> None:
    created = _create_inactive(api)

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(status="inactive", managerId=""),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "managerId"}


def test_EdicaoDePropriedadeInativaComManagerIdInformadoRetorna400(api: ContractContext) -> None:
    # Decisao de Eduardo Kipper de 2026-11-06: a propriedade inativa nao recebe responsavel
    # pela edicao; para definir um, ela e reativada.
    created = _create_inactive(api)
    before = api.repository.get_by_id(created["id"])
    body = property_update_body(name="Hotel Antigo", status="inactive")
    assert body["managerId"]
    api.managers.calls.clear()

    response = api.client.put(f"/api/v1/properties/{created['id']}", json=body, headers=api.headers())

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": "managerId"}
    after = api.repository.get_by_id(created["id"])
    assert after.data.manager_id is None
    assert after.data.name == before.data.name
    assert api.managers.calls == []


# listPropertyLinkedUsers


def test_ColaboradoresVinculadosVemPaginadosComOSetor(api: ContractContext) -> None:
    reception = _create_sector(api, "Recepção")
    created = api.create()
    api.user_links.links[created["id"]] = [
        _link("user-1", reception, "Adriana Almeida"),
        _link("user-2", reception, "Bruno Costa"),
        _link("user-3", reception, "Carla Dias"),
    ]

    response = api.client.get(
        LINKED_USERS_URL.format(id=created["id"]) + "?page=2&pageSize=2",
        headers=api.headers(READER_TOKEN),
    )

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "items": [
                {"id": "user-3", "name": "Carla Dias", "sector": {"id": reception, "name": "Recepção"}}
            ],
            "pagination": {"page": 2, "pageSize": 2, "totalItems": 3, "totalPages": 2},
        },
    }
    assert api.user_links.calls == [(created["id"], 2, 2)]


def test_PaginacaoPadraoEPrimeiraPaginaDeVinte(api: ContractContext) -> None:
    created = api.create()

    response = api.client.get(LINKED_USERS_URL.format(id=created["id"]), headers=api.headers())

    assert response.status_code == 200
    assert response.json()["data"] == {
        "items": [],
        "pagination": {"page": 1, "pageSize": 20, "totalItems": 0, "totalPages": 1},
    }
    assert api.user_links.calls == [(created["id"], 1, 20)]


def test_ComDadosPessoaisOItemTrazEmail(api: ContractContext) -> None:
    reception = _create_sector(api, "Recepção")
    created = api.create()
    api.user_links.links[created["id"]] = [_link("user-1", reception)]

    response = api.client.get(
        LINKED_USERS_URL.format(id=created["id"]), headers=api.headers(PERSONAL_DATA_TOKEN)
    )

    [item] = response.json()["data"]["items"]
    assert item["email"] == "user-1@exemplo.com"
    # O `cpf` sai do `LinkedUser` por decisao de Eduardo Kipper de 2026-11-05.
    assert "cpf" not in item


@pytest.mark.parametrize("token", [READER_TOKEN, SCOPED_PERSONAL_DATA_TOKEN])
def test_SemDadosPessoaisCpfEEmailNaoExistemNoItem(api: ContractContext, token: str) -> None:
    reception = _create_sector(api, "Recepção")
    created = api.create()
    api.user_links.links[created["id"]] = [_link("user-1", reception)]

    response = api.client.get(LINKED_USERS_URL.format(id=created["id"]), headers=api.headers(token))

    [item] = response.json()["data"]["items"]
    assert "email" not in item
    assert "cpf" not in item


def test_ColaboradorSemAutocadastroVemSemNome(api: ContractContext) -> None:
    reception = _create_sector(api, "Recepção")
    created = api.create()
    api.user_links.links[created["id"]] = [_link("user-9", reception, name=None)]

    response = api.client.get(LINKED_USERS_URL.format(id=created["id"]), headers=api.headers())

    assert response.json()["data"]["items"] == [
        {"id": "user-9", "sector": {"id": reception, "name": "Recepção"}}
    ]


def test_PropriedadeInexistenteRetorna404SemConsultarUsuarios(api: ContractContext) -> None:
    response = api.client.get(LINKED_USERS_URL.format(id="property-x"), headers=api.headers())

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PROPERTY_NOT_FOUND"
    assert api.user_links.calls == []


def test_SemLeituraDePropriedadeRetorna403(api: ContractContext) -> None:
    created = api.create()

    response = api.client.get(
        LINKED_USERS_URL.format(id=created["id"]), headers=api.headers(WITHOUT_PROPERTY_READ_TOKEN)
    )

    assert response.status_code == 403
    assert response.json()["error"]["details"]["requiredPermission"] == "structures.properties.read"
    assert api.user_links.calls == []


def test_ServicoDeUsuariosIndisponivelRetorna503(api: ContractContext) -> None:
    created = api.create()
    api.user_links.available = False

    response = api.client.get(LINKED_USERS_URL.format(id=created["id"]), headers=api.headers())

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_SetorDesconhecidoNoVinculoRetorna503(api: ContractContext) -> None:
    created = api.create()
    api.user_links.links[created["id"]] = [_link("user-1", "sector-que-nao-existe")]

    response = api.client.get(LINKED_USERS_URL.format(id=created["id"]), headers=api.headers())

    assert response.status_code == 503


@pytest.mark.parametrize(
    ("query", "field"),
    [("pageSize=101", "pageSize"), ("page=0", "page"), ("status=active", "status")],
)
def test_ParametroInvalidoOuDesconhecidoRetorna400(
    api: ContractContext, query: str, field: str
) -> None:
    created = api.create()

    response = api.client.get(
        LINKED_USERS_URL.format(id=created["id"]) + f"?{query}", headers=api.headers()
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": field}
    assert api.user_links.calls == []
