---
tipo: task
status: rascunho
identificador: TASK-ORG-010
execucao:
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-15
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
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
- verificar a permissão por meio da Auth API;
- calcular o `jobTitlesCount` da propriedade a partir dos cargos vinculados, em vez de devolvê-lo fixo em `0`. (Vindo da [TASK-ORG-004](task-org-004-catalogo-de-cargos-em-rota-propria.md).)

## O que não deve ser feito (fora do escopo)

- Catálogo de cargos, tratado na [TASK-ORG-004](task-org-004-catalogo-de-cargos-em-rota-propria.md);
- ocupantes do cargo, cujo recorte é `posterior`.

## Regras e referências

- [FEAT-ORG-004 — Vínculo de cargos ao setor](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-201` e `RN-ORG-105` (status: em revisão);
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
- [ ] A propriedade devolve `jobTitlesCount` calculado a partir dos cargos vinculados, e não fixo em `0`. (Vindo da TASK-ORG-004, decisão P4 de 2026-10-15.)

## Pendências

> **PENDENTE:** definir o repositório e a branch base. O serviço de Estrutura Organizacional ainda não existe no repositório de backend.

**Modelo do vínculo (decidido).** Um cargo do catálogo pode constar da lista de cargos de vários setores, conforme a `RN-ORG-201`, que substitui a `RN-ORG-79` e a `RN-ORG-91` (descontinuadas por decisão de Eduardo Kipper de 2026-10-06, registrada na [TASK-DOC-038](../../../docs/09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md)). O texto antigo desta Task, de 2026-10-03, ainda tratava o modelo como pendente.

> **PENDENTE:** o contrato descreve `jobTitlesCount` apenas como "Quantidade de cargos", sem dizer o que é contado: os cargos dos setores da propriedade, os cargos do tipo da propriedade ou outra base. Esta Task não escolhe a definição por conta própria.
> - **O que destrava:** decisão de Eduardo Kipper no contrato de Estrutura Organizacional.
> - **O que muda quando destravar:** o cálculo do `jobTitlesCount` segue a definição escolhida, com testes unitário e de contrato.
