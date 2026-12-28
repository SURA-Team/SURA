"""Parametros de `listConversationMessages` (SPEC-026, T024; pesquisa R2 e ADR-011).

Confere `MessagesQuery` sem banco: os tres modos, os minimos e a recusa de dois modos com
`details.field` no segundo, na ordem `afterSeq`, `beforeSeq`, `aroundSeq`.
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from chat_api.api.errors import validation_error_response
from chat_api.api.schemas.messages import MessagesQuery
from chat_api.domain.message_window import WindowMode


@pytest.mark.parametrize(
    ("params", "mode", "point"),
    [
        ({}, WindowMode.LATEST, None),
        ({"afterSeq": "0"}, WindowMode.AFTER, 0),
        ({"beforeSeq": "1"}, WindowMode.BEFORE, 1),
        ({"aroundSeq": "42"}, WindowMode.AROUND, 42),
    ],
    ids=["sem-parametro", "after", "before", "around"],
)
def test_um_modo_por_vez(params: dict[str, Any], mode: WindowMode, point: int | None) -> None:
    window = MessagesQuery.model_validate({**params, "limit": "7"}).window()

    assert (window.mode, window.point, window.limit) == (mode, point, 7)


def test_limit_padrao_e_50() -> None:
    assert MessagesQuery.model_validate({}).window().limit == 50


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"afterSeq": "1", "beforeSeq": "2"}, "beforeSeq"),
        ({"afterSeq": "1", "aroundSeq": "2"}, "aroundSeq"),
        ({"beforeSeq": "1", "aroundSeq": "2"}, "aroundSeq"),
        ({"afterSeq": "1", "beforeSeq": "2", "aroundSeq": "3"}, "beforeSeq"),
    ],
    ids=["after-before", "after-around", "before-around", "os-tres"],
)
def test_dois_modos_apontam_o_segundo(params: dict[str, Any], field: str) -> None:
    query = MessagesQuery.model_validate(params)

    with pytest.raises(RequestValidationError) as error:
        query.window()

    response = validation_error_response(list(error.value.errors()))
    assert response.status_code == 400
    assert b'"code":"VALIDATION_ERROR"' in response.body
    assert f'"details":{{"field":"{field}"}}'.encode() in response.body


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"beforeSeq": "0"}, "beforeSeq"),
        ({"aroundSeq": "0"}, "aroundSeq"),
        ({"afterSeq": "-1"}, "afterSeq"),
        ({"limit": "101"}, "limit"),
    ],
    ids=["before-0", "around-0", "after-negativo", "limit-101"],
)
def test_ponto_abaixo_do_minimo_e_recusado(params: dict[str, Any], field: str) -> None:
    with pytest.raises(ValidationError) as error:
        MessagesQuery.model_validate(params)

    assert [e["loc"][-1] for e in error.value.errors()] == [field]
