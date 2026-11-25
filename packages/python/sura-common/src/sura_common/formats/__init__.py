"""Formatos brasileiros validados no servidor: CNPJ, CEP e telefone (SPEC-021)."""

from sura_common.formats.brazilian import (
    AREA_CODES,
    REASON_INVALID_AREA_CODE,
    REASON_INVALID_CHECK_DIGIT,
    REASON_INVALID_FORMAT,
    REASONS,
    FormatValidationError,
    normalize_cnpj,
    normalize_phone,
    normalize_postal_code,
)

__all__ = [
    "AREA_CODES",
    "REASONS",
    "REASON_INVALID_AREA_CODE",
    "REASON_INVALID_CHECK_DIGIT",
    "REASON_INVALID_FORMAT",
    "FormatValidationError",
    "normalize_cnpj",
    "normalize_phone",
    "normalize_postal_code",
]
