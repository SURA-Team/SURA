"""Erros de aplicacao do Servico de Gerenciamento de Tarefas.

Cada erro vira uma resposta do contrato de Gerenciamento de Tarefas em `api/errors.py`.
Por enquanto so a dependencia indisponivel, usada pelos clientes internos (SPEC-035,
T003); os erros de validacao, de tarefa nao encontrada e de permissao entram na T018.
"""

from __future__ import annotations


class DependencyUnavailableError(Exception):
    """Um servico de que a operacao depende nao respondeu (HTTP 503, fail closed)."""

    def __init__(self, dependency: str) -> None:
        super().__init__(dependency)
        self.dependency = dependency
