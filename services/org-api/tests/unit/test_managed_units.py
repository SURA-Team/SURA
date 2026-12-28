"""Unidades de que a pessoa e gestor organizacional (SPEC-038, T005; D2; RN-ORG-113 a
RN-ORG-116).

As unidades concordam com `resolveOrganizationalManager`: cada uma resolve para a pessoa com a
mesma fonte, e nenhum outro par ativo resolve para ela.
"""

from __future__ import annotations

import pytest
from managed_units_support import NOW, Structure, build_property

from org_api.application.history_recorder import NO_HISTORY
from org_api.application.organizational_manager_queries import (
    ManagedPeople,
    ManagedSectorManager,
    ManagedUnit,
)
from org_api.domain.property import PropertyType
from org_api.domain.property_sector_managers import PropertySectorManagers


def _hotel_with_three_sectors(primary: str = "user-10") -> Structure:
    structure = Structure()
    structure.add_sector("sector-a", "Recepção")
    structure.add_sector("sector-b", "Governança")
    structure.add_sector("sector-c", "Manutenção")
    structure.link_sectors(PropertyType.HOTEL, "sector-a", "sector-b", "sector-c")
    structure.add_property(build_property("property-1", "Hotel Batel", primary=primary))
    return structure


def _pairs(units: tuple[ManagedUnit, ...]) -> list[tuple[str, str, str]]:
    return [(unit.property_id, unit.sector_id, unit.source) for unit in units]


def test_principal_da_propriedade_gere_todos_os_setores_do_tipo() -> None:
    units = _hotel_with_three_sectors().queries().managed_people("user-10").units

    assert [unit.sector_name for unit in units] == ["Governança", "Manutenção", "Recepção"]
    assert {unit.source for unit in units} == {"property"}
    assert units[0] == ManagedUnit("property-1", "Hotel Batel", "sector-b", "Governança", "property")


def test_principal_do_setor_tira_o_setor_do_principal_da_propriedade() -> None:
    structure = _hotel_with_three_sectors()
    structure.set_sector_managers("property-1", "sector-a", "user-20", "user-21")
    queries = structure.queries()

    assert _pairs(queries.managed_people("user-10").units) == [
        ("property-1", "sector-b", "property"),
        ("property-1", "sector-c", "property"),
    ]
    assert _pairs(queries.managed_people("user-20").units) == [("property-1", "sector-a", "sector")]
    # O adicional do setor nao e gestor (RN-ORG-116).
    assert queries.managed_people("user-21") == ManagedPeople()


def test_as_unidades_concordam_com_resolve() -> None:
    structure = _hotel_with_three_sectors()
    structure.set_sector_managers("property-1", "sector-c", "user-20")
    queries = structure.queries()

    for user_id in ("user-10", "user-20"):
        for unit in queries.managed_people(user_id).units:
            resolved = queries.resolve(unit.property_id, unit.sector_id)
            assert (resolved.manager_id, resolved.source) == (user_id, unit.source)


def test_responsavel_adicional_da_propriedade_nao_gere_nada() -> None:
    structure = Structure()
    structure.add_sector("sector-a", "Recepção")
    structure.link_sectors(PropertyType.HOTEL, "sector-a")
    structure.add_property(
        build_property("property-1", "Hotel Batel", primary="user-10", additional=("user-11",))
    )

    assert structure.queries().managed_people("user-11") == ManagedPeople()


def test_setor_inativo_e_setor_fora_do_tipo_nao_geram_unidade() -> None:
    structure = _hotel_with_three_sectors()
    finance = structure.add_sector("sector-d", "Financeiro")
    structure.add_sector("sector-e", "Lavanderia")
    structure.link_sectors(PropertyType.HOTEL, "sector-a", "sector-b", "sector-c", "sector-d")
    # Inativado depois do vinculo: continua no tipo, mas nao gera unidade.
    structure.sectors.save(finance.inactivated(NOW), NO_HISTORY)
    # Principal de um setor que nao e do tipo da propriedade.
    structure.set_sector_managers("property-1", "sector-e", "user-30")
    queries = structure.queries()

    assert "sector-d" not in [unit.sector_id for unit in queries.managed_people("user-10").units]
    assert queries.managed_people("user-30") == ManagedPeople()
    # Nem o principal desse setor chega ao da propriedade.
    assert queries.managed_people("user-10").sector_managers == ()


