---
tipo: task
status: obsoleto
identificador: TASK-ORG-063
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-11-17
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-063 — Implementar as operações do setor na propriedade

Substituída pela spec specs/009-setor-na-propriedade/ (ADR-039).

## Objetivo

Implementar no `org-api` as operações do setor dentro da propriedade que a TASK-DOC-068 aprovar e descrever no contrato.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

A tela PROP 05 (setor na propriedade) traz ações sem operação no contrato: detalhe, responsáveis, inativar nesta propriedade, exportar e histórico. "Inativar setor nesta propriedade" contraria o ADR-017, que vincula setores ao tipo de propriedade. A [TASK-ORG-035](../../../docs/09-tasks/frontend/task-org-035-atualizar-o-setor-na-propriedade.md) está aprovada, mas a própria pendência dela condiciona a aprovação a essa decisão. No `sura-app`, a tela usa mock nos dois modos (`property-sectors-service.js:3-25`).

A [DOC-068](https://suricatotask.lovable.app/decisoes), do Tech Lead, decidiu as ações, sem exceção ao ADR-017, e a TASK-DOC-068 as descreveu no contrato (ver Pendências).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-063-setor-na-propriedade`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-068:

- cada operação aprovada do setor na propriedade, com a permissão, os parâmetros, as respostas e os erros registrados no contrato.

## Fora do escopo

- As ações não aprovadas na TASK-DOC-068;
- o histórico do setor na propriedade (`listPropertySectorHistory` e `exportPropertySectorHistory`), aprovado pela DOC-068 (q17 e q18), na TASK-ORG-058;
- a integração do aplicativo, na TASK-ORG-066.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [FEAT-ORG-002 — Vínculo de setores ao tipo de propriedade](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- operações de alteração geram evento de auditoria (ADR-008);
- testes de contrato de cada operação aprovada.

## Dependências

- **Bloqueante:** TASK-DOC-068, com o contrato atualizado e, se houver exceção, a nova versão do ADR-017 aceita.
- **Destrava** a TASK-ORG-066 e, por ela, [TASK-ORG-035](../../../docs/09-tasks/frontend/task-org-035-atualizar-o-setor-na-propriedade.md).

## Critérios de aceite

- [ ] Cada operação aprovada na TASK-DOC-068 responde conforme o contrato, com a permissão definida e HTTP 403 sem ela.
- [ ] Propriedade ou setor inexistente retorna HTTP 404 com o código do contrato.
- [ ] Cada operação de alteração gera evento de auditoria.
- [ ] Os testes de contrato cobrem cada operação aprovada.

## Pendências

As ações do setor na propriedade estão decididas na [DOC-068](https://suricatotask.lovable.app/decisoes) do Suricato, do Tech Lead, e descritas no Contrato OpenAPI de Estrutura Organizacional pela TASK-DOC-068, sem exceção ao ADR-017: `getPropertySector`, `getPropertySectorManagers` e `replacePropertySectorManagers`, com a permissão `structures.propertySectorManagers.update` ([ADR-036](../../02-arquitetura/adrs/ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md)), e o filtro `sectorId` em `listPropertyLinkedUsers`. "Inativar setor nesta propriedade" e a exportação de dados do setor não existem.

> **PENDENTE:** o contrato de Usuários ainda não tem o filtro por setor em `listPropertyUserLinks`, a contagem de convites pendentes por setor e propriedade nem o aviso da inativação e da transferência de usuário. As dependências estão em `x-sura-pendencias` das operações acima. Os nomes dos responsáveis por `userId` já vêm de `lookupUsersByIds` (TASK-DOC-084).
