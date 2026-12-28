"""Regras do aviso "Fulano criou a tarefa X" e da referencia a mensagem de origem
(SPEC-030, N9 e N10; pesquisa R7). Puras: os fatos da tarefa vem do Gerenciamento de
Tarefas (`getTaskSummary`) e o instante, de quem chama.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from enum import StrEnum

from chat_api.domain.message import Message, MessageState

# A tarefa so e avisada nos primeiros 10 minutos depois de criada (N9).
TASK_NOTICE_WINDOW = timedelta(minutes=10)
# Espaco dos `clientMessageId` dos avisos: um por tarefa e conversa, para a repeticao do
# pedido devolver o aviso ja gravado.
_TASK_NOTICE_NAMESPACE = uuid.UUID("6f1d2c3e-0030-4a5b-9c7d-7461726566a1")


def task_notice_allowed(
    *,
    requester_user_id: str,
    conversation_id: str,
    now: datetime,
    created_by_id: str,
    created_at: datetime,
    source_conversation_id: str | None,
) -> bool:
    """A tarefa e da pessoa, de no maximo 10 minutos e, com origem, desta conversa.

    Qualquer falha da a mesma resposta (`TASK_NOT_FOUND`), sem dizer qual.
    """

    if created_by_id != requester_user_id:
        return False
    if created_at > now or now - created_at > TASK_NOTICE_WINDOW:
        return False
    return source_conversation_id is None or source_conversation_id == conversation_id


def task_notice_client_message_id(conversation_id: str, task_id: str) -> str:
    """O `clientMessageId` fixo do aviso da tarefa nesta conversa (idempotencia, N9)."""

    return str(uuid.uuid5(_TASK_NOTICE_NAMESPACE, f"{conversation_id}:{task_id}"))


class ReferenceState(StrEnum):
    """`MessageReference.data.state` do contrato."""

    AVAILABLE = "available"
    DELETED = "deleted"
    REMOVED = "removed"


def reference_state(message: Message) -> ReferenceState:
    """Existe, foi apagada pelo autor ou removida pela moderacao (SPEC-031)."""

    state = message.state
    if state is MessageState.REMOVED:
        return ReferenceState.REMOVED
    if state is MessageState.DELETED:
        return ReferenceState.DELETED
    return ReferenceState.AVAILABLE
