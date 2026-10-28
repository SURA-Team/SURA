---
tipo: task
status: rascunho
identificador: TASK-ORG-052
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

# TASK-ORG-052 — Implementar a transição de situação da propriedade

## Objetivo

Implementar no Serviço de Estrutura Organizacional a situação inicial da propriedade e a transição de Em implantação para Ativa, conforme a TASK-DOC-059.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

- O frame PROP 02.1 diz que a propriedade "entra como Ativa", e o PROP 02.10 oferece Ativa e Em implantação. O contrato aceita `active` e `implementation` no cadastro (`PropertyInput.status`, `RN-ORG-199`).
- O PROP 04.1 mostra o Status editável, e o PROP 04.5 diz que ele "muda apenas por Inativar ou Reativar". O contrato aceita `status` em `PropertyUpdateInput`.
- A passagem de Em implantação para Ativa (`RN-ORG-08`) não tem caminho definido nas telas.

A situação inicial, a operação e a permissão da transição e a editabilidade do Status na edição são decididas na TASK-DOC-059.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-052-transicao-de-situacao-da-propriedade`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-059:

- situação inicial aceita em `createProperty`;
- transição de `implementation` para `active` pela operação e com a permissão registradas no contrato;
- aceitação ou recusa de `status` em `updateProperty`.

## Fora do escopo

- A inativação e a reativação (`inactivateProperty` e `activateProperty`), já implementadas;
- as telas de cadastro e edição, nas TASK-ORG-030 e TASK-ORG-032.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `createProperty` e `updateProperty` e schemas `PropertyInput`, `PropertyUpdateInput` e `PropertyStatus`;
- `RN-ORG-08` e `RN-ORG-199`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- mudança de situação gera evento de auditoria (ADR-008);
- operações de escrita sobre a propriedade seguem o controle otimista por `If-Match` já previsto no contrato (ADR-017);
- testes de contrato das operações alteradas.

## Dependências

- **Bloqueante:** TASK-DOC-059, com o contrato atualizado.
- **Relacionadas:** [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md) e [TASK-ORG-032](../../../docs/09-tasks/frontend/task-org-032-atualizar-a-edicao-de-propriedade.md), que exibem a situação.

## Critérios de aceite

- [ ] `createProperty` aceita somente as situações iniciais definidas na TASK-DOC-059; outro valor retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] A transição de `implementation` para `active` está disponível pela operação definida no contrato, exige a permissão registrada e retorna HTTP 403 sem ela.
- [ ] A transição a partir de outra situação é recusada com o código de erro definido no contrato.
- [ ] `updateProperty` aceita ou recusa `status` conforme a TASK-DOC-059.
- [ ] Cada transição gera evento de auditoria.
- [ ] Os testes de contrato cobrem a situação inicial, a transição válida e as recusas.

## Pendências

> **PENDENTE:** situação inicial, operação e permissão da transição de Em implantação para Ativa e editabilidade do Status na edição, a decidir na TASK-DOC-059.
