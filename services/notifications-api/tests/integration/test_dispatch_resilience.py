"""Robustez do despacho (SPEC-040, T037; D4 e D8).

- Usuarios fora mantem o evento, com os dados, e ele volta depois da espera;
- dois despachantes ao mesmo tempo nao repetem aviso nem push;
- a reserva vencida de um processo que caiu volta para o laco;
- os dados do evento (`payload`) sao apagados ao concluir;
- o evento com mais de 15 minutos vai a central sem push;
- a falha do push nao desfaz o aviso, e o token recusado apaga o aparelho.
"""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timedelta
from typing import Any

from notification_seed import event, publish, register_device
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from sqlalchemy import Engine, func, select
from stubs import TEST_CATALOG

from notifications_api.application.dispatch_notifications import (
    DispatchNotifications,
    DispatchPolicy,
)
from notifications_api.application.ports.repositories import NewEvent, RegisteredDevice
from notifications_api.infrastructure.database import (
    NotificationEventModel,
    NotificationModel,
    PushDeviceModel,
    create_session_factory,
)
from notifications_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork
from notifications_api.infrastructure.push.fake_sender import FakePushSender

pytestmark = requires_postgres

POLICY = DispatchPolicy()


def _file_event(
    app: NotificationsTestApp, key: str = "f-1", occurred_at: datetime | None = None
) -> dict[str, Any]:
    return event(
        key,
        "files.fileReleased",
        occurred_at or app.clock.now,
        ["user-3"],
        "file-1",
        params={"fileName": "Planta"},
    )


def _stored_events(app: NotificationsTestApp) -> list[NotificationEventModel]:
    with app.session_factory() as session:
        return list(session.scalars(select(NotificationEventModel)))


def _count_notifications(app: NotificationsTestApp) -> int:
    with app.session_factory() as session:
        return int(session.scalar(select(func.count()).select_from(NotificationModel)) or 0)


def _dispatcher(app: NotificationsTestApp, sender: object | None = None) -> DispatchNotifications:
    return DispatchNotifications(
        unit_of_work=PostgresUnitOfWork(app.session_factory),
        directory=app.users,
        sender=sender or app.push,  # type: ignore[arg-type]
        catalog=TEST_CATALOG,
        clock=app.clock,
        policy=POLICY,
        env="test",
    )


def test_usuarios_fora_mantem_o_evento_e_ele_volta_depois_da_espera(
    dispatch_app: NotificationsTestApp,
) -> None:
    dispatch_app.users.put("user-3")
    register_device(dispatch_app, "user-3", "aparelho-3", "token-3")
    dispatch_app.users.down = True

    publish(dispatch_app, _file_event(dispatch_app))

    [stored] = _stored_events(dispatch_app)
    assert stored.processed_at is None
    assert stored.payload is not None
    assert stored.lease_until is None
    assert stored.attempts == 1
    assert stored.next_attempt_at == dispatch_app.clock.now + timedelta(seconds=5)
    assert _count_notifications(dispatch_app) == 0

    # Antes da espera, a passagem nao pega o evento; depois, com Usuarios de volta, pega.
    dispatch_app.users.down = False
    assert _dispatcher(dispatch_app).run_pass().processed_events == 0
    dispatch_app.clock.advance(seconds=5)
    report = _dispatcher(dispatch_app).run_pass()

    assert report.processed_events == 1
    assert _count_notifications(dispatch_app) == 1
    assert len(dispatch_app.push.sent) == 1


def test_espera_dobra_a_cada_tentativa_ate_cinco_minutos() -> None:
    delays = [POLICY.retry_delay(attempt).total_seconds() for attempt in range(1, 9)]

    assert delays == [5, 10, 20, 40, 80, 160, 300, 300]


def test_passagem_com_usuarios_fora_informa_no_relatorio(
    notifications_app: NotificationsTestApp,
) -> None:
    publish(notifications_app, _file_event(notifications_app))
    notifications_app.users.down = True

    report = _dispatcher(notifications_app).run_pass()

    assert report.users_unavailable is True
    assert report.released_events == 1
    [stored] = _stored_events(notifications_app)
    assert stored.payload is not None


