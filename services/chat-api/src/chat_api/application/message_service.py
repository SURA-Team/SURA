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
  transacao: o aviso so sai depois do commit (pesquisa R2);
- perfil restrito (SPEC-023, R7): na conversa 1 pra 1 com colega de
  `chat.restrictedProfile.apply`, sem `chat.restrictedProfiles.contact` e sem a
  autorizacao de continuacao, HTTP 403 com `requiredPermission`. As permissoes do colega
  vem da mesma consulta sem cache da situacao dele; a conversa so leitura vem antes (409).
  A mensagem de quem tem perfil restrito grava a autorizacao de continuacao (R8);
- na conversa 1 pra 1, a mesma transacao aplica as transicoes de Solicitacoes (SPEC-023,
  modelo de dados): responder aceita, e a mensagem do colega abre ou reabre a
  solicitacao de quem recebe. As duas participacoes sao lidas com trava da linha, como nas
  acoes de aceitar, arquivar e excluir, para nenhuma mudanca se perder;
- o efeito do envio para o push (`request_effect`, R11) volta no resultado, sem ser
  gravado. A mensagem que abre uma solicitacao gera o log `chat_request_opened`, com a
  correlacao e sem o texto (R12).

Avisos (SPEC-028, pesquisa R4 e R5): na mesma transacao, a mensagem nova grava em
`notification_outbox` os avisos de quem deve receber (`MessageNotifications.stage`), com
o `request_effect` da conversa 1 pra 1. As chaves voltam em `SendResult`, e a rota publica
depois do commit, fora da resposta ao autor. O nome da conversa e lido antes da transacao.

Previa de link (SPEC-032, T058; pesquisa R9): com `linkPreviewId`, a previa e ligada na
mesma transacao, depois do `INSERT` da mensagem, so se confere; senao, a mensagem sai sem
ela, sem erro (ADR-051, item 4). A repeticao pelo `clientMessageId` nao olha
`linkPreviewId` e devolve a mensagem com a previa que ela ja tem.

Recibos (SPEC-025, T026 e T027; pesquisa R2, R3 e R5), pelo `ReceiptService`:

- o avanco do `last_read_seq` em `sendMessage` e `markConversationRead` grava a leitura
  das mensagens de outros autores do intervalo, na mesma transacao (decisao D13);
- quem responde em Solicitacoes passa a `accepted`: a mesma transacao grava a leitura do
  que ja estava na tela, com a hora do aceite (T059, decisao D4);
- `deliveryStatus` so nas mensagens do proprio colaborador, na conversa 1 pra 1 e no
  grupo: `sent` no envio, e o resumo calculado em `listConversationMessages`. No grupo,
  tambem `readCount` e `recipientsCount` ("Lida por X de Y", DEC-085 q1; T051);
- `listConversationMessages` grava a entrega implicita ate o maior `seq` devolvido, numa
  transacao propria, depois da leitura; uma falha nela nao muda a resposta (decisao D2).
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any, Protocol

from chat_api.application.attachment_service import (
    AttachmentLinker,
    PreparedAttachments,
)
from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
    DependencyUnavailableError,
    InvalidFieldError,
    MessageClientIdConflictError,
    MessageNotFoundError,
    PermissionDeniedError,
)
from chat_api.application.member_sync_service import utc_now
from chat_api.application.notification_publisher import MessageNotifications
from chat_api.application.ports.directory import UserDirectory
from chat_api.application.ports.repositories import Repositories, UnitOfWork
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.application.receipt_service import ImplicitDelivery, ReceiptService
from chat_api.application.reply_views import quote_author_ids, quotes_for, threads_for
from chat_api.domain.attachment import AttachmentInput, check_attachment_request
from chat_api.domain.conversation import (
    ChannelKind,
    Conversation,
    ConversationType,
    SendRefusal,
    ViewerContext,
    can_publish,
    send_refusal,
)
from chat_api.domain.conversation_request import (
    RequestEffect,
    RequestState,
    RequestStatus,
    on_message_sent,
)
from chat_api.domain.link_preview import AttachedLinkPreview
from chat_api.domain.markdown import first_link
from chat_api.domain.member import MemberStatus
from chat_api.domain.mention import (
    NO_MENTIONS,
    MentionFacts,
    MentionInput,
    validate_mentions,
)
from chat_api.domain.message import (
    Message,
    MessageKind,
    validate_send_input,
)
from chat_api.domain.message_search import search_document
from chat_api.domain.message_window import WindowQuery
from chat_api.domain.participation import Participation, visible_ranges
from chat_api.domain.permissions import (
    CHANNELS_MANAGE,
    GENERAL_CHANNEL_PUBLISH,
    RESTRICTED_PROFILES_CONTACT,
    Principal,
)
from chat_api.domain.receipts import (
    DeliveryStatus,
    DeliverySummary,
    conversation_has_receipts,
)
from chat_api.domain.reply import (
    ReplyQuote,
    ReplyTargetNotFoundError,
    ThreadSummary,
    check_reply_target,
    quote_for_viewer,
    thread_audience,
)
from chat_api.domain.restricted_profile import (
    ChatPermissionFlags,
    flags_of,
    records_continuation,
)
from chat_api.settings import DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS

