from __future__ import annotations

import json

from pydantic import ValidationError

from users_api.api.errors import validation_error_response
from users_api.main import app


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


def test_ValidationErrorInternoNaoViraHttp400() -> None:
    # So o erro de validacao da entrada (RequestValidationError) e tratado como 400; um
    # ValidationError levantado fora dela, por exemplo ao montar a resposta, e erro interno.
    assert ValidationError not in app.exception_handlers
