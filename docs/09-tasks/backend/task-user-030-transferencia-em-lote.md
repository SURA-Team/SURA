---
tipo: task
status: obsoleto
identificador: TASK-USER-030
modulo: usuarios
area: backend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/usuarios
---

# TASK-USER-030 — Implementar a transferência em lote

Substituída pela [SPEC-018 — Transferência de colaboradores](../../../specs/018-transferencia-de-colaboradores/spec.md) (ADR-039).

## Objetivo

Implementar no Serviço de Usuários a transferência de vários colaboradores para um mesmo destino, com a atomicidade, o tratamento de falha parcial e o tratamento de convites que a TASK-DOC-069 definir.

## Contexto

Categoria: backend. Módulo: Usuários. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

- A [TASK-ORG-034](../../../docs/09-tasks/frontend/task-org-034-atualizar-colaboradores-vinculados-e-transferencia.md) prevê seleção múltipla com destino único, mas o contrato só tem `transferUser` (`POST /users/{id}/transfer`), individual, entregue pela [TASK-USER-017](../../../docs/09-tasks/backend/task-user-017-transferir-usuario.md).
- A mesma Task inclui "convite pendente" na seleção, enquanto a `RN-ORG-58` e a FEAT-USER-012 dizem que o convite é cancelado, e não transferido; `transferUser` recusa convite pendente com `USER_INVALID_STATE`.
- As `RN-USER-33`, `34`, `50` e `51` (aceite pelo destino) contrariam a transferência imediata de `transferUser`.

A TASK-DOC-069 decide entre operação própria e N chamadas, a atomicidade, a falha parcial, os convites, o aceite e a cardinalidade do vínculo.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `backend/task-user-030-transferencia-em-lote`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-069:

- operação de transferência em lote descrita no contrato, ou registro de que o lote é feito por N chamadas a `transferUser`, caso em que esta Task se limita ao que a decisão exigir do backend;
- comportamento de falha parcial e atomicidade;
- tratamento de convites pendentes selecionados;
- as mesmas regras de `transferUser` aplicadas a cada colaborador: permissão `users.users.transfer`, alcance por escopo, travas do ADR-030 e invalidação do cache de autorização.

## Fora do escopo

- A transferência com aceite pelo destino, se a TASK-DOC-069 mantiver o recorte `posterior`;
- a tela de colaboradores e transferência, na TASK-ORG-034.

## Regras e referências

- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação `transferUser` e schema `TransferInput`;
- [FEAT-USER-005 — Transferência de usuário](../../../docs/03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md) e [FEAT-USER-012 — Convite de funcionário](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md);
- `RN-ORG-58`, `RN-USER-33`, `RN-USER-34`, `RN-USER-50` e `RN-USER-51`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- evento de auditoria por colaborador transferido (ADR-008);
- testes de contrato da operação, se houver operação própria.

## Dependências

- **Bloqueante:** TASK-DOC-069, com o contrato e as regras atualizados.
- **Destrava** a verificação contra a API real de [TASK-ORG-034](../../../docs/09-tasks/frontend/task-org-034-atualizar-colaboradores-vinculados-e-transferencia.md).

## Critérios de aceite

- [ ] A transferência de vários colaboradores para um destino responde conforme o contrato definido na TASK-DOC-069.
- [ ] Com um colaborador que não pode ser transferido, o resultado segue a regra de atomicidade ou de falha parcial definida, e a resposta identifica o colaborador e o motivo.
- [ ] Convites pendentes selecionados são tratados conforme a TASK-DOC-069.
- [ ] Cada colaborador transferido gera um evento de auditoria e tem o cache de autorização invalidado, como em `transferUser`.
- [ ] Os testes de contrato cobrem lote sem erros, lote com um colaborador recusado e lote com convite pendente.

## Pendências

> **PENDENTE:** operação própria ou N chamadas, atomicidade, falha parcial, convites, transferência imediata ou com aceite e cardinalidade do vínculo, a decidir na TASK-DOC-069.

> **PENDENTE:** limite de colaboradores por lote, se houver operação própria, a registrar no contrato pela TASK-DOC-069.
