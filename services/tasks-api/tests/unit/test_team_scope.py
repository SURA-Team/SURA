"""Equipe do gestor organizacional (SPEC-038, T010; FR-002, FR-009; ADR-061).

A equipe e derivada a cada pedido das unidades do gestor (Estrutura) e das pessoas ativas
nelas (Usuarios), sem o proprio gestor. Dependencia fora do ar: 503 (*fail closed*).
"""

from __future__ import annotations

import pytest
from stubs import FakeManagedUnits, FakeUsers

from tasks_api.application.errors import (
    DependencyUnavailableError,
    InvalidFieldError,
    TeamNotManagerError,
)
from tasks_api.application.team_scope import TeamScope


@pytest.fixture
def units() -> FakeManagedUnits:
    units = FakeManagedUnits()
    units.give("gestor", "hotel-1", "recepcao", property_name="Hotel Batel")
    units.give("gestor", "hotel-1", "governanca", property_name="Hotel Batel")
    return units


@pytest.fixture
def users() -> FakeUsers:
    users = FakeUsers()
    users.put("gestor", "active", "hotel-1", "recepcao", name="Gestor")
    users.put("ana", "active", "hotel-1", "recepcao", name="Ana")
    users.put("bia", "active", "hotel-1", "governanca", name="Bia")
    users.put("caio", "active", "hotel-1", "cozinha", name="Caio")
    users.put("duda", "inactive", "hotel-1", "recepcao", name="Duda")
    users.put("eva", "active", "hotel-2", "recepcao", name="Eva")
    return users


def _ids(scope: TeamScope, **filters: str) -> list[str]:
    return [member.entry.id for member in scope.team("gestor", "corr", **filters).members]


def test_equipe_e_quem_esta_ativo_nas_unidades_sem_o_proprio_gestor(
    units: FakeManagedUnits, users: FakeUsers
) -> None:
    scope = TeamScope(units, users)

    assert _ids(scope) == ["ana", "bia"]
    # Uma chamada por propriedade, com os setores das unidades (D3).
    assert users.team_listings == [("hotel-1", ("recepcao", "governanca"))]


def test_quem_nao_e_gestor_de_nada_e_recusado(users: FakeUsers) -> None:
    scope = TeamScope(FakeManagedUnits(), users)

    with pytest.raises(TeamNotManagerError):
        scope.team("ana", "corr")
    with pytest.raises(TeamNotManagerError):
        scope.manages("ana", "bia", "corr")
    assert scope.reads("ana", "bia", "corr") is False


def test_fr_009_transferencia_e_troca_do_principal_valem_no_pedido_seguinte(
    units: FakeManagedUnits, users: FakeUsers
) -> None:
    scope = TeamScope(units, users)
    assert scope.manages("gestor", "ana", "corr")

    # Transferida para a cozinha, que nao e unidade do gestor.
    users.put("ana", "active", "hotel-1", "cozinha", name="Ana")
    assert _ids(scope) == ["bia"]
    assert not scope.manages("gestor", "ana", "corr")

    # O principal trocou: o gestor deixa de ter a governanca.
    units.units["gestor"] = units.units["gestor"][:1]
    assert _ids(scope) == []


def test_can_assign_so_para_a_mesma_propriedade_do_gestor(users: FakeUsers) -> None:
    units = FakeManagedUnits()
    units.give("gestor", "hotel-1", "recepcao", property_name="Hotel Batel")
    units.give("gestor", "hotel-2", "recepcao", property_name="Hotel Centro")

    members = TeamScope(units, users).team("gestor", "corr").members

    # A propriedade de cada pessoa distingue as equipes (TAR 38.08 e 38.16).
    assert [(m.entry.id, m.can_assign, m.property_name) for m in members] == [
        ("ana", True, "Hotel Batel"),
        ("eva", False, "Hotel Centro"),
    ]


def test_filtro_por_unidade_e_unidade_que_nao_e_do_gestor(
    units: FakeManagedUnits, users: FakeUsers
) -> None:
    scope = TeamScope(units, users)

    assert _ids(scope, property_id="hotel-1", sector_id="governanca") == ["bia"]
    assert _ids(scope, property_id="hotel-1") == ["ana", "bia"]
    with pytest.raises(InvalidFieldError) as error:
        scope.team("gestor", "corr", property_id="hotel-1", sector_id="cozinha")
    assert error.value.field == "sectorId"
    with pytest.raises(InvalidFieldError) as error:
        scope.team("gestor", "corr", sector_id="recepcao")
    assert error.value.field == "propertyId"


def test_le_a_tarefa_so_de_quem_esta_na_unidade_e_nunca_a_propria(
    units: FakeManagedUnits, users: FakeUsers
) -> None:
    scope = TeamScope(units, users)

    assert scope.reads("gestor", "ana", "corr")
    assert not scope.reads("gestor", "caio", "corr")
    assert not scope.reads("gestor", "duda", "corr")
    assert not scope.reads("gestor", "gestor", "corr")
    assert not scope.reads("gestor", "inexistente", "corr")


@pytest.mark.parametrize("down", ["org", "users"])
def test_dependencia_fora_do_ar_derruba_o_pedido(
    units: FakeManagedUnits, users: FakeUsers, down: str
) -> None:
    if down == "org":
        units.down = True
    else:
        users.down = True
    scope = TeamScope(units, users)

    with pytest.raises(DependencyUnavailableError):
        scope.team("gestor", "corr")
    with pytest.raises(DependencyUnavailableError):
        scope.reads("gestor", "ana", "corr")


def test_mede_a_latencia_de_cada_dependencia(units: FakeManagedUnits, users: FakeUsers) -> None:
    team = TeamScope(units, users).team("gestor", "corr")

    assert set(team.latencies_ms) == {"org-api", "users-api"}


def test_principal_de_setor_entra_sozinho_na_equipe_do_principal_da_propriedade(
    units: FakeManagedUnits, users: FakeUsers
) -> None:
    # DEC-093: Caio e o principal da cozinha; Fabio trabalha nela e responde a ele.
    units.give("gestor", "hotel-1", "cozinha", only_user_id="caio")
    users.put("fabio", "active", "hotel-1", "cozinha", name="Fabio")
    scope = TeamScope(units, users)

    assert _ids(scope) == ["ana", "bia", "caio"]
    assert _ids(scope, property_id="hotel-1", sector_id="cozinha") == ["caio"]
    assert scope.reads("gestor", "caio", "corr")
    assert not scope.reads("gestor", "fabio", "corr")
    # A cozinha inteira nunca e pedida ao Servico de Usuarios.
    assert all("cozinha" not in sectors for _, sectors in users.team_listings)


def test_principal_de_setor_sem_vinculo_vigente_no_par_fica_fora(
    units: FakeManagedUnits, users: FakeUsers
) -> None:
    units.give("gestor", "hotel-1", "cozinha", only_user_id="caio")
    scope = TeamScope(units, users)

    users.put("caio", "active", "hotel-2", "cozinha", name="Caio")
    assert _ids(scope) == ["ana", "bia"]
    assert not scope.reads("gestor", "caio", "corr")

    users.put("caio", "inactive", "hotel-1", "cozinha", name="Caio")
    assert _ids(scope) == ["ana", "bia"]


def test_quem_so_tem_principais_de_setor_tambem_e_gestor(users: FakeUsers) -> None:
    units = FakeManagedUnits()
    units.give("gestor", "hotel-1", "cozinha", only_user_id="caio")

    assert _ids(TeamScope(units, users)) == ["caio"]
    assert users.team_listings == []