def test_propriedade_inativa_nao_gera_unidade() -> None:
    structure = _hotel_with_three_sectors()
    structure.set_sector_managers("property-1", "sector-a", "user-20")
    structure.add_property(build_property("property-1", "Hotel Batel").inactivate(NOW))
    queries = structure.queries()

    assert queries.managed_people("user-10") == ManagedPeople()
    assert queries.managed_people("user-20") == ManagedPeople()


def test_quem_nao_e_gestor_recebe_a_lista_vazia() -> None:
    assert _hotel_with_three_sectors().queries().managed_people("user-99") == ManagedPeople()


def test_gestor_de_duas_propriedades_vem_pelo_nome_da_propriedade() -> None:
    structure = _hotel_with_three_sectors()
    structure.add_sector("sector-x", "Cozinha")
    structure.link_sectors(PropertyType.HEADQUARTERS, "sector-x")
    structure.add_property(
        build_property("property-2", "Água Doce", property_type=PropertyType.HEADQUARTERS)
    )

    units = structure.queries().managed_people("user-10").units

    assert [unit.property_name for unit in units] == ["Água Doce"] + ["Hotel Batel"] * 3


def test_principal_do_setor_responde_ao_principal_da_propriedade() -> None:
    # DEC-093: so o principal do setor, e nao os demais colaboradores dele.
    structure = _hotel_with_three_sectors()
    structure.set_sector_managers("property-1", "sector-a", "user-20", "user-21")
    queries = structure.queries()

    assert queries.managed_people("user-10").sector_managers == (
        ManagedSectorManager("property-1", "Hotel Batel", "sector-a", "Recepção", "user-20"),
    )
    assert queries.managed_people("user-20").sector_managers == ()
    resolved = queries.resolve("property-1", "sector-a", "user-20")
    assert (resolved.manager_id, resolved.source) == ("user-10", "property")


def test_principal_da_propriedade_e_do_setor_ao_mesmo_tempo_fica_com_a_unidade() -> None:
    structure = _hotel_with_three_sectors()
    structure.set_sector_managers("property-1", "sector-a", "user-10", "user-21")

    people = structure.queries().managed_people("user-10")

    assert ("property-1", "sector-a", "sector") in _pairs(people.units)
    assert people.sector_managers == ()


def test_setor_inativo_nao_traz_o_principal_dele() -> None:
    structure = _hotel_with_three_sectors()
    structure.set_sector_managers("property-1", "sector-a", "user-20")
    reception = structure.sectors.get_by_ids(("sector-a",))["sector-a"]
    structure.sectors.save(reception.inactivated(NOW), NO_HISTORY)

    assert structure.queries().managed_people("user-10").sector_managers == ()


def test_os_responsaveis_do_setor_sao_lidos_uma_vez_por_propriedade(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """O painel, o menu e o detalhe perguntam a cada pedido: nao ha leitura por setor."""

    structure = _hotel_with_three_sectors()
    structure.set_sector_managers("property-1", "sector-c", "user-20")
    read_properties: list[str] = []
    lists_of_property = structure.sector_managers.lists_of_property

    def spy(property_id: str) -> tuple[PropertySectorManagers, ...]:
        read_properties.append(property_id)
        return lists_of_property(property_id)

    def no_single_read(property_id: str, sector_id: str) -> PropertySectorManagers:
        raise AssertionError(f"leitura do setor {sector_id} de {property_id}")

    monkeypatch.setattr(structure.sector_managers, "lists_of_property", spy)
    monkeypatch.setattr(structure.sector_managers, "get", no_single_read)

    people = structure.queries().managed_people("user-10")

    assert read_properties == ["property-1"]
    assert [unit.sector_id for unit in people.units] == ["sector-b", "sector-a"]
    assert [manager.user_id for manager in people.sector_managers] == ["user-20"]
