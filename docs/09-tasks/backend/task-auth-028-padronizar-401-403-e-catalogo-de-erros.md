---
tipo: task
status: aprovado
identificador: TASK-AUTH-028
execucao: concluida
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-23
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-AUTH-028 — Padronizar 401, 403 e o catálogo de códigos de erro

## Objetivo

Aplicar a distinção entre HTTP 401 e HTTP 403 definida pelo ADR-019, expor a permissão exigida no 403 e alinhar os códigos de erro emitidos ao catálogo vigente.

## Contexto

Módulo de Autenticação e Acessos, com efeito sobre todo serviço do SURA. O [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) fixa que 401 significa problema de credencial e 403 significa falta de permissão.

A distinção não é estética: é o que permite ao aplicativo decidir entre acionar a renovação do [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) e mostrar uma mensagem de acesso negado. Também é o que dá à auditoria dois eventos distintos, como `RN-AUTH-29` exige.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviços `services/auth-api`, `services/users-api` e `services/org-api`
- **Branch base:** `dev`
- **Branch de trabalho:** `backend/task-auth-028-padronizar-401-403-e-catalogo-de-erros`

## Escopo

- HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED` para ausência, invalidez ou expiração de credencial e para sessão encerrada;
- HTTP 403 com `FORBIDDEN` e `details.requiredPermission` para falta de permissão;
- conferir os códigos emitidos contra o catálogo do ADR-019;
- remover `AUTH_CONFIRM_ACTIVITY_FAILED`, descontinuado pelo ADR-005;
- garantir que a autorização é sempre decidida no servidor.

## Fora do escopo

- Resolução das permissões e cache, tratados na [TASK-AUTH-018](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md);
- falhas de validação, tratadas na [TASK-AUTH-025](task-auth-025-validacao-estrita-http-400.md);
- espelhamento do catálogo nas convenções de contrato, tratado na [TASK-DOC-021](../documentacao/task-doc-021-registrar-adr-013-014-e-019-no-acervo.md).

## Regras e referências

- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-13` e `RN-AUTH-29`;
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md).

## Requisitos técnicos

- `details.requiredPermission` é sempre preenchido no 403, sem variar por ambiente;
- a lista devolvida por `GET /auth/me/permissions` nunca decide acesso: a verificação ocorre no servidor a cada operação;
- um código novo só é introduzido quando o cliente precisa tratá-lo de forma distinta de um existente;
- os códigos por operação de autenticação — `AUTH_LOGIN_FAILED`, `AUTH_REFRESH_FAILED`, `AUTH_LOGOUT_FAILED` — são mantidos: descrevem falhas de domínio, não proibições.

## Critérios de aceite

