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


def test_RecusaPorImpedimentoDevolveDetailsComEffectsEAsContagensZeradas() -> None:
    # SPEC-010, T018 (FR-005 e D9): os convites ficam so em `effects`.
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from org_api.api.errors import register_error_handlers
    from org_api.application.errors import (
        JobTitleHasLinkedUsersError,
        JobTitleInUseError,
        PropertyHasLinkedUsersError,
        PropertyTypeSectorRemovalBlockedError,
        SectorHasLinkedUsersError,
        SectorJobTitleRemovalBlockedError,
    )
    from org_api.domain.operation_impact import impact_details

    effects = {"pendingInvitationsCount": 0}
    users = impact_details({"linkedUsersCount": 4}, effects)
    cases = [
        (PropertyHasLinkedUsersError(users), "PROPERTY_HAS_LINKED_USERS"),
        (JobTitleHasLinkedUsersError(users), "JOB_TITLE_HAS_LINKED_USERS"),
        (
            SectorHasLinkedUsersError(impact_details({"propertyTypes": ["hotel"]}, effects)),
            "SECTOR_HAS_LINKED_USERS",
        ),
        (
            PropertyTypeSectorRemovalBlockedError(impact_details({"sectors": []}, effects)),
            "SECTOR_HAS_LINKED_USERS",
        ),
        (
            SectorJobTitleRemovalBlockedError(impact_details({"jobTitles": []}, effects)),
            "JOB_TITLE_HAS_LINKED_USERS",
        ),
        (
            JobTitleInUseError(impact_details({"sectorsCount": 2, "linkedUsersCount": 0})),
            "JOB_TITLE_IN_USE",
        ),
    ]
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/recusa/{index}")
    def _recusa(index: int) -> None:
        raise cases[index][0]

    client = TestClient(app)

    for index, (error, code) in enumerate(cases):
        response = client.get(f"/recusa/{index}")

        assert response.status_code == 409
        body = response.json()["error"]
        assert body["code"] == code
        assert body["details"] == error.details
        assert "pendingInvitationsCount" not in body["details"]
        assert body["details"].get("effects", effects) == effects
