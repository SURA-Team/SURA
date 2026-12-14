"""Envio, leitura e marca de leitura das mensagens (SPEC-024; `sendMessage`,
`listConversationMessages` e `markConversationRead`).

Envio (pesquisa R3, R4 e R11):

- ordem das conferencias: conversa visivel (404), permissao (403) e regra da conversa
  (409), como na SPEC-022 e na revisao de 2026-12-01 do ADR-019;
- quem escreve segue a mesma regra de `viewer.canPublish` (`domain/conversation.py`,
  `send_refusal`). Na conversa 1 pra 1, a situacao do colega vem do Servico de Usuarios
  sem o cache dos perfis; sem resposta dele, HTTP 503 e nada e gravado;
- "nao esta ativo no Chat" e o que `chat_members` diz: o colaborador inativado ja tem a
  sessao revogada (ADR-005), e o 409 cobre o token ainda aceito;
- o mesmo `clientMessageId` do autor devolve a mensagem ja gravada (HTTP 200), sem gravar
  de novo nem reenviar o evento; com outro texto ou outra conversa, HTTP 409. A repeticao
  so exige a participacao vigente: a mensagem ja foi aceita, e uma nova recusa faria o
  aparelho mostrar como nao enviada uma mensagem gravada;
- o perfil do autor e resolvido antes da gravacao: sem o Servico de Usuarios, HTTP 503
  sem gravar;
- a gravacao trava a conversa, confere de novo a participacao, grava, avanca o ultimo
  visto do autor ate o proprio `seq` e envia o aviso `pg_notify`, tudo na mesma
  transacao: o aviso so sai depois do commit (pesquisa R2).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
    MessageClientIdConflictError,
    PermissionDeniedError,
)
from chat_api.application.member_sync_service import utc_now
from chat_api.application.ports.directory import UserDirectory
from chat_api.application.ports.repositories import Repositories, UnitOfWork
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.domain.conversation import (
    ChannelKind,
    Conversation,
    ConversationType,
    SendRefusal,
    ViewerContext,
    send_refusal,
)
from chat_api.domain.member import MemberStatus
from chat_api.domain.message import Message, validate_body
from chat_api.domain.message_window import WindowQuery
from chat_api.domain.participation import Participation, visible_ranges
from chat_api.domain.permissions import (
    CHANNELS_MANAGE,
    GENERAL_CHANNEL_PUBLISH,
    Principal,
)

DEFAULT_PAGE_LIMIT = 50
MAX_PAGE_LIMIT = 100
ACTIVE = "active"
INACTIVE = "inactive"


@dataclass(frozen=True, slots=True)
class MessageView:
    """`Message` do contrato: `clientMessageId` so vai para o autor."""

    message: Message
    author: ChatProfile
    show_client_message_id: bool


@dataclass(frozen=True, slots=True)
class SendResult:
    view: MessageView
    created: bool


@dataclass(frozen=True, slots=True)
class MessagePageView:
    items: tuple[MessageView, ...]
    has_more: bool
    # Se ha mensagem visivel antes da primeira e depois da ultima (SPEC-026, R2).
    has_more_before: bool = False
    has_more_after: bool = False


@dataclass(frozen=True, slots=True)
class _SendFacts:
    conversation: Conversation
    participation: Participation
    existing: Message | None
    sender_active: bool
    counterpart_id: str | None


class MessageService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        users: UserDirectory,
        profiles: ProfileResolver,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._unit_of_work = unit_of_work
        # Consulta sem cache, para a situacao do colega na conversa 1 pra 1 (R11).
        self._users = users
        self._profiles = profiles
        self._clock = clock

    def send_message(
        self,
        principal: Principal,
        conversation_id: str,
        client_message_id: str,
        body: str,
        *,
        access_token: str | None,
        correlation_id: str | None,
    ) -> SendResult:
        user_id = _user_id(principal)
        # Texto vazio, so espacos, longo demais ou com controle: HTTP 400 em `body`.
        validate_body(body)

        facts = self._send_facts(user_id, conversation_id, client_message_id)
        if facts.existing is not None:
            _ensure_same(facts.existing, conversation_id, body)
            author = self._author(user_id, access_token, correlation_id)
            return SendResult(MessageView(facts.existing, author, True), created=False)

        context = self._viewer_context(principal, facts, correlation_id)
        refusal = send_refusal(
            facts.conversation.shape, context, sender_active=facts.sender_active
        )
        if refusal is SendRefusal.MISSING_PERMISSION:
            raise PermissionDeniedError(GENERAL_CHANNEL_PUBLISH)
        if refusal is SendRefusal.NOT_ALLOWED:
            raise ConversationActionNotAllowedError

        author = self._author(user_id, access_token, correlation_id)
        with self._unit_of_work() as repos:
            # A trava da conversa serializa o envio com a saida e a remocao de
            # participantes, que usam a mesma trava.
            repos.conversations.lock_conversation(conversation_id)
            if repos.conversations.get_current_participation(conversation_id, user_id) is None:
                raise ConversationNotFoundError
            message, created = repos.messages.append(
                conversation_id, user_id, client_message_id, body
            )
            if created:
                repos.messages.advance_read(conversation_id, user_id, message.seq)
                repos.notifier.notify_message(conversation_id, message.id, correlation_id)
        if not created:
            # Outro envio com o mesmo `clientMessageId` gravou primeiro.
            _ensure_same(message, conversation_id, body)
        return SendResult(MessageView(message, author, True), created=created)

    def list_conversation_messages(
        self,
        principal: Principal,
        conversation_id: str,
        *,
        window: WindowQuery,
        access_token: str | None,
        correlation_id: str | None,
    ) -> MessagePageView:
        """Janela de mensagens de quem participa ou participou, em ordem crescente de `seq`.

        Modos e `hasMore*` da pesquisa R2 da SPEC-026. As faixas sao as de todos os
        periodos da pessoa na conversa, vigente e encerrados (DEC-017 q2 e q3; ADR-042,
        item 6): quem saiu le ate a saida. Quem nunca participou recebe 404, a mesma
        resposta da conversa inexistente (SPEC-026, pesquisa R3).
        """

        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            conversation = repos.conversations.get(conversation_id)
            periods = (
                repos.conversations.list_user_participations(conversation_id, user_id)
                if conversation is not None
                else []
            )
            if not periods:
                raise ConversationNotFoundError
            page = repos.messages.list_window(
                conversation_id,
                visible_ranges(periods),
                window.mode,
                window.point,
                window.limit,
            )

        author_ids = list(dict.fromkeys(m.author_user_id for m in page.items))
        profiles = (
            self._profiles.resolve(
                author_ids, access_token=access_token, correlation_id=correlation_id
            )
            if author_ids
            else {}
        )
        items = tuple(
            MessageView(
                message=message,
                author=profile_or_unavailable(message.author_user_id, profiles),
                show_client_message_id=message.author_user_id == user_id,
            )
            for message in page.items
        )
        return MessagePageView(
            items=items,
            has_more=page.has_more,
            has_more_before=page.has_more_before,
            has_more_after=page.has_more_after,
        )

    def mark_conversation_read(
        self, principal: Principal, conversation_id: str, last_read_seq: int
    ) -> None:
        """Avanca o ultimo `seq` visto; so para cima e ate o ultimo da conversa."""

        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            _current_participation(repos, conversation_id, user_id)
            repos.messages.advance_read(conversation_id, user_id, last_read_seq)

    def _send_facts(
        self, user_id: str, conversation_id: str, client_message_id: str
    ) -> _SendFacts:
        with self._unit_of_work() as repos:
            conversation = repos.conversations.get(conversation_id)
            participation = (
                repos.conversations.get_current_participation(conversation_id, user_id)
                if conversation is not None
                else None
            )
            if conversation is None or participation is None:
                raise ConversationNotFoundError
            existing = repos.messages.find_by_client_id(user_id, client_message_id)
            member = repos.members.get(user_id)
            counterpart_id = None
            if conversation.shape.type is ConversationType.DIRECT:
                counterpart_id = next(
                    (
                        p.user_id
                        for p in repos.conversations.list_current_participations(conversation.id)
                        if p.user_id != user_id
                    ),
                    None,
                )
        return _SendFacts(
            conversation=conversation,
            participation=participation,
            existing=existing,
            sender_active=member is None or member.status is MemberStatus.ACTIVE,
            counterpart_id=counterpart_id,
        )

    def _viewer_context(
        self, principal: Principal, facts: _SendFacts, correlation_id: str | None
    ) -> ViewerContext:
        shape = facts.conversation.shape
        counterpart_inactive = False
        if shape.type is ConversationType.DIRECT:
            # Sem o cache: o colega inativo ha menos de 60 segundos ja recusa o envio.
            # Sem o Servico de Usuarios, `DependencyUnavailableError` (HTTP 503).
            entries = (
                {e.id: e for e in self._users.lookup([facts.counterpart_id], correlation_id)}
                if facts.counterpart_id is not None
                else {}
            )
            colleague = entries.get(facts.counterpart_id) if facts.counterpart_id else None
            counterpart_inactive = colleague is None or colleague.status != ACTIVE
        property_inactive = False
        if shape.channel_kind is ChannelKind.PROPERTY and shape.property_id:
            ref = self._profiles.properties([shape.property_id], correlation_id).get(
                shape.property_id
            )
            property_inactive = ref is not None and ref.status == INACTIVE
        return ViewerContext(
            role=facts.participation.role,
            participant_can_publish=facts.participation.can_publish,
            has_general_channel_publish=principal.has_unrestricted(GENERAL_CHANNEL_PUBLISH),
            has_channels_manage=principal.has_unrestricted(CHANNELS_MANAGE),
            counterpart_inactive=counterpart_inactive,
            property_inactive=property_inactive,
        )

    def _author(
        self, user_id: str, access_token: str | None, correlation_id: str | None
    ) -> ChatProfile:
        profiles = self._profiles.resolve(
            [user_id], access_token=access_token, correlation_id=correlation_id
        )
        return profile_or_unavailable(user_id, profiles)


def _user_id(principal: Principal) -> str:
    # `get_principal` ja recusa o token sem `sub` com 401.
    assert principal.user_id is not None
    return principal.user_id


def _current_participation(
    repos: Repositories, conversation_id: str, user_id: str
) -> Participation:
    conversation = repos.conversations.get(conversation_id)
    participation = (
        repos.conversations.get_current_participation(conversation_id, user_id)
        if conversation is not None
        else None
    )
    if participation is None:
        raise ConversationNotFoundError
    return participation


def _ensure_same(message: Message, conversation_id: str, body: str) -> None:
    if message.conversation_id != conversation_id or message.body != body:
        raise MessageClientIdConflictError


def profile_or_unavailable(user_id: str, profiles: dict[str, ChatProfile]) -> ChatProfile:
    """O autor sem cadastro no Servico de Usuarios aparece como inativo, sem nome."""

    return profiles.get(user_id) or ChatProfile(id=user_id, name="", status=INACTIVE)
