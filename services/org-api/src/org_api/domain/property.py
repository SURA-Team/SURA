"""Entidade Propriedade do dominio de Estrutura Organizacional."""

from __future__ import annotations

from dataclasses import dataclass, fields, replace
from datetime import UTC, datetime
from enum import Enum

from org_api.domain.brazilian_states import find_state
from org_api.domain.property_managers import (
    PropertyManagerAssignment,
    primary_manager,
)

PROPERTY_CODE_PREFIX = "PRO"


def format_property_code(number: int) -> str:
    """Monta o codigo interno a partir do numero da sequencia, como `PRO-0001`.

    Acima de 9999 a numeracao continua com mais digitos, sem alterar os codigos
    anteriores (`RN-ORG-02`).
    """

    return f"{PROPERTY_CODE_PREFIX}-{number:04d}"


class PropertyType(str, Enum):
    """Tipos de propriedade do contrato (`PropertyType`)."""

    HOTEL = "hotel"
    HEADQUARTERS = "headquarters"


class PropertyStatus(str, Enum):
    """Situacoes de propriedade do contrato (`PropertyStatus`)."""

    ACTIVE = "active"
    IMPLEMENTATION = "implementation"
    INACTIVE = "inactive"


class PropertyAlreadyInactiveError(Exception):
    """A propriedade ja esta inativa e nao pode ser inativada de novo."""


class PropertyNotInactiveError(Exception):
    """A propriedade nao esta inativa (`active` ou `implementation`) e nao pode ser
    reativada (HTTP 409, `PROPERTY_NOT_INACTIVE`)."""


@dataclass(frozen=True, slots=True)
class PropertyData:
    """Dados editaveis da propriedade, informados no cadastro e na edicao.

    `managers` e a lista de responsaveis: de 1 a 5, com um principal, na propriedade ativa,
    e vazia na inativa (SPEC-013, ADR-040). As regras ficam em `property_managers`.
    """

    name: str
    document: str
    type: PropertyType
    status: PropertyStatus
    state_code: str
    city: str
    zip_code: str
    address_line: str
    managers: tuple[PropertyManagerAssignment, ...] = ()
    phone: str | None = None
    email: str | None = None
    notes: str | None = None
    photo_file_id: str | None = None
    photo_description: str | None = None

    @property
    def primary_manager_id(self) -> str | None:
        """Identificador do responsavel principal, ou None sem responsaveis."""

        primary = primary_manager(self.managers)
        return primary.user_id if primary is not None else None


@dataclass(frozen=True, slots=True)
class PropertyUpdate:
    """Dados aceitos na edicao: os de PropertyData, exceto o tipo, que e imutavel
    porque os setores da propriedade sao os do seu tipo (ADR-017)."""

    name: str
    document: str
    status: PropertyStatus | None
    state_code: str
    city: str
    zip_code: str
    address_line: str
    # Lista final de responsaveis; vazia quando o corpo veio sem `managers` (SPEC-013).
    managers: tuple[PropertyManagerAssignment, ...] = ()
    phone: str | None = None
    email: str | None = None
    notes: str | None = None
    photo_file_id: str | None = None
    photo_description: str | None = None

    def apply_to(self, current: PropertyData) -> PropertyData:
        """Retorna os dados editados, preservando o tipo e, se omitida, a situacao atuais."""

        # Campo a campo, e nao com `asdict`, para a lista de responsaveis continuar como
        # objetos de dominio.
        values = {field.name: getattr(self, field.name) for field in fields(self)}
        if self.status is None:
            values["status"] = current.status

        return PropertyData(type=current.type, **values)


@dataclass(frozen=True, slots=True)
class Property:
    """Propriedade da Rede Andrade, como hotel ou sede.

    Nao existe exclusao de propriedade em producao (`RN-ORG-11`): o fim do ciclo de
    vida e a inativacao, e a propriedade inativa continua consultavel.
    """

    property_id: str
    # Codigo interno gerado no cadastro; nao muda na edicao nem na inativacao (`RN-ORG-02`).
    code: str
    data: PropertyData
    created_at: datetime
    updated_at: datetime
    # Versao inteira do controle otimista (ADR-017): comeca em 1 e sobe a cada escrita.
    version: int = 1

    @property
    def document(self) -> str:
        return self.data.document

    @property
    def status(self) -> PropertyStatus:
        return self.data.status

    @property
    def state_name(self) -> str:
        state = find_state(self.data.state_code)
        return state.name if state is not None else ""

    @property
    def region(self) -> str:
        state = find_state(self.data.state_code)
        return state.region if state is not None else ""

    @property
    def is_inactive(self) -> bool:
        return self.data.status is PropertyStatus.INACTIVE

    @property
    def accepts_new_links(self) -> bool:
        """Indica se a propriedade pode ser escolhida em novos vinculos."""

        return not self.is_inactive

    def with_data(self, data: PropertyData, updated_at: datetime | None = None) -> Property:
        """Retorna a propriedade com os dados editaveis substituidos e a versao seguinte."""

        return replace(
            self,
            data=data,
            updated_at=updated_at or datetime.now(UTC),
            version=self.version + 1,
        )

    def inactivate(self, updated_at: datetime | None = None) -> Property:
        """Retorna a propriedade inativa e sem responsaveis; recusa quando ja esta inativa.

        A inativacao encerra todos os responsaveis da propriedade (`RN-ORG-21` e
        `RN-ORG-40`): a lista fica vazia, e o encerramento fica na auditoria (`RN-ORG-23`).
        A reativacao exige responsaveis novos (`RN-ORG-31`).
        """

        if self.is_inactive:
            raise PropertyAlreadyInactiveError

        return self.with_data(
            replace(self.data, status=PropertyStatus.INACTIVE, managers=()),
            updated_at=updated_at,
        )

    def activate(
        self,
        managers: tuple[PropertyManagerAssignment, ...],
        updated_at: datetime | None = None,
    ) -> Property:
        """Retorna a propriedade reativada, sempre `active`, com os responsaveis informados.

        Recusa a propriedade que nao esta inativa. Os responsaveis vem da reativacao, ja
        validados (`RN-ORG-31`): os anteriores nao voltam (`RN-ORG-21`, `RN-ORG-27` e
        `RN-ORG-40`). Os demais
        dados ficam como estavam; vinculos, responsabilidades e convites encerrados na
        inativacao nao pertencem a este cadastro e nao voltam (`RN-ORG-27` a `RN-ORG-29`).
        """

        if not self.is_inactive:
            raise PropertyNotInactiveError

        return self.with_data(
            replace(self.data, status=PropertyStatus.ACTIVE, managers=managers),
            updated_at=updated_at,
        )
