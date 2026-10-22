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

# Largura e altura maximas da imagem, verificadas na quarentena: decisao de Eduardo
# Kipper de 2026-10-06 registrada no contrato de Arquivos (`FileContentType`). Nao ha
# dimensao minima.
MAX_IMAGE_DIMENSION_PX = 8000

# Sem resultado da varredura nesse prazo, o arquivo e tratado como reprovado (ADR-023).
SCAN_RESULT_TIMEOUT = timedelta(minutes=15)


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


class RejectionReason(str, Enum):
    """Motivos de remocao de um arquivo na quarentena (ADR-023).

    Os quatro primeiros sao conteudo invalido, removido com erro ao consumidor. Os dois
    ultimos vem da varredura e geram evento de seguranca.
    """

    CONTENT_MISMATCH = "content_mismatch"
    SIZE_EXCEEDED = "size_exceeded"
    DIMENSIONS_EXCEEDED = "dimensions_exceeded"
    NOT_CONVERTIBLE = "not_convertible"
    MALWARE_DETECTED = "malware_detected"
    SCAN_TIMEOUT = "scan_timeout"

    @property
    def is_security_event(self) -> bool:
        return self in (RejectionReason.MALWARE_DETECTED, RejectionReason.SCAN_TIMEOUT)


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

    `scan_requested_at` marca quando a varredura do ADR-023 foi pedida. Enquanto ele e
    `None`, o arquivo em quarentena ainda aguarda o envio ou a verificacao; depois,
    aguarda o resultado da varredura, por no maximo `SCAN_RESULT_TIMEOUT`.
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
    scan_requested_at: datetime | None = None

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

    def is_visible_to(self, user_id: str | None) -> bool:
        """Indica se o usuario, ja com `files.files.read`, pode visualizar este arquivo.

        A foto de perfil e dado pessoal (LGPD): so quem a enviou a visualiza. Restricao
        provisoria pedida na revisao de codigo da TASK-ARQ-003, ate a decisao de quem
        pode visualizar cada arquivo, pendente no contrato de Arquivos (`getFile` e
        `getFilePreviewUrl`). Os demais arquivos seguem visiveis a quem tem a permissao.
        """

        if self.purpose is not FilePurpose.PROFILE_PHOTO:
            return True

        return user_id is not None and user_id == self.uploaded_by_id

    def unlinked(self, now: datetime) -> FileRecord:
        """Um vinculo foi removido: a janela do orfao recomeca."""

        return replace(self, unlinked_at=now, updated_at=now)

    def removed(self, now: datetime) -> FileRecord:
        """Situacao definitiva: o conteudo deixou de existir no armazenamento."""

        return replace(self, status=FileStatus.REMOVED, updated_at=now)

    @property
    def awaiting_verification(self) -> bool:
        """Em quarentena e sem varredura pedida: aguarda o envio ou a verificacao."""

        return self.status is FileStatus.QUARANTINED and self.scan_requested_at is None

    @property
    def awaiting_scan_result(self) -> bool:
        return self.status is FileStatus.QUARANTINED and self.scan_requested_at is not None

    def scan_expired(self, now: datetime) -> bool:
        """A varredura foi pedida ha mais de 15 minutos sem resultado (ADR-023)."""

        return (
            self.scan_requested_at is not None
            and now - self.scan_requested_at > SCAN_RESULT_TIMEOUT
        )

    def reprocessed_and_sent_to_scan(self, size_bytes: int, now: datetime) -> FileRecord:
        """O conteudo passou a ser o JPEG reprocessado, e a varredura foi pedida.

        Toda imagem e reprocessada para JPEG na quarentena (ADR-015 e ADR-023): tipo e
        tamanho do registro passam a ser os do conteudo que sera servido.
        """

        return replace(
            self,
            content_type=FileContentType.JPEG,
            size_bytes=size_bytes,
            scan_requested_at=now,
            updated_at=now,
        )

    def released(self, now: datetime) -> FileRecord:
        """Aprovado na varredura: sai da quarentena e passa a ser servivel (ADR-023)."""

        return replace(self, status=FileStatus.RELEASED, updated_at=now)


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
