"""Restricoes do banco `sura_notificacoes` (SPEC-040, T016; data-model.md).

Evento repetido no modulo, aviso repetido para o mesmo destinatario, `payload` nulo so
quando processado, e aparelho e token unicos. Rodam so com
`NOTIFICATIONS_TEST_POSTGRES_URL` (veja `tests/support/notifications_database.py`).
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from notifications_database import requires_postgres
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from notifications_api.infrastructure.database import Base

pytestmark = requires_postgres

T0 = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


def _insert(session: Session, table: str, columns: dict[str, Any]) -> None:
    names = ", ".join(columns)
    params = ", ".join(
        f"CAST(:{name} AS jsonb)" if name in {"payload", "target_params"} else f":{name}"
        for name in columns
    )
    values = {
        name: json.dumps(value) if name in {"payload", "target_params"} and value is not None
        else value
        for name, value in columns.items()
    }
    session.execute(text(f"INSERT INTO {table} ({names}) VALUES ({params})"), values)
    session.flush()


def _event(session: Session, **values: Any) -> uuid.UUID:
    columns: dict[str, Any] = {
        "id": uuid.uuid4(),
        "module": "files",
        "event_key": str(uuid.uuid4()),
        "type": "files.fileReleased",
        "occurred_at": T0,
        "payload": {"itemId": "file-1"},
        "next_attempt_at": T0,
        "received_at": T0,
        **values,
    }
    _insert(session, "notification_events", columns)
    return columns["id"]


def _notification(session: Session, event_id: uuid.UUID, **values: Any) -> None:
    columns: dict[str, Any] = {
        "id": uuid.uuid4(),
        "event_id": event_id,
        "recipient_id": "user-1",
        "module": "files",
        "type": "files.fileReleased",
        "item_id": "file-1",
        "group_key": "files.fileReleased:file-1",
        "title": "Arquivo liberado",
        "summary": '"a.pdf" já aparece em Ver arquivos.',
        "target_screen": "file",
        "target_params": {"fileId": "file-1"},
        "occurred_at": T0,
        "created_at": T0,
        **values,
    }
    _insert(session, "notifications", columns)


def _device(session: Session, **values: Any) -> None:
    columns: dict[str, Any] = {
        "id": uuid.uuid4(),
        "device_key": "a" * 64,
        "user_id": "user-1",
        "platform": "android",
        "push_token": "token",
        "push_token_hash": "b" * 64,
        "registered_at": T0,
        "expires_at": T0,
        **values,
    }
    _insert(session, "push_devices", columns)


def test_as_tabelas_tem_as_colunas_dos_modelos(clean_engine: Engine) -> None:
    inspector = inspect(clean_engine)
    for table in Base.metadata.sorted_tables:
        migrated = {column["name"] for column in inspector.get_columns(table.name)}
        assert migrated == {column.name for column in table.columns}, table.name


def test_indices_do_data_model(clean_engine: Engine) -> None:
    inspector = inspect(clean_engine)
    indexes = {
        table: {index["name"] for index in inspector.get_indexes(table)}
        for table in ("notification_events", "notifications", "push_devices")
    }

    assert indexes["notification_events"] >= {
        "ix_notification_events_pending",
        "ix_notification_events_occurred_at",
    }
    assert indexes["notifications"] >= {
        "ix_notifications_center",
        "ix_notifications_unread",
        "ix_notifications_group",
        "ix_notifications_occurred_at",
    }
    assert indexes["push_devices"] >= {"ix_push_devices_user_id", "ix_push_devices_expires_at"}

    with clean_engine.connect() as connection:
        definitions = dict(
            connection.execute(
                text("SELECT indexname, indexdef FROM pg_indexes WHERE tablename = 'notifications'")
            ).all()
        )
    assert "WHERE (read_at IS NULL)" in definitions["ix_notifications_unread"]
    assert "occurred_at DESC, id DESC" in definitions["ix_notifications_center"]


def test_evento_repetido_no_modulo_e_recusado(session: Session) -> None:
    _event(session, event_key="chave-1")
    # A mesma chave em outro modulo e outro evento.
    _event(session, event_key="chave-1", module="users", type="users.invitationCancelled")

    with pytest.raises(IntegrityError, match="uq_notification_events_module_key"):
        _event(session, event_key="chave-1")


def test_aviso_repetido_para_o_mesmo_destinatario_e_recusado(session: Session) -> None:
    event_id = _event(session)
    _notification(session, event_id)
    _notification(session, event_id, recipient_id="user-2")

    with pytest.raises(IntegrityError, match="uq_notifications_event_recipient"):
        _notification(session, event_id)


def test_aviso_exige_evento_existente(session: Session) -> None:
    with pytest.raises(IntegrityError, match="fk_notifications_event_id"):
        _notification(session, uuid.uuid4())


def test_payload_nulo_so_quando_processado(session: Session) -> None:
    _event(session, payload=None, processed_at=T0)

    with pytest.raises(IntegrityError, match="ck_notification_events_payload"):
        _event(session, payload=None)


def test_evento_processado_nao_guarda_os_dados(session: Session) -> None:
    with pytest.raises(IntegrityError, match="ck_notification_events_payload"):
        _event(session, processed_at=T0)


def test_aparelho_unico(session: Session) -> None:
    _device(session)

    with pytest.raises(IntegrityError, match="uq_push_devices_device_key"):
        _device(session, push_token_hash="c" * 64)


def test_token_unico(session: Session) -> None:
    _device(session)

    with pytest.raises(IntegrityError, match="uq_push_devices_token_hash"):
        _device(session, device_key="d" * 64)


def test_plataforma_so_android_ou_ios(session: Session) -> None:
    with pytest.raises(IntegrityError, match="ck_push_devices_platform"):
        _device(session, platform="web")
