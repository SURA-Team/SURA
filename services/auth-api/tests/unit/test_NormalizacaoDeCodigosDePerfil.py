"""Vocabulario de `roles` do ADR-013: lista aberta, em minusculas e sem vazios (TASK-AUTH-026)."""

from __future__ import annotations

from auth_api.domain.user import normalize_role_codes


def test_CodigosSaoConvertidosParaMinusculasSemEspacos() -> None:
    assert normalize_role_codes(("Admin", " GESTOR ")) == ("admin", "gestor")


def test_CodigoDesconhecidoEPreservado() -> None:
    assert normalize_role_codes(["perfil-novo-cadastrado"]) == ("perfil-novo-cadastrado",)


def test_CodigosVaziosERepetidosSaoDescartadosPreservandoAOrdem() -> None:
    assert normalize_role_codes(("gestor", "", "  ", "ADMIN", "gestor", "admin")) == (
        "gestor",
        "admin",
    )


def test_ListaSemCodigoValidoFicaVazia() -> None:
    assert normalize_role_codes(("", "   ")) == ()
