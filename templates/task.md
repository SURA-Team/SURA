---
tipo: modelo
status: rascunho
area: governanca
atualizado_em: 2026-09-23
aprovado_por: Eduardo Kipper
aprovado_em: 23/09/2026
tags:
  - tipo/modelo
  - area/governanca
  - status/aprovado
---

# Template — Task

Use este template para registrar **uma única entrega curta, executável e verificável**. A Task deve reunir aproximadamente 80% das informações necessárias para sua execução e apontar para as fontes que aprofundam regras, contratos e decisões.

Antes de preencher:

1. escolha uma única categoria de execução: `backend`, `frontend`, `testes`, `infraestrutura`, `ux-ui` ou `documentacao`;
2. pesquise o prefixo `TASK-<MODULO-OU-AREA>-` no repositório e use o próximo número disponível, sem reutilizar identificadores removidos;
3. crie o documento em `rascunhos/09-tasks/<categoria>/`, espelhando o destino futuro em `docs/09-tasks/<categoria>/`;
4. identifique o repositório, a branch de trabalho e a branch base da entrega;
5. substitua todos os marcadores entre `< >` e remova as instruções que não se aplicarem;
6. registre como `PENDENTE` toda informação necessária que ainda dependa de decisão humana.

````markdown
---
tipo: task
status: rascunho
identificador: TASK-<MODULO-OU-AREA>-<NNN>
execucao:
modulo: <modulo>
area: <backend|frontend|testes|infraestrutura|ux-ui|documentacao>
atualizado_em: <AAAA-MM-DD>
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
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

- [ ] <Condição objetiva que comprova o resultado principal.>
- [ ] <Condição objetiva para um fluxo de erro, exceção ou estado alternativo relevante.>
- [ ] <Teste ou evidência verificável que demonstra a entrega, quando aplicável.>
- [ ] <Referências diretamente afetadas foram atualizadas sem introduzir contradições.>

## Pendências

> **PENDENTE:** <decisão ou informação necessária, impacto sobre a Task e, quando conhecido, responsável ou documento adequado para resolvê-la>.

<!-- Quando não houver pendências, substitua o bloco acima por: "Nenhuma pendência registrada para esta Task." -->

---

**Área:** [<Nome da área>](<caminho-relativo>/00-governanca/areas/area-<area>.md)
````

## Orientações de preenchimento

- Mantenha uma única categoria por Task. Se a entrega envolver categorias diferentes, crie Tasks separadas e conecte-as por links relativos.
- Informe explicitamente o repositório, a branch de trabalho e a branch base da entrega.
- Referencie requisitos funcionais e regras de negócio por identificador; não copie seu conteúdo integral.
- Informe o status de ADRs e de outros documentos que ainda não tenham sido aprovados.
- Inclua somente requisitos técnicos confirmados. Não transforme preferências ou sugestões em obrigações.
- Escreva os critérios de aceite como checklist, com condições independentes, objetivas e verificáveis.
- Cubra o fluxo de sucesso e os erros, exceções ou estados alternativos relevantes ao escopo.
- Não preencha `aprovado_por`, `aprovado_em` nem altere o documento para `status: aprovado`; esses passos dependem de validação humana.
- Quando todos os critérios de aceite tiverem evidência, preencha `execucao: concluida` e acrescente a tag `execucao/concluida`; não use `status` para representar a execução.
- Remova campos opcionais, linhas de exemplo e comentários antes de encaminhar o documento para revisão.

---

**Área:** [Governança](../../docs/00-governanca/areas/area-governanca.md)
