"""Testes de `scripts/partes.py`: a tabela do `tasks.md` e a situação de cada parte."""

from __future__ import annotations

import json
import subprocess
from dataclasses import replace
from pathlib import Path

import partes
import pytest
from cenario import MENSAGENS, PASTAS, PROJETO, com, entregar, pr, spec_md, tasks_md
from partes import (
    apelido,
    carregar,
    chaves,
    ler_entregas,
    ler_partes,
    ler_spec,
    validar,
)

RAIZ = Path(__file__).resolve().parents[2]


def _livres(projeto: partes.Projeto) -> list[str]:
    return [parte.chave for parte in projeto.livres()]


# Leitura


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("SPEC-042-4 — Servidor das conversas", ["SPEC-042-4"]),
        ("feat/spec-042-4-servidor", ["SPEC-042-4"]),
        ("feat/SPEC-022-conversas", ["SPEC-022"]),
        ("docs/SPEC-015-016-017-adrs-de-usuarios", ["SPEC-015"]),
        ("feat/SPEC-042-2fatores", ["SPEC-042"]),
        ("fix/AJUSTE-015-texto-do-botao", ["AJUSTE-015"]),
        ("chore/TASK-INFRA-005-nuvem", ["TASK-INFRA-005"]),
        ("SPEC-042-4 e SPEC-042-5, de novo SPEC-042-4", ["SPEC-042-4", "SPEC-042-5"]),
        ("docs: corrige o README", []),
    ],
)
def test_chaves_do_titulo_e_da_branch(texto: str, esperado: list[str]) -> None:
    assert chaves(texto) == esperado


def test_le_a_tabela_do_modelo_do_repositorio() -> None:
    modelo = (RAIZ / ".specify/templates/overrides/tasks-template.md").read_text(
        encoding="utf-8"
    )

    lidas = ler_partes(modelo.replace("[NNN]", "042"))

    assert [parte.numero for parte in lidas] == [1, 2, 3, 4, 5, 6]
    assert [parte.telas for parte in lidas] == [False, False, True, False, False, False]
    assert lidas[3].usa == ("SPEC-042-2", "SPEC-022-4")
    assert lidas[4].usa == ("SPEC-042-3", "SPEC-042-4")


@pytest.mark.parametrize(
    ("grupo", "esperado"),
    [
        ("arquivos", "arquivos"),
        ("[Arquivos e fotos](../mapas/arquivos-e-fotos.md)", "arquivos-e-fotos"),
        ("sozinha", None),
        ('[nome do grupo, ou "sozinha"]', None),
    ],
)
def test_le_o_nome_e_o_grupo_da_spec(grupo: str, esperado: str | None) -> None:
    spec = ler_spec(PASTAS["045"], {"spec.md": spec_md("045", "Favoritos", grupo)})

    assert (spec.chave, spec.nome, spec.grupo) == ("SPEC-045", "Favoritos", esperado)


def test_spec_sem_plano_tem_so_as_duas_primeiras_partes() -> None:
    spec = PROJETO.specs["SPEC-045"]

    assert [str(parte) for parte in spec.partes] == [
        "SPEC-045-1 — Especificação",
        "SPEC-045-2 — Plano, contrato e tarefas",
    ]
    assert not spec.tem_plano


@pytest.mark.parametrize(
    ("chave", "esperado"),
    [
        ("SPEC-042-1", "feat/SPEC-042-1-especificacao"),
        ("SPEC-042-2", "feat/SPEC-042-2-plano"),
        ("SPEC-042-5", "feat/SPEC-042-5-app-lista-de-conversas"),
    ],
)
def test_nome_da_branch(chave: str, esperado: str) -> None:
    assert PROJETO.parte(chave).branch == esperado


def test_apelido_sem_acento() -> None:
    assert apelido("Edição de Usuário (admin)") == "edicao-de-usuario-admin"


# O que entrou na dev


def _historico(*registros: tuple[str, str]) -> str:
    return "\x1e\n".join(
        f"c{numero}\x1f{assunto}\x1f{corpo}"
        for numero, (assunto, corpo) in enumerate(registros)
    )


