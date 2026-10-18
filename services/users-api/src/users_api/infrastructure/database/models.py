"""Modelos SQLAlchemy dos usuarios. Sem coluna de senha nem de hash (ADR-025)."""

from __future__ import annotations

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from users_api.domain.user import UserIdentity, UserStatus
from users_api.infrastructure.database.base import Base


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    # Gravado em minusculas; a consulta compara de forma exata (contrato de Usuarios).
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    # Vem do autocadastro (`RegistrationInput`); ausente enquanto ele nao e concluido.
    first_name: Mapped[str | None] = mapped_column(Text)
    last_name: Mapped[str | None] = mapped_column(Text)

    def to_domain(self) -> UserIdentity:
        return UserIdentity(user_id=self.id, email=self.email, status=UserStatus(self.status))


class UserOfficialLinkModel(Base):
    """Vinculo oficial do usuario: propriedade, setor e cargo, sempre completos.

    Os identificadores pertencem a Estrutura Organizacional (`OfficialLink`).
    """

    __tablename__ = "user_official_links"

    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), primary_key=True)
    property_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    sector_id: Mapped[str] = mapped_column(String(64), nullable=False)
    job_title_id: Mapped[str] = mapped_column(String(64), nullable=False)
