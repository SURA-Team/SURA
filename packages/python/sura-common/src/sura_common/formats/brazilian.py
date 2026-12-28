"""Normalização e validação de CNPJ, CEP e telefone (SPEC-021).

As regras e a tabela de casos estão em
`specs/021-validacao-de-cnpj-cep-e-telefone/contracts/regras-de-formato.md`. O aplicativo
repete as mesmas regras em `apps/mobile/src/services/validation/brazilian-formats.js`.

Funções puras, sem Pydantic, banco ou rede: cada serviço liga estas funções aos seus
schemas. Cada função devolve o valor na forma gravada ou levanta `FormatValidationError`
com o motivo da recusa. O valor recebido nunca é guardado no erro, para não chegar à
resposta nem ao log (ADR-011 e FR-007).
"""

from __future__ import annotations

import re
import string

REASON_INVALID_FORMAT = "invalid_format"
REASON_INVALID_CHECK_DIGIT = "invalid_check_digit"
REASON_INVALID_AREA_CODE = "invalid_area_code"

REASONS = frozenset({REASON_INVALID_FORMAT, REASON_INVALID_CHECK_DIGIT, REASON_INVALID_AREA_CODE})

# Lista oficial da Anatel, com 67 códigos.
AREA_CODES = frozenset(
    {
        "11", "12", "13", "14", "15", "16", "17", "18", "19",
        "21", "22", "24", "27", "28",
        "31", "32", "33", "34", "35", "37", "38",
        "41", "42", "43", "44", "45", "46", "47", "48", "49",
        "51", "53", "54", "55",
        "61", "62", "63", "64", "65", "66", "67", "68", "69",
        "71", "73", "74", "75", "77", "79",
        "81", "82", "83", "84", "85", "86", "87", "88", "89",
        "91", "92", "93", "94", "95", "96", "97", "98", "99",
    }
)  # fmt: skip

# Caracteres de máscara retirados antes da validação: espaço, `.`, `/`, `-`, `(` e `)`.
_MASK = str.maketrans("", "", " ./-()")
# Só as letras de `a` a `z` passam a maiúsculas; letra acentuada continua inválida.
_ASCII_UPPER = str.maketrans(string.ascii_lowercase, string.ascii_uppercase)

_CNPJ = re.compile(r"[0-9A-Z]{12}[0-9]{2}")
_CEP = re.compile(r"[0-9]{8}")
_PHONE = re.compile(r"[0-9]{2}(?:9[0-9]{8}|[0-9]{8})")

_COUNTRY_CODE = "+55"
# Pesos do cálculo da Receita Federal, da esquerda para a direita.
_FIRST_WEIGHTS = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_SECOND_WEIGHTS = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)


class FormatValidationError(ValueError):
    """Valor recusado. Guarda só o motivo, nunca o valor recebido."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def normalize_cnpj(value: str) -> str:
    """CNPJ sem máscara e em maiúsculas; o dígito verificador é conferido.

    Cada caractere vale o seu código ASCII menos 48: os números valem eles mesmos, e `A`
    vale 17. Os 14 caracteres iguais são recusados, mesmo com o cálculo conferindo.
    """

    document = _strip_mask(value).translate(_ASCII_UPPER)
    if not _CNPJ.fullmatch(document):
        raise FormatValidationError(REASON_INVALID_FORMAT)

    values = [ord(char) - 48 for char in document]
    first = _check_digit(values[:12], _FIRST_WEIGHTS)
    second = _check_digit([*values[:12], first], _SECOND_WEIGHTS)
    if len(set(document)) == 1 or values[12:] != [first, second]:
        raise FormatValidationError(REASON_INVALID_CHECK_DIGIT)

    return document


def normalize_postal_code(value: str) -> str:
    """CEP com 8 dígitos, sem máscara. A existência do CEP não é verificada."""

    postal_code = _strip_mask(value)
    if not _CEP.fullmatch(postal_code):
        raise FormatValidationError(REASON_INVALID_FORMAT)

    return postal_code


def normalize_phone(value: str) -> str:
    """Telefone com DDD, sem máscara e sem o código do país.

    Fixo com 10 dígitos ou celular com 11, o terceiro igual a `9`. O `+55` só é
    reconhecido com o `+`; outro código de país é recusado.
    """

    if not isinstance(value, str):
        raise FormatValidationError(REASON_INVALID_FORMAT)

    phone = value.strip()
    if phone.startswith("+"):
        if not phone.startswith(_COUNTRY_CODE):
            raise FormatValidationError(REASON_INVALID_FORMAT)
        phone = phone.removeprefix(_COUNTRY_CODE)

    phone = _strip_mask(phone)
    if not _PHONE.fullmatch(phone):
        raise FormatValidationError(REASON_INVALID_FORMAT)
    if phone[:2] not in AREA_CODES:
        raise FormatValidationError(REASON_INVALID_AREA_CODE)

    return phone


def _strip_mask(value: str) -> str:
    if not isinstance(value, str):
        raise FormatValidationError(REASON_INVALID_FORMAT)

    return value.strip().translate(_MASK)


def _check_digit(values: list[int], weights: tuple[int, ...]) -> int:
    remainder = sum(value * weight for value, weight in zip(values, weights, strict=True)) % 11
    return 0 if remainder < 2 else 11 - remainder
