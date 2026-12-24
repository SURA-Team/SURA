---
tipo: indice
aliases:
  - SURA — Documentação
status: aprovado
area: governanca
atualizado_em: 2026-12-24
tags:
  - tipo/indice
  - status/aprovado
  - area/governanca
---

# SURA — Documentação

Índice da documentação do **SURA — Sistema Unificado Rede Andrade**. Como o time trabalha está no [AGENTS.md](../AGENTS.md); aqui está só onde fica cada coisa e como escrever.

## Onde encontrar

| Quero saber... | Vá para |
| --- | --- |
| Como trabalhamos: spec, partes, decisões, PR | [AGENTS.md](../AGENTS.md) |
| O que é um módulo e como ele funciona | `docs/03-modulos/<módulo>/README.md` |
| O que uma funcionalidade faz | `specs/NNN-nome/spec.md`. As mais antigas, em `docs/03-modulos/<módulo>/features/` |
| Que regra vale | `docs/03-modulos/<módulo>/regras-de-negocio.md` |
| Uma rota, um campo ou um evento | [`docs/04-contratos/`](04-contratos/openapi/README.md) |
| Por que algo foi decidido assim | `docs/02-arquitetura/adrs/` e a aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |
| A arquitetura do sistema | [HLD geral do SURA](02-arquitetura/hld/hld-geral-sura.md) |
| O que significa um termo | [Glossário](00-governanca/glossario.md) |

## Pastas

| Pasta | Conteúdo |
| --- | --- |
| `00-governanca/` | [Guia de tarefas no Suricato](00-governanca/guia-de-tarefas-no-suricato.md), [Convenções do vault Obsidian](00-governanca/convencoes-do-vault-obsidian.md), [Configuração do Obsidian](00-governanca/configuracao-do-obsidian.md) e glossário |
| `01-produto/` | Visão do produto, perfis, jornadas, pesquisas e métricas |
| `02-arquitetura/` | HLD, ADRs, diagramas e requisitos não funcionais |
| `03-modulos/` | Uma pasta por módulo |
| `04-contratos/` | OpenAPI e WebSocket |
| `05-experiencia-do-usuario/` | O que é compartilhado entre telas: Design System, referências do Figma, fluxos e textos |
| `06-processos/`, `07-qualidade/` e `08-operacao/` | Processos da empresa, testes e operação |
| `09-tasks/` | [Tasks antigas](09-tasks/README.md). Não crie Task nova |
| `dev/` | Documentação antiga do código. Não vale como fonte |

## Como escrever

- Português do Brasil, frases curtas, e a sigla explicada na primeira vez.
- De 1 a 5 páginas. Documento de arquitetura, até 10. Se passar disso, divida.
- Não copie uma regra: cite o identificador dela e ponha o link.
- Use link relativo, com o nome do documento no texto. O formato e as propriedades estão nas [Convenções do vault Obsidian](00-governanca/convencoes-do-vault-obsidian.md).
- Comece pelo modelo de [`templates/`](../templates/), quando houver.

### Identificadores

| O que é | Padrão | Exemplo |
| --- | --- | --- |
| Requisito funcional | `RF-<MODULO>-<NN>` | `RF-AUTH-01` |
| Regra de negócio | `RN-<MODULO>-<NN>` | `RN-ORG-16` |
| ADR | `ADR-<NNN>` | `ADR-001` |
| Decisão no Suricato | `DEC-<NNN>` | `DEC-122` |
| Spec e parte da spec | `SPEC-<NNN>` e `SPEC-<NNN>-<N>` | `SPEC-042-4` |

`FEAT-…` e `TASK-…` aparecem em documentos antigos e não são mais criados. Antes de criar um identificador, procure o último número usado. Não reaproveite o de um item removido.

### Nomes de arquivo

Letras minúsculas, sem acento e com hífen: `recuperacao-de-senha.md`. O ADR mantém o prefixo em maiúsculas: `ADR-001-persistencia-por-microsservico.md`.
