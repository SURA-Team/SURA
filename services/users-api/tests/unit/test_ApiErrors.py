from __future__ import annotations

import json

from users_api.api.errors import validation_error_response


def test_ValidationErrorInformaOCampoSemOValorRecebido() -> None:
    response = validation_error_response(
        [{"loc": ("query", "email"), "input": "nao-e-email", "msg": "x"}]
    )

    assert response.status_code == 400
    assert json.loads(response.body) == {
        "success": False,
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Um ou mais campos são inválidos.",
            "details": {"field": "email"},
        },
    }
    assert "nao-e-email" not in response.body.decode()
