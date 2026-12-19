"""Repositorio PostgreSQL dos aparelhos registrados para push (`push_devices`; D9)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from notifications_api.application.ports.repositories import RegisteredDevice
from notifications_api.infrastructure.database.models import PushDeviceModel

UNIQUE_DEVICE_KEY = "uq_push_devices_device_key"


class PostgresPushDeviceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def register(self, device: RegisteredDevice) -> None:
        # O mesmo token em outro aparelho sai de la (ADR-060, item 5).
        self._session.execute(
            delete(PushDeviceModel).where(
                PushDeviceModel.push_token_hash == device.push_token_hash,
                PushDeviceModel.device_key != device.device_key,
            )
        )
        # O mesmo aparelho, inclusive com outra pessoa, e substituido e renovado.
        statement = insert(PushDeviceModel).values(
            id=device.id,
            device_key=device.device_key,
            user_id=device.user_id,
            platform=device.platform,
            push_token=device.push_token,
            push_token_hash=device.push_token_hash,
            registered_at=device.registered_at,
            expires_at=device.expires_at,
        )
        self._session.execute(
            statement.on_conflict_do_update(
                constraint=UNIQUE_DEVICE_KEY,
                set_={
                    "user_id": statement.excluded.user_id,
                    "platform": statement.excluded.platform,
                    "push_token": statement.excluded.push_token,
                    "push_token_hash": statement.excluded.push_token_hash,
                    "registered_at": statement.excluded.registered_at,
                    "expires_at": statement.excluded.expires_at,
                },
            )
        )

    def remove(self, device_key: str, user_id: str) -> None:
        self._session.execute(
            delete(PushDeviceModel).where(
                PushDeviceModel.device_key == device_key,
                PushDeviceModel.user_id == user_id,
            )
        )

    def active_for_users(
        self, user_ids: Sequence[str], now: datetime
    ) -> list[RegisteredDevice]:
        if not user_ids:
            return []
        rows = self._session.scalars(
            select(PushDeviceModel)
            .where(
                PushDeviceModel.user_id.in_(list(user_ids)),
                PushDeviceModel.expires_at > now,
            )
            .order_by(PushDeviceModel.user_id, PushDeviceModel.id)
        )
        return [
            RegisteredDevice(
                id=row.id,
                device_key=row.device_key,
                user_id=row.user_id,
                platform=row.platform,
                push_token=row.push_token,
                push_token_hash=row.push_token_hash,
                registered_at=row.registered_at,
                expires_at=row.expires_at,
            )
            for row in rows
        ]

    def delete_for_users(self, user_ids: Sequence[str]) -> int:
        if not user_ids:
            return 0
        result = self._session.execute(
            delete(PushDeviceModel).where(PushDeviceModel.user_id.in_(list(user_ids)))
        )
        return int(result.rowcount or 0)

    def delete(self, device_id: uuid.UUID) -> None:
        self._session.execute(delete(PushDeviceModel).where(PushDeviceModel.id == device_id))

    def delete_expired(self, now: datetime, limit: int) -> int:
        # O registro nao renovado em 7 dias ja nao recebe push (D9); aqui ele sai do banco.
        batch = (
            select(PushDeviceModel.id)
            .where(PushDeviceModel.expires_at <= now)
            .order_by(PushDeviceModel.expires_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
            .scalar_subquery()
        )
        result = self._session.execute(
            delete(PushDeviceModel)
            .where(PushDeviceModel.id.in_(batch))
            .execution_options(synchronize_session=False)
        )
        return int(getattr(result, "rowcount", 0) or 0)
