"""Schemas HTTP de propriedade, em camelCase (ADR-010) e sem campos extras (ADR-011).

A edicao nao aceita `type`, que e imutavel depois do cadastro (ADR-017). Nem o cadastro
nem a edicao aceitam `status`: a propriedade nasce Ativa e so muda de situacao por
inativar e reativar (ADR-037). Como qualquer campo desconhecido, `status` e recusado
pelo `extra="forbid"` com HTTP 400 `VALIDATION_ERROR`.
"""

from __future__ import annotations

import re
from dataclasses import fields

from pydantic import BaseModel, ConfigDict, Field, field_validator

from org_api.api.schemas.formats import Cnpj, Phone, PostalCode
from org_api.api.schemas.listing import PAGE_SIZE_MAX, SortOrder
from org_api.application.ports.listing import ListSortBy
from org_api.domain.brazilian_states import PropertyRegion, find_state
from org_api.domain.property import (
    PropertyData,
    PropertyStatus,
    PropertyType,
    PropertyUpdate,
)
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.property_sector_managers import (
    MAX_SECTOR_MANAGERS,
    SectorManagerRequest,
)
from org_api.domain.status_filter import StatusFilter

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class PropertyManagerInput(BaseModel):
    """Item de `managers` no cadastro, na edicao e na reativacao (`PropertyManagerInput`).

    `primary` omitido conta como falso; com um unico item, ele e o principal
    (`RN-ORG-35`). As regras da lista ficam no dominio (SPEC-013, research D3).
    """

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=64)
    primary: bool | None = None

    def to_domain(self) -> PropertyManagerAssignment:
        return PropertyManagerAssignment(user_id=self.id, primary=bool(self.primary))


class PropertyUpdateInput(BaseModel):
    """Corpo da edicao de propriedade: os campos do `PropertyInput`, exceto `type`.

    `managers` e obrigatorio, com ao menos um item, na propriedade que nao esta inativa,
    e a propriedade inativa fica sem responsaveis (`RN-ORG-21`), por decisao de Eduardo
    Kipper de 2026-11-05. Por isso o campo e opcional aqui, e a edicao confere a ausencia
    conforme a situacao atual da propriedade. Na propriedade inativa, `managers` com itens
    e recusado (decisao de 2026-11-06). `managerId` deixou de ser aceito e, como todo
    campo desconhecido, e recusado com HTTP 400 (SPEC-013, ADR-040).
    """

    model_config = ConfigDict(extra="forbid")

    # Os limites de tamanho acompanham as colunas da tabela properties, para que um
    # valor longo demais seja recusado com HTTP 400, e nao no banco.
    name: str = Field(min_length=1, max_length=255)
    # Aceita mascara e letras minusculas; gravado sem mascara e em maiusculas (SPEC-021).
    document: Cnpj
    # Com ou sem mascara; gravado com os 8 digitos (SPEC-021).
    zipCode: PostalCode = Field(max_length=16)
    stateCode: str = Field(min_length=2, max_length=2)
    city: str = Field(min_length=1, max_length=255)
    addressLine: str = Field(min_length=1, max_length=500)
    managers: list[PropertyManagerInput] | None = None
    # Opcional; quando informado, com DDD e gravado so com os digitos (SPEC-021).
    phone: Phone | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=254)
    notes: str | None = None
    photoFileId: str | None = Field(default=None, max_length=64)
    photoDescription: str | None = Field(default=None, max_length=500)

    @field_validator("phone", mode="before")
    @classmethod
    def _telefone_vazio_e_ausente(cls, value: object) -> object:
        # Vazio ou so com espacos conta como nao informado e nao e validado (SPEC-021,
        # historia 2, cenario 4).
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("name", "city", "addressLine")
    @classmethod
    def _recusar_somente_espacos(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("O campo nao pode ficar vazio.")
        return stripped

    @field_validator("stateCode")
    @classmethod
    def _validar_uf(cls, value: str) -> str:
        state = find_state(value)
        if state is None:
            raise ValueError("stateCode deve ser a sigla de uma unidade federativa.")
        return state.code

    @field_validator("email")
    @classmethod
    def _validar_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().lower()
        if not _EMAIL_PATTERN.fullmatch(normalized):
            raise ValueError("email deve ter um formato valido.")
        return normalized

    def to_domain(self) -> PropertyUpdate:
        return PropertyUpdate(
            name=self.name,
            document=self.document,
            state_code=self.stateCode,
            city=self.city,
            zip_code=self.zipCode,
            address_line=self.addressLine,
            managers=_managers_to_domain(self.managers),
            phone=self.phone,
            email=self.email,
            notes=self.notes,
            photo_file_id=self.photoFileId,
            photo_description=self.photoDescription,
        )


class PropertyInput(PropertyUpdateInput):
    """Corpo do cadastro de propriedade (`PropertyInput`), unico momento em que o tipo
    e informado.

    Os responsaveis sao obrigatorios (`RN-ORG-198`; SPEC-013), e a propriedade nasce
    sempre Ativa, sem escolher a situacao (ADR-037). O `code` e gerado pelo sistema e,
    como qualquer campo desconhecido, e recusado na entrada (`RN-ORG-02`).
    """

    type: PropertyType
    managers: list[PropertyManagerInput]  # type: ignore[assignment]

    def to_domain(self) -> PropertyData:  # type: ignore[override]
        # Campo a campo, e nao com `asdict`, para a lista continuar como objetos de dominio.
        update = super().to_domain()
        values = {field.name: getattr(update, field.name) for field in fields(update)}
        return PropertyData(type=self.type, status=PropertyStatus.ACTIVE, **values)


class PropertyActivateInput(BaseModel):
    """Corpo da reativacao de propriedade (`PropertyActivateInput`, TASK-ORG-023).

    So os responsaveis da propriedade reativada, obrigatorios (`RN-ORG-31`), com as mesmas
    regras do cadastro (SPEC-013, ADR-040). Sem eles, ou com outro campo, inclusive o
    antigo `managerId`, a reativacao responde HTTP 400 com `VALIDATION_ERROR` (ADR-011).
    """

    model_config = ConfigDict(extra="forbid")

    managers: list[PropertyManagerInput]

    def managers_to_domain(self) -> tuple[PropertyManagerAssignment, ...]:
        return _managers_to_domain(self.managers)


def _managers_to_domain(
    managers: list[PropertyManagerInput] | None,
) -> tuple[PropertyManagerAssignment, ...]:
    """Lista de responsaveis no dominio, na ordem informada; ausente vira lista vazia."""

    return tuple(item.to_domain() for item in managers or ())


class PropertyListQuery(BaseModel):
    """Parametros da listagem de propriedades; os desconhecidos sao recusados (ADR-011).

    `search` procura o nome ou o CNPJ, sem diferenciar caixa, acento e mascara. Sem
    `status`, as propriedades inativas nao sao devolvidas (`RN-ORG-169`); `all`, a opcao
    "Todas", devolve todas as situacoes (DEC-012, SPEC-019), e o valor repetido e recusado
    pela rota. `region` aceita uma
    regiao por vez, entre as cinco do IBGE (`north`, `northeast`, `center_west`, `southeast`
    e `south`), como a resposta as devolve; outro valor e recusado (decisao DOC-060).
    """

    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1)
    pageSize: int = Field(default=20, ge=1, le=PAGE_SIZE_MAX)
    sortBy: ListSortBy = ListSortBy.NAME
    sortOrder: SortOrder = SortOrder.ASC
    status: StatusFilter | None = None
    search: str | None = Field(default=None, max_length=255)
    type: PropertyType | None = None
    region: PropertyRegion | None = None


