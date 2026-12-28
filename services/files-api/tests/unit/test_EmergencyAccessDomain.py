"""Acesso de emergencia: 1 hora, sem prorrogacao (SPEC-002, T009; FR-015)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from files_api.domain.access import InvalidReasonError, normalize_reason
from files_api.domain.emergency_access import EMERGENCY_ACCESS_DURATION, EmergencyAccess

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)


def _opened() -> EmergencyAccess:
    return EmergencyAccess.open("emergency-1", "folder-1", "user-admin", "Manutencao", NOW)


def test_ValeUmaHoraAPartirDaAbertura() -> None:
    access = _opened()

    assert EMERGENCY_ACCESS_DURATION == timedelta(hours=1)
    assert access.expires_at == NOW + timedelta(hours=1)
    assert access.is_active(NOW)
    assert access.is_active(NOW + timedelta(minutes=59, seconds=59))


def test_TerminaNoFimDaHoraSemAcaoDeNinguem() -> None:
    access = _opened()

    assert not access.is_active(NOW + timedelta(hours=1))
    assert not access.is_active(NOW + timedelta(days=1))


def test_NaoHaProrrogacao() -> None:
    # O dominio nao oferece prorrogacao nem encerramento antecipado (ADR-054, item 5).
    assert not hasattr(EmergencyAccess, "extended")
    assert not hasattr(EmergencyAccess, "closed")


class TestMotivo:
    def test_TiraOsEspacosDasPontas(self) -> None:
        assert normalize_reason("  Auditoria externa ") == "Auditoria externa"

    @pytest.mark.parametrize("raw", ["", "  ", "a" * 501, "linha\nquebrada"])
    def test_RecusaVazioLongoOuComControle(self, raw: str) -> None:
        with pytest.raises(InvalidReasonError):
            normalize_reason(raw)

    def test_AceitaAte500Caracteres(self) -> None:
        assert normalize_reason("a" * 500) == "a" * 500
