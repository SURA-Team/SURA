"""Montagem da `Message` do contrato para a edicao e a exclusao (SPEC-031, T010; pesquisa R1).

- **Mensagem excluida:** lista fechada de campos (`id`, `conversationId`, `seq`, `author`,
  `kind`, `createdAt`, `deletion` e, ao autor, `clientMessageId`). Nada e removido campo a
  campo: o campo de conteudo que outra spec acrescentar (anexos, previa de link, reacoes)
  fica fora do aviso sem mudanca aqui (ADR-059, itens 5 e 6; cenario 2.3).
- **Mensagem nao excluida:** os campos da SPEC-031 que se somam aos da SPEC-024: `kind`
  sempre, `editedAt` na editada e `editableUntil` so ao autor, calculado com
  `CHAT_MESSAGE_EDIT_WINDOW_SECONDS` sobre o `created_at` gravado pelo banco (R3).

`present_message`, `message_created_event` e `message_updated_event`, em `messages.py`,
usam estas funcoes: a mesma montagem vale para `sendMessage`, `listConversationMessages`,
`editMessage`, `deleteMessage` e os eventos.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from chat_api.domain.message import DeletionReason, Message
from chat_api.settings import DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS

# Campos da mensagem excluida, na ordem do contrato (`Message`, "Mensagem excluida").
DELETED_MESSAGE_FIELDS = (
    "id",
    "conversationId",
    "seq",
    "author",
    "kind",
    "createdAt",
    "deletion",
)


def editable_until(
    message: Message, edit_window_seconds: int = DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS
) -> datetime:
    """Ate quando o autor edita e exclui: o envio mais a janela (R3, DEC-004 q1)."""

    return message.created_at + timedelta(seconds=edit_window_seconds)


def present_deleted_message(
    message: Message, author: dict[str, Any], *, for_author: bool
) -> dict[str, Any]:
    """O aviso da mensagem excluida, so com os campos da lista fechada."""

    fields: dict[str, Any] = {
        "id": message.id,
        "conversationId": message.conversation_id,
        "seq": message.seq,
        "author": author,
        "kind": message.kind.value,
        "createdAt": present_datetime(message.created_at),
        "deletion": present_deletion(message),
    }
    closed = {name: fields[name] for name in DELETED_MESSAGE_FIELDS}
    # SPEC-030 (R5): a resposta em thread excluida continua na thread (so estrutura).
    if message.thread_root_id is not None:
        closed["threadRootId"] = message.thread_root_id
    if for_author:
        closed["clientMessageId"] = message.client_message_id
    return closed


def present_deletion(message: Message) -> dict[str, Any]:
    """`MessageDeletion`: quem excluiu (autor ou moderacao, sem dizer quem moderou)."""

    assert message.deleted_at is not None
    reason = message.deletion_reason or DeletionReason.AUTHOR
    return {"by": reason.value, "deletedAt": present_datetime(message.deleted_at)}


def change_fields(
    message: Message,
    *,
    for_author: bool,
    edit_window_seconds: int = DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS,
) -> dict[str, Any]:
    """Campos da SPEC-031 na mensagem nao excluida: `kind`, `editedAt` e `editableUntil`."""

    fields: dict[str, Any] = {"kind": message.kind.value}
    if message.edited_at is not None:
        fields["editedAt"] = present_datetime(message.edited_at)
    if for_author:
        fields["editableUntil"] = present_datetime(
            editable_until(message, edit_window_seconds)
        )
    return fields


def present_datetime(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
