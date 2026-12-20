"""Modelo SQLAlchemy da credencial do usuario autenticavel."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from auth_api.infrastructure.database.base import Base


class UserModel(Base):
    """Tabela de credenciais do auth-api.

    E-mail e situacao ficam no Servico de Usuarios (ADR-025, TASK-AUTH-030); os papeis
    permanecem aqui temporariamente.
    """

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    # Nulo para o convidado, que so tem a senha temporaria (TASK-AUTH-037).
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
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
        password_hash: str | None,
        roles: tuple[str, ...],
    ) -> UserModel:
        return cls(
            id=user_id,
            password_hash=password_hash,
            roles=list(roles),
        )

    def update_from_domain(
        self,
        *,
        password_hash: str | None,
        roles: tuple[str, ...],
    ) -> None:
        self.password_hash = password_hash
        self.roles = list(roles)

    def to_dict_without_sensitive_fields(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "roles": list(self.normalized_roles()),
        }