def test_entregas_pelo_merge_e_pelo_squash() -> None:
    entregas = ler_entregas(
        _historico(
            (
                "Merge pull request #198 from SURA-Team/feat/SPEC-022-conversas",
                "Conversas",
            ),
            (
                "Merge pull request #231 from SURA-Team/feat/SPEC-042-4-servidor",
                "Servidor",
            ),
            (
                "Merge pull request #232 from SURA-Team/ajuste",
                "SPEC-042-3 — Telas\n\nSPEC-099-1",
            ),
            ("SPEC-042-5 — App: lista (#240)", "usa a SPEC-044-4"),
        )
    )

    assert entregas == {
        "SPEC-022": "c0",
        "SPEC-042-4": "c1",
        "SPEC-042-3": "c2",
        "SPEC-042-5": "c3",
    }


def test_reversao_tira_a_parte_da_dev_e_a_volta_devolve() -> None:
    merge = ("Merge pull request #231 from SURA-Team/feat/SPEC-042-4-servidor", "")
    reversao = (
        "Merge pull request #232 from SURA-Team/revert-231-feat/SPEC-042-4-servidor",
        "",
    )
    volta = ('Revert "Revert "SPEC-042-4 — Servidor (#231)""', "")

    assert ler_entregas(_historico(merge, reversao)) == {}
    assert ler_entregas(_historico(merge, reversao, volta)) == {"SPEC-042-4": "c2"}


# Situação de cada parte


def test_servidor_pronto_libera_o_servidor_da_outra_spec_e_segura_o_app() -> None:
    assert "SPEC-044-4" in _livres(PROJETO)
    assert "SPEC-044-5" not in _livres(PROJETO)
    assert PROJETO.faltam(PROJETO.parte("SPEC-044-5")) == (
        "SPEC-044-3",
        "SPEC-044-4",
        "SPEC-042-5",
    )


def test_sem_o_servidor_o_da_outra_spec_nao_comeca() -> None:
    entregas = {k: v for k, v in PROJETO.entregas.items() if k != "SPEC-042-4"}
    projeto = com(entregas=entregas)

    assert "SPEC-044-4" not in _livres(projeto)
    assert "SPEC-042-4" in _livres(projeto)


def test_telas_prontas_vem_do_suricato() -> None:
    assert "SPEC-042-5" not in _livres(PROJETO)
    assert "SPEC-042-5" in _livres(com(telas_prontas=frozenset({"SPEC-042-3"})))


def test_app_na_dev_prova_que_as_telas_estavam_prontas() -> None:
    assert entregar("SPEC-042-5").pronta("SPEC-042-3")


def test_parte_com_pr_aberto_nao_esta_livre() -> None:
    projeto = com(prs=(pr(7, "SPEC-044-4 — Servidor", "feat/SPEC-044-4-servidor"),))

    assert "SPEC-044-4" not in _livres(projeto)


def test_a_primeira_livre_e_a_que_libera_mais() -> None:
    entregas = {k: v for k, v in PROJETO.entregas.items() if k != "SPEC-042-4"}
    projeto = com(entregas=entregas)

    # O servidor das Conversas segura o app delas, o servidor das Mensagens e o app destas.
    assert projeto.libera("SPEC-042-4") == 3
    assert _livres(projeto)[0] == "SPEC-042-4"


def test_spec_antiga_e_spec_que_nao_existe() -> None:
    assert PROJETO.pronta("SPEC-022-4")
    assert not PROJETO.pronta("SPEC-099-4")
    # Um PR de documento que só cita a spec não entrega as partes dela.
    assert not entregar("SPEC-099").pronta("SPEC-099-4")
    assert not entregar("SPEC-042").pronta("SPEC-042")


def test_spec_inteira_fica_pronta_com_todas_as_partes() -> None:
    assert not PROJETO.pronta("SPEC-042")
    assert entregar("SPEC-042-5").pronta("SPEC-042")


# Validação


def _problemas(tasks: str, numero: str = "044") -> str:
    spec = replace(
        PROJETO.specs[f"SPEC-{numero}"], partes=ler_partes(tasks), tasks=tasks
    )
    return "\n".join(validar({**PROJETO.specs, spec.chave: spec}))


