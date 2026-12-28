"""Testes de `scripts/speckit_conferir.py`: cada erro comum tem um aviso e um caminho."""

from __future__ import annotations

from dataclasses import replace

import pytest
import speckit_conferir
from cenario import MENSAGENS, PROJETO, com, entregar, pr
from speckit_conferir import (
    Conferencia,
    Contexto,
    antes_da_spec,
    antes_das_tarefas,
    antes_do_codigo,
    antes_do_plano,
    do_pr,
)


def _contexto(branch: str, pasta: str | None = None, **resto) -> Contexto:
    return Contexto(branch, pasta, **resto)


def _texto(conferencia: Conferencia) -> str:
    avisos = [f"{aviso.problema} => {aviso.caminho}" for aviso in conferencia.avisos]
    return "\n".join([*avisos, *conferencia.notas])


NA_044_4 = _contexto("feat/SPEC-044-4-servidor", "specs/044-mensagens")


# Antes da especificação


def test_da_o_proximo_numero_livre_e_as_specs_em_andamento() -> None:
    projeto = com(prs=(pr(9, "SPEC-047-1 — Avisos", "feat/SPEC-047-1-especificacao"),))

    texto = _texto(antes_da_spec(projeto, _contexto("dev")))

    assert "O próximo número livre é 048" in texto
    assert "git switch -c feat/SPEC-048-1-especificacao --no-track origin/dev" in texto
    assert "grupo chat (SPEC-042 — Conversas, SPEC-044 — Mensagens)" in texto
    assert "grupo arquivos (SPEC-045 — Favoritos, SPEC-046 — Etiquetas)" in texto
    assert "em PR (SPEC-047-1 — Avisos)" in texto


@pytest.mark.parametrize(
    ("grupo", "trecho"),
    [(None, "sozinhas (SPEC-045 — "), ("arquivos", "grupo arquivos (SPEC-045 — ")],
)
def test_a_spec_so_aparece_enquanto_esta_aberta(grupo: str | None, trecho: str) -> None:
    aberta = replace(PROJETO.specs["SPEC-045"], grupo=grupo)
    projeto = com(specs={"SPEC-045": aberta})
    pronta = com(specs={"SPEC-045": replace(aberta, partes=())})

    assert trecho in _texto(antes_da_spec(projeto, _contexto("dev")))
    assert "Em andamento" not in _texto(antes_da_spec(pronta, _contexto("dev")))


def test_outra_spec_na_branch_de_uma_ja_escrita_pede_branch_nova() -> None:
    branch = "feat/SPEC-047-1-especificacao"
    projeto = com(prs=(pr(9, "SPEC-047-1 — Avisos", branch),), eu="ana")

    escrita = _contexto(branch, escritas=frozenset({"SPEC-047"}))
    outra = _texto(antes_da_spec(projeto, escrita, "quero marcar mensagens"))
    com_numero = _texto(antes_da_spec(projeto, escrita, "048"))
    a_mesma = antes_da_spec(projeto, escrita, "047")

    nova = "git switch -c feat/SPEC-048-1-especificacao --no-track origin/dev"
    assert nova in outra
    assert "A SPEC-047 já está escrita nesta branch" in outra
    assert nova in com_numero
    assert "já está escrita" not in com_numero
    assert "A SPEC-047 já está escrita nesta branch" in _texto(a_mesma)
    assert not a_mesma.avisos
    assert not antes_da_spec(projeto, _contexto(branch), "quero avisos").avisos


@pytest.mark.parametrize("pedido", ["42", "042", "SPEC-042"])
def test_numero_ja_usado_recebe_o_livre(pedido: str) -> None:
    texto = _texto(antes_da_spec(PROJETO, _contexto("dev"), pedido))

    assert "o número 042 já está em uso na dev => use o próximo livre: 047" in texto
    assert "feat/SPEC-047-1-especificacao" in texto


def test_numero_usado_em_pr_de_outra_pessoa() -> None:
    projeto = com(prs=(pr(9, "SPEC-047-1 — Avisos", "feat/SPEC-047-1-especificacao"),))

    texto = _texto(antes_da_spec(projeto, _contexto("feat/SPEC-047-1-outra")))

    assert (
        "o número 047 já está em uso em PR #9, de ana => use o próximo livre: 048"
        in texto
    )


