---
tipo: adr
status: obsoleto
identificador: ADR-039
decisao: substituido
area: arquitetura
atualizado_em: 2026-12-24
tags:
  - tipo/adr
  - status/obsoleto
  - decisao/substituido
  - area/arquitetura
---

# ADR-039 — Spec-Driven Development com o Spec Kit

> **Substituído pelo [ADR-065 — Specs em partes e `dev` liberada pela CI](ADR-065-specs-em-partes-e-dev-liberada-pela-ci.md) em 2026-12-24.** Fica como histórico. As regras de hoje estão no [AGENTS.md](../../../AGENTS.md).

| Campo | Valor |
|---|---|
| Status | Substituído pelo ADR-065 |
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
   - **Revisão rápida da spec:** antes do planejamento, o Tech Lead ou o QA leem o `spec.md` na branch e apontam ao PO as pontas soltas da regra de negócio, sem PR nem merge próprios.
   - **Planejamento completo pelo Tech Lead:** o Tech Lead escreve o `plan.md`, gera o `tasks.md` e roda o `/speckit-analyze`, sozinho ou em par com um dev, e resolve as brechas apontadas no próprio `plan.md` antes de passar a spec ao dev.
   - **Início da implementação:** o dev dono começa o `/speckit-implement` depois que o Tech Lead conclui o planejamento. Uma dúvida do dev durante a implementação vai ao Tech Lead como proposta de ajuste do `plan.md`, e ajustes descobertos na implementação alteram o `spec.md` ou o `plan.md` na mesma branch.
   - **Revisão no fim:** o PR passa a pronto para revisão quando a implementação termina. A revisão de código e a homologação são do QA, conforme a validação do item 4. Quando o QA não puder homologar a tempo, o Tech Lead pode fazer a revisão e aprovar o PR no lugar dele, registrando no PR Decisão / Motivo / Como desfazer. O QA confere depois do merge, e o que achar vira spec de continuação.
   - **Fonte de verdade:** na branch da própria spec, o `spec.md`, o `plan.md` e a alteração do contrato guiam a implementação antes do merge. Para as demais specs, só valem depois do merge na `dev`, e uma spec que dependa do contrato ou da regra de outra espera o merge dela ou se empilha na branch dela.
   - **Branch empilhada:** uma spec que depende de outra ainda sem merge pode começar sobre a branch dela, desde que o planejamento da spec de base esteja concluído, com o `plan.md` e a alteração do contrato na branch, e que a base não dependa, por sua vez, de outra spec sem merge: no máximo um nível fica sem merge. A branch de base entra na dependente por `git merge`, nunca por rebase, sempre que mudar. O PR da dependente continua mirando a `dev` e fica em rascunho até o merge da base; depois dele, o dev dono traz a `dev`. Na branch da dependente, o `plan.md` e o contrato da base guiam a implementação, e, se a revisão do QA mudar a base, a dependente se ajusta.

   Revisto em 2026-11-24, por decisão de Eduardo Kipper: antes, o `spec.md` e o `plan.md` entravam por PR próprio, com revisão e merge, antes do PR de implementação. Revisto de novo em 2026-11-27, por decisão de Eduardo Kipper: antes, o dev dono gerava o `tasks.md`, rodava o `/speckit-analyze` e levava as brechas ao Tech Lead, e a validação era a revisão cruzada de outro dev. Revisto mais uma vez em 2026-11-27, por decisão de Eduardo Kipper: a revisão de código passa do Tech Lead ao QA, que a faz junto com a homologação (veja "Alternativas consideradas"). Revisto em 2026-12-01, por decisão de Eduardo Kipper: a passagem de bastão do Tech Lead ao dev dono deixa de ser etapa obrigatória (veja "Alternativas consideradas"). Revisto em 2026-12-04, por decisão de Eduardo Kipper: a spec dependente pode se empilhar na branch da spec de base, em vez de esperar o merge dela (veja "Alternativas consideradas"). Revisto em 2026-12-07, por decisão de Eduardo Kipper: quando o QA não puder homologar a tempo, o Tech Lead revisa e aprova o PR no lugar dele, e o QA confere depois do merge (veja "Alternativas consideradas").
