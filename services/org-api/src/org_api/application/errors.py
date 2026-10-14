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


class SectorAlreadyExistsError(Exception):
    """Nome de setor ja usado, ignorando caixa e acento (HTTP 409,
    `SECTOR_ALREADY_EXISTS`)."""


class SectorNotFoundError(Exception):
    """Setor inexistente (HTTP 404, `SECTOR_NOT_FOUND`)."""


class SectorHasLinkedUsersError(Exception):
    """O setor possui vinculos ativos que impedem a inativacao (HTTP 409,
    `SECTOR_HAS_LINKED_USERS`), conforme `RN-ORG-61` a `RN-ORG-64`.

    `details` informa o que bloqueou, nos campos do exemplo do contrato.
    """

    def __init__(self, details: dict[str, object]) -> None:
        super().__init__(details)
        self.details = details


class PreconditionRequiredError(Exception):
    """A operacao exige o header `If-Match` (HTTP 428, `PRECONDITION_REQUIRED`, ADR-017)."""


class PreconditionFailedError(Exception):
    """O `If-Match` nao corresponde a versao atual (HTTP 412, `PRECONDITION_FAILED`, ADR-017)."""


class UnknownJobTitlesError(Exception):
    """Um ou mais cargos informados nao existem no catalogo (HTTP 400,
    `VALIDATION_ERROR` no campo `jobTitleIds`)."""
class UnknownSectorsError(Exception):
    """Um ou mais setores informados nao existem (HTTP 400, `VALIDATION_ERROR` no campo
    `sectorIds`); nada e aplicado."""


class PropertyTypeSectorRemovalBlockedError(Exception):
    """A lista retira setor com usuarios ativos ou convites pendentes em propriedade do
    tipo (HTTP 409, `SECTOR_HAS_LINKED_USERS`, ADR-017).

    `details` informa os setores bloqueados e, por setor, as propriedades e as contagens.
    """

    def __init__(self, details: dict[str, object]) -> None:
        super().__init__(details)
        self.details = details
