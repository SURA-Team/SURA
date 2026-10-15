"""Port de registro dos eventos de seguranca da quarentena (ADR-023 e ADR-008)."""

from __future__ import annotations

from typing import Protocol

from files_api.domain.security_event import FileSecurityEvent


class SecurityEventLog(Protocol):
    def record(self, event: FileSecurityEvent) -> None: ...
