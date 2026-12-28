"""Contrato de `getOrganizationalManagerUnits` (SPEC-038, T005; D2; ADR-061).

Operacao interna do Servico de Gerenciamento de Tarefas, com o token de servico do ADR-031.
A resposta e conferida contra o contrato de Estrutura Organizacional (`ManagedUnitsResult`).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from contract_schema import assert_matches_response
from property_contract_support import ContractContext
from sura_common.service_auth import ServiceTokenVerifier
from sura_common.service_auth.testing import ServiceTokenIssuer

from org_api.api.dependencies import get_org_settings
from org_api.api.internal_auth import (
    INTERNAL_OPERATION_CONSUMERS,
    SERVICE_IDENTIFIER,
    get_service_token_verifier,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.property_sector_managers import SectorManager
from org_api.domain.sector import Sector, SectorType
from org_api.main import app
from org_api.settings import load_org_settings

PATH = "/api/v1/organizational-managers/managed-units"
OPERATION = "getOrganizationalManagerUnits"
TASKS = "gerenciamento-de-tarefas"
PROTECTED_ENVS = ["development", "production"]
ISSUER = ServiceTokenIssuer()
NOW = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def _property(property_id: str, name: str) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id[-1].zfill(4)}",
        data=PropertyData(
            name=name,
            document=f"4690519300012{property_id[-1]}",
            type=PropertyType.HOTEL,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Avenida Central, 120 — Centro",
            managers=(PropertyManagerAssignment("user-10", primary=True, started_at=NOW),),
        ),
        created_at=NOW,
        updated_at=NOW,
    )


@pytest.fixture
def seeded(api: ContractContext) -> ContractContext:
    """Hotel Batel com Recepcao e Governanca; a Governanca tem principal proprio."""

    for sector_id, name in (("sector-reception", "Recepção"), ("sector-housekeeping", "Governança")):
        api.sector_repository.save(
            Sector.new(sector_id, name, SectorType.OPERATIONAL, NOW, code=f"SET-{sector_id}"),
            NO_HISTORY,
        )
    current = api.type_sectors.get(PropertyType.HOTEL)
    api.type_sectors.replace(
        PropertyType.HOTEL,
        ("sector-reception", "sector-housekeeping"),
        current.version,
        NO_HISTORY,
    )
    api.repository.save(_property("property-1", "Hotel Batel"), NO_HISTORY)
    listing = api.sector_managers.get("property-1", "sector-housekeeping")
    api.sector_managers.replace(
        "property-1",
        "sector-housekeeping",
        [SectorManager("user-20", True, 0, NOW, "admin")],
        listing.version,
        lambda *args: (),
    )

    return api


def _data(response: Any) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    body = response.json()
    assert_matches_response(body, OPERATION, 200)
    return body["data"]


def _units(response: Any) -> list[dict[str, Any]]:
    return _data(response)["units"]


def test_consumidor_e_o_servico_de_tarefas() -> None:
    # `x-sura-consumidor: [gerenciamento-de-tarefas]`.
    assert INTERNAL_OPERATION_CONSUMERS[OPERATION] == {TASKS}


def test_principal_da_propriedade_e_principal_do_setor(seeded: ContractContext) -> None:
    assert _units(seeded.client.get(PATH, params={"userId": "user-10"})) == [
        {
            "propertyId": "property-1",
            "propertyName": "Hotel Batel",
            "sectorId": "sector-reception",
            "sectorName": "Recepção",
            "source": "property",
        }
    ]
    assert _units(seeded.client.get(PATH, params={"userId": "user-20"})) == [
        {
            "propertyId": "property-1",
            "propertyName": "Hotel Batel",
            "sectorId": "sector-housekeeping",
            "sectorName": "Governança",
            "source": "sector",
        }
    ]


def test_principal_do_setor_vem_a_parte_para_o_principal_da_propriedade(
    seeded: ContractContext,
) -> None:
    # DEC-093: a Governanca nao e unidade do user-10, mas o principal dela responde a ele.
    data = _data(seeded.client.get(PATH, params={"userId": "user-10"}))

    assert data["sectorManagers"] == [
        {
            "propertyId": "property-1",
            "propertyName": "Hotel Batel",
            "sectorId": "sector-housekeeping",
            "sectorName": "Governança",
            "userId": "user-20",
        }
    ]
    assert _data(seeded.client.get(PATH, params={"userId": "user-20"}))["sectorManagers"] == []


def test_resolve_concorda_com_as_unidades(seeded: ContractContext) -> None:
    response = seeded.client.get(
        "/api/v1/organizational-managers/resolve",
        params={"propertyId": "property-1", "sectorId": "sector-housekeeping"},
    )

    assert response.json()["data"] == {"managerId": "user-20", "source": "sector"}

    # Com `userId` do proprio principal, o gestor e o da propriedade (DEC-093).
    response = seeded.client.get(
        "/api/v1/organizational-managers/resolve",
        params={
            "propertyId": "property-1",
            "sectorId": "sector-housekeeping",
            "userId": "user-20",
        },
    )

    assert response.json()["data"] == {"managerId": "user-10", "source": "property"}


def test_quem_nao_e_gestor_recebe_a_lista_vazia(seeded: ContractContext) -> None:
    data = _data(seeded.client.get(PATH, params={"userId": "user-99"}))

    assert data == {"units": [], "sectorManagers": []}


def test_nao_exige_token_de_usuario(seeded: ContractContext) -> None:
    _units(seeded.raw_client.get(PATH, params={"userId": "user-10"}))

    assert seeded.resolver.calls == []


@pytest.mark.parametrize(
    ("params", "field"),
    [({}, "userId"), ({"userId": ""}, "userId"), ({"userId": "x" * 65}, "userId"),
     ({"userId": "user-10", "propertyId": "p"}, "propertyId")],
    ids=["sem-userId", "userId-vazio", "userId-com-65", "parametro-desconhecido"],
)
def test_parametro_fora_do_formato_e_400_sem_ecoar(
    seeded: ContractContext, params: dict[str, str], field: str
) -> None:
    response = seeded.client.get(PATH, params=params)

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": field}
    assert "x" * 65 not in response.text


def _use_environment(env: str) -> None:
    settings = load_org_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": "segredo-de-teste"})
    verifier = ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=settings.jwt_issuer, audience=SERVICE_IDENTIFIER
    )
    app.dependency_overrides[get_org_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: verifier


def _call(seeded: ContractContext, token: str | None = None) -> Any:
    headers = {} if token is None else {"Authorization": f"Bearer {token}"}
    return seeded.raw_client.get(PATH, params={"userId": "user-10"}, headers=headers)


@pytest.mark.parametrize("env", PROTECTED_ENVS)
def test_servico_de_tarefas_com_token_e_atendido(seeded: ContractContext, env: str) -> None:
    _use_environment(env)

    assert len(_units(_call(seeded, ISSUER.issue(caller=TASKS, audience=SERVICE_IDENTIFIER)))) == 1


@pytest.mark.parametrize("env", PROTECTED_ENVS)
@pytest.mark.parametrize("caller", ["chat", "usuarios", "arquivos"])
def test_outro_servico_e_recusado_com_403(seeded: ContractContext, env: str, caller: str) -> None:
    _use_environment(env)

    response = _call(seeded, ISSUER.issue(caller=caller, audience=SERVICE_IDENTIFIER))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert "Hotel Batel" not in response.text


@pytest.mark.parametrize("env", PROTECTED_ENVS)
def test_sem_token_de_servico_e_401(seeded: ContractContext, env: str) -> None:
    _use_environment(env)

    response = _call(seeded)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
