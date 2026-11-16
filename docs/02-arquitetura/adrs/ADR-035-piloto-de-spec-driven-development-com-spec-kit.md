---
tipo: adr
status: aprovado
identificador: ADR-035
decisao: aceito
modulo:
  - chat
  - gerenciamento-de-tarefas
area: arquitetura
atualizado_em: 2026-11-16
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/chat
  - modulo/gerenciamento-de-tarefas
  - area/arquitetura
---

# ADR-035 — Piloto de Spec-Driven Development com o Spec Kit

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-11-16 |
| Decisores | Tech Lead |

## Contexto

Em Spec-Driven Development (SDD), nenhuma funcionalidade é implementada antes de uma especificação revisada, que serve de fonte para as pessoas e para o agente de IA. A reunião que definiu a adoção no SURA registrou quatro etapas: spec (PO e UX/UI), planejamento (Tech Lead: arquitetura, contratos de API e escopo), implementação (desenvolvedores com o Claude) e validação (testes conferidos contra a spec).

O Spec Kit, da GitHub, implementa esse ciclo: a ferramenta de linha de comando `specify` cria a estrutura do projeto, e comandos do agente geram, para cada funcionalidade, uma pasta com `spec.md` (o quê e por quê), `plan.md` (como) e `tasks.md` (passos executáveis).

Hoje o [AGENTS.md](../../../AGENTS.md) manda documentar depois do código, salvo decisão de mão única. Os módulos de Chat e de Gerenciamento de Tarefas ainda não têm Overview, Feature Spec, contrato nem Task em `docs/`, o que permite testar o modelo sem converter documentos existentes.

## Decisão

1. **Piloto restrito.** O Spec Kit é adotado só nos módulos de Chat e de Gerenciamento de Tarefas. Os demais módulos seguem o modelo atual (Feature Spec, Task e contratos em `docs/`) até a avaliação do item 8.
2. **Instalação.** O `specify` é instalado com versão fixa na raiz do repositório `SURA`, que é o monorepo do [ADR-034 — Monorepo do SURA](ADR-034-monorepo-do-sura.md), com a integração do Claude Code. O piloto não espera a migração do acervo para começar. Os modelos do Spec Kit são traduzidos para português do Brasil, mantendo as seções originais, e a constituição do Spec Kit aponta para o `AGENTS.md` em vez de copiar as regras dele.
3. **Spec antes do código.** Nesses dois módulos, `spec.md` e `plan.md` entram por PR próprio antes do PR de implementação. É uma exceção à regra "documente depois do código" do `AGENTS.md`. Ajustes descobertos durante a implementação alteram `spec.md` ou `plan.md` no PR do código.
4. **Quem escreve cada arquivo:**

   | Arquivo | Quem escreve | Conteúdo |
   |---|---|---|
   | `spec.md` | PO, com UX/UI para tela, fluxo e layout | Problema, escopo, comportamento e critérios de aceite |
   | `plan.md` | Tech Lead | Arquitetura, contratos e decisões técnicas |
   | `tasks.md` e código | Dev dono da spec | Passos executáveis e implementação |
   | Validação | Outro dev, por revisão cruzada | Testes conferidos contra os critérios de aceite do `spec.md` |

   No piloto, as decisões técnicas registradas no `plan.md` são do Tech Lead, e não de quem executa, como prevê a decisão 2 do [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md). Uma dúvida do dev durante a implementação indica que o `plan.md` precisa de ajuste.
5. **Uma spec, um dono.** Cada spec tem um único dev responsável, que vira uma tarefa no Suricato. O `tasks.md` é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/`.
6. **Equivalência com o acervo.** Nos dois módulos, o `spec.md` substitui a Feature Spec, e o `tasks.md` substitui as Tasks. Contratos OpenAPI e WebSocket continuam em `docs/04-contratos/`, e decisões de mão única continuam como ADR em `docs/02-arquitetura/adrs/`; o `plan.md` aponta para eles.
7. **Aprovação.** Vale o [ADR-032](ADR-032-quem-decide-e-como-se-aprova.md): a aprovação é o merge do PR, sem campos de aprovação.
8. **Avaliação no fim de março de 2027.** O piloto mede:
   - **lead time:** do merge do `spec.md` até o merge do código;
   - **retrabalho:** alterações no `spec.md` ou no `plan.md` depois do início da implementação.

   Os números são do time, não de cada pessoa. A avaliação decide se os demais módulos passam para o Spec Kit.

## Consequências

- O Spec Kit cria no `SURA` a pasta de configuração `.specify/` e uma pasta por funcionalidade, além dos comandos do agente em `.claude/`.
- O `AGENTS.md`, o [Guia de execução de tasks](../../00-governanca/guia-de-execucao-de-tasks.md) e as [Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md) precisam registrar a exceção do item 3, o ciclo de quatro etapas e as propriedades dos arquivos do Spec Kit.
- O inventário de funcionalidades de cada módulo, que define o recorte do MVP, passa a ser a entrada do primeiro `spec.md` de cada funcionalidade.
- O Tech Lead volta a ser etapa obrigatória de cada funcionalidade dos dois módulos, pelo `plan.md`. Se isso atrasar as entregas, deve aparecer no lead time.

## Alternativas consideradas

- **Manter o modelo atual de Feature Spec e Task:** descartada para os dois módulos novos, porque o Spec Kit liga a spec diretamente à implementação pelo agente.
- **Converter todo o acervo para o Spec Kit:** descartada por ora, porque atrasaria o piloto; fica para a avaliação do item 8.
- **Modelo único de `.spec.md` com produto, contrato e testes no mesmo arquivo:** descartada porque mistura tipos de documento e duplica os contratos de `docs/04-contratos/`.
- **Sincronizar cada item do `tasks.md` com o Suricato:** descartada porque exige mudar o workflow do Suricato e gera muitas tarefas pequenas.
- **`plan.md` escrito pelo dev dono da spec:** avaliada e descartada em favor do Tech Lead, como no fluxo definido na reunião.

## Referências

- [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md)
- [ADR-034 — Monorepo do SURA](ADR-034-monorepo-do-sura.md)
- [Visão do Produto do SURA](../../01-produto/visao-e-estrategia/visao-do-produto.md)
- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [Spec Kit](https://github.com/github/spec-kit)
