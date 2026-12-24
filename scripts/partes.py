#!/usr/bin/env python3
"""As partes das specs: quais existem, do que dependem e em que situação estão.

Uma spec anda em partes, cada uma com um PR (AGENTS.md, seção "Spec-Driven Development"). A
lista delas fica na tabela `## Partes` do `tasks.md`. Só este módulo lê essa tabela, para:

- `speckit_conferir.py`, que confere cada etapa do Spec Kit antes de ela começar;
- `sura_proximo.py`, que diz o próximo passo de cada função;
- `suricato-sync.mjs`, que cria as subtarefas no Suricato (`--json`);
- a CI, que recusa uma tabela que as ferramentas não conseguem ler (`--validar`).

A situação vem do Git: a parte está pronta quando o PR dela entrou na `dev`, e com alguém
quando há um PR aberto ou uma branch dela no GitHub. As telas não têm PR. Quem sabe delas é o
Suricato, e a skill informa por `--telas-prontas`.

Uso:
    python3 scripts/partes.py --validar
    python3 scripts/partes.py --json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import unicodedata
from collections.abc import Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from pathlib import Path

# Da SPEC-001 à SPEC-041, uma spec era um PR só, e o tasks.md não tem partes.
PRIMEIRA_EM_PARTES = 42

DIFICULDADES = ("fácil", "média", "difícil")
RISCOS = ("normal", "alto")

_SPEC = r"SPEC-\d{3,}(?:-\d{1,2}(?![0-9A-Za-z]))?"
CHAVE = re.compile(
    rf"\b(?:{_SPEC}|AJUSTE-\d+|TASK-[A-Z]+(?:-[A-Z]+)*-\d+)", re.IGNORECASE
)
CHAVE_DE_SPEC = re.compile(rf"\b{_SPEC}", re.IGNORECASE)
CHAVE_DE_PARTE = re.compile(r"\bSPEC-\d{3,}-\d{1,2}(?![0-9A-Za-z])", re.IGNORECASE)
_PASTA = re.compile(r"specs/(\d{3,})-[^/]+")


class ErroDeLeitura(Exception):
    """Não deu para ler o repositório; a mensagem explica o motivo."""


def chaves(texto: str) -> list[str]:
    """As chaves de tarefa citadas num título ou numa branch, em ordem e sem repetir."""

    return list(
        dict.fromkeys(item.group(0).upper() for item in CHAVE.finditer(texto or ""))
    )


def spec_da(chave: str) -> str:
    """`SPEC-042` a partir de `SPEC-042-4` ou da própria `SPEC-042`."""

    return "-".join(chave.upper().split("-")[:2])


def numero_da(chave: str) -> int:
    """O número da spec: 42 a partir de `SPEC-042` ou de `SPEC-042-4`."""

    return int(chave.split("-")[1])


def apelido(texto: str) -> str:
    """Nome curto para arquivo e branch: minúsculas, sem acento e com hífens."""

    letras = unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", letras.lower()).strip("-")


@dataclass(frozen=True)
class Parte:
    chave: str
    entrega: str
    quem: str
    usa: tuple[str, ...] = ()
    dificuldade: str = ""
    risco: str = ""

    @property
    def spec(self) -> str:
        return spec_da(self.chave)

    @property
    def numero(self) -> int:
        return int(self.chave.rsplit("-", 1)[1])

    @property
    def telas(self) -> bool:
        """As telas são a única parte sem PR: quem conclui é a designer, no Suricato."""

        return "designer" in self.quem.lower()

    @property
    def branch(self) -> str:
        nome = {1: "especificacao", 2: "plano"}.get(self.numero) or apelido(
            self.entrega
        )
        if len(nome) > 30:
            nome = nome[:31].rsplit("-", 1)[0]
        return f"feat/{self.chave}-{nome}"

    def __str__(self) -> str:
        return f"{self.chave} — {self.entrega}"


@dataclass(frozen=True)
class Spec:
    chave: str
    nome: str
    pasta: str
    grupo: str | None
    tem_plano: bool
    partes: tuple[Parte, ...]
    tasks: str = field(default="", repr=False)

    def __str__(self) -> str:
        return f"{self.chave} — {self.nome}"


@dataclass(frozen=True)
class PullRequest:
    """Um PR aberto ou, com o número 0, uma branch de parte no GitHub ainda sem PR."""

    numero: int
    titulo: str
    branch: str
    autor: str = ""
    rascunho: bool = False
    url: str = ""

    @property
    def chaves(self) -> list[str]:
        return chaves(f"{self.titulo} {self.branch}")

    @property
    def situacao(self) -> str:
        if not self.numero:
            return "sem PR"
        return "em rascunho" if self.rascunho else "pronto"

    def __str__(self) -> str:
        if not self.numero:
            return f"branch {self.branch}, sem PR"
        return (
            f"PR #{self.numero}, de {self.autor}"
            if self.autor
            else f"PR #{self.numero}"
        )


@dataclass(frozen=True)
class Projeto:
    """O que está na `dev` e o que está em PR aberto."""

    specs: Mapping[str, Spec] = field(default_factory=dict)
    numeros: frozenset[int] = frozenset()
    # O grupo de cada mapa e a ordem dos planos que ele definiu.
    mapas: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    # Chave de parte, ou de spec antiga, e o commit que a levou para a dev.
    entregas: Mapping[str, str] = field(default_factory=dict)
    # O que está com alguém: PR aberto ou branch no GitHub.
    prs: tuple[PullRequest, ...] = ()
    telas_prontas: frozenset[str] = frozenset()
    # As branches desta cópia e as de partes que estão no GitHub.
    branches: tuple[str, ...] = ()
    # O login de quem está usando.
    eu: str = ""
    sem_prs: bool = False
    dev_antiga: bool = False

    def partes(self) -> list[Parte]:
        return [parte for spec in self.specs.values() for parte in spec.partes]

    def parte(self, chave: str) -> Parte | None:
        spec = self.specs.get(spec_da(chave))
        return (
            next((p for p in spec.partes if p.chave == chave), None) if spec else None
        )

    def pr_de(self, chave: str) -> PullRequest | None:
        return next((pr for pr in self.prs if chave in pr.chaves), None)

    def meus(self) -> list[PullRequest]:
        return [pr for pr in self.prs if self.eu and pr.autor == self.eu and pr.chaves]

    def numero_livre(self) -> int:
        """O próximo número de spec, contando a `dev`, os PRs e as branches."""

        textos = (*self.branches, *(f"{pr.titulo} {pr.branch}" for pr in self.prs))
        usados = [
            numero_da(chave)
            for texto in textos
            for chave in chaves(texto)
            if chave.startswith("SPEC-")
        ]
        return max([*self.numeros, *usados, 0]) + 1

    def grupos(self) -> dict[str, list[Spec]]:
        grupos: dict[str, list[Spec]] = {}
        for spec in self.specs.values():
            if spec.grupo:
                grupos.setdefault(spec.grupo, []).append(spec)
        return grupos

    def pronta(self, chave: str) -> bool:
        spec = self.specs.get(spec_da(chave))
        if spec is None:
            # Spec antiga, que era um PR só: vale o merge dela inteira.
            return (
                numero_da(chave) < PRIMEIRA_EM_PARTES
                and spec_da(chave) in self.entregas
            )
        if chave == spec.chave:
            return all(self.pronta(parte.chave) for parte in spec.partes)
        if chave in self.entregas or chave in self.telas_prontas:
            return True
        parte = self.parte(chave)
        if parte is None:
            return False
        if parte.numero == 1:
            return True  # o spec.md está na dev, ou a spec não estaria aqui
        if parte.numero == 2:
            return spec.tem_plano
        # Se o app que usa as telas já entrou, elas estavam prontas.
        return parte.telas and any(
            outra.chave in self.entregas for outra in spec.partes if chave in outra.usa
        )

    def faltam(self, parte: Parte) -> tuple[str, ...]:
        """O que a parte usa e ainda não está pronto."""

        return tuple(chave for chave in parte.usa if not self.pronta(chave))

    def abertas(self) -> list[Parte]:
        return [parte for parte in self.partes() if not self.pronta(parte.chave)]

    def libera(self, chave: str) -> int:
        """Quantas partes abertas esperam por esta, direta ou indiretamente."""

        abertas, alcance, fila = self.abertas(), set(), [chave]
        while fila:
            atual = fila.pop()
            for parte in abertas:
                if atual in parte.usa and parte.chave not in alcance:
                    alcance.add(parte.chave)
                    fila.append(parte.chave)
        return len(alcance - {chave})

    def livres(self) -> list[Parte]:
        """As partes que alguém pode começar agora, da que libera mais trabalho à que menos."""

        livres = [
            parte
            for parte in self.abertas()
            if not self.faltam(parte) and self.pr_de(parte.chave) is None
        ]
        return sorted(livres, key=lambda p: (-self.libera(p.chave), p.spec, p.numero))


# Leitura dos arquivos da spec


def secao(texto: str, titulo: str) -> str:
    """O conteúdo da seção `## titulo`, sem os comentários do modelo."""

    texto = re.sub(r"<!--.*?-->", "", texto, flags=re.DOTALL)
    achado = re.search(
        rf"^##[ \t]+{titulo}\b[^\n]*\n(.*?)(?=^##[ \t]|\Z)",
        texto,
        flags=re.DOTALL | re.MULTILINE | re.IGNORECASE,
    )
    return achado.group(1).strip() if achado else ""


def tabela(texto: str) -> list[dict[str, str]]:
    """As linhas da primeira tabela, com o nome de cada coluna em minúsculas e sem acento."""

    linhas = []
    for linha in texto.splitlines():
        if linha.lstrip().startswith("|"):
            celulas = re.split(r"(?<!\\)\|", linha.strip().strip("|"))
            linhas.append([celula.strip() for celula in celulas])
        elif linhas:
            break
    if len(linhas) < 2:
        return []
    colunas = [apelido(nome) for nome in linhas[0]]
    return [dict(zip(colunas, linha, strict=False)) for linha in linhas[2:]]


def _vazio(texto: str) -> str:
    """Traço na célula quer dizer que não se aplica."""

    return "" if texto.strip() in {"", "-", "—", "–"} else texto.strip()


def ler_partes(tasks_md: str) -> tuple[Parte, ...]:
    partes = []
    for linha in tabela(secao(tasks_md, "Partes")):
        achado = CHAVE_DE_PARTE.search(linha.get("parte", ""))
        if achado:
            usa = CHAVE_DE_SPEC.findall(linha.get("usa", ""))
            partes.append(
                Parte(
                    chave=achado.group(0).upper(),
                    entrega=_vazio(linha.get("entrega", "")),
                    quem=_vazio(linha.get("quem", "")),
                    usa=tuple(dict.fromkeys(chave.upper() for chave in usa)),
                    dificuldade=_vazio(linha.get("dificuldade", "")).lower(),
                    risco=_vazio(linha.get("risco", "")).lower(),
                )
            )
    return tuple(partes)


def ler_spec(pasta: str, arquivos: Mapping[str, str]) -> Spec:
    """Monta a spec a partir do texto dos arquivos da pasta (`spec.md`, `plan.md`, `tasks.md`)."""

    chave = f"SPEC-{_PASTA.match(pasta).group(1)}"
    texto = arquivos.get("spec.md", "")
    titulo = re.search(r"^#[ \t]+(.+)$", texto, flags=re.MULTILINE)
    nome = titulo.group(1).split(":", 1)[-1].strip() if titulo else ""
    grupo = re.search(r"\*\*Grupo\*\*:[ \t]*\[?([^\]|\n]*)", texto)
    grupo = apelido(grupo.group(1)) if grupo else ""
    tasks = arquivos.get("tasks.md", "")
    return Spec(
        chave=chave,
        nome=nome or pasta.rsplit("/", 1)[-1].split("-", 1)[-1].replace("-", " "),
        pasta=pasta,
        grupo=None if grupo in {"", "sozinha", "nome-do-grupo-ou-sozinha"} else grupo,
        tem_plano="plan.md" in arquivos and bool(tasks),
        tasks=tasks,
        # Antes do plano, a spec só tem a parte da especificação e a do próprio plano.
        partes=ler_partes(tasks)
        or (
            Parte(f"{chave}-1", "Especificação", "PO"),
            Parte(
                f"{chave}-2", "Plano, contrato e tarefas", "Tech Lead", (f"{chave}-1",)
            ),
        ),
    )


def ler_ordem(mapa_md: str) -> tuple[str, ...]:
    """A linha `**Ordem dos planos**: SPEC-042, SPEC-044` do mapa de um grupo."""

    linha = re.search(r"\*\*Ordem dos planos\*\*:(.*)", mapa_md)
    citadas = CHAVE_DE_SPEC.findall(linha.group(1)) if linha else []
    return tuple(dict.fromkeys(map(spec_da, citadas)))


# Leitura do repositório


def git(
    raiz: Path, *args: str, entrada: bytes | None = None, espera: int = 60
) -> bytes:
    try:
        processo = subprocess.run(
            ["git", *args],
            check=False,
            cwd=raiz,
            capture_output=True,
            input=entrada,
            timeout=espera,
        )
    except subprocess.TimeoutExpired as erro:
        raise ErroDeLeitura(f"git {args[0]} demorou mais de {espera} s") from erro
    if processo.returncode != 0:
        detalhe = processo.stderr.decode("utf-8", "replace").strip()
        raise ErroDeLeitura(f"git {' '.join(args)} falhou: {detalhe}")
    return processo.stdout


def raiz_do_repositorio(inicio: Path) -> Path:
    return Path(git(inicio, "rev-parse", "--show-toplevel").decode("utf-8").strip())


def referencia_da_dev(raiz: Path) -> str:
    """A `dev` do GitHub; sem ela, a local."""

    for ref in ("origin/dev", "dev"):
        try:
            git(raiz, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
        except ErroDeLeitura:
            continue
        return ref
    raise ErroDeLeitura("não achei a branch dev neste repositório")


def _textos_da_ref(raiz: Path, ref: str, caminhos: list[str]) -> dict[str, str]:
    """Lê vários arquivos de uma vez: no Windows, um processo do Git por arquivo é lento."""

    if not caminhos:
        return {}
    entrada = "".join(f"{ref}:{caminho}\n" for caminho in caminhos).encode("utf-8")
    saida, textos, inicio = git(raiz, "cat-file", "--batch", entrada=entrada), {}, 0
    for caminho in caminhos:
        fim = saida.index(b"\n", inicio)
        tamanho = int(saida[inicio:fim].split()[-1])
        textos[caminho] = saida[fim + 1 : fim + 1 + tamanho].decode("utf-8", "replace")
        inicio = fim + 1 + tamanho + 1
    return textos


def _arquivos(raiz: Path, ref: str | None) -> list[str]:
    if ref is None:
        achados = (raiz / "specs").rglob("*.md")
        return sorted(caminho.relative_to(raiz).as_posix() for caminho in achados)
    saida = git(raiz, "ls-tree", "-r", "-z", "--name-only", ref, "--", "specs")
    return [nome for nome in saida.decode("utf-8").split("\0") if nome.endswith(".md")]


def _ler_specs(raiz: Path, ref: str | None, nomes: Iterable[str]) -> dict[str, Spec]:
    """As specs que andam em partes. Sem `ref`, lê a cópia de trabalho."""

    pastas: dict[str, list[str]] = {}
    for nome in nomes:
        achado = _PASTA.match(nome)
        principal = nome.count("/") == 2
        if achado and principal and int(achado.group(1)) >= PRIMEIRA_EM_PARTES:
            pastas.setdefault(achado.group(0), []).append(nome)
    caminhos = [
        nome
        for lista in pastas.values()
        for nome in lista
        if nome.endswith(("/spec.md", "/plan.md", "/tasks.md"))
    ]
    if ref is None:
        textos = {nome: (raiz / nome).read_text(encoding="utf-8") for nome in caminhos}
    else:
        textos = _textos_da_ref(raiz, ref, caminhos)
    specs = {}
    for pasta, lista in sorted(pastas.items()):
        arquivos = {n.rsplit("/", 1)[1]: textos[n] for n in lista if n in textos}
        if arquivos:
            spec = ler_spec(pasta, arquivos)
            specs[spec.chave] = spec
    return specs


def ler_entregas(historico: str) -> dict[str, str]:
    """As chaves que entraram na `dev` e o commit de cada uma, do mais antigo ao mais novo.

    Cada registro tem o commit, o assunto e o corpo, separados por `\\x1f`. No merge de um PR,
    o assunto traz a branch, e o corpo, o título. Um PR de reversão tira a chave da lista.
    """

    entregas: dict[str, str] = {}
    for registro in historico.split("\x1e"):
        commit, _, resto = registro.strip().partition("\x1f")
        assunto, _, corpo = resto.partition("\x1f")
        texto = assunto
        if assunto.startswith("Merge pull request"):
            texto += " " + corpo.strip().split("\n", 1)[0]
        revertido = len(re.findall("revert", assunto, flags=re.IGNORECASE)) % 2 == 1
        for item in CHAVE_DE_SPEC.finditer(texto):
            chave = item.group(0).upper()
            if revertido:
                entregas.pop(chave, None)
            else:
                entregas.setdefault(chave, commit)
    return entregas


def gh(raiz: Path, *args: str) -> str | None:
    """A resposta do GitHub, ou `None` sem o `gh`, sem login ou sem rede."""

    try:
        processo = subprocess.run(
            ["gh", *args], check=True, cwd=raiz, capture_output=True, timeout=30
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return processo.stdout.decode("utf-8").strip()


def _prs_abertos(raiz: Path) -> list[PullRequest] | None:
    campos = "number,title,headRefName,author,isDraft,url"
    filtro = ["--state", "open", "--base", "dev", "--limit", "200"]
    resposta = gh(raiz, "pr", "list", *filtro, "--json", campos)
    if resposta is None:
        return None
    return [
        PullRequest(
            numero=item["number"],
            titulo=item["title"],
            branch=item["headRefName"],
            autor=(item.get("author") or {}).get("login", ""),
            rascunho=item["isDraft"],
            url=item["url"],
        )
        for item in json.loads(resposta or "[]")
    ]


def _buscar_a_dev(raiz: Path) -> bool:
    try:
        git(raiz, "fetch", "--quiet", "origin", "dev", espera=20)
    except ErroDeLeitura:
        return False
    return True


def _branches_no_github(raiz: Path) -> list[str]:
    try:
        filtro = "refs/heads/feat/SPEC-*"
        saida = git(raiz, "ls-remote", "--heads", "origin", filtro, espera=20)
    except ErroDeLeitura:
        return []
    linhas = saida.decode("utf-8").splitlines()
    return [linha.split("refs/heads/", 1)[1] for linha in linhas]


def carregar(raiz: Path, ref: str, telas_prontas: Iterable[str] = ()) -> Projeto:
    """O que está na `dev`, sem perguntar nada ao GitHub."""

    nomes = _arquivos(raiz, ref)
    mapas = [nome for nome in nomes if nome.startswith("specs/mapas/")]
    formato = "--format=%H%x1f%s%x1f%b%x1e"
    historico = git(raiz, "log", ref, "--first-parent", "--reverse", formato)
    return Projeto(
        specs=_ler_specs(raiz, ref, nomes),
        numeros=frozenset(int(a.group(1)) for a in map(_PASTA.match, nomes) if a),
        mapas={
            Path(nome).stem: ler_ordem(texto)
            for nome, texto in _textos_da_ref(raiz, ref, mapas).items()
        },
        entregas=ler_entregas(historico.decode("utf-8", "replace")),
        telas_prontas=frozenset(chave.upper() for chave in telas_prontas),
    )


def ler_projeto(raiz: Path, telas_prontas: Iterable[str] = ()) -> Projeto:
    """O que está na `dev` e o que está com alguém, perguntando tudo ao mesmo tempo."""

    with ThreadPoolExecutor() as fila:
        atualizou = fila.submit(_buscar_a_dev, raiz)
        abertos = fila.submit(_prs_abertos, raiz)
        remotas = fila.submit(_branches_no_github, raiz)
        login = fila.submit(gh, raiz, "api", "user", "--jq", ".login")
    projeto = carregar(raiz, referencia_da_dev(raiz), telas_prontas)
    formato = "--format=%(refname:lstrip=2)"
    locais = git(raiz, "for-each-ref", formato, "refs/heads").decode("utf-8").split()
    eu = login.result() or "você"
    prs = abertos.result() or []
    com_pr = {pr.branch for pr in prs}
    for branch in remotas.result():
        chave = next((c for c in chaves(branch) if CHAVE_DE_PARTE.fullmatch(c)), None)
        if chave and branch not in com_pr and not projeto.pronta(chave):
            titulo = str(projeto.parte(chave) or branch)
            dono = eu if branch in locais else ""
            prs.append(PullRequest(0, titulo, branch, autor=dono))
    return replace(
        projeto,
        prs=tuple(prs),
        branches=tuple(dict.fromkeys([*locais, *remotas.result()])),
        eu=eu,
        sem_prs=abertos.result() is None,
        dev_antiga=not atualizou.result(),
    )


# Conferência da tabela


def validar(specs: Mapping[str, Spec]) -> list[str]:
    """O que impede as ferramentas de usar a tabela de cada `tasks.md`."""

    problemas = []
    for chave, spec in specs.items():
        if not spec.tasks:
            continue
        linhas = tabela(secao(spec.tasks, "Partes"))
        onde = f"{spec.pasta}/tasks.md"
        if not linhas:
            problemas.append(f'{onde}: falta a tabela da seção "Partes"')
            continue
        lidas = ler_partes(spec.tasks)
        if len(lidas) < len(linhas):
            problemas.append(f"{onde}: há linha sem a chave da parte, como {chave}-4")
        chaves_lidas = [parte.chave for parte in lidas]
        for repetida in sorted({c for c in chaves_lidas if chaves_lidas.count(c) > 1}):
            problemas.append(f"{onde}: {repetida} aparece em duas linhas")
        for parte in lidas:
            problemas += [
                f"{onde}: {parte.chave} {p}" for p in _problemas(parte, spec, specs)
            ]
        ciclo = _ciclo(specs, chaves_lidas)
        if ciclo:
            problemas.append(f"{onde}: dependência em círculo: {' → '.join(ciclo)}")
    return problemas


def _problemas(parte: Parte, spec: Spec, specs: Mapping[str, Spec]) -> Iterable[str]:
    if parte.spec != spec.chave:
        yield f"é de outra spec; aqui ficam só as partes da {spec.chave}"
        return
    if not parte.entrega or not parte.quem:
        yield 'precisa de "Entrega" e "Quem"'
    if parte.numero > 2 and not secao(spec.tasks, parte.chave):
        yield f'não tem a seção "## {parte.chave}: ..." com o que fazer'
    if parte.numero > 3 or (parte.numero == 3 and not parte.telas):
        if parte.dificuldade not in DIFICULDADES:
            yield f"precisa da dificuldade: {', '.join(DIFICULDADES)}"
        if parte.risco not in RISCOS:
            yield f"precisa do risco: {' ou '.join(RISCOS)}"
    for usada in parte.usa:
        outra = specs.get(spec_da(usada))
        if numero_da(usada) < PRIMEIRA_EM_PARTES:
            continue
        if usada == spec_da(usada):
            yield f"usa {usada}; diga qual parte dela, como {usada}-4"
        elif (
            outra
            and (outra.tem_plano or outra is spec)
            and usada not in {p.chave for p in outra.partes}
        ):
            yield f"usa {usada}, que não existe"


def _ciclo(specs: Mapping[str, Spec], inicio: Iterable[str]) -> list[str]:
    """Um caminho que volta ao começo, ou vazio."""

    usa = {parte.chave: parte.usa for spec in specs.values() for parte in spec.partes}

    def seguir(chave: str, caminho: list[str]) -> list[str]:
        if chave in caminho:
            return [*caminho[caminho.index(chave) :], chave]
        for proxima in usa.get(chave, ()):
            achado = seguir(proxima, [*caminho, chave])
            if achado:
                return achado
        return []

    return next((ciclo for chave in inicio if (ciclo := seguir(chave, []))), [])


# Linha de comando


def _para_o_suricato(raiz: Path, specs: Mapping[str, Spec]) -> list[dict]:
    """As specs e as partes, com o texto em Markdown que vira a descrição da tarefa."""

    saida = []
    for spec in specs.values():
        arquivo_da_spec = raiz / spec.pasta / "spec.md"
        texto_da_spec = (
            arquivo_da_spec.read_text(encoding="utf-8")
            if arquivo_da_spec.is_file()
            else ""
        )
        partes = []
        for parte in spec.partes:
            arquivo = {1: "spec.md", 2: "plan.md"}.get(parte.numero, "tasks.md")
            detalhes = [
                f"**Quem**: {parte.quem}",
                f"**Dificuldade**: {parte.dificuldade}" if parte.dificuldade else "",
                f"**Risco**: {parte.risco}" if parte.risco else "",
            ]
            texto = " | ".join(item for item in detalhes if item)
            texto += "\n\n" + secao(spec.tasks, parte.chave)
            partes.append(
                {
                    "chave": parte.chave,
                    "titulo": parte.entrega,
                    "usa": list(parte.usa),
                    "arquivo": f"{spec.pasta}/{arquivo}",
                    "texto": texto.strip(),
                }
            )
        saida.append(
            {
                "chave": spec.chave,
                "titulo": spec.nome,
                "arquivo": f"{spec.pasta}/spec.md",
                "texto": re.sub(r"\A\s*#[^\n]*\n", "", texto_da_spec).strip(),
                "partes": partes,
            }
        )
    return saida


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Lê as partes das specs.")
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument("--validar", action="store_true", help="confere as tabelas")
    modo.add_argument(
        "--json", action="store_true", help="specs e partes, para o Suricato"
    )
    argumentos = parser.parse_args(argv)

    try:
        raiz = raiz_do_repositorio(Path.cwd())
        specs = _ler_specs(raiz, None, _arquivos(raiz, None))
    except ErroDeLeitura as erro:
        print(f"[partes] {erro}", file=sys.stderr)
        return 2
    if argumentos.json:
        print(json.dumps(_para_o_suricato(raiz, specs), ensure_ascii=False, indent=2))
        return 0

    problemas = validar(specs)
    for problema in problemas:
        print(f"[partes] {problema}", file=sys.stderr)
    if not problemas:
        lidos = sum(bool(spec.tasks) for spec in specs.values())
        print(f"[partes] {lidos} tasks.md com partes, sem problema.")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
