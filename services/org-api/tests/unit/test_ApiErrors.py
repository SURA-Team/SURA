from __future__ import annotations

import json

from org_api.api.errors import validation_error_response


def _body(errors: list[dict[str, object]]) -> dict[str, object]:
    return json.loads(validation_error_response(errors).body)


def test_ValidationErrorInformaOCampoSemOValorRecebido() -> None:
    response = validation_error_response(
        [{"loc": ("body", "document"), "input": "46.905.193/0001-20", "msg": "x"}]
    )

    assert response.status_code == 400
    assert json.loads(response.body) == {
        "success": False,
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Um ou mais campos são inválidos.",
            "details": {"field": "document"},
        },
    }
    assert "46.905.193" not in response.body.decode()


def test_ValidationErrorSemCampoNaoTrazDetalhe() -> None:
    assert _body([{"loc": ("body",)}])["error"] == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {},
    }
