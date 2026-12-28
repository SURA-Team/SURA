---
tipo: task
status: obsoleto
identificador: TASK-USER-035
modulo:
  - usuarios
  - estrutura-organizacional
area: backend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-USER-035 — Avaliar o escopo das permissões no org-api e no users-api

Substituída pela spec specs/020-escopo-de-permissoes/ (ADR-039).

## Objetivo

Fazer as verificações de permissão do `org-api` e do `users-api` avaliarem o escopo (`property` e `sector`) conforme a regra que a TASK-DOC-075 documentar a partir do ADR-007.

## Contexto

Categoria: backend. Módulos: Usuários e Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

- As verificações do `org-api` usam só `has_unrestricted` (por exemplo, `application/property_type_sector_service.py:104`); o levantamento contou 33 verificações nessa forma. Quem só tem a permissão com escopo é tratado como quem não a tem.
- No `sura-app`, o escopo é ignorado (`permissions-service.api.js:10-13`).
- O ADR-007 define o modelo de permissões com escopo; a regra de avaliação por operação ainda não está documentada para backend e aplicativo.

A TASK-DOC-075 documenta a regra de avaliação de escopo e o padrão de ação sem permissão.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviços `services/org-api` e `services/users-api`
- **Branch de trabalho:** `backend/task-user-035-avaliacao-do-escopo-das-permissoes`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-075:

- avaliação do escopo `property` e `sector` em cada verificação de permissão do `org-api` e do `users-api` que aceite escopo no catálogo (`allowedScopes`);
- filtragem das listagens pelo alcance do escopo, onde a regra assim definir;
- recusa com HTTP 403 para recurso fora do alcance, conforme o ADR-019.

## Fora do escopo

- O escopo de `transferUser`, já implementado pela [TASK-USER-017](../../../docs/09-tasks/backend/task-user-017-transferir-usuario.md);
- o `files-api`, que hoje recusa a permissão com escopo (*fail closed*), salvo decisão da TASK-DOC-075;
- o tratamento no aplicativo, na TASK-USER-036.

## Regras e referências

- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Matriz de Permissões — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão);
- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), extensão `x-sura-permissao` de cada operação.

## Requisitos técnicos

- Recusa por escopo com HTTP 403 e o formato de erro do ADR-019;
- permissão não resolvida responde HTTP 503, como já previsto nos contratos;
- testes com usuário de escopo `property`, de escopo `sector` e sem escopo.

## Dependências

- **Bloqueante:** TASK-DOC-075, com a regra de avaliação documentada.
- **Destrava** a TASK-USER-033 e, por ela, os campos travados de [TASK-USER-024](../../../docs/09-tasks/frontend/task-user-024-atualizar-o-convite-de-colaborador.md).

## Critérios de aceite

- [ ] Usuário com a permissão no escopo `property` acessa os recursos da própria propriedade e recebe HTTP 403 nos de outra, conforme a regra da TASK-DOC-075.
- [ ] Usuário com a permissão no escopo `sector` acessa só o que a regra define para o próprio setor.
- [ ] Usuário com a permissão sem escopo mantém o acesso atual.
- [ ] Listagens filtram pelo alcance do escopo onde a regra o exigir, com `totalItems` coerente.
- [ ] Nenhuma verificação do `org-api` e do `users-api` coberta pela regra trata a permissão com escopo como ausente.
- [ ] Os testes cobrem os três perfis de escopo nas operações alteradas.

## Pendências

> **PENDENTE:** regra de avaliação do escopo por operação (incluindo listagens) para backend e aplicativo, a documentar na TASK-DOC-075, que depende da TASK-DOC-051.
