"""Testes da página das telas: conferência do JSON, soma das posições e desenho."""

from __future__ import annotations

import json
import re
import struct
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


def test_soma_as_posicoes_porque_no_figma_elas_sao_relativas_a_camada_de_cima() -> None:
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
        (_arquivo({"nome": "Selo"}), 'falta "situacao" em "Selo"'),
        (_arquivo(_peca(em=[52, 485])), '"em" precisa ser uma lista de pares'),
        (_arquivo(_peca(em=[])), '"em" precisa ser uma lista de pares'),
        (_arquivo(_peca(em=[["a", 1]])), 'em "Reações", em CHAT 22.18'),
        (_arquivo(_peca(tamanho=107)), '"tamanho" precisa ser [largura, altura]'),
        (_arquivo(_peca(), tamanho=[390]), "[largura, altura], em CHAT 22.18"),
    ],
)
def test_o_erro_diz_onde_e_o_que_corrigir(texto: str, trecho: str) -> None:
    with pytest.raises(ArquivoErrado, match=".") as erro:
        ler(texto)
    assert trecho in str(erro.value)


def test_cada_situacao_diz_o_que_fazer_e_quem_e_a_dona() -> None:
    pecas = [_peca(situacao=s, dona="SPEC-030") for s in SITUACOES]
    texto = pagina(*ler(_arquivo(*pecas, _peca(situacao="na-dev"))))
    for situacao in SITUACOES.values():
        assert f"<span>{situacao.acao} · SPEC-030</span>" in texto
    # O que é do app inteiro, como o topo, não tem spec dona.
    assert "<span>Usar como está. Não é erro</span>" in texto


def test_o_numero_fica_na_margem_e_nao_cobre_outro_numero() -> None:
    abaixo = _peca(em=[[4, 300]], tamanho=[44, 44])
    voltar = _peca(em=[[4, 138]], tamanho=[44, 44])
    titulo = _peca(em=[[54, 138]], tamanho=[232, 44])
    menu = _peca(em=[[342, 138]], tamanho=[44, 44])
    texto = pagina(*ler(_arquivo(abaixo, voltar, titulo, menu)))
    numeros = re.findall(r'"(left|right)" .*?;top:([\d.]+)px">(\d)</b>', texto)
    assert numeros == [
        ("left", "138.0", "2"),
        ("left", "160.0", "3"),
        ("right", "138.0", "4"),
        ("left", "300.0", "1"),
    ]


def test_a_caixa_acompanha_a_largura_do_frame() -> None:
    peca = _peca(em=[[390, 100]], tamanho=[200, 40])
    texto = pagina(*ler(_arquivo(peca, tamanho=[780, 1688])))
    assert "left:195.0px;top:50.0px;width:100.0px;height:20.0px" in texto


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


@pytest.mark.parametrize(("altura", "avisa"), [(1688, False), (1900, True)])
def test_avisa_se_a_altura_nao_e_a_da_imagem(
    tmp_path: Path, altura: int, avisa: bool
) -> None:
    cabecalho = b"\x89PNG\r\n\x1a\n" + b"\0\0\0\rIHDR"
    imagem = cabecalho + struct.pack(">II", 780, altura)
    (tmp_path / "a.png").write_bytes(imagem)
    arquivo = tmp_path / "telas.json"
    arquivo.write_text(_arquivo(_peca()), encoding="utf-8")
    saida = subprocess.run(
        [sys.executable, str(SCRIPT), str(arquivo)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout
    assert ("tem altura" in saida) is avisa
    assert ("CHAT 22.18 tem altura 950, e não 844" in saida) is avisa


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