4. **Quem escreve cada arquivo:**

   | Arquivo ou etapa | Quem faz | Conteúdo |
   |---|---|---|
   | `spec.md` | PO, com UX/UI para tela, fluxo e layout, e revisão rápida do Tech Lead ou do QA | Problema, escopo, comportamento e critérios de aceite |
   | `plan.md`, `tasks.md` e `/speckit-analyze` | Tech Lead, sozinho ou em par com um dev | Arquitetura, contratos, decisões técnicas e passos executáveis já conferidos |
   | Código | Dev dono da spec, com o agente de IA | Implementação das tarefas do `tasks.md`, com os testes, seguindo a constituição |
   | Validação | QA; o Tech Lead, quando o QA não puder homologar a tempo (item 3) | Revisão de código do PR; homologação e automação dos testes contra os critérios de aceite do `spec.md` |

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
- O `AGENTS.md`, o Guia de execução de tasks e as [Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md) precisam registrar a regra do item 3, o ciclo de quatro etapas e as propriedades dos arquivos do Spec Kit.
- As Tasks de `docs/09-tasks/` já em andamento continuam sincronizadas com o Suricato até serem concluídas, e as não iniciadas viram specs, conforme o item 1; trabalho novo não cria arquivos nessa pasta.
- Os primeiros módulos a nascer no novo formato são Chat e Gerenciamento de Tarefas, que ainda não têm documentos em `docs/`. O inventário de funcionalidades de cada módulo, que define o recorte do MVP, passa a ser a entrada dos primeiros `spec.md`.
- O Tech Lead passa a ser etapa obrigatória de toda funcionalidade nova no planejamento (`plan.md`, `tasks.md` e `/speckit-analyze`). Se isso atrasar as entregas, deve aparecer no lead time.
- O QA passa a revisar o código e homologar toda spec antes do merge e a revisar rapidamente o `spec.md` quando o Tech Lead não o fizer.
- O dev dono deixa de planejar e passa a executar um `tasks.md` já conferido; o aprendizado do plano acontece no par do planejamento.
- O contrato alterado por uma spec só chega à `dev` no merge do PR dela. Outra spec que dependa dele espera esse merge ou se empilha na branch da spec, conforme o item 3; dentro da própria spec, frontend e backend trabalham em paralelo com os mocks do contrato da branch (ADR-021).
- A branch de uma spec vive mais tempo, e duas specs podem alterar o mesmo contrato. O dev dono traz a `dev` para a branch com frequência, e quem fizer o merge depois resolve os conflitos.
- A spec empilhada carrega o risco da base, ainda sem aprovação: se a revisão do QA mudar o contrato ou o plano da base, a dependente se ajusta na própria branch. Por isso só se empilha sobre planejamento concluído, com no máximo um nível sem merge.
- Quando o Tech Lead aprova no lugar do QA, a spec é revisada por quem escreveu o `plan.md`, e o olhar independente sobre o plano só chega com a conferência do QA depois do merge. O que o QA achar vira spec de continuação, e não reabre o PR.

## Alternativas consideradas

