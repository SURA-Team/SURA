"""Testes do commit por etapa do Spec Kit (`scripts/speckit_commit.py`).

Cada teste cria um repositório Git temporário, sem tocar no repositório do SURA.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

_CAMINHO = Path(__file__).resolve().parents[1] / "speckit_commit.py"
_SPEC = importlib.util.spec_from_file_location("speckit_commit", _CAMINHO)
speckit_commit = importlib.util.module_from_spec(_SPEC)
assert _SPEC.loader is not None
# O dataclass precisa achar o módulo em sys.modules.
sys.modules["speckit_commit"] = speckit_commit
_SPEC.loader.exec_module(speckit_commit)


def _git(raiz: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=raiz,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout


def _escrever(raiz: Path, caminho: str, texto: str = "conteúdo\n") -> None:
    arquivo = raiz / caminho
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text(texto, encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "dev")
    _git(tmp_path, "config", "user.email", "teste@exemplo.com")
    _git(tmp_path, "config", "user.name", "Teste")
    _git(tmp_path, "config", "core.autocrlf", "false")
    _escrever(tmp_path, "README.md")
    _escrever(tmp_path, ".gitignore", ".specify/feature.json\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "inicial")
    _git(tmp_path, "switch", "-q", "-c", "feat/SPEC-013-responsaveis")
    _escrever(
        tmp_path,
        ".specify/feature.json",
        json.dumps({"feature_directory": "specs/013-responsaveis"}),
    )
    return tmp_path


def _arquivos_do_ultimo_commit(raiz: Path) -> set[str]:
    saida = _git(raiz, "show", "--name-only", "--format=", "HEAD")
    return {linha for linha in saida.splitlines() if linha}


def test_commita_so_a_spec_e_docs_com_a_mensagem_do_sura(repo: Path) -> None:
    _escrever(repo, "specs/013-responsaveis/plan.md")
    _escrever(repo, "docs/04-contratos/openapi/org.yaml")
    _escrever(repo, "services/org-api/main.py")
    _escrever(repo, "AGENTS.md")

    resultado = speckit_commit.executar(
        "after_plan", repo, co_autor="Claude <noreply@anthropic.com>"
    )

    assert resultado.commitado
    assert _arquivos_do_ultimo_commit(repo) == {
        "specs/013-responsaveis/plan.md",
        "docs/04-contratos/openapi/org.yaml",
    }
    assert set(resultado.de_fora) == {"services/org-api/main.py", "AGENTS.md"}
    mensagem = _git(repo, "log", "-1", "--format=%B")
    assert mensagem.splitlines()[0] == "docs(specs): SPEC-013 — plano e contratos"
    assert "Co-Authored-By: Claude <noreply@anthropic.com>" in mensagem


def test_implementacao_inclui_o_codigo(repo: Path) -> None:
    _escrever(repo, "specs/013-responsaveis/tasks.md")
    _escrever(repo, "services/org-api/main.py")
    _escrever(repo, "apps/mobile/src/tela.jsx")

    resultado = speckit_commit.executar("after_implement", repo)

    assert resultado.commitado
    assert _arquivos_do_ultimo_commit(repo) == {
        "specs/013-responsaveis/tasks.md",
        "services/org-api/main.py",
        "apps/mobile/src/tela.jsx",
    }
    assert (
        _git(repo, "log", "-1", "--format=%s").strip()
        == "feat: SPEC-013 — implementação"
    )


@pytest.mark.parametrize("branch", ["main", "dev"])
def test_recusa_branches_protegidas(repo: Path, branch: str) -> None:
    _git(repo, "switch", "-q", "-C", branch)
    _escrever(repo, "specs/013-responsaveis/spec.md")

    with pytest.raises(
        speckit_commit.RecusaError, match="não commita em main nem em dev"
    ):
        speckit_commit.executar("after_specify", repo)


def test_recusa_head_destacado(repo: Path) -> None:
    _git(repo, "switch", "-q", "--detach")

    with pytest.raises(speckit_commit.RecusaError, match="HEAD destacado"):
        speckit_commit.executar("after_specify", repo)


def test_nao_leva_o_que_ja_estava_preparado_fora_da_etapa(repo: Path) -> None:
    _escrever(repo, "AGENTS.md")
    _git(repo, "add", "AGENTS.md")
    _escrever(repo, "specs/013-responsaveis/spec.md")

    speckit_commit.executar("after_specify", repo)

    assert _arquivos_do_ultimo_commit(repo) == {"specs/013-responsaveis/spec.md"}
    assert "AGENTS.md" in _git(repo, "diff", "--cached", "--name-only")


def test_ignora_arquivos_com_cara_de_segredo(repo: Path) -> None:
    _escrever(repo, "services/org-api/.env", "SENHA=x\n")
    _escrever(repo, "services/org-api/.env.example", "SENHA=\n")
    _escrever(repo, "services/org-api/main.py")

    resultado = speckit_commit.executar("after_implement", repo)

    assert resultado.segredos_ignorados == ("services/org-api/.env",)
    assert _arquivos_do_ultimo_commit(repo) == {
        "services/org-api/.env.example",
        "services/org-api/main.py",
    }


def test_sem_alteracao_nao_commita(repo: Path) -> None:
    antes = _git(repo, "rev-parse", "HEAD")

    resultado = speckit_commit.executar("after_analyze", repo)

    assert not resultado.commitado
    assert _git(repo, "rev-parse", "HEAD") == antes


def test_simular_nao_commita(repo: Path) -> None:
    _escrever(repo, "specs/013-responsaveis/spec.md")
    antes = _git(repo, "rev-parse", "HEAD")

    resultado = speckit_commit.executar("after_specify", repo, simular=True)

    assert resultado.arquivos == ("specs/013-responsaveis/spec.md",)
    assert _git(repo, "rev-parse", "HEAD") == antes


def test_commita_arquivo_apagado(repo: Path) -> None:
    _escrever(repo, "docs/antigo.md")
    _git(repo, "add", "docs/antigo.md")
    _git(repo, "commit", "-q", "-m", "antigo")
    (repo / "docs/antigo.md").unlink()

    resultado = speckit_commit.executar("after_plan", repo)

    assert resultado.commitado
    assert not (repo / "docs/antigo.md").exists()
    assert "docs/antigo.md" not in _git(repo, "ls-files")


def test_evento_desconhecido(repo: Path) -> None:
    with pytest.raises(speckit_commit.RecusaError, match="evento desconhecido"):
        speckit_commit.executar("before_plan", repo)


def test_chave_pela_pasta_quando_a_branch_nao_tem() -> None:
    assert (
        speckit_commit.chave_da_spec("chore/outra-coisa", "specs/021-validacao")
        == "SPEC-021"
    )
    assert (
        speckit_commit.chave_da_spec("feat/spec-005-propriedades", "specs/005-x")
        == "SPEC-005"
    )


def test_chave_da_parte_e_recusa_da_pasta_de_outra_spec() -> None:
    chave = speckit_commit.chave_da_spec

    assert chave("feat/SPEC-042-4-servidor", "specs/042-conversas") == "SPEC-042-4"
    with pytest.raises(
        speckit_commit.RecusaError, match="troque pela pasta da SPEC-044"
    ):
        chave("feat/SPEC-044-4-servidor", "specs/042-conversas")


def test_leva_o_mapa_corrigido_pelo_plano(repo: Path) -> None:
    _escrever(repo, "specs/013-responsaveis/plan.md")
    _escrever(repo, "specs/mapas/estrutura.md")
    _escrever(repo, "specs/012-historico/plan.md")

    resultado = speckit_commit.executar("after_plan", repo)

    assert _arquivos_do_ultimo_commit(repo) == {
        "specs/013-responsaveis/plan.md",
        "specs/mapas/estrutura.md",
    }
    assert resultado.de_fora == ("specs/012-historico/plan.md",)


def test_pasta_da_spec_fora_de_specs(repo: Path) -> None:
    _escrever(
        repo, ".specify/feature.json", json.dumps({"feature_directory": "../fora"})
    )

    with pytest.raises(speckit_commit.RecusaError, match="pasta da spec inválida"):
        speckit_commit.executar("after_specify", repo)
