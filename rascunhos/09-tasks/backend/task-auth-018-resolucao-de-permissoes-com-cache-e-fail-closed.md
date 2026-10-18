---
tipo: task
status: rascunho
identificador: TASK-AUTH-018
modulo:
  - autenticacao-e-acessos
  - usuarios
area: backend
execucao: concluida
atualizado_em: 2026-10-18
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-18
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
  - modulo/usuarios
  - execucao/concluida
---

# TASK-AUTH-018 — Resolver permissões no Serviço de Usuários com cache e fail closed

## Objetivo

Fazer a Auth API deixar de ser proprietária de papéis e permissões, passando a consultá-los no Serviço de Usuários, com cache em Redis, invalidação a pedido do Serviço de Usuários e recusa da operação quando a fonte estiver indisponível.

## Contexto

Módulos de Autenticação e Acessos e de Usuários. A revisão de 2026-10-02 do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) torna o Serviço de Usuários, por meio do braço de Perfis e Permissões, proprietário do perfil, do vínculo entre perfil e permissão e do vínculo entre usuário e perfil, e mantém a Auth API como o ponto único onde os serviços de domínio consultam autorização. A versão anterior desta Task consultava Estrutura Organizacional, que deixou de ser proprietária desses dados.

Esta é a task de maior alcance do conjunto: ela coloca o Serviço de Usuários no caminho de toda operação autorizada do SURA, além do caminho do login, onde o [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) já o colocou.

A [TASK-DOC-031](../documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), concluída, registrou nos contratos as duas operações de que esta Task depende:

- `getUserAuthorization` (`GET /users/{id}/authorization`), no [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), que devolve `roles` e as permissões de um usuário;
- `invalidateAuthorizationCache` (`POST /auth/authorization-cache/invalidations`), no [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), pela qual o Serviço de Usuários pede à Auth API a remoção do cache dos usuários afetados por uma mudança.

## Escopo

- Consultar `getUserAuthorization` no login, na renovação e na resolução de permissões;
- compor `roles` do access token a partir dessa consulta, no login e na renovação;
- manter o resultado em cache no Redis até a invalidação pedida pelo Serviço de Usuários;
- implementar `POST /auth/authorization-cache/invalidations`, que remove do cache os usuários de `userIds` ou todos os usuários quando `all` é `true`;
- expor `GET /auth/me/permissions` devolvendo objetos com `code` e `scope` opcional;
- recusar a operação com HTTP 503 e `SERVICE_UNAVAILABLE` quando a permissão não puder ser resolvida;
- aplicar timeout, retentativa apenas em operação idempotente e circuit breaker na chamada, conforme a seção 5.4 do HLD geral.

## Fora do escopo

- Implementação do lado do Serviço de Usuários, inclusive a identificação dos usuários afetados por uma mudança e a chamada de invalidação, tratada na [TASK-USER-004](task-user-004-manter-perfis-e-expor-a-auth-api.md);
- provisionamento do Redis, tratado como infraestrutura;
- avaliação do escopo condicional dentro de cada serviço de domínio, que é responsabilidade de cada módulo;
- autenticação entre serviços, ainda sem ADR.

## Regras e referências

- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), quanto à propriedade dos dados, à invalidação e ao *fail closed*;
- [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), quanto aos códigos de perfil em `roles`;
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), quanto a `roles` no token e ao efeito de mudanças na sessão;
- [ADR-009 — Redis para limite de requisições e cache](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), quanto ao envelope, ao HTTP 403 e ao HTTP 503;
- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), quanto ao mock do Serviço de Usuários;
- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), quanto ao código `SERVICE_UNAVAILABLE`;
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), seção "Invalidação do cache de autorização";
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operação `getUserAuthorization`;
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operações `getCurrentUserPermissions` e `invalidateAuthorizationCache`;
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão; não constitui decisão aprovada);
- [HLD geral do SURA, seção 5.4](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços).

## Dependências

Bloqueada por:

- [TASK-DOC-031 — Registrar perfis e permissões no contrato de Usuários](../documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), que define as operações consultadas (concluída);
- [TASK-USER-004 — Manter perfis e expô-los à Auth API](task-user-004-manter-perfis-e-expor-a-auth-api.md), que implementa o lado do Serviço de Usuários; até a entrega, a Auth API consome um mock de dependência, conforme o ADR-021;
- [TASK-INFRA-002 — Provisionar o ElastiCache Serverless por ambiente](../infraestrutura/task-infra-002-provisionar-elasticache-serverless.md), para o Redis nos ambientes AWS;
- [TASK-INFRA-003 — Compor o ambiente de desenvolvimento local](../infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md), para o Redis e o mock do Serviço de Usuários na máquina local.

Desbloqueia:

