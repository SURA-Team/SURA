"""Evento `message.reactionsUpdated` contra o Contrato WebSocket do Chat (SPEC-030, T016;
pesquisa R2). A entrega de ponta a ponta esta em
`tests/integration/test_reactions_realtime.py`.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from contract_schemas import assert_asyncapi_schema

from chat_api.api.schemas.messages import reactions_updated_event
from chat_api.domain.reaction import ReactionCount, order_counts

AT = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def test_reacao_nova_e_troca() -> None:
    counts = order_counts(
        [ReactionCount("\u2764\ufe0f", 1, AT + timedelta(seconds=1)), ReactionCount("\U0001f44d", 3, AT)]
    )
    event = reactions_updated_event("conv-1", "msg-1", counts, "u-5", "\U0001f44d")

    assert_asyncapi_schema(event, "MessageReactionsUpdatedEvent")
    assert event["type"] == "message.reactionsUpdated"
    assert [r["emoji"] for r in event["data"]["reactions"]] == ["\U0001f44d", "\u2764\ufe0f"]
    assert "reactedByMe" not in event["data"]["reactions"][0]


def test_retirada_da_ultima_reacao() -> None:
    event = reactions_updated_event("conv-1", "msg-1", [], "u-5", None)

    # O validador (JSON Schema 2020-12) nao le o `nullable` do contrato: o `null` de
    # `actor.emoji` e conferido a parte, e o resto do evento contra o esquema.
    with_emoji = {**event, "data": {**event["data"], "actor": {"userId": "u-5", "emoji": "x"}}}
    assert_asyncapi_schema(with_emoji, "MessageReactionsUpdatedEvent")
    assert event["data"]["reactions"] == []
    assert event["data"]["actor"] == {"userId": "u-5", "emoji": None}