- [x] Uma requisição sem cabeçalho de autorização retorna HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`.
- [x] Uma requisição com token expirado retorna HTTP 401, e não HTTP 403.
- [x] Uma requisição sobre sessão encerrada retorna HTTP 401.
- [x] Uma requisição com token válido e sem a permissão exigida retorna HTTP 403 com `FORBIDDEN`.
- [x] O corpo do 403 traz `details.requiredPermission` com a permissão exigida, em produção e fora dela.
- [x] Um cliente que apresente permissão apenas na resposta de `/auth/me/permissions`, sem tê-la de fato, continua recebendo 403.
- [x] Nenhuma resposta do serviço emite `AUTH_CONFIRM_ACTIVITY_FAILED`.
- [x] Todo código emitido pelo serviço consta do catálogo do ADR-019, verificado sobre a lista de respostas de erro.
- [x] Os eventos de auditoria de 401 e de 403 são distinguíveis, atendendo `RN-AUTH-29`.

## Pendências

> **PENDENTE:** aplicar a Task ao Serviço de Arquivos (`services/files-api`), deixado fora desta execução por decisão de 2026-10-23 (abaixo). No diagnóstico de 2026-10-22, ele já respondia 401 `AUTH_ACCESS_TOKEN_FAILED` e 403 `FORBIDDEN` com `details.requiredPermission` e só emitia códigos do catálogo, mas não auditava o 401 nem o 403 e tratava qualquer 403 da Auth API como `AUTH_PASSWORD_CHANGE_REQUIRED`. Os critérios marcados acima valem para a Auth API, o Serviço de Usuários e Estrutura Organizacional.

> **PENDENTE:** dar o envelope de erro do [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) às respostas que saem do padrão do FastAPI, sem `error.code`: o 404 das operações internas fora dos ambientes `local` e `test`, o 404 e o 405 de rota ou método inexistente e o 500 de exceção não tratada. Deixado fora por decisão de 2026-10-23, porque mudaria respostas que a Task não pede.

> **PENDENTE:** fazer Estrutura Organizacional e o Serviço de Arquivos lerem o `error.code` do 403 da Auth API, como o Serviço de Usuários já faz. Hoje os dois tratam qualquer 403 dela como `AUTH_PASSWORD_CHANGE_REQUIRED`. Isso não muda nenhuma resposta enquanto a Auth API só responder 403 para a sessão restrita do [ADR-026](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md).

> **PENDENTE:** espelhar no catálogo do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e nas [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) os códigos que os contratos declaram e que os serviços já emitem, como `USER_INVALID_STATE`, `ROLE_IS_PROTECTED`, `TRANSFER_SAME_DESTINATION`, `PROPERTY_NOT_INACTIVE` e `SECTOR_ALREADY_ACTIVE`. Os testes de catálogo desta Task usam o ADR-019, o ADR-026 e os contratos de cada serviço. O espelhamento está fora do escopo, na [TASK-DOC-021](../documentacao/task-doc-021-registrar-adr-013-014-e-019-no-acervo.md).

> **PENDENTE:** registrar no acervo os eventos `AccessTokenValidationFailed` e `AccessForbidden` do Serviço de Usuários e de Estrutura Organizacional, na categoria `security` do [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md). Hoje a [FEAT-AUTH-008](../../03-modulos/autenticacao-e-acessos/features/feat-auth-008-auditoria-dos-eventos-de-autenticacao.md) lista só os eventos da Auth API, e o `RN-AUTH-29` mantém a pendência de atualizar as regras e o contrato.

Resolvidas em 2026-10-23, por decisão de João Emanuel Danielski, responsável por esta Task:

- **Serviços:** a Auth API, o Serviço de Usuários e Estrutura Organizacional. O Serviço de Arquivos virou pendência. Na Auth API, nenhuma rota exige permissão, e o único 403 é o da sessão restrita, exceção do ADR-026, sem `requiredPermission`. Por isso, os critérios 4, 5 e 6 se aplicam ao Serviço de Usuários e a Estrutura Organizacional.
- **Critérios que o código já cumpria:** ganharam só testes de contrato, sem mudança de código.
- **Catálogo do critério 8:** o do ADR-019, com os códigos do primeiro acesso do ADR-026 e os declarados nos contratos de cada serviço. Cada serviço tem um teste que percorre todos os códigos que emite e os confere contra essa lista. O `AUTH_PASSWORD_RESET_FAILED`, que estava fora de todos os documentos no diagnóstico, deixou de existir com a [TASK-AUTH-027](task-auth-027-recuperacao-de-senha-em-tres-etapas.md).
- **401 de Estrutura Organizacional no Serviço de Usuários:** passa a 401 `AUTH_ACCESS_TOKEN_FAILED`, e não 403 `FORBIDDEN`. O 403 continua 403. O caso aparece quando o token expira entre a consulta à Auth API e a consulta a Estrutura.
- **Auditoria do critério 9:** cada serviço grava o próprio acesso negado, com nomes diferentes para o 401 e o 403. Na Auth API, `accessTokenValidationFailed`, nome que já existia no código. No Serviço de Usuários e em Estrutura Organizacional, `AccessTokenValidationFailed` e `AccessForbidden`, na grafia das demais ações de cada serviço e na categoria `security`. Nenhum evento traz o token.
- **Sessão restrita:** o 403 `AUTH_PASSWORD_CHANGE_REQUIRED` não gera evento de acesso negado, porque não é falta de permissão (ADR-026).
- **Entrega:** um pull request, com um commit por assunto.

---

**Área:** [Backend](../../00-governanca/areas/area-backend.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
