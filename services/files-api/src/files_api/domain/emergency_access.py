"""Acesso de emergencia do `admin` a uma pasta (SPEC-002, FR-011 e FR-015; ADR-054, item 5).

Alcanca a pasta e todas as subpastas dela, em qualquer nivel (revisao de 2026-12-13).
Vale por 1 hora a partir da abertura, sem prorrogacao nem encerramento antecipado. A
validade e conferida na propria consulta: nenhuma rotina muda o acesso (T11).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta

EMERGENCY_ACCESS_DURATION = timedelta(hours=1)


@dataclass(frozen=True, slots=True)
class EmergencyAccess:
    emergency_id: str
    folder_id: str
    opened_by_id: str
    reason: str
    opened_at: datetime
    expires_at: datetime
    # Marcado pela rotina quando o fim vai para a auditoria (pesquisa, R5).
    end_recorded_at: datetime | None = None

    @classmethod
    def open(
        cls,
        emergency_id: str,
        folder_id: str,
        opened_by_id: str,
        reason: str,
        now: datetime,
    ) -> EmergencyAccess:
        return cls(
            emergency_id=emergency_id,
            folder_id=folder_id,
            opened_by_id=opened_by_id,
            reason=reason,
            opened_at=now,
            expires_at=now + EMERGENCY_ACCESS_DURATION,
        )

    def is_active(self, now: datetime) -> bool:
        """Vigente ate `expires_at`, exclusivo."""

        return now < self.expires_at

    def end_recorded(self, now: datetime) -> EmergencyAccess:
        return replace(self, end_recorded_at=now)
