"""Erros de aplicacao das operacoes de propriedade.

Cada erro corresponde a um codigo do catalogo do ADR-019 e e convertido em resposta
HTTP pela camada de API.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, ClassVar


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


class OperationBlockedError(Exception):
    """Recusa por impedimento (HTTP 409, ADR-052 e SPEC-010, D6 e D9).

    `details` vai para a resposta como esta: na raiz, o que bloqueia; em `effects`, o que
    seria cancelado ou reorganizado, sem bloquear. Quem recusa o monta com `impact_details`,
    com as contagens de valor zero. `code` e o codigo do 409, tambem usado na avaliacao da
    operacao (`OperationImpact`).
    """

    code: ClassVar[str]

    def __init__(self, details: Mapping[str, Any]) -> None:
        super().__init__(details)
        self.details = dict(details)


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


class PropertyHasLinkedUsersError(OperationBlockedError):
    """A propriedade possui usuarios com vinculo ativo (HTTP 409,
    `PROPERTY_HAS_LINKED_USERS`, com `details.linkedUsersCount`)."""

    code = "PROPERTY_HAS_LINKED_USERS"


class DependencyUnavailableError(Exception):
    """Uma dependencia necessaria a operacao nao respondeu (HTTP 503, `SERVICE_UNAVAILABLE`)."""


class StructureConfirmationError(Exception):
    """A gravacao falhou depois de o Servico de Usuarios cancelar os convites (HTTP 500,
    `INTERNAL_ERROR`; SPEC-010, D1 e D13)."""


class JobTitleNotFoundError(Exception):
    """Cargo inexistente (HTTP 404, `JOB_TITLE_NOT_FOUND`)."""


class JobTitleAlreadyExistsError(Exception):
    """Nome ja usado por outro cargo, em qualquer setor (HTTP 409,
    `JOB_TITLE_ALREADY_EXISTS`; `RN-ORG-78` e `RN-ORG-81`)."""


class JobTitleInUseError(OperationBlockedError):
    """O cargo consta da lista de cargos de algum setor ou tem ocupantes e nao pode ser
    excluido (HTTP 409, `JOB_TITLE_IN_USE`); para tira-lo de uso, inativa-se o cargo.
    `details` traz `sectorsCount` e `linkedUsersCount`, sem `effects`."""

    code = "JOB_TITLE_IN_USE"


class JobTitleHasLinkedUsersError(OperationBlockedError):
    """O cargo tem ocupantes ativos e nao pode ser inativado (HTTP 409,
    `JOB_TITLE_HAS_LINKED_USERS`; `RN-ORG-84`). Os convites pendentes e os cargos inferiores
    nao bloqueiam e vem em `details.effects` (ADR-052)."""

    code = "JOB_TITLE_HAS_LINKED_USERS"


class SectorJobTitleRemovalBlockedError(OperationBlockedError):
    """A lista retira do setor um cargo com ocupantes ativos nele (HTTP 409,
    `JOB_TITLE_HAS_LINKED_USERS`; `RN-ORG-203` e ADR-052). `details.jobTitles` traz os cargos
    que impediram a retirada, com as contagens do setor."""

    code = "JOB_TITLE_HAS_LINKED_USERS"


class InvalidJobTitleParentError(Exception):
    """O cargo superior informado nao existe, esta inativo ou e o proprio cargo (HTTP 400,
    `VALIDATION_ERROR` no campo `parentJobTitleId`; ADR-030)."""


class JobTitleHierarchyCycleError(Exception):
    """O cargo superior informado esta abaixo do cargo na arvore e formaria ciclo
    (HTTP 409, `JOB_TITLE_HIERARCHY_CYCLE`; ADR-030)."""


class SectorAlreadyExistsError(Exception):
    """Nome de setor ja usado, ignorando caixa e acento (HTTP 409,
    `SECTOR_ALREADY_EXISTS`)."""


class SectorNotFoundError(Exception):
    """Setor inexistente (HTTP 404, `SECTOR_NOT_FOUND`)."""


class SectorHasLinkedUsersError(OperationBlockedError):
    """O setor esta vinculado a tipo de propriedade e nao pode ser inativado (HTTP 409,
    `SECTOR_HAS_LINKED_USERS`, com `details.propertyTypes`; `RN-ORG-61` e ADR-052)."""

    code = "SECTOR_HAS_LINKED_USERS"


class ExportLimitExceededError(Exception):
    """O filtro da exportacao traz mais itens que o teto (HTTP 400, `VALIDATION_ERROR`, com
    `details.reason` `export_limit_exceeded`; SPEC-012, D9)."""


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


class SectorsNotListedError(Exception):
    """A consulta previa pede a retirada de setor que nao esta na lista atual do tipo (HTTP
    400, `VALIDATION_ERROR` no campo `sectorId`; SPEC-010, D6)."""


class JobTitlesNotListedError(Exception):
    """A consulta previa pede a retirada de cargo que nao esta na lista atual do setor (HTTP
    400, `VALIDATION_ERROR` no campo `jobTitleId`; SPEC-010, D6)."""


class PropertyTypeSectorRemovalBlockedError(OperationBlockedError):
    """A lista retira setor com usuarios ativos em propriedade do tipo (HTTP 409,
    `SECTOR_HAS_LINKED_USERS`, ADR-017 e ADR-052).

    `details` informa os setores bloqueados e, por setor, as propriedades e as contagens. Os
    convites pendentes nao bloqueiam e vem em `effects`.
    """

    code = "SECTOR_HAS_LINKED_USERS"
