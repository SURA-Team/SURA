"""Repositorios PostgreSQL do notifications-api (SPEC-040, T024; D4 e D9).

Reserva com `FOR UPDATE SKIP LOCKED`, devolucao e conclusao dos eventos; avisos sem
repetir; aparelho substituido por aparelho e por token e removido so pelo dono. O
despacho completo e testado na historia 1 (T034 e T037).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from notifications_database import requires_postgres
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from notifications_api.application.ports.repositories import (
    NewEvent,
    NewNotification,
    RegisteredDevice,
)
from notifications_api.infrastructure.database import (
    NotificationEventModel,
    PushDeviceModel,
)
from notifications_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

T0 = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
LEASE = timedelta(seconds=60)


def _new_event(key: str) -> NewEvent:
    return NewEvent(
        module="files",
        event_key=key,
        type="files.fileReleased",
        occurred_at=T0,
        payload={"itemId": "file-1", "recipients": [{"userId": "u-1"}], "params": {}},
    )


def _add(unit_of_work: PostgresUnitOfWork, *keys: str) -> list[uuid.UUID]:
    ids = []
    with unit_of_work() as repositories:
        for key in keys:
            event_id = repositories.events.add(_new_event(key), T0)
            assert event_id is not None
            ids.append(event_id)
    return ids


def test_reserva_conta_a_tentativa_e_esconde_o_evento_ate_vencer(
    unit_of_work: PostgresUnitOfWork,
) -> None:
    [event_id] = _add(unit_of_work, "k-1")

    with unit_of_work() as repositories:
        [pending] = repositories.events.reserve(T0, T0 + LEASE, limit=10)
    assert pending.id == event_id
    assert pending.attempts == 1
    assert pending.payload["itemId"] == "file-1"

    with unit_of_work() as repositories:
        assert repositories.events.reserve(T0 + timedelta(seconds=59), T0 + LEASE, 10) == []
    # Reserva vencida: o evento volta.
    with unit_of_work() as repositories:
        [again] = repositories.events.reserve(T0 + LEASE, T0 + 2 * LEASE, limit=10)
    assert again.attempts == 2


def test_dois_despachantes_nao_reservam_o_mesmo_evento(
    clean_engine: Engine, unit_of_work: PostgresUnitOfWork
) -> None:
    _add(unit_of_work, "k-1", "k-2")

    with unit_of_work() as first:
        reserved_first = first.events.reserve(T0, T0 + LEASE, limit=1)
        # O segundo nao espera a trava do primeiro: pula o evento reservado.
        with unit_of_work() as second:
            reserved_second = second.events.reserve(T0, T0 + LEASE, limit=10)

    assert len(reserved_first) == 1
    assert {e.id for e in reserved_first}.isdisjoint({e.id for e in reserved_second})
    assert len(reserved_second) == 1


def test_reserva_so_dos_eventos_pedidos(unit_of_work: PostgresUnitOfWork) -> None:
    first, _ = _add(unit_of_work, "k-1", "k-2")

    with unit_of_work() as repositories:
        reserved = repositories.events.reserve(T0, T0 + LEASE, 10, event_ids=[first])
        assert repositories.events.reserve(T0, T0 + LEASE, 10, event_ids=[]) == []

    assert [event.id for event in reserved] == [first]


def test_devolucao_e_conclusao(clean_engine: Engine, unit_of_work: PostgresUnitOfWork) -> None:
    [event_id] = _add(unit_of_work, "k-1")
    with unit_of_work() as repositories:
        repositories.events.reserve(T0, T0 + LEASE, 10)
        repositories.events.release(event_id, T0 + timedelta(seconds=5))
    with unit_of_work() as repositories:
        assert repositories.events.reserve(T0 + timedelta(seconds=4), T0 + LEASE, 10) == []
        [pending] = repositories.events.reserve(T0 + timedelta(seconds=5), T0 + LEASE, 10)
        repositories.events.complete(pending.id, T0 + timedelta(seconds=6))

    with Session(clean_engine) as session:
        stored = session.scalars(select(NotificationEventModel)).one()
    assert stored.processed_at == T0 + timedelta(seconds=6)
    assert stored.payload is None
    assert stored.lease_until is None
    with unit_of_work() as repositories:
        assert repositories.events.reserve(T0 + timedelta(days=1), T0 + LEASE, 10) == []


def _notification(event_id: uuid.UUID, recipient: str, type_: str) -> NewNotification:
    return NewNotification(
        id=uuid.uuid4(),
        event_id=event_id,
        recipient_id=recipient,
        module="files",
        type=type_,
        item_id="file-1",
        group_key="envio-1",
        title="Arquivo liberado",
        summary="resumo",
        actor_id=None,
        actor_name=None,
        target_screen="file",
        target_params={"fileId": "file-1"},
        occurred_at=T0,
        created_at=T0,
    )


def test_avisos_sem_repetir_e_contagem_do_grupo(unit_of_work: PostgresUnitOfWork) -> None:
    first, second = _add(unit_of_work, "k-1", "k-2")

    with unit_of_work() as repositories:
        stored = repositories.notifications.add_many(
            [
                _notification(first, "u-1", "files.fileReleased"),
                _notification(second, "u-1", "files.fileRejected"),
                _notification(first, "u-2", "files.fileReleased"),
            ]
        )
        again = repositories.notifications.add_many(
            [_notification(first, "u-1", "files.fileReleased")]
        )
        counts = repositories.notifications.count_group("u-1", "files", "envio-1", T0)
        later = repositories.notifications.count_group(
            "u-1", "files", "envio-1", T0 + timedelta(seconds=1)
        )

    assert len(stored) == 3
    assert again == []
    assert counts == {"files.fileReleased": 1, "files.fileRejected": 1}
    assert later == {}


def _device(device_key: str, user_id: str, token_hash: str, **values: object) -> RegisteredDevice:
    data: dict[str, object] = {
        "id": uuid.uuid4(),
        "device_key": device_key,
        "user_id": user_id,
        "platform": "android",
        "push_token": f"token-{token_hash}",
        "push_token_hash": token_hash,
        "registered_at": T0,
        "expires_at": T0 + timedelta(days=7),
        **values,
    }
    return RegisteredDevice(**data)  # type: ignore[arg-type]


def _devices(engine: Engine) -> list[tuple[str, str, str]]:
    with Session(engine) as session:
        rows = session.scalars(select(PushDeviceModel).order_by(PushDeviceModel.device_key))
        return [(row.device_key, row.user_id, row.push_token_hash) for row in rows]


def test_aparelho_substituido_por_aparelho_e_por_token(
    clean_engine: Engine, unit_of_work: PostgresUnitOfWork
) -> None:
    with unit_of_work() as repositories:
        repositories.devices.register(_device("a", "u-1", "t1"))
        repositories.devices.register(_device("b", "u-2", "t2"))
    # Outra pessoa entra no aparelho `a`: o registro passa a ela.
    with unit_of_work() as repositories:
        repositories.devices.register(_device("a", "u-3", "t3"))
    # O token `t2` aparece no aparelho `c`: sai do `b`.
    with unit_of_work() as repositories:
        repositories.devices.register(_device("c", "u-2", "t2"))

    assert _devices(clean_engine) == [("a", "u-3", "t3"), ("c", "u-2", "t2")]


def test_renovacao_estende_o_prazo(unit_of_work: PostgresUnitOfWork) -> None:
    with unit_of_work() as repositories:
        repositories.devices.register(_device("a", "u-1", "t1"))
        repositories.devices.register(
            _device("a", "u-1", "t1", registered_at=T0 + timedelta(days=3),
                    expires_at=T0 + timedelta(days=10))
        )
        late = T0 + timedelta(days=8)
        [active] = repositories.devices.active_for_users(["u-1"], late)
    assert active.expires_at == T0 + timedelta(days=10)


def test_remocao_so_do_proprio_e_vencidos_nao_recebem(
    clean_engine: Engine, unit_of_work: PostgresUnitOfWork
) -> None:
    with unit_of_work() as repositories:
        repositories.devices.register(_device("a", "u-1", "t1"))
        repositories.devices.register(
            _device("b", "u-1", "t2", expires_at=T0 - timedelta(seconds=1))
        )
        repositories.devices.register(_device("c", "u-2", "t3"))
        repositories.devices.remove("a", "u-2")
        assert [d.device_key for d in repositories.devices.active_for_users(["u-1"], T0)] == ["a"]
        repositories.devices.remove("a", "u-1")
        assert repositories.devices.delete_for_users(["u-2"]) == 1
        assert repositories.devices.active_for_users([], T0) == []

    assert _devices(clean_engine) == [("b", "u-1", "t2")]
    with unit_of_work() as repositories:
        [remaining] = repositories.devices.active_for_users(["u-1"], T0 - timedelta(days=1))
        repositories.devices.delete(remaining.id)
    assert _devices(clean_engine) == []
