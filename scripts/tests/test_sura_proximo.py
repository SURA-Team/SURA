"""Testes de `scripts/sura_proximo.py`: a resposta certa para cada função."""

from __future__ import annotations

import re
from dataclasses import replace

import pytest
from cenario import PROJETO, com, entregar, pr
from partes import Projeto
from sura_proximo import do_designer, do_dev, do_po, do_qa, do_techlead


def _texto(linhas: list[str]) -> str:
    return "\n".join(linhas)


def _bloco(texto: str, titulo: str) -> str:
    """O trecho de um `### titulo` até o próximo."""

    return next((b for b in texto.split("### ") if b.startswith(titulo)), "")


def test_dev_recebe_o_servidor_livre_e_ve_por_que_o_app_espera() -> None:
    texto = _texto(do_dev(PROJETO))

    livres = _bloco(texto, "Livres agora")
    assert (
        "1. **SPEC-044-4 — Servidor das mensagens** · difícil · libera 1 parte"
        in livres
    )
    assert "`feat/SPEC-044-4-servidor-das-mensagens`" in livres
    assert "SPEC-044-5" not in livres
    espera = _bloco(texto, "Ainda esperando")
    assert (
        "**SPEC-042-5 — App: lista de conversas** espera: as telas (SPEC-042-3)\n"
        in espera
    )
    assert (
        "as telas (SPEC-044-3); SPEC-044-4 — Servidor das mensagens; SPEC-042-5"
        in espera
    )


def test_dev_com_parte_aberta_termina_antes_de_pegar_outra() -> None:
    aberto = pr(8, "SPEC-044-4 — Servidor das mensagens", "feat/SPEC-044-4-servidor")
    projeto = com(prs=(aberto,), telas_prontas=frozenset({"SPEC-042-3"}))

    minhas = _texto(do_dev(com(projeto, eu="ana")))
    de_outra = _texto(do_dev(com(projeto, eu="bruno")))

    assert minhas.startswith("### Você já começou: termine antes de pegar outra")
    assert "Você já começou" not in de_outra
    assert "SPEC-042-5" in _bloco(de_outra, "Livres agora")
    assert "SPEC-044-4" not in _bloco(de_outra, "Livres agora")
    assert "SPEC-044-4 — Servidor das mensagens, em PR #8, de ana" in de_outra


def test_parte_com_branch_no_github_e_sem_pr_nao_esta_livre() -> None:
    branch = "feat/SPEC-044-4-servidor"
    aberta = pr(0, "SPEC-044-4 — Servidor das mensagens", branch, autor="")

    dev = _texto(do_dev(com(prs=(aberta,), eu="bruno")))
    lider = _texto(do_techlead(com(prs=(aberta,))))

    assert "SPEC-044-4" not in _bloco(dev, "Livres agora")
    assert "Você já começou" not in dev
    assert (
        "Alguém: **SPEC-044-4 — Servidor das mensagens** · sem PR · "
        "`feat/SPEC-044-4-servidor`"
    ) in _bloco(lider, "Quem está com o quê")


def test_dev_sem_parte_livre_vai_para_os_ajustes() -> None:
    projeto = entregar("SPEC-044-4", "SPEC-042-5", "SPEC-044-5")

    assert "Nenhuma parte livre. Veja os ajustes no Suricato." in _texto(
        do_dev(projeto)
    )


def test_techlead_faz_o_mapa_antes_dos_planos_do_grupo() -> None:
    texto = _texto(do_techlead(PROJETO))

    assert (
        "Grupo **arquivos**, com SPEC-045, SPEC-046 · `/sura-mapa arquivos`"
        in _bloco(texto, "Mapa a fazer")
    )
    assert "Plano a fazer" not in texto


def test_grupo_com_uma_spec_so_pede_confirmacao_antes_do_mapa() -> None:
    specs = {k: v for k, v in PROJETO.specs.items() if k != "SPEC-046"}

    mapa = _bloco(_texto(do_techlead(com(specs=specs))), "Mapa a fazer")

    assert "Grupo **arquivos**, por enquanto só com a SPEC-045: confirme" in mapa


def _planos(projeto: Projeto) -> list[str]:
    bloco = _bloco(_texto(do_techlead(projeto)), "Plano a fazer")
    return re.findall(r"^\d+\. \*\*(SPEC-\d+) ", bloco, flags=re.MULTILINE)


