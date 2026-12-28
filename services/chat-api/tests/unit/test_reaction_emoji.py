"""Validacao do emoji da reacao (SPEC-030, T013; pesquisa R1; plano, N1)."""

from __future__ import annotations

import pytest

from chat_api.domain.reaction import InvalidEmojiError, validate_emoji

ACEITOS = {
    "simples": "\U0001f44d",
    "coracao com seletor de variacao": "\u2764\ufe0f",
    "tom de pele": "\U0001f44d\U0001f3fd",
    "juncao (familia)": "\U0001f468\u200d\U0001f469\u200d\U0001f467",
    "bandeira": "\U0001f1e7\U0001f1f7",
    "teclado": "1\ufe0f\u20e3",
    "teclado sem seletor": "#\u20e3",
    "festa": "\U0001f389",
}

RECUSADOS = {
    "vazio": "",
    "letra": "a",
    "palavra": "ok",
    "numero solto": "1",
    "cerquilha solta": "#",
    "espaco": " ",
    "emoji com espaco": "\U0001f44d ",
    "emoji com letra": "\U0001f44da",
    "controle": "\n",
    "so o seletor": "\ufe0f",
    "so a juncao": "\u200d",
    "tom de pele sozinho": "\U0001f3fd",
    "mais de 16 pontos": "\U0001f44d" * 17,
}


@pytest.mark.parametrize("value", ACEITOS.values(), ids=ACEITOS.keys())
def test_emoji_aceito(value: str) -> None:
    assert validate_emoji(value) == value


@pytest.mark.parametrize("value", RECUSADOS.values(), ids=RECUSADOS.keys())
def test_emoji_recusado(value: str) -> None:
    with pytest.raises(InvalidEmojiError):
        validate_emoji(value)


def test_dezesseis_pontos_ainda_valem() -> None:
    value = "\U0001f468\u200d\U0001f469\u200d\U0001f467\u200d\U0001f466"
    assert len(value) <= 16
    assert validate_emoji(value) == value
