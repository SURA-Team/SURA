"""Previa da ultima mensagem sem marcacao (SPEC-032, T019; cenario 1.7).

`MessagePreview.body` e `strip_markdown(body)` cortado em 200 pontos de codigo, e o
corte vem depois da limpeza: um simbolo no ponto do corte nao aparece
(data-model.md, `MessagePreview.body`).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from chat_api.application.conversation_queries import _preview
from chat_api.application.ports.repositories import ConversationMessageFacts
from chat_api.domain.message import PREVIEW_MAX_LENGTH, Message

CASES_PATH = Path(__file__).resolve().parents[1] / "fixtures" / "markdown_cases.json"
CASES: list[dict[str, Any]] = json.loads(CASES_PATH.read_text(encoding="utf-8"))["cases"]


def _preview_of(body: str) -> str:
    message = Message(
        id="m-1",
        conversation_id="c-1",
        seq=1,
        author_user_id="u-2",
        client_message_id="cm-1",
        body=body,
        created_at=datetime(2026, 12, 14, tzinfo=UTC),
    )
    view = _preview(ConversationMessageFacts(last_message=message, has_unread=True), {})
    assert view is not None
    return view.body


def test_negrito_no_ponto_do_corte_nao_deixa_simbolo() -> None:
    body = "a" * 199 + "**negrito**"

    preview = _preview_of(body)

    assert preview == "a" * 199 + "n"
    assert "*" not in preview


def test_limpeza_antes_do_corte_aproveita_os_200_pontos_de_codigo() -> None:
    # Com o corte antes da limpeza, os simbolos ocupariam lugar e o texto sairia menor.
    body = "**negrito** " * 30

    preview = _preview_of(body)

    assert len(preview) == PREVIEW_MAX_LENGTH
    assert "*" not in preview
    assert preview == ("negrito " * 30)[:PREVIEW_MAX_LENGTH]


def test_corte_conta_pontos_de_codigo_depois_da_limpeza() -> None:
    body = "~~" + "\U0001F600" * 150 + "~~ " + "a" * 100

    preview = _preview_of(body)

    assert preview == "\U0001F600" * 150 + " " + "a" * 49
    assert "~" not in preview


def test_link_com_texto_fica_so_o_texto() -> None:
    assert _preview_of("Veja [o edital](https://exemplo.com.br/edital)") == "Veja o edital"


def test_texto_sem_marcacao_fica_igual() -> None:
    assert _preview_of("Bom dia, equipe") == "Bom dia, equipe"


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.get("name", case["input"][:30]))
def test_previa_e_o_texto_plano_do_arquivo_de_casos_cortado(case: dict[str, Any]) -> None:
    assert _preview_of(case["input"]) == case["plainText"][:PREVIEW_MAX_LENGTH]