def test_continuar_a_propria_especificacao() -> None:
    branch = "feat/SPEC-047-1-especificacao"
    meu = pr(9, "SPEC-047-1 — Avisos", branch)
    projeto = com(prs=(meu,), branches=("dev", branch), eu="ana")

    na_branch = antes_da_spec(projeto, _contexto(branch), "047")
    na_dev = _texto(antes_da_spec(projeto, _contexto("dev"), "047"))

    assert not na_branch.avisos
    assert "já está em uso" not in na_dev
    assert f"git switch {branch}" in na_dev


# Antes do plano


def test_plano_sem_a_especificacao_na_dev_mostra_o_pr() -> None:
    projeto = com(prs=(pr(9, "SPEC-047-1 — Avisos", "feat/SPEC-047-1-especificacao"),))

    texto = _texto(antes_do_plano(projeto, _contexto("feat/SPEC-047-2-plano")))

    assert "a especificação da SPEC-047 ainda não está na dev" in texto
    assert (
        "espere o merge do PR #9, de ana: https://github.com/SURA-Team/SURA/pull/9"
        in texto
    )


def test_plano_sem_o_mapa_do_grupo() -> None:
    texto = _texto(antes_do_plano(PROJETO, _contexto("feat/SPEC-045-2-plano")))

    assert 'o grupo "arquivos" ainda não tem mapa na dev' in texto
    assert "rode /sura-mapa arquivos antes do plano" in texto


def test_plano_de_spec_que_entrou_no_grupo_depois_do_mapa() -> None:
    projeto = com(mapas={"arquivos": ("SPEC-045",)})
    contexto = _contexto("feat/SPEC-046-2-plano", "specs/046-etiquetas")
    corrigido = replace(contexto, mapas={"arquivos": ("SPEC-045", "SPEC-046")})

    texto = _texto(antes_do_plano(projeto, contexto))

    assert 'a SPEC-046 entrou no grupo "arquivos" depois do mapa dele' in texto
    assert "rode /sura-mapa arquivos para incluir a spec, no PR do plano" in texto
    assert not antes_do_plano(projeto, corrigido).avisos


def test_mapa_sem_a_ordem_nao_gera_aviso() -> None:
    contexto = _contexto("feat/SPEC-046-2-plano", "specs/046-etiquetas")

    assert not antes_do_plano(com(mapas={"arquivos": ()}), contexto).avisos


def test_plano_de_grupo_com_uma_spec_so_nao_exige_o_mapa() -> None:
    specs = {k: v for k, v in PROJETO.specs.items() if k != "SPEC-046"}

    texto = _texto(antes_do_plano(com(specs=specs), _contexto("dev"), "SPEC-045"))

    assert 'o grupo "arquivos" só tem a SPEC-045 na dev' in texto
    assert "ainda não tem mapa" not in texto


@pytest.mark.parametrize("pedido", ["SPEC-045", "045", "spec-045 com o tech lead"])
def test_plano_confere_a_spec_pedida_e_nao_a_da_branch(pedido: str) -> None:
    contexto = _contexto("feat/SPEC-046-1-especificacao", "specs/046-etiquetas")
    projeto = com(mapas={"arquivos": ("SPEC-045", "SPEC-046")})

    texto = _texto(antes_do_plano(projeto, contexto, pedido))

    assert (
        "e não a da SPEC-045-2 => crie a branch da parte: git switch -c feat/SPEC-045-2"
        in texto
    )
    assert 'grave nele {"feature_directory": "specs/045-favoritos"}' in texto


def test_plano_com_tudo_na_dev() -> None:
    projeto = com(mapas={"arquivos": ("SPEC-045", "SPEC-046")})
    contexto = _contexto("feat/SPEC-045-2-plano", "specs/045-favoritos")

    assert not antes_do_plano(projeto, contexto).avisos


def test_plano_que_ja_entrou() -> None:
    texto = _texto(antes_do_plano(PROJETO, _contexto("feat/SPEC-042-2-plano")))

    assert "a SPEC-042-2 já entrou na dev" in texto


