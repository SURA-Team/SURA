"""Registro de arquivo do dominio do Servico de Arquivos (ADR-015 e ADR-023)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import Enum

# 10 MB do ADR-015, em bytes, por decisao de Eduardo Kipper de 2026-10-06 registrada
# no contrato de Arquivos: limite da imagem.
MAX_SIZE_BYTES = 10_485_760

# 25 MB do ADR-053 para documento e audio: o maior tamanho aceito no envio.
MAX_DOCUMENT_SIZE_BYTES = 26_214_400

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


class ContentFamily(str, Enum):
    """Familia do tipo de conteudo: decide o limite de tamanho e a validacao propria."""

    IMAGE = "image"
    DOCUMENT = "document"
    AUDIO = "audio"


class FileContentType(str, Enum):
    """Tipos aceitos no envio (`FileContentType`).

    Imagem pelo ADR-015; documento e audio pelo ADR-053 e pela `DEC-005` (SPEC-001).
    Quais tipos cada finalidade aceita fica em `files_api.domain.upload_policy`.
    """

    JPEG = "image/jpeg"
    PNG = "image/png"
    WEBP = "image/webp"
    HEIC = "image/heic"
    PDF = "application/pdf"
    DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    PPTX = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    TXT = "text/plain"
    CSV = "text/csv"
    AUDIO_MP4 = "audio/mp4"

    @property
    def family(self) -> ContentFamily:
        if self.value.startswith("image/"):
            return ContentFamily.IMAGE
        if self is FileContentType.AUDIO_MP4:
            return ContentFamily.AUDIO
        return ContentFamily.DOCUMENT


class RejectionReason(str, Enum):
    """Motivos de remocao de um arquivo na quarentena (ADR-023).

    Os seis primeiros sao conteudo invalido. Os dois ultimos vem da varredura e geram
    evento de seguranca. O motivo fica so no registro interno e nunca vai ao cliente
    (SPEC-001, FR-012, e `DEC-065` q2).
    """

    CONTENT_MISMATCH = "content_mismatch"
    SIZE_EXCEEDED = "size_exceeded"
    DIMENSIONS_EXCEEDED = "dimensions_exceeded"
    NOT_CONVERTIBLE = "not_convertible"
    # Documento ou audio recusado pela validacao propria do ADR-053, item 3.
    DOCUMENT_NOT_ALLOWED = "document_not_allowed"
    AUDIO_NOT_ALLOWED = "audio_not_allowed"
    MALWARE_DETECTED = "malware_detected"
    SCAN_TIMEOUT = "scan_timeout"

    @property
    def is_security_event(self) -> bool:
        return self in (RejectionReason.MALWARE_DETECTED, RejectionReason.SCAN_TIMEOUT)


class FilePurpose(str, Enum):
    """Finalidade do arquivo (`FilePurpose`), informada na criacao e imutavel depois.

    `general` e a biblioteca de arquivos. `propertyPhoto` separa a foto da propriedade
    da biblioteca (D1 da SPEC-001, revisao de 2026-12-09 do ADR-015), e `chatAttachment`
    e o anexo do Chat (ADR-054, itens 4 e 6).
    """

    GENERAL = "general"
    PROFILE_PHOTO = "profilePhoto"
    PROPERTY_PHOTO = "propertyPhoto"
    CHAT_ATTACHMENT = "chatAttachment"


class FileAccessMode(str, Enum):
    """Modo de acesso do arquivo da pasta (`FileAccessMode`; SPEC-002, FR-014).

    `folder`, o padrao, segue o acesso da pasta; `own` tem concessoes proprias, que
    substituem as da pasta. So faz sentido no arquivo com pasta.
    """

    FOLDER = "folder"
    OWN = "own"
# Vinculo da foto de perfil com a pessoa (`linkFile`, gravado pelo Servico de Usuarios):
# enquanto existe, a foto e a atual (D2 da SPEC-001; ADR-049, item 3).
PROFILE_LINK_TYPE = "userProfile"
# Vinculo do anexo com a mensagem do Chat (`linkFile`, gravado pelo Servico de Chat): so
# vale para o `chatAttachment` enviado pelo autor da mensagem (ADR-054, item 11; SPEC-029).
CHAT_MESSAGE_LINK_TYPE = "chatMessage"


@dataclass(frozen=True, slots=True)
class NewFile:
    """Detalhes informados na criacao do registro (`CreateFileInput`)."""

    content_type: FileContentType
    size_bytes: int
    purpose: FilePurpose = FilePurpose.GENERAL
    name: str | None = None
    # Pasta de destino, so com `general` (SPEC-002; `DEC-066` q3). Sem ela, o arquivo
    # fica em "Arquivos fora de pastas".
    folder_id: str | None = None
    # Envio de varios arquivos (`uploadBatchId`, SPEC-040, D17), em minusculas.
    upload_batch_id: str | None = None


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
    # Pasta do arquivo da biblioteca e o modo de acesso dele (SPEC-002). A pasta e
    # fixada na criacao: nao ha operacao de mover (pesquisa, R11).
    folder_id: str | None = None
    access_mode: FileAccessMode = FileAccessMode.FOLDER
    # Agrupa os avisos de verificacao do mesmo envio (SPEC-040, D17).
    upload_batch_id: str | None = None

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
            folder_id=data.folder_id,
            upload_batch_id=data.upload_batch_id,
        )

    def is_visible_to(self, user_id: str | None) -> bool:
        """Indica se o usuario, ja com `files.files.read`, pode visualizar este arquivo.

        Regra por finalidade do modelo de dados da SPEC-001 (`getFile` e
        `getFilePreviewUrl`): o arquivo da biblioteca e visivel a quem tem a permissao;
        a foto de perfil, a foto da propriedade e o anexo do Chat, so a quem os enviou
        (ADR-054, item 6). A regra de pasta da SPEC-002 e conferida a parte, pelo
        `AccessEvaluator`, no arquivo com `folder_id`.
        """

        if self.purpose is FilePurpose.GENERAL:
            return True

        return self.sent_by(user_id)

    def readable_in_batch(
        self,
        user_id: str | None,
        can_read_library: bool,
        profile_link_active: bool,
    ) -> bool:
        """Indica se a URL deste arquivo vai na resposta de `getFileReadUrls`.

        So arquivo liberado. A biblioteca segue `files.files.read`; a foto de perfil de
        outra pessoa vai a qualquer pessoa autenticada se tiver vinculo `userProfile`
        vigente (D2 da SPEC-001, revisao de 2026-12-09 do ADR-049, item 3); a foto da
        propriedade e o anexo do Chat, so a quem os enviou.
        """

        if self.status is not FileStatus.RELEASED:
            return False
        if self.purpose is FilePurpose.GENERAL:
            return can_read_library
        if self.sent_by(user_id):
            return True
        return self.purpose is FilePurpose.PROFILE_PHOTO and profile_link_active

    def with_access_mode(self, mode: FileAccessMode, now: datetime) -> FileRecord:
        return replace(self, access_mode=mode, updated_at=now)

    def sent_by(self, user_id: str | None) -> bool:
        return user_id is not None and user_id == self.uploaded_by_id

    def is_orphan(self, cutoff: datetime, has_links: bool) -> bool:
        """Indica se a rotina de orfaos remove o arquivo (D1 da SPEC-001).

        Foto e anexo: sem vinculo ha mais de 24 horas, em qualquer situacao (ADR-015).
        Biblioteca: so o registro em quarentena cujo conteudo nunca chegou, sem
        verificacao pedida e criado ha mais de 24 horas; o arquivo liberado nao e orfao.
        """

        if self.status is FileStatus.REMOVED:
            return False
        if self.purpose is FilePurpose.GENERAL:
            return self.awaiting_verification and self.uploaded_at < cutoff
        return not has_links and self.unlinked_at < cutoff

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

    def verified_and_sent_to_scan(self, size_bytes: int, now: datetime) -> FileRecord:
        """Documento ou audio aprovado na validacao propria, e a varredura foi pedida.

        O conteudo nao e reescrito (ADR-053, item 4): o tipo continua o declarado, e o
        tamanho passa a ser o da copia verificada.
        """

        return replace(self, size_bytes=size_bytes, scan_requested_at=now, updated_at=now)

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
