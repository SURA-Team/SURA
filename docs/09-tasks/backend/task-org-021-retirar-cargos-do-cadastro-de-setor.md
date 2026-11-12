---
tipo: task
status: aprovado
identificador: TASK-ORG-021
execucao: concluida
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-22
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-22
tags:
  - status/aprovado
  - tipo/task
  - modulo/estrutura-organizacional
  - area/backend
  - execucao/concluida
---

# TASK-ORG-021 — Retirar os cargos do cadastro de setor no `org-api`

## Objetivo

Fazer o `createSector` do serviço de Estrutura Organizacional (`services/org-api`) recusar o campo `jobTitleIds`, para que a lista de cargos do setor seja mantida só por `replaceSectorJobTitles`, em Vínculos → Setores.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

Por decisão de Eduardo Kipper com Produto e UX/UI de 2026-10-09, registrada na [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md), os cadastros deixam de manter vínculos, e a lista de cargos do setor passa a ser mantida no menu Vínculos ([FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md)). O [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) acompanha a decisão: o corpo de `createSector` não tem `jobTitleIds` e não aceita campos desconhecidos (`additionalProperties: false`), e o schema `Sector` não tem `jobTitles`.

O código entregue segue as Tasks anteriores à decisão, que não foram alteradas por já estarem entregues:

- a [TASK-ORG-009](task-org-009-implementar-cadastro-e-manutencao-de-setores.md) aceita `jobTitleIds` como opcional e deixa a retirada do campo para a TASK-DOC-043;
- a [TASK-ORG-015](task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md) valida os `jobTitleIds` do cadastro de setor contra o catálogo de cargos.

Esta Task leva o código ao contrato.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `feature/task-org-021-retirar-cargos-do-cadastro-de-setor`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## O que deve ser feito (escopo)

- Retirar `jobTitleIds` da entrada de `createSector`: o campo, como qualquer campo desconhecido, retorna HTTP 400 com `VALIDATION_ERROR`, conforme o contrato e o [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- retirar do cadastro de setor a consulta ao catálogo de cargos que validava `jobTitleIds`;
- deixar de devolver `jobTitles` nas respostas de setor, conforme o schema `Sector`;
- manter a consulta dos cargos do setor em `getSectorJobTitles` e a alteração em `replaceSectorJobTitles`, sem mudança de comportamento.

## O que não deve ser feito (fora do escopo)

- Telas do aplicativo: a retirada dos cargos do cadastro de setor no aplicativo é da [TASK-ORG-013](../frontend/task-org-013-telas-de-setores-e-cargos.md), e as telas de Vínculos são da [TASK-ORG-018](../frontend/task-org-018-telas-de-vinculos.md);
- alteração das Tasks já entregues, TASK-ORG-009 e TASK-ORG-015;
- migração dos vínculos de cargos já gravados, que continuam válidos na lista de cargos do setor.

## Regras e referências

- [FEAT-ORG-003 — Cadastro e manutenção de setores](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md) e [FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `createSector`, `getSector`, `getSectorJobTitles` e `replaceSectorJobTitles`, e schema `Sector`;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-200` e `RN-ORG-201` (status: em revisão);
- [TASK-DOC-043 — Documentar o menu de Vínculos e tirar os vínculos dos cadastros](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

## Requisitos técnicos

- O termo `role` não é usado para cargo; o cargo usa `jobTitle`, conforme o [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- as respostas de erro seguem o catálogo do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Dependências

Bloqueada por: nenhuma. A TASK-ORG-009 e a TASK-ORG-015 já entregaram o cadastro de setor que esta Task ajusta.

Desbloqueia: nenhuma Task.

## Critérios de aceite

- [x] `createSector` com `jobTitleIds` retorna HTTP 400 com `VALIDATION_ERROR`, e nenhum setor é criado.
- [x] `createSector` com somente o nome e o tipo cria o setor sem cargos.
- [x] As respostas de `createSector`, `getSector` e `listSectors` não têm `jobTitles`.
- [x] Um setor criado antes desta Task com cargos continua com os mesmos cargos em `getSectorJobTitles`.

**Registro — entrega.** O código está no [SURA-Team/SURA#100](https://github.com/SURA-Team/SURA/pull/100), contra a `dev`. A evidência de cada critério está na descrição desse pull request.

## Pendências

> **PENDENTE:** definir o responsável pela execução desta Task.
