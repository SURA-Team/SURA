"""Parametros e corpos aceitos, estritos conforme o ADR-011."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

from users_api.domain.authorization import PermissionScope

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
SERVICE_PREFIX_PATTERN = r"^[a-z][a-zA-Z]*$"
PERMISSION_CODE_PATTERN = r"^[a-z][a-zA-Z]*\.[a-z][a-zA-Z]*\.[a-z][a-zA-Z]*$"


class IdentityByEmailQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Annotated[str, StringConstraints(max_length=254, pattern=EMAIL_PATTERN)]


class NoQuery(BaseModel):
    """Rotas sem parametro de consulta: qualquer parametro e desconhecido."""

    model_config = ConfigDict(extra="forbid")


class PermissionCatalogItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: Annotated[str, StringConstraints(max_length=150, pattern=PERMISSION_CODE_PATTERN)]
    description: Annotated[str, StringConstraints(min_length=1)]
    allowedScopes: list[PermissionScope]

    @field_validator("allowedScopes")
    @classmethod
    def _unique_scopes(cls, value: list[PermissionScope]) -> list[PermissionScope]:
        if len(set(value)) != len(value):
            raise ValueError("Escopo repetido.")
        return value


class PermissionCatalogInput(BaseModel):
    """`PermissionCatalogInput` do contrato de Usuarios: o catalogo completo do servico."""

    model_config = ConfigDict(extra="forbid")

    permissions: list[PermissionCatalogItem]
