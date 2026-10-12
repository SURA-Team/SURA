"""Registro de arquivo do dominio do Servico de Arquivos (ADR-015 e ADR-023)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import Enum

# 10 MB do ADR-015, em bytes, por decisao de Eduardo Kipper de 2026-10-06 registrada
# no contrato de Arquivos.
MAX_SIZE_BYTES = 10_485_760

# Validade da URL assinada de leitura, fixada pelo ADR-015.
READ_URL_TTL = timedelta(minutes=15)

# Janela do orfao do ADR-015: sem vinculo por mais que isso, o arquivo e removido.
ORPHAN_WINDOW = timedelta(hours=24)


class FileStatus(str, Enum):
    """Situacoes do arquivo do contrato (`FileStatus`), conforme o ADR-023."""

    QUARANTINED = "quarantined"
    RELEASED = "released"
    REMOVED = "removed"


class FileContentType(str, Enum):
    """Tipos aceitos no envio (`FileContentType`): JPEG, PNG, WebP e HEIC (ADR-015)."""

    JPEG = "image/jpeg"
    PNG = "image/png"
    WEBP = "image/webp"
    HEIC = "image/heic"


class FilePurpose(str, Enum):
    """Finalidade do arquivo (`FilePurpose`), informada na criacao e imutavel depois."""

    GENERAL = "general"
    PROFILE_PHOTO = "profilePhoto"


@dataclass(frozen=True, slots=True)
class NewFile:
    """Detalhes informados na criacao do registro (`CreateFileInput`)."""

    content_type: FileContentType
    size_bytes: int
    purpose: FilePurpose = FilePurpose.GENERAL
    name: str | None = None


@dataclass(frozen=True, slots=True)
class FileRecord:
    """Registro do arquivo, guardado so no banco do Servico de Arquivos (ADR-001).

    O binario nao passa pelo servico: vai direto ao armazenamento pela URL assinada de
    escrita (ADR-015). `storage_key` e a chave do objeto no bucket.

    `unlinked_at` marca o inicio da janela do orfao: a criacao do registro ou a
    remocao de vinculo mais recente. A rotina de orfaos so remove o arquivo que, alem
    de estar fora da janela, nao tiver nenhum vinculo no momento da verificacao.
    """

    file_id: str
    content_type: FileContentType
    size_bytes: int
    purpose: FilePurpose
    status: FileStatus
    storage_key: str
    uploaded_by_id: str
    uploaded_at: datetime
    updated_at: datetime
    unlinked_at: datetime
    name: str | None = None

    @classmethod
    def create(
        cls,
        file_id: str,
        data: NewFile,
        uploaded_by_id: str,
        now: datetime,
    ) -> FileRecord:
        """Novo registro: nasce em quarentena, como o `createFile` do contrato."""

        return cls(
            file_id=file_id,
            content_type=data.content_type,
            size_bytes=data.size_bytes,
            purpose=data.purpose,
            status=FileStatus.QUARANTINED,
            storage_key=file_id,
            uploaded_by_id=uploaded_by_id,
            uploaded_at=now,
            updated_at=now,
            unlinked_at=now,
            name=data.name,
        )

    def unlinked(self, now: datetime) -> FileRecord:
        """Um vinculo foi removido: a janela do orfao recomeca."""

        return replace(self, unlinked_at=now, updated_at=now)

    def removed(self, now: datetime) -> FileRecord:
        """Situacao definitiva: o conteudo deixou de existir no armazenamento."""

        return replace(self, status=FileStatus.REMOVED, updated_at=now)

    def converted_to_jpeg(self, size_bytes: int, now: datetime) -> FileRecord:
        """O conteudo guardado passou a ser o JPEG convertido do HEIC (ADR-015)."""

        return replace(
            self,
            content_type=FileContentType.JPEG,
            size_bytes=size_bytes,
            updated_at=now,
        )


@dataclass(frozen=True, slots=True)
class FileLink:
    """Vinculo do arquivo a um recurso de outro servico, como a foto da propriedade.

    O recurso e identificado pelo tipo e pelo identificador informados pelo servico
    consumidor; o Servico de Arquivos nao consulta o recurso (ADR-001).
    """

    file_id: str
    resource_type: str
    resource_id: str
    linked_at: datetime
