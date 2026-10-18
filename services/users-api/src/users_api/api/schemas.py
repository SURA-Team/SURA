"""Parametros de consulta aceitos, estritos conforme o ADR-011."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
# Limites do contrato de Usuarios (`Page` e `PageSize` int32, `countPropertyUserLinks`).
MAX_PAGE = 2_147_483_647
MAX_PAGE_SIZE = 100
MAX_PROPERTY_IDS = 100

# Sem caracteres de controle: o PostgreSQL recusa NUL em texto.
PropertyId = Annotated[str, StringConstraints(min_length=1, pattern=r"^[^\x00-\x1f\x7f]+$")]


class UserLinksQuery(BaseModel):
    """`listPropertyUserLinks`: propriedade obrigatoria e paginacao padrao 20."""

    model_config = ConfigDict(extra="forbid")

    propertyId: PropertyId
    page: Annotated[int, Field(ge=1, le=MAX_PAGE)] = 1
    pageSize: Annotated[int, Field(ge=1, le=MAX_PAGE_SIZE)] = 20


class UserLinkCountsQuery(BaseModel):
    """`countPropertyUserLinks`: `propertyId` repetido, de 1 a 100 vezes."""

    model_config = ConfigDict(extra="forbid")

    propertyId: Annotated[list[PropertyId], Field(min_length=1, max_length=MAX_PROPERTY_IDS)]


class IdentityByEmailQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Annotated[str, StringConstraints(max_length=254, pattern=EMAIL_PATTERN)]


class NoQuery(BaseModel):
    """Rotas sem parametro de consulta: qualquer parametro e desconhecido."""

    model_config = ConfigDict(extra="forbid")
