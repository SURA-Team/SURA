---
tipo: task
status: aprovado
identificador: TASK-ORG-010
execucao:
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-03
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-010 — Implementar o vínculo de cargos ao setor

## Objetivo

Implementar no serviço de Estrutura Organizacional o vínculo de cargos a um setor e a consulta do cargo dentro do setor, conforme a FEAT-ORG-004.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

A [FEAT-ORG-004 — Vínculo de cargos ao setor](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md) faz parte do recorte do MVP. Hoje o contrato só vincula cargos no cadastro do setor (`jobTitleIds`). A operação de vínculo a um setor existente entra no contrato pela [TASK-DOC-038](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-org-010-vinculo-de-cargos-ao-setor`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Implementar o vínculo de cargos a um setor existente, definido pela TASK-DOC-038;
- recusar o vínculo a setor inativo e de cargo inativo;
- devolver, no detalhe do setor, os cargos vinculados;
- emitir evento de auditoria na alteração do vínculo, conforme o [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- verificar a permissão por meio da Auth API.

## O que não deve ser feito (fora do escopo)

- Catálogo de cargos, tratado na [TASK-ORG-004](task-org-004-catalogo-de-cargos-em-rota-propria.md);
- ocupantes do cargo, cujo recorte é `posterior`.

## Regras e referências

- [FEAT-ORG-004 — Vínculo de cargos ao setor](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RB-GCA-092` a `RB-GCA-092-F`, `RB-GCA-094-C` e `RB-GCA-096` (status: em revisão);
- [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md).

## Requisitos técnicos

- O termo `role` não é usado para cargo; o cargo usa `jobTitle`, conforme o ADR-020;
- as respostas de erro seguem o catálogo do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Dependências

Bloqueada por:

- [TASK-DOC-038 — Completar o contrato de Estrutura Organizacional para as features do MVP](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md);
- [TASK-ORG-004 — Catálogo de cargos em rota própria com ciclo completo](task-org-004-catalogo-de-cargos-em-rota-propria.md).

Desbloqueia: [TASK-ORG-013](../frontend/task-org-013-telas-de-setores-e-cargos.md).

## Critérios de aceite

- [ ] Um cargo ativo vinculado a um setor ativo aparece no detalhe do setor.
- [ ] O vínculo a um setor inativo é recusado.
- [ ] O vínculo de um cargo inativo é recusado.
- [ ] A alteração do vínculo gera evento de auditoria.

## Pendências

> **PENDENTE:** definir o repositório e a branch base. O serviço de Estrutura Organizacional ainda não existe no repositório de backend.

> **PENDENTE:** decidir o modelo do vínculo: se um cargo pertence a um único setor, como dizem `RB-GCA-092-E` e `RB-GCA-094-C`, ou se pode ser vinculado a vários setores pelo cadastro do setor, como faz o contrato. Esta Task não pode ser executada sem essa decisão.
