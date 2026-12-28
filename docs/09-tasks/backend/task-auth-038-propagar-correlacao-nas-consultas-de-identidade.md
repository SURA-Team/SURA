---
tipo: task
status: aprovado
identificador: TASK-AUTH-038
execucao: concluida
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-12-04
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-AUTH-038 — Propagar o identificador de correlação nas consultas de identidade e de autorização

## Objetivo

Fazer a Auth API repassar o identificador de correlação da requisição, no cabeçalho `X-Correlation-ID`, em todas as consultas que faz ao Serviço de Usuários: `findUserIdentityByEmail`, `getUserIdentity` e `getUserAuthorization`. Isso vale para o login, a renovação, a recuperação e a redefinição de senha e o `GET /auth/me`, como já acontece em `GET /auth/me/permissions`, conforme a [seção 5.4 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços).

## Contexto

Módulo de Autenticação e Acessos. A seção 5.4 do HLD geral do SURA (aprovado) inclui entre os padrões mínimos da comunicação entre serviços o "identificador de correlação propagado entre serviços". A [seção 9](../../02-arquitetura/hld/hld-geral-sura.md#9-observabilidade-e-auditoria) exige o identificador "em requisições e integrações", e o `RNF-AUD-07` pede que os eventos permitam correlacionar a sequência entre serviços e requisições.

Pelo [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), a Auth API consulta a identidade no Serviço de Usuários a cada login, renovação e recuperação de senha. A revisão de 2026-10-19 do ADR acrescentou a consulta em `GET /auth/me`. Pelo [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), a Auth API busca os papéis do token em `getUserAuthorization` no login e na renovação.

O cliente `UsersApiUserDirectory` já aceita `correlation_id` nas três operações. Quando recebe um valor, ele envia o cabeçalho `X-Correlation-ID` (constante `CORRELATION_ID_HEADER` de `sura_common.tracing`) e grava o identificador nos logs de falha (`_log_failure`). Nos fluxos abaixo, porém, o valor não chega a ele. Situação na `dev` do `SURA` após o merge de SURA-Team/SURA#72 e SURA-Team/SURA#76:

| Fluxo | Rota | Consulta ao Serviço de Usuários | Ponto em `application/auth_service.py` |
| --- | --- | --- | --- |
| Login | `POST /auth/login` | `findUserIdentityByEmail` e `getUserAuthorization` | `login` → `UserRepository.get_by_email`; `_roles_resolver.resolve` |
| Renovação | `POST /auth/refresh` | `getUserIdentity` e `getUserAuthorization` | `refresh` → `_current_status_allows_session` (`get_by_id`); `_roles_resolver.resolve` |
| Recuperação de senha | `POST /auth/password/forgot` | `findUserIdentityByEmail` | `request_password_reset` → `get_by_email` |
| Redefinição de senha | `POST /auth/password/reset` | `getUserIdentity` | `confirm_password_reset` → `get_by_id` |
| Usuário autenticado | `GET /auth/me` | `getUserIdentity` | `get_current_user` → `get_by_id` |
| Permissões | `GET /auth/me/permissions` | `getUserAuthorization` | já lê o cabeçalho, aplica `get_or_create_correlation_id` e repassa o valor a `AuthorizationService.resolve` |

Nos cinco primeiros fluxos, as rotas não leem o cabeçalho, o `AuthService` não recebe o identificador e o `DirectoryUserRepository` (`application/directory_user_repository.py`) chama `find_by_email` e `get_by_id` do `UserDirectory` sem `correlation_id`. Como consequência, o Serviço de Usuários recebe as consultas sem o cabeçalho, e os logs de falha da Auth API registram `correlation_id=None`. Assim, não dá para ligar uma falha a uma requisição do cliente, por exemplo um HTTP 503 no login por indisponibilidade do Serviço de Usuários.

A lacuna existe desde a [TASK-AUTH-030](../../09-tasks/backend/task-auth-030-separar-credencial-e-consultar-servico-de-usuarios.md). Ela foi apontada na revisão do SURA-Team/SURA#72 e de novo na do SURA-Team/SURA#76 ([comentário 4327137305](https://github.com/SURA-Team/SURA/pull/76#issuecomment-4327137305)), que acrescentou o `GET /auth/me`. Nos dois casos, o tratamento ficou para uma Task separada, fora daqueles pull requests.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/auth-api`
- **Branch base:** `dev`
- **Branch de trabalho:** `backend/task-auth-038-propagar-correlacao-nas-consultas-de-identidade`

## Escopo

- Obter o identificador de correlação nas rotas `POST /auth/login`, `POST /auth/refresh`, `POST /auth/password/forgot`, `POST /auth/password/reset` e `GET /auth/me`, da mesma forma que em `GET /auth/me/permissions`;
- fazer o identificador chegar ao `UserDirectory`, nas chamadas `find_by_email` e `get_by_id`, e ao `AuthorizationService.resolve`, que já o leva a `getUserAuthorization` e ao log de falha de gravação no cache;
- cobrir os cinco fluxos com testes que confirmem que o identificador chega ao Serviço de Usuários.

## Fora do escopo

- Propagação do identificador nas demais chamadas entre serviços do SURA;
- devolução do identificador ao cliente na resposta HTTP da Auth API;
- inclusão do identificador nos eventos de auditoria da Auth API, tratados na [TASK-AUTH-034](../../09-tasks/backend/task-auth-034-gravar-auditoria-em-log-estruturado.md) e na [FEAT-AUTH-008](../../03-modulos/autenticacao-e-acessos/features/feat-auth-008-auditoria-dos-eventos-de-autenticacao.md);
- alteração do comportamento do cliente `UsersApiUserDirectory` (timeout, retentativa, circuit breaker e envio do cabeçalho);
- alteração das respostas, dos códigos de erro e das regras dos cinco fluxos.

## Regras e referências

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md): seção 5.4 (identificador de correlação propagado entre serviços), seção 5.2 (propagação pelo gateway de API) e seção 9 (identificador em requisições e integrações);
- [Requisitos não funcionais de Autenticação e Acessos](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md), `RNF-AUD-07`;
- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), inclusive a revisão de 2026-10-19 (`GET /auth/me`);
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) (`getUserAuthorization`);
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operações `findUserIdentityByEmail` (`GET /users/identity`), `getUserIdentity` (`GET /users/{id}/identity`) e `getUserAuthorization` (`GET /users/{id}/authorization`);
- [TASK-AUTH-030 — Separar a credencial e consultar o Serviço de Usuários](../../09-tasks/backend/task-auth-030-separar-credencial-e-consultar-servico-de-usuarios.md);
- [TASK-AUTH-018 — Resolver permissões no Serviço de Usuários com cache e fail closed](../../09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md);
- [TASK-AUTH-026 — Unificar o usuário autenticado e os papéis](../../09-tasks/backend/task-auth-026-unificar-usuario-autenticado-e-papeis.md), que introduziu a consulta em `GET /auth/me`;
- [TASK-INFRA-015 — Ponto de entrada único no ambiente de desenvolvimento local](../../09-tasks/infraestrutura/task-infra-015-ponto-de-entrada-unico-no-ambiente-local.md), que leva o identificador enviado pelo cliente até o serviço de destino.

