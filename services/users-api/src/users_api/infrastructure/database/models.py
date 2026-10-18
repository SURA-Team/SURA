"""Modelos SQLAlchemy do users-api. Sem coluna de senha nem de hash (ADR-025)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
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


class RoleModel(Base):
    """Perfil de acesso, identificado pelo codigo estavel em minusculas (ADR-013)."""

    __tablename__ = "roles"

    code: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    # `true` somente para o `admin` (ADR-030).
    protected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class PermissionModel(Base):
    """Permissao registrada por um servico. Descontinuada, nunca e apagada (ADR-030)."""

    __tablename__ = "permissions"

    code: Mapped[str] = mapped_column(String(150), primary_key=True)
    service: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    allowed_scopes: Mapped[list[Any]] = mapped_column(JSON, nullable=False)
    discontinued: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class RolePermissionModel(Base):
    """Vinculo entre perfil e permissao, com o escopo da concessao, quando houver."""

    __tablename__ = "role_permissions"
    # Sem `NULLS NOT DISTINCT`, a concessao irrestrita (scope nulo) poderia repetir.
    __table_args__ = (
        UniqueConstraint(
            "role_code", "permission_code", "scope", postgresql_nulls_not_distinct=True
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_code: Mapped[str] = mapped_column(ForeignKey("roles.code"), nullable=False)
    permission_code: Mapped[str] = mapped_column(ForeignKey("permissions.code"), nullable=False)
    scope: Mapped[str | None] = mapped_column(String(32), nullable=True)


class UserRoleModel(Base):
    """Vinculo entre usuario e perfil, fonte dos perfis no login (ADR-030)."""

    __tablename__ = "user_roles"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    role_code: Mapped[str] = mapped_column(ForeignKey("roles.code"), primary_key=True)
