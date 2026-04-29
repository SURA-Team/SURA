from __future__ import annotations

from sura_common.errors import SuraError


def test_sura_error_preserva_codigo_mensagem_e_detalhes() -> None:
    error = SuraError(
        code="TEST_ERROR",
        message="Mensagem segura.",
        details={"field": "email"},
    )

    assert str(error) == "Mensagem segura."
    assert error.to_dict() == {
        "code": "TEST_ERROR",
        "message": "Mensagem segura.",
        "details": {"field": "email"},
    }


def test_sura_error_usa_detalhes_vazios_por_padrao() -> None:
    error = SuraError(code="TEST_ERROR", message="Mensagem segura.")

    assert error.to_dict()["details"] == {}
