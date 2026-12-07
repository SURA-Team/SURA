"""Validacao do autocadastro e do perfil: CPF (TASK-USER-021, FEAT-USER-013) e telefone
(SPEC-021, historia 2, cenarios 3 e 5)."""

from __future__ import annotations

from typing import Any

import pytest
from pydantic import BaseModel, ValidationError

from users_api.api.self_registration import (
    AddressInput,
    ProfileUpdateInput,
    RegistrationInput,
)
from users_api.domain.registration import is_valid_cpf


@pytest.mark.parametrize("cpf", ["52998224725", "11144477735", "39053344705"])
def test_CpfComDigitosVerificadoresValidosEAceito(cpf: str) -> None:
    assert is_valid_cpf(cpf)


@pytest.mark.parametrize(
    "cpf",
    ["52998224724", "11144477736", "00000000000", "99999999999", "5299822472", "529982247250", "5299822472a"],
)
def test_CpfInvalidoRepetidoOuForaDoTamanhoERecusado(cpf: str) -> None:
    assert not is_valid_cpf(cpf)


def _registration(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "firstName": "Adriana",
        "lastName": "Almeida",
        "cpf": "11144477735",
        "phone": "+5541999998888",
        "address": {
            "postalCode": "80010000",
            "street": "Rua XV de Novembro",
            "district": "Centro",
            "city": "Curitiba",
            "state": "PR",
        },
    }
    body.update(overrides)
    return body


_SCHEMAS: list[tuple[type[BaseModel], Any]] = [
    (RegistrationInput, lambda phone: _registration(phone=phone)),
    (ProfileUpdateInput, lambda phone: {"phone": phone}),
]


@pytest.mark.parametrize(("schema", "body"), _SCHEMAS)
@pytest.mark.parametrize(
    ("phone", "stored"),
    [
        ("+5541999998888", "41999998888"),
        ("+55 (41) 99999-8888", "41999998888"),
        ("41999998888", "41999998888"),
        ("(41) 3333-4444", "4133334444"),
    ],
)
def test_TelefoneValidoEGravadoSoComOsDigitosESemOCodigoDoPais(
    schema: type[BaseModel], body: Any, phone: str, stored: str
) -> None:
    assert schema.model_validate(body(phone)).phone == stored  # type: ignore[attr-defined]


@pytest.mark.parametrize(("schema", "body"), _SCHEMAS)
@pytest.mark.parametrize(
    ("phone", "reason"),
    [
        ("41899998888", "invalid_format"),
        ("5541999998888", "invalid_format"),
        ("+1 415 555 0100", "invalid_format"),
        ("   ", "invalid_format"),
        ("20999998888", "invalid_area_code"),
        ("0133334444", "invalid_area_code"),
    ],
)
def test_TelefoneInvalidoERecusadoComOMotivo(
    schema: type[BaseModel], body: Any, phone: str, reason: str
) -> None:
    with pytest.raises(ValidationError) as error:
        schema.model_validate(body(phone))

    [item] = error.value.errors()
    assert item["loc"] == ("phone",)
    assert item["type"] == reason
    assert phone.strip() == "" or phone not in item["msg"]


# CEP do endereco do usuario (SPEC-021, historia 3, cenario 4)

_ADDRESS = {
    "street": "Rua XV de Novembro",
    "district": "Centro",
    "city": "Curitiba",
    "state": "PR",
}


@pytest.mark.parametrize(
    ("postal_code", "stored"),
    [("80010000", "80010000"), ("80010-000", "80010000"), ("80.010-000", "80010000")],
)
def test_CepComOuSemMascaraEGravadoComOs8Digitos(postal_code: str, stored: str) -> None:
    address = AddressInput.model_validate({**_ADDRESS, "postalCode": postal_code})

    assert address.to_domain().postal_code == stored


@pytest.mark.parametrize("postal_code", ["8001A000", "8001000", "800100000", ""])
def test_CepForaDoFormatoERecusadoComOMotivo(postal_code: str) -> None:
    with pytest.raises(ValidationError) as error:
        AddressInput.model_validate({**_ADDRESS, "postalCode": postal_code})

    [item] = error.value.errors()
    assert item["loc"] == ("postalCode",)
    assert item["type"] == "invalid_format"
