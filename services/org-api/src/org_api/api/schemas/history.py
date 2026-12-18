"""Parametros das consultas e da exportacao do historico (SPEC-012, D8; ADR-011)."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from pydantic import (
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    ValidationError,
    ValidationInfo,
    field_validator,
)
from pydantic_core import PydanticCustomError

from org_api.api.schemas.listing import PAGE_SIZE_MAX
from org_api.domain.history import HistoryAction, HistoryFilter

# `page` e `int32` no contrato.
PAGE_MAX = 2**31 - 1


def _iso_date_time(value: Any) -> Any:
    """Recusa o numero, que o Pydantic leria como segundos desde 1970."""

    if isinstance(value, str) and "T" not in value.upper():
        raise PydanticCustomError("datetime_format", "Data e hora fora do ISO 8601.")

    return value


# Data e hora com fuso: sem ele, o periodo dependeria do relogio de quem le.
_Instant = Annotated[AwareDatetime, BeforeValidator(_iso_date_time)]


class HistoryExportQuery(BaseModel):
    """Filtros de periodo, com os dois limites incluidos, e de acao, que se repete."""

    model_config = ConfigDict(extra="forbid")

    occurredFrom: _Instant | None = None
    occurredTo: _Instant | None = None
    action: list[HistoryAction] = Field(default_factory=list)

    @field_validator("occurredTo")
    @classmethod
    def _not_before_start(
        cls, value: AwareDatetime | None, info: ValidationInfo
    ) -> AwareDatetime | None:
        start = info.data.get("occurredFrom")
        if value is not None and start is not None and value < start:
            raise PydanticCustomError("inverted_period", "O fim e anterior ao inicio.")

        return value

    def to_domain(self) -> HistoryFilter:
        return HistoryFilter(
            occurred_from=self.occurredFrom,
            occurred_to=self.occurredTo,
            actions=tuple(dict.fromkeys(self.action)),
        )


class HistoryListQuery(HistoryExportQuery):
    """Os filtros da exportacao, mais a pagina."""

    page: int = Field(default=1, ge=1, le=PAGE_MAX)
    pageSize: int = Field(default=20, ge=1, le=PAGE_SIZE_MAX)


def parse_history_query[QueryT: HistoryExportQuery](
    model: type[QueryT], request: Request
) -> QueryT:
    """Le a query string com `action` repetido (`style: form`, `explode: true`); outro
    parametro repetido e recusado."""

    values: dict[str, Any] = {}
    for name in request.query_params:
        found = request.query_params.getlist(name)
        values[name] = found if name == "action" or len(found) > 1 else found[0]

    try:
        return model.model_validate(values)
    except ValidationError as exc:
        raise RequestValidationError(
            [{**error, "loc": ("query", *error["loc"])} for error in exc.errors()]
        ) from exc