REQUEST_OPENED_EVENT = "chat_request_opened"


class RequestOpenedLog(Protocol):
    def event(
        self,
        event_type: str,
        *,
        correlation_id: str | None,
        conversation_id: str,
        user_id: str,
    ) -> None: ...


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
    # SPEC-030 (T008): `Message.reactions`, com `reactedByMe` de quem consulta; vazio sem
    # reacao e na mensagem excluida. Os itens sao `ReactionSummaryView`.
    reactions: tuple[Any, ...] = ()
    # SPEC-030 (T051): `Message.replyTo` como quem le a ve, com o perfil do autor da citada,
    # e `Message.thread` na mensagem que abre a thread.
    reply_to: ReplyQuote | None = None
    reply_to_author: ChatProfile | None = None
    thread: ThreadSummary | None = None


@dataclass(frozen=True, slots=True)
class TaskNoticeInput:
    """A tarefa do aviso "criou a tarefa", ja conferida no Gerenciamento de Tarefas."""

    task_id: str
    title: str


@dataclass(frozen=True, slots=True)
class SendResult:
    view: MessageView
    created: bool
    # Efeito do envio sobre quem recebe, para o push da SPEC-028 (SPEC-023, R11). Nao e
    # gravado; `none` fora da conversa 1 pra 1 e na repeticao do mesmo envio.
    request_effect: RequestEffect = RequestEffect.NONE
    # SPEC-030 (T036, R3): as entradas do push da SPEC-028 (R12 dela). So os `type: user`
    # conferidos como participantes vigentes, e `@todos`; vazios na repeticao do envio.
    mentioned_user_ids: tuple[str, ...] = ()
    mentions_everyone: bool = False
    # SPEC-030 (T050, N7): quem e avisado da resposta em thread, para a SPEC-028; vazio
    # fora da thread e na repeticao do envio.
    thread_audience_user_ids: tuple[str, ...] = ()
    # SPEC-028: as chaves dos avisos gravados na transacao, para publicar depois do commit.
    notification_keys: tuple[str, ...] = ()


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
    # Periodo vigente do colega na conversa 1 pra 1 (autorizacao de continuacao).
    counterpart: Participation | None = None
    existing_link_preview: AttachedLinkPreview | None = None
    existing_delivery: DeliverySummary | None = None
    # SPEC-030: a citacao da mensagem repetida, como o autor a ve.
    existing_quote: ReplyQuote | None = None


