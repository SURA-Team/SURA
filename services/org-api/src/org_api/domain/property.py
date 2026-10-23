"""Entidade Propriedade do dominio de Estrutura Organizacional."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from enum import Enum

from org_api.domain.brazilian_states import find_state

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
    """Dados editaveis da propriedade, informados no cadastro e na edicao."""

    name: str
    document: str
    type: PropertyType
    status: PropertyStatus
    state_code: str
    city: str
    zip_code: str
    address_line: str
    manager_id: str | None = None
    phone: str | None = None
    email: str | None = None
    notes: str | None = None
    photo_file_id: str | None = None
    photo_description: str | None = None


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
    manager_id: str | None = None
    phone: str | None = None
    email: str | None = None
    notes: str | None = None
    photo_file_id: str | None = None
    photo_description: str | None = None

    def apply_to(self, current: PropertyData) -> PropertyData:
        """Retorna os dados editados, preservando o tipo e, se omitida, a situacao atuais."""

        values = asdict(self)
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
        """Retorna a propriedade inativa e sem responsavel; recusa quando ela ja esta inativa.

        A inativacao encerra a responsabilidade da propriedade (`RN-ORG-21`): o
        `manager_id` deixa de existir no cadastro, e o historico do encerramento fica na
        auditoria (`RN-ORG-23`). A reativacao exige um responsavel novo (`RN-ORG-31`).
        """

        if self.is_inactive:
            raise PropertyAlreadyInactiveError

        return self.with_data(
            replace(self.data, status=PropertyStatus.INACTIVE, manager_id=None),
            updated_at=updated_at,
        )

    def activate(self, manager_id: str, updated_at: datetime | None = None) -> Property:
        """Retorna a propriedade reativada, sempre `active`, com o responsavel informado.

        Recusa a propriedade que nao esta inativa. O responsavel vem da reativacao
        (`RN-ORG-31`): o anterior nao e restaurado (`RN-ORG-21` e `RN-ORG-27`). Os demais
        dados ficam como estavam; vinculos, responsabilidades e convites encerrados na
        inativacao nao pertencem a este cadastro e nao voltam (`RN-ORG-27` a `RN-ORG-29`).
        """

        if not self.is_inactive:
            raise PropertyNotInactiveError

        return self.with_data(
            replace(self.data, status=PropertyStatus.ACTIVE, manager_id=manager_id),
            updated_at=updated_at,
        )
