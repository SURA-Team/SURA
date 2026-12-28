"""Regras puras das fixadas e das categorias (SPEC-034, T006; cenarios 1.8 e 3.5)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from chat_api.domain.saved_messages import (
    MAX_CATEGORIES_PER_USER,
    MAX_CATEGORY_NAME_LENGTH,
    MAX_PINNED_MESSAGES,
    CategoryNameProblem,
    InvalidCategoryNameError,
    PinDuration,
    category_name_key,
    normalize_category_name,
    pin_expires_at,
)

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


def test_pin_duration_tem_os_valores_do_contrato() -> None:
    assert [duration.value for duration in PinDuration] == ["oneDay", "sevenDays", "always"]


@pytest.mark.parametrize(
    ("duration", "expected"),
    [
        (PinDuration.ONE_DAY, NOW + timedelta(hours=24)),
        (PinDuration.SEVEN_DAYS, NOW + timedelta(days=7)),
        (PinDuration.ALWAYS, None),
    ],
)
def test_prazo_da_fixada(duration: PinDuration, expected: datetime | None) -> None:
    assert pin_expires_at(duration, NOW) == expected


def test_limites() -> None:
    assert MAX_PINNED_MESSAGES == 3
    assert MAX_CATEGORIES_PER_USER == 20
    assert MAX_CATEGORY_NAME_LENGTH == 40


def test_nome_e_gravado_como_foi_escrito_sem_os_espacos_das_pontas() -> None:
    assert normalize_category_name("  Hóspedes   VIP  ") == "Hóspedes   VIP"


def test_nome_com_40_pontos_de_codigo_passa_e_com_41_e_recusado() -> None:
    assert normalize_category_name("a" * 40) == "a" * 40
    # Emoji conta um ponto de codigo; espacos das pontas nao contam.
    assert normalize_category_name(" " + "😀" * 40 + " ") == "😀" * 40
    with pytest.raises(InvalidCategoryNameError) as error:
        normalize_category_name("a" * 41)
    assert error.value.problem is CategoryNameProblem.TOO_LONG


@pytest.mark.parametrize("name", ["", "   ", "\n\t"])
def test_nome_vazio_ou_so_espacos_e_recusado(name: str) -> None:
    with pytest.raises(InvalidCategoryNameError) as error:
        normalize_category_name(name)
    assert error.value.problem is CategoryNameProblem.BLANK


@pytest.mark.parametrize("name", ["Escala\nNoite", "Escala\tNoite", "Escala\x00", "a\x7fb"])
def test_caractere_de_controle_e_recusado(name: str) -> None:
    with pytest.raises(InvalidCategoryNameError) as error:
        normalize_category_name(name)
    assert error.value.problem is CategoryNameProblem.CONTROL_CHARACTER


def test_caractere_de_formatacao_e_aceito() -> None:
    family = "👨‍👩‍👧"
    assert normalize_category_name(family) == family


def test_chave_ignora_maiusculas_e_espacos_repetidos() -> None:
    assert category_name_key("Hóspedes VIP") == category_name_key("  hÓSPEDES    vip ")


def test_chave_conta_acentos() -> None:
    assert category_name_key("Escalas") != category_name_key("Escalás")


def test_chave_aplica_nfkc_e_casefold() -> None:
    # Forma composta e decomposta do mesmo acento; ligadura e "ß".
    assert category_name_key("Café") == category_name_key("Café")
    assert category_name_key("ﬁla") == category_name_key("FILA")
    assert category_name_key("Straße") == category_name_key("STRASSE")
