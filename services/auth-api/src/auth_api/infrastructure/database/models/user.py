"""Modelo SQLAlchemy de usuario autenticavel."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, JSON, String, func
from sqlalchemy.orm import Mapped, mapped_column

from auth_api.domain.user import UserStatus
from auth_api.infrastructure.database.base import Base


class UserModel(Base):
    """Tabela de usuarios autenticaveis do auth-api."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "status IN ('ATIVO', 'INATIVO', 'BLOQUEADO')",
            name="ck_users_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=UserStatus.ACTIVE.value,
    )
    roles: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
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

    def set_roles(self, roles: tuple[str, ...]) -> None:
        self.roles = list(roles)

    def normalized_roles(self) -> tuple[str, ...]:
        if not isinstance(self.roles, list):
            return ()

        return tuple(role for role in self.roles if isinstance(role, str))

    @classmethod
    def create(
        cls,
        *,
        user_id: str,
        email: str,
        password_hash: str,
        status: UserStatus,
        roles: tuple[str, ...],
    ) -> UserModel:
        return cls(
            id=user_id,
            email=email.strip().lower(),
            password_hash=password_hash,
            status=status.value,
            roles=list(roles),
        )

    def update_from_domain(
        self,
        *,
        email: str,
        password_hash: str,
        status: UserStatus,
        roles: tuple[str, ...],
    ) -> None:
        self.email = email.strip().lower()
        self.password_hash = password_hash
        self.status = status.value
        self.roles = list(roles)

    def to_dict_without_sensitive_fields(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "email": self.email,
            "status": self.status,
            "roles": list(self.normalized_roles()),
        }
