---
tipo: task
status: aprovado
identificador: TASK-ORG-063
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-063 — Implementar as operações do setor na propriedade

## Objetivo

Implementar no `org-api` as operações do setor dentro da propriedade que a TASK-DOC-068 aprovar e descrever no contrato.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

A tela PROP 05 (setor na propriedade) traz ações sem operação no contrato: detalhe, responsáveis, inativar nesta propriedade, exportar e histórico. "Inativar setor nesta propriedade" contraria o ADR-017, que vincula setores ao tipo de propriedade. A [TASK-ORG-035](../../../docs/09-tasks/frontend/task-org-035-atualizar-o-setor-na-propriedade.md) está aprovada, mas a própria pendência dela condiciona a aprovação a essa decisão. No `sura-app`, a tela usa mock nos dois modos (`property-sectors-service.js:3-25`).

A TASK-DOC-068 decide quais ações existem e, se houver exceção por propriedade, a nova versão do ADR-017.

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
- o histórico funcional, na TASK-ORG-058, se a TASK-DOC-068 aprovar o histórico do setor na propriedade;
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

> **PENDENTE:** quais ações do setor na propriedade existem e se há exceção ao ADR-017, a decidir na TASK-DOC-068. Se nenhuma operação nova for aprovada, esta Task deve ser cancelada.
