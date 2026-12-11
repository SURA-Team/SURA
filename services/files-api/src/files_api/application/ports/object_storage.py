"""Port de acesso aos objetos do armazenamento, usado pelas rotinas do servico.

As requisicoes dos clientes nunca passam por aqui: o envio e a leitura do binario vao
direto ao armazenamento pelas URLs assinadas (ADR-015). Este acesso serve as rotinas
internas, como a verificacao da quarentena e a limpeza de orfaos.
"""

from __future__ import annotations

from typing import Protocol


class ObjectStorage(Protocol):
    """Leitura, gravacao e remocao de objetos em um bucket."""

    def read(self, storage_key: str) -> bytes | None:
        """Conteudo do objeto, ou `None` quando ele nao existe."""
        ...

    def exists(self, storage_key: str) -> bool:
        """Indica se o objeto existe, sem ler o conteudo (`completeFileUpload`)."""
        ...

    def write(self, storage_key: str, content: bytes, content_type: str) -> None:
        """Grava o objeto, substituindo o que existir na mesma chave."""
        ...

    def delete(self, storage_key: str) -> None:
        """Remove o objeto; remover um objeto inexistente nao e erro."""
        ...


class ContentRemover(Protocol):
    """Remove todo o conteudo de um arquivo, onde quer que ele esteja guardado."""

    def delete(self, storage_key: str) -> None: ...
