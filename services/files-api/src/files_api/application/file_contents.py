"""Onde fica o conteudo de cada arquivo: bucket de quarentena e bucket de liberados.

O envio do cliente cai no bucket de quarentena, e so o conteudo verificado e aprovado
chega ao bucket de liberados, de onde as URLs de leitura sao emitidas. Assim um erro na
checagem de situacao nao basta para servir conteudo nao verificado: ele nem esta no
bucket de leitura.

Dentro da quarentena ha duas chaves por arquivo:

- `storage_key`, onde o cliente grava pela URL assinada de escrita;
- `reprocessed_key(storage_key)`, com o conteudo verificado, que e o que vai a
  varredura e, se aprovado, para o bucket de liberados: o JPEG reprocessado da imagem
  ou a copia dos bytes aprovados do documento e do audio, sem reescrita (ADR-053,
  item 4; SPEC-001, R5).

A URL de escrita so alcanca a primeira chave. Um novo envio com a mesma URL, depois
da verificacao, nao altera o conteudo que foi varrido nem o que e servido.
"""

from __future__ import annotations

from files_api.application.errors import FileContentNotReceivedError
from files_api.application.ports.object_storage import ObjectStorage
from files_api.domain.file import FileContentType

REPROCESSED_SUFFIX = ".reprocessado"


def reprocessed_key(storage_key: str) -> str:
    return f"{storage_key}{REPROCESSED_SUFFIX}"


class FileContents:
    """Le, grava, publica e remove o conteudo dos arquivos nos dois buckets."""

    def __init__(self, quarantine: ObjectStorage, released: ObjectStorage) -> None:
        self._quarantine = quarantine
        self._released = released

    def read_upload(self, storage_key: str) -> bytes | None:
        """Conteudo enviado pelo cliente, ou `None` se o envio nao terminou."""

        return self._quarantine.read(storage_key)

    def upload_received(self, storage_key: str) -> bool:
        """Indica se o envio do cliente chegou, sem ler o conteudo."""

        return self._quarantine.exists(storage_key)

    def write_verified(
        self,
        storage_key: str,
        content: bytes,
        content_type: FileContentType,
    ) -> None:
        self._quarantine.write(reprocessed_key(storage_key), content, content_type.value)

    def publish(self, storage_key: str, content_type: FileContentType) -> None:
        """Copia o conteudo verificado para o bucket de liberados.

        Sem conteudo verificado, nada e publicado e o erro sobe: o arquivo continua
        em quarentena e e removido quando o prazo da varredura vencer.
        """

        content = self._quarantine.read(reprocessed_key(storage_key))
        if content is None:
            raise FileContentNotReceivedError
        self._released.write(storage_key, content, content_type.value)

    def discard_quarantine(self, storage_key: str) -> None:
        """Remove o envio original e o reprocessado do bucket de quarentena."""

        self._quarantine.delete(storage_key)
        self._quarantine.delete(reprocessed_key(storage_key))

    def delete(self, storage_key: str) -> None:
        """Remove todo o conteudo do arquivo, nos dois buckets.

        Atende a rotina de orfaos, que remove arquivo em qualquer situacao.
        """

        self.discard_quarantine(storage_key)
        self._released.delete(storage_key)
