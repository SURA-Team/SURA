"""Grupos e canais manuais: criacao, adicao, remocao e saida (historia 3; pesquisa R7 e R9).

- Qualquer colaborador ativo cria grupo e fica como dono (DEC-003 q4).
- So o dono adiciona e remove. No canal manual, quem tem `chat.channels.manage` tambem
  gerencia (historia 4).
- Qualquer participante sai; o dono indica o novo dono enquanto houver outros
  participantes (FR-010b). O grupo nunca fica sem dono.
- Os colegas sao conferidos agora no Servico de Usuarios: so entram os ativos, e nada e
  gravado se algum for recusado. Dentro da transacao, sob a trava de cada colega, quem a
  inativacao ja tirou do Chat (`chat_members`) tambem e recusado (FR-011).
- Ordem das conferencias (R9 e ADR-019): conversa visivel (404), permissao (403), regra
  da conversa (409).
- Perfil restrito (SPEC-023, R9; DEC-015 q4; canal manual, DEC-121 e ADR-064): criar grupo
  ou canal manual com uma pessoa de `chat.restrictedProfile.apply`, ou adiciona-la, sem
  `chat.restrictedProfiles.contact`, responde 403 e nada e gravado. Vale tambem para quem
  gerencia o canal por `chat.channels.manage`. A permissao do colega vem da mesma consulta
  sem cache da situacao. Quem ja participa do canal continua.
- Cada mudanca grava o historico na mesma transacao (ADR-029) e emite o evento de
  "Alteracoes de cadastro" no log estruturado (ADR-008; R11), sem dado pessoal.
- Uma trava por conversa serializa as mudancas simultaneas de participacao. As travas
  dos colaboradores vem antes da trava da conversa, como na inativacao
  (`member_sync_service.py`).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime, timedelta
from uuid import uuid4

from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
    ConversationOwnerSuccessorRequiredError,
    ConversationUserUnavailableError,
    InvalidFieldError,
    PermissionDeniedError,
)
from chat_api.application.member_sync_service import promote_owner, utc_now
from chat_api.application.ports.audit_trail import AuditTrail
from chat_api.application.ports.directory import UserDirectory
from chat_api.application.ports.repositories import Repositories, UnitOfWork
from chat_api.domain.audit import AuditAction, AuditEvent
from chat_api.domain.conversation import (
    ChannelKind,
    Conversation,
    ConversationShape,
    ConversationType,
    ParticipantRole,
    normalize_name,
)
from chat_api.domain.history import HistoryAction, HistoryEntry, HistoryReason
from chat_api.domain.member import MemberStatus
from chat_api.domain.participation import (
    InvalidSuccessorError,
    LeftReason,
    Participation,
    SuccessorRequiredError,
    open_period,
    successor_on_leave,
)
from chat_api.domain.permissions import (
    CHANNELS_CREATE,
    CHANNELS_MANAGE,
    RESTRICTED_PROFILES_CONTACT,
    Principal,
)
from chat_api.domain.restricted_profile import (
    ChatPermissionFlags,
    blocks_new_contact,
    flags_of,
)

ACTIVE = "active"
CONVERSATION_RESOURCE = "conversation"
# Os `participantAdded` da criacao ficam 1 microssegundo depois do `conversationCreated`:
# com o mesmo instante, o desempate pelo id (aleatorio) poderia coloca-los antes da criacao.
INITIAL_ADDED_OFFSET = timedelta(microseconds=1)


class GroupAndChannelService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        users: UserDirectory,
        audit_trail: AuditTrail,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._users = users
        self._audit = audit_trail
        self._clock = clock

    # Criacao

    def create_group(
        self,
        principal: Principal,
        name: str,
        participant_ids: Sequence[str],
        correlation_id: str | None,
    ) -> str:
        """Cria o grupo com quem chamou como dono; devolve o identificador."""

        user_id = _user_id(principal)
        normalized = normalize_name(name)
        colleagues = [uid for uid in dict.fromkeys(participant_ids) if uid != user_id]
        if not colleagues:
            raise InvalidFieldError("participantIds")
        self._require_active(principal, user_id, colleagues, correlation_id)

        at = self._clock()
        with self._unit_of_work() as repos:
            _lock_members_and_require_active(repos, user_id, colleagues)
            conversation = repos.conversations.create(
                ConversationShape(ConversationType.GROUP, name=normalized),
                created_by=user_id,
                at=at,
            )
            repos.conversations.lock_conversation(conversation.id)
            repos.conversations.open_participation(
                conversation.id, open_period(user_id, at, role=ParticipantRole.OWNER)
            )
            for colleague in colleagues:
                repos.conversations.open_participation(conversation.id, open_period(colleague, at))
            _record_creation(repos, conversation.id, user_id, colleagues, at, correlation_id)
        self._record(AuditAction.CONVERSATION_CREATED, conversation.id, user_id, correlation_id,
                     participantsCount=len(colleagues) + 1)
        return conversation.id

    def create_channel(
        self,
        principal: Principal,
        name: str,
        participant_ids: Sequence[str],
        publisher_ids: Sequence[str],
        correlation_id: str | None,
    ) -> str:
        """Cria o canal manual (historia 4, DEC-003 q4); quem cria e o dono e publica.

        Exige `chat.channels.create` (403). `publisherIds` precisam estar em
        `participantIds` (400). As demais regras sao as do grupo.
        """

        user_id = _user_id(principal)
        if not principal.has_unrestricted(CHANNELS_CREATE):
            raise PermissionDeniedError(CHANNELS_CREATE)
        normalized = normalize_name(name)
        if not set(publisher_ids) <= set(participant_ids):
            raise InvalidFieldError("publisherIds")
        colleagues = [uid for uid in dict.fromkeys(participant_ids) if uid != user_id]
        if not colleagues:
            raise InvalidFieldError("participantIds")
        publishers = set(publisher_ids)
        self._require_active(principal, user_id, colleagues, correlation_id)

        at = self._clock()
        with self._unit_of_work() as repos:
            _lock_members_and_require_active(repos, user_id, colleagues)
            conversation = repos.conversations.create(
                ConversationShape(
                    ConversationType.CHANNEL, ChannelKind.MANUAL, name=normalized
                ),
                created_by=user_id,
                at=at,
            )
            repos.conversations.lock_conversation(conversation.id)
            repos.conversations.open_participation(
                conversation.id,
                open_period(user_id, at, role=ParticipantRole.OWNER, can_publish=True),
            )
            for colleague in colleagues:
                repos.conversations.open_participation(
                    conversation.id,
                    open_period(colleague, at, can_publish=colleague in publishers),
                )
            _record_creation(repos, conversation.id, user_id, colleagues, at, correlation_id)
        self._record(AuditAction.CONVERSATION_CREATED, conversation.id, user_id, correlation_id,
                     participantsCount=len(colleagues) + 1, channelKind="manual")
        return conversation.id

    def update_publisher(
        self,
        principal: Principal,
        conversation_id: str,
        target_id: str,
        can_publish: bool,
        correlation_id: str | None,
    ) -> None:
        """Libera ou retira a publicacao no canal manual; ja na situacao, sem mudanca."""

        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            conversation, participation = _visible(repos, conversation_id, user_id)
        if conversation.shape.channel_kind is not ChannelKind.MANUAL:
            raise ConversationActionNotAllowedError
        _check_manager(principal, conversation, participation)

        at = self._clock()
        with self._unit_of_work() as repos:
            repos.conversations.lock_conversation(conversation.id)
            self._require_manager_still(repos, principal, conversation)
            target = repos.conversations.get_current_participation(conversation.id, target_id)
            if target is None:
                raise ConversationUserUnavailableError([target_id])
            if target.role is ParticipantRole.OWNER:
                # O dono sempre publica.
                raise ConversationActionNotAllowedError
            if target.can_publish == can_publish:
                return
            repos.conversations.update_current_participation(
                conversation.id, target_id, can_publish=can_publish
            )
            repos.history.append(
                conversation.id,
                HistoryEntry(
                    HistoryAction.PUBLISHER_GRANTED if can_publish else HistoryAction.PUBLISHER_REVOKED,
                    at,
                    actor_user_id=user_id,
                    subject_user_id=target_id,
                    correlation_id=correlation_id,
                ),
            )
        self._record(
            AuditAction.PUBLISHER_GRANTED if can_publish else AuditAction.PUBLISHER_REVOKED,
            conversation.id,
            user_id,
            correlation_id,
            subjectUserId=target_id,
        )

    # Participantes

    def add_participants(
        self,
        principal: Principal,
        conversation_id: str,
        user_ids: Sequence[str],
        can_publish: bool | None,
        correlation_id: str | None,
    ) -> None:
        """Adiciona colegas ativos; quem ja participa e ignorado (R9)."""

        user_id = _user_id(principal)
        conversation = self._authorize_manage(principal, conversation_id)
        if can_publish is not None and conversation.shape.channel_kind is not ChannelKind.MANUAL:
            # No grupo todos escrevem: o campo nao vale (contrato, AddParticipantsInput).
            raise InvalidFieldError("canPublish")

        requested = list(dict.fromkeys(user_ids))
        with self._unit_of_work() as repos:
            current = {p.user_id for p in repos.conversations.list_current_participations(conversation.id)}
        new_ids = [uid for uid in requested if uid not in current]
        if not new_ids:
            return
        self._require_active(principal, None, new_ids, correlation_id)

        at = self._clock()
        added: list[str] = []
        with self._unit_of_work() as repos:
            _lock_members_and_require_active(repos, None, new_ids)
            repos.conversations.lock_conversation(conversation.id)
            self._require_manager_still(repos, principal, conversation)
            for new_id in new_ids:
                if repos.conversations.open_participation(
                    conversation.id, open_period(new_id, at, can_publish=bool(can_publish))
                ):
                    added.append(new_id)
                    repos.history.append(
                        conversation.id,
                        HistoryEntry(
                            HistoryAction.PARTICIPANT_ADDED,
                            at,
                            actor_user_id=user_id,
                            subject_user_id=new_id,
                            correlation_id=correlation_id,
                        ),
                    )
        for new_id in added:
            self._record(AuditAction.PARTICIPANT_ADDED, conversation.id, user_id, correlation_id,
                         subjectUserId=new_id)

    def remove_participant(
        self,
        principal: Principal,
        conversation_id: str,
        target_id: str,
        correlation_id: str | None,
    ) -> None:
        """Remove o participante; remover quem nao participa responde sem mudanca."""

        user_id = _user_id(principal)
        conversation = self._authorize_manage(principal, conversation_id)
        if target_id == user_id:
            # Quem quer sair usa `leaveConversation`.
            raise ConversationActionNotAllowedError

        at = self._clock()
        with self._unit_of_work() as repos:
            repos.conversations.lock_conversation(conversation.id)
            self._require_manager_still(repos, principal, conversation)
            target = repos.conversations.get_current_participation(conversation.id, target_id)
            if target is None:
                return
            if target.role is ParticipantRole.OWNER:
                raise ConversationActionNotAllowedError
            repos.conversations.close_participation(
                conversation.id, target_id, at, LeftReason.REMOVED, removed_by=user_id
            )
            repos.history.append(
                conversation.id,
                HistoryEntry(
                    HistoryAction.PARTICIPANT_REMOVED,
                    at,
                    actor_user_id=user_id,
                    subject_user_id=target_id,
                    correlation_id=correlation_id,
                ),
            )
        self._record(AuditAction.PARTICIPANT_REMOVED, conversation.id, user_id, correlation_id,
                     subjectUserId=target_id)

    def leave(
        self,
        principal: Principal,
        conversation_id: str,
        new_owner_id: str | None,
        correlation_id: str | None,
    ) -> None:
        """Sai do grupo ou do canal manual; o dono indica o sucessor (FR-010b)."""

        user_id = _user_id(principal)
        at = self._clock()
        with self._unit_of_work() as repos:
            conversation, participation = _visible(repos, conversation_id, user_id)
            if not conversation.shape.is_managed:
                raise ConversationActionNotAllowedError
            repos.conversations.lock_conversation(conversation.id)
            participation = repos.conversations.get_current_participation(
                conversation.id, user_id
            )
            if participation is None:
                raise ConversationNotFoundError

            successor: str | None = None
            if participation.role is ParticipantRole.OWNER:
                current = repos.conversations.list_current_participations(conversation.id)
                try:
                    successor = successor_on_leave(user_id, current, new_owner_id)
                except (SuccessorRequiredError, InvalidSuccessorError):
                    raise ConversationOwnerSuccessorRequiredError from None

            repos.conversations.close_participation(conversation.id, user_id, at, LeftReason.LEFT)
            repos.history.append(
                conversation.id,
                HistoryEntry(
                    HistoryAction.PARTICIPANT_LEFT,
                    at,
                    actor_user_id=user_id,
                    subject_user_id=user_id,
                    correlation_id=correlation_id,
                ),
            )
            if successor is not None:
                promote_owner(repos.conversations, conversation, successor)
                repos.history.append(
                    conversation.id,
                    HistoryEntry(
                        HistoryAction.OWNER_CHANGED,
                        at,
                        actor_user_id=user_id,
                        subject_user_id=successor,
                        reason=HistoryReason.OWNER_LEFT,
                        correlation_id=correlation_id,
                    ),
                )

        self._record(AuditAction.PARTICIPANT_LEFT, conversation.id, user_id, correlation_id)
        if successor is not None:
            self._record(AuditAction.OWNER_CHANGED, conversation.id, user_id, correlation_id,
                         subjectUserId=successor)

    # Conferencias

    def _authorize_manage(self, principal: Principal, conversation_id: str) -> Conversation:
        """Conversa visivel (404), permissao no canal manual (403), regra (409)."""

        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            conversation, participation = _visible(repos, conversation_id, user_id)
        _check_manager(principal, conversation, participation)
        return conversation

    def _require_manager_still(
        self, repos: Repositories, principal: Principal, conversation: Conversation
    ) -> None:
        """Repete a conferencia dentro da transacao travada (o dono pode ter mudado)."""

        participation = repos.conversations.get_current_participation(
            conversation.id, _user_id(principal)
        )
        if participation is None:
            raise ConversationNotFoundError
        _check_manager(principal, conversation, participation)

    def _require_active(
        self,
        principal: Principal,
        user_id: str | None,
        colleagues: Sequence[str],
        correlation_id: str | None,
    ) -> None:
        """Confere os colegas no Servico de Usuarios, sem cache.

        Recusa com 403 a pessoa restrita quando quem age (`principal`) nao tem
        `chat.restrictedProfiles.contact` (SPEC-023, FR-009; ADR-064). `user_id` e quem
        cria, conferido junto; na adicao, `None`.
        """

        ids = ([user_id] if user_id else []) + list(colleagues)
        entries = {entry.id: entry for entry in self._users.lookup(ids, correlation_id)}
        if user_id is not None:
            me = entries.get(user_id)
            if me is None or me.status != ACTIVE:
                raise ConversationActionNotAllowedError
        actor = flags_of(principal)
        if any(
            blocks_new_contact(actor, ChatPermissionFlags.from_codes(entry.chat_permissions))
            for uid, entry in entries.items()
            if uid in colleagues
        ):
            raise PermissionDeniedError(RESTRICTED_PROFILES_CONTACT)
        unavailable = [
            uid for uid in colleagues if uid not in entries or entries[uid].status != ACTIVE
        ]
        if unavailable:
            raise ConversationUserUnavailableError(unavailable)

    def _record(
        self,
        action: AuditAction,
        conversation_id: str,
        actor_id: str,
        correlation_id: str | None,
        **metadata: object,
    ) -> None:
        self._audit.record(
            AuditEvent(
                event_id=str(uuid4()),
                action=action,
                resource_type=CONVERSATION_RESOURCE,
                resource_id=conversation_id,
                user_id=actor_id,
                correlation_id=correlation_id,
                metadata=dict(metadata),
            )
        )


def _user_id(principal: Principal) -> str:
    assert principal.user_id is not None
    return principal.user_id


def _visible(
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


def _check_manager(
    principal: Principal, conversation: Conversation, participation: Participation
) -> None:
    """Grupo: so o dono (409). Canal manual: dono ou `chat.channels.manage` (403)."""

    shape = conversation.shape
    if not shape.is_managed:
        raise ConversationActionNotAllowedError
    if participation.role is ParticipantRole.OWNER:
        return
    if shape.channel_kind is ChannelKind.MANUAL:
        if principal.has_unrestricted(CHANNELS_MANAGE):
            return
        raise PermissionDeniedError(CHANNELS_MANAGE)
    raise ConversationActionNotAllowedError


def _lock_members_and_require_active(
    repos: Repositories, user_id: str | None, colleagues: Sequence[str]
) -> None:
    """Repete, dentro da transacao, a conferencia de quem esta ativo (FR-011).

    A consulta ao Servico de Usuarios (`_require_active`) acontece antes da transacao. Se
    a inativacao de alguem chegar ao Chat nesse intervalo, so `chat_members` sabe dela, e
    a reconciliacao nao a repete, porque so revisa quem esta ativo ali. A trava de cada
    colaborador, a mesma de `syncChatMember`, segura a inativacao ate o fim desta
    transacao; quem ja esta `inactive` e recusado, como na consulta. As travas seguem a
    ordem dos identificadores e vem antes da trava da conversa, como na inativacao.
    """

    ids = ([user_id] if user_id is not None else []) + list(colleagues)
    for uid in sorted(set(ids)):
        repos.members.lock(uid)
    if user_id is not None and _is_inactive(repos, user_id):
        raise ConversationActionNotAllowedError
    unavailable = [uid for uid in colleagues if _is_inactive(repos, uid)]
    if unavailable:
        raise ConversationUserUnavailableError(unavailable)


def _is_inactive(repos: Repositories, user_id: str) -> bool:
    stored = repos.members.get(user_id)
    return stored is not None and stored.status is MemberStatus.INACTIVE


def _record_creation(
    repos: Repositories,
    conversation_id: str,
    owner_id: str,
    colleagues: Sequence[str],
    at: datetime,
    correlation_id: str | None,
) -> None:
    """Grava a criacao e um `participantAdded` por participante inicial (DEC-027 q6).

    Os adicionados ficam todos no mesmo instante, logo depois da criacao, para o app
    junta-los num aviso so ("Voce adicionou Ana, Bruno e Carla", CHAT 22.10).
    """

    repos.history.append(
        conversation_id,
        HistoryEntry(
            HistoryAction.CONVERSATION_CREATED,
            at,
            actor_user_id=owner_id,
            correlation_id=correlation_id,
        ),
    )
    added_at = at + INITIAL_ADDED_OFFSET
    for colleague in colleagues:
        repos.history.append(
            conversation_id,
            HistoryEntry(
                HistoryAction.PARTICIPANT_ADDED,
                added_at,
                actor_user_id=owner_id,
                subject_user_id=colleague,
                correlation_id=correlation_id,
            ),
        )
