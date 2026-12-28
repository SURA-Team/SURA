"""Socket falso para os testes do registro das conexoes e da distribuicao (SPEC-024, T020).

Registra o que recebeu e como foi fechado, e simula falha ou demora no envio.
"""

from __future__ import annotations

import asyncio
from typing import Any


class FakeWebSocket:
    def __init__(self, *, fail: bool = False, delay_seconds: float = 0.0) -> None:
        self.sent: list[dict[str, Any]] = []
        self.closed_with: int | None = None
        self.fail = fail
        self.delay_seconds = delay_seconds

    async def send_json(self, data: dict[str, Any]) -> None:
        if self.closed_with is not None:
            raise RuntimeError("Socket ja fechado.")
        if self.delay_seconds:
            await asyncio.sleep(self.delay_seconds)
        if self.fail:
            raise ConnectionResetError("Falha simulada no envio.")
        self.sent.append(data)

    async def close(self, code: int = 1000) -> None:
        self.closed_with = code

    def events(self, event_type: str) -> list[dict[str, Any]]:
        return [event for event in self.sent if event.get("type") == event_type]
