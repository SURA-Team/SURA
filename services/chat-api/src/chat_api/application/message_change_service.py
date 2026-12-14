"""Edicao e exclusao da mensagem (SPEC-031; `editMessage` e, pela T055, `deleteMessage`).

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
- o aviso `messageUpdated` vai por `pg_notify` na transacao, e o PostgreSQL so o entrega
  depois do commit; a auditoria e emitida depois do commit, sem o texto (ADR-059, item 7);
- nada aqui registra o texto em log (R8): o log da requisicao leva so a correlacao, a
  rota e o resultado.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from uuid import uuid4

from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
    MessageNotFoundError,
    MessageWindowExpiredError,
    PermissionDeniedError,
)
from chat_api.application.message_service import (
    MessageService,
    MessageView,
    profile_or_unavailable,
)
from chat_api.application.ports.audit_trail import AuditTrail
from chat_api.application.ports.directory import UserDirectory
from chat_api.application.ports.repositories import Repositories, UnitOfWork
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.domain.audit import AuditAction, AuditEvent
from chat_api.domain.conversation import Conversation, ConversationType
from chat_api.domain.member import MemberStatus
from chat_api.domain.message import EditRefusal, Message, edit_refusal, validate_body
from chat_api.domain.participation import Participation
from chat_api.domain.permissions import GENERAL_CHANNEL_PUBLISH, Principal
from chat_api.settings import DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS

# `resource_type` dos eventos de auditoria da mensagem (modelo de dados, "Auditoria").
MESSAGE_RESOURCE = "chatMessage"


@dataclass(frozen=True, slots=True)
class _ChangeFacts:
    """O que a regra de quem escreve precisa, lido antes da transacao da mudanca."""

    conversation: Conversation
    participation: Participation
    sender_active: bool
    counterpart_id: str | None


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
            counterpart_id=facts.counterpart_id,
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
            if message.body == body:
                # Repeticao sem mudanca (N8): nada gravado, nem aviso, nem auditoria.
                return self._view(message, author)

            edited = self._save_edit(repos, message, body, editor_user_id=user_id)
            # SPEC-032 (T075): a previa de link da edicao entra aqui, na transacao.
            self._notify_updated(repos, edited, correlation_id)

        self._audit_edit(edited, user_id, correlation_id)
        return self._view(edited, author)

    # --- Passos nomeados da edicao -------------------------------------------------------

    def _save_edit(
        self, repos: Repositories, message: Message, body: str, *, editor_user_id: str
    ) -> Message:
        """Guarda o texto substituido como versao e grava o novo com `edited_at`.

        A hora da edicao e lida depois da trava: duas edicoes simultaneas ficam com
        `edited_at` e `replaced_at` na ordem em que foram gravadas.
        """

        edited_at = repos.messages.database_now()
        assert message.body is not None  # `kind: text`, o unico editavel, sempre tem texto
        repos.message_versions.append(
            message.id,
            message.body,
            replaced_at=edited_at,
            edited_by_user_id=editor_user_id,
        )
        repos.messages.save_edit(message.id, body, edited_at)
        return replace(message, body=body, edited_at=edited_at)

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
            counterpart_id = None
            if conversation.shape.type is ConversationType.DIRECT:
                counterpart_id = next(
                    (
                        p.user_id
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
            counterpart_id=counterpart_id,
        )

    def _profile(
        self, user_id: str, access_token: str | None, correlation_id: str | None
    ) -> ChatProfile:
        profiles = self._profiles.resolve(
            [user_id], access_token=access_token, correlation_id=correlation_id
        )
        return profile_or_unavailable(user_id, profiles)

    def _view(self, message: Message, author: ChatProfile) -> MessageView:
        # So o autor edita, entao a resposta e sempre a do autor.
        return MessageView(message, author, True, self._edit_window_seconds)


def _raise_edit_refusal(refusal: EditRefusal | None) -> None:
    if refusal is None:
        return
    if refusal is EditRefusal.MESSAGE_NOT_FOUND:
        raise MessageNotFoundError
    if refusal is EditRefusal.MISSING_PERMISSION:
        raise PermissionDeniedError(GENERAL_CHANNEL_PUBLISH)
    if refusal is EditRefusal.WINDOW_EXPIRED:
        raise MessageWindowExpiredError
    # Outra pessoa, sem poder escrever ou `kind` nao editavel.
    raise ConversationActionNotAllowedError


def _user_id(principal: Principal) -> str:
    # `get_principal` ja recusa o token sem `sub` com 401.
    assert principal.user_id is not None
    return principal.user_id

