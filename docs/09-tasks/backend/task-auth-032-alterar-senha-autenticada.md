---
tipo: task
status: aprovado
identificador: TASK-AUTH-032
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
---

# TASK-AUTH-032 — Implementar a alteração de senha autenticada

## Objetivo

Implementar a operação `changePassword`, `POST /auth/password/change`, que permite ao usuário autenticado alterar a própria senha informando a senha atual.

## Contexto

Módulo de Autenticação e Acessos. `RF-AUTH-24` prevê a alteração de senha pelo usuário autenticado, e o [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) registra a operação `changePassword`.

A versão aprovada da [TASK-AUTH-016](task-auth-016-refresh-token-por-dispositivo.md) exigia a revogação de todos os refresh tokens após a alteração de senha. Durante a execução, em 2026-09-30, Eduardo Kipper decidiu levar a rota e esse efeito para esta task.

A [TASK-AUTH-039 — Concluir a troca de senha no primeiro acesso](task-auth-039-concluir-a-troca-de-senha-no-primeiro-acesso.md) criou a rota `changePassword` para a sessão restrita do primeiro acesso ([SURA-Team/SURA#86](https://github.com/SURA-Team/SURA/pull/86)). Ela já entrega o corpo `ChangePasswordRequest`, a validação da política do ADR-006 (`validate_new_password`, no `password_service.py`), o limite de requisições, a auditoria e as respostas 401, 400 e 503. Numa sessão que não é restrita, porém, a rota responde HTTP 403 com `FORBIDDEN` até esta Task. Esta Task troca esse 403 pela alteração de senha comum.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/auth-api`
- **Branch base:** `backend/task-auth-039-concluir-a-troca-de-senha-no-primeiro-acesso`, em pull request empilhado no SURA#86; depois do merge dele, `dev`
- **Branch de trabalho:** `feature/task-auth-032-alterar-senha-autenticada`
- **Responsável:** João Emanuel Danielski

## Escopo

- Na rota `changePassword` criada pela TASK-AUTH-039, substituir a resposta HTTP 403 da sessão que não é restrita pela alteração de senha;
- confirmar a senha atual, que é a senha definitiva do usuário, antes de alterar;
- validar a nova senha pela política do ADR-006, reaproveitando o validador da TASK-AUTH-039;
- gravar o novo hash da senha;
- na mesma confirmação, revogar as demais sessões do usuário e os refresh tokens delas, mantendo a sessão atual ativa;
- registrar evento de auditoria da alteração, conforme `RN-AUTH-22`.

## Fora do escopo

- A troca de senha no primeiro acesso, numa sessão restrita, entregue pela TASK-AUTH-039;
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

Depende de: TASK-AUTH-039, que cria a rota ([SURA-Team/SURA#86](https://github.com/SURA-Team/SURA/pull/86)).

## Requisitos técnicos

- A rota exige access token válido; sem ele, responde HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`;
- senha atual incorreta também responde HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`, conforme o contrato;
- `currentPassword` e `newPassword` acima de 72 bytes em UTF-8 são rejeitados com HTTP 400 e `VALIDATION_ERROR`, sem truncagem;
- a senha atual não reaplica as regras de composição; a nova senha exige no mínimo 8 caracteres e as quatro classes do ADR-006;
- a gravação do novo hash e a revogação das demais sessões e dos refresh tokens delas ocorrem numa só transação: ou tudo é confirmado, ou nada muda; a falha responde HTTP 503 com `SERVICE_UNAVAILABLE`, como na TASK-AUTH-039;
- o limite de requisições é o mesmo da TASK-AUTH-039: 5 a cada 300 segundos, por IP e por usuário (`PASSWORD_CHANGE_RATE_LIMIT_*`);
- a resposta de sucesso é HTTP 200 com `MessageEnvelope`;
- nenhuma das senhas aparece em log ou em evento de auditoria;
- a revogação reutiliza os casos de uso de revogação por usuário e por sessão criados na TASK-AUTH-016;
- o comportamento da sessão restrita, entregue pela TASK-AUTH-039, não muda.

## Critérios de aceite

- [ ] Uma alteração com access token válido e senha atual correta retorna HTTP 200 com `MessageEnvelope`, e o login seguinte só aceita a nova senha.
- [ ] Uma alteração sem access token retorna HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`.
- [ ] Uma alteração com senha atual incorreta retorna HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED` e mantém a senha anterior.
- [ ] Uma nova senha sem alguma das quatro classes do ADR-006 retorna HTTP 400 com `VALIDATION_ERROR` e mantém a senha anterior.
- [ ] Uma senha acima de 72 bytes em UTF-8 retorna HTTP 400 com `VALIDATION_ERROR`, sem truncagem.
- [ ] Cada alteração bem-sucedida gera um evento de auditoria, sem nenhuma das senhas.
- [ ] Após a alteração, a sessão atual continua ativa, e a renovação de outra sessão do mesmo usuário retorna HTTP 401.
- [ ] Uma falha simulada durante a confirmação mantém a senha anterior e as demais sessões ativas, e a rota retorna HTTP 503.
- [ ] A sexta alteração em 300 segundos retorna HTTP 429.
- [ ] Os testes da TASK-AUTH-039 continuam passando, inclusive a troca numa sessão restrita.

## Decisões

Decisões de João Emanuel Danielski, responsável por esta Task, em 2026-10-21:

- depois da alteração, as demais sessões do usuário e os refresh tokens delas são revogados, e a sessão atual continua ativa, como na TASK-AUTH-039;
- o limite de requisições é o mesmo da TASK-AUTH-039: 5 a cada 300 segundos, por IP e por usuário.

## Pendências

> **PENDENTE:** registrar a decisão sobre as sessões em `RN-AUTH-10`, cuja pendência pergunta se a regra da redefinição vale para a alteração autenticada, e no contrato (`changePassword`), retirando de lá o 403 da sessão comum. Fica para o pull request irmão desta Task.
