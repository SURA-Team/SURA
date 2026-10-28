---
tipo: task
status: rascunho
identificador: TASK-ORG-053
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-053 — Aplicar o vocabulário de região da propriedade

## Objetivo

Aplicar no Serviço de Estrutura Organizacional os valores, os rótulos e a regra de derivação de `region` que a TASK-DOC-060 definir, e expô-los da forma registrada no contrato.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

- O frame PROP 01.10 mostra as opções do filtro "Região — PENDENTE".
- O contrato deriva `region` de `stateCode` no servidor e marca o vocabulário como PENDENTE (schema `Property` e pendências do cabeçalho).
- O `org-api` aceita no filtro as cinco regiões do IBGE em inglês, com `center_west` (`schemas/property.py:134`, `domain/brazilian_states.py:3`). O `sura-app` fixa outra lista, com `midwest` no lugar de `center_west` (`property-list-filters.js:25-43`).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-053-vocabulario-de-regiao`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-060:

- valores de `region` e a derivação a partir de `stateCode`;
- exposição dos valores e dos rótulos por `getPropertyFormOptions` ou como enum no contrato;
- filtro `region` de `listProperties` restrito aos valores definidos.

## Fora do escopo

- A remoção do vocabulário fixo no aplicativo, na TASK-ORG-065;
- a tela de lista de propriedades, na TASK-ORG-029.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), schema `Property` (`region`) e operações `listProperties` e `getPropertyFormOptions`;
- [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- valor de filtro fora do vocabulário recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- testes de contrato de `listProperties`, `getProperty` e, se aplicável, `getPropertyFormOptions`.

## Dependências

- **Bloqueante:** TASK-DOC-060, com o contrato atualizado.
- **Destrava** a verificação contra a API real de [TASK-ORG-029](../../../docs/09-tasks/frontend/task-org-029-atualizar-a-lista-de-propriedades.md).
- **Relacionada:** TASK-ORG-065, que retira a lista fixa do aplicativo.

## Critérios de aceite

- [ ] `getProperty` e `listProperties` devolvem em `region` somente os valores definidos na TASK-DOC-060, derivados de `stateCode` pela regra registrada.
- [ ] Os valores e os rótulos estão disponíveis na operação ou no enum definidos no contrato.
- [ ] `listProperties` com `region` fora do vocabulário retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Os testes de contrato cobrem uma UF de cada região e um valor inválido.

## Pendências

> **PENDENTE:** valores, rótulos e regra de derivação de `region`, e forma de exposição (`getPropertyFormOptions` ou enum), a decidir na TASK-DOC-060.

> **PENDENTE:** o backend usa `center_west` e o aplicativo usa `midwest`. A TASK-DOC-060 deve fixar o valor; esta Task não escolhe um deles.