## Dependências

Nenhuma em aberto: SURA-Team/SURA#72 (TASK-AUTH-018) e SURA-Team/SURA#76 (TASK-AUTH-026) já estão na `dev`.

## Requisitos técnicos

- Nas cinco rotas, o identificador é obtido da mesma forma que em `GET /auth/me/permissions`: cabeçalho `CORRELATION_ID_HEADER` tratado por `get_or_create_correlation_id`;
- o mesmo valor é usado em todas as consultas ao Serviço de Usuários feitas durante uma requisição, inclusive quando a renovação consulta a identidade e a autorização;
- o identificador não é usado para nenhuma decisão de autenticação ou de autorização e não altera chave de cache nem limite de requisições;
- as consultas de identidade continuam sem cache, conforme o ADR-025.


## Critérios de aceite

- [x] Um login com o cabeçalho `X-Correlation-ID` faz `findUserIdentityByEmail` e `getUserAuthorization` chegarem ao Serviço de Usuários com o mesmo valor no cabeçalho.
- [x] Uma renovação com o cabeçalho `X-Correlation-ID` faz `getUserIdentity` e `getUserAuthorization` chegarem ao Serviço de Usuários com o mesmo valor no cabeçalho.
- [x] Uma solicitação de recuperação de senha (`POST /auth/password/forgot`) com o cabeçalho faz `findUserIdentityByEmail` chegar ao Serviço de Usuários com o mesmo valor.
- [x] Uma redefinição de senha (`POST /auth/password/reset`) com o cabeçalho faz `getUserIdentity` chegar ao Serviço de Usuários com o mesmo valor.
- [x] Um `GET /auth/me` com o cabeçalho faz `getUserIdentity` chegar ao Serviço de Usuários com o mesmo valor.
- [x] Nos cinco fluxos, uma requisição sem o cabeçalho faz as consultas chegarem ao Serviço de Usuários com um identificador gerado, e todas as consultas da mesma requisição usam esse mesmo valor.
- [x] Quando o Serviço de Usuários não responde durante o login ou o `GET /auth/me`, o log de falha da Auth API registra o mesmo identificador enviado ao Serviço de Usuários, e não `None`.
- [x] `GET /auth/me/permissions` continua repassando o identificador como antes.
- [x] As respostas, os códigos HTTP e os códigos de erro dos cinco fluxos continuam os mesmos, e a suíte de testes existente da Auth API passa.

## Pendências

> **PENDENTE:** registrar em fonte aprovada o nome do cabeçalho de correlação (`X-Correlation-ID`, hoje definido apenas no código, em `sura_common.tracing`) e a regra de geração quando o cliente não o envia. Nenhum contrato OpenAPI de `docs/04-contratos/` declara o cabeçalho, e a seção 5.4 do HLD geral não define o nome. O lugar adequado é o contrato OpenAPI de cada serviço ou um ADR transversal de observabilidade. Decisão do responsável pela arquitetura.

> **PENDENTE:** definir se o Serviço de Usuários deve registrar o identificador recebido nos próprios logs dessas três operações. As TASK-USER-003, TASK-USER-004 e TASK-ORG-007 exigem isso para as suas operações, mas o acervo não traz exigência equivalente para `findUserIdentityByEmail`, `getUserIdentity` e `getUserAuthorization`. Sem essa definição, esta Task garante apenas que o valor chega ao Serviço de Usuários.

Resolvidas em 2026-10-22:

- **Como o identificador chega da rota ao `UserDirectory` e ao `AuthorizationService`:** por parâmetro explícito, e não por um contexto por requisição com `contextvars`. As cinco rotas passam o valor ao `AuthService` (`login`, `refresh`, `request_password_reset`, `confirm_password_reset` e `get_current_user`), que o repassa ao `UserRepository` (`get_by_email` e `get_by_id`) e ao `AuthorizationService.resolve`, sempre com padrão `None`. É o padrão que já existia em `GET /auth/me/permissions` e no `PasswordChangeService`, e não pede ADR. Decisão de João Emanuel Danielski, responsável por esta Task.
- **Inclusão nas Tasks do SURA:** a Task já consta no índice das [Tasks do SURA](../../09-tasks/README.md) desde a promoção de 2026-10-21.
