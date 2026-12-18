"""Cargo e propriedade do vinculo de cada responsavel e candidato (SPEC-013, research D10).

O Servico de Usuarios devolve so os identificadores do vinculo; Estrutura Organizacional
troca-os pelos nomes do proprio banco e devolve `jobTitleName` e `linkPropertyName` em
`PropertyManager` (`getProperty`, `listProperties` e as respostas da escrita) e em `Manager`
(`listPropertyManagers`), sem os identificadores e sem chamada nova ao Servico de Usuarios.
"""

from __future__ import annotations

from datetime import UTC, datetime

from property_contract_support import ContractContext

from org_api.api.dependencies import get_property_manager_directory
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.job_title import JobTitle, JobTitleData, JobTitleStatus
from org_api.main import app


def _job_title(api: ContractContext, name: str) -> str:
    now = datetime(2026, 12, 9, tzinfo=UTC)
    api.job_titles.save(
        JobTitle(
            job_title_id="job-title-gerente",
            code="CAR-0001",
            data=JobTitleData(name=name),
            status=JobTitleStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        ), NO_HISTORY
    )
    return "job-title-gerente"


def _link_property(api: ContractContext) -> str:
    return api.create(name="Hotel Batel", document="11222333000181")["id"]


def _linked(api: ContractContext) -> tuple[str, str]:
    """user-10 com vinculo em "Hotel Batel", como "Gerente de Hospedagem"."""

    property_id = _link_property(api)
    job_title_id = _job_title(api, "Gerente de Hospedagem")
    api.managers.links = {"user-10": (property_id, job_title_id)}
    return property_id, job_title_id


def _detail(api: ContractContext, property_id: str) -> dict:
    response = api.client.get(f"/api/v1/properties/{property_id}", headers=api.headers())
    assert response.status_code == 200, response.text
    return response.json()["data"]


def test_DetalheTrazCargoEPropriedadeDoVinculoSoDeQuemTemVinculo(api: ContractContext) -> None:
    _linked(api)
    created = api.create(
        document="46905193000120",
        managers=[{"id": "user-10", "primary": True}, {"id": "user-20"}],
    )
    api.managers.lookup_calls.clear()

    managers = _detail(api, created["id"])["managers"]

    assert managers == [
        {
            "id": "user-10",
            "name": "Responsável user-10",
            "primary": True,
            "jobTitleName": "Gerente de Hospedagem",
            "linkPropertyName": "Hotel Batel",
        },
        {"id": "user-20", "name": "Responsável user-20", "primary": False},
    ]
    # A mesma consulta dos nomes, sem chamada nova ao Servico de Usuarios.
    assert len(api.managers.lookup_calls) == 1


def test_DetalheNaoDevolveOsIdentificadoresDoVinculo(api: ContractContext) -> None:
    _linked(api)
    created = api.create(document="46905193000120")

    [manager] = _detail(api, created["id"])["managers"]

    assert "propertyId" not in manager
    assert "jobTitleId" not in manager


def test_CadastroDevolveCargoEPropriedadeSemSegundaConsulta(api: ContractContext) -> None:
    _linked(api)
    api.managers.lookup_calls.clear()

    created = api.create(document="46905193000120")

    [manager] = created["managers"]
    assert manager["jobTitleName"] == "Gerente de Hospedagem"
    assert manager["linkPropertyName"] == "Hotel Batel"
    assert len(api.managers.lookup_calls) == 1


def test_ListagemTrazCargoEPropriedadeNumaSoConsulta(api: ContractContext) -> None:
    _linked(api)
    api.create(document="46905193000120")
    api.managers.lookup_calls.clear()

    response = api.client.get("/api/v1/properties", headers=api.headers())

    assert response.status_code == 200
    managers = {
        item["name"]: item["managers"][0] for item in response.json()["data"]["items"]
    }
    assert managers["Rede Andrade Curitiba"]["jobTitleName"] == "Gerente de Hospedagem"
    assert managers["Rede Andrade Curitiba"]["linkPropertyName"] == "Hotel Batel"
    assert len(api.managers.lookup_calls) == 1


def test_CargoForaDoCatalogoSaiSoComAPropriedade(api: ContractContext) -> None:
    property_id = _link_property(api)
    api.managers.links = {"user-10": (property_id, "job-title-inexistente")}
    created = api.create(document="46905193000120")

    [manager] = _detail(api, created["id"])["managers"]

    assert manager["linkPropertyName"] == "Hotel Batel"
    assert "jobTitleName" not in manager


def test_PropriedadeForaDoCadastroSaiSoComOCargo(api: ContractContext) -> None:
    job_title_id = _job_title(api, "Gerente de Hospedagem")
    api.managers.links = {"user-10": ("property-inexistente", job_title_id)}
    created = api.create()

    [manager] = _detail(api, created["id"])["managers"]

    assert manager["jobTitleName"] == "Gerente de Hospedagem"
    assert "linkPropertyName" not in manager


def test_UsuariosForaDoArSaiSemNomeCargoEPropriedade(api: ContractContext) -> None:
    _linked(api)
    created = api.create(document="46905193000120")
    api.managers.available = False

    [manager] = _detail(api, created["id"])["managers"]

    assert manager == {"id": "user-10", "primary": True}


def test_BuscaDeResponsaveisTrazCargoEPropriedadeSemOsIdentificadores(
    api: ContractContext,
) -> None:
    _linked(api)
    app.dependency_overrides[get_property_manager_directory] = lambda: api.managers

    response = api.client.get("/api/v1/properties/managers", headers=api.headers())

    assert response.status_code == 200
    items = {item["id"]: item for item in response.json()["data"]["items"]}
    assert items["user-10"] == {
        "id": "user-10",
        "name": "Responsável user-10",
        "jobTitleName": "Gerente de Hospedagem",
        "linkPropertyName": "Hotel Batel",
    }
    assert items["user-20"] == {"id": "user-20", "name": "Responsável user-20"}
