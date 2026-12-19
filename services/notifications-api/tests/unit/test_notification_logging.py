"""Logs do despacho e dos emissores sem dado sensivel (SPEC-040, T040; FR-007 e D15).

Nenhuma linha de log traz o token de push completo, o `deviceIdentifier`, o nome, o
e-mail, o titulo nem o texto do push. O despacho roda com repositorios em memoria; os
emissores, com `httpx.MockTransport`.
"""

from __future__ import annotations

import json
import logging
import uuid
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from stubs import FakeUsers, FixedClock

from notifications_api.application.dispatch_notifications import (
    DispatchNotifications,
    DispatchPolicy,
)
from notifications_api.application.ports.repositories import (
    NewNotification,
    PendingEvent,
    RegisteredDevice,
    Repositories,
)
from notifications_api.domain.catalog import CATALOG
from notifications_api.domain.push import PushDevice, PushMessage
from notifications_api.infrastructure.push.apns_sender import ApnsPushSender
from notifications_api.infrastructure.push.delivery_log import DeliveryLog
from notifications_api.infrastructure.push.fake_sender import FakePushSender
from notifications_api.infrastructure.push.fcm_sender import FcmPushSender
from notifications_api.settings import ApnsSettings, FcmSettings

T0 = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
PUSH_TOKEN = "token-de-push-completo-que-nao-pode-ir-ao-log"
DEVICE_IDENTIFIER = "9b2f3c1e-7d4a-4f6b-8e21-5a0c3d9f7b12"
NAME = "Ana Souza"
EMAIL = "marina.souza@exemplo.com"
TITLE = "Convite cancelado"
BODY = "Um convite que você enviou foi cancelado."
FORBIDDEN = (PUSH_TOKEN, DEVICE_IDENTIFIER, NAME, EMAIL, TITLE, BODY, "Hotel Batel")


class Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())


def _logger(name: str) -> tuple[logging.Logger, Capture]:
    logger = logging.getLogger(f"teste.{name}.{uuid.uuid4()}")
    capture = Capture()
    logger.addHandler(capture)
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    return logger, capture


def _assert_clean(lines: list[str]) -> None:
    assert lines, "nenhum log foi gerado"
    for line in lines:
        json.loads(line)
        for forbidden in FORBIDDEN:
            assert forbidden not in line, forbidden


# Repositorios em memoria, so com o que o despacho usa.


class MemoryEvents:
    def __init__(self, events: list[PendingEvent]) -> None:
        self.pending = {event.id: event for event in events}
        self.done: set[uuid.UUID] = set()

    def reserve(self, now: Any, lease_until: Any, limit: int, event_ids: Any = None) -> list:
        events = [e for e in self.pending.values() if e.id not in self.done][:limit]
        self.done.update(e.id for e in events)
        return events

    def release(self, event_id: uuid.UUID, next_attempt_at: datetime) -> None:
        return None

    def complete(self, event_id: uuid.UUID, processed_at: datetime) -> bool:
        return True


class MemoryNotifications:
    def __init__(self) -> None:
        self.rows: list[NewNotification] = []

    def add_many(self, notifications: Sequence[NewNotification]) -> list[uuid.UUID]:
        self.rows.extend(notifications)
        return [n.id for n in notifications]

    def count_group(self, recipient_id: str, module: str, group_key: str, since: Any) -> dict:
        counts: dict[str, int] = {}
        for row in self.rows:
            if (row.recipient_id, row.module, row.group_key) == (recipient_id, module, group_key):
                counts[row.type] = counts.get(row.type, 0) + 1
        return counts

    def count_group_items(self, recipient_id: str, module: str, group_key: str, since: Any) -> int:
        return len({row.item_id for row in self.rows if row.group_key == group_key})


class MemoryDevices:
    def __init__(self, devices: list[RegisteredDevice]) -> None:
        self.devices = devices

    def active_for_users(self, user_ids: Sequence[str], now: datetime) -> list:
        return [d for d in self.devices if d.user_id in user_ids]

    def delete_for_users(self, user_ids: Sequence[str]) -> int:
        before = len(self.devices)
        self.devices = [d for d in self.devices if d.user_id not in user_ids]
        return before - len(self.devices)

    def delete(self, device_id: uuid.UUID) -> None:
        self.devices = [d for d in self.devices if d.id != device_id]


