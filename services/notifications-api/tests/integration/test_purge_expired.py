"""Guarda de 30 dias (SPEC-040, T108; FR-019 e D15).

Antes da rotina, o aviso de 31 dias ja fica fora da lista e do contador. A rotina apaga os
avisos, os eventos (processados ou pendentes) e os aparelhos vencidos e mantem os de 29
dias e os aparelhos validos. Roda em lotes, ate nao sobrar nada vencido.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timedelta

from notification_seed import seed_notification
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from stubs import user_token

from notifications_api.application.purge_expired import PurgeExpired
from notifications_api.infrastructure.database import (
    NotificationEventModel,
    NotificationModel,
    PushDeviceModel,
)
from notifications_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

ME = "user-1"
LIST = "/api/v1/notifications"
SUMMARY = "/api/v1/notifications/unread-summary"


def _purge(app: NotificationsTestApp, batch_size: int = 1000) -> PurgeExpired:
    return PurgeExpired(
        unit_of_work=PostgresUnitOfWork(app.session_factory),
        clock=app.clock,
        retention_days=30,
        batch_size=batch_size,
    )


def _seed_pending_event(
    session_factory: sessionmaker[Session], occurred_at: datetime, key: str
) -> uuid.UUID:
    event_id = uuid.uuid4()
    with session_factory.begin() as session:
        session.add(
            NotificationEventModel(
                id=event_id,
                module="files",
                event_key=key,
                type="files.fileReleased",
                occurred_at=occurred_at,
                payload={"recipients": [{"userId": ME}], "itemId": "file-9", "params": {}},
                attempts=3,
                next_attempt_at=occurred_at,
                received_at=occurred_at,
            )
        )
    return event_id


def _seed_device(
    session_factory: sessionmaker[Session], name: str, expires_at: datetime
) -> uuid.UUID:
    device_id = uuid.uuid4()
    with session_factory.begin() as session:
        session.add(
            PushDeviceModel(
                id=device_id,
                device_key=hashlib.sha256(name.encode()).hexdigest(),
                user_id=ME,
                platform="android",
                push_token=f"token-{name}",
                push_token_hash=hashlib.sha256(f"token-{name}".encode()).hexdigest(),
                registered_at=expires_at - timedelta(days=7),
                expires_at=expires_at,
            )
        )
    return device_id


def _ids(app: NotificationsTestApp, model: type) -> set[uuid.UUID]:
    with app.session_factory() as session:
        return set(session.scalars(select(model.id)))


def test_aviso_de_31_dias_fica_fora_da_lista_e_do_contador_antes_da_rotina(
    notifications_app: NotificationsTestApp,
) -> None:
    app = notifications_app
    old = seed_notification(app.session_factory, ME, app.clock.now - timedelta(days=31))
    recent = seed_notification(app.session_factory, ME, app.clock.now - timedelta(days=29))

    items = app.client.get(LIST, headers=user_token(ME)).json()["data"]["items"]
    summary = app.client.get(SUMMARY, headers=user_token(ME)).json()["data"]

    assert [item["id"] for item in items] == [str(recent)]
    assert summary["unreadCount"] == 1
    # Ainda no banco: so a rotina apaga.
    assert old in _ids(app, NotificationModel)


def test_rotina_apaga_o_vencido_e_mantem_o_de_29_dias(
    notifications_app: NotificationsTestApp,
) -> None:
    app = notifications_app
    now = app.clock.now
    old = seed_notification(app.session_factory, ME, now - timedelta(days=31))
    old_other = seed_notification(app.session_factory, "user-2", now - timedelta(days=45))
    recent = seed_notification(app.session_factory, ME, now - timedelta(days=29))
    old_pending = _seed_pending_event(app.session_factory, now - timedelta(days=31), "p-1")
    recent_pending = _seed_pending_event(app.session_factory, now - timedelta(days=29), "p-2")
    expired_device = _seed_device(app.session_factory, "vencido", now - timedelta(seconds=1))
    valid_device = _seed_device(app.session_factory, "valido", now + timedelta(days=3))

    report = _purge(app).run()

    assert _ids(app, NotificationModel) == {recent}
    assert old not in _ids(app, NotificationModel)
    assert old_other not in _ids(app, NotificationModel)
    events = _ids(app, NotificationEventModel)
    assert old_pending not in events
    assert recent_pending in events
    # Fica o evento do aviso de 29 dias e o pendente de 29 dias.
    assert len(events) == 2
    assert _ids(app, PushDeviceModel) == {valid_device}
    assert expired_device not in _ids(app, PushDeviceModel)
    assert (report.notifications_deleted, report.events_deleted, report.devices_deleted) == (
        2,
        3,
        1,
    )
    assert report.cutoff == now - timedelta(days=30)


def test_rotina_em_lotes_apaga_tudo_o_que_venceu(
    notifications_app: NotificationsTestApp,
) -> None:
    app = notifications_app
    for n in range(5):
        seed_notification(app.session_factory, ME, app.clock.now - timedelta(days=31, minutes=n))
    kept = seed_notification(app.session_factory, ME, app.clock.now - timedelta(days=1))

    report = _purge(app, batch_size=2).run()

    assert report.notifications_deleted == 5
    assert report.events_deleted == 5
    assert _ids(app, NotificationModel) == {kept}


def test_rotina_sem_nada_vencido_nao_apaga(notifications_app: NotificationsTestApp) -> None:
    app = notifications_app
    kept = seed_notification(app.session_factory, ME, app.clock.now - timedelta(days=29))

    report = _purge(app).run()

    assert (report.notifications_deleted, report.events_deleted, report.devices_deleted) == (
        0,
        0,
        0,
    )
    assert _ids(app, NotificationModel) == {kept}
