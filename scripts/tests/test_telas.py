"""Testes da página das telas: conferência do JSON, soma das posições e desenho."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from telas import SITUACOES, ArquivoErrado, ler, pagina

SCRIPT = Path(__file__).resolve().parents[1] / "telas.py"


def _peca(**campos) -> dict:
    base = {
        "nome": "Reações",
        "em": [[0, 10]],
        "tamanho": [100, 20],
        "situacao": "desta",
    }
    return base | campos


def _arquivo(*pecas: dict, **tela) -> str:
    base = {"nome": "CHAT 22.18", "imagem": "a.png", "tamanho": [390, 844]}
    return json.dumps(
        {"spec": "SPEC-022", "telas": [base | tela | {"pecas": list(pecas)}]}
    )


def test_soma_as_posicoes_porque_no_figma_elas_sao_relativas_ao_grupo() -> None:
    em = [[0, 189], [0, 126], [12, 61], [40, 0], [0, 109]]
    _, (tela,) = ler(_arquivo(_peca(em=em, tamanho=[107, 27])))
    assert (tela.pecas[0].x, tela.pecas[0].y) == (52, 485)
    assert tela.fora_do_frame() == []


def test_acusa_a_peca_que_passa_da_borda() -> None:
    dentro, fora = _peca(tamanho=[390, 20]), _peca(nome="Aviso", em=[[0, 800], [0, 40]])
    _, (tela,) = ler(_arquivo(dentro, fora))
    assert [p.nome for p in tela.fora_do_frame()] == ["Aviso"]


@pytest.mark.parametrize(
    ("texto", "trecho"),
    [
        ("{", "o JSON não abre: linha 1"),
        ('{"spec": "SPEC-022"}', 'falta "telas" em arquivo'),
        ('{"telas": []}', 'a lista "telas" está vazia'),
        (_arquivo(_peca(situacao="erro")), 'a situação "erro" não existe'),
        (_arquivo(_peca(situacao="fora")), 'falta "dona" em "Reações", em CHAT 22.18'),
        (_arquivo(_peca(situacao="na-dev")), 'falta "dona"'),
        (_arquivo({"nome": "Selo"}), 'falta "situacao" em "Selo"'),
    ],
)
def test_o_erro_diz_onde_e_o_que_corrigir(texto: str, trecho: str) -> None:
    with pytest.raises(ArquivoErrado, match=".") as erro:
        ler(texto)
    assert trecho in str(erro.value)


def test_cada_situacao_diz_o_que_fazer_e_quem_e_a_dona() -> None:
    pecas = [_peca(situacao=s, dona="SPEC-030") for s in SITUACOES]
    texto = pagina(*ler(_arquivo(*pecas)))
    for situacao in SITUACOES.values():
        assert f"<span>{situacao.acao} · SPEC-030</span>" in texto


def test_o_texto_do_figma_nao_vira_codigo_na_pagina() -> None:
    peca = _peca(nome="<script>alert(1)</script>", nota='a "b" <i>')
    tela = {"link": 'https://x/"><marca>', "imagem": 'a.png"><marca>'}
    texto = pagina(*ler(_arquivo(peca, **tela)))
    assert "<script>" not in texto
    assert "<marca>" not in texto


def test_pela_linha_de_comando(tmp_path: Path) -> None:
    arquivo = tmp_path / "telas.json"
    arquivo.write_text(_arquivo(_peca(), _peca(em=[[380, 0]])), encoding="utf-8")
    saida = subprocess.run(
        [sys.executable, str(SCRIPT), str(arquivo)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout
    assert (tmp_path / "telas.html").is_file()
    assert "falta a imagem a.png, de CHAT 22.18" in saida
    assert '"Reações" passa da borda de CHAT 22.18' in saida
    assert "Desta spec: 2" in saida


def test_arquivo_errado_sai_com_erro_e_sem_pagina(tmp_path: Path) -> None:
    arquivo = tmp_path / "telas.json"
    arquivo.write_text("{", encoding="utf-8")
    resultado = subprocess.run(
        [sys.executable, str(SCRIPT), str(arquivo)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert resultado.returncode == 1
    assert "o JSON não abre" in resultado.stderr
    assert not (tmp_path / "telas.html").exists()
