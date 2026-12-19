"""Modelos SQLAlchemy das pastas, concessoes, acessos de emergencia e historico (SPEC-002).

Tudo no banco do Servico de Arquivos (ADR-001 e ADR-054, item 7). Perfis, vinculo
oficial, responsabilidades e nomes nao sao guardados: vem por API a cada pedido.
Colunas, indices e restricoes seguem o `data-model.md` da spec.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from files_api.domain.access import AccessGrant, GrantType
from files_api.domain.emergency_access import EmergencyAccess
from files_api.domain.folder import (
    Folder,
    FolderHistoryAction,
    FolderHistoryEntry,
    OwnerUnit,
)
from files_api.infrastructure.database.base import Base

# JSONB no PostgreSQL; JSON no SQLite dos testes de migracao.
JSON_DOCUMENT = JSON().with_variant(JSONB(), "postgresql")


class FolderModel(Base):
    __tablename__ = "folders"
    __table_args__ = (
        # Nome unico no mesmo nivel, sem diferenciar maiusculas (FR-023, `DEC-081` q2;
        # pesquisa, R7): entre as irmas e, na raiz, entre as pastas da mesma unidade dona.
        Index(
            "ux_folders_parent_name",
            "parent_id",
            func.lower(text("name")),
            unique=True,
            postgresql_where=text("parent_id IS NOT NULL AND deleted_at IS NULL"),
            sqlite_where=text("parent_id IS NOT NULL AND deleted_at IS NULL"),
        ),
        Index(
            "ux_folders_root_name",
            "owner_property_id",
            func.coalesce(text("owner_sector_id"), text("''")),
            func.lower(text("name")),
            unique=True,
            postgresql_where=text("parent_id IS NULL AND deleted_at IS NULL"),
            sqlite_where=text("parent_id IS NULL AND deleted_at IS NULL"),
        ),
        # Visibilidade pelos responsaveis da unidade dona.
        Index("ix_folders_owner_unit", "owner_property_id", "owner_sector_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    parent_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("folders.id"), nullable=True, index=True
    )
    owner_property_id: Mapped[str] = mapped_column(String(64), nullable=False)
    owner_sector_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_by_id: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_by_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    @classmethod
    def create(cls, folder: Folder) -> FolderModel:
        model = cls(
            id=folder.folder_id,
            parent_id=folder.parent_id,
            owner_property_id=folder.owner.property_id,
            owner_sector_id=folder.owner.sector_id,
            created_by_id=folder.created_by_id,
            created_at=folder.created_at,
        )
        model.update_from_domain(folder)
        return model

    def update_from_domain(self, folder: Folder) -> None:
        # Pasta-mae e unidade dona sao fixadas na criacao (ADR-054, item 2).
        self.name = folder.name
        self.updated_at = folder.updated_at
        self.deleted_at = folder.deleted_at
        self.deleted_by_id = folder.deleted_by_id

    def to_domain(self) -> Folder:
        return Folder(
            folder_id=self.id,
            name=self.name,
            owner=OwnerUnit(self.owner_property_id, self.owner_sector_id),
            created_by_id=self.created_by_id,
            created_at=ensure_aware_utc(self.created_at),
            updated_at=ensure_aware_utc(self.updated_at),
            parent_id=self.parent_id,
            deleted_at=optional_aware_utc(self.deleted_at),
            deleted_by_id=self.deleted_by_id,
        )


# Campos obrigatorios de cada tipo de concessao (`data-model.md`, `access_grants`). O
# perfil `admin` nunca recebe concessao (ADR-054, item 5).
_GRANT_TYPE_FIELDS = (
    "(grant_type = 'role' AND role_code IS NOT NULL AND role_code <> 'admin') OR "
    "(grant_type = 'property' AND property_id IS NOT NULL) OR "
    "(grant_type = 'propertySector' AND property_id IS NOT NULL AND sector_id IS NOT NULL) OR "
    "(grant_type = 'user' AND user_id IS NOT NULL AND reason IS NOT NULL "
    "AND expires_at IS NOT NULL)"
)
# Concessao repetida (409 `ACCESS_GRANT_ALREADY_EXISTS`) por perfil e por unidade. A
# individual fica fora do indice: a vencida continua sem `revoked_at` e pode ser
# concedida de novo (contrato, `createFolderGrant`), e a repeticao da vigente e
# conferida pelo repositorio com a pasta ou o arquivo bloqueados.
_ACTIVE_NON_INDIVIDUAL = "revoked_at IS NULL AND grant_type <> 'user'"


class AccessGrantModel(Base):
    __tablename__ = "access_grants"
    __table_args__ = (
        CheckConstraint(
            "(folder_id IS NULL) <> (file_id IS NULL)", name="ck_access_grants_single_target"
        ),
        CheckConstraint(_GRANT_TYPE_FIELDS, name="ck_access_grants_type_fields"),
        Index(
            "ux_access_grants_active_target",
            func.coalesce(text("folder_id"), text("''")),
            func.coalesce(text("file_id"), text("''")),
            "grant_type",
            func.coalesce(text("role_code"), text("''")),
            func.coalesce(text("property_id"), text("''")),
            func.coalesce(text("sector_id"), text("''")),
            unique=True,
            postgresql_where=text(_ACTIVE_NON_INDIVIDUAL),
            sqlite_where=text(_ACTIVE_NON_INDIVIDUAL),
        ),
        Index("ix_access_grants_role_code", "role_code"),
        Index("ix_access_grants_property_sector", "property_id", "sector_id"),
        Index("ix_access_grants_user_id", "user_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    folder_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("folders.id"), nullable=True, index=True
    )
    file_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("files.id"), nullable=True, index=True
    )
    grant_type: Mapped[str] = mapped_column(String(16), nullable=False)
    role_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    property_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    sector_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    granted_by_id: Mapped[str] = mapped_column(String(64), nullable=False)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_by_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    expiry_recorded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    @classmethod
    def create(cls, grant: AccessGrant) -> AccessGrantModel:
        return cls(
            id=grant.grant_id,
            folder_id=grant.folder_id,
            file_id=grant.file_id,
            grant_type=grant.grant_type.value,
            role_code=grant.role_code,
            property_id=grant.property_id,
            sector_id=grant.sector_id,
            user_id=grant.user_id,
            reason=grant.reason,
            expires_at=grant.expires_at,
            granted_by_id=grant.granted_by_id,
            granted_at=grant.granted_at,
            revoked_at=grant.revoked_at,
            revoked_by_id=grant.revoked_by_id,
            expiry_recorded_at=grant.expiry_recorded_at,
        )

    def to_domain(self) -> AccessGrant:
        return AccessGrant(
            grant_id=self.id,
            grant_type=GrantType(self.grant_type),
            granted_by_id=self.granted_by_id,
            granted_at=ensure_aware_utc(self.granted_at),
            folder_id=self.folder_id,
            file_id=self.file_id,
            role_code=self.role_code,
            property_id=self.property_id,
            sector_id=self.sector_id,
            user_id=self.user_id,
            reason=self.reason,
            expires_at=optional_aware_utc(self.expires_at),
            revoked_at=optional_aware_utc(self.revoked_at),
            revoked_by_id=self.revoked_by_id,
            expiry_recorded_at=optional_aware_utc(self.expiry_recorded_at),
        )


class EmergencyAccessModel(Base):
    __tablename__ = "emergency_accesses"
    __table_args__ = (
        Index("ix_emergency_accesses_folder_opener", "folder_id", "opened_by_id", "expires_at"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    folder_id: Mapped[str] = mapped_column(String(64), ForeignKey("folders.id"), nullable=False)
    opened_by_id: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_recorded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    @classmethod
    def create(cls, access: EmergencyAccess) -> EmergencyAccessModel:
        return cls(
            id=access.emergency_id,
            folder_id=access.folder_id,
            opened_by_id=access.opened_by_id,
            reason=access.reason,
            opened_at=access.opened_at,
            expires_at=access.expires_at,
            end_recorded_at=access.end_recorded_at,
        )

    def to_domain(self) -> EmergencyAccess:
        return EmergencyAccess(
            emergency_id=self.id,
            folder_id=self.folder_id,
            opened_by_id=self.opened_by_id,
            reason=self.reason,
            opened_at=ensure_aware_utc(self.opened_at),
            expires_at=ensure_aware_utc(self.expires_at),
            end_recorded_at=optional_aware_utc(self.end_recorded_at),
        )


class FolderHistoryModel(Base):
    """Historico funcional (ADR-029): o servico so inclui linhas."""

    __tablename__ = "folder_history"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    folder_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("folders.id"), nullable=False, index=True
    )
    file_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON_DOCUMENT, nullable=False)

    @classmethod
    def create(cls, entry: FolderHistoryEntry) -> FolderHistoryModel:
        return cls(
            id=entry.entry_id,
            folder_id=entry.folder_id,
            file_id=entry.file_id,
            action=entry.action.value,
            actor_id=entry.actor_id,
            occurred_at=entry.occurred_at,
            details=dict(entry.details),
        )

    def to_domain(self) -> FolderHistoryEntry:
        return FolderHistoryEntry(
            entry_id=self.id,
            folder_id=self.folder_id,
            action=FolderHistoryAction(self.action),
            actor_id=self.actor_id,
            occurred_at=ensure_aware_utc(self.occurred_at),
            details=dict(self.details or {}),
            file_id=self.file_id,
        )


def ensure_aware_utc(value: datetime) -> datetime:
    # O SQLite dos testes devolve datas sem fuso; o PostgreSQL devolve em UTC.
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def optional_aware_utc(value: datetime | None) -> datetime | None:
    return ensure_aware_utc(value) if value is not None else None
