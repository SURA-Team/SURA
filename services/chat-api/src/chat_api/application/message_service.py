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

Previa de link (SPEC-032, T058; pesquisa R9): com `linkPreviewId`, a previa e ligada na
mesma transacao, depois do `INSERT` da mensagem, so se confere; senao, a mensagem sai sem
ela, sem erro (ADR-051, item 4). A repeticao pelo `clientMessageId` nao olha
`linkPreviewId` e devolve a mensagem com a previa que ela ja tem.

Recibos (SPEC-025, T026 e T027; pesquisa R2, R3 e R5), pelo `ReceiptService`:

- o avanco do `last_read_seq` em `sendMessage` e `markConversationRead` grava a leitura
  das mensagens de outros autores do intervalo, na mesma transacao (decisao D13);
- `deliveryStatus` so nas mensagens do proprio colaborador, na conversa 1 pra 1 e no
  grupo: `sent` no envio, e o resumo calculado em `listConversationMessages`. No grupo,
  tambem `readCount` e `recipientsCount` ("Lida por X de Y", DEC-085 q1; T051);
- `listConversationMessages` grava a entrega implicita ate o maior `seq` devolvido, numa
  transacao propria, depois da leitura; uma falha nela nao muda a resposta (decisao D2).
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
from chat_api.application.receipt_service import ImplicitDelivery, ReceiptService
from chat_api.domain.conversation import (
    ChannelKind,
    Conversation,
    ConversationType,
    SendRefusal,
    ViewerContext,
    send_refusal,
)
from chat_api.domain.link_preview import AttachedLinkPreview
from chat_api.domain.markdown import first_link
from chat_api.domain.member import MemberStatus
from chat_api.domain.message import Message, MessageKind, validate_send_input
from chat_api.domain.participation import Participation
from chat_api.domain.permissions import (
    CHANNELS_MANAGE,
    GENERAL_CHANNEL_PUBLISH,
    Principal,
)
from chat_api.domain.receipts import (
    DeliveryStatus,
    DeliverySummary,
    conversation_has_receipts,
)
from chat_api.settings import DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS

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
    # SPEC-031: janela de `editableUntil` (`CHAT_MESSAGE_EDIT_WINDOW_SECONDS`).
    edit_window_seconds: int = DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS
    # SPEC-032: a previa ligada a mensagem (`Message.linkPreview`), ou nenhuma.
    link_preview: AttachedLinkPreview | None = None
    # SPEC-025: `Message.deliveryStatus`, so para o autor, na conversa 1 pra 1 e no grupo.
    delivery_status: DeliveryStatus | None = None
    # SPEC-025 (DEC-085 q1): `readCount` e `recipientsCount`, so para o autor e no grupo.
    read_count: int | None = None
    recipients_count: int | None = None


@dataclass(frozen=True, slots=True)
class SendResult:
    view: MessageView
    created: bool


@dataclass(frozen=True, slots=True)
class MessagePageView:
    items: tuple[MessageView, ...]
    has_more: bool


@dataclass(frozen=True, slots=True)
class _SendFacts:
    conversation: Conversation
    participation: Participation
    existing: Message | None
    sender_active: bool
    counterpart_id: str | None
    existing_link_preview: AttachedLinkPreview | None = None
    existing_delivery: DeliverySummary | None = None


