from __future__ import annotations

from sura_common.responses import build_error_response, build_success_response


def test_build_success_response_monta_envelope_padronizado() -> None:
    response = build_success_response({"id": "user-001"})

    assert response == {
        "success": True,
        "data": {"id": "user-001"},
    }


def test_build_error_response_monta_envelope_padronizado() -> None:
    response = build_error_response(
        code="TEST_ERROR",
        message="Mensagem segura.",
        details={"field": "email"},
    )

    assert response == {
        "success": False,
        "error": {
            "code": "TEST_ERROR",
            "message": "Mensagem segura.",
            "details": {"field": "email"},
        },
    }


def test_build_error_response_usa_detalhes_vazios_por_padrao() -> None:
    response = build_error_response(code="TEST_ERROR", message="Mensagem segura.")

    assert response["error"]["details"] == {}
