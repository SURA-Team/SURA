---
tipo: task
status: aprovado
identificador: TASK-DOC-029
modulo: autenticacao-e-acessos
area: documentacao
execucao: concluida
atualizado_em: 2026-11-09
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-11-09
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-DOC-029 — Registrar `SERVICE_UNAVAILABLE` no catálogo e no contrato de Autenticação

## Objetivo

Registrar o código transversal `SERVICE_UNAVAILABLE` no catálogo de erros e declarar seu uso nas respostas HTTP 503 do contrato de Autenticação e Acessos.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) faz o login, a renovação e a solicitação de redefinição de senha dependerem do Serviço de Usuários e define que a indisponibilidade responde HTTP 503 com `SERVICE_UNAVAILABLE`. O mesmo código passa a valer para as operações que dependem da resolução de permissões do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), que hoje declaram HTTP 503 sem código no catálogo.

O catálogo vigente está no [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e precisa ser espelhado nas convenções dos contratos. As tasks de backend dependem do contrato atualizado.

A [TASK-DOC-017](task-doc-017-atualizar-contrato-openapi-autenticacao.md) reescreve o mesmo contrato. Para evitar duas rodadas de alteração no mesmo arquivo, esta task é executada junto dela ou logo depois.

## Escopo

| Documento | Ação |
|---|---|
| [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) | Acrescentar `SERVICE_UNAVAILABLE` (503) à classe Transversais do catálogo, citando o ADR-025 |
| [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) | Espelhar o código no catálogo das convenções |
| [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) | Declarar `SERVICE_UNAVAILABLE` nas respostas HTTP 503 de `login`, `refreshSession`, `forgotPassword` e das operações que dependem da resolução de permissões |

## Fora do escopo

- Contrato do Serviço de Usuários, tratado na [TASK-AUTH-029](../backend/task-auth-029-consumir-servico-de-usuarios-por-mock.md);
- implementação no `auth-api`, tratada na [TASK-AUTH-030](../backend/task-auth-030-separar-credencial-e-consultar-servico-de-usuarios.md);
- renomeação de `AUTH_RATE_LIMIT_UNAVAILABLE`, que o ADR-025 mantém.

## Regras e referências

- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), seções "Indisponibilidade" e "Código de erro";
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), seção "Catálogo de códigos de erro";
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), seção "Indisponibilidade".

## Entregáveis

Versões atualizadas do ADR-019 e do contrato em `rascunhos/`, espelhando o caminho de destino. As convenções dos contratos estão com `status: em-revisao` e podem ser editadas no lugar.

## Critérios de aceite

- [x] O catálogo do ADR-019 lista `SERVICE_UNAVAILABLE` (503) na classe Transversais, com referência ao ADR-025.
- [x] O catálogo das convenções dos contratos contém `SERVICE_UNAVAILABLE` com o mesmo significado do ADR-019.
- [x] As respostas HTTP 503 de `login`, `refreshSession` e `forgotPassword` declaram `SERVICE_UNAVAILABLE`, além de `AUTH_RATE_LIMIT_UNAVAILABLE` onde o limite de requisições se aplica.
- [x] As operações que dependem da resolução de permissões declaram HTTP 503 com `SERVICE_UNAVAILABLE`.
- [x] A descrição do HTTP 503 de `forgotPassword` informa que nenhum código de redefinição é enviado.
- [x] Os exemplos de HTTP 503 são consistentes com o envelope de erro e não contêm dado pessoal.
- [x] O contrato é válido segundo a especificação OpenAPI.

## Pendências

> **Registro — escopo ampliado.** Por decisão de Eduardo Kipper em 2026-11-09, esta Task também declara HTTP 503 com `SERVICE_UNAVAILABLE` em `getCurrentUser` (`GET /auth/me`), conforme a revisão de 2026-10-19 do ADR-025, posterior à aprovação da Task.
