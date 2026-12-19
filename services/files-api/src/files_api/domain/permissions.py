"""Catalogo das permissoes declaradas pelo Servico de Arquivos.

Cada servico declara em codigo as proprias permissoes (ADR-007). Os codigos seguem o
`x-sura-permissao` das operacoes do contrato de Arquivos.
"""

from __future__ import annotations

from dataclasses import dataclass

from files_api.domain.file import FilePurpose

FILES_CREATE = "files.files.create"
FILES_READ = "files.files.read"
# Anexo do Chat, sem acesso a biblioteca nem as pastas (ADR-054, item 4; SPEC-001, R14).
FILES_CHAT_ATTACHMENTS_CREATE = "files.chatAttachments.create"
# Diretoria: acesso a todas as pastas, sem escopo (SPEC-002, FR-004; ADR-054, item 4).
FILES_FOLDERS_READ_ALL = "files.folders.readAll"

PERMISSION_CATALOG: tuple[str, ...] = (
    FILES_CREATE,
    FILES_READ,
    FILES_CHAT_ATTACHMENTS_CREATE,
    FILES_FOLDERS_READ_ALL,
)

# Descricao de cada permissao no registro do catalogo (`registerPermissionCatalog`,
# TASK-ARQ-006): o texto da descricao geral do contrato de Arquivos.
PERMISSION_DESCRIPTIONS: dict[str, str] = {
    FILES_CREATE: (
        "Criar o registro de um arquivo da biblioteca e das fotos e obter a URL de escrita"
    ),
    FILES_READ: "Consultar e buscar arquivos e obter o acesso de leitura",
    FILES_CHAT_ATTACHMENTS_CREATE: (
        "Criar o registro de um anexo do Chat e obter a URL de escrita"
    ),
    FILES_FOLDERS_READ_ALL: "Acessar as pastas de todas as unidades (Diretoria)",
}

# Escopos aceitos por permissao no registro do catalogo. Arquivos nao tem matriz de
# permissoes e o contrato nao define escopos; por decisao de Eduardo Kipper em
# 2026-10-22 (TASK-ARQ-006), as duas sao registradas sem escopo, e o servico continua
# recusando permissao condicional (fail closed, `Principal.has_unrestricted`).
PERMISSION_ALLOWED_SCOPES: dict[str, tuple[str, ...]] = {
    FILES_CREATE: (),
    FILES_READ: (),
    FILES_CHAT_ATTACHMENTS_CREATE: (),
    FILES_FOLDERS_READ_ALL: (),
}

# Permissoes que o `admin` nao recebe pelo acesso implicito (`includedInAdmin: false`
# no catalogo; pesquisa, R3): o `admin` nao acessa o conteudo das pastas pelo perfil
# (ADR-054, item 5). As demais vao com o padrao, verdadeiro.
PERMISSIONS_EXCLUDED_FROM_ADMIN: frozenset[str] = frozenset({FILES_FOLDERS_READ_ALL})


def create_permission_for(purpose: FilePurpose) -> str:
    """Permissao de `createFile` para a finalidade (ADR-054, item 4).

    Vale tambem para `renewFileUploadUrl` e `completeFileUpload`, que seguem a
    finalidade do registro.
    """

    if purpose is FilePurpose.CHAT_ATTACHMENT:
        return FILES_CHAT_ATTACHMENTS_CREATE
    return FILES_CREATE


@dataclass(frozen=True, slots=True)
class GrantedPermission:
    """Permissao efetiva do usuario, irrestrita ou condicional a um escopo."""

    code: str
    scope: str | None = None


@dataclass(frozen=True, slots=True)
class Principal:
    """Usuario autenticado e suas permissoes efetivas, resolvidas pela Auth API."""

    user_id: str | None
    permissions: tuple[GrantedPermission, ...]

    def has_unrestricted(self, code: str) -> bool:
        """Indica se o usuario possui a permissao sem restricao de escopo.

        A avaliacao de escopo do ADR-007 ainda nao foi implementada neste servico. Ate
        la, uma permissao condicional nao autoriza a operacao, em modo fail closed.
        """

        return any(
            permission.code == code and permission.scope is None
            for permission in self.permissions
        )
