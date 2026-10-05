from __future__ import annotations

from datetime import UTC, datetime

from org_api.domain.sector import Sector, SectorStatus, SectorType

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


def test_SetorNovoNasceAtivoESemPresenca() -> None:
    sector = Sector.new("sector-1", "Recepção", SectorType.OPERATIONAL, NOW)

    assert sector.status is SectorStatus.ACTIVE
    assert sector.is_active is True
    assert sector.presence == ()
    assert sector.created_at == sector.updated_at == NOW


def test_NomeNormalizadoIgnoraCaixaEAcento() -> None:
    sector = Sector.new("sector-1", "RECEPÇÃO", SectorType.OPERATIONAL, NOW)

    assert sector.name == "RECEPÇÃO"
    assert sector.normalized_name == "recepcao"


def test_TiposDoContrato() -> None:
    assert [item.value for item in SectorType] == ["operational", "administrative", "support"]
