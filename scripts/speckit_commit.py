#!/usr/bin/env python3
"""Commit ao fim de cada etapa do Spec Kit, no padrão do SURA.

Chamado pela skill `sura-commit`, que o gancho `sura.commit` de
`.specify/extensions.yml` aciona depois de `/speckit-specify`, `/speckit-clarify`,
`/speckit-plan`, `/speckit-tasks`, `/speckit-analyze`, `/speckit-checklist`,
`/speckit-converge` e `/speckit-implement`.

Regras (seção "Spec-Driven Development" do AGENTS.md):

- recusa `main`, `dev` e HEAD destacado: a IA não commita nessas branches;
- recusa a pasta de uma spec na branch de outra;
- commita só a pasta da spec (`.specify/feature.json`), `specs/mapas/`, `docs/` e, na
  implementação e na convergência, `services/`, `apps/`, `packages/` e `infra/`. O que
  mudou fora disso fica de fora e é listado na saída;
- nunca commita arquivo com cara de segredo (`.env`, chaves, credenciais);
- mensagem em português, com a chave da parte: `docs(specs): SPEC-042-2 — plano e contratos`;
- não faz push e não pula os ganchos do Git.

Uso:
    python3 scripts/speckit_commit.py <evento> [--co-autor "Nome <email>"]
        [--corpo-arquivo caminho] [--simular]

`<evento>` é o nome do gancho, como `after_plan`.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from partes import CHAVE_DE_SPEC, spec_da

BRANCHES_PROTEGIDAS = frozenset({"main", "dev"})

# evento -> (tipo do commit, descrição da etapa, inclui código)
ETAPAS: dict[str, tuple[str, str, bool]] = {
    "after_specify": ("docs", "spec", False),
    "after_clarify": ("docs", "esclarecimentos", False),
    "after_plan": ("docs", "plano e contratos", False),
    "after_tasks": ("docs", "tarefas", False),
    "after_analyze": ("docs", "análise", False),
    "after_checklist": ("docs", "checklist", False),
    "after_converge": ("feat", "convergência", True),
    "after_implement": ("feat", "implementação", True),
}

CAMINHOS_DE_CODIGO = ("services", "apps", "packages", "infra")

PADROES_DE_SEGREDO = (
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "id_rsa*",
    "credentials.json",
    "settings.local.json",
)

# Modelos de configuração sem valores reais podem ser commitados.
MODELOS_PERMITIDOS = (".env.example", ".env.sample", ".env.template")


class RecusaError(Exception):
    """A etapa não pode ser commitada; a mensagem explica o motivo."""


@dataclass(frozen=True)
class Resultado:
    commitado: bool
    mensagem: str
    arquivos: tuple[str, ...]
    de_fora: tuple[str, ...]
    segredos_ignorados: tuple[str, ...]
    sha: str | None = None


def _git(raiz: Path, *args: str, entrada: str | None = None) -> str:
    # Sem check: o código de saída é tratado abaixo, com a mensagem do Git.
    processo = subprocess.run(
        ["git", *args],
        check=False,
        cwd=raiz,
        capture_output=True,
        text=True,
        encoding="utf-8",
        input=entrada,
    )
    if processo.returncode != 0:
        detalhe = (processo.stderr or processo.stdout).strip()
        raise RecusaError(f"git {' '.join(args)} falhou: {detalhe}")
    return processo.stdout


def _raiz(inicio: Path) -> Path:
    return Path(_git(inicio, "rev-parse", "--show-toplevel").strip())


def _branch(raiz: Path) -> str:
    return _git(raiz, "rev-parse", "--abbrev-ref", "HEAD").strip()


def _pasta_da_spec(raiz: Path) -> str:
    arquivo = raiz / ".specify" / "feature.json"
    if not arquivo.is_file():
        raise RecusaError(
            "não achei .specify/feature.json; rode a etapa do Spec Kit antes de commitar"
        )
    try:
        pasta = json.loads(arquivo.read_text(encoding="utf-8"))["feature_directory"]
    except (ValueError, KeyError, TypeError) as erro:
        raise RecusaError(f".specify/feature.json inválido: {erro}") from erro
    caminho = PurePosixPath(str(pasta).replace("\\", "/"))
    if caminho.is_absolute() or ".." in caminho.parts or not caminho.parts:
        raise RecusaError(f"pasta da spec inválida em .specify/feature.json: {pasta}")
    if caminho.parts[0] != "specs":
        raise RecusaError(f"a pasta da spec precisa ficar em specs/: {pasta}")
    return caminho.as_posix()


def chave_da_spec(branch: str, pasta: str) -> str:
    """A chave da parte, pela branch (`SPEC-042-4`); sem ela, a da spec, pela pasta."""

    numero = re.match(r"(\d+)-", PurePosixPath(pasta).name)
    da_pasta = f"SPEC-{numero.group(1)}" if numero else None
    achado = CHAVE_DE_SPEC.search(branch)
    chave = achado.group(0).upper() if achado else da_pasta
    if chave is None:
        raise RecusaError(
            f"não consegui tirar a chave da spec da branch {branch} nem da pasta {pasta}"
        )
    if da_pasta and spec_da(chave) != da_pasta:
        raise RecusaError(
            f"a branch {branch} é da {spec_da(chave)}, mas .specify/feature.json aponta para"
            f" {pasta}. Se o trabalho é da {da_pasta}, leve-o para a branch dela. Se é da"
            f" {spec_da(chave)}, troque pela pasta da {spec_da(chave)}"
        )
    return chave


def montar_mensagem(
    evento: str, chave: str, corpo: str | None, co_autor: str | None
) -> str:
    tipo, etapa, _ = ETAPAS[evento]
    escopo = "(specs)" if tipo == "docs" else ""
    linhas = [f"{tipo}{escopo}: {chave} — {etapa}"]
    if corpo and corpo.strip():
        linhas += ["", corpo.strip()]
    if co_autor and co_autor.strip():
        linhas += ["", f"Co-Authored-By: {co_autor.strip()}"]
    return "\n".join(linhas) + "\n"


def _parece_segredo(caminho: str) -> bool:
    nome = PurePosixPath(caminho).name.lower()
    if nome in MODELOS_PERMITIDOS:
        return False
    return any(fnmatch.fnmatch(nome, padrao) for padrao in PADROES_DE_SEGREDO)


def _caminhos_permitidos(raiz: Path, pasta: str, inclui_codigo: bool) -> list[str]:
    caminhos = [pasta, "specs/mapas", "docs"]
    if inclui_codigo:
        caminhos += list(CAMINHOS_DE_CODIGO)
    return [
        caminho for caminho in caminhos if (raiz / caminho).exists() or caminho == pasta
    ]


def _dentro(caminho: str, permitidos: list[str]) -> bool:
    return any(
        caminho == base or caminho.startswith(base.rstrip("/") + "/")
        for base in permitidos
    )


def _alterados(raiz: Path) -> list[str]:
    """Arquivos modificados, novos ou apagados, preparados ou não, com caminho do repositório."""

    saida = _git(raiz, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    registros = saida.split("\0")
    arquivos: list[str] = []
    indice = 0
    while indice < len(registros):
        registro = registros[indice]
        indice += 1
        if len(registro) < 4:
            continue
        situacao, caminho = registro[:2], registro[3:]
        arquivos.append(caminho)
        if "R" in situacao or "C" in situacao:
            indice += 1  # o nome antigo vem no registro seguinte
    return arquivos


def executar(
    evento: str,
    inicio: Path,
    *,
    corpo: str | None = None,
    co_autor: str | None = None,
    simular: bool = False,
) -> Resultado:
    if evento not in ETAPAS:
        conhecidos = ", ".join(sorted(ETAPAS))
        raise RecusaError(f"evento desconhecido: {evento}. Use um destes: {conhecidos}")

    raiz = _raiz(inicio)
    branch = _branch(raiz)
    if branch == "HEAD":
        raise RecusaError(
            "HEAD destacado: faça checkout da branch da spec antes de commitar"
        )
    if branch in BRANCHES_PROTEGIDAS:
        raise RecusaError(
            f"a branch atual é {branch}: a IA não commita em main nem em dev (AGENTS.md)"
        )

    pasta = _pasta_da_spec(raiz)
    chave = chave_da_spec(branch, pasta)
    _, _, inclui_codigo = ETAPAS[evento]
    permitidos = _caminhos_permitidos(raiz, pasta, inclui_codigo)

    alterados = _alterados(raiz)
    candidatos = [arquivo for arquivo in alterados if _dentro(arquivo, permitidos)]
    segredos = tuple(
        sorted(arquivo for arquivo in candidatos if _parece_segredo(arquivo))
    )
    arquivos = tuple(
        sorted(arquivo for arquivo in candidatos if arquivo not in segredos)
    )
    de_fora = tuple(
        sorted(arquivo for arquivo in alterados if not _dentro(arquivo, permitidos))
    )

    mensagem = montar_mensagem(evento, chave, corpo, co_autor)
    if not arquivos:
        return Resultado(False, mensagem, (), de_fora, segredos)
    if simular:
        return Resultado(False, mensagem, arquivos, de_fora, segredos)

    lista = "\0".join(arquivos) + "\0"
    _git(
        raiz,
        "add",
        "--all",
        "--pathspec-from-file=-",
        "--pathspec-file-nul",
        entrada=lista,
    )
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", suffix=".txt", delete=False
    ) as arquivo_mensagem:
        arquivo_mensagem.write(mensagem)
    try:
        # Com a lista de caminhos, o commit leva só esses arquivos e deixa intacto o
        # que mais estiver preparado no índice.
        _git(
            raiz,
            "commit",
            "-q",
            "-F",
            arquivo_mensagem.name,
            "--pathspec-from-file=-",
            "--pathspec-file-nul",
            entrada=lista,
        )
    finally:
        Path(arquivo_mensagem.name).unlink(missing_ok=True)
    sha = _git(raiz, "rev-parse", "--short", "HEAD").strip()
    return Resultado(True, mensagem, arquivos, de_fora, segredos, sha)


def _ler_corpo(caminho: str | None) -> str | None:
    if not caminho:
        return None
    return Path(caminho).read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
        sys.stderr.reconfigure(errors="replace")

    parser = argparse.ArgumentParser(
        description="Commit ao fim de uma etapa do Spec Kit."
    )
    parser.add_argument("evento", help="gancho que chamou o commit, como after_plan")
    parser.add_argument("--co-autor", help='linha de coautoria, como "Nome <email>"')
    parser.add_argument("--corpo-arquivo", help="arquivo com o corpo da mensagem")
    parser.add_argument(
        "--simular", action="store_true", help="mostra o que faria, sem commitar"
    )
    argumentos = parser.parse_args(argv)

    try:
        resultado = executar(
            argumentos.evento,
            Path.cwd(),
            corpo=_ler_corpo(argumentos.corpo_arquivo),
            co_autor=argumentos.co_autor,
            simular=argumentos.simular,
        )
    except RecusaError as erro:
        print(f"[sura-commit] Recusado: {erro}", file=sys.stderr)
        return 2

    if resultado.segredos_ignorados:
        print("[sura-commit] Ficaram de fora por parecerem segredo:", file=sys.stderr)
        for arquivo in resultado.segredos_ignorados:
            print(f"  - {arquivo}", file=sys.stderr)
    if resultado.de_fora:
        print("[sura-commit] Alterados fora da etapa, não commitados:")
        for arquivo in resultado.de_fora:
            print(f"  - {arquivo}")
    if not resultado.arquivos:
        print(f"[sura-commit] Nada a commitar em {argumentos.evento}.")
        return 0

    titulo = resultado.mensagem.splitlines()[0]
    if argumentos.simular:
        print(
            f"[sura-commit] Simulação: commitaria {len(resultado.arquivos)} arquivo(s) como:"
        )
        print(f"  {titulo}")
        for arquivo in resultado.arquivos:
            print(f"  - {arquivo}")
        return 0
    quantidade = len(resultado.arquivos)
    print(
        f"[sura-commit] {resultado.sha} {titulo} ({quantidade} arquivo(s)). Sem push."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