class MessageService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        users: UserDirectory,
        profiles: ProfileResolver,
        clock: Callable[[], datetime] = utc_now,
        edit_window_seconds: int = DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS,
        receipts: ReceiptService | None = None,
        request_log: RequestOpenedLog | None = None,
        notifications: MessageNotifications | None = None,
        attachments: AttachmentLinker | None = None,
    ) -> None:
        self._unit_of_work = unit_of_work
        # SPEC-029: conferencia e vinculo dos anexos no Servico de Arquivos. Sem ele, a
        # mensagem com anexo nao e aceita (HTTP 503).
        self._attachments = attachments
        # SPEC-028: sem ele (testes de outras specs), nenhum aviso e gravado.
        self._notifications = notifications
        # SPEC-025: sem ele (testes da SPEC-024), nenhum recibo e gravado.
        self._receipts = receipts
        # Consulta sem cache, para a situacao do colega na conversa 1 pra 1 (R11).
        self._users = users
        self._profiles = profiles
        self._clock = clock
        self._edit_window_seconds = edit_window_seconds
        self._request_log = request_log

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
        mentions: Sequence[MentionInput] = (),
        reply_to_message_id: str | None = None,
        thread_root_id: str | None = None,
        sticker_id: str | None = None,
        task_notice: TaskNoticeInput | None = None,
        attachments: Sequence[AttachmentInput] = (),
    ) -> SendResult:
        user_id = _user_id(principal)
        # SPEC-030 (R4 e R5): citar e responder em thread sao excludentes.
        if reply_to_message_id is not None and thread_root_id is not None:
            raise InvalidFieldError("threadRootId")
        if task_notice is not None:
            # SPEC-030 (T076): o aviso "criou a tarefa", so por `publishTaskNotice`, que ja
            # conferiu a tarefa; sem texto, sem mencao, sem citacao.
            message_kind, body = MessageKind.TASK_CREATED, None
        else:
            # Texto vazio, so espacos, longo demais ou com controle: HTTP 400 em `body`.
            # SPEC-031: `kind` ausente vale `text`; fora da lista, HTTP 400 em `kind`.
            # SPEC-030 (T061): figurinha so com `stickerId` da lista fechada, sem `body`.
            message_kind, body = validate_send_input(kind, body, sticker_id)
        # SPEC-030 (R3): mencao so em `kind: text`.
        if mentions and message_kind is not MessageKind.TEXT:
            raise InvalidFieldError("mentions")
        # SPEC-029 (R3): a forma dos anexos, antes de qualquer chamada ao Arquivos.
        attachment_type = check_attachment_request(message_kind, attachments)
        file_ids = tuple(item.file_id for item in attachments)

        facts = self._send_facts(user_id, conversation_id, client_message_id)
        if facts.existing is not None:
            _ensure_same(
                facts.existing,
                conversation_id,
                body,
                message_kind,
                sticker_id,
                file_ids,
            )
            author = self._author(user_id, access_token, correlation_id)
            return SendResult(
                self._with_quote(
                    self._view(
                        facts.existing,
                        author,
                        True,
                        facts.existing_link_preview,
                        facts.existing_delivery,
                    ),
                    facts.existing_quote,
                    access_token,
                    correlation_id,
                ),
                created=False,
            )

        context = self._viewer_context(principal, facts, correlation_id)
        refusal = send_refusal(
            facts.conversation.shape, context, sender_active=facts.sender_active
        )
        if refusal is SendRefusal.MISSING_PERMISSION:
            raise PermissionDeniedError(GENERAL_CHANNEL_PUBLISH)
        if refusal is SendRefusal.RESTRICTED_COUNTERPART:
            raise PermissionDeniedError(RESTRICTED_PROFILES_CONTACT)
        if refusal is SendRefusal.NOT_ALLOWED:
            raise ConversationActionNotAllowedError

        author = self._author(user_id, access_token, correlation_id)
        # SPEC-029 (R2, passos 3 e 4; A2): os anexos sao conferidos e vinculados a
        # mensagem, com o `messageId` gerado antes, fora da transacao da conversa, para a
        # trava de `seq` nao esperar a rede. Uma falha depois desfaz os vinculos.
        prepared: PreparedAttachments | None = None
        if attachment_type is not None:
            if self._attachments is None:
                raise DependencyUnavailableError("files-api")
            prepared = self._attachments.prepare(
                attachment_type,
                attachments,
                author_user_id=user_id,
                conversation_id=conversation_id,
                message_id=str(uuid.uuid4()),
                access_token=access_token,
                correlation_id=correlation_id,
            )
        notification_name = (
            self._notifications.conversation_name(facts.conversation, correlation_id)
            if self._notifications is not None
            else None
        )
        notification_keys: tuple[str, ...] = ()
        try:
            with self._unit_of_work() as repos:
                # A trava da conversa serializa o envio com a saida e a remocao de
                # participantes, que usam a mesma trava.
                repos.conversations.lock_conversation(conversation_id)
                if (
                    repos.conversations.get_current_participation(
                        conversation_id, user_id
                    )
                    is None
                ):
                    raise ConversationNotFoundError
                # SPEC-030 (T036): conferidas sob a trava, com os participantes de agora; a
                # recusa vem antes de gravar, e nada e gravado.
                mention_facts = self.check_mentions(
                    repos,
                    facts.conversation,
                    user_id,
                    body,
                    mentions,
                    author_can_publish=can_publish(facts.conversation.shape, context),
                )
                # SPEC-030 (T050): a citada ou a raiz, visivel ao autor e nao excluida.
                quote = self._check_reply_target(
                    repos, conversation_id, user_id, reply_to_message_id, thread_root_id
                )
                message, created = repos.messages.append(
                    conversation_id,
                    user_id,
                    client_message_id,
                    body,
                    kind=message_kind,
                    mentions=mention_facts.stored,
                    reply_to_message_id=reply_to_message_id,
                    thread_root_id=thread_root_id,
                    sticker_id=sticker_id,
                    # SPEC-033 (T009): o texto buscavel, na mesma instrucao do envio.
                    search_text=search_document(body),
                    task_id=task_notice.task_id if task_notice is not None else None,
                    task_title=task_notice.title if task_notice is not None else None,
                    message_id=prepared.message_id if prepared is not None else None,
                )
                if created and prepared is not None:
                    # SPEC-029 (R2, passo 5): os anexos na mesma transacao da mensagem.
                    message = replace(
                        message,
                        attachments=repos.attachments.add(message.id, prepared.items),
                    )
                if created and task_notice is not None:
                    repos.task_notices.add(
                        conversation_id, task_notice.task_id, message.id
                    )
                audience: tuple[str, ...] = ()
                effect = RequestEffect.NONE
                sender_accepted = False
                link_preview = None
                delivery: DeliverySummary | None = None
                if created:
                    if link_preview_id is not None:
                        link_preview = repos.link_previews.attach_to_message(
                            link_preview_id=link_preview_id,
                            message_id=message.id,
                            author_user_id=user_id,
                            message_first_link=first_link(body)
                            if body is not None
                            else None,
                            now=self._clock(),
                        )
                    advance = repos.messages.advance_read(
                        conversation_id, user_id, message.seq
                    )
                    if facts.conversation.shape.type is ConversationType.DIRECT:
                        effect, sender_accepted = self._apply_request_transitions(
                            repos,
                            conversation_id,
                            user_id,
                            facts.counterpart_id,
                            message.seq,
                            flags_of(principal),
                        )
                    repos.notifier.notify_message(
                        conversation_id, message.id, correlation_id
                    )
                    if thread_root_id is not None:
                        # A raiz vai de novo, com `thread.replyCount` novo (R5).
                        repos.notifier.notify_message_updated(
                            conversation_id, thread_root_id, correlation_id
                        )
                        audience = self._thread_audience(
                            repos,
                            conversation_id,
                            thread_root_id,
                            user_id,
                            mention_facts,
                        )
                    # SPEC-028 (pesquisa R4): o aviso entra na transacao da mensagem.
                    if self._notifications is not None:
                        notification_keys = self._notifications.stage(
                            repos,
                            conversation=facts.conversation,
                            message=message,
                            request_effect=effect,
                            conversation_name=notification_name,
                            # SPEC-030 (T041): quem foi mencionado e o @todos.
                            mentioned_user_ids=mention_facts.mentioned_user_ids,
                            mentions_everyone=mention_facts.mentions_everyone,
                            # SPEC-030 (N7): a resposta em thread avisa só a plateia.
                            thread_audience_user_ids=audience
                            if thread_root_id is not None
                            else None,
                        )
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
                    # SPEC-025 (T059, decisao D4): responder aceita a conversa (SPEC-023, R6);
                    # o que ja estava na tela passa a lido com a hora do aceite.
                    if sender_accepted and self._receipts is not None:
                        self._receipts.record_read_on_accept(
                            repos,
                            conversation=facts.conversation,
                            recipient_user_id=user_id,
                            correlation_id=correlation_id,
                        )
                else:
                    link_preview = repos.link_previews.for_messages([message.id]).get(
                        message.id
                    )
                if self._receipts is not None and (
                    not created
                    or facts.conversation.shape.type is ConversationType.GROUP
                ):
                    # O grupo leva o "Lida por 0 de Y" ja no envio (DEC-085 q1), e a repeticao
                    # devolve o status de agora (decisao D16).
                    delivery = self._receipts.delivery_summaries(
                        repos,
                        conversation=facts.conversation,
                        viewer_user_id=user_id,
                        messages=[message],
                    ).get(message.id)
        except BaseException:
            # SPEC-029 (R2, passo 6): a gravacao falhou; os vinculos sao desfeitos.
            self._compensate(prepared, access_token, correlation_id)
            raise
        if prepared is not None:
            if created:
                self._attachments.log_sent(  # type: ignore[union-attr]
                    conversation_id, message.id, prepared, "accepted", correlation_id
                )
            else:
                # Outro envio com o mesmo `clientMessageId` gravou primeiro: os vinculos
                # do `messageId` gerado aqui sao desfeitos (R2, passo 6).
                self._compensate(prepared, access_token, correlation_id)
        if not created:
            # Outro envio com o mesmo `clientMessageId` gravou primeiro.
            _ensure_same(
                message, conversation_id, body, message_kind, sticker_id, file_ids
            )
        elif (
            delivery is None
            and self._receipts is not None
            and conversation_has_receipts(facts.conversation.shape.type)
        ):
            delivery = DeliverySummary(DeliveryStatus.SENT)
        if effect is RequestEffect.REQUEST_OPENED and self._request_log is not None:
            # Quem age e quem enviou; o destinatario fica so na conversa (R12).
            self._request_log.event(
                REQUEST_OPENED_EVENT,
                correlation_id=correlation_id,
                conversation_id=conversation_id,
                user_id=user_id,
            )
        return SendResult(
            self._with_quote(
                self._view(message, author, True, link_preview, delivery),
                quote,
                access_token,
                correlation_id,
            ),
            created=created,
            request_effect=effect,
            notification_keys=notification_keys,
            mentioned_user_ids=mention_facts.mentioned_user_ids if created else (),
            mentions_everyone=mention_facts.mentions_everyone if created else False,
            thread_audience_user_ids=audience if created else (),
        )

    def _compensate(
        self,
        prepared: PreparedAttachments | None,
        access_token: str | None,
        correlation_id: str | None,
    ) -> None:
        if prepared is None or self._attachments is None:
            return
        self._attachments.compensate(
            [item.file_id for item in prepared.items],
            prepared.message_id,
            access_token=access_token,
            correlation_id=correlation_id,
        )

    def _check_reply_target(
        self,
        repos: Repositories,
        conversation_id: str,
        user_id: str,
        reply_to_message_id: str | None,
        thread_root_id: str | None,
    ) -> ReplyQuote | None:
        """Confere a citada ou a raiz (R4 e R5) e devolve a citacao como o autor a ve."""

        target_id = reply_to_message_id or thread_root_id
        if target_id is None:
            return None
        target = repos.messages.get(target_id)
        ranges = visible_ranges(
            repos.conversations.list_user_participations(conversation_id, user_id)
        )
        try:
            check_reply_target(
                reply_to_message_id=reply_to_message_id,
                thread_root_id=thread_root_id,
                conversation_id=conversation_id,
                target=target,
                author_ranges=ranges,
            )
        except ReplyTargetNotFoundError as exc:
            raise MessageNotFoundError from exc
        if reply_to_message_id is None:
            return None
        return quote_for_viewer(reply_to_message_id, target, ranges)

    def _thread_audience(
        self,
        repos: Repositories,
        conversation_id: str,
        root_id: str,
        replier_user_id: str,
        mention_facts: MentionFacts,
    ) -> tuple[str, ...]:
        root = repos.messages.get(root_id)
        if root is None:  # pragma: no cover - conferida antes, na mesma transacao
            return ()
        return thread_audience(
            root_author_user_id=root.author_user_id,
            previous_reply_author_ids=repos.messages.thread_reply_author_ids(root_id),
            mentioned_user_ids=mention_facts.mentioned_user_ids,
            current_participant_ids=[
                item.user_id
                for item in repos.conversations.list_current_participations(
                    conversation_id
                )
            ],
            replier_user_id=replier_user_id,
        )

    def _with_quote(
        self,
        view: MessageView,
        quote: ReplyQuote | None,
        access_token: str | None,
        correlation_id: str | None,
    ) -> MessageView:
        """A view com a citacao e o perfil do autor da citada, quando ha."""

        if quote is None:
            return view
        quote_author = None
        if quote.author_user_id is not None:
            quote_author = self._author(
                quote.author_user_id, access_token, correlation_id
            )
        return replace(view, reply_to=quote, reply_to_author=quote_author)

    def check_mentions(
        self,
        repos: Repositories,
        conversation: Conversation,
        author_user_id: str,
        body: str | None,
        mentions: Sequence[MentionInput],
        *,
        author_can_publish: bool,
    ) -> MentionFacts:
        """`validate_mentions` com os participantes vigentes (SPEC-030, R3). Usado tambem
        pela edicao (`message_change_service`)."""

        if not mentions:
            return NO_MENTIONS
        participants = repos.conversations.list_current_participations(conversation.id)
        return validate_mentions(
            body or "",
            mentions,
            conversation_type=conversation.shape.type,
            author_user_id=author_user_id,
            participant_user_ids=[item.user_id for item in participants],
            author_can_publish=author_can_publish,
        )

    def _apply_request_transitions(
        self,
        repos: Repositories,
        conversation_id: str,
        sender_id: str,
        recipient_id: str | None,
        seq: int,
        sender_flags: ChatPermissionFlags,
    ) -> tuple[RequestEffect, bool]:
        """Transicoes de `request_status` do envio, na transacao da mensagem (SPEC-023),
        e a autorizacao de continuacao de quem tem perfil restrito (R8).

        Devolve o efeito para quem recebe e se quem envia passou a `accepted` agora (de
        `pending`, `archived` ou `deleted`), para a leitura no aceite (SPEC-025, T059)."""

        sender = repos.conversations.lock_current_participation(
            conversation_id, sender_id
        )
        recipient = (
            repos.conversations.lock_current_participation(
                conversation_id, recipient_id
            )
            if recipient_id is not None
            else None
        )
        if sender is None or sender.request_state is None:
            return RequestEffect.NONE, False
        at = self._clock()
        if records_continuation(
            sender_flags, already_authorized=sender.authorized_continuation
        ):
            repos.conversations.authorize_continuation(conversation_id, sender_id, at)
        recipient_state = recipient.request_state if recipient is not None else None

        # Sem o colega vigente (nao acontece na 1 pra 1), so quem escreve muda.
        transition = on_message_sent(
            sender.request_state,
            recipient_state or RequestState(RequestStatus.ACCEPTED),
            seq,
        )
        sender_accepted = transition.sender_changed and (
            transition.sender.status is RequestStatus.ACCEPTED
        )
        if transition.sender_changed:
            repos.conversations.save_request_state(
                conversation_id, sender_id, transition.sender, at
            )
        if recipient_state is None or recipient_id is None:
            return RequestEffect.NONE, sender_accepted
        if transition.recipient_changed:
            repos.conversations.save_request_state(
                conversation_id, recipient_id, transition.recipient, at
            )
        return transition.effect, sender_accepted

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
            ranges = visible_ranges(periods)
            page = repos.messages.list_window(
                conversation_id,
                ranges,
                window.mode,
                window.point,
                window.limit,
            )
            # SPEC-030 (T051): citacoes e threads da pagina, em lote (R4 e R5).
            quotes = quotes_for(repos, page.items, ranges)
            threads = threads_for(repos, conversation_id, page.items, ranges)
            link_previews = repos.link_previews.for_messages([m.id for m in page.items])
            # SPEC-030 (T008): reacoes da pagina, em lote (R1). Importado aqui por ser ciclico.
            from chat_api.application.reaction_service import reactions_by_message

            reactions = reactions_by_message(repos.reactions, user_id, page.items)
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

        author_ids = list(
            dict.fromkeys(
                [m.author_user_id for m in page.items]
                + quote_author_ids(quotes.values())
            )
        )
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
                reactions=reactions.get(message.id, ()),
                **_delivery_fields(summaries.get(message.id)),
                **reply_fields(
                    quotes.get(message.id), threads.get(message.id), profiles
                ),
            )
            for message in page.items
        )
        # SPEC-025 (decisao D2): as devolvidas chegaram ao aparelho. So depois de a
        # resposta estar montada; a falha fica no log, sem mudar a resposta. Quem nao
        # participa mais so le (SPEC-026, R3): nao grava entrega.
        if (
            self._receipts is not None
            and page.items
            and any(period.is_current for period in periods)
        ):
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
        # SPEC-034 (T045): `viewerMarks` da pessoa; importado aqui por ser ciclico.
        from chat_api.application.viewer_marks import attach_viewer_marks

        with self._unit_of_work() as repos:
            return attach_viewer_marks(
                MessagePageView(
                    items=items,
                    has_more=page.has_more,
                    has_more_before=page.has_more_before,
                    has_more_after=page.has_more_after,
                ),
                user_id,
                repos.saved_messages,
            )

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
            advance = repos.messages.advance_read(
                conversation_id, user_id, last_read_seq
            )
            if advance is not None and self._receipts is not None:
                self._receipts.record_read(
                    repos,
                    conversation=conversation,
                    recipient_user_id=user_id,
                    previous_seq=advance.previous,
                    current_seq=advance.current,
                    correlation_id=correlation_id,
                )
            # SPEC-028 (pesquisa R3): os aparelhos de quem leu recebem o contador novo
            # depois do commit; a marca que nao avancou nao muda nada e nao avisa.
            if advance is not None and advance.advanced:
                repos.notifier.notify_notification_state(
                    user_id, conversation_id, correlation_id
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
                    repos,
                    conversation=conversation,
                    viewer_user_id=user_id,
                    messages=[existing],
                ).get(existing.id)
                if existing is not None and self._receipts is not None
                else None
            )
            existing_quote = None
            if existing is not None and existing.reply_to_message_id is not None:
                existing_quote = quotes_for(
                    repos,
                    [existing],
                    visible_ranges(
                        repos.conversations.list_user_participations(
                            conversation_id, user_id
                        )
                    ),
                ).get(existing.id)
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
        return _SendFacts(
            conversation=conversation,
            participation=participation,
            existing=existing,
            sender_active=member is None or member.status is MemberStatus.ACTIVE,
            counterpart_id=counterpart.user_id if counterpart is not None else None,
            counterpart=counterpart,
            existing_link_preview=existing_link_preview,
            existing_delivery=existing_delivery,
            existing_quote=existing_quote,
        )

    def _viewer_context(
        self, principal: Principal, facts: _SendFacts, correlation_id: str | None
    ) -> ViewerContext:
        shape = facts.conversation.shape
        counterpart_inactive = False
        counterpart_permissions = ChatPermissionFlags.from_codes(())
        if shape.type is ConversationType.DIRECT:
            # Sem o cache: o colega inativo ha menos de 60 segundos ja recusa o envio.
            # Sem o Servico de Usuarios, `DependencyUnavailableError` (HTTP 503).
            entries = (
                {
                    e.id: e
                    for e in self._users.lookup([facts.counterpart_id], correlation_id)
                }
                if facts.counterpart_id is not None
                else {}
            )
            colleague = (
                entries.get(facts.counterpart_id) if facts.counterpart_id else None
            )
            counterpart_inactive = colleague is None or colleague.status != ACTIVE
            if colleague is not None:
                # Na mesma consulta sem cache: a permissao retirada vale ja (FR-013).
                counterpart_permissions = ChatPermissionFlags.from_codes(
                    colleague.chat_permissions
                )
        property_inactive = False
        if shape.channel_kind is ChannelKind.PROPERTY and shape.property_id:
            ref = self._profiles.properties([shape.property_id], correlation_id).get(
                shape.property_id
            )
            property_inactive = ref is not None and ref.status == INACTIVE
        return ViewerContext(
            role=facts.participation.role,
            participant_can_publish=facts.participation.can_publish,
            has_general_channel_publish=principal.has_unrestricted(
                GENERAL_CHANNEL_PUBLISH
            ),
            has_channels_manage=principal.has_unrestricted(CHANNELS_MANAGE),
            counterpart_inactive=counterpart_inactive,
            property_inactive=property_inactive,
            viewer_permissions=flags_of(principal),
            counterpart_permissions=counterpart_permissions,
            counterpart_authorized_continuation=(
                facts.counterpart is not None
                and facts.counterpart.authorized_continuation
            ),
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

    # SPEC-030 (T022): a reacao usa o mesmo contexto do envio (conversa so leitura e perfil
    # restrito, com a situacao do colega 1 pra 1 sem cache), sem olhar `canPublish` (N12).
    def action_context(
        self,
        principal: Principal,
        conversation: Conversation,
        participation: Participation,
        *,
        counterpart: Participation | None,
        correlation_id: str | None,
    ) -> ViewerContext:
        facts = _SendFacts(
            conversation=conversation,
            participation=participation,
            existing=None,
            sender_active=True,
            counterpart_id=counterpart.user_id if counterpart is not None else None,
            counterpart=counterpart,
        )
        return self._viewer_context(principal, facts, correlation_id)

    # SPEC-031 (T037): a edicao usa a mesma regra de quem escreve (`viewer.canPublish`),
    # com a situacao do colega 1 pra 1 consultada sem cache, como o envio (R4).
    def publish_refusal(
        self,
        principal: Principal,
        conversation: Conversation,
        participation: Participation,
        *,
        sender_active: bool,
        counterpart: Participation | None,
        correlation_id: str | None,
    ) -> SendRefusal | None:
        # O periodo do colega leva a autorizacao de continuacao (SPEC-023, R8).
        facts = _SendFacts(
            conversation=conversation,
            participation=participation,
            existing=None,
            sender_active=sender_active,
            counterpart_id=counterpart.user_id if counterpart is not None else None,
            counterpart=counterpart,
        )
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
    sticker_id: str | None = None,
    file_ids: tuple[str, ...] = (),
) -> None:
    # SPEC-031: outro `kind` com o mesmo `clientMessageId` tambem e conflito; SPEC-030,
    # outra figurinha tambem; SPEC-029, outros arquivos ou outra ordem tambem.
    if (
        message.conversation_id != conversation_id
        or message.body != body
        or message.kind is not kind
        or message.sticker_id != sticker_id
        or tuple(item.file_id for item in message.attachments) != file_ids
    ):
        raise MessageClientIdConflictError


