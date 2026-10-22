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


def test_ValidationErrorInformaCampoChamadoQuery() -> None:
    # O parametro `query` de `listPropertyManagers` (TASK-ORG-020).
    assert _body([{"loc": ("query", "query")}])["error"]["details"] == {"field": "query"}
    assert _body([{"loc": ("query", "limit")}])["error"]["details"] == {"field": "limit"}


def test_PreCondicaoFalhaRetorna412ComOCodigoDoContrato() -> None:
    from fastapi.testclient import TestClient

    from org_api.application.errors import (
        PreconditionFailedError,
        PreconditionRequiredError,
    )
    from org_api.main import app

    @app.get("/_teste/412")
    def _falha() -> None:
        raise PreconditionFailedError

    @app.get("/_teste/428")
    def _exige() -> None:
        raise PreconditionRequiredError

    client = TestClient(app)

    failed = client.get("/_teste/412")
    required = client.get("/_teste/428")

    assert failed.status_code == 412
    assert failed.json() == {
        "success": False,
        "error": {
            "code": "PRECONDITION_FAILED",
            "message": "O registro foi alterado por outra pessoa. Recarregue e tente novamente.",
            "details": {},
        },
    }
    assert required.status_code == 428
    assert required.json()["error"]["code"] == "PRECONDITION_REQUIRED"
    assert required.json()["error"]["message"] == "Informe a versão do registro no header If-Match."