- **Manter o modelo atual de Feature Spec e Task:** descartada, porque o Spec Kit liga a spec diretamente à implementação pelo agente.
- **Escrever spec retroativa para o código já implementado:** descartada, porque gasta tempo sem mudar o que já está entregue; a spec nasce quando houver trabalho novo.
- **Aplicar o Spec Kit só em Chat e Gerenciamento de Tarefas, como piloto:** descartada, porque deixaria dois modelos de trabalho para funcionalidades novas.
- **Modelo único de `.spec.md` com produto, contrato e testes no mesmo arquivo:** descartada, porque mistura tipos de documento e duplica os contratos de `docs/04-contratos/`.
- **Sincronizar cada item do `tasks.md` com o Suricato:** descartada, porque exige mudar o workflow do Suricato e gera muitas tarefas pequenas.
- **`plan.md` escrito pelo dev dono da spec:** descartada em favor do Tech Lead, como no fluxo definido na reunião.
- **`tasks.md` e `/speckit-analyze` com o dev dono, e validação por revisão cruzada de outro dev:** adotada em 2026-11-24 e substituída em 2026-11-27. Com um time de desenvolvedores júniores e estagiários, as brechas do `/speckit-analyze` chegavam ao Tech Lead aos poucos, como interrupções, e o dev podia travar a spec sem conseguir resolvê-las. Código gerado com IA pode funcionar e ainda assim ser sujo ou inseguro, o que pede uma revisão dedicada, e não a de outro dev do mesmo nível. O que se perde é a autonomia do dev no planejamento e a capacidade do Tech Lead, que passa a estar no caminho de toda spec.
- **Revisão de código pelo Tech Lead, antes da homologação do QA:** adotada em 2026-11-27, no PR #172, e substituída no mesmo dia, por decisão de Eduardo Kipper: na prática, a revisão de código é feita pelo QA, junto com a homologação. O Tech Lead continua no planejamento.
- **Merge sempre esperando a aprovação do QA, sem substituto:** adotada em 2026-11-27 e substituída em 2026-12-07, por decisão de Eduardo Kipper. Com o QA sem agenda, a SPEC-022 ficou parada só na aprovação final, já com o QA manual aprovado, e atrasou a entrega e a SPEC-024, empilhada sobre ela. O que se perde é a homologação independente antes do merge, compensada pela conferência do QA depois dele.
- **Passagem de bastão obrigatória:** adotada em 2026-11-27, como etapa entre o planejamento e a implementação em que o Tech Lead explicava ao dev dono, em cerca de 15 minutos, o `plan.md` e o `tasks.md`, e retirada em 2026-12-01, por decisão de Eduardo Kipper: na prática, essa conversa acontece só em alguns momentos, como organização do Tech Lead, e não como etapa do fluxo. O que se perde é a garantia de que o dev ouviu a explicação do plano antes de implementar; as dúvidas continuam indo ao Tech Lead como proposta de ajuste do `plan.md`.
- **Dois PRs por spec, o da spec e do plano antes do de implementação:** adotada na primeira versão deste ADR e substituída em 2026-11-24. A revisão e o merge intermediários atrasavam o início da implementação: em 2026-11-24 havia 19 PRs de spec abertos esperando revisão. Eles também acrescentavam etapas para um time que ainda se adapta ao Spec Kit. O que se perde é a revisão da spec e do plano por outra pessoa antes do código, compensada pela revisão rápida da spec e pela conferência do plano com o `/speckit-analyze` (item 3), e o contrato na `dev` antes do código, que só faz falta quando outra spec depende dele.
- **Spec dependente sempre espera o merge da base:** adotada em 2026-11-24 e substituída em 2026-12-04, por decisão de Eduardo Kipper. Com o PR de base parado na homologação do QA, os devs ficavam sem spec para começar, como a SPEC-003 atrás da SPEC-004 e a SPEC-024 atrás da SPEC-022. O que se perde é a garantia de que a dependente só usa contrato e plano já aprovados; o risco fica com a dependente, que se ajusta se a base mudar.
- **PR só do contrato, com merge antecipado, para a dependente usar os mocks:** considerada em 2026-12-04 e preterida. Traria de volta o segundo PR por spec, retirado em 2026-11-24, e não resolve a dependência de código no mesmo serviço, como a do Chat, em que a SPEC-024 cresce sobre o `chat-api` criado pela SPEC-022.

## Referências

- [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md)
- [ADR-038 — Monorepo do SURA](ADR-038-monorepo-do-sura.md)
- [Visão do Produto do SURA](../../01-produto/visao-e-estrategia/visao-do-produto.md)
- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [Spec Kit](https://github.com/github/spec-kit)
