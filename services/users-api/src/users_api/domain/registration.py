"""Perfil proprio e autocadastro do primeiro acesso (FEAT-USER-013, TASK-USER-021).

Os dados do autocadastro valem direto, sem aprovacao. CPF e endereco so aparecem para o
proprio usuario em `getMyProfile` e nunca vao para a auditoria em texto claro.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Final

# `RegistrationInput.cpf`: 11 digitos, sem mascara.
CPF_PATTERN = r"^[0-9]{11}$"
# `Address.postalCode` do autocadastro: 8 digitos, sem hifen.
REGISTRATION_POSTAL_CODE_PATTERN = r"^[0-9]{8}$"
# `Address.state`: sigla da UF.
STATE_PATTERN = r"^[A-Z]{2}$"


@dataclass(frozen=True, slots=True)
class PersonalAddress:
    """`Address` do contrato de Usuarios; numero e complemento sao opcionais."""

    postal_code: str
    street: str
    district: str
    city: str
    state: str
    number: str | None = None
    complement: str | None = None


@dataclass(frozen=True, slots=True)
class Registration:
    """`RegistrationInput` ja validado no formato."""

    first_name: str
    last_name: str
    cpf: str
    phone: str
    address: PersonalAddress
    photo_file_id: str | None = None


@dataclass(frozen=True, slots=True)
class PersonalData:
    """Dados do autocadastro guardados no usuario; nulos enquanto ele nao e concluido."""

    cpf: str | None
    phone: str | None
    address: PersonalAddress | None
    photo_file_id: str | None
    registered_at: datetime | None
    birth_date: date | None = None


class _Unset:
    """Marca "campo nao enviado" em `updateMyProfile`, distinto de enviado como `null`."""

    __slots__ = ()

    def __repr__(self) -> str:  # pragma: no cover - so depuracao
        return "UNSET"


UNSET: Final = _Unset()


@dataclass(frozen=True, slots=True)
class ProfileUpdate:
    """Campos enviados em `updateMyProfile` (FEAT-USER-014).

    `UNSET` = campo nao enviado (nao muda). Para `photo_file_id` e `birth_date`, `None`
    significa enviar vazio (remover). `phone` e `address`, quando enviados, nunca sao nulos.
    """

    phone: str | _Unset = UNSET
    address: PersonalAddress | _Unset = UNSET
    photo_file_id: str | None | _Unset = UNSET
    birth_date: date | None | _Unset = UNSET

    def is_empty(self) -> bool:
        return all(
            value is UNSET
            for value in (self.phone, self.address, self.photo_file_id, self.birth_date)
        )


def is_valid_cpf(cpf: str) -> bool:
    """Digitos verificadores do CPF; todos os numeros iguais e recusado (FEAT-USER-013)."""

    if len(cpf) != 11 or not cpf.isdigit() or len(set(cpf)) == 1:
        return False

    digits = [int(char) for char in cpf]
    for position in (9, 10):
        total = sum(digit * (position + 1 - index) for index, digit in enumerate(digits[:position]))
        if (total * 10) % 11 % 10 != digits[position]:
            return False

    return True
