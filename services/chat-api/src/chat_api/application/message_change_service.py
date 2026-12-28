"""Edicao e exclusao da mensagem (SPEC-031; `editMessage` e `deleteMessage`).

Edicao (pesquisa R3, R4, R5, R7 e R8):

- o texto novo segue a regra do envio da SPEC-024 (`validate_body`): HTTP 400 antes de
  tudo, sem ecoar o texto;
- conversa sem participacao vigente: HTTP 404 `CONVERSATION_NOT_FOUND`;
- quem escreve segue a mesma regra de `viewer.canPublish` que o envio
  (`MessageService.publish_refusal`), com a situacao do colega 1 pra 1 consultada sem
  cache; a consulta e o perfil do autor ficam fora da transacao, para nao segurar a
  trava da mensagem durante uma chamada a outro servico;
- na transacao: o instante do pedido pelo relogio do banco na primeira instrucao, a
  participacao conferida de novo, a mensagem do periodo vigente com a linha travada
  (HTTP 404 `MESSAGE_NOT_FOUND`) e as recusas na ordem de `edit_refusal` (D-031-1 e a
  ordem da Fase 3 no plano);
- o mesmo texto que a mensagem ja tem responde 200 com a mensagem como esta, sem versao,
  sem aviso e sem auditoria (N8);
- a gravacao, o aviso e a auditoria sao passos separados e nomeados: a SPEC-032 (T075)
  acrescenta a previa da edicao e a SPEC-034 (T068) acrescenta, na exclusao, a remocao
  das marcacoes, cada uma com uma chamada dentro da transacao, sem mexer na regra;
- a previa de link da edicao (SPEC-032, N12; pesquisa da SPEC-032, R10): `linkPreviewId`
  ausente mantem a previa ligada se o primeiro link do texto novo e o mesmo dela, e a
  tira se mudou ou sumiu; `null` a tira; um `id` passa pelas conferencias do envio (R9)
  e, falhando, a mensagem fica sem previa, sem erro. A previa tirada volta a nao ter
  mensagem e vence na hora, para a limpeza das nao usadas apaga-la (N13);
- o aviso `messageUpdated` vai por `pg_notify` na transacao, e o PostgreSQL so o entrega
  depois do commit; a auditoria e emitida depois do commit, sem o texto (ADR-059, item 7);
- nada aqui registra o texto em log (R8): o log da requisicao leva so a correlacao, a
  rota e o resultado.

Exclusao pelo autor (T057; pesquisa R4 e R5; plano, N3, N4 e D-031-1):

- na transacao: o instante do pedido pelo relogio do banco, a participacao vigente (HTTP
  404 `CONVERSATION_NOT_FOUND`) e a mensagem do periodo vigente com a linha travada (HTTP
  404 `MESSAGE_NOT_FOUND`). A trava serializa a exclusao com a edicao: a que chega depois
  le o que a outra gravou, e a mensagem nunca fica excluida com texto novo visivel;
- a mensagem ja excluida responde 200 com o aviso como esta, sem gravacao, sem aviso e
  sem auditoria (D-031-1; a excecao fica no ADR-019, revisao do #210);
- depois, as recusas de `author_delete_refusal`: mensagem de outra pessoa e prazo. Sem
  `canPublish` (N3); a propria mensagem do dono ou de quem modera segue o prazo (N4);
- a exclusao e logica: `body` e as versoes ficam no banco ate o expurgo (ADR-059, item
  5); `seq`, `lastActivityAt` e a ordem da lista de conversas nao mudam (R5);
- a gravacao, o aviso e a auditoria sao passos nomeados, como na edicao. A auditoria
  `ChatMessageDeleted` sai depois do commit, sem o texto.

Remocao pela moderacao (T069; pesquisa R4 e R7; ADR-063, itens 2, 3, 5 e 6):

- a mensagem de outra pessoa passa por `moderation_delete_refusal`, depois da mesma
  participacao e da mesma mensagem do periodo vigente: na conversa 1 pra 1, HTTP 409
  `CONVERSATION_ACTION_NOT_ALLOWED`; em grupo ou canal, sem ser o dono e sem
  `chat.messages.moderate`, HTTP 403 com a permissao exigida. A qualquer tempo, sem prazo;
- a propria mensagem segue sempre a regra do autor, com prazo, tambem para quem modera
  (N4; ADR-063, item 3);
- grava `deletion_reason = moderation` e quem removeu, e a auditoria
  `ChatMessageRemovedByModeration` leva `messageAuthorId`, sem o texto.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import Enum
from typing import Final
from uuid import uuid4

from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
    KindNotEditableError,
    MessageNotFoundError,
    MessageWindowExpiredError,
    PermissionDeniedError,
)
from chat_api.application.message_service import (
    MessageService,
    MessageView,
    profile_or_unavailable,
    with_reply_fields,
)
from chat_api.application.ports.audit_trail import AuditTrail
from chat_api.application.ports.directory import UserDirectory
from chat_api.application.ports.repositories import Repositories, UnitOfWork
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.domain.audit import AuditAction, AuditEvent
from chat_api.domain.conversation import Conversation, ConversationType, ViewerContext
from chat_api.domain.link_preview import AttachedLinkPreview
from chat_api.domain.markdown import first_link
from chat_api.domain.member import MemberStatus
from chat_api.domain.mention import MentionInput
from chat_api.domain.message import (
    DeleteRefusal,
    DeletionReason,
    EditRefusal,
    Message,
    author_delete_refusal,
    edit_refusal,
    moderation_delete_refusal,
    validate_body,
)
from chat_api.domain.message_search import search_document
from chat_api.domain.participation import Participation
from chat_api.domain.permissions import (
    CHANNELS_MANAGE,
    GENERAL_CHANNEL_PUBLISH,
    MESSAGES_MODERATE,
    RESTRICTED_PROFILES_CONTACT,
    Principal,
)
from chat_api.settings import DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS

# `resource_type` dos eventos de auditoria da mensagem (modelo de dados, "Auditoria").
MESSAGE_RESOURCE = "chatMessage"


class _KeepLinkPreview(Enum):
    KEEP = "keep"


# `linkPreviewId` ausente na edicao (SPEC-032, N12): diferente de `null`, que tira a previa.
KEEP_LINK_PREVIEW: Final = _KeepLinkPreview.KEEP
LinkPreviewChoice = str | None | _KeepLinkPreview


@dataclass(frozen=True, slots=True)
class _ChangeFacts:
    """O que a regra de quem escreve precisa, lido antes da transacao da mudanca."""

    conversation: Conversation
    participation: Participation
    sender_active: bool
    # Periodo vigente do colega na 1 pra 1, com a autorizacao de continuacao (SPEC-023).
    counterpart: Participation | None


class MessageChangeService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        users: UserDirectory,
        profiles: ProfileResolver,
        audit_trail: AuditTrail,
        edit_window_seconds: int = DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._profiles = profiles
        self._audit = audit_trail
        self._edit_window_seconds = edit_window_seconds
        # A mesma regra de `viewer.canPublish` do envio, com a consulta sem cache.
        self._sending = MessageService(
            unit_of_work, users, profiles, edit_window_seconds=edit_window_seconds
        )

    def edit_message(
        self,
        principal: Principal,
        conversation_id: str,
        message_id: str,
        body: str,
        *,
        access_token: str | None,
        correlation_id: str | None,
        link_preview_id: LinkPreviewChoice = KEEP_LINK_PREVIEW,
        mentions: Sequence[MentionInput] = (),
    ) -> MessageView:
        user_id = _user_id(principal)
        # Vazio, so espacos, longo demais ou com controle: HTTP 400 em `body`.
        validate_body(body)

        facts = self._change_facts(user_id, conversation_id)
        publish_refusal = self._sending.publish_refusal(
            principal,
            facts.conversation,
            facts.participation,
            sender_active=facts.sender_active,
            counterpart=facts.counterpart,
            correlation_id=correlation_id,
        )
        author = self._profile(user_id, access_token, correlation_id)

        with self._unit_of_work() as repos:
            # Primeira instrucao da transacao, antes da trava (R3).
            requested_at = repos.messages.database_now()
            participation = repos.conversations.get_current_participation(
                conversation_id, user_id
            )
            if participation is None:
                raise ConversationNotFoundError
            message = repos.messages.lock_for_change(
                conversation_id, message_id, since=participation.joined_at
            )
            if message is None:
                raise MessageNotFoundError
            _raise_edit_refusal(
                edit_refusal(
                    message,
                    editor_user_id=user_id,
                    now=requested_at,
                    edit_window_seconds=self._edit_window_seconds,
                    publish_refusal=publish_refusal,
                )
            )
            current_preview = repos.link_previews.for_messages([message.id]).get(
                message.id
            )
            if message.body == body:
                # Repeticao sem mudanca (N8): nada gravado, nem aviso, nem auditoria; a
                # previa e as mencoes (SPEC-030) ficam como estao, sem olhar
                # `linkPreviewId` nem `mentions`.
                view = self._view(message, author, current_preview)
                return self._with_reply(view, access_token, correlation_id)

            # SPEC-030 (T036, R3): as mencoes do texto novo, com a regra do envio; quem
            # edita ja passou pela regra de quem escreve (`publish_refusal`). Ausentes, as
            # mencoes saem. A edicao nao gera aviso a ninguem (N3).
            mention_facts = self._sending.check_mentions(
                repos,
                facts.conversation,
                user_id,
                body,
                mentions,
                author_can_publish=True,
            )
            edited = self._save_edit(
                repos,
                message,
                body,
                editor_user_id=user_id,
                mentions=mention_facts.stored,
            )
            link_preview = self._apply_link_preview(
                repos,
                edited,
                current_preview,
                link_preview_id,
                author_user_id=user_id,
            )
            self._notify_updated(repos, edited, correlation_id)

        self._audit_edit(edited, user_id, correlation_id)
        return self._with_reply(
            self._view(edited, author, link_preview), access_token, correlation_id
        )

    def _with_reply(
        self, view: MessageView, access_token: str | None, correlation_id: str | None
    ) -> MessageView:
        # SPEC-030 (T051): a resposta da edicao leva a citacao e a thread, como a lista.
        return with_reply_fields(
            self._unit_of_work,
            self._profiles,
            view,
            view.message.author_user_id,
            access_token=access_token,
            correlation_id=correlation_id,
        )

    # --- Passos nomeados da edicao -------------------------------------------------------

    def _save_edit(
        self,
        repos: Repositories,
        message: Message,
        body: str,
        *,
        editor_user_id: str,
        mentions: tuple[dict[str, object], ...] | None = None,
    ) -> Message:
        """Guarda o texto substituido como versao e grava o novo com `edited_at`.

        A hora da edicao e lida depois da trava: duas edicoes simultaneas ficam com
        `edited_at` e `replaced_at` na ordem em que foram gravadas.
        """

        edited_at = repos.messages.database_now()
        assert (
            message.body is not None
        )  # `kind: text`, o unico editavel, sempre tem texto
        repos.message_versions.append(
            message.id,
            message.body,
            replaced_at=edited_at,
            edited_by_user_id=editor_user_id,
        )
        # SPEC-033 (T009): o texto buscavel do novo texto, na mesma transacao.
        repos.messages.save_edit(
            message.id,
            body,
            edited_at,
            mentions=mentions,
            search_text=search_document(body),
        )
        return replace(message, body=body, edited_at=edited_at, mentions=mentions)

    def _apply_link_preview(
        self,
        repos: Repositories,
        message: Message,
        current: AttachedLinkPreview | None,
        link_preview_id: LinkPreviewChoice,
        *,
        author_user_id: str,
    ) -> AttachedLinkPreview | None:
        """A previa da mensagem editada (SPEC-032, N12; pesquisa da SPEC-032, R10).

        Devolve a previa que fica ligada, ou nenhuma. A que sai deixa a mensagem e vence
        na hora (`detach_from_message`), para a rotina apaga-la (N13). O servidor nunca
        busca a previa aqui.
        """

        # `kind: text`, o unico editavel, sempre tem texto; `edited_at` acabou de ser gravado.
        assert message.body is not None and message.edited_at is not None
        now = message.edited_at
        new_first_link = first_link(message.body)
        keeps_current = current is not None and current.url == new_first_link
        if link_preview_id is KEEP_LINK_PREVIEW or (
            current is not None and link_preview_id == current.id
        ):
            # Ausente, ou o `id` da previa que a mensagem ja tem: fica se o primeiro
            # link e o mesmo.
            if keeps_current:
                return current
            if current is not None:
                repos.link_previews.detach_from_message(message.id, now=now)
            return None
        if current is not None:
            repos.link_previews.detach_from_message(message.id, now=now)
        if link_preview_id is None:
            # `null`: o autor tirou a previa.
            return None
        # Um `id` novo: as conferencias do envio (R9); falhando, sem previa e sem erro.
        return repos.link_previews.attach_to_message(
            link_preview_id=link_preview_id,
            message_id=message.id,
            author_user_id=author_user_id,
            message_first_link=new_first_link,
            now=now,
        )

    def _notify_updated(
        self, repos: Repositories, message: Message, correlation_id: str | None
    ) -> None:
        """Aviso `messageUpdated` na transacao: sai so depois do commit (R6)."""

        repos.notifier.notify_message_updated(
            message.conversation_id, message.id, correlation_id
        )

    def _audit_edit(
        self, message: Message, editor_user_id: str, correlation_id: str | None
    ) -> None:
        """`ChatMessageEdited`, depois do commit, so com o fato (ADR-059, item 7)."""

        self._audit.record(
            AuditEvent(
                event_id=str(uuid4()),
                action=AuditAction.CHAT_MESSAGE_EDITED,
                resource_type=MESSAGE_RESOURCE,
                resource_id=message.id,
                user_id=editor_user_id,
                correlation_id=correlation_id,
                metadata={"conversationId": message.conversation_id},
            )
        )

    def delete_message(
        self,
        principal: Principal,
        conversation_id: str,
        message_id: str,
        *,
        access_token: str | None,
        correlation_id: str | None,
    ) -> MessageView:
        user_id = _user_id(principal)

        with self._unit_of_work() as repos:
            # Primeira instrucao da transacao, antes da trava (R3).
            requested_at = repos.messages.database_now()
            participation = repos.conversations.get_current_participation(
                conversation_id, user_id
            )
            if participation is None:
                raise ConversationNotFoundError
            message = repos.messages.lock_for_change(
                conversation_id, message_id, since=participation.joined_at
            )
            if message is None:
                raise MessageNotFoundError
            deleted: Message | None = None
            if not message.is_deleted:
                if message.author_user_id == user_id:
                    # A propria mensagem: a regra do autor, com prazo, mesmo para quem
                    # modera (N4; ADR-063, item 3).
                    _raise_delete_refusal(
                        author_delete_refusal(
                            message,
                            deleter_user_id=user_id,
                            now=requested_at,
                            edit_window_seconds=self._edit_window_seconds,
                        )
                    )
                    reason = DeletionReason.AUTHOR
                else:
                    # Mensagem de outra pessoa: a moderacao, a qualquer tempo (T069).
                    _raise_delete_refusal(
                        self._moderation_refusal(
                            repos, principal, conversation_id, participation
                        )
                    )
                    reason = DeletionReason.MODERATION
                deleted = self._save_deletion(
                    repos, message, deleted_by_user_id=user_id, reason=reason
                )
                self._remove_saved_entries(repos, deleted, correlation_id)
                self._notify_updated(repos, deleted, correlation_id)
            # Ja excluida: a repeticao responde com o aviso como esta (D-031-1).

        if deleted is not None:
            self._audit_deletion(deleted, user_id, correlation_id)
        current = deleted or message
        # Fora da transacao: a consulta do perfil nao segura a trava da mensagem.
        author = self._profile(current.author_user_id, access_token, correlation_id)
        return MessageView(
            current,
            author,
            current.author_user_id == user_id,
            self._edit_window_seconds,
        )

    # --- Passos nomeados da exclusao -----------------------------------------------------

    def _moderation_refusal(
        self,
        repos: Repositories,
        principal: Principal,
        conversation_id: str,
        participation: Participation,
    ) -> DeleteRefusal | None:
        """A regra de `viewer.canModerateMessages` para quem remove (ADR-063, item 2).

        So o tipo da conversa, o papel vigente e as permissoes contam: a moderacao nao
        depende de `canPublish` nem da conversa so leitura.
        """

        conversation = repos.conversations.get(conversation_id)
        if conversation is None:
            raise ConversationNotFoundError
        context = ViewerContext(
            role=participation.role,
            participant_can_publish=participation.can_publish,
            has_general_channel_publish=principal.has_unrestricted(
                GENERAL_CHANNEL_PUBLISH
            ),
            has_channels_manage=principal.has_unrestricted(CHANNELS_MANAGE),
            has_messages_moderate=principal.has_unrestricted(MESSAGES_MODERATE),
        )
        return moderation_delete_refusal(conversation.shape, context)

    def _save_deletion(
        self,
        repos: Repositories,
        message: Message,
        *,
        deleted_by_user_id: str,
        reason: DeletionReason,
    ) -> Message:
        """Exclusao logica: marca quem, quando e por que, sem apagar `body` nem as versoes
        (ADR-059, item 5). A hora e lida depois da trava, pelo relogio do banco.

        As marcacoes da SPEC-034 saem em `_remove_saved_entries`, na mesma transacao.
        """

        deleted_at = repos.messages.database_now()
        repos.messages.save_deletion(
            message.id,
            deleted_at=deleted_at,
            deleted_by_user_id=deleted_by_user_id,
            reason=reason,
        )
        return replace(
            message,
            deleted_at=deleted_at,
            deleted_by_user_id=deleted_by_user_id,
            deletion_reason=reason,
        )

    def _remove_saved_entries(
        self, repos: Repositories, message: Message, correlation_id: str | None
    ) -> None:
        """SPEC-034 (T068; pesquisa da SPEC-034, R9): a excluida sai das fixadas, das
        favoritas e das categorias de todos, na transacao da exclusao. Se estava fixada e
        vigente, a vaga fica livre e os participantes recebem as fixadas novas
        (`pinnedMessages`, entregue depois do commit, como o `messageUpdated`)."""

        if repos.pinned_messages.delete(message.conversation_id, message.id):
            repos.notifier.notify_pinned_messages(
                message.conversation_id, correlation_id
            )
        repos.saved_messages.delete_marks_for_message(message.id)

    def _audit_deletion(
        self, message: Message, deleter_user_id: str, correlation_id: str | None
    ) -> None:
        """`ChatMessageDeleted` ou `ChatMessageRemovedByModeration`, depois do commit, so
        com o fato (ADR-059, item 7; pesquisa R7). A remocao leva `messageAuthorId`."""

        action = AuditAction.CHAT_MESSAGE_DELETED
        metadata = {"conversationId": message.conversation_id}
        if message.deletion_reason is DeletionReason.MODERATION:
            action = AuditAction.CHAT_MESSAGE_REMOVED_BY_MODERATION
            metadata["messageAuthorId"] = message.author_user_id
        self._audit.record(
            AuditEvent(
                event_id=str(uuid4()),
                action=action,
                resource_type=MESSAGE_RESOURCE,
                resource_id=message.id,
                user_id=deleter_user_id,
                correlation_id=correlation_id,
                metadata=metadata,
            )
        )

    # --- Apoio ----------------------------------------------------------------------------

    def _change_facts(self, user_id: str, conversation_id: str) -> _ChangeFacts:
        with self._unit_of_work() as repos:
            conversation = repos.conversations.get(conversation_id)
            participation = (
                repos.conversations.get_current_participation(conversation_id, user_id)
                if conversation is not None
                else None
            )
            if conversation is None or participation is None:
                raise ConversationNotFoundError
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
        return _ChangeFacts(
            conversation=conversation,
            participation=participation,
            sender_active=member is None or member.status is MemberStatus.ACTIVE,
            counterpart=counterpart,
        )

    def _profile(
        self, user_id: str, access_token: str | None, correlation_id: str | None
    ) -> ChatProfile:
        profiles = self._profiles.resolve(
            [user_id], access_token=access_token, correlation_id=correlation_id
        )
        return profile_or_unavailable(user_id, profiles)

    def _view(
        self,
        message: Message,
        author: ChatProfile,
        link_preview: AttachedLinkPreview | None,
    ) -> MessageView:
        # So o autor edita, entao a resposta e sempre a do autor.
        return MessageView(
            message, author, True, self._edit_window_seconds, link_preview=link_preview
        )


def _raise_edit_refusal(refusal: EditRefusal | None) -> None:
    if refusal is None:
        return
    if refusal is EditRefusal.MESSAGE_NOT_FOUND:
        raise MessageNotFoundError
    if refusal is EditRefusal.MISSING_PERMISSION:
        raise PermissionDeniedError(GENERAL_CHANNEL_PUBLISH)
    if refusal is EditRefusal.RESTRICTED_COUNTERPART:
        # A mesma recusa do envio (SPEC-023, R7).
        raise PermissionDeniedError(RESTRICTED_PROFILES_CONTACT)
    if refusal is EditRefusal.WINDOW_EXPIRED:
        raise MessageWindowExpiredError
    if refusal is EditRefusal.KIND_NOT_EDITABLE:
        # SPEC-030 (T062): figurinha e aviso de tarefa nao tem texto a editar. SPEC-029
        # (T054; A6): imagem, documento e audio tambem nao; a legenda da imagem nao e
        # editavel no MVP, e o anexo nunca e trocado (`EDITABLE_KINDS`).
        raise KindNotEditableError
    # Outra pessoa ou sem poder escrever.
    raise ConversationActionNotAllowedError


def _raise_delete_refusal(refusal: DeleteRefusal | None) -> None:
    if refusal is None:
        return
    if refusal is DeleteRefusal.WINDOW_EXPIRED:
        raise MessageWindowExpiredError
    if refusal is DeleteRefusal.MISSING_PERMISSION:
        raise PermissionDeniedError(MESSAGES_MODERATE)
    # Moderacao na conversa 1 pra 1 (ADR-063, item 6).
    raise ConversationActionNotAllowedError


def _user_id(principal: Principal) -> str:
    # `get_principal` ja recusa o token sem `sub` com 401.
    assert principal.user_id is not None
    return principal.user_id
