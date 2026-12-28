"""Testes do limite efetivo de entrada e do custo do bcrypt."""

import pytest

from auth_api.application import password_service as password_module
from auth_api.application.password_service import (
    PasswordPolicyError,
    PasswordService,
    PasswordTooLongError,
    validate_new_password,
)


def test_hash_usa_bcrypt_com_custo_12() -> None:
    password_hash = PasswordService().hash_password("Senha@123")

    assert password_hash.startswith("$2b$12$")
    assert PasswordService().verify_password("Senha@123", password_hash)


@pytest.mark.parametrize("password", ["A" * 72, "A" * 68 + "🦊"])
def test_senha_com_72_bytes_pode_ser_gerada_e_verificada(password: str) -> None:
    assert len(password.encode("utf-8")) == 72

    service = PasswordService()
    password_hash = service.hash_password(password)

    assert service.verify_password(password, password_hash)


@pytest.mark.parametrize("password", ["A" * 73, "A" * 69 + "🦊"])
def test_senha_com_73_bytes_e_recusada_antes_do_bcrypt(
    password: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert len(password.encode("utf-8")) == 73

    def bcrypt_nao_deve_ser_chamado(*_args: object, **_kwargs: object) -> None:
        pytest.fail("bcrypt foi chamado para uma entrada acima de 72 bytes")

    monkeypatch.setattr(password_module.bcrypt, "gensalt", bcrypt_nao_deve_ser_chamado)
    monkeypatch.setattr(password_module.bcrypt, "hashpw", bcrypt_nao_deve_ser_chamado)
    monkeypatch.setattr(password_module.bcrypt, "checkpw", bcrypt_nao_deve_ser_chamado)

    service = PasswordService()
    with pytest.raises(PasswordTooLongError, match="72 bytes"):
        service.hash_password(password)
    assert service.verify_password(password, "$2b$12$hash") is False


@pytest.mark.parametrize(
    ("password", "missing_rule"),
    [
        ("Aa1!aaa", "8 caracteres"),
        ("senha@123", "maiuscula"),
        ("SENHA@123", "minuscula"),
        ("Senha@abc", "numero"),
        ("Senha123", "simbolo"),
        ("Senha123 ", "simbolo"),
    ],
)
def test_senha_nova_exige_tamanho_e_quatro_classes(
    password: str, missing_rule: str
) -> None:
    with pytest.raises(PasswordPolicyError, match=missing_rule):
        validate_new_password(password)


def test_senhas_com_prefixo_de_72_bytes_e_sufixos_distintos_sao_recusadas(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def bcrypt_nao_deve_ser_chamado(*_args: object, **_kwargs: object) -> None:
        pytest.fail("bcrypt foi chamado para uma entrada acima de 72 bytes")

    monkeypatch.setattr(password_module.bcrypt, "gensalt", bcrypt_nao_deve_ser_chamado)
    monkeypatch.setattr(password_module.bcrypt, "hashpw", bcrypt_nao_deve_ser_chamado)
    monkeypatch.setattr(password_module.bcrypt, "checkpw", bcrypt_nao_deve_ser_chamado)

    service = PasswordService()
    prefix = "A" * 72

    for password in (prefix + "x", prefix + "y"):
        assert len(password.encode("utf-8")) == 73
        with pytest.raises(PasswordTooLongError):
            validate_new_password(password)
        with pytest.raises(PasswordTooLongError):
            service.hash_password(password)
        assert service.verify_password(password, "$2b$12$hash") is False
