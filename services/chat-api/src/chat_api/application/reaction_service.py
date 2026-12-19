"""Reagir, trocar, retirar e ver quem reagiu (SPEC-030, historia 1; T022; pesquisa R1 e
R2; plano, N1, N2, N12 e N13).

Ordem das conferencias, como em fixar (SPEC-034) e no envio (ADR-019): conversa de que a
pessoa participa hoje (404 `CONVERSATION_NOT_FOUND`), regra da conversa (409
`CONVERSATION_ACTION_NOT_ALLOWED`) e mensagem que ela le (404 `MESSAGE_NOT_FOUND`: de
antes da entrada, excluida ou inexistente).

- A regra de quem reage nao olha `canPublish`: quem so le o canal geral reage (DEC-003
  q2). A conversa so leitura, a 1 pra 1 fechada pelo perfil restrito e o colaborador que
  nao esta ativo no Chat recusam, com a situacao do colega 1 pra 1 consultada sem cache,
  como no envio (`MessageService.action_context`).
- Gravar, trocar e retirar sao uma instrucao so, e o aviso `reactionsUpdated` vai por
  `pg_notify` na mesma transacao: so sai depois do commit (R2). O mesmo emoji de novo e a
  retirada sem reacao nao mudam nada e nao geram aviso.
- `listMessageReactions` exige a participacao vigente, como as outras acoes na mensagem,
  e mostra tambem as reacoes de quem ja saiu da conversa (N13).
- O log `chat_reaction` leva a acao e os identificadores, nunca o emoji (R10).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from chat_api.application.conversation_queries import decode_cursor, encode_cursor
from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
    MessageNotFoundError,
)
from chat_api.application.message_service import (
    MessageService,
    MessageView,
    profile_or_unavailable,
    with_reply_fields,
)
from chat_api.application.ports.repositories import (
    ReactionChange,
    ReactionRepository,
    Repositories,
    UnitOfWork,
)
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.domain.conversation import Conversation, ConversationType
from chat_api.domain.member import MemberStatus
from chat_api.domain.message import Message
from chat_api.domain.participation import Participation
from chat_api.domain.permissions import Principal
from chat_api.domain.reaction import (
    ReactionCount,
    order_counts,
    reaction_allowed,
    validate_emoji,
)
from chat_api.settings import DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS

ACTION_REMOVE = "remove"
DEFAULT_REACTIONS_PAGE_LIMIT = 30
MAX_REACTIONS_PAGE_LIMIT = 100


@dataclass(frozen=True, slots=True)
class ReactionSummaryView:
    """`MessageReactionSummary` do contrato."""

    emoji: str
    count: int
    reacted_by_me: bool


@dataclass(frozen=True, slots=True)
class ReactionPersonView:
    """`ReactionPerson` do contrato."""

    emoji: str
    user: ChatProfile
    reacted_at: datetime


@dataclass(frozen=True, slots=True)
class ReactionListView:
    """`MessageReactionList` do contrato."""

    summary: tuple[ReactionSummaryView, ...]
    items: tuple[ReactionPersonView, ...]
    next_cursor: str | None


class ReactionLogPort(Protocol):
    def reaction_changed(
        self,
        *,
        correlation_id: str | None,
        action: str,
        conversation_id: str,
        message_id: str,
    ) -> None: ...


def summaries(
    counts: Sequence[ReactionCount], mine: str | None
) -> tuple[ReactionSummaryView, ...]:
    """As contagens na ordem do contrato, com `reactedByMe` de quem consulta."""

    return tuple(
        ReactionSummaryView(count.emoji, count.count, count.emoji == mine)
        for count in order_counts(counts)
    )


def reactions_by_message(
    reactions: ReactionRepository, viewer_user_id: str, messages: Sequence[Message]
) -> dict[str, tuple[ReactionSummaryView, ...]]:
    """`reactions` de uma pagina, em duas consultas; a excluida nao leva (R9)."""

    ids = [message.id for message in messages if not message.is_deleted]
    if not ids:
        return {}
    counts = reactions.counts_for(ids)
    if not counts:
        return {}
    mine = reactions.mine_for(viewer_user_id, list(counts))
    return {
        message_id: summaries(message_counts, mine.get(message_id))
        for message_id, message_counts in counts.items()
    }


@dataclass(frozen=True, slots=True)
class _ReactionFacts:
    conversation: Conversation
    participation: Participation
    reactor_active: bool
    counterpart: Participation | None


class ReactionService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        profiles: ProfileResolver,
        sending: MessageService,
        log: ReactionLogPort,
        edit_window_seconds: int = DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._profiles = profiles
        # O contexto da conversa (so leitura, perfil restrito) e o mesmo do envio.
        self._sending = sending
        self._log = log
        self._edit_window_seconds = edit_window_seconds

    def set_reaction(
        self,
        principal: Principal,
        conversation_id: str,
        message_id: str,
        emoji: str,
        *,
        access_token: str | None,
        correlation_id: str | None,
    ) -> MessageView:
        """Reage ou troca a reacao; devolve a mensagem como a pessoa a ve (200)."""

        user_id = _user_id(principal)
        # Emoji invalido: HTTP 400 em `emoji`, antes de qualquer leitura.
        validate_emoji(emoji)
        self._authorize(principal, user_id, conversation_id, correlation_id)

        with self._unit_of_work() as repos:
            message = _readable(repos, conversation_id, message_id, user_id)
            change = repos.reactions.save(message.id, user_id, emoji)
            if change is not ReactionChange.UNCHANGED:
                repos.notifier.notify_reactions(
                    conversation_id, message.id, user_id, emoji, correlation_id
                )
            reactions = reactions_by_message(repos.reactions, user_id, [message])
            link_preview = repos.link_previews.for_messages([message.id]).get(message.id)

        self._log.reaction_changed(
            correlation_id=correlation_id,
            action=change.value,
            conversation_id=conversation_id,
            message_id=message.id,
        )
        author = self._author(message.author_user_id, access_token, correlation_id)
        view = MessageView(
            message=message,
            author=author,
            show_client_message_id=message.author_user_id == user_id,
            edit_window_seconds=self._edit_window_seconds,
            link_preview=link_preview,
            reactions=reactions.get(message.id, ()),
        )
        # SPEC-030 (T051): a citacao e a thread, como na lista.
        return with_reply_fields(
            self._unit_of_work,
            self._profiles,
            view,
            user_id,
            access_token=access_token,
            correlation_id=correlation_id,
        )

    def remove_reaction(
        self,
        principal: Principal,
        conversation_id: str,
        message_id: str,
        *,
        correlation_id: str | None,
    ) -> None:
        """Retira a reacao; sem reacao da pessoa, nada muda e nenhum aviso sai (204)."""

        user_id = _user_id(principal)
        self._authorize(principal, user_id, conversation_id, correlation_id)

        with self._unit_of_work() as repos:
            message = _readable(repos, conversation_id, message_id, user_id)
            removed = repos.reactions.delete(message.id, user_id)
            if removed:
                repos.notifier.notify_reactions(
                    conversation_id, message.id, user_id, None, correlation_id
                )

        self._log.reaction_changed(
            correlation_id=correlation_id,
            action=ACTION_REMOVE if removed else ReactionChange.UNCHANGED.value,
            conversation_id=conversation_id,
            message_id=message.id,
        )

    def list_reactions(
        self,
        principal: Principal,
        conversation_id: str,
        message_id: str,
        *,
        emoji: str | None,
        cursor: str | None,
        limit: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> ReactionListView:
        """Quem reagiu, da reacao mais recente para a mais antiga, e o total por emoji."""

        user_id = _user_id(principal)
        after = decode_cursor(cursor, limit) if cursor is not None else None
        with self._unit_of_work() as repos:
            _current(repos, conversation_id, user_id)
            message = _readable(repos, conversation_id, message_id, user_id)
            counts = repos.reactions.counts_for([message.id]).get(message.id, [])
            mine = repos.reactions.mine_for(user_id, [message.id]).get(message.id)
            page = repos.reactions.list_page(message.id, emoji, after, limit)

        user_ids = list(dict.fromkeys(row.user_id for row in page.items))
        profiles = (
            self._profiles.resolve(
                user_ids, access_token=access_token, correlation_id=correlation_id
            )
            if user_ids
            else {}
        )
        next_cursor = None
        if page.has_more and page.items:
            last = page.items[-1]
            next_cursor = encode_cursor(last.created_at, last.user_id, limit)
        return ReactionListView(
            summary=summaries(counts, mine),
            items=tuple(
                ReactionPersonView(
                    emoji=row.emoji,
                    user=profile_or_unavailable(row.user_id, profiles),
                    reacted_at=row.created_at,
                )
                for row in page.items
            ),
            next_cursor=next_cursor,
        )

    def _authorize(
        self,
        principal: Principal,
        user_id: str,
        conversation_id: str,
        correlation_id: str | None,
    ) -> None:
        """404 a quem nao participa hoje; 409 na conversa que nao aceita acao (N12)."""

        facts = self._facts(user_id, conversation_id)
        context = self._sending.action_context(
            principal,
            facts.conversation,
            facts.participation,
            counterpart=facts.counterpart,
            correlation_id=correlation_id,
        )
        if not reaction_allowed(
            facts.conversation.shape, context, reactor_active=facts.reactor_active
        ):
            raise ConversationActionNotAllowedError

    def _facts(self, user_id: str, conversation_id: str) -> _ReactionFacts:
        with self._unit_of_work() as repos:
            conversation, participation = _current(repos, conversation_id, user_id)
            member = repos.members.get(user_id)
            counterpart = None
            if conversation.shape.type is ConversationType.DIRECT:
                counterpart = next(
                    (
                        p
                        for p in repos.conversations.list_current_participations(
                            conversation.id
                        )
                        if p.user_id != user_id
                    ),
                    None,
                )
        return _ReactionFacts(
            conversation=conversation,
            participation=participation,
            reactor_active=member is None or member.status is MemberStatus.ACTIVE,
            counterpart=counterpart,
        )

    def _author(
        self, user_id: str, access_token: str | None, correlation_id: str | None
    ) -> ChatProfile:
        profiles = self._profiles.resolve(
            [user_id], access_token=access_token, correlation_id=correlation_id
        )
        return profile_or_unavailable(user_id, profiles)


def _current(
    repos: Repositories, conversation_id: str, user_id: str
) -> tuple[Conversation, Participation]:
    conversation = repos.conversations.get(conversation_id)
    participation = (
        repos.conversations.get_current_participation(conversation_id, user_id)
        if conversation is not None
        else None
    )
    if conversation is None or participation is None:
        raise ConversationNotFoundError
    return conversation, participation


def _readable(
    repos: Repositories, conversation_id: str, message_id: str, user_id: str
) -> Message:
    """A mensagem que a pessoa le hoje: nem de antes da entrada, nem excluida (R9)."""

    message = repos.message_reader.readable_message(conversation_id, message_id, user_id)
    if message is None:
        raise MessageNotFoundError
    return message


def _user_id(principal: Principal) -> str:
    # `get_principal` ja recusa o token sem `sub` com 401.
    assert principal.user_id is not None
    return principal.user_id
