"""`pinMessage` com 3 fixadas vigentes (SPEC-034; N3, pesquisa R4; decisao da Tech Lead de
2026-12-14).

Se quem fixa nao ve ao menos uma das 3, a nova fixacao substitui a mais antiga (por hora
da fixacao) das que ele nao ve, na mesma transacao e com um aviso so; se ve as 3, 409
`PINNED_MESSAGES_LIMIT_REACHED`, sem gravar nem avisar. Fixar de novo a mesma mensagem
continua sem ocupar vaga.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest

from chat_api.application.errors import PinnedMessagesLimitReachedError
from chat_api.application.pinned_message_service import (
    ACTION_REPLACE,
    PinnedMessageService,
)
from chat_api.application.ports.repositories import PinnedMessageRecord
from chat_api.application.profile_resolver import ChatProfile
from chat_api.domain.conversation import (
    Conversation,
    ConversationShape,
    ConversationType,
    ParticipantRole,
)
from chat_api.domain.message import Message
from chat_api.domain.participation import Participation
from chat_api.domain.permissions import Principal
from chat_api.domain.saved_messages import PinDuration

T0 = datetime(2026, 12, 14, 9, 0, tzinfo=UTC)
JOINED = T0 + timedelta(hours=1)
ME = "dono"
NEW = "m-nova"


def _message(message_id: str, created_at: datetime) -> Message:
    return Message(
        id=message_id,
        conversation_id="c-1",
        seq=0,
        author_user_id="u-2",
        client_message_id=message_id,
        body="Aviso",
        created_at=created_at,
    )


def _pin(message_id: str, created_at: datetime, pinned_at: datetime) -> PinnedMessageRecord:
    return PinnedMessageRecord(
        message=_message(message_id, created_at),
        duration=PinDuration.ALWAYS,
        pinned_at=pinned_at,
        expires_at=None,
        pinned_by_user_id="outro",
    )


class _Pins:
    """Fixadas em memoria, de `pinned_at` mais recente para o mais antigo."""

    def __init__(self, records: list[PinnedMessageRecord]) -> None:
        self.records = list(records)
        self.deleted: list[str] = []
        self.saved: list[str] = []

    def _sorted(self) -> list[PinnedMessageRecord]:
        return sorted(self.records, key=lambda r: r.pinned_at, reverse=True)

    def list_current(self, conversation_id: str) -> list[PinnedMessageRecord]:
        return self._sorted()

    def get_current(self, conversation_id: str, message_id: str) -> PinnedMessageRecord | None:
        return next((r for r in self.records if r.message.id == message_id), None)

    def delete_expired(self, conversation_id: str) -> int:
        return 0

    def count_current(self, conversation_id: str) -> int:
        return len(self.records)

    def delete(self, conversation_id: str, message_id: str) -> bool:
        self.deleted.append(message_id)
        before = len(self.records)
        self.records = [r for r in self.records if r.message.id != message_id]
        return len(self.records) < before

    def save(
        self, conversation_id: str, message_id: str, user_id: str, duration: PinDuration
    ) -> PinnedMessageRecord:
        self.saved.append(message_id)
        self.records = [r for r in self.records if r.message.id != message_id]
        record = _pin(message_id, JOINED + timedelta(minutes=30), T0 + timedelta(days=1))
        self.records.append(record)
        return record


def _service(pins: _Pins) -> tuple[PinnedMessageService, list[str], list[dict[str, Any]]]:
    conversation = Conversation(
        id="c-1",
        shape=ConversationShape(type=ConversationType.GROUP, name="Turno"),
        created_by="outro",
        created_at=T0,
        last_activity_at=T0,
        last_message_at=T0,
        last_seq=0,
    )
    mine = Participation(
        user_id=ME, role=ParticipantRole.OWNER, can_publish=True, joined_at=JOINED
    )
    notices: list[str] = []
    logs: list[dict[str, Any]] = []
    repos: Any = SimpleNamespace(
        conversations=SimpleNamespace(
            get=lambda cid: conversation,
            get_current_participation=lambda cid, uid: mine if uid == ME else None,
            lock_conversation=lambda cid: None,
        ),
        message_reader=SimpleNamespace(
            readable_message=lambda cid, mid, uid: _message(mid, JOINED + timedelta(minutes=30))
        ),
        pinned_messages=pins,
        notifier=SimpleNamespace(
            notify_pinned_messages=lambda cid, correlation_id: notices.append(cid)
        ),
    )

    @contextmanager
    def unit_of_work() -> Iterator[Any]:
        yield repos

    profiles: Any = SimpleNamespace(
        resolve=lambda ids, **_: {uid: ChatProfile(id=uid, name=uid, status="active") for uid in ids},
        properties=lambda ids, correlation_id: {},
    )
    log: Any = SimpleNamespace(pinned_messages_changed=lambda **kwargs: logs.append(kwargs))
    return PinnedMessageService(unit_of_work, profiles, log), notices, logs


def _pin_new(service: PinnedMessageService, message_id: str = NEW) -> list[str]:
    views = service.pin_message(
        Principal(user_id=ME, permissions=()),
        "c-1",
        message_id,
        PinDuration.SEVEN_DAYS,
        access_token=None,
        correlation_id="corr-1",
    )
    return [view.record.message.id for view in views]


BEFORE = T0  # gravada antes da entrada de quem fixa: ele nao a ve
AFTER = JOINED + timedelta(minutes=5)  # gravada depois: ele a ve


def test_tres_fixadas_que_nao_ve_a_nova_substitui_a_fixada_ha_mais_tempo() -> None:
    pins = _Pins(
        [
            _pin("a", BEFORE, T0 + timedelta(hours=3)),
            _pin("b", BEFORE, T0 + timedelta(hours=1)),  # fixada ha mais tempo
            _pin("c", BEFORE, T0 + timedelta(hours=2)),
        ]
    )
    service, notices, logs = _service(pins)

    seen = _pin_new(service)

    assert pins.deleted == ["b"]
    assert pins.saved == [NEW]
    assert {r.message.id for r in pins.records} == {"a", "c", NEW}
    assert seen == [NEW]  # as antigas continuam escondidas de quem fixou
    assert notices == ["c-1"]  # um aviso so, com a lista nova
    assert [(log["action"], log["message_id"]) for log in logs] == [
        (ACTION_REPLACE, "b"),
        ("pin", NEW),
    ]


def test_ve_so_parte_sai_a_mais_antiga_das_que_nao_ve() -> None:
    pins = _Pins(
        [
            _pin("vista", AFTER, T0 + timedelta(minutes=10)),  # a mais antiga, mas visivel
            _pin("x", BEFORE, T0 + timedelta(hours=2)),
            _pin("y", BEFORE, T0 + timedelta(hours=4)),
        ]
    )
    service, notices, _ = _service(pins)

    seen = _pin_new(service)

    assert pins.deleted == ["x"]
    assert {r.message.id for r in pins.records} == {"vista", "y", NEW}
    assert set(seen) == {"vista", NEW}
    assert notices == ["c-1"]


def test_ve_as_tres_recebe_409_sem_gravar_nem_avisar() -> None:
    pins = _Pins([_pin(mid, AFTER, T0 + timedelta(hours=n)) for n, mid in enumerate("pqr")])
    service, notices, logs = _service(pins)

    with pytest.raises(PinnedMessagesLimitReachedError):
        _pin_new(service)

    assert pins.deleted == []
    assert pins.saved == []
    assert notices == []
    assert logs == []


def test_fixar_de_novo_com_tres_que_nao_ve_nao_substitui() -> None:
    pins = _Pins([_pin(mid, BEFORE, T0 + timedelta(hours=n)) for n, mid in enumerate("abc")])
    service, notices, _ = _service(pins)

    _pin_new(service, "a")

    assert pins.deleted == []
    assert pins.saved == ["a"]
    assert notices == ["c-1"]
