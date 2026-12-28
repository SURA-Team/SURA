"""Erros da aplicacao do tasks-api, convertidos em HTTP por `api/errors.py`."""

from __future__ import annotations


class InvalidFieldError(Exception):
    """Campo recusado (HTTP 400 `VALIDATION_ERROR`); informa o campo, nunca o valor.

    `reason` vai em `details.reason` quando o contrato o preve, como
    `assignee_not_eligible` (D5).
    """

    def __init__(self, field: str, reason: str | None = None) -> None:
        super().__init__(f"Campo invalido: {field}")
        self.field = field
        self.reason = reason


class TaskNotFoundError(Exception):
    """Tarefa inexistente, excluida ou que quem pede nao ve (HTTP 404 `TASK_NOT_FOUND`, D4)."""


class TaskActionNotAllowedError(Exception):
    """Quem pede ve a tarefa, mas a acao nao cabe ao papel dele ou ao estado dela
    (HTTP 409 `TASK_ACTION_NOT_ALLOWED`, SPEC-036, D8)."""


class TeamNotManagerError(Exception):
    """Quem pede o painel, as tarefas de uma pessoa ou a busca com `scope = team` nao e
    gestor organizacional de ninguem (HTTP 403 `TASK_TEAM_NOT_MANAGER`, ADR-061, item 4;
    SPEC-038, D6; SPEC-039, D3)."""


class PreconditionRequiredError(Exception):
    """A operacao exige o header `If-Match` (HTTP 428 `PRECONDITION_REQUIRED`, ADR-017)."""


class PreconditionFailedError(Exception):
    """A versao informada nao e a atual (HTTP 412 `PRECONDITION_FAILED`, ADR-017)."""


class PermissionDeniedError(Exception):
    """O usuario nao tem a permissao da operacao (HTTP 403 `FORBIDDEN`, ADR-019)."""

    def __init__(self, required_permission: str) -> None:
        super().__init__(f"Permissao necessaria: {required_permission}")
        self.required_permission = required_permission


class DependencyUnavailableError(Exception):
    """Servico dependente indisponivel ou com resposta inesperada (HTTP 503)."""

    def __init__(self, dependency: str) -> None:
        super().__init__(f"Dependencia indisponivel: {dependency}")
        self.dependency = dependency
