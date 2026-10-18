---
tipo: task
status: rascunho
identificador: TASK-AUTH-036
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-18
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-18
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-036 — Devolver `passwordChangeRequired` no login e na renovação

## Objetivo

Fazer a Auth API devolver o campo obrigatório `passwordChangeRequired` nas respostas de sucesso do login (`login`, `POST /api/v1/auth/login`) e da renovação (`refreshSession`, `POST /api/v1/auth/refresh`), como exigem o [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) e o [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md).

## Contexto

Módulo de Autenticação e Acessos. O ADR-026 (status: Aceito) define que o login com a senha temporária do convite abre uma **sessão restrita** e que "a resposta de login e a de renovação trazem o campo `passwordChangeRequired`, verdadeiro enquanto a troca não for concluída". O contrato declara o campo como obrigatório no schema `SessionTokens`, usado pelas duas respostas: `true` quando a sessão foi aberta com a senha temporária e a troca ainda não foi concluída (`RN-AUTH-38`), e `false` em todos os demais casos. A descrição de `refreshSession` acrescenta que a renovação de uma sessão aberta com a senha temporária mantém a restrição e devolve `true` até a troca.

A [TASK-AUTH-023](task-auth-023-migrar-para-camelcase-e-api-v1.md) migrou a Auth API para `camelCase` e `/api/v1` (SURA-Team/SURA#65, com merge na `dev` em 2026-10-18). O teste de contrato criado por ela, `services/auth-api/tests/contract/test_api_v1_camel_case_contract.py`, confirma que nenhuma chave implementada está fora do contrato, mas registra em `LACUNAS_FORA_DO_ESCOPO` três campos obrigatórios ainda não devolvidos. `data.user.roles` no login e `data.user.email` em `/auth/me` ficam com a [TASK-AUTH-026](task-auth-026-unificar-usuario-autenticado-e-papeis.md). `data.passwordChangeRequired`, no login e no refresh, não tinha Task: esta Task fecha essa lacuna, que mantém aberto o critério 7 da TASK-AUTH-023.

Hoje não existe no acervo Task que implemente a emissão da senha temporária (`RF-AUTH-27`), a restrição das demais rotas (`AUTH_PASSWORD_CHANGE_REQUIRED`) nem a recusa da senha temporária vencida (`AUTH_TEMPORARY_PASSWORD_EXPIRED`). Por isso, até que essas entregas existam, nenhuma credencial do serviço é temporária, e o valor devolvido é sempre `false`. O alcance desta Task diante dessas lacunas está em [Pendências](#pendências).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/auth-api`
- **Branch base:** `dev`
- **Branch de trabalho:** `backend/task-auth-036-devolver-password-change-required-no-login-e-no-refresh`

## Escopo

- Registrar na sessão se ela foi aberta com a senha temporária e se a troca de senha ainda não foi concluída, de modo que a restrição possa ser lida no mesmo ponto em que a requisição protegida já verifica se a sessão está ativa, conforme o ADR-026;
- devolver `passwordChangeRequired` em `data` na resposta HTTP 200 do login, ao lado dos demais campos de `SessionTokens`;
- devolver `passwordChangeRequired` em `data` na resposta HTTP 200 da renovação, com o valor da sessão renovada;
- devolver `false` em todo login e renovação de uma sessão que não foi aberta com a senha temporária;
- remover `data.passwordChangeRequired` de `LACUNAS_FORA_DO_ESCOPO` no teste de contrato, para o login e para o refresh.

## Fora do escopo

- `data.user.roles` no login e `data.user.email` em `/auth/me`, tratados na [TASK-AUTH-026](task-auth-026-unificar-usuario-autenticado-e-papeis.md);
- comandos internos de emissão e de revogação da credencial temporária (`RF-AUTH-27`), salvo decisão diferente na primeira pendência;
- negação das rotas protegidas com HTTP 403 e `AUTH_PASSWORD_CHANGE_REQUIRED` durante a sessão restrita (`RN-AUTH-38`), salvo decisão diferente na segunda pendência;
- recusa da senha temporária vencida com HTTP 401 e `AUTH_TEMPORARY_PASSWORD_EXPIRED` (`RN-AUTH-39`);
- troca de senha pela operação `changePassword` e seus efeitos sobre a senha temporária e as demais sessões, tratados na [TASK-AUTH-032](task-auth-032-alterar-senha-autenticada.md) e no ADR-026;
- leitura do campo pelo aplicativo e abertura da tela de troca de senha.

## Regras e referências

- [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), seção "Troca obrigatória no primeiro acesso";
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operações `login` e `refreshSession` e schema `SessionTokens`;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-38`;
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), `RF-AUTH-26`;
- [FEAT-AUTH-009 — Primeiro acesso com senha temporária](../../03-modulos/autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md);
- [FEAT-AUTH-001 — Login por e-mail e senha](../../03-modulos/autenticacao-e-acessos/features/feat-auth-001-login-por-email-e-senha.md) e [FEAT-AUTH-002 — Renovação do acesso com rotação do refresh token](../../03-modulos/autenticacao-e-acessos/features/feat-auth-002-renovacao-do-acesso.md);
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), quanto à renovação e à criação de nova sessão por um refresh token ainda válido;
- [ADR-010 — camelCase nos contratos públicos](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md);
- [TASK-AUTH-023 — Migrar o auth-api para camelCase e /api/v1](task-auth-023-migrar-para-camelcase-e-api-v1.md), critério 7.

## Requisitos técnicos

- O campo se chama `passwordChangeRequired`, é booleano e fica em `data`, no mesmo nível de `accessToken`, `refreshToken`, `tokenType`, `expiresIn`, `refreshExpiresIn`, `sessionInactivityTimeout` e `sessionAbsoluteTimeout`;
- o campo está presente em toda resposta HTTP 200 do login e da renovação, nunca omitido nem `null`;
- a resposta da renovação continua sem `user`, conforme o contrato;
- a restrição é lida da própria sessão, sem nova consulta ao Serviço de Usuários, conforme o ADR-026;
- nenhuma outra chave é acrescentada às respostas, e o teste de contrato continua falhando para chaves fora do contrato;
- a senha temporária e o seu hash nunca aparecem em resposta, log ou evento de auditoria.

## Critérios de aceite

- [ ] O login bem-sucedido de um usuário cuja credencial não é temporária retorna HTTP 200 com `data.passwordChangeRequired` igual a `false`.
- [ ] A renovação bem-sucedida de uma sessão aberta com uma credencial que não é temporária retorna HTTP 200 com `data.passwordChangeRequired` igual a `false`.
- [ ] Um teste automatizado com uma sessão marcada como aberta com a senha temporária e sem troca concluída confirma que o login e a renovação retornam `data.passwordChangeRequired` igual a `true`.
- [ ] Nenhuma resposta HTTP 200 do login ou da renovação omite `data.passwordChangeRequired` nem o devolve como `null`.
- [ ] `LACUNAS_FORA_DO_ESCOPO` no teste de contrato não lista mais `data.passwordChangeRequired` para o login nem para o refresh, e o teste passa.
- [ ] A resposta da renovação continua sem `user`, e o teste de contrato não aponta chave fora do contrato no login nem na renovação.

## Pendências

> **PENDENTE:** definir quem cria a marcação de credencial temporária que dá origem ao valor `true`. Sem a emissão de `RF-AUTH-27`, que ainda não tem Task, nenhuma credencial é temporária. As alternativas são: (a) esta Task cria apenas a marcação na sessão e o valor, e a Task de `RF-AUTH-27` passa a preenchê-la no login com a senha temporária; ou (b) esta Task também registra na credencial se ela é temporária e a sua validade. O terceiro critério de aceite assume a alternativa (a). Decisão do responsável pelo módulo de Autenticação e Acessos.

> **PENDENTE:** definir se a negação das rotas protegidas com HTTP 403 e `AUTH_PASSWORD_CHANGE_REQUIRED` (`RN-AUTH-38`) entra nesta Task ou em Task própria. Enquanto o valor for sempre `false`, devolver o campo sem a negação não abre acesso indevido. Quando a emissão da senha temporária existir, uma sessão com `passwordChangeRequired: true` sem a negação das rotas contrariaria o ADR-026, e as duas entregas precisam chegar juntas a homologação.

> **PENDENTE:** confirmar se a restrição passa para a nova sessão quando um refresh token ainda válido cria outra sessão depois do encerramento por inatividade ou pelo teto absoluto (ADR-005). A descrição de `refreshSession` no contrato diz que a renovação "de uma sessão aberta com a senha temporária mantém a restrição", mas não trata a sessão nova. O registro deve ficar no contrato e em `RN-AUTH-38`.

> **PENDENTE:** criar as Tasks de backend que ainda faltam para o primeiro acesso do ADR-026: emissão e revogação da credencial temporária (`RF-AUTH-27`, também apontada como sem Task na [TASK-USER-005](task-user-005-implementar-cadastro-de-usuario.md)) e recusa da senha temporária vencida com `AUTH_TEMPORARY_PASSWORD_EXPIRED` (`RN-AUTH-39`).
