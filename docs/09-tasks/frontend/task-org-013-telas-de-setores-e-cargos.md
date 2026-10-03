---
tipo: task
status: aprovado
identificador: TASK-ORG-013
execucao:
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-03
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-013 — Implementar as telas de setores e cargos

## Objetivo

Implementar no aplicativo as telas de setores, com vínculo de cargos e relatório, e as telas do catálogo de cargos, com busca, conforme a FEAT-ORG-003, a FEAT-ORG-004, a FEAT-ORG-005 e a FEAT-ORG-007.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

As telas de setores e cargos existem no aplicativo React Native sobre um mock, ajustado pela [TASK-ORG-006](task-org-006-ajustes-do-aplicativo-de-estrutura.md). Esta Task as completa para as operações da [TASK-ORG-004](../backend/task-org-004-catalogo-de-cargos-em-rota-propria.md), da [TASK-ORG-009](../backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md), da [TASK-ORG-010](../backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md) e da [TASK-ORG-011](../backend/task-org-011-implementar-busca-na-estrutura-organizacional.md), conforme a especificação da [TASK-UX-011](../ux-ui/task-ux-011-especificar-telas-de-estrutura-organizacional.md).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-org-013-telas-de-setores-e-cargos`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Lista de setores com busca, filtros de presença, tipo e situação, e paginação;
- cadastro, detalhe, edição e inativação de setor, com confirmação;
- vínculo de cargos ao setor;
- catálogo de cargos com busca por nome, cadastro, detalhe, edição e inativação;
- estados de carregando, vazio, nenhum resultado, erro, sem permissão e conflito de edição.

## O que não deve ser feito (fora do escopo)

- Download do relatório e renomeação de `role` para `jobTitle`, tratados na TASK-ORG-006;
- histórico e ocupantes do cargo, cujo recorte é `posterior`.

## Regras e referências

- [FEAT-ORG-003](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md), [FEAT-ORG-004](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md), [FEAT-ORG-005](../../03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) e [FEAT-ORG-007](../../03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- especificação de UX/UI produzida pela TASK-UX-011.

## Requisitos técnicos

- O cargo é tratado como `jobTitle`, nunca como `role`, conforme o [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- cargos e setores inativos não aparecem para seleção em novos vínculos.

## Dependências

Bloqueada por: [TASK-UX-011](../ux-ui/task-ux-011-especificar-telas-de-estrutura-organizacional.md), [TASK-ORG-004](../backend/task-org-004-catalogo-de-cargos-em-rota-propria.md), [TASK-ORG-009](../backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md), [TASK-ORG-010](../backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md) e [TASK-ORG-011](../backend/task-org-011-implementar-busca-na-estrutura-organizacional.md).

## Critérios de aceite

- [ ] Um setor cadastrado aparece na lista e no detalhe, com as propriedades em que está ativo.
- [ ] O cadastro de setor com nome duplicado mostra a mensagem de duplicidade.
- [ ] A inativação de setor pede confirmação e mostra o bloqueio quando há vínculos ativos.
- [ ] Um cargo vinculado aparece no detalhe do setor.
- [ ] O catálogo de cargos permite buscar por trecho do nome.
- [ ] Um cargo cadastrado aparece no catálogo com o código gerado pelo sistema.
- [ ] Cada estado especificado na TASK-UX-011 aparece na situação correspondente.

## Pendências

> **PENDENTE:** definir o repositório e a branch base do aplicativo.

> **PENDENTE:** a tela de vínculo de cargos depende da decisão sobre o modelo do vínculo, registrada na TASK-ORG-010.
