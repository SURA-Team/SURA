""""Gestao por unidade" do detalhe do setor (SPEC-011, T016; cenarios 2.1 a 2.6).

A API roda inteira, com os dubles do Servico de Usuarios.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from property_contract_support import ContractContext, contract_context
from property_sector_contract_support import (
    OTHER_DOCUMENT,
    SectorSetup,
    add_job_title,
    scoped_sectors,
    seed_managers,
    setup_sector,
)
from users_api_official_link_stub import REQUESTER_ID, OfficialLinkStub

from org_api.api.dependencies import get_official_link_reader, get_permission_resolver
from org_api.application.ports.official_link import OfficialLink
from org_api.application.ports.sector_link_counter import SectorLinkCount
from org_api.domain.permissions import GrantedPermission, Principal
from org_api.main import app


@pytest.fixture
def api() -> Iterator[ContractContext]:
    yield from contract_context()


def _two_units(api: ContractContext) -> tuple[SectorSetup, SectorSetup]:
    first = setup_sector(api)
    other_id = api.create(name="Hotel Ágata", document=OTHER_DOCUMENT)["id"]
    return first, SectorSetup(other_id, first.sector_id)


def _units(api: ContractContext, sector_id: str, **params: object) -> dict:
    response = api.client.get(
        f"/api/v1/sectors/{sector_id}/property-management",
        params=params,
        headers=api.headers(),
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


def test_2_1_CargosDoSetorContamOsColaboradoresDoSetor(api) -> None:
    setup = setup_sector(api)
    add_job_title(api, setup.sector_id, "jt-1", "Camareira")
    api.aggregates.job_titles = {"jt-1": (7, 2)}

    response = api.client.get(
        f"/api/v1/sectors/{setup.sector_id}/job-titles", headers=api.headers()
    )

    assert response.json()["data"]["jobTitles"][0]["collaboratorsCount"] == 7
    assert api.aggregates.calls == [("counts", ("jt-1",), setup.sector_id)]


def test_2_2_e_2_3_UnidadesComPrincipalEEquipePorNome(api) -> None:
    first, _ = _two_units(api)
    seed_managers(api, first, ("user-20", False), ("user-30", True))
    api.sector_link_counts.counts = {(first.sector_id, first.property_id): SectorLinkCount(14, 0)}

    items = _units(api, first.sector_id)["items"]

    assert [item["property"]["name"] for item in items] == ["Hotel Ágata", "Rede Andrade Curitiba"]
    # Sem responsavel: sem o campo, e a equipe 0 continua um numero.
    assert "primaryManager" not in items[0]
    assert items[0]["teamCount"] == 0
    assert items[1]["primaryManager"] == {"id": "user-30", "name": "Responsável user-30"}
    assert items[1]["teamCount"] == 14
    assert items[1]["property"]["region"] == "south"


def test_2_4_BuscaPeloNomeDaPropriedadeOuDoPrincipalSemRepetir(api) -> None:
    first, _ = _two_units(api)
    seed_managers(api, first, ("user-30", True))

    by_property = _units(api, first.sector_id, search="agata")["items"]
    by_manager = _units(api, first.sector_id, search="responsavel user-30")["items"]
    # Coincide no nome das duas propriedades ou do principal de uma: cada uma uma vez.
    by_both = _units(api, first.sector_id, search="a")

    assert [item["property"]["name"] for item in by_property] == ["Hotel Ágata"]
    assert [item["property"]["id"] for item in by_manager] == [first.property_id]
    assert by_both["pagination"]["totalItems"] == 2


def test_2_4_ComUsuariosForaABuscaValePeloNomeDaPropriedade(api) -> None:
    first, _ = _two_units(api)
    seed_managers(api, first, ("user-30", True))
    api.managers.lookup_available = False
    api.sector_link_counts.available = False

    assert _units(api, first.sector_id, search="responsavel")["items"] == []
    items = _units(api, first.sector_id, search="curitiba")["items"]

    assert items[0]["primaryManager"] == {"id": "user-30"}
    assert items[0]["teamCount"] is None


def test_2_5_FiltrosDeSituacaoERegiao(api) -> None:
    first, other = _two_units(api)
    response = api.client.post(
        f"/api/v1/properties/{other.property_id}/inactivate", headers=api.headers()
    )
    assert response.status_code == 200, response.text

    assert _units(api, first.sector_id)["pagination"]["totalItems"] == 2
    assert [i["property"]["id"] for i in _units(api, first.sector_id, status="active")["items"]] == [
        first.property_id
    ]
    assert [
        i["property"]["id"] for i in _units(api, first.sector_id, status="inactive")["items"]
    ] == [other.property_id]
    assert _units(api, first.sector_id, region="northeast")["items"] == []


def test_2_6_MostrarMaisTrazAPaginaSeguinteESoContaAEquipeDela(api) -> None:
    first, _ = _two_units(api)

    page = _units(api, first.sector_id, page=2, pageSize=1)

    assert [item["property"]["id"] for item in page["items"]] == [first.property_id]
    assert page["pagination"] == {"page": 2, "pageSize": 1, "totalItems": 2, "totalPages": 2}
    assert api.sector_link_counts.calls[-1] == ((first.sector_id,), (first.property_id,))


def test_SetorInexistenteEParametroDesconhecido(api) -> None:
    url = "/api/v1/sectors/nao-existe/property-management"

    assert api.client.get(url, headers=api.headers()).status_code == 404
    assert api.client.get(url, params={"x": "1"}, headers=api.headers()).status_code == 400


def test_EscopoPropertyVeSoAPropriedadeDoVinculo() -> None:
    for scoped in scoped_sectors("structures.sectors.read"):
        response = scoped.ctx.client.get(
            f"/api/v1/sectors/{scoped.own.sector_id}/property-management",
            headers=scoped.ctx.headers("PR"),
        )

        data = response.json()["data"]
        assert [item["property"]["id"] for item in data["items"]] == [scoped.own.property_id]
        assert data["pagination"]["totalItems"] == 1


def _with_links_permission(setup: SectorSetup, *grants: GrantedPermission) -> OfficialLinkStub:
    """Quem consulta ve o setor em toda a rede, com `users.links.read` em `grants`."""

    class Resolver:
        def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
            return Principal(
                user_id=REQUESTER_ID,
                permissions=(GrantedPermission("structures.sectors.read"), *grants),
            )

    links = OfficialLinkStub(
        links={REQUESTER_ID: OfficialLink(setup.property_id, setup.sector_id, "jt-1")}
    )
    app.dependency_overrides[get_permission_resolver] = lambda: Resolver()
    app.dependency_overrides[get_official_link_reader] = lambda: links
    return links


def _teams(api: ContractContext, sector_id: str) -> dict:
    return {
        item["property"]["id"]: item.get("teamCount", "omitido")
        for item in _units(api, sector_id)["items"]
    }


PROPERTY_LINKS = GrantedPermission("users.links.read", "property")


def test_FR009_EquipeForaDoAlcanceSaiOmitidaESoADoAlcanceEConsultada(api) -> None:
    own, other = _two_units(api)
    api.sector_link_counts.counts = {(own.sector_id, own.property_id): SectorLinkCount(5, 0)}
    _with_links_permission(own, PROPERTY_LINKS)

    teams = _teams(api, own.sector_id)

    assert teams == {own.property_id: 5, other.property_id: "omitido"}
    assert api.sector_link_counts.calls == [((own.sector_id,), (own.property_id,))]


def test_FR009_SemAPermissaoDeVinculosNenhumaEquipeSaiENadaEConsultado(api) -> None:
    own, other = _two_units(api)
    _with_links_permission(own)

    teams = _teams(api, own.sector_id)

    assert teams == {own.property_id: "omitido", other.property_id: "omitido"}
    assert api.sector_link_counts.calls == []


def test_FR010_ComContagemForaSoAEquipeDoAlcanceFicaIndisponivel(api) -> None:
    own, other = _two_units(api)
    api.sector_link_counts.available = False
    _with_links_permission(own, PROPERTY_LINKS)

    assert _teams(api, own.sector_id) == {own.property_id: None, other.property_id: "omitido"}


def test_FR010_SemOVinculoDeQuemConsultaAEquipeFicaIndisponivel(api) -> None:
    own, other = _two_units(api)
    _with_links_permission(own, PROPERTY_LINKS).unavailable = True

    assert _teams(api, own.sector_id) == {own.property_id: None, other.property_id: None}
    assert api.sector_link_counts.calls == []
