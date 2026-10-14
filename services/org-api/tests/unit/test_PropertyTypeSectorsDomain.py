"""Setores vinculados ao tipo de propriedade (TASK-ORG-002, ADR-017)."""

from __future__ import annotations

from org_api.domain.property import PropertyType
from org_api.domain.property_type_sectors import PropertyTypeSectors, unique_in_order


def test_TipoSemVinculoTemListaVaziaNaVersaoUm() -> None:
    empty = PropertyTypeSectors.empty(PropertyType.HOTEL)

    assert empty.sector_ids == ()
    assert empty.version == 1


def test_SubstituirSobeAVersaoETrocaALista() -> None:
    first = PropertyTypeSectors.empty(PropertyType.HOTEL).replaced_by(["a", "b"])
    second = first.replaced_by(["c"])

    assert (first.version, first.sector_ids) == (2, ("a", "b"))
    assert (second.version, second.sector_ids) == (3, ("c",))


def test_RepetidosSaoTratadosComoConjuntoMantendoAOrdem() -> None:
    replaced = PropertyTypeSectors.empty(PropertyType.HOTEL).replaced_by(["b", "a", "b", "a"])

    assert replaced.sector_ids == ("b", "a")


def test_ListaVaziaEUmaSubstituicaoValida() -> None:
    cleared = PropertyTypeSectors.empty(PropertyType.HOTEL).replaced_by(["a"]).replaced_by([])

    assert cleared.sector_ids == ()
    assert cleared.version == 3


def test_RetiradosSaoOsQueSaemDaListaAtual() -> None:
    current = PropertyTypeSectors(PropertyType.HOTEL, ("a", "b", "c"))

    assert current.removed_in(["b", "d"]) == ("a", "c")
    assert current.removed_in(["a", "b", "c"]) == ()
    assert current.removed_in([]) == ("a", "b", "c")


def test_UniqueInOrderNaoMudaListaSemRepetidos() -> None:
    assert unique_in_order(["x", "y"]) == ("x", "y")
    assert unique_in_order([]) == ()
