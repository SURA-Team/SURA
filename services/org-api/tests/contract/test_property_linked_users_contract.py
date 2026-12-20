"""Contrato de `listPropertyLinkedUsers` com `sectorId` e `search` (SPEC-009, T022): caso
US1-3, `jobTitle` presente e omitido, `SECTOR_NOT_FOUND` e o e-mail so com
`users.personalData.read` (research D5)."""

from __future__ import annotations

import pytest
from property_contract_support import (
    PERSONAL_DATA_TOKEN,
    READER_TOKEN,
    ContractContext,
)
from property_sector_contract_support import (
    SectorSetup,
    add_job_title,
    create_sector,
    link_to_type,
    setup_sector,
)

from org_api.application.ports.property_user_links import PropertyUserLink
from org_api.application.ports.sector_link_counter import SectorLinkCount

URL = "/api/v1/properties/{id}/linked-users"


def _link(
    user_id: str, sector_id: str, name: str, job_title_id: str = "job-title-receptionist"
) -> PropertyUserLink:
    return PropertyUserLink(
        user_id=user_id,
        email=f"{user_id}@exemplo.com",
        sector_id=sector_id,
        job_title_id=job_title_id,
        name=name,
    )


@pytest.fixture
def setup(api: ContractContext) -> SectorSetup:
    """Recepcao com tres colaboradores e Governanca com um, na mesma propriedade."""

    reception = setup_sector(api)
    housekeeping = create_sector(api, "Governança")
    link_to_type(api, housekeeping)
    add_job_title(api, reception.sector_id, "job-title-receptionist", "Recepcionista")
    api.user_links.links[reception.property_id] = [
        _link("user-1", reception.sector_id, "Adriana Almeida"),
        _link("user-2", housekeeping, "Bruna Érica"),
        _link("user-3", reception.sector_id, "Érica Souza"),
        _link("user-4", reception.sector_id, "Marina Lima", job_title_id="job-title-sem-cadastro"),
    ]

    return reception


def _get(api: ContractContext, setup: SectorSetup, token: str = READER_TOKEN, **params: str):  # type: ignore[no-untyped-def]
    return api.raw_client.get(
        URL.format(id=setup.property_id), params=params, headers=api.headers(token)
    )


def test_FiltroPorSetorPaginaETotalIgualAoDoDetalhe(
    api: ContractContext, setup: SectorSetup
) -> None:
    """US1-3: o total da lista do setor e o `collaboratorsCount` de `getPropertySector`."""

    api.sector_link_counts.counts[(setup.sector_id, setup.property_id)] = SectorLinkCount(3, 0)

    response = _get(api, setup, sectorId=setup.sector_id, page="1", pageSize="2")
    detail = api.raw_client.get(setup.detail_url, headers=api.headers(READER_TOKEN))

    assert response.status_code == 200
    data = response.json()["data"]
    assert [item["id"] for item in data["items"]] == ["user-1", "user-3"]
    assert data["pagination"] == {"page": 1, "pageSize": 2, "totalItems": 3, "totalPages": 2}
    assert data["pagination"]["totalItems"] == detail.json()["data"]["collaboratorsCount"]
    assert api.user_links.filters == [(setup.sector_id, None)]


def test_BuscaNoNomeSemDiferenciarMaiusculasEAcentosERepassada(
    api: ContractContext, setup: SectorSetup
) -> None:
    response = _get(api, setup, sectorId=setup.sector_id, search="ERICA")

    assert [item["name"] for item in response.json()["data"]["items"]] == ["Érica Souza"]
    assert response.json()["data"]["pagination"]["totalItems"] == 1
    assert api.user_links.filters == [(setup.sector_id, "ERICA")]


def test_BuscaSemSetorProcuraEmTodaAPropriedade(api: ContractContext, setup: SectorSetup) -> None:
    response = _get(api, setup, search="érica")

    assert [item["id"] for item in response.json()["data"]["items"]] == ["user-2", "user-3"]