class MessageService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        users: UserDirectory,
        profiles: ProfileResolver,
        clock: Callable[[], datetime] = utc_now,
        edit_window_seconds: int = DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS,
        receipts: ReceiptService | None = None,
    ) -> None:
        self._unit_of_work = unit_of_work
        # SPEC-025: sem ele (testes da SPEC-024), nenhum recibo e gravado.
        self._receipts = receipts
        # Consulta sem cache, para a situacao do colega na conversa 1 pra 1 (R11).
        self._users = users
        self._profiles = profiles
        self._clock = clock
        self._edit_window_seconds = edit_window_seconds

    def send_message(
        self,
        principal: Principal,
        conversation_id: str,
        client_message_id: str,
        body: str | None,
        *,
        access_token: str | None,
        correlation_id: str | None,
        link_preview_id: str | None = None,
        kind: str | None = None,
    ) -> SendResult:
        user_id = _user_id(principal)
        # Texto vazio, so espacos, longo demais ou com controle: HTTP 400 em `body`.
        # SPEC-031: `kind` ausente vale `text`; fora da lista, HTTP 400 em `kind`.
        message_kind, body = validate_send_input(kind, body)

        facts = self._send_facts(user_id, conversation_id, client_message_id)
        if facts.existing is not None:
            _ensure_same(facts.existing, conversation_id, body, message_kind)
            author = self._author(user_id, access_token, correlation_id)
            return SendResult(
                self._view(
                    facts.existing,
                    author,
                    True,
                    facts.existing_link_preview,
                    facts.existing_delivery,
                ),
                created=False,
            )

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
                conversation_id, user_id, client_message_id, body, kind=message_kind
            )
            link_preview = None
            delivery: DeliverySummary | None = None
            if created:
                if link_preview_id is not None:
                    link_preview = repos.link_previews.attach_to_message(
                        link_preview_id=link_preview_id,
                        message_id=message.id,
                        author_user_id=user_id,
                        message_first_link=first_link(body) if body is not None else None,
                        now=self._clock(),
                    )
                advance = repos.messages.advance_read(conversation_id, user_id, message.seq)
                repos.notifier.notify_message(conversation_id, message.id, correlation_id)
                # SPEC-025 (pesquisa R3): quem responde viu o que estava acima.
                if advance is not None and self._receipts is not None:
                    self._receipts.record_read(
                        repos,
                        conversation=facts.conversation,
                        recipient_user_id=user_id,
                        previous_seq=advance.previous,
                        current_seq=advance.current,
                        correlation_id=correlation_id,
                    )
            else:
                link_preview = repos.link_previews.for_messages([message.id]).get(message.id)
            if self._receipts is not None and (
                not created or facts.conversation.shape.type is ConversationType.GROUP
            ):
                # O grupo leva o "Lida por 0 de Y" ja no envio (DEC-085 q1), e a repeticao
                # devolve o status de agora (decisao D16).
                delivery = self._receipts.delivery_summaries(
                    repos, conversation=facts.conversation, viewer_user_id=user_id,
                    messages=[message],
                ).get(message.id)
        if not created:
            # Outro envio com o mesmo `clientMessageId` gravou primeiro.
            _ensure_same(message, conversation_id, body, message_kind)
        elif (
            delivery is None
            and self._receipts is not None
            and conversation_has_receipts(facts.conversation.shape.type)
        ):
            delivery = DeliverySummary(DeliveryStatus.SENT)
        return SendResult(
            self._view(message, author, True, link_preview, delivery), created=created
        )

    def list_conversation_messages(
        self,
        principal: Principal,
        conversation_id: str,
        *,
        after_seq: int | None,
        limit: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> MessagePageView:
        """Mensagens do periodo vigente, em ordem crescente de `seq` (DEC-017 q3)."""

        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            conversation, participation = _current(repos, conversation_id, user_id)
            page = repos.messages.list_page(
                conversation_id,
                since=participation.joined_at,
                after_seq=after_seq,
                limit=limit,
            )
            link_previews = repos.link_previews.for_messages([m.id for m in page.items])
            summaries = (
                self._receipts.delivery_summaries(
                    repos,
                    conversation=conversation,
                    viewer_user_id=user_id,
                    messages=page.items,
                )
                if self._receipts is not None
                else {}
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
                link_preview=link_previews.get(message.id),
                edit_window_seconds=self._edit_window_seconds,
                **_delivery_fields(summaries.get(message.id)),
            )
            for message in page.items
        )
        # SPEC-025 (decisao D2): as devolvidas chegaram ao aparelho. So depois de a
        # resposta estar montada; a falha fica no log, sem mudar a resposta.
        if self._receipts is not None and page.items:
            self._receipts.record_implicit_delivery(
                user_id,
                [
                    ImplicitDelivery(
                        conversation.id,
                        conversation.shape.type,
                        max(m.seq for m in page.items),
                    )
                ],
                correlation_id,
            )
        return MessagePageView(items=items, has_more=page.has_more)

    def mark_conversation_read(
        self,
        principal: Principal,
        conversation_id: str,
        last_read_seq: int,
        *,
        correlation_id: str | None = None,
    ) -> None:
        """Avanca o ultimo `seq` visto; so para cima e ate o ultimo da conversa.

        SPEC-025 (pesquisa R3): as mensagens de outros autores do intervalo passam a lidas
        na mesma transacao, todas de uma vez (cenario 1.5).
        """

        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            conversation, _ = _current(repos, conversation_id, user_id)
            advance = repos.messages.advance_read(conversation_id, user_id, last_read_seq)
            if advance is not None and self._receipts is not None:
                self._receipts.record_read(
                    repos,
                    conversation=conversation,
                    recipient_user_id=user_id,
                    previous_seq=advance.previous,
                    current_seq=advance.current,
                    correlation_id=correlation_id,
                )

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
            existing_link_preview = (
                repos.link_previews.for_messages([existing.id]).get(existing.id)
                if existing is not None
                else None
            )
            # SPEC-025: a repeticao devolve o status de agora, nao volta a `sent`.
            existing_delivery = (
                self._receipts.delivery_summaries(
                    repos, conversation=conversation, viewer_user_id=user_id, messages=[existing]
                ).get(existing.id)
                if existing is not None and self._receipts is not None
                else None
            )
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
            existing_link_preview=existing_link_preview,
            existing_delivery=existing_delivery,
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

    def _view(
        self,
        message: Message,
        author: ChatProfile,
        show_client_message_id: bool,
        link_preview: AttachedLinkPreview | None = None,
        delivery: DeliverySummary | None = None,
    ) -> MessageView:
        return MessageView(
            message,
            author,
            show_client_message_id,
            link_preview=link_preview,
            edit_window_seconds=self._edit_window_seconds,
            **_delivery_fields(delivery),
        )

    def _author(
        self, user_id: str, access_token: str | None, correlation_id: str | None
    ) -> ChatProfile:
        profiles = self._profiles.resolve(
            [user_id], access_token=access_token, correlation_id=correlation_id
        )
        return profile_or_unavailable(user_id, profiles)

    # SPEC-031 (T037): a edicao usa a mesma regra de quem escreve (`viewer.canPublish`),
    # com a situacao do colega 1 pra 1 consultada sem cache, como o envio (R4).
    def publish_refusal(
        self,
        principal: Principal,
        conversation: Conversation,
        participation: Participation,
        *,
        sender_active: bool,
        counterpart_id: str | None,
        correlation_id: str | None,
    ) -> SendRefusal | None:
        facts = _SendFacts(conversation, participation, None, sender_active, counterpart_id)
        context = self._viewer_context(principal, facts, correlation_id)
        return send_refusal(conversation.shape, context, sender_active=sender_active)


def _delivery_fields(summary: DeliverySummary | None) -> dict[str, object]:
    """Os campos de `MessageView` que vem do resumo dos recibos (SPEC-025)."""

    if summary is None:
        return {}
    return {
        "delivery_status": summary.status,
        "read_count": summary.read_count,
        "recipients_count": summary.recipients_count,
    }


def _user_id(principal: Principal) -> str:
    # `get_principal` ja recusa o token sem `sub` com 401.
    assert principal.user_id is not None
    return principal.user_id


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


def _ensure_same(
    message: Message,
    conversation_id: str,
    body: str | None,
    kind: MessageKind = MessageKind.TEXT,
) -> None:
    # SPEC-031: outro `kind` com o mesmo `clientMessageId` tambem e conflito.
    if (
        message.conversation_id != conversation_id
        or message.body != body
        or message.kind is not kind
    ):
        raise MessageClientIdConflictError


def profile_or_unavailable(user_id: str, profiles: dict[str, ChatProfile]) -> ChatProfile:
    """O autor sem cadastro no Servico de Usuarios aparece como inativo, sem nome."""

    return profiles.get(user_id) or ChatProfile(id=user_id, name="", status=INACTIVE)
