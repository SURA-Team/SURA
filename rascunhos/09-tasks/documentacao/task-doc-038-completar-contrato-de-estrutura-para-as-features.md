---
tipo: task
status: rascunho
identificador: TASK-DOC-038
execucao:
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-03
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-038 — Completar o contrato de Estrutura Organizacional para as features da entrega de 23/10

## Objetivo

Acrescentar ao Contrato OpenAPI de Estrutura Organizacional as operações e os parâmetros que as Feature Specs da entrega de 23/10 exigem e que o contrato ainda não declara.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional.

A [TASK-DOC-022](task-doc-022-atualizar-contrato-estrutura-organizacional.md) aplicou ao contrato os ADRs de 2026-09-23, inclusive o ciclo completo de cargos do ADR-020. As Feature Specs da entrega de 23/10 pedem operações que nenhuma Task cobre:

- a [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md) pede detalhe, edição e inativação de setor, que o contrato registra como não definidos;
- a [FEAT-ORG-004 — Vínculo de cargos ao setor](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md) pede vínculo de cargos a um setor já existente;
- a [FEAT-ORG-007 — Busca de propriedades, setores e cargos](../../03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md) pede filtro de situação e ordenação nas listagens.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-038-contrato-de-estrutura-para-as-features`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Declarar o detalhe, a edição e a inativação de setor, com `If-Match` na edição e na inativação, conforme o [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- declarar a operação de vínculo de cargos a um setor existente, conforme a decisão registrada na pendência da FEAT-ORG-004;
- acrescentar o filtro de situação (`status`) a `listProperties`, `listSectors` e `listJobTitles`, com inativos ocultos quando o filtro não é informado, conforme `RB-GCA-113-F` e `RB-GCA-113-G`;
- declarar a ordenação disponível em cada listagem;
- declarar o tamanho máximo de página, hoje pendente no contrato;
- declarar o código da permissão de cada operação nova em `x-sura-permissao`.

## O que não deve ser feito (fora do escopo)

- Situação "Temporariamente suspensa", código interno e vários responsáveis da propriedade, que dependem de decisão registrada na [FEAT-ORG-001](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- histórico de setor e de cargo, cujo recorte é `posterior`;
- implementação, tratada nas Tasks de backend.

## Regras e referências

- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RB-GCA-090` a `RB-GCA-091-G` e `RB-GCA-113-F` a `RB-GCA-113-I` (status: em revisão);
- [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md), [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md).

## Dependências

Bloqueada por: [TASK-DOC-022 — Atualizar o contrato OpenAPI de Estrutura Organizacional](task-doc-022-atualizar-contrato-estrutura-organizacional.md), que reescreve o mesmo arquivo.

Desbloqueia: [TASK-ORG-009](../backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md), [TASK-ORG-010](../backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md) e [TASK-ORG-011](../backend/task-org-011-implementar-busca-na-estrutura-organizacional.md).

## Entregáveis

Contrato de Estrutura Organizacional atualizado em `rascunhos/04-contratos/openapi/`, espelhando o caminho de destino.

## Critérios de aceite

- [ ] O contrato declara detalhe, edição e inativação de setor.
- [ ] A edição e a inativação de setor exigem `If-Match` e declaram as respostas 412 e 428.
- [ ] A inativação de setor declara a recusa quando há vínculos ativos, com código de erro do catálogo do ADR-019.
- [ ] O contrato declara o vínculo de cargos a um setor existente.
- [ ] `listProperties`, `listSectors` e `listJobTitles` aceitam o filtro `status`, e a descrição registra que, sem ele, os inativos não são devolvidos.
- [ ] Cada listagem declara os campos de ordenação aceitos.
- [ ] O tamanho máximo de página está declarado, e o `PENDENTE` correspondente foi removido.
- [ ] Toda operação nova tem `x-sura-permissao`.
- [ ] O arquivo passa em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.

## Pendências

> **PENDENTE:** decidir o modelo do vínculo de cargos. As regras dizem que o cargo pertence a um único setor e não muda de setor; o contrato vincula cargos pelo cadastro do setor e filtra o catálogo por tipo de setor. A decisão está registrada na FEAT-ORG-004 e precisa existir antes do critério de vínculo.

> **PENDENTE:** definir o tamanho máximo de página e os campos de ordenação de cada listagem.
