"""`listThreadMessages` (SPEC-030, T052; pesquisa R5; CHAT 30.12 a 30.14).

A mensagem que abre a thread (`root`) e as respostas dela, da mais antiga para a mais
recente, so as visiveis a quem le pelos periodos dele (DEC-017 q3). Por cursor de `seq`,
com `limit` padrao 30. A raiz excluida abre a thread como o aviso de exclusao, com as
respostas que ja tinha. Raiz inexistente, de outra conversa, invisivel ou que e ela mesma
uma resposta em thread: 404 `MESSAGE_NOT_FOUND`. So quem participa hoje abre a thread.
"""

from __future__ import annotations

import base64
import binascii
import json
from dataclasses import dataclass

from chat_api.application.errors import (
    ConversationNotFoundError,
    InvalidCursorError,
    MessageNotFoundError,
)
from chat_api.application.message_service import (
    MessageView,
    profile_or_unavailable,
    reply_fields,
)
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.application.reply_views import quote_author_ids, quotes_for, threads_for
from chat_api.domain.participation import visible_ranges
from chat_api.domain.permissions import Principal
from chat_api.settings import DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS

DEFAULT_THREAD_PAGE_LIMIT = 30
MAX_THREAD_PAGE_LIMIT = 100


@dataclass(frozen=True, slots=True)
class ThreadPageView:
    root: MessageView
    items: tuple[MessageView, ...]
    next_cursor: str | None


class ThreadService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        profiles: ProfileResolver,
        edit_window_seconds: int = DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._profiles = profiles
        self._edit_window_seconds = edit_window_seconds

    def list_thread_messages(
        self,
        principal: Principal,
        conversation_id: str,
        message_id: str,
        *,
        cursor: str | None,
        limit: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> ThreadPageView:
        assert principal.user_id is not None  # `get_principal` ja recusa o token sem `sub`
        user_id = principal.user_id
        after_seq = decode_thread_cursor(cursor, limit) if cursor is not None else 0
        with self._unit_of_work() as repos:
            conversation = repos.conversations.get(conversation_id)
            current = (
                repos.conversations.get_current_participation(conversation_id, user_id)
                if conversation is not None
                else None
            )
            if conversation is None or current is None:
                raise ConversationNotFoundError
            ranges = visible_ranges(
                repos.conversations.list_user_participations(conversation_id, user_id)
            )
            root = repos.messages.get(message_id)
            if (
                root is None
                or root.conversation_id != conversation_id
                or root.thread_root_id is not None
                or not any(item.contains(root.seq) for item in ranges)
            ):
                raise MessageNotFoundError
            replies, has_more = repos.messages.list_thread(
                conversation_id, root.id, ranges, after_seq, limit
            )
            page = [root, *replies]
            link_previews = repos.link_previews.for_messages(
                [m.id for m in page if not m.is_deleted]
            )
            # Importado aqui por ser ciclico, como em `list_conversation_messages`.
            from chat_api.application.reaction_service import reactions_by_message

            reactions = reactions_by_message(repos.reactions, user_id, page)
            quotes = quotes_for(repos, [root], ranges)
            threads = threads_for(repos, conversation_id, [root], ranges)

        author_ids = list(
            dict.fromkeys([m.author_user_id for m in page] + quote_author_ids(quotes.values()))
        )
        profiles = self._profiles.resolve(
            author_ids, access_token=access_token, correlation_id=correlation_id
        )
        views = [
            MessageView(
                message=message,
                author=profile_or_unavailable(message.author_user_id, profiles),
                show_client_message_id=message.author_user_id == user_id,
                link_preview=link_previews.get(message.id),
                edit_window_seconds=self._edit_window_seconds,
                reactions=reactions.get(message.id, ()),
                **reply_fields(quotes.get(message.id), threads.get(message.id), profiles),
            )
            for message in page
        ]
        next_cursor = (
            encode_thread_cursor(replies[-1].seq, limit) if has_more and replies else None
        )
        return ThreadPageView(root=views[0], items=tuple(views[1:]), next_cursor=next_cursor)


def encode_thread_cursor(last_seq: int, limit: int) -> str:
    payload = json.dumps({"s": last_seq, "l": limit}, separators=(",", ":"))
    return base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")


def decode_thread_cursor(cursor: str, limit: int) -> int:
    """Le o cursor; malformado ou de outro `limit` vira `InvalidCursorError` (HTTP 400)."""

    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
        data = json.loads(raw)
        last_seq = data["s"]
        cursor_limit = data["l"]
    except (binascii.Error, ValueError, KeyError, TypeError, UnicodeDecodeError) as exc:
        raise InvalidCursorError from exc
    if not isinstance(last_seq, int) or isinstance(last_seq, bool) or cursor_limit != limit:
        raise InvalidCursorError
    if last_seq < 0:
        raise InvalidCursorError
    return last_seq
