"""Testes dos scripts do Suricato, sem enviar nada (`DRY_RUN`)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest
from cenario import CONVERSAS, spec_md

SCRIPTS = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node")


def _rodar(script: str, pasta: Path, **ambiente: str) -> str:
    # Sem o token do GitHub, o script não consulta a API; sem a chave, não envia nada.
    limpo = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("GITHUB_", "SURICATO_"))
    }
    processo = subprocess.run(
        ["node", str(SCRIPTS / script)],
        cwd=pasta,
        env={**limpo, "DRY_RUN": "1", "SURICATO_PARTES": "sim", **ambiente},
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return processo.stdout


def _pr(
    pasta: Path, titulo: str, branch: str, partes: str = "sim", **estado
) -> dict | None:
    """O que seria enviado ao Suricato por este PR, ou `None` se nada fosse."""

    evento = pasta / "evento.json"
    dados = {
        "number": 7,
        "title": titulo,
        "head": {"ref": branch, "sha": "abc"},
        "state": "open",
    }
    dados |= {
        "html_url": "https://github.com/SURA-Team/SURA/pull/7",
        "draft": False,
        **estado,
    }
    evento.write_text(json.dumps({"pull_request": dados}), encoding="utf-8")
    saida = _rodar(
        "suricato-pr.mjs", pasta, GITHUB_EVENT_PATH=str(evento), SURICATO_PARTES=partes
    )
    return json.loads(saida[saida.index("\n{") :]) if "\n{" in saida else None


@pytest.mark.parametrize(
    ("titulo", "branch", "chaves"),
    [
        ("SPEC-042-4 — Servidor", "feat/SPEC-042-4-servidor", ["SPEC-042-4"]),
        ("SPEC-042 — Conversas", "feat/spec-042-4-servidor", ["SPEC-042-4"]),
        ("AJUSTE-015 — Texto do botão", "fix/AJUSTE-015-texto", ["AJUSTE-015"]),
        ("SPEC-028 — Correção", "fix/SPEC-028-2fatores", ["SPEC-028"]),
        ("TASK-INFRA-005 — Nuvem", "chore/TASK-INFRA-005-nuvem", ["TASK-INFRA-005"]),
    ],
)
def test_reconhece_a_chave(
    tmp_path: Path, titulo: str, branch: str, chaves: list[str]
) -> None:
    enviado = _pr(tmp_path, titulo, branch)

    assert enviado["keys"] == chaves
    assert enviado["novas"] == []
    # Os critérios de aceite só existem no arquivo das Tasks antigas.
    assert list(enviado["criteria"]) == [c for c in chaves if c.startswith("TASK-")]


@pytest.mark.parametrize(
    ("estado", "esperado"),
    [
        ({"draft": True}, "draft"),
        ({"draft": False}, "open"),
        ({"state": "closed", "merged": True}, "merged"),
        ({"state": "closed", "merged": False}, "closed"),
    ],
)
def test_estado_do_pr(tmp_path: Path, estado: dict, esperado: str) -> None:
    enviado = _pr(
        tmp_path, "SPEC-042-4 — Servidor", "feat/SPEC-042-4-servidor", **estado
    )

    assert enviado["pr"]["state"] == esperado


def test_pr_da_especificacao_cria_a_spec_e_as_duas_primeiras_partes(
    tmp_path: Path,
) -> None:
    novas = _pr(tmp_path, "SPEC-042-1 — Conversas", "feat/SPEC-042-1-especificacao")[
        "novas"
    ]

    assert [(t["key"], t["parent"], t["blockers"]) for t in novas] == [
        ("SPEC-042", None, []),
        ("SPEC-042-1", "SPEC-042", []),
        ("SPEC-042-2", "SPEC-042", ["SPEC-042-1"]),
    ]
    assert novas[0]["title"] == "SPEC-042 — Conversas"


def test_sem_a_variavel_nada_muda_para_as_partes(tmp_path: Path) -> None:
    assert (
        _pr(tmp_path, "SPEC-042-4 — Servidor", "feat/SPEC-042-4-servidor", partes="")
        is None
    )


def test_plano_na_dev_vira_subtarefas_com_o_que_cada_uma_espera(tmp_path: Path) -> None:
    if not (SCRIPTS.parent / "node_modules" / "marked").is_dir():
        pytest.skip("precisa do pacote marked, que a CI instala")
    pasta = tmp_path / "specs" / "042-conversas"
    pasta.mkdir(parents=True)
    (tmp_path / "docs" / "09-tasks").mkdir(parents=True)
    shutil.copytree(
        SCRIPTS, tmp_path / "scripts", ignore=shutil.ignore_patterns("tests")
    )
    (pasta / "spec.md").write_text(
        spec_md("042", "Conversas", "chat"), encoding="utf-8"
    )
    (pasta / "plan.md").write_text("# Plano\n", encoding="utf-8")
    (pasta / "tasks.md").write_text(CONVERSAS, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)

    saida = _rodar("suricato-sync.mjs", tmp_path)

    assert "5 partes de specs encontradas." in saida
    previa = Path(tempfile.gettempdir()) / "suricato-sync-preview.json"
    tarefas = {t["key"]: t for t in json.loads(previa.read_text(encoding="utf-8"))}
    assert list(tarefas) == ["SPEC-042", *(f"SPEC-042-{n}" for n in range(1, 6))]
    app = tarefas["SPEC-042-5"]
    assert app["title"] == "SPEC-042-5 — App: lista de conversas"
    assert (app["parent"], app["blockers"]) == (
        "SPEC-042",
        ["SPEC-042-3", "SPEC-042-4"],
    )
    assert "<strong>Dificuldade</strong>: fácil" in app["html"]
