"""Ticket e prazo da conexao em tempo real (SPEC-024, T015 e T016; ADR-043)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta

from chat_api.domain.realtime import (
    CloseReason,
    hash_ticket,
    is_connection_expired,
    is_ticket_valid,
    issue_ticket,
)

NOW = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)


def test_ticket_tem_32_bytes_aleatorios_e_o_banco_recebe_so_o_hash() -> None:
    token_exp = NOW + timedelta(minutes=15)
    first = issue_ticket(NOW, token_exp)
    second = issue_ticket(NOW, token_exp)

    assert first.value != second.value
    # 32 bytes em base64 sem preenchimento: 43 caracteres.
    assert len(first.value) == 43
    assert first.ticket_hash == hashlib.sha256(first.value.encode()).hexdigest()
    assert first.ticket_hash == hash_ticket(first.value)
    assert first.value not in repr(first)
    assert first.ticket_hash not in repr(first)


def test_ticket_vale_60_segundos_e_guarda_o_prazo_da_conexao() -> None:
    token_exp = NOW + timedelta(minutes=12)
    ticket = issue_ticket(NOW, token_exp)

    assert ticket.expires_at == NOW + timedelta(seconds=60)
    assert ticket.connection_expires_at == token_exp


def test_ticket_vencido_ou_usado_nao_vale() -> None:
    expires_at = NOW + timedelta(seconds=60)

    assert is_ticket_valid(expires_at, None, NOW)
    assert is_ticket_valid(expires_at, None, expires_at - timedelta(milliseconds=1))
    assert not is_ticket_valid(expires_at, None, expires_at)
    assert not is_ticket_valid(expires_at, None, expires_at + timedelta(seconds=1))
    assert not is_ticket_valid(expires_at, NOW, NOW)


def test_conexao_vence_no_exp_do_access_token() -> None:
    token_exp = NOW + timedelta(minutes=15)

    assert not is_connection_expired(token_exp, NOW)
    assert not is_connection_expired(token_exp, token_exp - timedelta(seconds=1))
    assert is_connection_expired(token_exp, token_exp)
    assert is_connection_expired(token_exp, token_exp + timedelta(seconds=1))


def test_motivos_do_fechamento_sao_os_do_contrato() -> None:
    assert {reason.value for reason in CloseReason} == {"expired", "userInactivated"}
