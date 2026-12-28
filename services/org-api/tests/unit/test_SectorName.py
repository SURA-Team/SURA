from __future__ import annotations

import pytest

from org_api.domain.sector_name import normalize_sector_name


@pytest.mark.parametrize(
    "variant",
    ["Recepção", "RECEPÇÃO", "recepcao", "Recepcao", "  recepção  ", "RECEPCÃO"],
)
def test_VariacoesDeCaixaEAcentoTemAMesmaFormaDeComparacao(variant: str) -> None:
    assert normalize_sector_name(variant) == "recepcao"


def test_EspacosRepetidosEntreAsPalavrasNaoDiferenciamONome() -> None:
    assert normalize_sector_name("Alimentos  e   Bebidas") == normalize_sector_name(
        "alimentos e bebidas"
    )


def test_NomesDiferentesContinuamDiferentes() -> None:
    assert normalize_sector_name("Recepção") != normalize_sector_name("Reservas")


def test_CedilhaETilSaoTratadosComoAcento() -> None:
    assert normalize_sector_name("Manutenção") == normalize_sector_name("manutencao")
