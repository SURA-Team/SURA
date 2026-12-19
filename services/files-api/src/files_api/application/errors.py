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


# --- Pastas e acesso (SPEC-002; ADR-054 e ADR-019) ---


class FolderNotFoundError(Exception):
    """Pasta inexistente ou excluida (HTTP 404, `FOLDER_NOT_FOUND`)."""


class FolderAccessDeniedError(Exception):
    """Tem a permissao `files.*` da acao, mas nao o acesso exigido na pasta.

    HTTP 403, `FOLDER_ACCESS_DENIED`, com `details.reason` e sem `requiredPermission`
    (ADR-019, segunda excecao do "Detalhe do 403").
    """

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class FolderNameAlreadyExistsError(Exception):
    """Ja existe pasta com o nome no mesmo nivel (HTTP 409, FR-023)."""


class FolderNotEmptyError(Exception):
    """A pasta tem subpastas ou arquivos (HTTP 409, `FOLDER_NOT_EMPTY`, FR-017)."""

    def __init__(self, has_files: bool, has_subfolders: bool) -> None:
        super().__init__(has_files, has_subfolders)
        self.has_files = has_files
        self.has_subfolders = has_subfolders


class AccessGrantAlreadyExistsError(Exception):
    """Ja existe concessao vigente com o mesmo tipo e destino (HTTP 409)."""


class EmergencyAccessAlreadyOpenError(Exception):
    """O mesmo `admin` ja tem acesso de emergencia vigente na pasta (HTTP 409)."""

    def __init__(self, emergency_id: str) -> None:
        super().__init__(emergency_id)
        self.emergency_id = emergency_id


class EmergencyAccessNotFoundError(Exception):
    """Acesso de emergencia inexistente na pasta (HTTP 404)."""


class AccessSourceUnavailableError(Exception):
    """Usuarios ou Estrutura Organizacional nao respondeu e a decisao dependia dele.

    HTTP 503, `SERVICE_UNAVAILABLE`: nada e concedido nem alterado (ADR-007).
    """
