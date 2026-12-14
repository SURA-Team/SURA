"""Tickets da conexao em tempo real no PostgreSQL (SPEC-024, T018 e T021; ADR-043).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from datetime import timedelta

from chat_database import requires_postgres
from chat_realtime import create_group, now, unit_of_work
from sqlalchemy import Engine, text

from chat_api.domain.participation import LeftReason
from chat_api.domain.realtime import hash_ticket, issue_ticket

pytestmark = requires_postgres


def test_banco_guarda_so_o_hash_e_o_ticket_vale_uma_vez(clean_engine: Engine) -> None:
    token_exp = now() + timedelta(minutes=15)
    ticket = issue_ticket(now(), token_exp)
    with unit_of_work(clean_engine)() as repos:
        repos.realtime.save_ticket(ticket, "user-1", "session-1")

    with clean_engine.connect() as connection:
        stored = connection.execute(text("SELECT * FROM realtime_tickets")).mappings().all()
    assert len(stored) == 1
    assert ticket.value not in {str(value) for value in stored[0].values()}
    assert stored[0]["ticket_hash"] == hash_ticket(ticket.value)

    with unit_of_work(clean_engine)() as repos:
        grant = repos.realtime.use_ticket(hash_ticket(ticket.value))
    with unit_of_work(clean_engine)() as repos:
        second = repos.realtime.use_ticket(hash_ticket(ticket.value))

    assert grant is not None
    assert (grant.user_id, grant.session_id) == ("user-1", "session-1")
    assert grant.connection_expires_at == token_exp
    assert second is None


def test_ticket_vencido_ou_desconhecido_nao_abre(clean_engine: Engine) -> None:
    ticket = issue_ticket(now() - timedelta(seconds=61), now() + timedelta(minutes=15))
    with unit_of_work(clean_engine)() as repos:
        repos.realtime.save_ticket(ticket, "user-1", "session-1")
        assert repos.realtime.use_ticket(ticket.ticket_hash) is None
        assert repos.realtime.use_ticket(hash_ticket("desconhecido")) is None


def test_limpeza_apaga_so_os_tickets_vencidos(clean_engine: Engine) -> None:
    expired = issue_ticket(now() - timedelta(minutes=5), now() + timedelta(minutes=10))
    valid = issue_ticket(now(), now() + timedelta(minutes=10))
    with unit_of_work(clean_engine)() as repos:
        repos.realtime.save_ticket(expired, "user-1", "s-1")
        repos.realtime.save_ticket(valid, "user-1", "s-1")
    with unit_of_work(clean_engine)() as repos:
        assert repos.realtime.delete_expired_tickets() == 1
    with clean_engine.connect() as connection:
        hashes = connection.execute(text("SELECT ticket_hash FROM realtime_tickets")).scalars()
        assert list(hashes) == [valid.ticket_hash]


def test_destinatarios_sao_os_participantes_vigentes_entre_os_conectados(
    clean_engine: Engine,
) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2", "user-3")
    with unit_of_work(clean_engine)() as repos:
        repos.conversations.close_participation(conversation_id, "user-3", now(), LeftReason.LEFT)
    with unit_of_work(clean_engine)() as repos:
        recipients = repos.realtime.current_participants_among(
            conversation_id, ["user-1", "user-3", "user-9"]
        )
    assert recipients == {"user-1"}