def test_dois_despachantes_ao_mesmo_tempo_nao_repetem(
    clean_engine: Engine, notifications_app: NotificationsTestApp
) -> None:
    for n in range(30):
        notifications_app.users.put(f"user-{n}")
    unit_of_work = PostgresUnitOfWork(create_session_factory(clean_engine))
    now = notifications_app.clock.now
    with unit_of_work() as repositories:
        for n in range(30):
            repositories.events.add(
                NewEvent(
                    module="files",
                    event_key=f"f-{n}",
                    type="files.fileReleased",
                    occurred_at=now,
                    payload={
                        "recipients": [{"userId": f"user-{n}"}],
                        "itemId": f"file-{n}",
                        "params": {"fileName": "Planta"},
                    },
                ),
                now,
            )
        # Um aparelho por pessoa, registrado direto no banco.
        for n in range(30):
            repositories.devices.register(
                RegisteredDevice(
                    id=uuid.uuid4(),
                    device_key=f"{n:064d}",
                    user_id=f"user-{n}",
                    platform="android",
                    push_token=f"token-{n}",
                    push_token_hash=f"{n:064x}",
                    registered_at=now,
                    expires_at=now + timedelta(days=7),
                )
            )

    sender = FakePushSender(env="test")
    small = DispatchPolicy(batch_size=5)
    barrier = threading.Barrier(2)
    reports = []

    def run() -> None:
        dispatcher = DispatchNotifications(
            unit_of_work=PostgresUnitOfWork(create_session_factory(clean_engine)),
            directory=notifications_app.users,
            sender=sender,
            catalog=TEST_CATALOG,
            clock=notifications_app.clock,
            policy=small,
            env="test",
        )
        barrier.wait()
        reports.append(dispatcher.run_pass())

    threads = [threading.Thread(target=run) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sum(report.processed_events for report in reports) == 30
    assert _count_notifications(notifications_app) == 30
    assert sorted(item.device.push_token for item in sender.sent) == sorted(
        f"token-{n}" for n in range(30)
    )


def test_reserva_vencida_volta_para_o_laco(notifications_app: NotificationsTestApp) -> None:
    notifications_app.users.put("user-3")
    register_device(notifications_app, "user-3", "aparelho-3", "token-3")
    publish(notifications_app, _file_event(notifications_app))
    now = notifications_app.clock.now
    # Um processo reservou o evento e caiu antes de concluir.
    with PostgresUnitOfWork(notifications_app.session_factory)() as repositories:
        [reserved] = repositories.events.reserve(now, now + timedelta(seconds=60), limit=10)

    assert _dispatcher(notifications_app).run_pass().processed_events == 0
    notifications_app.clock.advance(seconds=60)
    report = _dispatcher(notifications_app).run_pass()

    assert report.processed_events == 1
    assert len(notifications_app.push.sent) == 1
    [stored] = _stored_events(notifications_app)
    assert stored.id == reserved.id
    assert stored.attempts == 2


def test_concluir_apaga_os_dados_do_evento(dispatch_app: NotificationsTestApp) -> None:
    dispatch_app.users.put("user-3")

    publish(dispatch_app, _file_event(dispatch_app))

    [stored] = _stored_events(dispatch_app)
    assert stored.payload is None
    assert stored.processed_at == dispatch_app.clock.now
    assert stored.lease_until is None


def test_evento_com_mais_de_15_minutos_vai_a_central_sem_push(
    dispatch_app: NotificationsTestApp,
) -> None:
    dispatch_app.users.put("user-3")
    register_device(dispatch_app, "user-3", "aparelho-3", "token-3")

    late = dispatch_app.clock.now - timedelta(minutes=15, seconds=1)
    publish(dispatch_app, _file_event(dispatch_app, "f-atrasado", occurred_at=late))
    on_time = dispatch_app.clock.now - timedelta(minutes=15)
    publish(dispatch_app, _file_event(dispatch_app, "f-no-prazo", occurred_at=on_time))

    assert _count_notifications(dispatch_app) == 2
    assert len(dispatch_app.push.sent) == 1


def test_falha_do_push_nao_desfaz_o_aviso(dispatch_app: NotificationsTestApp) -> None:
    dispatch_app.users.put("user-3")
    register_device(dispatch_app, "user-3", "aparelho-3", "token-3")
    dispatch_app.push.failing_tokens.add("token-3")

    publish(dispatch_app, _file_event(dispatch_app))

    assert _count_notifications(dispatch_app) == 1
    [stored] = _stored_events(dispatch_app)
    assert stored.processed_at is not None
    # A falha temporaria nao apaga o aparelho.
    with dispatch_app.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(PushDeviceModel)) == 1


def test_erro_inesperado_do_emissor_nao_desfaz_o_aviso(
    notifications_app: NotificationsTestApp,
) -> None:
    class BrokenSender:
        def send(self, device: object, message: object) -> object:
            raise RuntimeError("fornecedor fora")

    notifications_app.users.put("user-3")
    register_device(notifications_app, "user-3", "aparelho-3", "token-3")
    publish(notifications_app, _file_event(notifications_app))

    report = _dispatcher(notifications_app, BrokenSender()).run_pass()

    assert report.processed_events == 1
    assert report.pushes_failed == 1
    assert _count_notifications(notifications_app) == 1


def test_token_recusado_apaga_o_aparelho(dispatch_app: NotificationsTestApp) -> None:
    dispatch_app.users.put("user-3")
    register_device(dispatch_app, "user-3", "aparelho-3", "token-3")
    register_device(dispatch_app, "user-3", "aparelho-4", "token-4", "ios")
    dispatch_app.push.rejected_tokens.add("token-3")

    publish(dispatch_app, _file_event(dispatch_app))

    with dispatch_app.session_factory() as session:
        assert list(session.scalars(select(PushDeviceModel.push_token))) == ["token-4"]
    assert _count_notifications(dispatch_app) == 1


def test_publicacao_repetida_nao_gera_outro_push(dispatch_app: NotificationsTestApp) -> None:
    dispatch_app.users.put("user-3")
    register_device(dispatch_app, "user-3", "aparelho-3", "token-3")

    publish(dispatch_app, _file_event(dispatch_app))
    publish(dispatch_app, _file_event(dispatch_app))

    assert _count_notifications(dispatch_app) == 1
    assert len(dispatch_app.push.sent) == 1