def test_tabela_certa_nao_tem_problema() -> None:
    assert _problemas(MENSAGENS) == ""


@pytest.mark.parametrize(
    ("trecho", "troca", "esperado"),
    [
        ("## Partes\n", "## Outra\n", 'falta a tabela da seção "## Partes"'),
        ("## Partes\n", "## Partes da spec\n", 'falta a tabela da seção "## Partes"'),
        ("| SPEC-044-1 |", "| SPEC-044-6 |", "falta a linha da SPEC-044-1"),
        ("| SPEC-044-2 |", "| SPEC-044-6 |", "falta a linha da SPEC-044-2"),
        ("| SPEC-044-4 |", "| Servidor |", "há linha sem a chave da parte"),
        ("| SPEC-044-5 |", "| SPEC-044-4 |", "SPEC-044-4 aparece em duas linhas"),
        ("| SPEC-044-5 |", "| SPEC-042-9 |", "SPEC-042-9 é de outra spec"),
        (
            "## SPEC-044-4:",
            "## Servidor:",
            'SPEC-044-4 não tem a seção "## SPEC-044-4: ..."',
        ),
        (
            "| difícil |",
            "| muito |",
            "SPEC-044-4 precisa da dificuldade: fácil, média, difícil",
        ),
        (
            "| difícil | normal",
            "| difícil | baixo",
            "SPEC-044-4 precisa do risco: normal ou alto",
        ),
        (
            "SPEC-042-4 | difícil",
            "SPEC-042 | difícil",
            "usa SPEC-042; diga qual parte dela",
        ),
        (
            "SPEC-042-4 | difícil",
            "SPEC-042-9 | difícil",
            "usa SPEC-042-9, que não existe",
        ),
        ("SPEC-042-4 | difícil", "SPEC-044-5 | difícil", "dependência em círculo"),
        (
            "| Servidor das mensagens |",
            "| — |",
            'SPEC-044-4 precisa de "Entrega" e "Quem"',
        ),
    ],
)
def test_diz_o_que_corrigir_na_tabela(trecho: str, troca: str, esperado: str) -> None:
    assert trecho in MENSAGENS

    assert esperado in _problemas(MENSAGENS.replace(trecho, troca, 1))


def test_parte_de_spec_sem_plano_ainda_nao_da_para_conferir() -> None:
    tasks = MENSAGENS.replace("SPEC-042-4 | difícil", "SPEC-045-4 | difícil")

    assert _problemas(tasks) == ""


# Repositório de verdade


def _git(raiz: Path, *args: str) -> None:
    identidade = ["-c", "user.name=Teste", "-c", "user.email=teste@exemplo.com"]
    subprocess.run(
        ["git", *identidade, *args], cwd=raiz, check=True, capture_output=True
    )


def test_le_as_specs_o_mapa_e_o_historico_da_dev(tmp_path: Path) -> None:
    arquivos = {
        "specs/022-conversas-antigas/spec.md": "# Antiga",
        "specs/042-conversas/spec.md": spec_md("042", "Conversas", "chat"),
        "specs/042-conversas/plan.md": "# Plano",
        "specs/042-conversas/tasks.md": tasks_md(
            "042",
            ["SPEC-042-4 | Servidor das conversas | Dev | SPEC-022-4 | média | alto"],
        ),
        "specs/mapas/chat.md": "**Ordem dos planos**: SPEC-044, SPEC-042\n\nSPEC-099",
        "specs/mapas/antigo.md": "# Mapa sem a ordem",
    }
    for caminho, texto in arquivos.items():
        (tmp_path / caminho).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / caminho).write_text(texto, encoding="utf-8")
    _git(tmp_path, "init", "-q", "-b", "dev")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "SPEC-022 — Conversas (#10)")

    projeto = carregar(tmp_path, "dev")

    assert projeto.numeros == {22, 42}
    assert projeto.mapas == {"chat": ("SPEC-044", "SPEC-042"), "antigo": ()}
    assert projeto.specs["SPEC-042"].nome == "Conversas"
    assert projeto.specs["SPEC-042"].tem_plano
    assert _livres(projeto) == ["SPEC-042-4"]