def test_CargoVemDoCadastroDeCargosEEOmitidoSemEle(
    api: ContractContext, setup: SectorSetup
) -> None:
    items = {
        item["id"]: item
        for item in _get(api, setup, sectorId=setup.sector_id).json()["data"]["items"]
    }

    assert items["user-1"] == {
        "id": "user-1",
        "name": "Adriana Almeida",
        "sector": {"id": setup.sector_id, "name": "Recepção"},
        "jobTitle": {"id": "job-title-receptionist", "name": "Recepcionista"},
    }
    # Cargo que este servico nao conhece: o campo nao aparece.
    assert "jobTitle" not in items["user-4"]


def test_EmailSoComDadosPessoais(api: ContractContext, setup: SectorSetup) -> None:
    without = _get(api, setup, sectorId=setup.sector_id).json()["data"]["items"][0]
    with_personal = _get(api, setup, PERSONAL_DATA_TOKEN, sectorId=setup.sector_id).json()[
        "data"
    ]["items"][0]

    assert "email" not in without
    assert with_personal["email"] == "user-1@exemplo.com"


@pytest.mark.parametrize("sector", ["sector-inexistente", "fora-do-tipo"])
def test_SetorInexistenteOuForaDoTipoE404(
    api: ContractContext, setup: SectorSetup, sector: str
) -> None:
    sector_id = create_sector(api, "Financeiro") if sector == "fora-do-tipo" else sector

    response = _get(api, setup, sectorId=sector_id)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "SECTOR_NOT_FOUND"
    assert api.user_links.calls == []


@pytest.mark.parametrize(
    "params",
    [{"search": ""}, {"search": "a" * 101}, {"sectorId": ""}],
    ids=["busca-vazia", "busca-longa", "setor-vazio"],
)
def test_FiltroInvalidoE400(api: ContractContext, setup: SectorSetup, params) -> None:  # type: ignore[no-untyped-def]
    response = _get(api, setup, **params)

    assert response.status_code == 400
    assert response.json()["error"]["details"]["field"] == next(iter(params))


# SPEC-018, T043 (research D5; DEC-075 q2): `pendingInvitationsCount` so na primeira
# pagina, sem `sectorId` e sem `search`, lido na hora por `countPropertyUserLinks`.
# Sem a contagem, o campo e omitido, e a lista continua em 200.


def test_ConvitesPendentesNaPrimeiraPagina(api: ContractContext, setup: SectorSetup) -> None:
    api.counter.pending_invitations[setup.property_id] = 2

    response = _get(api, setup)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["pendingInvitationsCount"] == 2
    assert len(data["items"]) == 4
    assert api.counter.link_calls == [[setup.property_id]]


def test_SemConvitesPendentesDevolveZero(api: ContractContext, setup: SectorSetup) -> None:
    response = _get(api, setup)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["pendingInvitationsCount"] == 0


@pytest.mark.parametrize(
    "params",
    [
        {"page": "2", "pageSize": "2"},
        {"search": "erica"},
    ],
)
def test_SemAContagemForaDaPrimeiraPaginaOuComBusca(
    api: ContractContext, setup: SectorSetup, params: dict[str, str]
) -> None:
    api.counter.pending_invitations[setup.property_id] = 2

    response = _get(api, setup, **params)

    assert response.status_code == 200, response.text
    assert "pendingInvitationsCount" not in response.json()["data"]
    assert api.counter.link_calls == []


def test_SemAContagemComFiltroDeSetor(api: ContractContext, setup: SectorSetup) -> None:
    api.counter.pending_invitations[setup.property_id] = 2

    response = _get(api, setup, sectorId=setup.sector_id)

    assert response.status_code == 200, response.text
    assert "pendingInvitationsCount" not in response.json()["data"]
    assert api.counter.link_calls == []


def test_ContagemIndisponivelOmiteOCampoEMantemALista(
    api: ContractContext, setup: SectorSetup
) -> None:
    api.counter.available = False

    response = _get(api, setup)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert "pendingInvitationsCount" not in data
    assert len(data["items"]) == 4
    assert api.counter.link_calls == [[setup.property_id]]
