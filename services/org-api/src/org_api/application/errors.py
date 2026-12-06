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


class DependencyForbiddenError(Exception):
    """O Servico de Usuarios recusou a consulta com 403 `FORBIDDEN`, por permissao ou por
    escopo, para o token de quem fez a requisicao.

    Vem como causa (`__cause__`) do erro de indisponibilidade do port: nas operacoes que
    dependem da consulta, `raise_forbidden_from` a devolve como 403, com a permissao exigida
    recebida, e nao como 503 (SPEC-020, D6; DEC-016, q3). Nos dados opcionais, como as
    contagens da listagem, continua valendo a ausencia do dado.
    """

    def __init__(self, required_permission: str) -> None:
        super().__init__(required_permission)
        self.required_permission = required_permission


def raise_forbidden_from(exc: BaseException) -> None:
    """Lanca PermissionDeniedError se a indisponibilidade foi um 403 do Servico de Usuarios."""

    cause = exc.__cause__
    if isinstance(cause, DependencyForbiddenError):
        raise PermissionDeniedError(cause.required_permission) from exc


class PropertyNotFoundError(Exception):
    """Propriedade inexistente (HTTP 404, `PROPERTY_NOT_FOUND`)."""


class PropertyAlreadyExistsError(Exception):
    """CNPJ ja cadastrado em outra propriedade (HTTP 409, `PROPERTY_ALREADY_EXISTS`)."""


class CompanyNotFoundError(Exception):
    """Empresa do CNPJ nao encontrada automaticamente, inclusive com a BrasilAPI sem resposta
    ou com o circuito aberto (HTTP 404, `COMPANY_NOT_FOUND`, ADR-033)."""


class AddressNotFoundError(Exception):
    """Endereco do CEP nao encontrado automaticamente, inclusive com o ViaCEP sem resposta ou
    com o circuito aberto (HTTP 404, `ADDRESS_NOT_FOUND`, ADR-027; SPEC-005, D4)."""


class PropertyHasLinkedUsersError(Exception):
    """A propriedade possui usuarios com vinculo ativo (HTTP 409,
    `PROPERTY_HAS_LINKED_USERS`, com `details.linkedUsersCount`)."""

    def __init__(self, linked_users_count: int) -> None:
        super().__init__(linked_users_count)
        self.linked_users_count = linked_users_count


class PropertyManagerNotEligibleError(Exception):
    """O `managerId` informado nao e candidato a responsavel de propriedade: nao esta na
    lista de `listPropertyManagerCandidates` do Servico de Usuarios (HTTP 400,
    `VALIDATION_ERROR` no campo `managerId`; o contrato nao tem codigo proprio)."""


class PropertyManagerRequiredError(Exception):
    """A edicao de uma propriedade que nao esta inativa veio sem `managerId` (HTTP 400,
    `VALIDATION_ERROR` no campo `managerId`, TASK-ORG-056)."""


class PropertyManagerNotAllowedError(Exception):
    """A edicao de uma propriedade inativa veio com `managerId` (HTTP 400,
    `VALIDATION_ERROR` no campo `managerId`): a propriedade inativa fica sem responsavel,
    e para definir um e preciso reativa-la (decisao de Eduardo Kipper de 2026-11-06,
    TASK-ORG-056)."""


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


class InvalidJobTitleParentError(Exception):
    """O cargo superior informado nao existe, esta inativo ou e o proprio cargo (HTTP 400,
    `VALIDATION_ERROR` no campo `parentJobTitleId`; ADR-030)."""


class JobTitleHierarchyCycleError(Exception):
    """O cargo superior informado esta abaixo do cargo na arvore e formaria ciclo
    (HTTP 409, `JOB_TITLE_HIERARCHY_CYCLE`; ADR-030)."""


class JobTitleHasActiveSubordinatesError(Exception):
    """O cargo tem cargos inferiores ativos e nao pode ser inativado (HTTP 409,
    `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, com `details.subordinatesCount`; ADR-030)."""

    def __init__(self, subordinates_count: int) -> None:
        super().__init__(subordinates_count)
        self.subordinates_count = subordinates_count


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
