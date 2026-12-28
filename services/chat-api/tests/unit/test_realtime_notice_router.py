"""Roteador dos avisos do canal `chat_realtime` (SPEC-027, T012)."""

from __future__ import annotations

from typing import Any

from chat_realtime import run_async

from chat_api.application.realtime_notice_router import RealtimeNoticeRouter


def _route(
    *payloads: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    messages: list[dict[str, Any]] = []
    presence: list[dict[str, Any]] = []

    async def to_messages(payload: dict[str, Any]) -> None:
        messages.append(payload)

    async def to_presence(payload: dict[str, Any]) -> None:
        presence.append(payload)

    router = RealtimeNoticeRouter(to_messages, to_presence)

    async def run() -> None:
        for payload in payloads:
            await router.on_notice(payload)

    run_async(run())
    return messages, presence


def test_presence_vai_para_a_presenca() -> None:
    messages, presence = _route({"type": "presence", "userId": "u-1"})
    assert presence == [{"type": "presence", "userId": "u-1"}]
    assert messages == []


def test_os_demais_seguem_para_a_distribuicao_sem_mudanca() -> None:
    payloads = [
        {"type": "message", "conversationId": "c", "messageId": "m"},
        {"type": "closeUser", "userId": "u-1", "reason": "userInactivated"},
        {"type": "receipts"},
        {"type": "desconhecido"},
    ]
    messages, presence = _route(*payloads)
    assert messages == payloads
    assert presence == []
