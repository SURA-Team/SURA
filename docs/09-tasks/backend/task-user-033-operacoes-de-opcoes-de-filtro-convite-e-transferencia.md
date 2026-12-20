---
tipo: task
status: obsoleto
identificador: TASK-USER-033
modulo: usuarios
area: backend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/usuarios
---

# TASK-USER-033 — Implementar as opções de filtro, de convite e de transferência

Substituída pela spec specs/019-opcoes-de-filtro-do-servidor/ (ADR-039).

## Objetivo

Implementar no Serviço de Usuários as operações de opções que a TASK-DOC-073 descrever no contrato, para que o aplicativo obtenha em uma chamada as opções de filtro da lista de usuários, do convite e da transferência, com o escopo e as travas aplicados no servidor.

## Contexto

Categoria: backend. Módulo: Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

No `sura-app`, `getUserFilterOptions`, `getInvitationOptions` e `getTransferOptions` são montadas no cliente, com uma chamada por propriedade, setor e cargo (`users-service.api.js:186-281`). `getInvitationOptions` devolve `scope: {}` e, por isso, não trava nenhum campo no modo real. O contrato de Usuários não tem operações de opções.

A TASK-DOC-073 descreve as operações no contrato, com o escopo do ADR-007 e as travas do ADR-030 aplicados no servidor.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `backend/task-user-033-operacoes-de-opcoes-de-filtro-convite-e-transferencia`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-073:

- operação de opções de filtro da lista de usuários;
- operação de opções do convite, com os campos travados pelo escopo de quem convida;
- operação de opções da transferência, com origem e destino no alcance do escopo e as travas de hierarquia de cargos e de `admin`;
- consulta a Estrutura Organizacional pelo servidor, sem chamadas por item no cliente.

## Fora do escopo

- A avaliação geral do escopo das permissões nos serviços, na TASK-USER-035;
- o uso das operações no aplicativo, na TASK-USER-037.

## Regras e referências

- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações `inviteUser` e `transferUser`;
- [FEAT-USER-008 — Busca de usuários e perfis](../../../docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md) e [FEAT-USER-012 — Convite de funcionário](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md);
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- parâmetro desconhecido recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- testes de contrato de cada operação, com usuário sem escopo e com escopo restrito.

## Dependências

- **Bloqueantes:** TASK-DOC-073, com as operações no contrato; TASK-USER-035, para a avaliação do escopo.
- **Destrava** a TASK-USER-037 e, por ela, a verificação contra a API real de [TASK-USER-023](../../../docs/09-tasks/frontend/task-user-023-atualizar-a-lista-de-usuarios.md) e [TASK-USER-024](../../../docs/09-tasks/frontend/task-user-024-atualizar-o-convite-de-colaborador.md).

## Critérios de aceite

- [ ] Cada operação definida na TASK-DOC-073 responde em uma única chamada, conforme o contrato.
- [ ] Para quem tem permissão com escopo `property` ou `sector`, as opções do convite e da transferência trazem só o que está no alcance do escopo, e os campos travados vêm indicados como o contrato define.
- [ ] As opções de cargo respeitam a trava da hierarquia de cargos do ADR-030.
- [ ] Sem a permissão exigida, a resposta é HTTP 403.
- [ ] Os testes de contrato cobrem usuário sem escopo, com escopo `property` e com escopo `sector`.

## Pendências

> **PENDENTE:** operações, parâmetros, formato das opções e representação dos campos travados, a definir no contrato pela TASK-DOC-073.
