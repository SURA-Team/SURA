---
tipo: adr
status: aprovado
identificador: ADR-039
decisao: aceito
area: arquitetura
atualizado_em: 2026-11-24
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - area/arquitetura
---

# ADR-039 — Spec-Driven Development com o Spec Kit

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-11-16 |
| Decisores | Tech Lead |

## Contexto

Em Spec-Driven Development (SDD), nenhuma funcionalidade é implementada antes de uma especificação revisada, que serve de fonte para as pessoas e para o agente de IA. A reunião que definiu a adoção no SURA registrou quatro etapas: spec (PO e UX/UI), planejamento (Tech Lead: arquitetura, contratos de API e escopo), implementação (desenvolvedores com o Claude) e validação (testes conferidos contra a spec).

O Spec Kit, da GitHub, implementa esse ciclo: a ferramenta de linha de comando `specify` cria a estrutura do projeto, e comandos do agente geram, para cada funcionalidade, uma pasta com `spec.md` (o quê e por quê), `plan.md` (como) e `tasks.md` (passos executáveis).

Hoje o [AGENTS.md](../../../AGENTS.md) manda documentar depois do código, salvo decisão de mão única, e cada funcionalidade é descrita por Feature Spec e Tasks em `docs/`.

## Decisão

1. **Abrangência.** O SDD com o Spec Kit vale para toda tarefa e funcionalidade nova iniciada depois da instalação do item 2, em qualquer módulo, inclusive nos que já existem. O código já implementado não ganha spec retroativa: as Feature Specs, Tasks e contratos existentes ficam como estão, e só o trabalho novo sobre eles passa a ter spec. As Tasks de `docs/09-tasks/` já em andamento terminam no fluxo antigo; as ainda não iniciadas viram specs: o PO abre uma spec por funcionalidade com `/speckit-specify` a partir delas, e no PR da spec as Tasks substituídas recebem `status: obsoleto`, com link para a spec. O Retoque e a tarefa técnica (contratação ou escolha de fornecedor, provisionamento de infraestrutura e manutenção do acervo ou do repositório), definidos no `AGENTS.md`, ficam fora do Spec Kit e seguem em branches `fix/<chave>` e `chore/<chave>`; uma Task não iniciada que seja tarefa técnica segue no próprio arquivo.
2. **Instalação.** O `specify` é instalado com versão fixa na raiz do repositório `SURA`, que é o monorepo do [ADR-038 — Monorepo do SURA](ADR-038-monorepo-do-sura.md), com a integração do Claude Code. Os modelos do Spec Kit são traduzidos para português do Brasil, mantendo as seções originais, e a constituição do Spec Kit é a fonte dos princípios de engenharia do SURA, enquanto o `AGENTS.md` fica com as regras de processo e aponta para ela.
3. **Uma branch e um PR por spec, com a spec antes do código.** A spec inteira — `spec.md`, `plan.md`, a alteração do contrato em `docs/04-contratos/`, quando houver, `tasks.md` e código — fica numa única branch `feat/<chave>-<nome>`, com um único PR, em rascunho desde o primeiro commit. Dentro da branch, o `spec.md` e o `plan.md`, com o contrato, vêm antes do código, o que substitui a regra "documente depois do código" do `AGENTS.md` para o trabalho novo.
   - **Conferência do plano pelo dev:** antes do `/speckit-implement`, o dev dono roda o `/speckit-analyze` e confere o plano. As brechas vão ao Tech Lead como proposta de ajuste do `plan.md`, e o ajuste aceito entra na mesma branch. Ajustes descobertos durante a implementação também alteram o `spec.md` ou o `plan.md` na mesma branch.
   - **Uma revisão:** o PR passa a pronto para revisão quando a implementação termina e tem uma revisão só, a validação do item 4.
   - **Fonte de verdade:** na branch da própria spec, o `spec.md`, o `plan.md` e a alteração do contrato guiam a implementação antes do merge. Para as demais specs, só valem depois do merge na `dev`, e uma spec que dependa do contrato ou da regra de outra espera o merge dela.

   Revisto em 2026-11-24, por decisão de Eduardo Kipper: antes, o `spec.md` e o `plan.md` entravam por PR próprio, com revisão e merge, antes do PR de implementação (veja "Alternativas consideradas").
4. **Quem escreve cada arquivo:**

   | Arquivo | Quem escreve | Conteúdo |
   |---|---|---|
   | `spec.md` | PO, com UX/UI para tela, fluxo e layout | Problema, escopo, comportamento e critérios de aceite |
   | `plan.md` | Tech Lead | Arquitetura, contratos e decisões técnicas |
   | `tasks.md` e código | Dev dono da spec | Passos executáveis e implementação |
   | Validação | Outro dev, por revisão cruzada | Testes conferidos contra os critérios de aceite do `spec.md` |

   As decisões técnicas registradas no `plan.md` são do Tech Lead, e não de quem executa, como previa a decisão 2 do [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md). Uma dúvida do dev durante a implementação indica que o `plan.md` precisa de ajuste.
