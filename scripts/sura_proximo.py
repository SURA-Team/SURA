#!/usr/bin/env python3
"""Diz o próximo passo de cada função, a partir do que está na `dev` e nos PRs abertos.

Chamado pela skill `sura-proximo`. O script mostra o que o Git sabe. O que só o Suricato sabe
(quem é o responsável, telas concluídas, ajustes, decisões e jornadas homologadas) a skill
confere pela conexão, nas partes que aparecem aqui.

Uso:
    python3 scripts/sura_proximo.py dev [qa] [--telas-prontas SPEC-042-3,SPEC-043-3]

Funções: dev, techlead, po, designer e qa. Quem tem duas informa as duas.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable
from pathlib import Path

from partes import (
    CHAVE_DE_PARTE,
    ErroDeLeitura,
    Parte,
    Projeto,
    PullRequest,
    Spec,
    chaves,
    gh,
    ler_projeto,
    raiz_do_repositorio,
    secao,
    tabela,
)

MOSTRAR = 5


def _lista(titulo: str, itens: Iterable[str], vazio: str = "") -> list[str]:
    itens = list(itens)
    if not itens and not vazio:
        return []
    sobra = len(itens) - MOSTRAR
    linhas = [f"### {titulo}", ""]
    linhas += [f"{n}. {item}" for n, item in enumerate(itens[:MOSTRAR], 1)] or [vazio]
    if sobra > 0:
        linhas.append(f"\nE mais {sobra}.")
    return [*linhas, ""]


def _quantas(numero: int, uma: str, varias: str) -> str:
    return f"{numero} {uma if numero == 1 else varias}"


def _descrever(projeto: Projeto, parte: Parte) -> str:
    detalhes = [parte.dificuldade, "risco alto" if parte.risco == "alto" else ""]
    libera = projeto.libera(parte.chave)
    if libera:
        detalhes.append(f"libera {_quantas(libera, 'parte', 'partes')}")
    return " · ".join([f"**{parte}**", *filter(None, detalhes)])


def _espera(projeto: Projeto, parte: Parte) -> str:
    faltas = []
    for chave in projeto.faltam(parte):
        outra, pr = projeto.parte(chave), projeto.pr_de(chave)
        if outra and outra.telas:
            faltas.append(f"as telas ({chave})")
        else:
            faltas.append(f"{outra or chave}" + (f", em {pr}" if pr else ""))
    return f"**{parte}** espera: {'; '.join(faltas)}"


def _mostrar_pr(pr: PullRequest) -> str:
    return f"**{pr.titulo}** · {pr.situacao} · {pr.url or f'`{pr.branch}`'}"


def _e_de(parte: Parte, *papeis: str) -> bool:
    return any(papel in parte.quem.lower() for papel in papeis)


def do_dev(projeto: Projeto) -> list[str]:
    do_time = [p for p in projeto.abertas() if _e_de(p, "dev")]
    livres = [p for p in projeto.livres() if p in do_time]
    esperando = [p for p in do_time if projeto.faltam(p) and not projeto.pr_de(p.chave)]
    return [
        *_lista(
            "Você já começou: termine antes de pegar outra",
            map(_mostrar_pr, projeto.meus()),
        ),
        *_lista(
            "Livres agora",
            (f"{_descrever(projeto, p)} · `{p.branch}`" for p in livres),
            "Nenhuma parte livre. Veja os ajustes no Suricato.",
        ),
        *_lista("Ainda esperando", (_espera(projeto, p) for p in esperando)),
    ]


def do_techlead(projeto: Projeto, revisoes: Iterable[PullRequest] = ()) -> list[str]:
    sem_plano = [spec for spec in projeto.specs.values() if not spec.tem_plano]
    sem_mapa: dict[str, list[Spec]] = {}
    for spec in sem_plano:
        if spec.grupo and spec.grupo not in projeto.mapas:
            sem_mapa.setdefault(spec.grupo, []).append(spec)
    planos = [
        spec
        for spec in sem_plano
        if spec.grupo not in sem_mapa and projeto.pr_de(f"{spec.chave}-2") is None
    ]
    planos.sort(key=lambda spec: _ordem_do_plano(projeto, spec))
    livres = projeto.livres()
    return [
        *_lista("Você já começou", map(_mostrar_pr, projeto.meus())),
        *_lista("Mapa a fazer", (_mapa(projeto, grupo) for grupo in sem_mapa)),
        *_lista(
            "Plano a fazer",
            (
                f"**{spec}**" + (f" · grupo {spec.grupo}" if spec.grupo else "")
                for spec in planos
            ),
        ),
        *_lista(
            "Código de risco alto à espera da sua revisão",
            (f"**{pr.titulo}** · {pr.url}" for pr in revisoes if _pede_revisao(pr)),
        ),
        *_lista(
            "Quem está com o quê",
            (
                f"{pr.autor or 'Alguém'}: {_mostrar_pr(pr)}"
                for pr in projeto.prs
                if pr.chaves
            ),
            "Nenhum PR aberto com chave.",
        ),
        *_lista(
            "Partes livres",
            (f"{_descrever(projeto, p)} · {p.quem}" for p in livres if p.numero > 2),
            "Nenhuma: um mapa ou um plano novo libera trabalho para a equipe.",
        ),
    ]


def _mapa(projeto: Projeto, grupo: str) -> str:
    specs = [spec.chave for spec in projeto.grupos()[grupo]]
    if len(specs) == 1:
        return (
            f"Grupo **{grupo}**, por enquanto só com a {specs[0]}: confirme com PO se vêm "
            "outras ou se ela anda sozinha"
        )
    return f"Grupo **{grupo}**, com {', '.join(specs)} · `/sura-mapa {grupo}`"


def _ordem_do_plano(projeto: Projeto, spec: Spec) -> tuple[str, int, str]:
    """Um grupo de cada vez, do mais antigo ao mais novo, na ordem do mapa dele."""

    do_grupo = projeto.grupos().get(spec.grupo or "", [spec])
    mapa = projeto.mapas.get(spec.grupo or "", ())
    posicao = mapa.index(spec.chave) if spec.chave in mapa else len(mapa)
    return min(outra.chave for outra in do_grupo), posicao, spec.chave


def do_po(projeto: Projeto) -> list[str]:
    em_pr = [
        pr
        for pr in projeto.prs
        if any(
            chave.startswith("SPEC-") and chave.endswith("-1") for chave in pr.chaves
        )
    ]
    esperando = [spec for spec in projeto.specs.values() if not spec.tem_plano]
    return [
        *_lista("Especificações em andamento", map(_mostrar_pr, em_pr)),
        f"O próximo número de spec livre é **{projeto.numero_livre():03d}**.",
        "",
        *_lista("Já na dev, à espera do plano", (f"**{spec}**" for spec in esperando)),
    ]


def do_designer(projeto: Projeto) -> list[str]:
    telas = [p for p in projeto.livres() if p.telas]

    def so_espera_as_telas(parte: Parte) -> int:
        return sum(
            projeto.faltam(outra) == (parte.chave,)
            for outra in projeto.abertas()
            if parte.chave in outra.usa
        )

    telas.sort(
        key=lambda p: (-so_espera_as_telas(p), -projeto.libera(p.chave), p.chave)
    )
    linhas = []
    for numero, parte in enumerate(telas[:MOSTRAR], 1):
        spec, paradas = projeto.specs[parte.spec], so_espera_as_telas(parte)
        motivo = (
            f"{_quantas(paradas, 'parte do app só espera', 'partes do app só esperam')} por ela"
            if paradas
            else "o app também espera outras partes"
        )
        linhas.append(f"{numero}. **{spec}** ({parte.chave}) · {motivo}")
        for tela in tabela(secao(spec.tasks, parte.chave)):
            if tela.get("tela"):
                linhas.append(
                    f"   - {tela['tela']}: {tela.get('o-que-mostra-e-permite', '')}"
                )
    return [
        "### Telas a desenhar",
        "",
        *(
            linhas
            or ["Nenhuma tela à espera: elas aparecem quando um plano entra na dev."]
        ),
        "",
    ]


def do_qa(projeto: Projeto) -> list[str]:
    grupos: dict[str, list[Spec]] = {}
    for spec in projeto.specs.values():
        grupos.setdefault(spec.grupo or str(spec), []).append(spec)
    prontos, faltando = [], []
    for grupo, specs in grupos.items():
        abertas = [
            p for spec in specs for p in spec.partes if not projeto.pronta(p.chave)
        ]
        nomes = ", ".join(spec.chave for spec in specs)
        if not abertas:
            prontos.append(f"**{grupo}** · {nomes}")
        elif any(spec.tem_plano for spec in specs):
            falta = _quantas(len(abertas), "parte", "partes")
            faltando.append(
                (len(abertas), f"**{grupo}** · {nomes} · falta entrar {falta}")
            )
    return [
        *_lista(
            "Jornadas que já podem ser homologadas, uma por vez",
            prontos,
            "Nenhum grupo terminou ainda.",
        ),
        *_lista("Próximos grupos a fechar", (texto for _, texto in sorted(faltando))),
    ]


FUNCOES = {
    "dev": ("Dev", do_dev),
    "techlead": ("Tech Lead", do_techlead),
    "po": ("PO", do_po),
    "designer": ("Designer", do_designer),
    "qa": ("QA", do_qa),
}


def _revisoes_pedidas(raiz: Path) -> list[PullRequest]:
    """PRs em que a revisão da pessoa foi pedida e que não foram fechados sem merge."""

    filtro = ["--search", "review-requested:@me", "--state", "all", "--base", "dev"]
    campos = ["--limit", "100", "--json", "number,title,headRefName,url,state"]
    return [
        PullRequest(item["number"], item["title"], item["headRefName"], url=item["url"])
        for item in json.loads(gh(raiz, "pr", "list", *filtro, *campos) or "[]")
        if item["state"] != "CLOSED"
    ]


def _pede_revisao(pr: PullRequest) -> bool:
    """O risco alto é revisado antes da main, e por isso o PR que já entrou na dev conta.

    Os pedidos que ficaram sem resposta antes de as specs andarem em partes não contam.
    """

    return any(
        CHAVE_DE_PARTE.fullmatch(c) or c.startswith("AJUSTE-") for c in pr.chaves
    )


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Diz o próximo passo de cada função.")
    parser.add_argument("funcoes", nargs="+", choices=list(FUNCOES), metavar="funcao")
    parser.add_argument(
        "--telas-prontas", default="", help="partes de telas já concluídas"
    )
    argumentos = parser.parse_args(argv)

    try:
        raiz = raiz_do_repositorio(Path.cwd())
        projeto = ler_projeto(raiz, chaves(argumentos.telas_prontas))
    except ErroDeLeitura as erro:
        print(f"Não consegui ler o repositório: {erro}", file=sys.stderr)
        return 2

    if projeto.dev_antiga:
        print("> Sem acesso ao GitHub: usei a última cópia da dev.\n")
    elif projeto.sem_prs:
        print("> Não consegui ver os PRs abertos: rode `gh auth login` no terminal.\n")
    for nome in dict.fromkeys(argumentos.funcoes):
        titulo, funcao = FUNCOES[nome]
        print(f"## {titulo}\n")
        extra = (_revisoes_pedidas(raiz),) if nome == "techlead" else ()
        print("\n".join(funcao(projeto, *extra)))

    telas = [p.chave for p in projeto.abertas() if p.telas and not projeto.faltam(p)]
    if telas and {"dev", "techlead", "designer"} & set(argumentos.funcoes):
        print(
            "> O Git não sabe quais telas estão prontas. Confira no Suricato: "
            f"{', '.join(telas)}. As concluídas vão em `--telas-prontas`."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
