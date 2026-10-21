"""Erros de aplicacao das operacoes de arquivo.

Cada erro corresponde a um codigo do catalogo do ADR-019 e e convertido em resposta
HTTP pela camada de API.
"""

from __future__ import annotations


class PermissionDeniedError(Exception):
    """O usuario nao possui a permissao exigida (HTTP 403, `FORBIDDEN`)."""

    def __init__(self, required_permission: str) -> None:
        super().__init__(required_permission)
        self.required_permission = required_permission


class StoredFileNotFoundError(Exception):
    """Arquivo inexistente ou, quando nao ha conteudo a servir, removido.

    HTTP 404, `FILE_NOT_FOUND`.
    """


class FileInQuarantineError(Exception):
    """Arquivo em verificacao: nenhum acesso de leitura e emitido (ADR-023).

    HTTP 409, `FILE_IN_QUARANTINE`.
    """


class FileContentNotReceivedError(Exception):
    """O registro existe, mas o binario ainda nao chegou ao armazenamento."""


class ImageNotConvertibleError(Exception):
    """O conteudo recebido nao pode ser lido como imagem para a conversao."""
