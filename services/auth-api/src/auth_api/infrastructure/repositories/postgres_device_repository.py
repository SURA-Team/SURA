"""Repositorio PostgreSQL de dispositivos."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session as OrmSession
from sqlalchemy.orm import sessionmaker

from auth_api.domain.device import Device
from auth_api.infrastructure.database.models import DeviceModel


class PostgresDeviceRepository:
    """Persistencia SQLAlchemy sincrona para dispositivos."""

    def __init__(self, session_factory: sessionmaker[OrmSession]) -> None:
        self._session_factory = session_factory

    def save(self, device: Device) -> None:
        with self._session_factory.begin() as db_session:
            device_model = db_session.get(DeviceModel, device.device_id)

            if device_model is None:
                db_session.add(DeviceModel.create(device))
                return

            device_model.update_from_domain(device)

    def get_by_id(self, device_id: str) -> Device | None:
        with self._session_factory() as db_session:
            device_model = db_session.get(DeviceModel, device_id)

            if device_model is None:
                return None

            return device_model.to_domain()

    def get_by_user_and_identifier(
        self,
        user_id: str,
        device_identifier: str,
    ) -> Device | None:
        with self._session_factory() as db_session:
            device_model = db_session.scalar(
                select(DeviceModel).where(
                    DeviceModel.user_id == user_id,
                    DeviceModel.device_identifier == device_identifier,
                )
            )

            if device_model is None:
                return None

            return device_model.to_domain()
