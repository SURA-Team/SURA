"""Marcacao do texto da mensagem (SPEC-032, T010; pesquisa, R2 a R4; plano, T18).

Os casos ficam em `tests/fixtures/markdown_cases.json`, o mesmo arquivo que o teste do
leitor do aplicativo le (T011). Um caso novo vale para os dois lados.
"""

from __future__ import annotations

import json
import random
import time
from pathlib import Path
from typing import Any

import pytest

from chat_api.domain import markdown
from chat_api.domain.markdown import _parse, first_link, strip_markdown

CASES_PATH = Path(__file__).resolve().parents[1] / "fixtures" / "markdown_cases.json"
CASES: list[dict[str, Any]] = json.loads(CASES_PATH.read_text(encoding="utf-8"))[
    "cases"
]

# Os simbolos do dialeto e o que costuma ficar em volta deles (cenario 1.5).
PIECES = [
    "*",
    "**",
    "_",
    "__",
    "~",
    "~~",
    "`",
    "```",
    "\\",
    "[",
    "]",
    "(",
    ")",
    "![",
    "- ",
    "* ",
    "1. ",
    "2) ",
    "    ",
    " ",
    "\n",
    "#",
    "> ",
    "|",
    "<b>",
    "</script>",
    "https://",
    "http://",
    "www.",
    "javascript:",
    "data:",
    ".",
    ",",
    "!",
    "?",
    '"',
    "texto",
    "a",
    "5",
    "nome_do",
    "exemplo.com.br",
    "ç",
    "😀",
]


def test_arquivo_de_casos_cobre_o_que_a_tarefa_pede() -> None:
    names = {case["name"] for case in CASES}
    assert len(names) == len(CASES), "nomes de caso repetidos"
    for case in CASES:
        assert set(case) == {"name", "input", "plainText", "firstLink", "segments"}
    assert len(CASES) >= 60


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_strip_markdown_contra_os_casos(case: dict[str, Any]) -> None:
    assert strip_markdown(case["input"]) == case["plainText"]


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_first_link_contra_os_casos(case: dict[str, Any]) -> None:
    assert first_link(case["input"]) == case["firstLink"]


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_leitura_contra_os_trechos_do_aplicativo(case: dict[str, Any]) -> None:
    # A leitura privada do servidor da os mesmos blocos e trechos que o `parse` do
    # aplicativo (T011): e o que garante que os dois lados leem igual.
    assert _parse(case["input"]) == case["segments"]


def test_as_duas_funcoes_sao_exportadas_para_as_outras_specs() -> None:
    # SPEC-028 (push), SPEC-030 (trecho citado) e SPEC-033 (busca) importam daqui.
    assert set(markdown.__all__) == {"strip_markdown", "first_link"}


def test_nenhuma_excecao_em_textos_aleatorios() -> None:
    rng = random.Random(32)
    for _ in range(2000):
        text = "".join(rng.choice(PIECES) for _ in range(rng.randint(0, 60)))
        plain = strip_markdown(text)
        link = first_link(text)
        assert isinstance(plain, str)
        assert link is None or link.lower().startswith(("http://", "https://"))
        # Tirar a marcacao nunca acrescenta linhas nem caracteres.
        assert plain.count("\n") <= text.count("\n")
        assert len(plain) <= len(text)


def test_quebras_de_linha_preservadas_e_sem_corte() -> None:
    text = "**um**\n\n_dois_\n" + "x" * 5000 + "\n"

    plain = strip_markdown(text)

    assert plain == "um\n\ndois\n" + "x" * 5000 + "\n"


def test_link_so_http_e_https() -> None:
    assert (
        first_link("[a](javascript:alert(1)) [b](https://ok.com.br)")
        == "https://ok.com.br"
    )
    assert first_link("mailto:a@b.com tel:123 file:///etc/passwd") is None
    assert first_link("[a](www.a.com.br)") == "https://www.a.com.br"
    assert strip_markdown("[a](www.a.com.br)") == "[a](www.a.com.br)"


@pytest.mark.parametrize(
    "text",
    [
        ("*a " * 1400)[:4000],
        "[" * 4000,
        "![" * 2000,
        "```x\n" * 1000,
        ("**~~*_a" * 600)[:4000],
    ],
    ids=["aberturas-sem-fechamento", "colchetes", "imagens", "cercas", "aninhados"],
)
def test_corpo_de_4000_caracteres_e_rapido(text: str) -> None:
    # A busca do fechamento nao varre a linha de novo a cada abertura: o pior caso
    # do limite de 4.000 caracteres (SPEC-024) fica bem abaixo de meio segundo.
    start = time.perf_counter()
    strip_markdown(text)
    first_link(text)
    assert time.perf_counter() - start < 0.5


def test_link_de_2048_caracteres_e_o_limite() -> None:
    base = "https://exemplo.com.br/"
    no_limite = base + "a" * (2048 - len(base))
    acima = no_limite + "a"

    assert first_link(no_limite) == no_limite
    assert first_link(acima) is None
    # O `www.` conta com o `https://` que ganha (modelo de dados, `link_previews.url`).
    www = "www." + "a" * (2048 - len("https://www."))
    assert first_link(www) == "https://" + www
    assert first_link(www + "a") is None
