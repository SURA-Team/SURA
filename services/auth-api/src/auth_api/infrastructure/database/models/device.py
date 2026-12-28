"""Modelo SQLAlchemy de dispositivo do usuario."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from auth_api.domain.device import DEVICE_IDENTIFIER_MAX_LENGTH, Device
from auth_api.infrastructure.database.base import Base


class DeviceModel(Base):
    """Tabela de dispositivos do auth-api (ADR-005, TASK-AUTH-016)."""

    __tablename__ = "devices"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "device_identifier",
            name="uq_devices_user_id_device_identifier",
        ),
    )

    device_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    device_identifier: Mapped[str] = mapped_column(
        String(DEVICE_IDENTIFIER_MAX_LENGTH),
        nullable=False,
    )
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revocation_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    @classmethod
    def create(cls, device: Device) -> DeviceModel:
        return cls(
            device_id=device.device_id,
            user_id=device.user_id,
            device_identifier=device.device_identifier,
            first_seen_at=device.first_seen_at,
            last_seen_at=device.last_seen_at,
            revoked_at=device.revoked_at,
            revocation_reason=device.revocation_reason,
            created_at=device.created_at,
            updated_at=device.updated_at,
        )

    def update_from_domain(self, device: Device) -> None:
        self.user_id = device.user_id
        self.device_identifier = device.device_identifier
        self.first_seen_at = device.first_seen_at
        self.last_seen_at = device.last_seen_at
        self.revoked_at = device.revoked_at
        self.revocation_reason = device.revocation_reason
        self.created_at = device.created_at
        self.updated_at = device.updated_at

    def to_domain(self) -> Device:
        return Device(
            device_id=self.device_id,
            user_id=self.user_id,
            device_identifier=self.device_identifier,
            first_seen_at=_ensure_aware_utc(self.first_seen_at),
            last_seen_at=_ensure_aware_utc(self.last_seen_at),
            created_at=_ensure_aware_utc(self.created_at),
            updated_at=_ensure_aware_utc(self.updated_at),
            revoked_at=_ensure_optional_aware_utc(self.revoked_at),
            revocation_reason=self.revocation_reason,
        )


def _ensure_optional_aware_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None

    return _ensure_aware_utc(value)


def _ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)
