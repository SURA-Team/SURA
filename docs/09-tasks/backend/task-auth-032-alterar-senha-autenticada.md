---
tipo: task
status: aprovado
identificador: TASK-AUTH-032
execucao: concluida
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-21
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-21
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-AUTH-032 — Implementar a alteração de senha autenticada

## Objetivo

Completar a operação `changePassword`, `POST /auth/password/change`, que permite ao usuário autenticado alterar a própria senha informando a senha atual, com o efeito da alteração numa sessão comum sobre as demais sessões do usuário.

## Contexto

Módulo de Autenticação e Acessos. `RF-AUTH-24` prevê a alteração de senha pelo usuário autenticado, e o [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) registra a operação `changePassword`.

A versão aprovada da [TASK-AUTH-016](task-auth-016-refresh-token-por-dispositivo.md) exigia a revogação de todos os refresh tokens após a alteração de senha. Durante a execução, em 2026-09-30, Eduardo Kipper decidiu levar a rota e esse efeito para esta task.

A [TASK-AUTH-039 — Concluir a troca de senha no primeiro acesso](task-auth-039-concluir-a-troca-de-senha-no-primeiro-acesso.md) criou a rota `changePassword` para a sessão restrita do primeiro acesso ([SURA-Team/SURA#86](https://github.com/SURA-Team/SURA/pull/86)). Ela já entrega o corpo `ChangePasswordRequest`, a validação da política do ADR-006 (`validate_new_password`, no `password_service.py`), o limite de requisições, a auditoria e as respostas 401, 400 e 503. Por decisão de Eduardo Kipper de 2026-10-21, na revisão do docs-sura#140, a TASK-AUTH-039 também aceita a troca numa sessão comum, com a senha definitiva como senha atual, e grava a nova senha sem mexer nas demais sessões. Esta Task passa a cobrir só o efeito dessa troca sobre as demais sessões e refresh tokens do usuário (`RN-AUTH-10`).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/auth-api`
- **Branch base:** `backend/task-auth-039-concluir-a-troca-de-senha-no-primeiro-acesso`, em pull request empilhado no SURA#86; depois do merge dele, `dev`
- **Branch de trabalho:** `feature/task-auth-032-alterar-senha-autenticada`
- **Responsável:** João Emanuel Danielski

## Escopo

- Na troca numa sessão comum, entregue pela TASK-AUTH-039, revogar as demais sessões do usuário e os refresh tokens delas, inclusive os de sessões vencidas que ainda poderiam ser renovadas, na mesma confirmação em que o novo hash é gravado;
- manter a sessão atual ativa;
- registrar no evento de auditoria da alteração quantas sessões e refresh tokens foram revogados, conforme `RN-AUTH-22`.

## Fora do escopo

- A troca de senha no primeiro acesso e a troca numa sessão comum, com a conferência da senha atual, a validação, a gravação do hash, o limite e a auditoria, entregues pela TASK-AUTH-039;
- redefinição de senha por código, tratada na [TASK-AUTH-027](task-auth-027-recuperacao-de-senha-em-tres-etapas.md);
- a aplicação da política de composição ao `resetPassword` e o custo do `bcrypt`, tratados na [TASK-AUTH-017](task-auth-017-bcrypt-custo-12-e-politica-de-senha.md);
- tratamento global do HTTP 400 com `VALIDATION_ERROR`, tratado na [TASK-AUTH-025](task-auth-025-validacao-estrita-http-400.md), da qual esta task depende;
- prefixo `/api/v1`, tratado na [TASK-AUTH-023](task-auth-023-migrar-para-camelcase-e-api-v1.md);
- telas do aplicativo.

## Regras e referências

- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), `RF-AUTH-24` e `RF-AUTH-16`;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-10` e `RN-AUTH-22`;
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `changePassword` e schema `ChangePasswordRequest`;
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), quanto ao limite de 72 bytes e às quatro classes de caracteres;
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), quanto à revogação;
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md), seção 6.5;
- [TASK-AUTH-039 — Concluir a troca de senha no primeiro acesso](task-auth-039-concluir-a-troca-de-senha-no-primeiro-acesso.md).

## Dependências

Depende de: TASK-AUTH-039, que cria a rota e a troca na sessão comum ([SURA-Team/SURA#86](https://github.com/SURA-Team/SURA/pull/86)).

## Requisitos técnicos

- a gravação do novo hash e a revogação das demais sessões e dos refresh tokens delas ocorrem numa só transação: ou tudo é confirmado, ou nada muda; a falha responde HTTP 503 com `SERVICE_UNAVAILABLE`, como na TASK-AUTH-039;
- a revogação usa a mesma unidade transacional da TASK-AUTH-039, com as mesmas travas, e não os casos de uso de revogação por usuário da TASK-AUTH-016: eles derrubam também a sessão atual e rodam fora da transação do hash;
- nenhuma das senhas aparece em log ou em evento de auditoria;
- o comportamento da sessão restrita, entregue pela TASK-AUTH-039, não muda.

## Critérios de aceite

- [x] Após a alteração numa sessão comum, a sessão atual continua ativa, e a renovação de outra sessão do mesmo usuário retorna HTTP 401.
- [x] Uma falha simulada durante a revogação mantém a senha anterior e as demais sessões ativas, e a rota retorna HTTP 503.
- [x] O evento de auditoria da alteração informa quantas sessões e refresh tokens foram revogados, sem nenhuma das senhas.
- [x] Os testes da TASK-AUTH-039 continuam passando, inclusive a troca numa sessão restrita e a troca numa sessão comum.

## Decisões

Decisões de João Emanuel Danielski, responsável por esta Task, em 2026-10-21:

- depois da alteração, as demais sessões do usuário e os refresh tokens delas são revogados, e a sessão atual continua ativa, como na TASK-AUTH-039;
- o limite de requisições é o mesmo da TASK-AUTH-039: 5 a cada 300 segundos, por IP e por usuário;
- a revogação usa a unidade transacional da TASK-AUTH-039, e não a revogação por usuário da TASK-AUTH-016, para manter a sessão atual e ficar na mesma transação do hash.

## Pendências

Nenhuma. A decisão sobre as demais sessões está em `RN-AUTH-10`, nas [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), e no [Contrato OpenAPI — Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), na operação `changePassword`, registrados junto com a entrega ([SURA-Team/SURA#88](https://github.com/SURA-Team/SURA/pull/88)).
