"""`details.reason` na resposta `VALIDATION_ERROR` (SPEC-021, pesquisa D6; ADR-011)."""

from __future__ import annotations

import json

import pytest

from users_api.api.errors import validation_error_response


@pytest.mark.parametrize("reason", ["invalid_format", "invalid_check_digit", "invalid_area_code"])
def test_MotivoDaSpec021VaiParaOsDetalhesSemOValor(reason: str) -> None:
    response = validation_error_response(
        [{"type": reason, "loc": ("body", "phone"), "input": "+55 (20) 99999-8888", "msg": "x"}]
    )

    assert response.status_code == 400
    assert json.loads(response.body)["error"] == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {"field": "phone", "reason": reason},
    }
    assert "99999" not in response.body.decode()


def test_CampoAninhadoTrazOCaminhoCompleto() -> None:
    response = validation_error_response(
        [
            {
                "type": "invalid_format",
                "loc": ("body", "address", "postalCode"),
                "input": "8001-000",
                "msg": "x",
            }
        ]
    )

    assert json.loads(response.body)["error"]["details"] == {
        "field": "address.postalCode",
        "reason": "invalid_format",
    }
    assert "8001-000" not in response.body.decode()


def test_OutroTipoDeErroTrazSoOCampo() -> None:
    response = validation_error_response(
        [{"type": "string_too_short", "loc": ("body", "name"), "input": "", "msg": "x"}]
    )

    assert json.loads(response.body)["error"]["details"] == {"field": "name"}


def test_MotivoVemDoPrimeiroErro() -> None:
    response = validation_error_response(
        [
            {"type": "missing", "loc": ("body", "cpf"), "msg": "x"},
            {"type": "invalid_area_code", "loc": ("body", "phone"), "msg": "x"},
        ]
    )

    assert json.loads(response.body)["error"]["details"] == {"field": "cpf"}