class PropertyLinkedUsersQuery(BaseModel):
    """Parametros de `listPropertyLinkedUsers`: a paginacao, o setor e a busca no nome
    (SPEC-009, research D5); o resto e recusado (ADR-011)."""

    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1)
    pageSize: int = Field(default=20, ge=1, le=PAGE_SIZE_MAX)
    sectorId: str | None = Field(default=None, min_length=1)
    search: str | None = Field(default=None, min_length=1, max_length=100)


class PropertySectorManagerInput(BaseModel):
    """Item de `PropertySectorManagersInput`; `primary` omitido conta como falso."""

    model_config = ConfigDict(extra="forbid")

    userId: str = Field(min_length=1, max_length=64)
    primary: bool = False


class PropertySectorManagersInput(BaseModel):
    """Corpo de `replacePropertySectorManagers`: a lista completa pretendida, de 0 a 5
    itens (DOC-068, q7). As demais regras da lista ficam no dominio (SPEC-009)."""

    model_config = ConfigDict(extra="forbid")

    managers: list[PropertySectorManagerInput] = Field(max_length=MAX_SECTOR_MANAGERS)

    def to_domain(self) -> tuple[SectorManagerRequest, ...]:
        return tuple(
            SectorManagerRequest(user_id=item.userId, primary=item.primary)
            for item in self.managers
        )


class CompanyLookupQuery(BaseModel):
    """Parametro de `lookupCompanyByDocument`: o CNPJ, com ou sem mascara (ADR-033).

    Com as mesmas regras do cadastro, inclusive o digito verificador e as letras
    (SPEC-021, FR-003). Invalido, ou com outro parametro, responde 400 sem consultar a
    BrasilAPI (ADR-011). Valido, chega a rota sem mascara e em maiusculas.
    """

    model_config = ConfigDict(extra="forbid")

    document: Cnpj


class PropertyAddressLookupQuery(BaseModel):
    """Parametro de `lookupPropertyAddressByPostalCode`: o CEP, com ou sem hifen (SPEC-005, D4).

    Com as mesmas regras do cadastro (SPEC-021, FR-004). Invalido, ou com outro parametro,
    responde 400 sem consultar o ViaCEP (ADR-011). Valido, chega a rota so com os 8 digitos.
    """

    model_config = ConfigDict(extra="forbid")

    postalCode: PostalCode


class PropertyFormOptionsQuery(BaseModel):
    """`getPropertyFormOptions` nao tem parametro: qualquer um e recusado (ADR-011)."""

    model_config = ConfigDict(extra="forbid")


MANAGERS_LIMIT_DEFAULT = 8
MANAGERS_LIMIT_MAX = 50
# O mesmo limite de `query` do Servico de Usuarios: acima dele, a busca seria recusada la
# e chegaria aqui como indisponibilidade (503), e nao como entrada invalida (400).
MANAGERS_QUERY_MAX_LENGTH = 254


class PropertyManagersQuery(BaseModel):
    """Parametros de `listPropertyManagers`: `limit` de 1 a 50, padrao 8 (TASK-ORG-020, D3)."""

    model_config = ConfigDict(extra="forbid")

    query: str | None = Field(default=None, max_length=MANAGERS_QUERY_MAX_LENGTH)
    limit: int = Field(default=MANAGERS_LIMIT_DEFAULT, ge=1, le=MANAGERS_LIMIT_MAX)
    # Propriedade da edicao e da reativacao; omitida no cadastro (SPEC-020, D7).
    propertyId: str | None = Field(default=None, min_length=1, max_length=64)
