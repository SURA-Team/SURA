"""Monta a página que mostra, em cada frame do Figma, de que spec é cada peça.

Quem classifica as peças é a skill `sura-telas`, que lê o Figma, o mapa e o
contrato e escreve um JSON. Este script só confere o JSON e desenha a página, para
ela sair sempre igual. A página e as imagens ficam em `.sura/`, fora do Git: o
repositório é público.
"""

from __future__ import annotations

import argparse
import html
import json
import struct
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Situacao:
    titulo: str
    acao: str
    cor: str
    precisa_de_dona: bool = False


LARGURA = 390  # do desenho na página, em pixels

# Cores que o app não usa, para a caixa não se confundir com o desenho.
SITUACOES = {
    "desta": Situacao("Desta spec", "Fazer igual ao frame", "#C2255C"),
    "na-dev": Situacao("Já existe no app", "Usar como está. Não é erro", "#256533"),
    "fora": Situacao(
        "De outra spec ou parte, ainda não entrou",
        "Não construir nem esperar",
        "#6D7182",
        True,
    ),
    "desconhecida": Situacao("Ninguém sabe de quem é", "Perguntar", "#B45309"),
}


class ArquivoErrado(Exception):
    """O JSON não segue o formato. A mensagem diz onde e o que corrigir."""


@dataclass(frozen=True)
class Peca:
    nome: str
    x: float
    y: float
    largura: float
    altura: float
    situacao: str
    dona: str
    nota: str


@dataclass(frozen=True)
class Tela:
    nome: str
    imagem: str
    largura: float
    altura: float
    link: str
    pecas: tuple[Peca, ...]

    def fora_do_frame(self) -> list[Peca]:
        """Peça que passa da borda: quase sempre, uma soma de posições errada."""

        return [
            p
            for p in self.pecas
            if p.x < -1
            or p.y < -1
            or p.x + p.largura > self.largura + 1
            or p.y + p.altura > self.altura + 1
        ]


def ler(texto: str) -> tuple[str, list[Tela]]:
    try:
        dados = json.loads(texto)
    except json.JSONDecodeError as erro:
        raise ArquivoErrado(
            f"o JSON não abre: linha {erro.lineno}, {erro.msg}"
        ) from None
    telas = [_tela(t) for t in _campo(dados, "telas", "arquivo")]
    if not telas:
        raise ArquivoErrado('a lista "telas" está vazia')
    return str(dados.get("spec", "")), telas


def _campo(dados: dict, nome: str, onde: str):
    if not isinstance(dados, dict) or nome not in dados:
        raise ArquivoErrado(f'falta "{nome}" em {onde}')
    return dados[nome]


def _pares(valor: object, formato: str, onde: str) -> list[list[float]]:
    """Confere uma lista de pares de números, como [[0, 132], [16, 24]]."""

    if (
        not isinstance(valor, list)
        or not valor
        or not all(isinstance(par, list) and len(par) == 2 for par in valor)
        or not all(isinstance(n, (int, float)) for par in valor for n in par)
    ):
        raise ArquivoErrado(f"{formato}, em {onde}")
    return valor


def _tamanho(dados: dict, onde: str) -> list[float]:
    formato = '"tamanho" precisa ser [largura, altura]'
    return _pares([_campo(dados, "tamanho", onde)], formato, onde)[0]


def _tela(dados: dict) -> Tela:
    nome = str(_campo(dados, "nome", "uma das telas"))
    largura, altura = _tamanho(dados, nome)
    return Tela(
        nome,
        str(_campo(dados, "imagem", nome)),
        largura,
        altura,
        str(dados.get("link", "")),
        tuple(_peca(p, nome) for p in _campo(dados, "pecas", nome)),
    )


def _peca(dados: dict, tela: str) -> Peca:
    nome = str(_campo(dados, "nome", f"uma peça de {tela}"))
    onde = f'"{nome}", em {tela}'
    situacao = _campo(dados, "situacao", onde)
    if situacao not in SITUACOES:
        raise ArquivoErrado(
            f'a situação "{situacao}" não existe, em {onde}. Use {", ".join(SITUACOES)}'
        )
    dona = str(dados.get("dona", ""))
    if SITUACOES[situacao].precisa_de_dona and not dona:
        raise ArquivoErrado(f'falta "dona" em {onde}: diga de que spec a peça é')
    # No Figma, a posição é relativa à camada de cima. Somam-se todas, desde o frame.
    formato = '"em" precisa ser uma lista de pares, como [[0, 132], [16, 24]]'
    posicoes = _pares(_campo(dados, "em", onde), formato, onde)
    largura, altura = _tamanho(dados, onde)
    return Peca(
        nome,
        sum(x for x, _ in posicoes),
        sum(y for _, y in posicoes),
        largura,
        altura,
        situacao,
        dona,
        str(dados.get("nota", "")),
    )


def altura_errada(tela: Tela, imagem: Path) -> int:
    """A altura que a imagem pede, se for outra. Com a errada, a caixa sai do lugar."""

    with imagem.open("rb") as arquivo:
        cabecalho = arquivo.read(24)
    if not cabecalho.startswith(b"\x89PNG") or len(cabecalho) < 24:
        return 0
    largura, altura = struct.unpack(">II", cabecalho[16:])
    pedida = round(altura * tela.largura / largura)
    return pedida if abs(pedida - tela.altura) > 2 else 0


