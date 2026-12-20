"""Campos de formato brasileiro dos schemas HTTP, com as regras do `sura_common.formats`.

A recusa vira um erro de validacao cujo tipo e o motivo (`invalid_format`,
`invalid_check_digit` ou `invalid_area_code`), que `validation_error_response` devolve em
`details.reason` (SPEC-021, pesquisa D6). A mensagem nunca leva o valor recebido.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from pydantic import AfterValidator
from pydantic_core import PydanticCustomError
from sura_common.formats import (
    FormatValidationError,
    normalize_cnpj,
    normalize_phone,
    normalize_postal_code,
)


def _validator(normalize: Callable[[str], str], message: str) -> AfterValidator:
    def validate(value: str) -> str:
        try:
            return normalize(value)
        except FormatValidationError as exc:
            raise PydanticCustomError(exc.reason, message) from None

    return AfterValidator(validate)


# CNPJ com 14 caracteres, sem mascara e em maiusculas, com o digito verificador conferido.
Cnpj = Annotated[str, _validator(normalize_cnpj, "CNPJ invalido.")]
# Telefone com DDD, so com os 10 ou 11 digitos, sem o codigo do pais.
Phone = Annotated[str, _validator(normalize_phone, "Telefone invalido.")]
# CEP so com os 8 digitos; a existencia nao e verificada.
PostalCode = Annotated[str, _validator(normalize_postal_code, "CEP invalido.")]