def _dev_com_a_spec_042(raiz: Path) -> Path:
    """Um GitHub de mentira, com o plano da SPEC-042 na `dev`, e a cópia de quem programa."""

    origem, copia = raiz / "origem", raiz / "copia"
    pasta = origem / "specs/042-conversas"
    pasta.mkdir(parents=True)
    (pasta / "spec.md").write_text(spec_md("042", "Conversas", "chat"), "utf-8")
    (pasta / "plan.md").write_text("# Plano", "utf-8")
    linhas = [
        "SPEC-042-4 | Servidor das conversas | Dev | — | média | alto",
        "SPEC-042-6 | Servidor dos grupos | Dev | — | média | normal",
        "SPEC-042-7 | Servidor dos canais | Dev | — | média | normal",
    ]
    (pasta / "tasks.md").write_text(tasks_md("042", linhas), "utf-8")
    _git(origem, "init", "-q", "-b", "dev")
    _git(origem, "add", ".")
    _git(origem, "commit", "-q", "-m", "SPEC-042-2 — Plano (#10)")
    _git(raiz, "clone", "-q", str(origem), str(copia))
    return copia


def test_branch_no_github_sem_pr_conta_como_comecada(
    tmp_path: Path, monkeypatch
) -> None:
    copia = _dev_com_a_spec_042(tmp_path)
    # Uma parte de outra pessoa, uma minha e nenhum acesso à lista de PRs.
    _git(tmp_path / "origem", "branch", "feat/SPEC-042-4-servidor")
    _git(copia, "switch", "-q", "-c", "feat/SPEC-042-6-servidor-dos-grupos")
    _git(copia, "push", "-q", "origin", "HEAD")
    monkeypatch.setattr(partes, "gh", lambda *args: None)

    projeto = partes.ler_projeto(copia)

    assert projeto.sem_prs
    assert not projeto.dev_antiga
    assert _livres(projeto) == ["SPEC-042-7"]
    assert [pr.titulo for pr in projeto.meus()] == ["SPEC-042-6 — Servidor dos grupos"]
    de_outra = projeto.pr_de("SPEC-042-4")
    assert str(de_outra) == "branch feat/SPEC-042-4-servidor, sem PR"


def test_pr_aberto_vale_no_lugar_da_branch(tmp_path: Path, monkeypatch) -> None:
    copia = _dev_com_a_spec_042(tmp_path)
    _git(tmp_path / "origem", "branch", "feat/SPEC-042-4-servidor")
    aberto = {
        "number": 12,
        "title": "SPEC-042-4 — Servidor das conversas",
        "headRefName": "feat/SPEC-042-4-servidor",
        "author": {"login": "ana"},
        "isDraft": True,
        "url": "https://github.com/SURA-Team/SURA/pull/12",
    }
    respostas = {"pr": json.dumps([aberto]), "api": "ana"}
    monkeypatch.setattr(partes, "gh", lambda raiz, *args: respostas[args[0]])

    projeto = partes.ler_projeto(copia, ["spec-042-3"])

    assert [str(pr) for pr in projeto.prs] == ["PR #12, de ana"]
    assert [pr.numero for pr in projeto.meus()] == [12]
    assert projeto.telas_prontas == {"SPEC-042-3"}
    assert not projeto.sem_prs


def test_sem_rede_usa_a_ultima_copia_da_dev(tmp_path: Path, monkeypatch) -> None:
    copia = _dev_com_a_spec_042(tmp_path)
    _git(copia, "remote", "set-url", "origin", str(tmp_path / "nao-existe"))
    monkeypatch.setattr(partes, "gh", lambda *args: None)

    projeto = partes.ler_projeto(copia)

    assert projeto.dev_antiga
    assert _livres(projeto) == ["SPEC-042-4", "SPEC-042-6", "SPEC-042-7"]


def test_numero_livre_conta_a_dev_os_prs_e_as_branches() -> None:
    aberto = pr(9, "SPEC-047-1 — Avisos", "feat/SPEC-047-1-especificacao")

    assert PROJETO.numero_livre() == 47
    assert com(prs=(aberto,)).numero_livre() == 48
    assert com(branches=("dev", "feat/SPEC-050-1-especificacao")).numero_livre() == 51
