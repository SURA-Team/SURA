"""Entradas e saidas do aviso de tarefa e da referencia a mensagem (SPEC-030, T076), em
camelCase (ADR-010): `PublishTaskNoticeInput` e `MessageReference` do Contrato OpenAPI de
Chat."""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import StringConstraints

from chat_api.api.validation import StrictModel
from chat_api.application.task_notice_service import MessageReferenceView


class PublishTaskNoticeInput(StrictModel):
    taskId: Annotated[str, StringConstraints(min_length=1, max_length=64)]


def present_message_reference(view: MessageReferenceView) -> dict[str, Any]:
    return {
        "conversationId": view.conversation_id,
        "messageId": view.message_id,
        "seq": view.seq,
        "state": view.state.value,
    }
