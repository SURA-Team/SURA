"""Montagem da mensagem por lista fechada de campos e da previa (SPEC-031, T011 e T012;
cenario 2.3 pela regra; pesquisa R1).

O anexo real e testado na SPEC-029: aqui, um campo de conteudo de teste num objeto de
dominio derivado faz o papel do campo que outra spec acrescentar.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta

import pytest
from contract_schemas import assert_openapi_schema

from chat_api.api.schemas.conversations import _present_preview
from chat_api.api.schemas.message_presenter import DELETED_MESSAGE_FIELDS
from chat_api.api.schemas.messages import (
    message_created_event,
    message_updated_event,
    present_message,
)
from chat_api.application.conversation_queries import _preview
from chat_api.application.message_service import MessageView
from chat_api.application.ports.repositories import ConversationMessageFacts
from chat_api.application.profile_resolver import ChatProfile
from chat_api.domain.message import DeletionReason, Message, MessageKind

SENT = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
AUTHOR = ChatProfile(id="u-1", name="Ana Souza", status="active")
SECRET = "texto que nao pode sair"
MESSAGE = Message(
    id="7d6c7b55-0d5e-4f3e-9d8e-3c0b5a1f2e10",
    conversation_id="1b2c3d4e-0000-4000-8000-000000000001",
    seq=7,
    author_user_id="u-1",
    client_message_id="0f0e0d0c-0b0a-4090-8070-605040302010",
    body=SECRET,
    created_at=SENT,
)
EDITED = replace(MESSAGE, edited_at=SENT + timedelta(minutes=3))
DELETED = replace(
    EDITED,
    deleted_at=SENT + timedelta(minutes=5),
    deleted_by_user_id="u-1",
    deletion_reason=DeletionReason.AUTHOR,
)
REMOVED = replace(
    MESSAGE,
    deleted_at=SENT + timedelta(days=2),
    deleted_by_user_id="u-dono",
    deletion_reason=DeletionReason.MODERATION,
)


@dataclass(frozen=True, slots=True)
class MessageWithAttachment(Message):
    """Mensagem com um campo de conteudo que outra spec acrescentaria (anexo)."""

    attachment_url: str = "https://arquivos.local/anexo-secreto"


def _present(message: Message, for_author: bool, window: int = 900) -> dict:
    return present_message(MessageView(message, AUTHOR, for_author, window))


@pytest.mark.parametrize("for_author", [True, False], ids=["autor", "outro"])
@pytest.mark.parametrize(
    ("message", "by"),
    [(DELETED, "author"), (REMOVED, "moderation")],
    ids=["apagada", "removida"],
)
def test_excluida_sai_so_com_a_lista_fechada(
    message: Message, by: str, for_author: bool
) -> None:
    with_extra = MessageWithAttachment(
        **{field: getattr(message, field) for field in Message.__dataclass_fields__}
    )

    for candidate in (message, with_extra):
        data = _present(candidate, for_author)

        expected = set(DELETED_MESSAGE_FIELDS) | ({"clientMessageId"} if for_author else set())
        assert set(data) == expected
        assert data["deletion"] == {
            "by": by,
            "deletedAt": candidate.deleted_at.isoformat().replace("+00:00", "Z"),  # type: ignore[union-attr]
        }
        assert data["kind"] == "text"
        # Nem texto, nem hora da edicao, nem prazo, nem o campo de conteudo extra, nem quem
        # removeu.
        text = repr(data)
        for leaked in (SECRET, "anexo-secreto", "u-dono", "editableUntil", "editedAt"):
            assert leaked not in text
        assert_openapi_schema(data, "Message")


def test_nao_excluida_tem_kind_e_prazo_so_ao_autor() -> None:
    for_author = _present(MESSAGE, True)
    for_other = _present(MESSAGE, False)

    assert for_author["kind"] == for_other["kind"] == "text"
    assert for_author["body"] == for_other["body"] == SECRET
    assert for_author["editableUntil"] == "2026-12-10T12:15:00Z"
    assert for_author["clientMessageId"] == MESSAGE.client_message_id
    assert "editableUntil" not in for_other
    assert "clientMessageId" not in for_other
    for data in (for_author, for_other):
        assert "editedAt" not in data
        assert "deletion" not in data
        assert_openapi_schema(data, "Message")


def test_editada_tem_texto_atual_e_edited_at() -> None:
    data = _present(replace(EDITED, body="texto novo"), False)

    assert data["body"] == "texto novo"
    assert data["editedAt"] == "2026-12-10T12:03:00Z"
    assert_openapi_schema(data, "Message")


def test_prazo_usa_a_janela_configurada_e_conta_do_envio() -> None:
    data = _present(EDITED, True, window=60)

    # Contado do envio, e nao da edicao (caso de borda das varias edicoes).
    assert data["editableUntil"] == "2026-12-10T12:01:00Z"


@pytest.mark.parametrize("build", [message_created_event, message_updated_event])
def test_eventos_usam_a_mesma_montagem(build) -> None:  # type: ignore[no-untyped-def]
    assert build(DELETED, AUTHOR, True)["data"]["message"] == _present(DELETED, True)
    assert build(MESSAGE, AUTHOR, False)["data"]["message"] == _present(MESSAGE, False)
    assert build(MESSAGE, AUTHOR, True, edit_window_seconds=60)["data"]["message"][
        "editableUntil"
    ] == "2026-12-10T12:01:00Z"


# T012: `MessagePreview`.


def _preview_of(message: Message) -> dict:
    view = _preview(
        ConversationMessageFacts(last_message=message, has_unread=False),
        {"u-1": AUTHOR},
    )
    assert view is not None
    return _present_preview(view)


def test_previa_da_excluida_sem_texto_e_com_o_aviso() -> None:
    for message, by in ((DELETED, "author"), (REMOVED, "moderation")):
        preview = _preview_of(message)

        assert "body" not in preview
        assert preview["kind"] == "text"
        assert preview["deletion"]["by"] == by
        assert SECRET not in repr(preview)
        assert "u-dono" not in repr(preview)
        assert_openapi_schema(preview, "MessagePreview")


def test_previa_da_editada_tem_o_texto_atual_cortado() -> None:
    preview = _preview_of(replace(EDITED, body="novo " * 100))

    assert preview["body"] == ("novo " * 100)[:200]
    assert preview["kind"] == "text"
    assert "deletion" not in preview
    assert_openapi_schema(preview, "MessagePreview")


def test_previa_normal_tem_kind() -> None:
    preview = _preview_of(MESSAGE)

    assert preview["body"] == SECRET
    assert preview["kind"] == MessageKind.TEXT.value
    assert_openapi_schema(preview, "MessagePreview")
