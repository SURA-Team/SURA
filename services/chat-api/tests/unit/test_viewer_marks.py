"""`viewerMarks` sobre a pagina de mensagens (SPEC-034, T045; pesquisa R7 e N5), sem banco."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from contract_schemas import assert_openapi_schema

from chat_api.api.schemas.messages import present_message
from chat_api.api.schemas.saved_messages import present_listed_message
from chat_api.application.message_service import MessagePageView, MessageView
from chat_api.application.profile_resolver import ChatProfile
from chat_api.application.viewer_marks import MarkedMessageView, attach_viewer_marks
from chat_api.domain.message import Message
from chat_api.domain.saved_messages import CategoryRef, ViewerMarks

NOW = datetime(2026, 12, 14, 9, 0, tzinfo=UTC)
AUTHOR = ChatProfile(id="user-2", name="Carlos Pereira", status="active")


def _view(seq: int) -> MessageView:
    message = Message(
        id=str(uuid.uuid4()),
        conversation_id="conv-1",
        seq=seq,
        author_user_id="user-2",
        client_message_id=str(uuid.uuid4()),
        body=f"Aviso {seq}",
        created_at=NOW,
    )
    return MessageView(message, AUTHOR, False)


class FakeMarksReader:
    def __init__(self, marks: dict[str, ViewerMarks]) -> None:
        self.marks = marks
        self.calls: list[tuple[str, list[str]]] = []

    def marks_for(self, user_id: str, message_ids: Sequence[str]) -> dict[str, ViewerMarks]:
        self.calls.append((user_id, list(message_ids)))
        return {key: value for key, value in self.marks.items() if key in message_ids}


def test_cada_mensagem_recebe_as_marcacoes_ou_nenhuma() -> None:
    views = (_view(1), _view(2))
    marks = ViewerMarks(favorite=True, categories=(CategoryRef("cat-1", "Escalas"),))
    reader = FakeMarksReader({views[1].message.id: marks})

    page = attach_viewer_marks(MessagePageView(views, has_more=True), "user-1", reader)

    assert page.has_more is True
    assert [item.message for item in page.items] == [view.message for view in views]
    assert all(isinstance(item, MarkedMessageView) for item in page.items)
    assert page.items[0].viewer_marks == ViewerMarks()
    assert page.items[1].viewer_marks == marks
    # Uma leitura so, com os ids da pagina, da pessoa que pediu.
    assert reader.calls == [("user-1", [view.message.id for view in views])]


def test_pagina_vazia_nao_consulta() -> None:
    reader = FakeMarksReader({})
    page = MessagePageView((), has_more=False)

    assert attach_viewer_marks(page, "user-1", reader) is page
    assert reader.calls == []


def test_apresentacao_acrescenta_viewer_marks_sem_mudar_present_message() -> None:
    view = _view(3)
    marked = MarkedMessageView(
        message=view.message,
        author=view.author,
        show_client_message_id=True,
        viewer_marks=ViewerMarks(favorite=True, categories=(CategoryRef("cat-1", "VIP"),)),
    )

    body = present_listed_message(marked)

    assert_openapi_schema(body, "Message")
    assert body["viewerMarks"] == {
        "favorite": True,
        "categories": [{"id": "cat-1", "name": "VIP"}],
    }
    assert {key: value for key, value in body.items() if key != "viewerMarks"} == (
        present_message(marked)
    )
    assert "viewerMarks" not in present_message(marked)


def test_sem_marcacoes_lidas_a_apresentacao_nao_inventa_o_campo() -> None:
    assert "viewerMarks" not in present_listed_message(_view(4))
