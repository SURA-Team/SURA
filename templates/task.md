---
tipo: modelo
status: aprovado
area: governanca
atualizado_em: 2026-11-23
tags:
  - tipo/modelo
  - area/governanca
  - status/aprovado
---

# Template — Task

Desde o ADR-039, trabalho novo não usa este template: ele segue o Spec Kit, em `specs/`, conforme a seção "Spec-Driven Development" do [AGENTS.md](../AGENTS.md). Este template fica para ajustar as Tasks de `docs/09-tasks/` já em andamento.

Use este template para registrar **uma única entrega curta, executável e verificável**. A Task deve reunir aproximadamente 80% das informações necessárias para sua execução e apontar para as fontes que aprofundam regras, contratos e decisões.

Antes de preencher:

1. escolha uma única categoria de execução: `backend`, `frontend`, `testes`, `infraestrutura`, `ux-ui` ou `documentacao`;
2. pesquise o prefixo `TASK-<MODULO-OU-AREA>-` no repositório e use o próximo número disponível, sem reutilizar identificadores removidos;
3. crie o documento direto em `docs/09-tasks/<categoria>/`, em branch própria, com PR em rascunho, conforme o [Fluxo de alteração do acervo](../docs/00-governanca/fluxo-de-alteracao-do-acervo.md);
4. identifique o repositório, a branch de trabalho e a branch base da entrega;
5. substitua todos os marcadores entre `< >` e remova as instruções que não se aplicarem;
6. registre como `PENDENTE` toda informação necessária que ainda dependa de decisão humana. Decisão pendente vai para a aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), e a Task cita o id dela.

````markdown
---
tipo: task
status: aprovado
identificador: TASK-<MODULO-OU-AREA>-<NNN>
modulo: <modulo>
area: <backend|frontend|testes|infraestrutura|ux-ui|documentacao>
atualizado_em: <AAAA-MM-DD>
tags:
  - tipo/task
  - status/aprovado
  - modulo/<modulo>
  - area/<area>
---

# TASK-<MODULO-OU-AREA>-<NNN> — <Título orientado à entrega>

## Objetivo

<Descreva, em um parágrafo curto, o resultado observável que esta Task deve produzir.>

## Contexto

Categoria: <categoria>. Módulo ou área: <nome>.

<Explique o problema atual, a motivação da entrega e o documento de origem. Inclua apenas o contexto necessário para executar a Task.>

## Repositório e branch

- **Repositório:** `<organização/repositório ou URL>`
- **Branch de trabalho:** `<branch exclusiva da Task>`
- **Branch base:** `<branch usada como origem>`

## O que deve ser feito (escopo)

- <Mudança ou entregável incluído e verificável.>
- <Mudança ou entregável incluído e verificável.>

## O que não deve ser feito (fora do escopo)

- <Mudança relacionada que não será realizada nesta Task.>
- <Responsabilidade coberta por outra Task ou documento, com link quando existir.>

## Regras e referências

- [<Feature Spec de origem>](<caminho-relativo>), identificador `<FEAT-MODULO-NNN>`, quando existir.
- Requisito funcional `<RF-MODULO-NN>`.
- Regra de negócio `<RN-MODULO-NN>`.
- [<Contrato, ADR, HLD ou especificação relacionada>](<caminho-relativo>), com seu status quando a validação estiver pendente.
- [<Task relacionada de outra categoria>](<caminho-relativo>), identificador `<TASK-AREA-NNN>`, quando aplicável.

## Requisitos técnicos

- <Restrição técnica confirmada por contrato, ADR, HLD ou requisito não funcional.>
- <Comportamento técnico necessário para cumprir o objetivo.>
- <Necessidade de testes, observabilidade, segurança ou migração diretamente relacionada.>

<!--
Para Tasks transversais de UX/UI ou documentação, substitua "Requisitos técnicos"
pelas duas seções abaixo quando elas representarem melhor a entrega.

## Dependências

- <Decisão, fonte, pessoa ou entrega necessária para iniciar ou concluir a Task.>

## Entregáveis

- <Documento, fluxo, protótipo, inventário, revisão ou outro resultado verificável.>
-->

## Critérios de aceite

<!-- Use Dado / Quando / Então quando couber. O que vale para toda tarefa está na Definição de Pronto e não se repete aqui. -->

- [ ] Dado <situação>, quando <ação>, então <resultado principal observável>.
- [ ] Dado <situação>, quando <ação>, então <resultado de um erro, exceção ou estado alternativo relevante>.
- [ ] <Teste ou evidência verificável que demonstra a entrega, quando aplicável.>

## Pendências

> **PENDENTE:** <decisão ou informação necessária, impacto sobre a Task e, quando conhecido, responsável ou documento adequado para resolvê-la>.

<!-- Quando não houver pendências, substitua o bloco acima por: "Nenhuma pendência registrada para esta Task." -->
````

## Orientações de preenchimento

- Mantenha uma única categoria por Task. Se a entrega envolver categorias diferentes, crie Tasks separadas e conecte-as por links relativos.
- Informe explicitamente o repositório, a branch de trabalho e a branch base da entrega.
- Referencie requisitos funcionais e regras de negócio por identificador; não copie seu conteúdo integral.
- Informe o status de ADRs e de outros documentos que ainda não tenham sido aprovados.
- Inclua somente requisitos técnicos confirmados. Não transforme preferências ou sugestões em obrigações.
- Escreva os critérios de aceite como checklist, com condições independentes, objetivas e verificáveis, conforme as [Definições de Pronto e de Preparado](../docs/00-governanca/definicoes-de-pronto-e-preparado.md).
- Critério que depende de outra tarefa é dependência, não critério.
- Cubra o fluxo de sucesso e os erros, exceções ou estados alternativos relevantes ao escopo.
- A aprovação é o merge do PR, conforme o [ADR-032 — Quem decide e como se aprova](../docs/02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md). Não há campos de aprovação.
- O status de execução mora no Suricato. A Task não guarda `execucao` nem a tag `execucao/concluida`.
- Os critérios de aceite não são marcados no arquivo da Task: a comprovação de cada um vai na descrição do PR da entrega.
- Remova campos opcionais, linhas de exemplo e comentários antes de encaminhar o documento para revisão.
