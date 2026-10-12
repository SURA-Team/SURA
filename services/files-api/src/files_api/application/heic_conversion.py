"""Conversao do HEIC recebido para JPEG (ADR-015).

PENDENTE: o gatilho da conversao. O binario vai direto ao armazenamento (ADR-015), e
nenhum documento aprovado define como o servico sabe que o envio terminou. Alem
disso, o ADR-023 passou a conversao para dentro da verificacao da quarentena
(TASK-ARQ-002). Este caso de uso entrega a etapa de conversao pronta para ser chamada
pelo gatilho que for decidido; o conflito esta registrado no pull request da
TASK-ARQ-001.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from files_api.application.errors import (
    FileContentNotReceivedError,
    StoredFileNotFoundError,
)
from files_api.application.file_service import utc_now
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.image_converter import ImageConverter
from files_api.application.ports.object_storage import ObjectStorage
from files_api.domain.file import FileContentType, FileRecord, FileStatus


class HeicConversion:
    """Substitui o HEIC pelo JPEG convertido, na mesma chave do armazenamento."""

    def __init__(
        self,
        repository: FileRepository,
        storage: ObjectStorage,
        converter: ImageConverter,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._repository = repository
        self._storage = storage
        self._converter = converter
        self._clock = clock

    def convert(self, file_id: str) -> FileRecord:
        """Converte o arquivo, se for HEIC, e devolve o registro atualizado.

        Arquivo de outro tipo volta sem alteracao. Conteudo que nao pode ser lido como
        imagem levanta `ImageNotConvertibleError`; o tratamento dele (remocao, com erro
        ao consumidor) e da quarentena do ADR-023.
        """

        record = self._repository.get_by_id(file_id)
        if record is None or record.status is FileStatus.REMOVED:
            raise StoredFileNotFoundError

        if record.content_type is not FileContentType.HEIC:
            return record

        content = self._storage.read(record.storage_key)
        if content is None:
            raise FileContentNotReceivedError

        jpeg = self._converter.to_jpeg(content)
        # Mesma chave: o JPEG substitui o HEIC, e o original nao permanece (ADR-015).
        # Se a gravacao do registro falhar depois, repetir a conversao e seguro: o
        # conversor tambem le o JPEG ja gravado.
        self._storage.write(record.storage_key, jpeg, FileContentType.JPEG.value)

        converted = record.converted_to_jpeg(len(jpeg), self._clock())
        self._repository.save(converted)
        return converted