- [TASK-AUTH-021 — Emitir os eventos de auditoria e proteger a consulta](task-auth-021-eventos-de-auditoria-e-consulta-protegida.md), que resolve a permissão de auditoria como as demais;
- [TASK-ORG-003](task-org-003-exportacao-csv-localizada.md), que verifica `structures.sectors.read` por meio da Auth API.

A [TASK-ORG-002](task-org-002-controle-otimista-e-vinculo-de-setores.md) e a [TASK-ORG-004](task-org-004-catalogo-de-cargos-em-rota-propria.md) foram concluídas sem esperar esta Task e passaram para ela, pela decisão P3 de cada uma, os critérios de permissão testados só contra resolvedor simulado: o HTTP 403 de setor não autorizado (TASK-ORG-002) e a leitura sem `structures.jobTitles.read` com HTTP 403 e cada ação do ciclo do cargo sob a sua permissão (TASK-ORG-004). A verificação desses critérios contra a Auth API real acontece depois da entrega desta Task.

## Requisitos técnicos

- Vocabulário fechado de `scope`: `self`, `team`, `sector`, `property` e `managementChain`;
- o access token carrega `roles`, com os códigos dos perfis do usuário, e nunca permissões;
- a indisponibilidade da fonte ou do cache resulta em HTTP 503 com `SERVICE_UNAVAILABLE`, nunca em autorização concedida por omissão;
- a entrada de cache de um usuário permanece até ser invalidada; quem identifica os usuários afetados por uma mudança é o Serviço de Usuários, que os informa em `userIds` ou pede a invalidação de todos com `all`;
- a invalidação é idempotente: invalidar um usuário sem cache não é erro;
- mudar os perfis de um cargo não aciona invalidação, conforme o ADR-030;
- perfis já emitidos no access token não mudam com a invalidação: valem na renovação seguinte, conforme o ADR-013;
- os serviços de domínio consultam a Auth API, nunca o Serviço de Usuários diretamente, para resolver autorização.

## Critérios de aceite

- [x] `GET /auth/me/permissions` devolve o envelope padrão com `data.permissions`, e cada item tem `code` e, quando condicional, `scope`.
- [x] Todo valor de `scope` devolvido pertence ao conjunto de cinco valores definido no ADR-007.
- [x] O access token emitido no login e na renovação contém `roles` obtido de `getUserAuthorization` e nenhuma claim de permissão.
- [x] Uma segunda consulta de permissões do mesmo usuário, sem invalidação entre as duas, não gera nova chamada ao Serviço de Usuários.
- [x] Depois de `POST /auth/authorization-cache/invalidations` com `userIds`, a requisição seguinte de cada usuário informado consulta de novo o Serviço de Usuários e reflete a mudança.
- [x] Depois de `POST /auth/authorization-cache/invalidations` com `all: true`, a requisição seguinte de qualquer usuário consulta de novo o Serviço de Usuários.
- [x] A invalidação responde HTTP 204 e, repetida para o mesmo usuário ou para um usuário sem cache, também responde HTTP 204.
- [x] Com o Redis indisponível, a invalidação responde HTTP 503 com `SERVICE_UNAVAILABLE`.
- [x] Com o Serviço de Usuários indisponível, uma operação que exige permissão retorna HTTP 503 com `SERVICE_UNAVAILABLE` e não é executada.
- [x] Com o Redis indisponível, uma operação que exige permissão retorna o mesmo HTTP 503.
- [x] Uma operação sem a permissão exigida retorna HTTP 403 com `FORBIDDEN` e `details.requiredPermission`. *Nenhuma operação da Auth API exige permissão. O HTTP 403 é aplicado pelos serviços de domínio, conforme o ADR-019, a partir das permissões resolvidas pela Auth API. A conclusão da [TASK-USER-003](task-user-003-consulta-de-vinculos-e-contagens.md) registra a verificação ponta a ponta de 2026-10-18 sobre a `dev` (commit `2577894`), com a Auth API e o Serviço de Usuários reais: um perfil sem `users.links.read` recebeu HTTP 403 com `FORBIDDEN` e `requiredPermission: users.links.read`, com as permissões resolvidas por `getUserAuthorization`.*
- [x] A chamada ao Serviço de Usuários possui timeout configurado e abre o circuito após falhas sucessivas.

## Pendências

> **PENDENTE:** definir como a Auth API identifica e autoriza o Serviço de Usuários como chamador de `POST /auth/authorization-cache/invalidations`. Nenhum documento aprovado define a autenticação entre serviços; a mesma pendência consta da TASK-USER-004 e da operação `revokeUserSessions` do Contrato OpenAPI de Autenticação e Acessos.

**Resolvida em 2026-10-18 (Eduardo Kipper):** no login e na renovação, a resposta `USER_INVALID_STATE` (HTTP 409) de `getUserAuthorization` recusa a sessão como a consulta de identidade já faz pelo ADR-025. O login responde HTTP 401 com `AUTH_LOGIN_FAILED`, e a renovação, HTTP 401 com `AUTH_REFRESH_FAILED`.
