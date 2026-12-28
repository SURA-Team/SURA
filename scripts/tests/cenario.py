"""Cenário dos testes das partes: duas specs do Chat, como a SPEC-022 e a SPEC-024.

Só o servidor das Conversas entrou na `dev`. As Mensagens usam esse servidor, e o app delas
usa também a tela das Conversas. Duas specs de Arquivos ainda não têm mapa nem plano.
"""

from __future__ import annotations

from dataclasses import replace

from partes import Projeto, PullRequest, ler_spec

PASTAS = {
    "042": "specs/042-conversas",
    "044": "specs/044-mensagens",
    "045": "specs/045-favoritos",
    "046": "specs/046-etiquetas",
}


def spec_md(numero: str, nome: str, grupo: str) -> str:
    return (
        f"# Especificação da funcionalidade: {nome}\n\n"
        f"**Chave**: SPEC-{numero} | **Grupo**: {grupo} | **Criada em**: 2027-01-04\n\n"
        "## Problema\n\nTexto.\n"
    )


def tasks_md(numero: str, linhas: list[str]) -> str:
    secoes = "\n".join(
        f"## {linha.split('|')[0].strip()}: Título\n\n**Entrega**: algo\n\n- [ ] T001 Fazer\n"
        for linha in linhas
        if not linha.split("|")[0].strip().endswith(("-1", "-2"))
    )
    tabela = "\n".join(f"| {linha} |" for linha in linhas)
    return (
        "# Tarefas\n\n<!-- ## Partes: comentário do modelo -->\n\n## Partes\n\n"
        "| Parte | Entrega | Quem | Usa | Dificuldade | Risco |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        f"{tabela}\n\n{secoes}"
    )


CONVERSAS = tasks_md(
    "042",
    [
        "SPEC-042-1 | Especificação | PO | — | — | —",
        "SPEC-042-2 | Plano, contrato e tarefas | Tech Lead | SPEC-042-1 | — | —",
        "SPEC-042-3 | Telas no Figma | Designer | SPEC-042-2 | — | —",
        "SPEC-042-4 | Servidor das conversas | Dev | SPEC-042-2 | média | alto",
        "SPEC-042-5 | App: lista de conversas | Dev | SPEC-042-3, SPEC-042-4 | fácil | normal",
    ],
)
MENSAGENS = tasks_md(
    "044",
    [
        "SPEC-044-1 | Especificação | PO | — | — | —",
        "SPEC-044-2 | Plano, contrato e tarefas | Tech Lead | SPEC-044-1 | — | —",
        "SPEC-044-3 | Telas no Figma | Designer | SPEC-044-2 | — | —",
        "SPEC-044-4 | Servidor das mensagens | Dev | SPEC-044-2, SPEC-042-4 | difícil | normal",
        "SPEC-044-5 | App: conversa aberta | Dev | SPEC-044-3, SPEC-044-4, SPEC-042-5 | média | normal",
    ],
)

SPECS = [
    ler_spec(
        PASTAS["042"],
        {
            "spec.md": spec_md("042", "Conversas", "chat"),
            "plan.md": "p",
            "tasks.md": CONVERSAS,
        },
    ),
    ler_spec(
        PASTAS["044"],
        {
            "spec.md": spec_md("044", "Mensagens", "chat"),
            "plan.md": "p",
            "tasks.md": MENSAGENS,
        },
    ),
    ler_spec(PASTAS["045"], {"spec.md": spec_md("045", "Favoritos", "arquivos")}),
    ler_spec(PASTAS["046"], {"spec.md": spec_md("046", "Etiquetas", "arquivos")}),
]

PROJETO = Projeto(
    specs={spec.chave: spec for spec in SPECS},
    numeros=frozenset({1, 22, 24, 42, 44, 45, 46}),
    mapas={"chat": ("SPEC-042", "SPEC-044")},
    entregas={
        "SPEC-022": "c022",
        "SPEC-042-1": "c1",
        "SPEC-044-1": "c2",
        "SPEC-042-2": "c3",
        "SPEC-044-2": "c4",
        "SPEC-042-4": "c5",
    },
)


def com(projeto: Projeto = PROJETO, **mudancas) -> Projeto:
    return replace(projeto, **mudancas)


def entregar(*chaves: str, projeto: Projeto = PROJETO) -> Projeto:
    novas = {chave: f"commit-{chave}" for chave in chaves}
    return com(projeto, entregas={**projeto.entregas, **novas})


def pr(
    numero: int, titulo: str, branch: str = "", autor: str = "ana", **resto
) -> PullRequest:
    """Um PR aberto ou, com o número 0, uma branch que está no GitHub sem PR."""

    url = f"https://github.com/SURA-Team/SURA/pull/{numero}" if numero else ""
    return PullRequest(numero, titulo, branch, autor=autor, url=url, **resto)
