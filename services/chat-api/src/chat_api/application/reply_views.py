"""Citacao e resumo da thread de uma pagina de mensagens (SPEC-030, T051; pesquisa R4 e R5).

Uma consulta das citadas (`get_many`) e uma das contagens (`thread_summaries`) por pagina,
nunca uma por mensagem (modelo de dados, "Leitura"). O perfil do autor da citada e
resolvido junto com os autores da pagina, por quem chama.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from chat_api.application.ports.repositories import Repositories
from chat_api.domain.message import Message
from chat_api.domain.participation import Participation, SeqRange, visible_ranges
from chat_api.domain.reply import ReplyQuote, ThreadSummary, quote_for_viewer


def quotes_for(
    repos: Repositories, messages: Sequence[Message], ranges: Sequence[SeqRange]
) -> dict[str, ReplyQuote]:
    """`replyTo` de cada mensagem nao excluida que cita outra, como quem le a ve."""

    citing = [m for m in messages if m.reply_to_message_id is not None and not m.is_deleted]
    if not citing:
        return {}
    quoted = repos.messages.get_many(
        list(dict.fromkeys(m.reply_to_message_id for m in citing if m.reply_to_message_id))
    )
    return {
        m.id: quote_for_viewer(m.reply_to_message_id, quoted.get(m.reply_to_message_id), ranges)
        for m in citing
        if m.reply_to_message_id is not None
    }


def threads_for(
    repos: Repositories,
    conversation_id: str,
    messages: Sequence[Message],
    ranges: Sequence[SeqRange],
) -> dict[str, ThreadSummary]:
    """`thread` das mensagens da pagina que abrem thread (as que nao sao resposta)."""

    roots = [m.id for m in messages if m.thread_root_id is None]
    if not roots:
        return {}
    return repos.messages.thread_summaries(conversation_id, roots, ranges)


def quote_author_ids(quotes: Iterable[ReplyQuote]) -> list[str]:
    """Autores das citadas completas, para resolver o perfil junto com os da pagina."""

    return [q.author_user_id for q in quotes if q.author_user_id is not None]


def quotes_by_recipient(
    repos: Repositories, message: Message, recipient_ids: Iterable[str]
) -> tuple[Message | None, dict[str, ReplyQuote]]:
    """A citacao de `message` para cada destinatario do evento (`message.created` e
    `message.updated`), pelos periodos de cada um, numa consulta das participacoes.

    Devolve a citada (ou `None`, se expurgada) e a citacao por usuario; sem citacao, vazio.
    """

    if message.reply_to_message_id is None or message.is_deleted:
        return None, {}
    quoted = repos.messages.get(message.reply_to_message_id)
    periods: dict[str, list[Participation]] = {}
    for period in repos.conversations.list_participations(message.conversation_id):
        periods.setdefault(period.user_id, []).append(period)
    return quoted, {
        user_id: quote_for_viewer(
            message.reply_to_message_id,
            quoted,
            visible_ranges(periods.get(user_id, [])),
        )
        for user_id in recipient_ids
    }


# Toda a conversa: a contagem do `message.updated` da raiz nao filtra pelo periodo de quem
# recebe (pesquisa R5); a lista e a thread recontam pelos periodos.
WHOLE_CONVERSATION = (SeqRange(after_seq=0),)
