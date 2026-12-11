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
    """O registro existe, mas o binario ainda nao chegou ao armazenamento.

    Em `completeFileUpload`, HTTP 409, `FILE_CONTENT_NOT_RECEIVED` (SPEC-001).
    """


class FileUploadClosedError(Exception):
    """O envio do registro ja foi encerrado: a verificacao comecou, ou o arquivo foi
    liberado ou removido (`renewFileUploadUrl`, SPEC-001).

    HTTP 409, `FILE_UPLOAD_CLOSED`.
    """


class InvalidFileInputError(Exception):
    """Detalhe do envio recusado pela politica da finalidade (SPEC-001).

    HTTP 400, `VALIDATION_ERROR`, com o campo recusado em `details.field` e sem o valor
    recebido (ADR-011).
    """

    def __init__(self, field: str) -> None:
        super().__init__(field)
        self.field = field


class ImageNotConvertibleError(Exception):
    """O conteudo recebido nao pode ser lido como imagem para a conversao."""
