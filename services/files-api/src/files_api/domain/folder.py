"""Pasta da biblioteca de arquivos e o historico funcional dela (SPEC-002).

A pasta pertence a uma unidade dona, fixada na criacao (ADR-054, item 2): a
propriedade, na pasta de um hotel, ou o setor na propriedade, na pasta da sede. A
subpasta e da mesma unidade dona da pasta-mae (`DEC-080` q1).
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import Enum
from typing import Any

# Mesmo limite do nome do arquivo (SPEC-001) e da coluna `folders.name`.
MAX_FOLDER_NAME_LENGTH = 255


class InvalidFolderNameError(ValueError):
    """Nome vazio, longo demais ou com caractere de controle (`details.field: name`)."""


def normalize_folder_name(raw: str) -> str:
    """Nome sem os espacos das pontas, de 1 a 255 caracteres e sem caractere de controle.

    Regra de `CreateFolderInput.name` no contrato de Arquivos (ADR-011).
    """

    name = raw.strip()
    if not name or len(name) > MAX_FOLDER_NAME_LENGTH:
        raise InvalidFolderNameError
    if any(unicodedata.category(char) == "Cc" for char in name):
        raise InvalidFolderNameError
    return name


def folder_name_key(name: str) -> str:
    """Chave da unicidade do nome no mesmo nivel, sem diferenciar maiusculas (`DEC-081` q2).

    O indice do PostgreSQL usa `lower(name)`; aqui, o equivalente em Python.
    """

    return name.lower()


class PropertyType(str, Enum):
    """Tipo da propriedade em Estrutura Organizacional (`PropertyLookupItem.type`)."""

    HOTEL = "hotel"
    HEADQUARTERS = "headquarters"


@dataclass(frozen=True, slots=True)
class OwnerUnit:
    """Unidade dona: a propriedade e, na sede, o setor na propriedade (ADR-054, item 2)."""

    property_id: str
    sector_id: str | None = None

    @classmethod
    def for_root(
        cls,
        property_id: str,
        property_type: PropertyType,
        sector_id: str | None,
    ) -> OwnerUnit | None:
        """Unidade dona da pasta da raiz, pelo vinculo oficial de quem cria (FR-002).

        No hotel, a propriedade; na sede, o setor na propriedade. Na sede sem setor no
        vinculo, nao ha unidade dona, e a pasta nao e criada (`ownerUnit`).
        """

        if property_type is PropertyType.HOTEL:
            return cls(property_id=property_id)
        if sector_id is None:
            return None
        return cls(property_id=property_id, sector_id=sector_id)


@dataclass(frozen=True, slots=True)
class Folder:
    """Pasta ativa ou excluida logicamente (`deleted_at`, pesquisa R8)."""

    folder_id: str
    name: str
    owner: OwnerUnit
    created_by_id: str
    created_at: datetime
    updated_at: datetime
    parent_id: str | None = None
    deleted_at: datetime | None = None
    deleted_by_id: str | None = None

    @classmethod
    def create(
        cls,
        folder_id: str,
        name: str,
        owner: OwnerUnit,
        created_by_id: str,
        now: datetime,
        parent: Folder | None = None,
    ) -> Folder:
        """Pasta nova; a subpasta herda a unidade dona da pasta-mae (`DEC-080` q1).

        O acesso nao e herdado (FR-009): so a unidade dona e copiada.
        """

        return cls(
            folder_id=folder_id,
            name=name,
            owner=parent.owner if parent is not None else owner,
            created_by_id=created_by_id,
            created_at=now,
            updated_at=now,
            parent_id=parent.folder_id if parent is not None else None,
        )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def renamed(self, name: str, now: datetime) -> Folder:
        return replace(self, name=name, updated_at=now)

    def deleted(self, deleted_by_id: str, now: datetime) -> Folder:
        return replace(self, deleted_at=now, deleted_by_id=deleted_by_id, updated_at=now)


class FolderHistoryAction(str, Enum):
    """Acoes do historico funcional da pasta (ADR-029; `folder_history.action`).

    `grantCreated` e `grantRevoked` so para as concessoes por perfil e por unidade: a
    individual vai so para a auditoria (ADR-054, item 10; decisao M4 do plano).
    """

    FOLDER_CREATED = "folderCreated"
    FOLDER_RENAMED = "folderRenamed"
    FOLDER_DELETED = "folderDeleted"
    GRANT_CREATED = "grantCreated"
    GRANT_REVOKED = "grantRevoked"
    FILE_ACCESS_MODE_CHANGED = "fileAccessModeChanged"


@dataclass(frozen=True, slots=True)
class FolderHistoryEntry:
    """Item do historico funcional: so inclusao, gravado na transacao da alteracao."""

    entry_id: str
    folder_id: str
    action: FolderHistoryAction
    actor_id: str
    occurred_at: datetime
    details: dict[str, Any] = field(default_factory=dict)
    file_id: str | None = None
