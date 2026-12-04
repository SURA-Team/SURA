"""`details.reason` na resposta `VALIDATION_ERROR` (SPEC-021, pesquisa D6; ADR-011)."""

from __future__ import annotations

import json

import pytest

from org_api.api.errors import validation_error_response


@pytest.mark.parametrize("reason", ["invalid_format", "invalid_check_digit", "invalid_area_code"])
def test_MotivoDaSpec021VaiParaOsDetalhesSemOValor(reason: str) -> None:
    response = validation_error_response(
        [{"type": reason, "loc": ("body", "document"), "input": "46.905.193/0001-21", "msg": "x"}]
    )

    assert response.status_code == 400
    assert json.loads(response.body)["error"] == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {"field": "document", "reason": reason},
    }
    assert "46.905.193" not in response.body.decode()
    assert "46905193" not in response.body.decode()


def test_OutroTipoDeErroTrazSoOCampo() -> None:
    response = validation_error_response(
        [{"type": "string_pattern_mismatch", "loc": ("body", "state"), "input": "XX", "msg": "x"}]
    )

    assert json.loads(response.body)["error"]["details"] == {"field": "state"}


def test_MotivoVemDoPrimeiroErro() -> None:
    response = validation_error_response(
        [
            {"type": "missing", "loc": ("body", "name"), "msg": "x"},
            {"type": "invalid_area_code", "loc": ("body", "phone"), "msg": "x"},
        ]
    )

    assert json.loads(response.body)["error"]["details"] == {"field": "name"}
