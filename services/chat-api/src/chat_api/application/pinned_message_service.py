"""Fixar e desafixar mensagens (`pinMessage`, `unpinMessage`) e as fixadas que cada pessoa
ve (SPEC-034, T027; pesquisa R2, R3 e R4).

Ordem das conferencias, como no `sendMessage` (ADR-019 e ADR-063, item 6): conversa de que
a pessoa participa hoje (404), permissao (403), regra da conversa (409), mensagem que ela
le (404) e, sob a trava da conversa, o limite de 3 (409, ou a troca da mais antiga que
quem fixa nao ve).

- A situacao do colega (1 pra 1) e a da propriedade vem do `ProfileResolver`, como no
  `viewer.canPinMessages` de `getConversation`.
- A gravacao trava a conversa (`lock_conversation`, a mesma do envio), confere de novo a
  participacao, apaga as fixadas vencidas, conta as vigentes, grava e envia o aviso
  `pinnedMessages` com `pg_notify`, tudo na mesma transacao: o aviso so sai depois do
  commit, e a recusa desfaz tudo, sem aviso.
- Fixar de novo a mesma mensagem troca o tempo, sem ocupar outra vaga (N2). Desafixar o
  que nao esta fixado, ou ja venceu, responde sem mudanca e sem aviso.
- Cada pessoa so ve as fixadas gravadas desde a entrada do periodo vigente dela
  (DEC-017 q3); o limite de 3 conta todas (N3). Com 3 vigentes, se quem fixa nao ve ao
  menos uma, a nova fixacao substitui a mais antiga (por `pinned_at`) das que ele nao ve,
  na mesma trava e no mesmo commit, com um aviso so; se ve as 3, 409 (decisao da Tech
  Lead de 2026-12-14; pesquisa R4).
- O log leva a acao e os identificadores, nunca o texto da mensagem (pesquisa R12).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
    MessageNotFoundError,
    PermissionDeniedError,
    PinnedMessagesLimitReachedError,
)
from chat_api.application.message_service import profile_or_unavailable
from chat_api.application.ports.repositories import (
    PinnedMessageRecord,
    Repositories,
    UnitOfWork,
)
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.domain.conversation import (
    ChannelKind,
    Conversation,
    ConversationShape,
    ConversationType,
    ViewerContext,
)
from chat_api.domain.participation import Participation
from chat_api.domain.permissions import (
    CHANNELS_MANAGE,
    GENERAL_CHANNEL_PUBLISH,
    Principal,
)
from chat_api.domain.saved_messages import (
    MAX_PINNED_MESSAGES,
    PinDuration,
    PinRefusal,
    pin_refusal,
)

ACTIVE = "active"
INACTIVE = "inactive"
ACTION_PIN = "pin"
ACTION_UNPIN = "unpin"
ACTION_REPLACE = "replace"


@dataclass(frozen=True, slots=True)
class PinnedMessageView:
    """`PinnedMessage` do contrato: a fixacao e o perfil do autor da mensagem."""

    record: PinnedMessageRecord
    author: ChatProfile


class PinnedMessagesLogPort(Protocol):
    """Log tecnico das fixacoes, sem o texto da mensagem."""

    def pinned_messages_changed(
        self,
        *,
        correlation_id: str | None,
        action: str,
        conversation_id: str,
        message_id: str,
        changed: bool,
    ) -> None: ...


def visible_pins(
    records: Sequence[PinnedMessageRecord], joined_at: datetime
) -> list[PinnedMessageRecord]:
    """As fixadas que a pessoa le: as mensagens gravadas desde a entrada dela (R4).

    A mesma regra de `readable_message` ate o merge da SPEC-026, que a troca pelas faixas
    de `seq` dos periodos.
    """

    return [record for record in records if record.message.created_at >= joined_at]


def pinned_messages_for(
    repos: Repositories, conversation_id: str, participation: Participation
) -> list[PinnedMessageRecord]:
    """Fixadas vigentes da conversa que a pessoa le, da fixada mais recentemente."""

    return visible_pins(repos.pinned_messages.list_current(conversation_id), participation.joined_at)


def pinned_message_views(
    records: Sequence[PinnedMessageRecord],
    profiles: ProfileResolver,
    *,
    access_token: str | None,
    correlation_id: str | None,
) -> tuple[PinnedMessageView, ...]:
    """Junta o perfil do autor de cada fixada, resolvido em lote pelo cache de perfis."""

    author_ids = list(dict.fromkeys(record.message.author_user_id for record in records))
    resolved = (
        profiles.resolve(author_ids, access_token=access_token, correlation_id=correlation_id)
        if author_ids
        else {}
    )
    return tuple(
        PinnedMessageView(
            record=record,
            author=profile_or_unavailable(record.message.author_user_id, resolved),
        )
        for record in records
    )


@dataclass(frozen=True, slots=True)
class _PinFacts:
    conversation: Conversation
    participation: Participation
    counterpart_id: str | None


class PinnedMessageService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        profiles: ProfileResolver,
        log: PinnedMessagesLogPort,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._profiles = profiles
        self._log = log

    def pin_message(
        self,
        principal: Principal,
        conversation_id: str,
        message_id: str,
        duration: PinDuration,
        *,
        access_token: str | None,
        correlation_id: str | None,
    ) -> tuple[PinnedMessageView, ...]:
        """Fixa, ou troca o tempo da ja fixada; devolve as fixadas como a pessoa as ve."""

        user_id = _user_id(principal)
        shape, context = self._authorize(principal, conversation_id, access_token, correlation_id)

        with self._unit_of_work() as repos:
            participation = self._lock_and_read(
                repos, conversation_id, message_id, user_id, shape, context
            )
            repos.pinned_messages.delete_expired(conversation_id)
            already_pinned = repos.pinned_messages.get_current(conversation_id, message_id)
            replaced_id = None
            if (
                already_pinned is None
                and repos.pinned_messages.count_current(conversation_id) >= MAX_PINNED_MESSAGES
            ):
                replaced_id = _oldest_hidden_pin(repos, conversation_id, participation)
                repos.pinned_messages.delete(conversation_id, replaced_id)
            repos.pinned_messages.save(conversation_id, message_id, user_id, duration)
            repos.notifier.notify_pinned_messages(conversation_id, correlation_id)
            records = pinned_messages_for(repos, conversation_id, participation)

        if replaced_id is not None:
            self._log.pinned_messages_changed(
                correlation_id=correlation_id,
                action=ACTION_REPLACE,
                conversation_id=conversation_id,
                message_id=replaced_id,
                changed=True,
            )
        self._log.pinned_messages_changed(
            correlation_id=correlation_id,
            action=ACTION_PIN,
            conversation_id=conversation_id,
            message_id=message_id,
            changed=True,
        )
        return pinned_message_views(
            records, self._profiles, access_token=access_token, correlation_id=correlation_id
        )

    def unpin_message(
        self,
        principal: Principal,
        conversation_id: str,
        message_id: str,
        *,
        access_token: str | None,
        correlation_id: str | None,
    ) -> None:
        """Desafixa; sem fixacao vigente, nada muda e nenhum aviso sai."""

        user_id = _user_id(principal)
        shape, context = self._authorize(principal, conversation_id, access_token, correlation_id)

        with self._unit_of_work() as repos:
            self._lock_and_read(repos, conversation_id, message_id, user_id, shape, context)
            changed = repos.pinned_messages.delete(conversation_id, message_id)
            if changed:
                repos.notifier.notify_pinned_messages(conversation_id, correlation_id)

        self._log.pinned_messages_changed(
            correlation_id=correlation_id,
            action=ACTION_UNPIN,
            conversation_id=conversation_id,
            message_id=message_id,
            changed=changed,
        )

    def _authorize(
        self,
        principal: Principal,
        conversation_id: str,
        access_token: str | None,
        correlation_id: str | None,
    ) -> tuple[ConversationShape, ViewerContext]:
        """404 a quem nao participa hoje; 403 ou 409 pela regra de `canPinMessages`."""

        facts = self._facts(_user_id(principal), conversation_id)
        context = self._viewer_context(principal, facts, access_token, correlation_id)
        _raise_refusal(facts.conversation.shape, context)
        return facts.conversation.shape, context

    def _facts(self, user_id: str, conversation_id: str) -> _PinFacts:
        with self._unit_of_work() as repos:
            conversation = repos.conversations.get(conversation_id)
            participation = (
                repos.conversations.get_current_participation(conversation_id, user_id)
                if conversation is not None
                else None
            )
            if conversation is None or participation is None:
                raise ConversationNotFoundError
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
        return _PinFacts(conversation, participation, counterpart_id)

    def _viewer_context(
        self,
        principal: Principal,
        facts: _PinFacts,
        access_token: str | None,
        correlation_id: str | None,
    ) -> ViewerContext:
        shape = facts.conversation.shape
        counterpart_inactive = False
        if shape.type is ConversationType.DIRECT:
            # Sem o colega vigente ou sem cadastro, a conversa fica so leitura, como no
            # `readOnly` de `getConversation`.
            if facts.counterpart_id is None:
                counterpart_inactive = True
            else:
                resolved = self._profiles.resolve(
                    [facts.counterpart_id],
                    access_token=access_token,
                    correlation_id=correlation_id,
                )
                colleague = profile_or_unavailable(facts.counterpart_id, resolved)
                counterpart_inactive = colleague.status != ACTIVE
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

    @staticmethod
    def _lock_and_read(
        repos: Repositories,
        conversation_id: str,
        message_id: str,
        user_id: str,
        shape: ConversationShape,
        context: ViewerContext,
    ) -> Participation:
        """Trava a conversa, confere de novo a participacao, o papel e a mensagem que a
        pessoa le.

        A trava serializa as fixacoes da conversa: duas ao mesmo tempo nao passam da
        terceira (pesquisa R3). O papel e lido de novo sob a trava, porque o dono pode
        ter passado o grupo a outro entre a conferencia e a gravacao.
        """

        repos.conversations.lock_conversation(conversation_id)
        participation = repos.conversations.get_current_participation(conversation_id, user_id)
        if participation is None:
            raise ConversationNotFoundError
        _raise_refusal(
            shape,
            dataclasses.replace(
                context,
                role=participation.role,
                participant_can_publish=participation.can_publish,
            ),
        )
        if repos.message_reader.readable_message(conversation_id, message_id, user_id) is None:
            raise MessageNotFoundError
        return participation


def _oldest_hidden_pin(
    repos: Repositories, conversation_id: str, participation: Participation
) -> str:
    """A fixada que a nova substitui, com 3 vigentes: a mais antiga (por `pinned_at`)
    entre as que quem fixa nao ve. Se ele ve todas, 409: pode desafixar uma.

    So o id sai daqui; nada da mensagem que a pessoa nao le vai para a resposta.
    """

    current = repos.pinned_messages.list_current(conversation_id)
    seen = {record.message.id for record in visible_pins(current, participation.joined_at)}
    hidden = [record for record in current if record.message.id not in seen]
    if not hidden:
        raise PinnedMessagesLimitReachedError
    return min(hidden, key=lambda record: record.pinned_at).message.id


def _raise_refusal(shape: ConversationShape, context: ViewerContext) -> None:
    refusal = pin_refusal(shape, context)
    if refusal is PinRefusal.MISSING_PERMISSION:
        raise PermissionDeniedError(CHANNELS_MANAGE)
    if refusal is PinRefusal.NOT_ALLOWED:
        raise ConversationActionNotAllowedError


def _user_id(principal: Principal) -> str:
    # `get_principal` ja recusa o token sem `sub` com 401.
    assert principal.user_id is not None
    return principal.user_id
