"""Contrato de `getPropertySector` (SPEC-009, T021): casos US1-1, US1-2, US1-4 e US1-5 de
`contracts/casos-de-teste.md`, o `ETag` e o Servico de Usuarios indisponivel."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from property_contract_support import (
    READER_TOKEN,
    WITHOUT_PROPERTY_READ_TOKEN,
    ContractContext,
)
from property_sector_contract_support import (
    ScopedSectors,
    SectorSetup,
    add_job_title,
    create_sector,
    make_collaborators,
    scoped_sectors,
    seed_managers,
    setup_sector,
)

from org_api.application.ports.sector_link_counter import SectorLinkCount
from org_api.domain.permissions import PROPERTIES_READ


def _get(api: ContractContext, setup: SectorSetup, token: str = READER_TOKEN):  # type: ignore[no-untyped-def]
    return api.raw_client.get(setup.detail_url, headers=api.headers(token))


def test_DetalheComColaboradoresResponsaveisECargos(api: ContractContext) -> None:
    """US1-1: situacao, responsaveis com o principal, colaboradores, cargos e `ETag`."""

    setup = setup_sector(api)
    add_job_title(api, setup.sector_id, "job-title-receptionist", "Recepcionista")
    make_collaborators(api, setup, "user-21", "user-34")
    seed_managers(api, setup, ("user-34", False), ("user-21", True))
    api.sector_link_counts.counts[(setup.sector_id, setup.property_id)] = SectorLinkCount(21, 2)
    api.managers.lookup_calls.clear()

    response = _get(api, setup)

    assert response.status_code == 200
    assert response.headers["ETag"] == '"v2"'
    assert response.json() == {
        "success": True,
        "data": {
            "propertyId": setup.property_id,
            "sector": {
                "id": setup.sector_id,
                "code": "SET-0001",
                "name": "Recepção",
                "type": "operational",
            },
            "link": {"status": "withCollaborators", "propertyType": "hotel"},
            "managers": [
                {"id": "user-21", "name": "Responsável user-21", "primary": True},
                {"id": "user-34", "name": "Responsável user-34", "primary": False},
            ],
            "reference": {
                "source": "sector",
                "manager": {"id": "user-21", "name": "Responsável user-21"},
            },
            # Convites pendentes nao contam (contrato, "Colaboradores ativos").
            "collaboratorsCount": 21,
            "jobTitles": [
                {
                    "id": "job-title-receptionist",
                    "code": "CAR-0001",
                    "name": "Recepcionista",
                    "status": "active",
                    "parentJobTitleId": None,
                    # SPEC-007: o `JobTitle` do contrato ganhou `updatedAt`.
                    "updatedAt": "2026-11-20T09:00:00Z",
                }
            ],
        },
    }
    # Uma contagem do par e uma consulta de nomes, sem o setor (plano, metas de desempenho).
    assert api.sector_link_counts.calls == [((setup.sector_id,), (setup.property_id,))]
    assert api.managers.lookup_calls == [(("user-21", "user-34"), None)]


@pytest.mark.parametrize(
    ("linked", "pending", "status"),
    [(0, 1, "withCollaborators"), (0, 0, "withoutCollaborators")],
    ids=["so-convite-pendente", "sem-ninguem"],
)
def test_SituacaoPeloColaboradorOuConvitePendente(
    api: ContractContext, linked: int, pending: int, status: str
) -> None:
    setup = setup_sector(api)
    api.sector_link_counts.counts[(setup.sector_id, setup.property_id)] = SectorLinkCount(
        linked, pending
    )

    data = _get(api, setup).json()["data"]

    assert data["link"]["status"] == status
    assert data["collaboratorsCount"] == linked


def test_SemResponsavelEspecificoValeOPrincipalDaPropriedade(api: ContractContext) -> None:
    """US1-2: lista vazia na versao 1, e a referencia e o principal da propriedade."""

    setup = setup_sector(api)

    response = _get(api, setup)
    data = response.json()["data"]

    assert response.headers["ETag"] == '"v1"'
    assert data["managers"] == []
    assert data["reference"] == {
        "source": "property",
        "manager": {"id": "user-10", "name": "Responsável user-10"},
    }
    assert data["jobTitles"] == []


def test_ListaSemPrincipalVoltaAoPrincipalDaPropriedade(api: ContractContext) -> None:
    """Depois da saida do principal com dois ou mais restantes (`RN-ORG-47`)."""

    setup = setup_sector(api)
    seed_managers(api, setup, ("user-21", False), ("user-34", False))

    data = _get(api, setup).json()["data"]

    assert [item["primary"] for item in data["managers"]] == [False, False]
    assert data["reference"]["source"] == "property"
    assert data["reference"]["manager"]["id"] == "user-10"


def test_PropriedadeInativaNaoTemResponsavelNaReferencia(api: ContractContext) -> None:
    setup = setup_sector(api)
    inactivated = api.client.post(
        f"/api/v1/properties/{setup.property_id}/inactivate", headers=api.headers()
    )
    assert inactivated.status_code == 200, inactivated.text

    data = _get(api, setup).json()["data"]

    assert data["reference"] == {"source": "property"}


def test_PropriedadeInexistenteE404(api: ContractContext) -> None:
    sector_id = create_sector(api)

    response = _get(api, SectorSetup("property-inexistente", sector_id))

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PROPERTY_NOT_FOUND"


def test_SetorInexistenteE404(api: ContractContext) -> None:
    setup = setup_sector(api)

    response = _get(api, SectorSetup(setup.property_id, "sector-inexistente"))

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "SECTOR_NOT_FOUND"


def test_SetorQueNaoEDoTipoDaPropriedadeE404(api: ContractContext) -> None:
    setup = setup_sector(api)
    # Existe, mas nao esta vinculado ao tipo hotel (ADR-017).
    outside = create_sector(api, "Financeiro")

    response = _get(api, SectorSetup(setup.property_id, outside))

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "SECTOR_NOT_FOUND"
    assert api.sector_link_counts.calls == []


def test_SemLeituraDePropriedadeE403(api: ContractContext) -> None:
    """US1-5: `structures.sectors.read` sozinho nao consulta o detalhe."""

    setup = setup_sector(api)

    response = _get(api, setup, WITHOUT_PROPERTY_READ_TOKEN)

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {"requiredPermission": PROPERTIES_READ}


def test_SemTokenE401(api: ContractContext) -> None:
    setup = setup_sector(api)

    response = api.raw_client.get(setup.detail_url)

    assert response.status_code == 401


def test_UsersApiIndisponivelRespondeSemNomesESemContagem(api: ContractContext) -> None:
    """Caso de borda: 200, `collaboratorsCount` e `link.status` nulos, sem `name`."""

    setup = setup_sector(api)
    seed_managers(api, setup, ("user-21", True))
    api.sector_link_counts.available = False
    api.managers.lookup_available = False

    response = _get(api, setup)
    data = response.json()["data"]

    assert response.status_code == 200
    assert data["collaboratorsCount"] is None
    assert data["link"] == {"status": None, "propertyType": "hotel"}
    assert data["managers"] == [{"id": "user-21", "primary": True}]
    assert data["reference"] == {"source": "sector", "manager": {"id": "user-21"}}


# Escopo `property` de `structures.properties.read` (SPEC-020; DEC-016, q1)


@pytest.fixture
def scope() -> Iterator[ScopedSectors]:
    yield from scoped_sectors(PROPERTIES_READ)


@pytest.mark.parametrize("profile", ["PR", "AM", "SE"])
def test_ComEscopoConsultaAPropriaPropriedade(scope: ScopedSectors, profile: str) -> None:
    response = scope.ctx.raw_client.get(
        scope.own.detail_url, headers=scope.ctx.headers(profile)
    )

    assert response.status_code == 200


def test_ComEscopoOutraPropriedadeE403(scope: ScopedSectors) -> None:
    response = scope.ctx.raw_client.get(scope.other.detail_url, headers=scope.ctx.headers("PR"))

    assert response.status_code == 403


def test_ComEscopoPropriedadeInexistenteE403(scope: ScopedSectors) -> None:
    missing = SectorSetup("property-inexistente", scope.own.sector_id)

    response = scope.ctx.raw_client.get(missing.detail_url, headers=scope.ctx.headers("PR"))

    assert response.status_code == 403


def test_ComEscopoSemVinculoE403(scope: ScopedSectors) -> None:
    response = scope.ctx.raw_client.get(scope.own.detail_url, headers=scope.ctx.headers("SV"))

    assert response.status_code == 403
