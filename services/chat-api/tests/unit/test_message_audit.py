"""Auditoria da edicao e da exclusao (SPEC-031, T030 e T053; cenarios 1.5 e 2.4, FR-005,
SC-002; ADR-059, item 7).

`ChatMessageDeleted` leva quem excluiu, a mensagem, `conversationId` e a hora, sem o
texto; a repeticao da exclusao (D-031-1) e a recusa nao geram evento. Os mesmos dubles
conferem, no caso de uso, as decisoes N3 e N4 do plano (T048).

`ChatMessageEdited` leva quem editou, a mensagem, `conversationId` e a hora, na categoria
"Alteracoes de cadastro", e nunca o texto antigo nem o novo. O caso de uso roda com
dubles dos repositorios, sem banco: a auditoria sai depois da transacao, e a repeticao
com o mesmo texto e a recusa nao geram evento (R7).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from chat_moderation import (
    MESSAGES_MODERATE,
    REMOVED_BY_MODERATION_ACTION,
    requires_moderation,
    until_moderation,
)

from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    MessageWindowExpiredError,
    PermissionDeniedError,
)
from chat_api.application.message_change_service import (
    MESSAGE_RESOURCE,
    MessageChangeService,
)
from chat_api.application.profile_resolver import ChatProfile
from chat_api.domain.audit import AuditAction, AuditCategory
from chat_api.domain.conversation import (
    ChannelKind,
    Conversation,
    ConversationShape,
    ConversationType,
    ParticipantRole,
)
from chat_api.domain.message import DeletionReason, Message
from chat_api.domain.participation import open_period
from chat_api.domain.permissions import GrantedPermission, Principal
from chat_api.infrastructure.audit import InMemoryAuditTrail

AUTHOR = "u-1"
CONVERSATION = "c-1"
MESSAGE = "m-1"
OLD_BODY = "Texto antigo e sigiloso"
NEW_BODY = "Texto novo e sigiloso"
SENT_AT = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


class _Store:
    """Dubles dos repositorios de uma transacao, com o estado compartilhado."""

    def __init__(self, now: datetime) -> None:
        self.now = now
        self.message = Message(
            id=MESSAGE,
            conversation_id=CONVERSATION,
            seq=1,
            author_user_id=AUTHOR,
            client_message_id="cm-1",
            body=OLD_BODY,
            created_at=SENT_AT,
        )
        self.conversation = Conversation(
            id=CONVERSATION,
            shape=ConversationShape(type=ConversationType.GROUP, name="Turno"),
            created_by=AUTHOR,
            created_at=SENT_AT,
            last_activity_at=SENT_AT,
        )
        self.participation = open_period(AUTHOR, SENT_AT - timedelta(days=1))
        self.versions: list[dict[str, Any]] = []
        self.notices: list[tuple[str, str]] = []
        self.committed = 0
        self.deletions = 0
        self.audit = InMemoryAuditTrail()

    @contextmanager
    def unit_of_work(self) -> Iterator[Any]:
        yield SimpleNamespace(
            conversations=SimpleNamespace(
                get=lambda _id: self.conversation,
                get_current_participation=lambda _c, _u: self.participation,
                list_current_participations=lambda _c: [self.participation],
                # SPEC-030 (T051): a resposta da edicao le a citacao e a thread.
                list_user_participations=lambda _c, _u: [self.participation],
            ),
            members=SimpleNamespace(get=lambda _u: None),
            messages=SimpleNamespace(
                database_now=lambda: self.now,
                lock_for_change=lambda _c, _m, since: self.message,
                save_edit=self._save_edit,
                save_deletion=self._save_deletion,
                # SPEC-030: a mensagem deste teste nao cita nem abre thread.
                thread_summaries=lambda _c, _ids, _r: {},
            ),
            message_versions=SimpleNamespace(append=self._append_version),
            # SPEC-032: a mensagem deste teste nao tem previa de link.
            link_previews=SimpleNamespace(for_messages=lambda _ids: {}),
            # SPEC-034 (T068): a mensagem deste teste nao esta fixada nem marcada.
            pinned_messages=SimpleNamespace(delete=lambda _c, _m: False),
            saved_messages=SimpleNamespace(delete_marks_for_message=lambda _m: None),
            notifier=SimpleNamespace(
                notify_message_updated=lambda c, m, _corr: self.notices.append((c, m))
            ),
        )
        # Saiu sem erro: o commit. A auditoria precisa vir depois dele.
        self.committed += 1

    def _save_edit(
        self,
        _id: str,
        body: str,
        edited_at: datetime,
        mentions: object = None,
        *,
        search_text: str | None = None,
    ) -> None:
        self.message = replace(self.message, body=body, edited_at=edited_at)

    def _save_deletion(
        self,
        _id: str,
        *,
        deleted_at: datetime,
        deleted_by_user_id: str,
        reason: DeletionReason,
    ) -> None:
        self.deletions += 1
        self.message = replace(
            self.message,
            deleted_at=deleted_at,
            deleted_by_user_id=deleted_by_user_id,
            deletion_reason=reason,
        )

    def _append_version(self, message_id: str, body: str, **fields: Any) -> None:
        self.versions.append({"message_id": message_id, "body": body, **fields})


class _Profiles:
    def resolve(self, ids: list[str], **_: Any) -> dict[str, ChatProfile]:
        return {i: ChatProfile(id=i, name="Ana", status="active") for i in ids}

    def properties(self, ids: list[str], _correlation_id: Any) -> dict[str, Any]:
        return {}


def _service(store: _Store, transactions: int = 2) -> MessageChangeService:
    audit = store.audit
    original_record = audit.record

    def record(event: Any) -> None:
        # A auditoria e emitida so depois do commit da mudanca: a edicao le os fatos numa
        # transacao e grava na segunda; a exclusao usa uma so.
        assert store.committed >= transactions, "auditoria antes do commit"
        original_record(event)

    audit.record = record  # type: ignore[method-assign]
    return MessageChangeService(
        store.unit_of_work, SimpleNamespace(lookup=lambda *_: []), _Profiles(), audit
    )


def _edit(store: _Store, body: str = NEW_BODY) -> Any:
    return _service(store).edit_message(
        Principal(user_id=AUTHOR, permissions=()),
        CONVERSATION,
        MESSAGE,
        body,
        access_token="token",
        correlation_id="corr-1",
    )


def test_edicao_audita_so_o_fato_sem_o_texto() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=3))

    view = _edit(store)

    assert view.message.body == NEW_BODY
    [event] = store.audit.list_events()
    assert event.action is AuditAction.CHAT_MESSAGE_EDITED
    assert event.action.value == "ChatMessageEdited"
    assert event.category is AuditCategory.REGISTRATION_CHANGES
    assert (event.user_id, event.resource_type, event.resource_id) == (
        AUTHOR,
        MESSAGE_RESOURCE,
        MESSAGE,
    )
    assert event.metadata == {"conversationId": CONVERSATION}
    assert event.correlation_id == "corr-1"
    assert isinstance(event.created_at, datetime)
    # Nenhum campo do evento leva o texto, nem o antigo nem o novo.
    dumped = repr(asdict(event))
    for secret in (OLD_BODY, NEW_BODY, "sigiloso"):
        assert secret not in dumped
    # A versao guarda o texto substituido, e o aviso sai na transacao.
    assert [v["body"] for v in store.versions] == [OLD_BODY]
    assert store.notices == [(CONVERSATION, MESSAGE)]


def test_repeticao_com_o_mesmo_texto_nao_audita_nem_grava_versao() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=3))

    view = _edit(store, OLD_BODY)

    assert view.message.edited_at is None
    assert store.audit.list_events() == []
    assert store.versions == []
    assert store.notices == []


def test_edicao_recusada_nao_audita() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=16))

    with pytest.raises(MessageWindowExpiredError):
        _edit(store)

    assert store.audit.list_events() == []
    assert store.versions == []
    assert store.message.body == OLD_BODY


# --- Exclusao pelo autor (T053; T048 no caso de uso) -------------------------------------


def _delete(store: _Store, user_id: str = AUTHOR, *permissions: str) -> Any:
    return _service(store, transactions=1).delete_message(
        Principal(user_id=user_id, permissions=permissions),
        CONVERSATION,
        MESSAGE,
        access_token="token",
        correlation_id="corr-1",
    )


def test_cenario_2_4_exclusao_audita_so_o_fato_sem_o_texto() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=3))

    view = _delete(store)

    assert view.message.deleted_at == store.now
    assert view.message.deletion_reason is DeletionReason.AUTHOR
    [event] = store.audit.list_events()
    assert event.action is AuditAction.CHAT_MESSAGE_DELETED
    assert event.action.value == "ChatMessageDeleted"
    assert event.category is AuditCategory.REGISTRATION_CHANGES
    assert (event.user_id, event.resource_type, event.resource_id) == (
        AUTHOR,
        MESSAGE_RESOURCE,
        MESSAGE,
    )
    assert event.metadata == {"conversationId": CONVERSATION}
    assert event.correlation_id == "corr-1"
    assert isinstance(event.created_at, datetime)
    dumped = repr(asdict(event))
    for secret in (OLD_BODY, "sigiloso"):
        assert secret not in dumped
    # Exclusao logica: o texto continua guardado (ADR-059, item 5), sem versao nova.
    assert store.message.body == OLD_BODY
    assert store.versions == []
    assert store.notices == [(CONVERSATION, MESSAGE)]


def test_repeticao_da_exclusao_nao_grava_nem_avisa_nem_audita() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=3))
    first = _delete(store)
    store.audit = InMemoryAuditTrail()
    store.notices.clear()
    # A nova tentativa chega depois do prazo: a excluida responde como esta (D-031-1).
    store.now = SENT_AT + timedelta(minutes=20)

    again = _delete(store)

    assert again.message == first.message
    assert store.deletions == 1
    assert store.audit.list_events() == []
    assert store.notices == []


def test_exclusao_recusada_nao_audita() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=16))

    with pytest.raises(MessageWindowExpiredError):
        _delete(store)

    assert store.audit.list_events() == []
    assert store.deletions == 0
    assert store.notices == []


@until_moderation
def test_mensagem_de_outra_pessoa_e_recusada_sem_auditoria() -> None:
    # Ate a moderacao (T069, espera o merge do #210), 409.
    store = _Store(now=SENT_AT + timedelta(minutes=3))

    with pytest.raises(ConversationActionNotAllowedError):
        _delete(store, "u-2")

    assert store.audit.list_events() == []
    assert store.deletions == 0


def test_n3_autor_exclui_no_canal_geral_sem_a_permissao_de_publicar() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=3))
    store.conversation = replace(
        store.conversation, shape=ConversationShape(
            type=ConversationType.CHANNEL, channel_kind=ChannelKind.GENERAL
        ),
    )

    view = _delete(store)

    assert view.message.is_deleted
    assert view.show_client_message_id is True


def test_n4_propria_mensagem_de_quem_modera_segue_o_prazo() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=16))

    with pytest.raises(MessageWindowExpiredError):
        _delete(store, AUTHOR, "chat.messages.moderate")

    assert store.deletions == 0


# --- Remocao pela moderacao (T065; cenario 3.5, SC-002; ADR-059, item 7; ADR-063) -------
#
# Espera a T069 (merge do #210). `ChatMessageRemovedByModeration` leva quem removeu, a
# mensagem, `conversationId`, `messageAuthorId` e a hora, nunca o texto.

MODERATOR = "u-2"


def _as_moderator(
    store: _Store,
    *,
    role: ParticipantRole = ParticipantRole.MEMBER,
    shape: ConversationShape | None = None,
) -> None:
    store.participation = open_period(MODERATOR, SENT_AT - timedelta(days=1), role=role)
    if shape is not None:
        store.conversation = replace(store.conversation, shape=shape)


def _remove(store: _Store, user_id: str = MODERATOR, *codes: str) -> Any:
    """`deleteMessage` com as permissoes efetivas de quem remove (sem escopo)."""

    return _service(store, transactions=1).delete_message(
        Principal(user_id=user_id, permissions=tuple(GrantedPermission(c) for c in codes)),
        CONVERSATION,
        MESSAGE,
        access_token="token",
        correlation_id="corr-1",
    )


@requires_moderation
def test_cenario_3_5_remocao_audita_quem_removeu_e_o_autor_sem_o_texto() -> None:
    # Cenario 3.6 junto: dias depois do envio, fora do prazo do autor.
    store = _Store(now=SENT_AT + timedelta(days=3))
    _as_moderator(store, role=ParticipantRole.OWNER)

    view = _remove(store)

    assert view.message.deletion_reason is DeletionReason.MODERATION
    assert store.message.deleted_by_user_id == MODERATOR
    assert view.show_client_message_id is False
    [event] = store.audit.list_events()
    assert event.action.value == REMOVED_BY_MODERATION_ACTION
    assert event.category is AuditCategory.REGISTRATION_CHANGES
    assert (event.user_id, event.resource_type, event.resource_id) == (
        MODERATOR,
        MESSAGE_RESOURCE,
        MESSAGE,
    )
    assert event.metadata == {"conversationId": CONVERSATION, "messageAuthorId": AUTHOR}
    assert event.correlation_id == "corr-1"
    assert isinstance(event.created_at, datetime)
    dumped = repr(asdict(event))
    for secret in (OLD_BODY, "sigiloso"):
        assert secret not in dumped
    # Exclusao logica: o texto continua guardado, sem versao nova, e o aviso sai.
    assert store.message.body == OLD_BODY
    assert store.versions == []
    assert store.notices == [(CONVERSATION, MESSAGE)]


@requires_moderation
def test_remocao_por_quem_tem_a_permissao_no_canal_geral_audita_a_moderacao() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=3))
    _as_moderator(
        store,
        shape=ConversationShape(type=ConversationType.CHANNEL, channel_kind=ChannelKind.GENERAL),
    )

    view = _remove(store, MODERATOR, MESSAGES_MODERATE)

    assert view.message.deletion_reason is DeletionReason.MODERATION
    [event] = store.audit.list_events()
    assert event.action.value == REMOVED_BY_MODERATION_ACTION
    assert event.metadata == {"conversationId": CONVERSATION, "messageAuthorId": AUTHOR}


@requires_moderation
def test_cenario_3_3_participante_comum_recebe_403_sem_auditoria() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=3))
    _as_moderator(store)

    with pytest.raises(PermissionDeniedError) as refused:
        _remove(store)

    assert refused.value.required_permission == MESSAGES_MODERATE
    assert store.audit.list_events() == []
    assert store.deletions == 0
    assert store.notices == []


@requires_moderation
def test_cenario_3_4_conversa_1_pra_1_recebe_409_sem_auditoria_nem_com_a_permissao() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=3))
    _as_moderator(
        store,
        shape=ConversationShape(type=ConversationType.DIRECT, direct_key=f"{AUTHOR}:{MODERATOR}"),
    )

    with pytest.raises(ConversationActionNotAllowedError):
        _remove(store, MODERATOR, MESSAGES_MODERATE)

    assert store.audit.list_events() == []
    assert store.deletions == 0


def test_n4_propria_mensagem_do_dono_e_exclusao_do_autor() -> None:
    # A propria mensagem segue a regra do autor (ADR-063, item 3): `ChatMessageDeleted`.
    store = _Store(now=SENT_AT + timedelta(minutes=3))
    store.participation = open_period(AUTHOR, SENT_AT, role=ParticipantRole.OWNER)

    view = _remove(store, AUTHOR, MESSAGES_MODERATE)

    assert view.message.deletion_reason is DeletionReason.AUTHOR
    [event] = store.audit.list_events()
    assert event.action is AuditAction.CHAT_MESSAGE_DELETED
