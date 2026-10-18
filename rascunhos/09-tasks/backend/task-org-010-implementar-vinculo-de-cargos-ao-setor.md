---
tipo: task
status: rascunho
identificador: TASK-ORG-010
execucao:
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-18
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

A [FEAT-ORG-004 — Vínculo de cargos ao setor](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md) faz parte do recorte do MVP. A operação de vínculo a um setor existente, `PUT /sectors/{id}/job-titles` (`replaceSectorJobTitles`), entrou no contrato pela [TASK-DOC-038](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md).

O modelo do vínculo foi decidido por Eduardo Kipper em 2026-10-06, na TASK-DOC-038: o cargo é do catálogo e pode constar da lista de cargos de vários setores, mantida pelo próprio setor (`RN-ORG-201`), que substitui as `RN-ORG-79` e `RN-ORG-91`, descontinuadas. Por decisão de 2026-10-09, registrada na [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md), a lista de cargos do setor é mantida só por `replaceSectorJobTitles`, em Vínculos → Setores: o cadastro do setor (`createSector`) não aceita mais `jobTitleIds`, recusa implementada na [TASK-ORG-009](task-org-009-implementar-cadastro-e-manutencao-de-setores.md), dona do `createSector`.

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-org-010-vinculo-de-cargos-ao-setor`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Implementar o vínculo de cargos a um setor existente, por `GET` e `PUT /sectors/{id}/job-titles`, com a substituição da lista completa e o controle otimista de concorrência do contrato;
- recusar o vínculo a setor inativo e de cargo inativo;
- recusar a retirada de cargo com ocupantes ativos ou convites pendentes no setor, sem alterar a lista;
- devolver os cargos do setor em `getSectorJobTitles`, com o `ETag` da lista;
- emitir evento de auditoria na alteração do vínculo, conforme o [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- verificar a permissão por meio da Auth API.

## O que não deve ser feito (fora do escopo)

- Catálogo de cargos, tratado na [TASK-ORG-004](task-org-004-catalogo-de-cargos-em-rota-propria.md);
- ocupantes do cargo, cujo recorte é `posterior`.

## Regras e referências

- [FEAT-ORG-004 — Vínculo de cargos ao setor](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-76`, `RN-ORG-80`, `RN-ORG-98`, `RN-ORG-200` e `RN-ORG-201` (status: em revisão);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `getSectorJobTitles` e `replaceSectorJobTitles`;
- [FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md).

## Requisitos técnicos

- O termo `role` não é usado para cargo; o cargo usa `jobTitle`, conforme o ADR-020;
- as respostas de erro seguem o catálogo do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Dependências

Bloqueada por:

- [TASK-DOC-038 — Completar o contrato de Estrutura Organizacional para as features do MVP](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md);
- [TASK-ORG-004 — Catálogo de cargos em rota própria com ciclo completo](task-org-004-catalogo-de-cargos-em-rota-propria.md).

Desbloqueia: [TASK-ORG-013](../frontend/task-org-013-telas-de-setores-e-cargos.md), quanto aos cargos no detalhe do setor, e [TASK-ORG-018 — Implementar as telas de Vínculos](../frontend/task-org-018-telas-de-vinculos.md).

## Critérios de aceite

- [ ] Um cargo ativo vinculado a um setor ativo aparece em `getSectorJobTitles`.
- [ ] O vínculo a um setor inativo é recusado.
- [ ] O vínculo de um cargo inativo é recusado.
- [ ] A alteração do vínculo gera evento de auditoria.
- [ ] Um mesmo cargo pode constar da lista de cargos de dois setores.
- [ ] A retirada de cargo com ocupantes ativos ou convites pendentes no setor é recusada, e a lista não muda.
- [ ] Um `PUT` com versão desatualizada da lista é recusado, conforme o contrato.

## Pendências

> **PENDENTE:** definir o repositório e a branch base. O serviço de Estrutura Organizacional ainda não existe no repositório de backend.

O modelo do vínculo foi decidido em 2026-10-06, na TASK-DOC-038 (`RN-ORG-201`), e a retirada dos cargos do cadastro do setor, em 2026-10-09, na TASK-DOC-043.
