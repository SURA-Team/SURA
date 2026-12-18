"""Mascaras de CPF, e-mail e telefone e quem ve o dado completo (SPEC-015, ADR-055)."""

from __future__ import annotations

import pytest

from users_api.domain.permissions import (
    PERSONAL_DATA_READ,
    USERS_READ,
    GrantedPermission,
    Principal,
)
from users_api.domain.personal_data import (
    can_see_full_data,
    mask_cpf,
    mask_email,
    mask_phone,
)


def test_CpfMostraDoQuartoAoNonoDigito() -> None:
    assert mask_cpf("52998224725") == "***.982.247-**"


@pytest.mark.parametrize(
    "cpf",
    [None, "", "5299822472", "529982247250", "529.982.247-25", "5299822472a", "٥٢٩٩٨٢٢٤٧٢٥"],
    ids=["nulo", "vazio", "10-digitos", "12-digitos", "com-mascara", "letra", "outros-algarismos"],
)
def test_CpfForaDoFormatoFicaNulo(cpf: str | None) -> None:
    assert mask_cpf(cpf) is None


@pytest.mark.parametrize(
    ("email", "expected"),
    [
        ("adriana.almeida@exemplo.com", "a***@exemplo.com"),
        ("ab@exemplo.com", "a***@exemplo.com"),
        ("a@exemplo.com", "a***@exemplo.com"),
    ],
    ids=["varios", "dois", "um"],
)
def test_EmailNaoRevelaOTamanhoDoNome(email: str, expected: str) -> None:
    assert mask_email(email) == expected


@pytest.mark.parametrize(
    "email",
    [None, "", "sem-arroba", "@exemplo.com", "adriana@"],
    ids=["nulo", "vazio", "sem-arroba", "sem-nome", "sem-dominio"],
)
def test_EmailForaDoFormatoFicaNulo(email: str | None) -> None:
    assert mask_email(email) is None


@pytest.mark.parametrize(
    ("phone", "expected"),
    [("41999998888", "(41) *****-8888"), ("4133334444", "(41) ****-4444")],
    ids=["celular", "fixo"],
)
def test_TelefoneMostraODddEOsQuatroUltimosDigitos(phone: str, expected: str) -> None:
    assert mask_phone(phone) == expected


@pytest.mark.parametrize(
    "phone",
    [None, "", "999998888", "5541999998888", "(41) 99999-8888", "+4199999888"],
    ids=["nulo", "vazio", "sem-ddd", "com-pais", "com-mascara", "com-mais"],
)
def test_TelefoneForaDoFormatoFicaNulo(phone: str | None) -> None:
    assert mask_phone(phone) is None


def _principal(*grants: GrantedPermission, user_id: str | None = "user-ana") -> Principal:
    return Principal((GrantedPermission(USERS_READ), *grants), user_id=user_id)


def test_QuemTemAPermissaoVeODadoDeOutraPessoa() -> None:
    assert can_see_full_data(_principal(GrantedPermission(PERSONAL_DATA_READ)), "user-bruno")


def test_APropriaPessoaVeOsPropriosDados() -> None:
    assert can_see_full_data(_principal(), "user-ana")


@pytest.mark.parametrize(
    "principal",
    [
        _principal(),
        # A permissao nao aceita escopo: com ele, nao autoriza (ADR-007).
        _principal(GrantedPermission(PERSONAL_DATA_READ, "property")),
        _principal(user_id=None),
    ],
    ids=["sem-permissao", "com-escopo", "sem-identificador"],
)
def test_OsDemaisNaoVeemODadoCompleto(principal: Principal) -> None:
    assert not can_see_full_data(principal, "user-bruno")
