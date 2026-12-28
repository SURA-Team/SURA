"""Roteador dos avisos do canal `chat_realtime` (SPEC-027, T012).

O aviso `presence` vai para a presenca; todos os outros (`message`, `closeUser` e os das
SPEC-025, SPEC-031 e SPEC-034) seguem para a distribuicao de mensagens da SPEC-024, sem
mudanca de logica. Tipo desconhecido e ignorado la, como antes.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

NOTICE_PRESENCE = "presence"

NoticeHandler = Callable[[dict[str, Any]], Awaitable[None]]


class RealtimeNoticeRouter:
    def __init__(self, messages: NoticeHandler, presence: NoticeHandler) -> None:
        self._messages = messages
        self._presence = presence

    async def on_notice(self, payload: dict[str, Any]) -> None:
        if payload.get("type") == NOTICE_PRESENCE:
            await self._presence(payload)
        else:
            await self._messages(payload)
