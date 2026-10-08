"""Schemas HTTP de propriedade, conforme o contrato de Estrutura Organizacional.

Os campos seguem o camelCase do ADR-010, e campos desconhecidos sao recusados com
HTTP 400 (ADR-011).

Os campos obrigatorios do `PropertyInput` estao PENDENTES no contrato. Ate a decisao,
sao obrigatorios os campos de entrada que o schema `Property` de resposta exige:
name, document, type, stateCode, city, zipCode e addressLine. `status` e opcional e
vale `active` quando omitido.

A edicao usa o mesmo corpo sem `type`: o tipo e imutavel depois do cadastro, conforme
a revisao de 2026-10-05 do ADR-017, e `type` na edicao e recusado com HTTP 400 como
campo desconhecido (ADR-011).
"""

from __future__ import annotations

import re
from dataclasses import asdict

from pydantic import BaseModel, ConfigDict, Field, field_validator

from org_api.domain.brazilian_states import find_state
from org_api.domain.property import (
    PropertyData,
    PropertyStatus,
    PropertyType,
    PropertyUpdate,
)

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_CNPJ_PATTERN = r"^\d{14}$"


class PropertyUpdateInput(BaseModel):
    """Corpo da edicao de propriedade: os campos do `PropertyInput`, exceto `type`."""

    model_config = ConfigDict(extra="forbid")

    # Os limites de tamanho acompanham as colunas da tabela properties, para que um
    # valor longo demais seja recusado com HTTP 400, e nao no banco.
    name: str = Field(min_length=1, max_length=255)
    document: str = Field(pattern=_CNPJ_PATTERN, description="CNPJ, somente digitos.")
    status: PropertyStatus = PropertyStatus.ACTIVE
    zipCode: str = Field(min_length=1, max_length=16)
    stateCode: str = Field(min_length=2, max_length=2)
    city: str = Field(min_length=1, max_length=255)
    addressLine: str = Field(min_length=1, max_length=500)
    managerId: str | None = Field(default=None, max_length=64)
    phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=254)
    notes: str | None = None
    photoFileId: str | None = Field(default=None, max_length=64)
    photoDescription: str | None = Field(default=None, max_length=500)

    @field_validator("name", "city", "addressLine", "zipCode")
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
            status=self.status,
            state_code=self.stateCode,
            city=self.city,
            zip_code=self.zipCode,
            address_line=self.addressLine,
            manager_id=self.managerId,
            phone=self.phone,
            email=self.email,
            notes=self.notes,
            photo_file_id=self.photoFileId,
            photo_description=self.photoDescription,
        )


class PropertyInput(PropertyUpdateInput):
    """Corpo do cadastro de propriedade (`PropertyInput`), unico momento em que o tipo
    e informado."""

    type: PropertyType

    def to_domain(self) -> PropertyData:  # type: ignore[override]
        return PropertyData(type=self.type, **asdict(super().to_domain()))


PAGE_SIZE_MAX = 100


class PropertyListQuery(BaseModel):
    """Parametros de consulta aceitos pela listagem nesta entrega.

    `search`, `type` e `region` sao a busca e os filtros da TASK-ORG-011. Ate la, sao
    recusados como qualquer parametro desconhecido, assim como `status`, `sortBy` e
    `sortOrder`. `pageSize` tem padrao 20 e maximo 100, como o parametro `PageSize` do
    contrato.
    """

    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1)
    pageSize: int = Field(default=20, ge=1, le=PAGE_SIZE_MAX)