@pytest.mark.parametrize(
    "conferir", [antes_do_plano, antes_das_tarefas, antes_do_codigo]
)
@pytest.mark.parametrize(
    ("pasta", "situacao"),
    [
        ("specs/042-conversas", "aponta para specs/042-conversas"),
        (None, "não diz a pasta da spec"),
    ],
)
def test_pasta_de_outra_spec_ou_sem_pasta(conferir, pasta, situacao) -> None:
    entregas = {k: v for k, v in PROJETO.entregas.items() if k != "SPEC-044-2"}

    texto = _texto(conferir(com(entregas=entregas), replace(NA_044_4, pasta=pasta)))

    assert f"o trabalho é na SPEC-044, mas .specify/feature.json {situacao}" in texto
    assert 'grave nele {"feature_directory": "specs/044-mensagens"}' in texto


@pytest.mark.parametrize(
    "conferir", [antes_do_plano, antes_das_tarefas, antes_do_codigo]
)
def test_sem_saber_a_spec_e_com_spec_antiga(conferir) -> None:
    sem_nada = conferir(PROJETO, _contexto("dev"))
    antiga = conferir(PROJETO, _contexto("dev"), "SPEC-022")

    assert "não sei qual é a spec => informe a chave no comando" in _texto(sem_nada)
    assert not antiga.avisos
    assert "A SPEC-022 é do formato antigo" in _texto(antiga)


# Antes das tarefas


def test_tarefas_sem_plano_e_com_duvida_em_aberto() -> None:
    contexto = _contexto(
        "feat/SPEC-045-2-plano",
        "specs/045-favoritos",
        textos={"spec.md": "Limite: [NEEDS CLARIFICATION: quantos?]"},
    )

    texto = _texto(antes_das_tarefas(PROJETO, contexto))

    assert "não achei o plan.md em specs/045-favoritos => rode antes" in texto
    assert "o spec.md ainda tem [NEEDS CLARIFICATION]" in texto


# Antes do código


def test_parte_livre_na_branch_certa_passa_antes_e_depois_de_abrir_o_pr() -> None:
    com_o_meu_pr = com(prs=(pr(8, "SPEC-044-4 — Servidor", NA_044_4.branch),))

    assert not antes_do_codigo(PROJETO, NA_044_4).avisos
    assert not antes_do_codigo(com_o_meu_pr, NA_044_4).avisos


def test_parte_que_espera_outras_recebe_um_aviso_so_com_uma_livre() -> None:
    projeto = com(prs=(pr(8, "SPEC-042-5 — App: lista", "feat/SPEC-042-5-app-lista"),))
    contexto = _contexto("feat/SPEC-044-5-app", "specs/044-mensagens")

    conferencia = antes_do_codigo(projeto, contexto)

    assert len(conferencia.avisos) == 1
    assert _texto(conferencia).startswith(
        "a SPEC-044-5 — App: conversa aberta ainda não pode começar, porque espera: "
        "as telas (SPEC-044-3); SPEC-044-4 — Servidor das mensagens; "
        "SPEC-042-5 — App: lista de conversas, em PR #8, de ana"
        " => pegue uma parte livre: SPEC-044-4 — Servidor das mensagens\n"
    )


def test_quem_ja_tem_uma_parte_volta_para_ela_em_vez_de_pegar_outra() -> None:
    na_branch = _texto(antes_do_codigo(PROJETO, NA_044_4, "5"))
    meu = pr(8, "SPEC-044-4 — Servidor das mensagens", NA_044_4.branch)
    no_pr = _texto(
        antes_do_codigo(com(prs=(meu,), eu="ana"), _contexto("dev"), "SPEC-044-5")
    )

    assert "continue a parte desta branch: SPEC-044-4 — Servidor" in na_branch
    assert "continue a que já está com você: SPEC-044-4 — Servidor" in no_pr
    assert "parte livre" not in na_branch + no_pr


def test_quem_adianta_uma_parte_vai_para_a_branch_dela() -> None:
    texto = _texto(antes_do_codigo(PROJETO, NA_044_4, "5"))

    assert (
        "Se a pessoa quiser adiantar mesmo assim, primeiro crie a branch da parte: "
        "git switch -c feat/SPEC-044-5-app-conversa-aberta"
    ) in texto


