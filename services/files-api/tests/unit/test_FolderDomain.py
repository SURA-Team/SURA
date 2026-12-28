"""Pasta: nome e unidade dona (SPEC-002, T008; FR-002, FR-023; ADR-054, item 2)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from files_api.domain.folder import (
    Folder,
    InvalidFolderNameError,
    OwnerUnit,
    PropertyType,
    folder_name_key,
    normalize_folder_name,
)

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)


class TestNome:
    def test_TiraOsEspacosDasPontas(self) -> None:
        assert normalize_folder_name("  Notas fiscais  ") == "Notas fiscais"

    @pytest.mark.parametrize("raw", ["", "   ", "a" * 256, "Notas\tfiscais", "Notas\x00"])
    def test_RecusaVazioLongoOuComControle(self, raw: str) -> None:
        with pytest.raises(InvalidFolderNameError):
            normalize_folder_name(raw)

    def test_AceitaAte255Caracteres(self) -> None:
        assert normalize_folder_name("a" * 255) == "a" * 255

    def test_ChaveDoNomeNaoDiferenciaMaiusculas(self) -> None:
        # FR-023, `DEC-081` q2: "notas FISCAIS" repete "Notas fiscais".
        assert folder_name_key("notas FISCAIS") == folder_name_key("Notas fiscais")


class TestUnidadeDona:
    def test_NoHotelAPastaEDaPropriedade(self) -> None:
        owner = OwnerUnit.for_root("property-hotel", PropertyType.HOTEL, "sector-reception")

        assert owner == OwnerUnit("property-hotel")

    def test_NaSedeAPastaEDoSetorNaPropriedade(self) -> None:
        owner = OwnerUnit.for_root("property-hq", PropertyType.HEADQUARTERS, "sector-finance")

        assert owner == OwnerUnit("property-hq", "sector-finance")

    def test_NaSedeSemSetorNaoHaUnidadeDona(self) -> None:
        assert OwnerUnit.for_root("property-hq", PropertyType.HEADQUARTERS, None) is None

    def test_SubpastaHerdaAUnidadeDonaDaPastaMae(self) -> None:
        # `DEC-080` q1: a subpasta e da unidade dona da pasta-mae, qualquer que seja o
        # vinculo de quem a cria.
        parent = Folder.create(
            "folder-1", "Notas fiscais", OwnerUnit("property-hq", "sector-finance"), "user-ana", NOW
        )

        child = Folder.create(
            "folder-2", "2026", OwnerUnit("property-hotel"), "user-ana", NOW, parent=parent
        )

        assert child.owner == parent.owner
        assert child.parent_id == "folder-1"

    def test_RenomearEExcluirMantemAUnidadeDona(self) -> None:
        folder = Folder.create("folder-1", "A", OwnerUnit("property-hotel"), "user-1", NOW)

        renamed = folder.renamed("B", NOW)
        deleted = renamed.deleted("user-2", NOW)

        assert renamed.name == "B"
        assert renamed.owner == folder.owner
        assert deleted.is_deleted
        assert deleted.deleted_by_id == "user-2"