5. **Uma spec, um dono.** Cada spec tem um único dev responsável, que vira uma tarefa no Suricato. O `tasks.md` é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/`.
6. **Equivalência com o acervo.** No trabalho novo, o `spec.md` substitui a Feature Spec, e o `tasks.md` substitui as Tasks. Contratos OpenAPI e WebSocket continuam em `docs/04-contratos/`, e decisões de mão única continuam como ADR em `docs/02-arquitetura/adrs/`; o `plan.md` aponta para eles.
7. **Aprovação.** Vale o [ADR-032](ADR-032-quem-decide-e-como-se-aprova.md): a aprovação é o merge do PR, sem campos de aprovação.
8. **Medição e avaliação no fim de março de 2027.** O time mede:
   - **lead time:** do primeiro commit da branch da spec até o merge do PR dela;
   - **retrabalho:** alterações no `spec.md` ou no `plan.md` depois do início da implementação.

   Os números são do time, não de cada pessoa.

## Consequências

- O Spec Kit cria no `SURA` a pasta de configuração `.specify/` e uma pasta por funcionalidade, além dos comandos do agente em `.claude/`.
- O `AGENTS.md`, o [Guia de execução de tasks](../../00-governanca/guia-de-execucao-de-tasks.md) e as [Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md) precisam registrar a regra do item 3, o ciclo de quatro etapas e as propriedades dos arquivos do Spec Kit.
- As Tasks de `docs/09-tasks/` já em andamento continuam sincronizadas com o Suricato até serem concluídas, e as não iniciadas viram specs, conforme o item 1; trabalho novo não cria arquivos nessa pasta.
- Os primeiros módulos a nascer no novo formato são Chat e Gerenciamento de Tarefas, que ainda não têm documentos em `docs/`. O inventário de funcionalidades de cada módulo, que define o recorte do MVP, passa a ser a entrada dos primeiros `spec.md`.
- O Tech Lead passa a ser etapa obrigatória de toda funcionalidade nova, pelo `plan.md`. Se isso atrasar as entregas, deve aparecer no lead time.
- O contrato alterado por uma spec só chega à `dev` no merge do PR dela. Outra spec que dependa dele espera esse merge; dentro da própria spec, frontend e backend trabalham em paralelo com os mocks do contrato da branch (ADR-021).
- A branch de uma spec vive mais tempo, e duas specs podem alterar o mesmo contrato. O dev dono traz a `dev` para a branch com frequência, e quem fizer o merge depois resolve os conflitos.

## Alternativas consideradas

- **Manter o modelo atual de Feature Spec e Task:** descartada, porque o Spec Kit liga a spec diretamente à implementação pelo agente.
- **Escrever spec retroativa para o código já implementado:** descartada, porque gasta tempo sem mudar o que já está entregue; a spec nasce quando houver trabalho novo.
- **Aplicar o Spec Kit só em Chat e Gerenciamento de Tarefas, como piloto:** descartada, porque deixaria dois modelos de trabalho para funcionalidades novas.
- **Modelo único de `.spec.md` com produto, contrato e testes no mesmo arquivo:** descartada, porque mistura tipos de documento e duplica os contratos de `docs/04-contratos/`.
- **Sincronizar cada item do `tasks.md` com o Suricato:** descartada, porque exige mudar o workflow do Suricato e gera muitas tarefas pequenas.
- **`plan.md` escrito pelo dev dono da spec:** descartada em favor do Tech Lead, como no fluxo definido na reunião.
- **Dois PRs por spec, o da spec e do plano antes do de implementação:** adotada na primeira versão deste ADR e substituída em 2026-11-24. A revisão e o merge intermediários atrasavam o início da implementação: em 2026-11-24 havia 19 PRs de spec abertos esperando revisão. Eles também acrescentavam etapas para um time que ainda se adapta ao Spec Kit. O que se perde é a revisão da spec e do plano por outra pessoa antes do código, compensada pela conferência do dev com o `/speckit-analyze` (item 3), e o contrato na `dev` antes do código, que só faz falta quando outra spec depende dele.

## Referências

- [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md)
- [ADR-038 — Monorepo do SURA](ADR-038-monorepo-do-sura.md)
- [Visão do Produto do SURA](../../01-produto/visao-e-estrategia/visao-do-produto.md)
- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [Spec Kit](https://github.com/github/spec-kit)
