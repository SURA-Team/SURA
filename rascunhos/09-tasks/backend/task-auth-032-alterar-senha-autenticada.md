---
tipo: task
status: rascunho
identificador: TASK-AUTH-032
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-01
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-01
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-032 — Implementar a alteração de senha autenticada

## Objetivo

Implementar a operação `changePassword`, `POST /auth/password/change`, que permite ao usuário autenticado alterar a própria senha informando a senha atual.

## Contexto

Módulo de Autenticação e Acessos. `RF-AUTH-24` prevê a alteração de senha pelo usuário autenticado, e o [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) registra a operação com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`. O backend ainda não tem essa rota.

A versão aprovada da [TASK-AUTH-016](task-auth-016-refresh-token-por-dispositivo.md) exigia a revogação de todos os refresh tokens após a alteração de senha. Durante a execução, em 2026-09-30, Eduardo Kipper decidiu levar a rota e esse efeito para esta task. O efeito da alteração sobre as sessões, porém, continua pendente no contrato, em `RF-AUTH-24` e em `RN-AUTH-10`; ver [Pendências](#pendências).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/auth-api`
- **Branch base:** `dev`
- **Branch de trabalho:** `feature/task-auth-032-alterar-senha-autenticada`

## Escopo

- Expor `POST /auth/password/change`, protegida por access token válido;
- receber `currentPassword` e `newPassword`, conforme `ChangePasswordRequest`;
- confirmar a senha atual antes de alterar;
- validar a nova senha pela política do ADR-006;
- gravar o novo hash da senha;
- registrar evento de auditoria da alteração, conforme `RN-AUTH-22`;
- aplicar às sessões e aos refresh tokens do usuário o efeito que for decidido na pendência desta task.

## Fora do escopo

- Redefinição de senha por código, tratada na [TASK-AUTH-027](task-auth-027-recuperacao-de-senha-em-tres-etapas.md);
- implementação da política de composição e do custo do `bcrypt`, tratada na [TASK-AUTH-017](task-auth-017-bcrypt-custo-12-e-politica-de-senha.md);
- tratamento global do HTTP 400 com `VALIDATION_ERROR`, tratado na [TASK-AUTH-025](task-auth-025-validacao-estrita-http-400.md), da qual esta task depende;
- prefixo `/api/v1`, tratado na [TASK-AUTH-023](task-auth-023-migrar-para-camelcase-e-api-v1.md);
- telas do aplicativo.

## Regras e referências

- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), `RF-AUTH-24` e `RF-AUTH-16`;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-10` e `RN-AUTH-22`;
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `changePassword` e schema `ChangePasswordRequest`;
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), quanto ao limite de 72 bytes e às quatro classes de caracteres;
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), quanto à revogação;
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md), seção 6.5.

## Requisitos técnicos

- A rota exige access token válido; sem ele, responde HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`;
- senha atual incorreta também responde HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`, conforme o contrato;
- `currentPassword` e `newPassword` acima de 72 bytes em UTF-8 são rejeitados com HTTP 400 e `VALIDATION_ERROR`, sem truncagem;
- a senha atual não reaplica as regras de composição; a nova senha exige no mínimo 8 caracteres e as quatro classes do ADR-006;
- a resposta de sucesso é HTTP 200 com `MessageEnvelope`;
- nenhuma das senhas aparece em log ou em evento de auditoria;
- a revogação reutiliza os casos de uso de revogação por usuário e por sessão criados na TASK-AUTH-016.

## Critérios de aceite

- [ ] Uma alteração com access token válido e senha atual correta retorna HTTP 200 com `MessageEnvelope`, e o login seguinte só aceita a nova senha.
- [ ] Uma alteração sem access token retorna HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`.
- [ ] Uma alteração com senha atual incorreta retorna HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED` e mantém a senha anterior.
- [ ] Uma nova senha sem alguma das quatro classes do ADR-006 retorna HTTP 400 com `VALIDATION_ERROR` e mantém a senha anterior.
- [ ] Uma senha acima de 72 bytes em UTF-8 retorna HTTP 400 com `VALIDATION_ERROR`, sem truncagem.
- [ ] Cada alteração bem-sucedida gera um evento de auditoria, sem nenhuma das senhas.
- [ ] Após a alteração, as sessões e os refresh tokens do usuário ficam no estado definido na pendência desta task.

## Pendências

> **PENDENTE:** definir o efeito da alteração sobre as sessões e os refresh tokens do usuário: revogar todos, inclusive a sessão atual, como na redefinição; revogar todos menos a sessão atual; ou não revogar. A versão aprovada da TASK-AUTH-016 exigia revogar todos os refresh tokens, mas `RF-AUTH-24`, `RN-AUTH-10`, o HLD do módulo e o contrato registram a questão como pendente. A decisão deve ser registrada em `RN-AUTH-10` e no contrato antes da execução.

> **PENDENTE:** definir os limites de requisição da rota. O contrato prevê HTTP 429 e 503, mas não informa os valores.
