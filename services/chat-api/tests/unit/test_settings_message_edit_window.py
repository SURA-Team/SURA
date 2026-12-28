"""Prazo de edicao e exclusao da mensagem na configuracao (SPEC-031, T003, pesquisa R3)."""

from __future__ import annotations

import pytest

from chat_api.settings import ChatSettings, load_chat_settings


def test_o_prazo_padrao_e_de_15_minutos() -> None:
    assert ChatSettings().message_edit_window_seconds == 900
    assert load_chat_settings({}).message_edit_window_seconds == 900


def test_o_prazo_vazio_usa_o_padrao() -> None:
    settings = load_chat_settings({"CHAT_MESSAGE_EDIT_WINDOW_SECONDS": "  "})

    assert settings.message_edit_window_seconds == 900


def test_o_prazo_e_lido_da_variavel_de_ambiente() -> None:
    settings = load_chat_settings({"CHAT_MESSAGE_EDIT_WINDOW_SECONDS": "1"})

    assert settings.message_edit_window_seconds == 1


@pytest.mark.parametrize("value", ["0", "-5", "quinze", "1.5"])
def test_o_prazo_recusa_valor_que_nao_seja_inteiro_positivo(value: str) -> None:
    with pytest.raises(ValueError, match="CHAT_MESSAGE_EDIT_WINDOW_SECONDS"):
        load_chat_settings({"CHAT_MESSAGE_EDIT_WINDOW_SECONDS": value})
