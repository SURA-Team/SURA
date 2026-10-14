"""Erros de aplicacao das operacoes de propriedade.

Cada erro corresponde a um codigo do catalogo do ADR-019 e e convertido em resposta
HTTP pela camada de API.
"""

from __future__ import annotations


class PermissionDeniedError(Exception):
    """O usuario nao possui a permissao exigida (HTTP 403, `FORBIDDEN`)."""

    def __init__(self, required_permission: str) -> None:
        super().__init__(required_permission)
        self.required_permission = required_permission


class PropertyNotFoundError(Exception):
    """Propriedade inexistente (HTTP 404, `PROPERTY_NOT_FOUND`)."""


class PropertyAlreadyExistsError(Exception):
    """CNPJ ja cadastrado em outra propriedade (HTTP 409, `PROPERTY_ALREADY_EXISTS`)."""


class InvalidStatusChangeError(Exception):
    """A edicao tentou entrar ou sair de `inactive`, que tem rota propria (HTTP 400 em `status`)."""


class PropertyHasLinkedUsersError(Exception):
    """A propriedade possui usuarios com vinculo ativo (HTTP 409,
    `PROPERTY_HAS_LINKED_USERS`, com `details.linkedUsersCount`)."""

    def __init__(self, linked_users_count: int) -> None:
        super().__init__(linked_users_count)
        self.linked_users_count = linked_users_count


class DependencyUnavailableError(Exception):
    """Uma dependencia necessaria a operacao nao respondeu (HTTP 503, `SERVICE_UNAVAILABLE`)."""


class JobTitleNotFoundError(Exception):
    """Cargo inexistente (HTTP 404, `JOB_TITLE_NOT_FOUND`)."""


class JobTitleAlreadyExistsError(Exception):
    """Nome ja usado por outro cargo, em qualquer setor (HTTP 409,
    `JOB_TITLE_ALREADY_EXISTS`; `RN-ORG-78` e `RN-ORG-81`)."""


class JobTitleInUseError(Exception):
    """O cargo consta da lista de cargos de algum setor ou tem ocupantes e nao pode ser
    excluido (HTTP 409, `JOB_TITLE_IN_USE`); para tira-lo de uso, inativa-se o cargo."""

    def __init__(self, sectors_count: int, linked_users_count: int) -> None:
        super().__init__(sectors_count, linked_users_count)
        self.sectors_count = sectors_count
        self.linked_users_count = linked_users_count


class JobTitleHasLinkedUsersError(Exception):
    """O cargo tem ocupantes ativos ou convites pendentes e nao pode ser inativado
    (HTTP 409, `JOB_TITLE_HAS_LINKED_USERS`; `RN-ORG-84` e `RN-ORG-100`)."""

    def __init__(self, linked_users_count: int, pending_invitations_count: int) -> None:
        super().__init__(linked_users_count, pending_invitations_count)
        self.linked_users_count = linked_users_count
        self.pending_invitations_count = pending_invitations_count