def test_comecar_a_segunda_parte_ao_mesmo_tempo_avisa() -> None:
    meu = pr(8, "SPEC-042-5 — App: lista", "feat/SPEC-042-5-app-lista")
    projeto = com(prs=(meu,), eu="ana")
    com_as_duas = com(
        projeto, prs=(meu, pr(9, "SPEC-044-4 — Servidor", NA_044_4.branch))
    )

    nova = _texto(antes_do_codigo(projeto, NA_044_4))

    assert "você já tem uma parte em andamento: SPEC-042-5 — App: lista" in nova
    assert not antes_do_codigo(com(projeto, eu="bruno"), NA_044_4).avisos
    # Depois que ela decidiu seguir com as duas, não repete.
    assert not antes_do_codigo(com_as_duas, NA_044_4).avisos


def test_diz_a_ia_quais_tarefas_fazer_e_onde_parar() -> None:
    tasks = MENSAGENS.replace(
        "- [ ] T001 Fazer", "- [ ] T007 Rota\n- [X] T008 [P] Teste"
    )
    spec = replace(PROJETO.specs["SPEC-044"], tasks=tasks)
    projeto = com(specs={**PROJETO.specs, "SPEC-044": spec})

    texto = _texto(antes_do_codigo(projeto, NA_044_4))

    assert (
        "Faça só as tarefas da seção SPEC-044-4 do tasks.md (T007 a T008) e pare."
        in texto
    )


def test_so_a_parte_com_telas_manda_conferir_os_frames() -> None:
    app = _contexto("feat/SPEC-042-5-app-lista", "specs/042-conversas")

    assert "siga a /sura-telas SPEC-042-5" in _texto(antes_do_codigo(PROJETO, app))
    assert "/sura-telas" not in _texto(antes_do_codigo(PROJETO, NA_044_4))


def test_so_faltam_as_telas_manda_conferir_no_suricato() -> None:
    contexto = _contexto("feat/SPEC-042-5-app-lista", "specs/042-conversas")

    texto = _texto(antes_do_codigo(PROJETO, contexto, "5"))
    com_as_telas = com(telas_prontas=frozenset({"SPEC-042-3"}))

    assert texto.count("=>") == 1
    assert "confira de novo com --telas-prontas SPEC-042-3" in texto
    assert not antes_do_codigo(com_as_telas, contexto, "5").avisos


@pytest.mark.parametrize("pedido", ["4", "SPEC-044-4", "spec-044-4 com calma"])
@pytest.mark.parametrize("branch", ["dev", "feat/SPEC-044-3-telas"])
def test_pedir_uma_parte_fora_da_branch_dela(branch: str, pedido: str) -> None:
    contexto = _contexto(branch, "specs/044-mensagens")

    texto = _texto(antes_do_codigo(PROJETO, contexto, pedido))

    assert f"a branch atual é {branch}, e não a da SPEC-044-4" in texto
    assert "git switch -c feat/SPEC-044-4-servidor-das-mensagens" in texto


def test_a_chave_pedida_vale_mais_que_a_branch_e_a_pasta() -> None:
    projeto = com(branches=("feat/SPEC-044-4-servidor", "feat/SPEC-042-5-app-lista"))
    contexto = _contexto("feat/SPEC-042-5-app-lista", "specs/042-conversas")

    texto = _texto(antes_do_codigo(projeto, contexto, "SPEC-044-4"))

    assert (
        "a da SPEC-044-4 => entre na branch da parte: git fetch origin e git switch"
        in texto
    )
    assert (
        "o trabalho é na SPEC-044, mas .specify/feature.json aponta para specs/042"
        in texto
    )


def test_branch_sem_a_parte_que_acabou_de_entrar() -> None:
    contexto = replace(NA_044_4, tem_commit=lambda commit: commit != "c5")

    texto = _texto(antes_do_codigo(PROJETO, contexto))

    assert "a SPEC-042-4 entrou na dev depois que esta branch saiu dela" in texto
    assert "git merge origin/dev" in texto


