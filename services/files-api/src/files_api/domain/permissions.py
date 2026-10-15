"""Catalogo das permissoes declaradas pelo Servico de Arquivos.

Cada servico declara em codigo as proprias permissoes (ADR-007). Os codigos seguem o
`x-sura-permissao` das operacoes do contrato de Arquivos.
"""

from __future__ import annotations

from dataclasses import dataclass

FILES_CREATE = "files.files.create"
FILES_READ = "files.files.read"

PERMISSION_CATALOG: tuple[str, ...] = (
    FILES_CREATE,
    FILES_READ,
)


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
