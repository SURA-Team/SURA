"""Modelo SQLAlchemy dos usuarios. Sem coluna de senha nem de hash (ADR-025)."""

from __future__ import annotations

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from users_api.domain.user import UserIdentity, UserStatus
from users_api.infrastructure.database.base import Base


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    # Gravado em minusculas; a consulta compara de forma exata (contrato de Usuarios).
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)

    def to_domain(self) -> UserIdentity:
        return UserIdentity(user_id=self.id, email=self.email, status=UserStatus(self.status))