def with_reply_fields(
    unit_of_work: UnitOfWork,
    profiles: ProfileResolver,
    view: MessageView,
    viewer_user_id: str,
    *,
    access_token: str | None,
    correlation_id: str | None,
) -> MessageView:
    """A view de uma mensagem avulsa (edicao, reacao) com `replyTo` e `thread` como quem
    pediu os ve (SPEC-030, T051). A excluida segue a lista fechada e fica como esta."""

    message = view.message
    if message.is_deleted or (
        message.reply_to_message_id is None and message.thread_root_id is not None
    ):
        return view
    with unit_of_work() as repos:
        ranges = visible_ranges(
            repos.conversations.list_user_participations(
                message.conversation_id, viewer_user_id
            )
        )
        quotes = quotes_for(repos, [message], ranges)
        threads = threads_for(repos, message.conversation_id, [message], ranges)
    quote_authors = quote_author_ids(quotes.values())
    resolved = (
        profiles.resolve(
            quote_authors, access_token=access_token, correlation_id=correlation_id
        )
        if quote_authors
        else {}
    )
    return replace(
        view, **reply_fields(quotes.get(message.id), threads.get(message.id), resolved)
    )


def reply_fields(
    quote: ReplyQuote | None,
    thread: ThreadSummary | None,
    profiles: dict[str, ChatProfile],
) -> dict[str, Any]:
    """Campos de `MessageView` da SPEC-030 (`replyTo` e `thread`), com o perfil do autor
    da citada ja resolvido em `profiles`."""

    author = (
        profile_or_unavailable(quote.author_user_id, profiles)
        if quote is not None and quote.author_user_id is not None
        else None
    )
    return {"reply_to": quote, "reply_to_author": author, "thread": thread}


def profile_or_unavailable(
    user_id: str, profiles: dict[str, ChatProfile]
) -> ChatProfile:
    """O autor sem cadastro no Servico de Usuarios aparece como inativo, sem nome."""

    return profiles.get(user_id) or ChatProfile(id=user_id, name="", status=INACTIVE)
