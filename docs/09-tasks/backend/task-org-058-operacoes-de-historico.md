---
tipo: task
status: obsoleto
identificador: TASK-ORG-058
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-11-17
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-058 — Implementar o histórico de propriedades, setores e cargos

Substituída pela spec specs/012-historico-da-estrutura/ (ADR-039).

## Objetivo

Implementar no `org-api` o histórico funcional de propriedades, setores e cargos e as operações de consulta que a TASK-DOC-064 descrever no contrato, incluindo o preenchimento de `Property.history`.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

- O frame PROP 03 (detalhe da propriedade) e o CARG 03 (detalhe do cargo) mostram "Histórico recente"; os conflitos PROP 04.6, SET 04.6 e CARG 04.2 oferecem "Ver alterações".
- A FEAT-ORG-006 deixa pendentes o tipo, os campos e os atores do histórico.
- O contrato tem `Property.history` (lista de `occurredAt` e `description`), mas nenhuma operação de histórico, e o `org-api` não devolve o campo (`api/presenters.py`).
- O [ADR-029 — Histórico funcional separado da trilha de auditoria](../../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md), aceito, já define onde o histórico fica: no PostgreSQL do serviço dono, gravado na mesma transação da alteração, sem alteração nem exclusão de itens, e independente do evento de auditoria do ADR-008.

Os eventos, os campos, os atores, a retenção, o conteúdo de "Ver alterações" e as operações são decididos na TASK-DOC-064.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-058-operacoes-de-historico`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-064 e no ADR-029:

- tabela de histórico funcional no banco do `org-api`, com permissão só de inclusão e leitura para o usuário da aplicação;
- gravação do item de histórico na mesma transação de cada alteração definida como evento de histórico;
- operações de consulta do histórico de propriedade, setor e cargo descritas no contrato;
- histórico do setor na propriedade, `listPropertySectorHistory` e `exportPropertySectorHistory` (CSV), acrescentados pela TASK-DOC-068 conforme a [DOC-068](https://suricatotask.lovable.app/decisoes), perguntas q17 e q18, com o item `managersChanged` gravado por `replacePropertySectorManagers`;
- `Property.history` preenchido conforme o contrato.

## Fora do escopo

- A trilha de auditoria do ADR-008, que continua sendo emitida pelas operações;
- o histórico de usuários e perfis (FEAT-USER-007);
- as telas de histórico e de "Ver alterações".

## Regras e referências

- [ADR-029 — Histórico funcional separado da trilha de auditoria](../../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md);
- [FEAT-ORG-006 — Histórico de propriedades, setores e cargos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md);
- `RN-ORG-147` a `RN-ORG-158`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), schema `Property` (`history`);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

## Requisitos técnicos

- Item de histórico gravado na mesma transação da alteração, sem alteração nem exclusão posterior (ADR-029);
- senha, token e dados excluídos pelo ADR-029 nunca entram no histórico;
- respostas no envelope do contrato;
- testes de contrato das operações de consulta.

## Dependências

- **Bloqueante:** TASK-DOC-064, com as operações no contrato.
- **Destrava** "Ver alterações" de [TASK-ORG-032](../../../docs/09-tasks/frontend/task-org-032-atualizar-a-edicao-de-propriedade.md) e o "Histórico recente" dos detalhes de propriedade e de cargo, conforme a decisão.

## Critérios de aceite

- [ ] Cada alteração definida na TASK-DOC-064 grava um item de histórico com ação, registro, responsável, data e hora, valores anteriores e novos e motivo, quando houver.
- [ ] Uma alteração recusada por validação de negócio não grava item de histórico.
- [ ] As operações de consulta do histórico de propriedade, setor e cargo respondem conforme o contrato, com a permissão definida e HTTP 403 sem ela.
- [ ] `getProperty` devolve `history` conforme o contrato.
- [ ] O usuário de banco da aplicação não consegue alterar nem excluir itens do histórico.
- [ ] Os testes de contrato cobrem as operações de histórico.

## Pendências

> **PENDENTE:** eventos, campos, atores, retenção, conteúdo de "Ver alterações" e operações de histórico, a decidir na TASK-DOC-064.

> **PENDENTE:** o levantamento cita a pendência C7 sobre o destino do histórico; o ADR-029, aceito, informa que ela está resolvida. A TASK-DOC-064 deve partir do ADR-029.
