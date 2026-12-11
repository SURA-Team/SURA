---
tipo: task
status: obsoleto
identificador: TASK-ORG-065
modulo:
  - estrutura-organizacional
  - usuarios
area: frontend
atualizado_em: 2026-11-23
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-ORG-065 — Remover dependências de mock e vocabulários fixos do código de produção

Substituída pela spec specs/005-propriedades/ (ADR-039).

## Objetivo

Retirar do código usado no modo API as importações de mock, os vocabulários fixos de região e de tipo de setor e o código duplicado ou sem uso, sem alteração visual.

## Contexto

Categoria: frontend (não visual). Módulos: Estrutura Organizacional e Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28 e código do `sura-app` (`origin/dev`, 7dc755d).

- Constantes de mock usadas no modo API: `src/features/properties/property-form-model.js:10-13`, `src/features/properties/property-images.js:1`, `src/services/users/users-service.api.js:5`, `src/services/sectors/sectors-service.js:95-101`, `src/services/job-titles/job-titles-service.js:56` e `src/services/properties/properties-service.js:58`.
- Região e tipo de setor fixos: `src/features/properties/property-list-filters.js:25-43` (north, northeast, midwest, southeast e south) e `src/features/sectors/sector-list-filters.js:36`.
- `toQueryString` duplicado em `src/services/files/files-service.api.js:12`.
- `readFileContent` e `uploadFileContent` sem uso.

O vocabulário de região está PENDENTE no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e é decidido na TASK-DOC-060.

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-065-remover-mocks-do-codigo-de-producao`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Remover as importações de `mocks/` e `fixtures/` dos módulos `*.api.js` e dos modelos usados em produção, mantendo-as só nas implementações de mock;
- obter os vocabulários de região e de tipo de setor das operações `getPropertyFormOptions` e `getSectorFormOptions` ou de enum do contrato, conforme a TASK-DOC-060 para a região;
- usar uma única implementação de `toQueryString`;
- remover `readFileContent` e `uploadFileContent`, se continuarem sem uso.

## Fora do escopo

- Alterações visuais nos filtros, que ficam na [TASK-ORG-029](../../../docs/09-tasks/frontend/task-org-029-atualizar-a-lista-de-propriedades.md) e na [TASK-ORG-036](../../../docs/09-tasks/frontend/task-org-036-atualizar-a-lista-de-setores.md);
- mudanças no contrato ou no backend.

## Regras e referências

- [ADR-021 — Mocks de dependências entre serviços](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), `getPropertyFormOptions` e `getSectorFormOptions`;
- [TASK-ORG-027](../../../docs/09-tasks/frontend/task-org-027-ajustes-do-aplicativo-vistos-no-teste-sem-mocks.md), ajustes vistos no teste sem mocks.

## Requisitos técnicos

- O modo de mock continua funcionando com os mesmos dados;
- a parte de região só é implementada depois da decisão da TASK-DOC-060; o restante não depende de decisão.

## Dependências

- TASK-DOC-060, para o vocabulário de região, e TASK-ORG-053, se o vocabulário for exposto por operação nova;
- contribui para a verificação contra a API real do filtro de região da [TASK-ORG-029](../../../docs/09-tasks/frontend/task-org-029-atualizar-a-lista-de-propriedades.md).

## Critérios de aceite

- [ ] Nenhum módulo `*.api.js` nem modelo usado em produção importa de `mocks/` ou `fixtures/`; a busca por esses caminhos só encontra implementações de mock e testes.
- [ ] No modo API, as opções de região e de tipo de setor vêm da resposta do servidor, e não de lista fixa no código.
- [ ] Existe uma única implementação de `toQueryString`.
- [ ] `readFileContent` e `uploadFileContent` foram removidas ou têm uso.
- [ ] A suíte de testes do aplicativo passa nos modos mock e API.

## Pendências

> **PENDENTE:** vocabulário de região, decidido na TASK-DOC-060.
