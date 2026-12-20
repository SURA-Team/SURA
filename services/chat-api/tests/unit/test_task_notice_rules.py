"""Regras do aviso de tarefa criada (SPEC-030, T067; N9 e pesquisa R7) e da situacao da
mensagem de origem (N10)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from chat_api.domain.message import DeletionReason, Message
from chat_api.domain.task_notice import (
    ReferenceState,
    reference_state,
    task_notice_allowed,
    task_notice_client_message_id,
)

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)


def _allowed(**changes: object) -> bool:
    facts: dict[str, object] = {
        "requester_user_id": "u-1",
        "conversation_id": "conv-1",
        "now": NOW,
        "created_by_id": "u-1",
        "created_at": NOW - timedelta(minutes=2),
        "source_conversation_id": "conv-1",
    }
    facts.update(changes)
    return task_notice_allowed(**facts)  # type: ignore[arg-type]


def test_tarefa_da_propria_pessoa_desta_conversa_e_recente_vale() -> None:
    assert _allowed()


def test_sem_origem_vale_em_qualquer_conversa_dela() -> None:
    # `/tarefa` cria a tarefa sem mensagem de origem (R8).
    assert _allowed(source_conversation_id=None)


def test_tarefa_de_outra_pessoa_nao_vale() -> None:
    assert not _allowed(created_by_id="u-2")


def test_origem_em_outra_conversa_nao_vale() -> None:
    assert not _allowed(source_conversation_id="conv-2")


@pytest.mark.parametrize(
    ("age", "expected"),
    [
        (timedelta(0), True),
        (timedelta(minutes=10), True),
        (timedelta(minutes=10, seconds=1), False),
        (timedelta(days=1), False),
        (-timedelta(minutes=1), False),
    ],
    ids=["agora", "10-minutos", "passou", "um-dia", "no-futuro"],
)
def test_so_nos_primeiros_10_minutos(age: timedelta, expected: bool) -> None:
    assert _allowed(created_at=NOW - age) is expected


def test_identificador_do_aviso_e_fixo_por_tarefa_e_conversa() -> None:
    first = task_notice_client_message_id("conv-1", "tsk-1")

    assert first == task_notice_client_message_id("conv-1", "tsk-1")
    assert first != task_notice_client_message_id("conv-2", "tsk-1")
    assert first != task_notice_client_message_id("conv-1", "tsk-2")


MESSAGE = Message(
    id="m-1",
    conversation_id="conv-1",
    seq=3,
    author_user_id="u-1",
    client_message_id="c-1",
    body="oi",
    created_at=NOW,
)


def test_situacao_da_mensagem_de_origem() -> None:
    assert reference_state(MESSAGE) is ReferenceState.AVAILABLE
    assert reference_state(replace(MESSAGE, edited_at=NOW)) is ReferenceState.AVAILABLE
    deleted = replace(
        MESSAGE, deleted_at=NOW, deleted_by_user_id="u-1", deletion_reason=DeletionReason.AUTHOR
    )
    assert reference_state(deleted) is ReferenceState.DELETED
    removed = replace(deleted, deletion_reason=DeletionReason.MODERATION)
    assert reference_state(removed) is ReferenceState.REMOVED
