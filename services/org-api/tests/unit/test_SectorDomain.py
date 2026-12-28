from __future__ import annotations

from datetime import UTC, datetime

import pytest

from org_api.domain.sector import (
    Sector,
    SectorAlreadyInactiveError,
    SectorStatus,
    SectorType,
    format_sector_code,
)

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)
LATER = datetime(2026, 10, 13, 9, 30, tzinfo=UTC)


def test_SetorNovoNasceAtivoESemPresenca() -> None:
    sector = Sector.new("sector-1", "Recepção", SectorType.OPERATIONAL, NOW, code="SET-sector-1")

    assert sector.status is SectorStatus.ACTIVE
    assert sector.is_active is True
    assert sector.presence == ()
    assert sector.created_at == sector.updated_at == NOW
    assert sector.version == 1


def test_NomeNormalizadoIgnoraCaixaEAcento() -> None:
    sector = Sector.new("sector-1", "RECEPÇÃO", SectorType.OPERATIONAL, NOW, code="SET-sector-1")

    assert sector.name == "RECEPÇÃO"
    assert sector.normalized_name == "recepcao"


def test_TiposDoContrato() -> None:
    assert [item.value for item in SectorType] == ["operational", "administrative", "support"]


def test_EdicaoTrocaNomeETipoEIncrementaAVersao() -> None:
    sector = Sector.new("sector-1", "Recepção", SectorType.OPERATIONAL, NOW, code="SET-sector-1")

    edited = sector.edited("Recepção e Concierge", SectorType.SUPPORT, LATER)

    assert edited.name == "Recepção e Concierge"
    assert edited.type is SectorType.SUPPORT
    assert edited.status is SectorStatus.ACTIVE
    assert edited.created_at == NOW
    assert edited.updated_at == LATER
    assert edited.version == 2


def test_InativacaoMudaASituacaoEIncrementaAVersao() -> None:
    sector = Sector.new("sector-1", "Recepção", SectorType.OPERATIONAL, NOW, code="SET-sector-1")

    inactive = sector.inactivated(LATER)

    assert inactive.status is SectorStatus.INACTIVE
    assert inactive.is_active is False
    assert inactive.updated_at == LATER
    assert inactive.version == 2


def test_InativarSetorJaInativoELancaErro() -> None:
    inactive = Sector.new("sector-1", "Recepção", SectorType.OPERATIONAL, NOW, code="SET-sector-1").inactivated(LATER)

    with pytest.raises(SectorAlreadyInactiveError):
        inactive.inactivated(LATER)


def test_CodigoDoSetorTemPrefixoSetEQuatroDigitos() -> None:
    assert format_sector_code(1) == "SET-0001"
    assert format_sector_code(42) == "SET-0042"


def test_CodigoAcimaDe9999ContinuaSemAlterarOsAnteriores() -> None:
    """`RN-ORG-66`: acima de 9999 a numeracao continua com mais digitos."""

    assert format_sector_code(9999) == "SET-9999"
    assert format_sector_code(10000) == "SET-10000"


def test_CodigoNaoMudaNaEdicaoNemNaInativacao() -> None:
    sector = Sector.new("sector-1", "Recepção", SectorType.OPERATIONAL, NOW, code="SET-0001")

    edited = sector.edited("Reservas", SectorType.SUPPORT, LATER)

    assert edited.code == "SET-0001"
    assert edited.inactivated(LATER).code == "SET-0001"
