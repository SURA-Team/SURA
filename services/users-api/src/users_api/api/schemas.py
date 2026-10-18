"""Parametros de consulta aceitos, estritos conforme o ADR-011."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class IdentityByEmailQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Annotated[str, StringConstraints(max_length=254, pattern=EMAIL_PATTERN)]


class NoQuery(BaseModel):
    """Rotas sem parametro de consulta: qualquer parametro e desconhecido."""

    model_config = ConfigDict(extra="forbid")
