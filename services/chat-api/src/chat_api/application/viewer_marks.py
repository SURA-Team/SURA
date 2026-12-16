"""`Message.viewerMarks` nas mensagens de `listConversationMessages` (SPEC-034, T045).

As marcacoes pessoais da pessoa (favorita e categorias) sao lidas pelo `MarksReader`,
numa consulta por tabela para os ids da pagina ja montada, sem depender do modo da
leitura (pesquisa R7). A mensagem sem marcacao recebe `favorite` falso e nenhuma
categoria. `present_message` nao muda: o `viewerMarks` entra no dicionario ja montado, por
`present_listed_message`, em `api/schemas/saved_messages.py` (plano, "Arquivos divididos
com a SPEC-031"). `sendMessage`, os eventos e as fixadas continuam sem o campo (N5).
"""

from __future__ import annotations

from dataclasses import dataclass

from chat_api.application.message_service import MessagePageView, MessageView
from chat_api.application.ports.repositories import MarksReader
from chat_api.domain.saved_messages import NO_MARKS, ViewerMarks


@dataclass(frozen=True, slots=True)
class MarkedMessageView(MessageView):
    """`MessageView` com as marcacoes de quem pediu a pagina."""

    viewer_marks: ViewerMarks = NO_MARKS


def attach_viewer_marks(
    page: MessagePageView, user_id: str, marks_reader: MarksReader
) -> MessagePageView:
    """A mesma pagina, com as marcacoes da pessoa em cada mensagem."""

    if not page.items:
        return page
    marks = marks_reader.marks_for(user_id, [item.message.id for item in page.items])
    return MessagePageView(
        items=tuple(
            # A excluida (SPEC-031) fica sem `viewerMarks`: o campo esta fora da lista
            # fechada da mensagem excluida, e a exclusao apaga as marcacoes (T068).
            item
            if item.message.is_deleted
            else MarkedMessageView(
                message=item.message,
                author=item.author,
                show_client_message_id=item.show_client_message_id,
                edit_window_seconds=item.edit_window_seconds,
                link_preview=item.link_preview,
                viewer_marks=marks.get(item.message.id, NO_MARKS),
            )
            for item in page.items
        ),
        has_more=page.has_more,
    )