def _event(key: str, recipients: list[str]) -> PendingEvent:
    return PendingEvent(
        id=uuid.uuid4(),
        module="users",
        event_key=key,
        type="users.invitationCancelled",
        occurred_at=T0,
        payload={
            "actorId": "user-7",
            "recipients": [{"userId": user} for user in recipients],
            "itemId": "user-91",
            "groupKey": "operacao-1",
            "params": {
                "invitedEmail": EMAIL,
                "reason": "sector_inactivated",
                "propertyName": "Hotel Batel",
            },
        },
        attempts=1,
        received_at=T0,
    )


def _device(user_id: str, token: str) -> RegisteredDevice:
    return RegisteredDevice(
        id=uuid.uuid4(),
        device_key="0" * 64,
        user_id=user_id,
        platform="android",
        push_token=token,
        push_token_hash="a" * 64,
        registered_at=T0,
        expires_at=T0 + timedelta(days=7),
    )


def test_despacho_registra_so_identificadores_e_contagens() -> None:
    events = MemoryEvents([_event("e-1", ["user-3", "user-4"])])
    repositories = Repositories(
        events=events,  # type: ignore[arg-type]
        notifications=MemoryNotifications(),  # type: ignore[arg-type]
        devices=MemoryDevices([_device("user-3", PUSH_TOKEN), _device("user-4", "t-4")]),  # type: ignore[arg-type]
    )

    @contextmanager
    def unit_of_work() -> Iterator[Repositories]:
        yield repositories

    users = FakeUsers()
    users.put("user-3")
    users.put("user-4", status="inactive")
    users.put("user-7", name=NAME)
    dispatch_logger, dispatch_capture = _logger("despacho")
    push_logger, push_capture = _logger("push")
    sender = FakePushSender(env="test", logger=push_logger)
    sender.failing_tokens.add(PUSH_TOKEN)

    report = DispatchNotifications(
        unit_of_work=unit_of_work,
        directory=users,
        sender=sender,
        catalog=CATALOG,
        clock=FixedClock(T0),
        policy=DispatchPolicy(),
        env="test",
        logger=dispatch_logger,
    ).run_pass("corr-1")

    assert report.processed_events == 1
    assert report.pushes_failed == 1
    _assert_clean(dispatch_capture.lines)
    _assert_clean(push_capture.lines)
    assert any("tokenRef" in line for line in push_capture.lines)


def test_usuarios_fora_registra_so_a_contagem() -> None:
    events = MemoryEvents([_event("e-1", ["user-3"])])
    repositories = Repositories(
        events=events,  # type: ignore[arg-type]
        notifications=MemoryNotifications(),  # type: ignore[arg-type]
        devices=MemoryDevices([]),  # type: ignore[arg-type]
    )

    @contextmanager
    def unit_of_work() -> Iterator[Repositories]:
        yield repositories

    users = FakeUsers(down=True)
    logger, capture = _logger("despacho-fora")

    DispatchNotifications(
        unit_of_work=unit_of_work,
        directory=users,
        sender=FakePushSender(env="test"),
        catalog=CATALOG,
        clock=FixedClock(T0),
        policy=DispatchPolicy(),
        env="test",
        logger=logger,
    ).run_pass("corr-1")

    _assert_clean(capture.lines)
    assert json.loads(capture.lines[0])["eventType"] == "notification_dispatch_deferred"


def _rejecting(status: int, body: dict[str, Any]) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "oauth", "expires_in": 3600})
        return httpx.Response(status, json=body)

    return httpx.Client(transport=httpx.MockTransport(handler))


def _pem(key: Any) -> str:
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()


def test_falha_dos_emissores_nao_registra_token_nem_texto() -> None:
    logger, capture = _logger("emissores")
    log = DeliveryLog("test", logger)
    message = PushMessage(TITLE, BODY, "c" * 64, True, {"type": "users.invitationCancelled"})
    fcm = FcmPushSender(
        FcmSettings("p", "e@x", _pem(rsa.generate_private_key(public_exponent=65537, key_size=2048))),
        _rejecting(500, {}),
        log=log,
    )
    apns = ApnsPushSender(
        ApnsSettings("T", "K", _pem(ec.generate_private_key(ec.SECP256R1())), "br.sura"),
        _rejecting(500, {"reason": "InternalServerError"}),
        log=log,
    )

    fcm.send(PushDevice("d-1", "android", PUSH_TOKEN), message)
    apns.send(PushDevice("d-2", "ios", PUSH_TOKEN), message)

    _assert_clean(capture.lines)
