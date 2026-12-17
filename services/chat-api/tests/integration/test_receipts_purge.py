"""Expurgo leva os recibos (SPEC-025, T063; ADR-059, item 3).

O `DELETE` fisico da mensagem, feito pelo expurgo da SPEC-026, apaga os recibos dela na
mesma transacao, pelo `ON DELETE CASCADE`, sem passo proprio. Os recibos das outras
mensagens ficam. Roda com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import pytest
from chat_database import requires_postgres
from chat_receipts import (
    count_receipts,
    open_conversation,
    receipt_service,
    receipts_of,
    send,
)
from sqlalchemy import Engine, text

from chat_api.domain.conversation import ConversationType

pytestmark = requires_postgres


def test_o_delete_da_mensagem_apaga_os_recibos_dela_na_mesma_transacao(
    clean_engine: Engine,
) -> None:
    conversation_id = open_conversation(
        clean_engine, ConversationType.GROUP, "u-a", "u-b", "u-c"
    )
    purged = send(clean_engine, conversation_id, "u-a")
    kept = send(clean_engine, conversation_id, "u-a")
    service = receipt_service(clean_engine)
    for user_id in ("u-b", "u-c"):
        service.confirm_delivery(user_id, purged.id, None)
        service.confirm_delivery(user_id, kept.id, None)
    assert count_receipts(clean_engine) == 4

    class _Rollback(Exception):
        pass

    # Desfeita a transacao, os recibos voltam com a mensagem.
    with pytest.raises(_Rollback), clean_engine.begin() as connection:
        connection.execute(text("DELETE FROM messages WHERE id = :id"), {"id": purged.id})
        assert connection.execute(
            text("SELECT count(*) FROM message_receipts WHERE message_id = :id"),
            {"id": purged.id},
        ).scalar_one() == 0
        raise _Rollback
    assert count_receipts(clean_engine) == 4

    with clean_engine.begin() as connection:
        connection.execute(text("DELETE FROM messages WHERE id = :id"), {"id": purged.id})

    assert count_receipts(clean_engine) == 2
    assert set(receipts_of(clean_engine, conversation_id, "u-b")) == {kept.seq}