def test_parte_ja_entregue_ou_com_outra_pessoa_para_no_primeiro_aviso() -> None:
    contexto = _contexto("dev")
    com_pr = com(prs=(pr(8, "SPEC-044-4 — Servidor", "feat/SPEC-044-4-servidor"),))
    sem_pr = com(prs=(pr(0, "SPEC-044-4 — Servidor", "feat/SPEC-044-4-x", autor=""),))

    def conferir(projeto) -> str:
        return _texto(antes_do_codigo(projeto, contexto, "SPEC-044-4"))

    assert conferir(entregar("SPEC-044-4")).startswith("a SPEC-044-4 já entrou na dev")
    assert conferir(com_pr) == (
        "outra pessoa já começou a SPEC-044-4: PR #8, de ana => fale com ela antes de "
        "continuar. https://github.com/SURA-Team/SURA/pull/8"
    )
    assert conferir(sem_pr) == (
        "outra pessoa já começou a SPEC-044-4: branch feat/SPEC-044-4-x, sem PR => "
        "fale com ela antes de continuar"
    )


def test_parte_que_nao_existe_lista_as_que_existem() -> None:
    contexto = _contexto("feat/SPEC-042-5-app-lista", "specs/042-conversas")

    texto = _texto(antes_do_codigo(PROJETO, contexto, "9"))

    assert "a SPEC-042 não tem a parte SPEC-042-9" in texto
    assert "SPEC-042-4 — Servidor das conversas; SPEC-042-5" in texto


def test_spec_sem_plano_sugere_uma_parte_livre() -> None:
    texto = _texto(antes_do_codigo(PROJETO, _contexto("feat/SPEC-045-4-servidor")))

    assert "o plano da SPEC-045 ainda não está na dev" in texto
    assert "Enquanto isso, pegue uma parte livre: SPEC-044-4" in texto


# No PR


@pytest.mark.parametrize(
    ("titulo", "branch"),
    [
        ("SPEC-042-4 — Servidor das conversas", "feat/SPEC-042-4-servidor"),
        ("AJUSTE-015 — Texto do botão Salvar", "fix/AJUSTE-015-texto"),
        ("chore(ci): roda na dev", "chore/ci-da-dev"),
        ("docs: mapa do grupo chat", "docs/mapa-chat"),
        ("TASK-INFRA-005 — Nuvem", "chore/TASK-INFRA-005-nuvem"),
        ("SPEC-028 — Correção da conversa", "fix/SPEC-028-thread"),
        ("Dev", "dev"),
    ],
)
def test_pr_certo_nao_avisa(titulo: str, branch: str) -> None:
    assert not do_pr(titulo, branch).avisos


@pytest.mark.parametrize(
    ("titulo", "branch", "esperado"),
    [
        ("Corrige o botão", "fix/botao", "o PR está sem chave"),
        (
            "SPEC-042-4 e SPEC-042-5",
            "feat/SPEC-042-4-servidor",
            "cita mais de uma chave",
        ),
        ("SPEC-042-5 — App", "feat/SPEC-042-4-servidor", "cita mais de uma chave"),
        (
            "SPEC-042 — Conversas",
            "feat/SPEC-042-4-servidor",
            "use a chave da parte, como SPEC-042-4",
        ),
        (
            "SPEC-042 — Conversas",
            "feat/SPEC-042-conversas",
            "a chave SPEC-042 não diz qual",
        ),
    ],
)
def test_pr_com_erro_de_chave_avisa_uma_vez(
    titulo: str, branch: str, esperado: str
) -> None:
    conferencia = do_pr(titulo, branch)

    assert len(conferencia.avisos) == 1
    assert esperado in _texto(conferencia)


def test_na_ci_o_aviso_vira_anotacao_e_nao_falha(monkeypatch, capsys) -> None:
    monkeypatch.setenv("GITHUB_ACTIONS", "true")

    codigo = speckit_conferir.main(["pr", "--titulo", "Corrige", "--branch", "fix/x"])

    assert codigo == 0
    assert capsys.readouterr().out.startswith(
        "::warning title=Processo do SURA::o PR está sem"
    )