def pagina(spec: str, telas: Iterable[Tela]) -> str:
    telas = list(telas)
    legenda = "".join(
        f'<li style="--cor:{s.cor}"><b>{s.titulo}</b> {s.acao}</li>'
        for s in SITUACOES.values()
    )
    titulo = html.escape(f"Telas da {spec}" if spec else "Telas")
    return (
        f'<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><title>{titulo}</title>'
        f'<meta name="viewport" content="width=device-width"><style>{ESTILO}</style>'
        f'<h1>{titulo}</h1><ul class="legenda">{legenda}</ul>'
        f"{''.join(map(_desenhar, telas))}</html>"
    )


def _desenhar(tela: Tela) -> str:
    escala = LARGURA / tela.largura
    caixas, linhas = [], []
    # O número fica na margem mais perto da peça, para não cobrir o desenho. Dois na
    # mesma altura ficam um embaixo do outro.
    livre = {"left": 0.0, "right": 0.0}
    for n, peca in sorted(enumerate(tela.pecas, 1), key=lambda item: item[1].y):
        cor = SITUACOES[peca.situacao].cor
        meio = peca.x + peca.largura / 2
        lado = "left" if meio <= tela.largura / 2 else "right"
        topo = max(peca.y * escala, livre[lado])
        livre[lado] = topo + 22
        caixas.append(
            f'<i class="{peca.situacao}" style="--cor:{cor};'
            f"left:{peca.x * escala:.1f}px;top:{peca.y * escala:.1f}px;"
            f'width:{peca.largura * escala:.1f}px;height:{peca.altura * escala:.1f}px">'
            f'</i><b class="{lado}" style="--cor:{cor};top:{topo:.1f}px">{n}</b>'
        )
    for peca in tela.pecas:
        situacao = SITUACOES[peca.situacao]
        dona = f" · {html.escape(peca.dona)}" if peca.dona else ""
        nota = f"<p>{html.escape(peca.nota)}</p>" if peca.nota else ""
        linhas.append(
            f'<li style="--cor:{situacao.cor}"><b>{html.escape(peca.nome)}</b>'
            f"<span>{situacao.acao}{dona}</span>{nota}</li>"
        )
    nome = html.escape(tela.nome)
    if tela.link:
        nome = f'<a href="{html.escape(tela.link, quote=True)}">{nome}</a>'
    return (
        f'<section><h2>{nome}</h2><div class="tela">'
        f'<div class="frame" style="width:{LARGURA}px">'
        f'<img src="{html.escape(tela.imagem, quote=True)}" alt="">{"".join(caixas)}</div>'
        f"<ol>{''.join(linhas)}</ol></div></section>"
    )


ESTILO = """
*{box-sizing:border-box;margin:0}
body{font:17px/1.45 system-ui,sans-serif;color:#202534;background:#FDFBF5;
max-width:1100px;margin:auto;padding:32px 20px}
h1{font-size:30px;color:#1A1265}h2{font-size:21px;margin:44px 0 14px}
a{color:#4A45C0}ul,ol{list-style:none;padding:0}
.legenda{display:flex;flex-wrap:wrap;gap:8px 28px;margin-top:14px}
.legenda li::before{content:"";display:inline-block;width:14px;height:14px;
margin-right:8px;border:3px solid var(--cor);border-radius:4px;vertical-align:-1px}
.tela{display:flex;flex-wrap:wrap;gap:20px;align-items:flex-start}
.frame{position:relative;flex:none;margin:0 36px;outline:1px solid #D2D5DB}
.frame img{display:block;width:100%}
.frame i{position:absolute;outline:1px dashed var(--cor);outline-offset:1px;border-radius:4px}
.frame i.desta{outline:3px solid var(--cor);outline-offset:2px}
.frame b{position:absolute;min-width:26px;padding:0 5px;font:600 14px/20px system-ui;
text-align:center;color:#fff;background:var(--cor);border-radius:4px}
.frame .left{left:-32px}.frame .right{right:-32px}
ol{flex:1;min-width:300px;counter-reset:n}
ol li{counter-increment:n;position:relative;padding:9px 0 9px 42px;
border-top:1px solid #E5E0D2}
ol li::before{content:counter(n);position:absolute;left:0;top:10px;min-width:28px;
font:600 15px/24px system-ui;text-align:center;color:#fff;background:var(--cor);
border-radius:4px}
ol span{display:block;color:var(--cor)}ol p{color:#4D5461}
"""


def main() -> int:
    for saida in (sys.stdout, sys.stderr):
        saida.reconfigure(encoding="utf-8")
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("arquivo", type=Path, help="o JSON escrito pela sura-telas")
    arquivo = argumentos.parse_args().arquivo
    try:
        spec, telas = ler(arquivo.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"[telas] não achei {arquivo}", file=sys.stderr)
        return 1
    except ArquivoErrado as erro:
        print(f"[telas] {erro}", file=sys.stderr)
        return 1
    destino = arquivo.with_suffix(".html")
    destino.write_text(pagina(spec, telas), encoding="utf-8")
    for tela in telas:
        imagem = arquivo.parent / tela.imagem
        if not imagem.is_file():
            print(f"[telas] Atenção: falta a imagem {tela.imagem}, de {tela.nome}")
        elif certa := altura_errada(tela, imagem):
            print(
                f"[telas] Atenção: pela imagem, {tela.nome} tem altura {certa}, "
                f'e não {tela.altura}. Corrija o "tamanho": as caixas saíram do lugar'
            )
        for peca in tela.fora_do_frame():
            print(
                f'[telas] Atenção: "{peca.nome}" passa da borda de {tela.nome}. '
                "Confira a soma das posições"
            )
    pecas = [p.situacao for tela in telas for p in tela.pecas]
    for chave, situacao in SITUACOES.items():
        if chave in pecas:
            print(f"[telas] {situacao.titulo}: {pecas.count(chave)}")
    print(f"[telas] Página: {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
