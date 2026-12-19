"""Permissoes declaradas pelo Servico de Gerenciamento de Tarefas e o usuario autenticado.

Cada servico declara em codigo as proprias permissoes (ADR-007) e as registra no Servico
de Usuarios na implantacao (ADR-030). O catalogo `tasks` tem tres permissoes, sem escopo,
concedidas a todos os perfis (D3 da SPEC-035, D2 da SPEC-036 e ADR-047). Os textos seguem a
descricao do contrato de Gerenciamento de Tarefas.
"""

from __future__ import annotations

from dataclasses import dataclass

CATALOG = "tasks"

# Criar lembrete e tarefa e listar os colegas para a escolha (`createTask` e
# `listAssigneeOptions`).
TASKS_CREATE = "tasks.tasks.create"
# Consultar as proprias tarefas (`getTask`).
TASKS_READ = "tasks.tasks.read"
# Alterar as proprias tarefas; quem faz cada alteracao e o papel na tarefa que diz
# (`domain/task_actions.py`).
TASKS_UPDATE = "tasks.tasks.update"

PERMISSION_CATALOG: tuple[str, ...] = (TASKS_CREATE, TASKS_READ, TASKS_UPDATE)

PERMISSION_DESCRIPTIONS: dict[str, str] = {
    TASKS_CREATE: "Criar lembrete e tarefa e listar os colegas para a escolha",
    TASKS_READ: "Consultar as próprias tarefas",
    TASKS_UPDATE: "Alterar as próprias tarefas",
}

# Nenhuma permissao do catalogo `tasks` aceita escopo (D3): a regra da mesma propriedade
# e fixa (DEC-023 q1).
PERMISSION_ALLOWED_SCOPES: dict[str, tuple[str, ...]] = {code: () for code in PERMISSION_CATALOG}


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

        As permissoes de Tarefas nao aceitam escopo; uma concessao condicional, se
        existir, nao autoriza a operacao (fail closed).
        """

        return any(
            permission.code == code and permission.scope is None
            for permission in self.permissions
        )