@pytest.mark.parametrize(
    ("mapa", "planos"),
    [
        (("SPEC-046", "SPEC-045"), ["SPEC-046", "SPEC-045"]),
        (("SPEC-046",), ["SPEC-046", "SPEC-045"]),
        ((), ["SPEC-045", "SPEC-046"]),
    ],
)
def test_techlead_recebe_os_planos_na_ordem_do_mapa(
    mapa: tuple[str, ...], planos: list[str]
) -> None:
    projeto = com(mapas={**PROJETO.mapas, "arquivos": mapa})

    assert _planos(projeto) == planos
    assert "**SPEC-045 — Favoritos** · grupo arquivos" in _texto(do_techlead(projeto))


def test_techlead_planeja_um_grupo_de_cada_vez() -> None:
    avisos = replace(PROJETO.specs["SPEC-045"], chave="SPEC-047", grupo="avisos")
    sozinha = replace(PROJETO.specs["SPEC-045"], chave="SPEC-048", grupo=None)
    projeto = com(
        specs={**PROJETO.specs, "SPEC-047": avisos, "SPEC-048": sozinha},
        mapas={"avisos": ("SPEC-047",), "arquivos": ("SPEC-046", "SPEC-045")},
    )

    assert _planos(projeto) == ["SPEC-046", "SPEC-045", "SPEC-047", "SPEC-048"]


def test_techlead_ve_a_equipe_as_partes_livres_e_o_risco_alto() -> None:
    aberto = pr(
        8,
        "SPEC-044-4 — Servidor",
        "feat/SPEC-044-4-servidor",
        autor="ana",
        rascunho=True,
    )
    revisao = pr(6, "SPEC-042-4 — Servidor das conversas")
    projeto = com(prs=(aberto,), telas_prontas=frozenset({"SPEC-042-3"}))

    texto = _texto(do_techlead(projeto, [revisao]))

    assert "ana: **SPEC-044-4 — Servidor** · em rascunho · https" in _bloco(
        texto, "Quem está com o quê"
    )
    assert "SPEC-042-5" in _bloco(texto, "Partes livres")
    assert "SPEC-042-4 — Servidor das conversas" in _bloco(
        texto, "Código de risco alto"
    )


def test_pedido_de_revisao_antigo_nao_aparece_para_o_techlead() -> None:
    revisoes = [
        pr(6, "SPEC-042-4 — Servidor das conversas"),
        pr(7, "AJUSTE-015 — Conferência da permissão"),
        pr(1, "feat(SPEC-041): rascunho no cadastro", "feat/SPEC-041-rascunho"),
        pr(2, "TASK-USER-012 — Contar vínculos", "feat/TASK-USER-012-vinculos"),
    ]

    risco = _bloco(_texto(do_techlead(PROJETO, revisoes)), "Código de risco alto")

    assert "SPEC-042-4" in risco
    assert "AJUSTE-015" in risco
    assert "SPEC-041" not in risco
    assert "TASK-USER-012" not in risco


def test_po_ve_o_que_escreve_e_o_numero_livre() -> None:
    aberto = pr(
        9, "SPEC-047-1 — Especificação de avisos", "feat/SPEC-047-1-especificacao"
    )

    texto = _texto(do_po(com(prs=(aberto,))))

    assert "SPEC-047-1 — Especificação de avisos" in _bloco(
        texto, "Especificações em andamento"
    )
    assert "O próximo número de spec livre é **048**." in texto


def test_designer_comeca_pela_tela_que_segura_o_app() -> None:
    texto = _texto(do_designer(PROJETO))

    assert (
        "1. **SPEC-042 — Conversas** (SPEC-042-3) · 1 parte do app só espera por ela"
        in texto
    )
    assert (
        "2. **SPEC-044 — Mensagens** (SPEC-044-3) · o app também espera outras partes"
        in texto
    )


def test_qa_recebe_a_jornada_so_quando_o_grupo_fecha() -> None:
    aberto = _texto(do_qa(PROJETO))
    fechado = _texto(do_qa(entregar("SPEC-042-5", "SPEC-044-4", "SPEC-044-5")))

    assert "Nenhum grupo terminou ainda." in aberto
    assert "**chat** · SPEC-042, SPEC-044 · falta entrar 5 partes" in aberto
    assert "**chat** · SPEC-042, SPEC-044" in _bloco(fechado, "Jornadas que já podem")
