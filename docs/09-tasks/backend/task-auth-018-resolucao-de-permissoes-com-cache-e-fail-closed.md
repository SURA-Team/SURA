---
tipo: task
status: aprovado
identificador: TASK-AUTH-018
modulo:
  - autenticacao-e-acessos
  - usuarios
area: backend
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-02
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
  - modulo/usuarios
---

# TASK-AUTH-018 — Resolver permissões no Serviço de Usuários com cache e fail closed

## Objetivo

Fazer a Auth API deixar de ser proprietária de papéis e permissões, passando a consultá-los no Serviço de Usuários, com cache em Redis, invalidação por mudança e recusa da operação quando a fonte estiver indisponível.

## Contexto

Módulos de Autenticação e Acessos e de Usuários. A revisão de 2026-10-02 do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) torna o Serviço de Usuários, por meio do braço de Perfis e Permissões, proprietário do perfil, do vínculo entre perfil e permissão e do vínculo entre usuário e perfil, e mantém a Auth API como o ponto único onde os serviços de domínio consultam autorização. A versão anterior desta Task consultava Estrutura Organizacional, que deixou de ser proprietária desses dados.

Esta é a task de maior alcance do conjunto: ela coloca o Serviço de Usuários no caminho de toda operação autorizada do SURA, além do caminho do login, onde o [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) já o colocou.

## Escopo

- Consultar os perfis e as permissões do usuário no Serviço de Usuários;
- obter `roles` no login, para compor o access token;
- manter o resultado em cache no Redis, com invalidação por mudança nas permissões de um perfil, para todos os usuários vinculados a ele, e por mudança no vínculo entre usuário e perfil, para o usuário afetado;
- expor `GET /auth/me/permissions` devolvendo objetos com `code` e `scope` opcional;
- recusar a operação com HTTP 503 e `SERVICE_UNAVAILABLE` quando a permissão não puder ser resolvida;
- aplicar timeout, retentativa apenas em operação idempotente e circuit breaker na chamada, conforme a seção 5.4 do HLD geral.

## Fora do escopo

- Implementação do lado do Serviço de Usuários, tratada na [TASK-USER-004](task-user-004-manter-perfis-e-expor-a-auth-api.md);
- provisionamento do Redis, tratado como infraestrutura;
- avaliação do escopo condicional dentro de cada serviço de domínio, que é responsabilidade de cada módulo.

## Regras e referências

- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), revisão de 2026-10-02 (aguarda aprovação);
- [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), revisão de 2026-10-02 (aguarda aprovação), quanto aos códigos de perfil em `roles`;
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), quanto a `roles` no token e ao efeito de mudanças na sessão;
- [ADR-009 — Redis para limite de requisições e cache](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), quanto ao envelope e ao HTTP 403;
- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), quanto ao código `SERVICE_UNAVAILABLE`;
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão; não constitui decisão aprovada);
- [HLD geral do SURA, seção 5.4](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços).

## Dependências

Bloqueada por:

- [TASK-DOC-031 — Registrar perfis e permissões no contrato de Usuários](../documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), que define a operação consultada;
- [TASK-USER-004 — Manter perfis e expô-los à Auth API](task-user-004-manter-perfis-e-expor-a-auth-api.md), que implementa o lado do Serviço de Usuários;
- [TASK-INFRA-002 — Provisionar o ElastiCache Serverless por ambiente](../infraestrutura/task-infra-002-provisionar-elasticache-serverless.md), para o Redis nos ambientes AWS;
- [TASK-INFRA-003 — Compor o ambiente de desenvolvimento local](../infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md), para o Redis e o mock do Serviço de Usuários na máquina local.

Desbloqueia:

- [TASK-AUTH-021 — Emitir os eventos de auditoria e proteger a consulta](task-auth-021-eventos-de-auditoria-e-consulta-protegida.md), que resolve a permissão de auditoria como as demais;
- [TASK-ORG-002](task-org-002-controle-otimista-e-vinculo-de-setores.md), [TASK-ORG-003](task-org-003-exportacao-csv-localizada.md) e [TASK-ORG-004](task-org-004-catalogo-de-cargos-em-rota-propria.md), que verificam permissões por meio da Auth API.

## Requisitos técnicos

- Vocabulário fechado de `scope`: `self`, `team`, `sector`, `property` e `managementChain`;
- o access token carrega `roles`, com os códigos dos perfis do usuário, e nunca permissões;
- a indisponibilidade da fonte ou do cache resulta em HTTP 503, nunca em autorização concedida por omissão;
- a invalidação deve alcançar todos os usuários vinculados a um perfil alterado, e não apenas o usuário editado;
- os serviços de domínio consultam a Auth API, nunca o Serviço de Usuários diretamente, para resolver autorização.

## Critérios de aceite

- [ ] `GET /auth/me/permissions` devolve o envelope padrão com `data.permissions`, e cada item tem `code` e, quando condicional, `scope`.
- [ ] Todo valor de `scope` devolvido pertence ao conjunto de cinco valores definido no ADR-007.
- [ ] O access token emitido contém `roles` e nenhuma claim de permissão.
- [ ] Uma segunda consulta de permissões do mesmo usuário, dentro da validade do cache, não gera nova chamada ao Serviço de Usuários.
- [ ] Após uma mudança nas permissões de um perfil, a requisição seguinte de qualquer usuário vinculado a esse perfil já reflete a mudança.
- [ ] Após uma mudança no vínculo entre um usuário e um perfil, a requisição seguinte desse usuário já reflete a mudança.
- [ ] Com o Serviço de Usuários indisponível, uma operação que exige permissão retorna HTTP 503 com `SERVICE_UNAVAILABLE` e não é executada.
- [ ] Com o Redis indisponível, o resultado é o mesmo HTTP 503.
- [ ] Uma operação sem a permissão exigida retorna HTTP 403 com `FORBIDDEN` e `details.requiredPermission`.
- [ ] A chamada ao Serviço de Usuários possui timeout configurado e abre o circuito após falhas sucessivas.

## Pendências

> **PENDENTE:** o Serviço de Usuários ainda não possui contrato OpenAPI para perfis e permissões em `docs/`. Esta task não pode ser executada antes que esse contrato exista. O contrato é tratado na [TASK-DOC-031](../documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), e a implementação do lado do Serviço de Usuários, na [TASK-USER-004](task-user-004-manter-perfis-e-expor-a-auth-api.md).

> **PENDENTE:** o mecanismo pelo qual a Auth API fica sabendo de uma mudança de perfil ou de vínculo, para invalidar o cache, não está definido. A pendência está registrada na TASK-DOC-031.
