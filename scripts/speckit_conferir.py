#!/usr/bin/env python3
"""Confere se dá para começar uma etapa do Spec Kit e, se faltar algo, mostra o caminho.

Chamado pela skill `sura-conferir`, que o gancho `sura.conferir` de `.specify/extensions.yml`
aciona antes de `/speckit-specify`, `/speckit-plan`, `/speckit-tasks` e `/speckit-implement`.
A CI usa o evento `pr` para conferir a chave no título e na branch.

Só avisa: não trava a etapa, não cria branch e não altera arquivo. As regras estão na seção
"Spec-Driven Development" do AGENTS.md.

Uso, com o número, a spec ou a parte que a pessoa pediu. Sem pedido, vale a branch:
    python3 scripts/speckit_conferir.py before_specify [042]
    python3 scripts/speckit_conferir.py before_plan [SPEC-042]
    python3 scripts/speckit_conferir.py before_tasks [SPEC-042]
    python3 scripts/speckit_conferir.py before_implement [SPEC-042-4]
        [--telas-prontas SPEC-042-3]
    python3 scripts/speckit_conferir.py pr --titulo "SPEC-042-4 — Servidor" --branch "feat/..."
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from partes import (
    CHAVE_DE_PARTE,
    PRIMEIRA_EM_PARTES,
    ErroDeLeitura,
    Parte,
    Projeto,
    PullRequest,
    Spec,
    chaves,
    git,
    ler_ordem,
    ler_projeto,
    numero_da,
    raiz_do_repositorio,
    secao,
    spec_da,
)

BRANCHES_PROTEGIDAS = ("main", "dev")
BRANCHES_TECNICAS = ("chore/", "docs/")


@dataclass(frozen=True)
class Aviso:
    problema: str
    caminho: str


@dataclass
class Conferencia:
    """Os avisos são para a pessoa, e as notas, para a IA."""

    etapa: str
    avisos: list[Aviso] = field(default_factory=list)
    notas: list[str] = field(default_factory=list)

    def avisar(self, problema: str, caminho: str) -> None:
        self.avisos.append(Aviso(problema, caminho))


@dataclass(frozen=True)
class Contexto:
    """Onde a pessoa está: a branch, a pasta de `.specify/feature.json` e o que já escreveu."""

    branch: str
    pasta: str | None = None
    textos: dict[str, str] = field(default_factory=dict)
    # As specs que já têm `spec.md` nesta cópia, mesmo sem estar na dev.
    escritas: frozenset[str] = frozenset()
    # Os mapas desta cópia, que o plano pode ter corrigido.
    mapas: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    # Diz se a branch atual já tem um commit da dev.
    tem_commit: Callable[[str], bool] = lambda commit: True

    @property
    def chave_da_branch(self) -> str | None:
        return next((c for c in chaves(self.branch) if c.startswith("SPEC-")), None)

    @property
    def spec_da_pasta(self) -> str | None:
        nome = (self.pasta or "").rstrip("/").rsplit("/", 1)[-1]
        numero = nome.split("-", 1)[0]
        return f"SPEC-{numero}" if numero.isdigit() else None


# O que a pessoa pediu


def _spec_pedida(contexto: Contexto, pedido: str) -> str | None:
    """A chave da spec. Vale o pedido; sem ele, a branch; sem ela, a pasta."""

    citada = next((c for c in chaves(pedido) if c.startswith("SPEC-")), None)
    if citada:
        return spec_da(citada)
    if re.fullmatch(r"\s*\d{3,}\s*", pedido):
        return f"SPEC-{pedido.strip()}"
    if contexto.chave_da_branch:
        return spec_da(contexto.chave_da_branch)
    return contexto.spec_da_pasta


def _parte_pedida(contexto: Contexto, spec: str, pedido: str) -> str | None:
    """A chave da parte, pelo pedido (`SPEC-042-4` ou `4`) ou pela branch."""

    so_o_numero = re.fullmatch(r"\s*(\d{1,2})\s*", pedido)
    citadas = [f"{spec}-{int(so_o_numero.group(1))}"] if so_o_numero else chaves(pedido)
    for chave in (*citadas, contexto.chave_da_branch or ""):
        if CHAVE_DE_PARTE.fullmatch(chave) and spec_da(chave) == spec:
            return chave
    return None


# Conferências que valem para mais de uma etapa


def _sem_spec(conferencia: Conferencia) -> Conferencia:
    conferencia.avisar(
        "não sei qual é a spec", "informe a chave no comando, como SPEC-042"
    )
    return conferencia


def _e_antiga(conferencia: Conferencia, chave: str) -> bool:
    if numero_da(chave) >= PRIMEIRA_EM_PARTES:
        return False
    conferencia.notas.append(f"A {chave} é do formato antigo, sem partes a conferir.")
    return True


def _ir_para_a_branch(projeto: Projeto, chave: str) -> str:
    existente = next((b for b in projeto.branches if chave in chaves(b)), None)
    if existente:
        return f"entre na branch da parte: git fetch origin e git switch {existente}"
    nome = (projeto.parte(chave) or Parte(chave, "", "")).branch
    return f"crie a branch da parte: git switch -c {nome} --no-track origin/dev"


def _conferir_branch(
    conferencia: Conferencia, projeto: Projeto, contexto: Contexto, chave: str
) -> None:
    if contexto.chave_da_branch != chave:
        conferencia.avisar(
            f"a branch atual é {contexto.branch}, e não a da {chave}",
            _ir_para_a_branch(projeto, chave),
        )


def _conferir_pasta(
    conferencia: Conferencia, projeto: Projeto, contexto: Contexto, chave: str
) -> None:
    """Sem a pasta, a skill `speckit-*` para. Com a de outra spec, escreve no lugar errado."""

    if contexto.spec_da_pasta == chave:
        return
    spec = projeto.specs.get(chave)
    certa = spec.pasta if spec else f"specs/{chave.removeprefix('SPEC-')}-..."
    onde = (
        f"aponta para {contexto.pasta}" if contexto.pasta else "não diz a pasta da spec"
    )
    conferencia.avisar(
        f"o trabalho é na {chave}, mas .specify/feature.json {onde}",
        f'grave nele {{"feature_directory": "{certa}"}}',
    )


def _ja_entrou_ou_esta_com_outra_pessoa(
    conferencia: Conferencia, projeto: Projeto, contexto: Contexto, chave: str
) -> bool:
    if chave in projeto.entregas:
        conferencia.avisar(
            f"a {chave} já entrou na dev",
            "se falta algo, mude no PR da parte que está em andamento ou abra um AJUSTE",
        )
        return True
    pr = projeto.pr_de(chave)
    if pr is None or pr.branch == contexto.branch or pr in projeto.meus():
        return False
    conferencia.avisar(
        f"outra pessoa já começou a {chave}: {pr}",
        f"fale com ela antes de continuar. {pr.url}".rstrip(". "),
    )
    return True


def _esperar(pr: PullRequest) -> str:
    return f"espere o merge do {pr}: {pr.url}" if pr.url else f"espere a {pr}"


# Uma função por etapa


def antes_da_spec(
    projeto: Projeto, contexto: Contexto, pedido: str = ""
) -> Conferencia:
    conferencia = Conferencia("escrever a especificação")
    da_branch = contexto.chave_da_branch or ""
    achado = re.search(r"\d{2,4}", pedido)
    if achado is None and spec_da(da_branch) in contexto.escritas:
        # A branch já cumpriu o papel dela: o pedido é de outra funcionalidade.
        conferencia.notas.append(
            f"A {spec_da(da_branch)} já está escrita nesta branch. Se o pedido é mudar "
            "ela, altere o spec.md, sem o /speckit-specify."
        )
    elif achado is None:
        achado = re.search(r"\d{2,4}", da_branch)
    numero = int(achado.group()) if achado else None

    meus = projeto.meus()
    de_outros = {
        numero_da(chave): pr
        for pr in projeto.prs
        if pr.branch != contexto.branch and pr not in meus
        for chave in pr.chaves
        if chave.startswith("SPEC-")
    }
    livre = projeto.numero_livre()
    if numero is None:
        conferencia.notas.append(f"O próximo número livre é {livre:03d}.")
        numero = livre
    elif numero in projeto.numeros or numero in de_outros:
        onde = "na dev" if numero in projeto.numeros else f"em {de_outros[numero]}"
        conferencia.avisar(
            f"o número {numero:03d} já está em uso {onde}",
            f"use o próximo livre: {livre:03d}",
        )
        numero = livre
    _conferir_branch(conferencia, projeto, contexto, f"SPEC-{numero:03d}-1")

    andamento = _specs_em_andamento(projeto, contexto)
    if andamento:
        conferencia.notas.append(
            f"Em andamento: {'; '.join(andamento)}. Se uma delas já trata do pedido, avise "
            "antes de escrever outra. Se a spec usa algo de um grupo, ou o contrário, ela "
            'entra nele. Se não, o campo Grupo é "sozinha".'
        )
    return conferencia


def _specs_em_andamento(projeto: Projeto, contexto: Contexto) -> list[str]:
    abertas = [s for s in projeto.specs.values() if not projeto.pronta(s.chave)]
    listas = {
        f"grupo {grupo}": list(map(str, specs))
        for grupo, specs in projeto.grupos().items()
        if any(spec in abertas for spec in specs)
    }
    listas["sozinhas"] = [str(spec) for spec in abertas if not spec.grupo]
    listas["em PR"] = [
        pr.titulo or pr.branch
        for pr in projeto.prs
        if pr.branch != contexto.branch
        and any(c.startswith("SPEC-") and c.endswith("-1") for c in pr.chaves)
    ]
    return [f"{nome} ({', '.join(itens)})" for nome, itens in listas.items() if itens]


def antes_do_plano(
    projeto: Projeto, contexto: Contexto, pedido: str = ""
) -> Conferencia:
    conferencia = Conferencia("planejar")
    chave = _spec_pedida(contexto, pedido)
    if chave is None:
        return _sem_spec(conferencia)
    if _e_antiga(conferencia, chave):
        return conferencia
    spec = projeto.specs.get(chave)
    if spec is None:
        pr = projeto.pr_de(f"{chave}-1")
        conferencia.avisar(
            f"a especificação da {chave} ainda não está na dev",
            _esperar(pr)
            if pr
            else f"comece pela parte 1, a {chave}-1, com /speckit-specify",
        )
        return conferencia
    if _ja_entrou_ou_esta_com_outra_pessoa(
        conferencia, projeto, contexto, f"{chave}-2"
    ):
        return conferencia
    _conferir_mapa(conferencia, projeto, contexto, spec)
    _conferir_branch(conferencia, projeto, contexto, f"{chave}-2")
    _conferir_pasta(conferencia, projeto, contexto, chave)
    return conferencia


def _conferir_mapa(
    conferencia: Conferencia, projeto: Projeto, contexto: Contexto, spec: Spec
) -> None:
    if not spec.grupo:
        return
    pr = next((pr for pr in projeto.prs if f"mapa-{spec.grupo}" in pr.branch), None)
    if spec.grupo in projeto.mapas:
        ordem = contexto.mapas.get(spec.grupo) or projeto.mapas[spec.grupo]
        if ordem and spec.chave not in ordem:
            conferencia.avisar(
                f'a {spec.chave} entrou no grupo "{spec.grupo}" depois do mapa dele',
                f"rode /sura-mapa {spec.grupo} para incluir a spec, no PR do plano",
            )
    elif len(projeto.grupos()[spec.grupo]) == 1:
        conferencia.avisar(
            f'o grupo "{spec.grupo}" só tem a {spec.chave} na dev',
            "confirme com PO: se vêm outras, o mapa espera por elas; se não, troque o Grupo "
            'para "sozinha" no spec.md, no PR do plano',
        )
    else:
        conferencia.avisar(
            f'o grupo "{spec.grupo}" ainda não tem mapa na dev',
            _esperar(pr) if pr else f"rode /sura-mapa {spec.grupo} antes do plano",
        )


def antes_das_tarefas(
    projeto: Projeto, contexto: Contexto, pedido: str = ""
) -> Conferencia:
    conferencia = Conferencia("escrever as tarefas")
    chave = _spec_pedida(contexto, pedido)
    if chave is None:
        return _sem_spec(conferencia)
    if _e_antiga(conferencia, chave):
        return conferencia
    _conferir_branch(conferencia, projeto, contexto, f"{chave}-2")
    _conferir_pasta(conferencia, projeto, contexto, chave)
    if contexto.spec_da_pasta != chave:
        return conferencia
    if "plan.md" not in contexto.textos:
        conferencia.avisar(
            f"não achei o plan.md em {contexto.pasta}", "rode antes o /speckit-plan"
        )
    for nome, texto in contexto.textos.items():
        if "[NEEDS CLARIFICATION" in texto:
            conferencia.avisar(
                f"o {nome} ainda tem [NEEDS CLARIFICATION]",
                "resolva com a recomendação ou leve a quem decide antes de dividir as partes",
            )
    return conferencia


def antes_do_codigo(
    projeto: Projeto, contexto: Contexto, pedido: str = ""
) -> Conferencia:
    conferencia = Conferencia("programar")
    chave_da_spec = _spec_pedida(contexto, pedido)
    if chave_da_spec is None:
        return _sem_spec(conferencia)
    if _e_antiga(conferencia, chave_da_spec):
        return conferencia
    spec = projeto.specs.get(chave_da_spec)
    if spec is None or not spec.tem_plano:
        pr = projeto.pr_de(f"{chave_da_spec}-2")
        espera = _esperar(pr) if pr else "ele é a parte 2, do Tech Lead"
        conferencia.avisar(
            f"o plano da {chave_da_spec} ainda não está na dev",
            f"{espera}. Enquanto isso, {_em_vez_dela(projeto, contexto)}",
        )
        return conferencia
    chave = _parte_pedida(contexto, spec.chave, pedido)
    parte = projeto.parte(chave) if chave else None
    if parte is None:
        lista = "; ".join(str(p) for p in spec.partes if p.numero > 2 and not p.telas)
        conferencia.avisar(
            f"a {spec.chave} não tem a parte {chave}"
            if chave
            else "não sei qual é a parte",
            f"escolha uma destas: {lista}",
        )
        return conferencia
    if _ja_entrou_ou_esta_com_outra_pessoa(conferencia, projeto, contexto, parte.chave):
        return conferencia

    faltam = projeto.faltam(parte)
    conferencia.notas.append(_escopo(spec, parte))
    if any((usada := projeto.parte(chave)) and usada.telas for chave in parte.usa):
        conferencia.notas.append(
            f"Esta parte tem telas. Antes de programar, siga a /sura-telas {parte.chave}. "
            "No fim, compare a foto do app com o frame, pela mesma skill."
        )
    if any(not (p := projeto.parte(usada)) or not p.telas for usada in faltam):
        lista = "; ".join(_descrever_falta(projeto, usada) for usada in faltam)
        conferencia.avisar(
            f"a {parte} ainda não pode começar, porque espera: {lista}",
            _em_vez_dela(projeto, contexto, menos=parte.chave),
        )
        if contexto.chave_da_branch != parte.chave:
            conferencia.notas.append(
                "Se a pessoa quiser adiantar mesmo assim, primeiro "
                f"{_ir_para_a_branch(projeto, parte.chave)}."
            )
        return conferencia
    if faltam:
        telas = ", ".join(faltam)
        conferencia.avisar(
            f"a {parte.chave} usa as telas da {telas}, e o Git não sabe se elas estão prontas",
            f"confira no Suricato; concluídas, confira de novo com --telas-prontas {telas}",
        )
    outra = _outra_minha(projeto, parte.chave)
    if outra and projeto.pr_de(parte.chave) is None:
        conferencia.avisar(
            f"você já tem uma parte em andamento: {outra.titulo}",
            "termine essa antes, a não ser que ela esteja parada numa decisão",
        )
    _conferir_branch(conferencia, projeto, contexto, parte.chave)
    _conferir_pasta(conferencia, projeto, contexto, spec.chave)
    if contexto.chave_da_branch == parte.chave:
        for usada in parte.usa:
            commit = projeto.entregas.get(usada)
            if commit and not contexto.tem_commit(commit):
                conferencia.avisar(
                    f"a {usada} entrou na dev depois que esta branch saiu dela",
                    "traga a dev para a branch: git merge origin/dev",
                )
                break
    return conferencia


def _descrever_falta(projeto: Projeto, usada: str) -> str:
    outra, pr = projeto.parte(usada), projeto.pr_de(usada)
    if outra and outra.telas:
        return f"as telas ({usada})"
    return f"{outra or usada}" + (f", em {pr}" if pr else "")


def _outra_minha(projeto: Projeto, menos: str) -> PullRequest | None:
    """A parte de código que a pessoa já começou. Cada dev fica com uma por vez."""

    for pr in projeto.meus():
        for chave in pr.chaves:
            de_parte = CHAVE_DE_PARTE.fullmatch(chave)
            if de_parte and chave != menos and int(chave.rsplit("-", 1)[1]) > 2:
                return pr
    return None


def _em_vez_dela(projeto: Projeto, contexto: Contexto, menos: str = "") -> str:
    """O que dá para fazer enquanto a parte espera."""

    minha = _outra_minha(projeto, menos)
    if minha:
        return f"continue a que já está com você: {minha.titulo}"
    atual = projeto.parte(contexto.chave_da_branch or "")
    if atual and atual.chave != menos and not projeto.pronta(atual.chave):
        return f"continue a parte desta branch: {atual}"
    livres = [
        parte
        for parte in projeto.livres()
        if parte.numero > 2 and not parte.telas and parte.chave != menos
    ]
    if livres:
        lista = "; ".join(str(parte) for parte in livres[:3])
        return f"pegue uma parte livre: {lista}"
    return "veja os ajustes no Suricato, porque não há parte livre"


def _escopo(spec: Spec, parte: Parte) -> str:
    """A skill `speckit-implement` faz o tasks.md inteiro se ninguém disser onde parar."""

    texto = secao(spec.tasks, parte.chave)
    tarefas = re.findall(r"^\s*- \[[ xX]\] (T\d+)", texto, flags=re.MULTILINE)
    quais = f" ({tarefas[0]} a {tarefas[-1]})" if len(tarefas) > 1 else ""
    return (
        f"Faça só as tarefas da seção {parte.chave} do tasks.md{quais} e pare. "
        "As outras partes têm o próprio PR."
    )


def do_pr(titulo: str, branch: str) -> Conferencia:
    """A chave no título e na branch liga o PR à subtarefa e diz o que já entrou na dev."""

    conferencia = Conferencia("abrir o PR")
    citadas = list(dict.fromkeys([*chaves(titulo), *chaves(branch)]))
    # A chave da spec não conta quando a da parte também aparece.
    todas = [c for c in citadas if not any(o != c and spec_da(o) == c for o in citadas)]
    exemplo = (
        '"SPEC-042-4 — Servidor das conversas" ou "AJUSTE-015 — Texto do botão Salvar"'
    )
    if not todas:
        tecnica = branch.startswith(BRANCHES_TECNICAS) or branch in BRANCHES_PROTEGIDAS
        if not tecnica:
            conferencia.avisar(
                "o PR está sem chave", f"comece o título por ela, como {exemplo}"
            )
        return conferencia
    if len(todas) > 1:
        conferencia.avisar(
            f"o PR cita mais de uma chave: {', '.join(todas)}",
            "deixe uma parte ou um ajuste por PR, com a mesma chave no título e na branch",
        )
    for chave in citadas:
        inteira = chave.startswith("SPEC-") and chave == spec_da(chave)
        if inteira and numero_da(chave) >= PRIMEIRA_EM_PARTES:
            da_parte = next(
                (c for c in todas if spec_da(c) == chave and c != chave), None
            )
            conferencia.avisar(
                f"a chave {chave} não diz qual é a parte",
                f"use a chave da parte, como {da_parte or f'{chave}-4'}",
            )
    return conferencia


# Linha de comando


def _ler_contexto(raiz: Path) -> Contexto:
    branch = git(raiz, "rev-parse", "--abbrev-ref", "HEAD").decode("utf-8").strip()
    pasta, textos = None, {}
    arquivo = raiz / ".specify" / "feature.json"
    if arquivo.is_file():
        try:
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
            pasta = str(dados["feature_directory"]).replace("\\", "/")
        except (ValueError, KeyError, TypeError):
            pasta = None
    for nome in ("spec.md", "plan.md"):
        if pasta and (raiz / pasta / nome).is_file():
            textos[nome] = (raiz / pasta / nome).read_text(encoding="utf-8")

    def tem_commit(commit: str) -> bool:
        try:
            git(raiz, "merge-base", "--is-ancestor", commit, "HEAD")
        except ErroDeLeitura:
            return False
        return True

    escritas = frozenset(
        f"SPEC-{arquivo.parent.name.split('-', 1)[0]}"
        for arquivo in (raiz / "specs").glob("[0-9]*-*/spec.md")
    )
    mapas = {
        arquivo.stem: ler_ordem(arquivo.read_text(encoding="utf-8"))
        for arquivo in (raiz / "specs" / "mapas").glob("*.md")
    }
    return Contexto(branch, pasta, textos, escritas, mapas, tem_commit)


def _mostrar(conferencia: Conferencia) -> None:
    na_ci = os.environ.get("GITHUB_ACTIONS") == "true"
    for aviso in conferencia.avisos:
        if na_ci:
            print(
                f"::warning title=Processo do SURA::{aviso.problema}. {aviso.caminho}."
            )
        else:
            print(f"[sura-conferir] Atenção: {aviso.problema}.")
            print(f"  O que fazer: {aviso.caminho}.")
    for nota in conferencia.notas:
        print(f"[sura-conferir] {nota}")
    if not conferencia.avisos:
        print(f"[sura-conferir] Tudo certo para {conferencia.etapa}.")


ETAPAS = {
    "before_specify": antes_da_spec,
    "before_plan": antes_do_plano,
    "before_tasks": antes_das_tarefas,
    "before_implement": antes_do_codigo,
}


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="Confere uma etapa antes de ela começar."
    )
    parser.add_argument("evento", choices=[*ETAPAS, "pr"])
    parser.add_argument("pedido", nargs="*", help="número, spec ou parte do comando")
    parser.add_argument(
        "--telas-prontas", default="", help="partes de telas já concluídas"
    )
    parser.add_argument("--titulo", default="", help="título do PR")
    parser.add_argument("--branch", default="", help="branch do PR")
    argumentos = parser.parse_args(argv)

    if argumentos.evento == "pr":
        _mostrar(do_pr(argumentos.titulo, argumentos.branch))
        return 0

    try:
        raiz = raiz_do_repositorio(Path.cwd())
        contexto = _ler_contexto(raiz)
        projeto = ler_projeto(raiz, chaves(argumentos.telas_prontas))
    except ErroDeLeitura as erro:
        print(
            f"[sura-conferir] Não consegui conferir: {erro}. Siga, mas confira à mão."
        )
        return 0

    pedido = " ".join(argumentos.pedido)
    conferencia = ETAPAS[argumentos.evento](projeto, contexto, pedido)
    if projeto.dev_antiga:
        conferencia.avisar(
            "estou sem acesso ao GitHub e usei a última cópia da dev",
            "confira a internet e rode de novo",
        )
    elif projeto.sem_prs:
        conferencia.avisar(
            "não consegui ver os PRs abertos, e outra pessoa pode já ter começado",
            "rode gh auth login no terminal, ou confira no GitHub",
        )
    _mostrar(conferencia)
    return 0


if __name__ == "__main__":
    sys.exit(main())
