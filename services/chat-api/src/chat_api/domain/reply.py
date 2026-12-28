"""Citacao e thread (SPEC-030, pesquisa R4 e R5; modelo de dados, `messages.reply_to_message_id`
e `messages.thread_root_id`).

- **Citacao (N5):** a resposta guarda so o `id` da citada; `replyTo` e montado na leitura,
  de modo que a edicao e a exclusao da original aparecem na citacao (cenario 3.3). Citada
  excluida: so `deletion`. Citada de antes da entrada de quem le, ou expurgada: so
  `unavailable` (DEC-017 q3). O excerto tem ate 120 caracteres, sem marcacao.
- **Thread (N6):** um nivel. A raiz nao pode ser ela mesma uma resposta em thread, e citar
  e responder em thread sao excludentes.
- **Plateia (N7):** o autor da raiz, quem ja respondeu na thread e os mencionados, todos
  vigentes, menos quem responde. E a entrada `thread_audience_user_ids` da SPEC-028.

Sem banco nem HTTP: as regras recebem o que o caso de uso leu.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime

from chat_api.domain.markdown import strip_markdown
from chat_api.domain.message import Message, MessageKind
from chat_api.domain.participation import SeqRange

EXCERPT_MAX_LENGTH = 120


class ReplyAndThreadTogetherError(ValueError):
    """`replyToMessageId` e `threadRootId` no mesmo envio (HTTP 400 em `threadRootId`)."""


class ReplyTargetNotFoundError(ValueError):
    """Citada ou raiz inexistente, de outra conversa, excluida, invisivel ao autor ou, na
    thread, ela mesma uma resposta em thread (HTTP 404 `MESSAGE_NOT_FOUND`)."""


@dataclass(frozen=True, slots=True)
class ReplyQuote:
    """`MessageReplyTo` para quem le, sem o perfil do autor (montado no caso de uso).

    So uma destas formas: completa (`seq`, `author_user_id`, `kind`, `excerpt`),
    excluida (`seq` e a mensagem, para `deletion`) ou indisponivel (`unavailable`)."""

    message_id: str
    seq: int | None = None
    author_user_id: str | None = None
    kind: MessageKind | None = None
    excerpt: str | None = None
    deleted: Message | None = None
    unavailable: bool = False


@dataclass(frozen=True, slots=True)
class ThreadSummary:
    """`MessageThread`: respostas nao excluidas visiveis a quem le e a mais recente."""

    reply_count: int
    last_reply_at: datetime | None = None


def excerpt_of(body: str | None) -> str | None:
    """Comeco do texto, sem marcacao e com os espacos e quebras juntados, ate 120
    caracteres (pontos de codigo, como o `maxLength` do contrato)."""

    if body is None:
        return None
    plain = " ".join(strip_markdown(body).split())
    return plain[:EXCERPT_MAX_LENGTH]


def quote_for_viewer(
    message_id: str, quoted: Message | None, ranges: Sequence[SeqRange]
) -> ReplyQuote:
    """A citacao como quem le a ve: expurgada ou fora dos periodos dele, indisponivel;
    excluida, so o aviso; senao, autor, tipo e excerto (sem excerto fora de texto)."""

    if quoted is None or not any(item.contains(quoted.seq) for item in ranges):
        return ReplyQuote(message_id=message_id, unavailable=True)
    if quoted.is_deleted:
        return ReplyQuote(message_id=message_id, seq=quoted.seq, deleted=quoted)
    return ReplyQuote(
        message_id=message_id,
        seq=quoted.seq,
        author_user_id=quoted.author_user_id,
        kind=quoted.kind,
        excerpt=excerpt_of(quoted.body) if quoted.kind is MessageKind.TEXT else None,
    )


def check_reply_target(
    *,
    reply_to_message_id: str | None,
    thread_root_id: str | None,
    conversation_id: str,
    target: Message | None,
    author_ranges: Sequence[SeqRange],
) -> None:
    """Regras do envio com citacao ou em thread (R4 e R5); `target` e a citada ou a raiz."""

    if reply_to_message_id is not None and thread_root_id is not None:
        raise ReplyAndThreadTogetherError
    if reply_to_message_id is None and thread_root_id is None:
        return
    if (
        target is None
        or target.conversation_id != conversation_id
        or target.is_deleted
        or not any(item.contains(target.seq) for item in author_ranges)
    ):
        raise ReplyTargetNotFoundError
    # Um nivel so: a raiz nao e resposta em thread.
    if thread_root_id is not None and target.thread_root_id is not None:
        raise ReplyTargetNotFoundError


def thread_audience(
    *,
    root_author_user_id: str,
    previous_reply_author_ids: Iterable[str],
    mentioned_user_ids: Iterable[str],
    current_participant_ids: Iterable[str],
    replier_user_id: str,
) -> tuple[str, ...]:
    """Quem e avisado da resposta em thread (cenario 3.5, N7): autor da raiz, quem ja
    respondeu e os mencionados, so os vigentes e sem quem responde, sem repetir."""

    current = set(current_participant_ids)
    ordered = [root_author_user_id, *previous_reply_author_ids, *mentioned_user_ids]
    return tuple(
        user_id
        for user_id in dict.fromkeys(ordered)
        if user_id in current and user_id != replier_user_id
    )
