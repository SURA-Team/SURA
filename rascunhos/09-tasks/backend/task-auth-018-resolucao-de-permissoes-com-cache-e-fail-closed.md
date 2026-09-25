---
tipo: task
status: rascunho
identificador: TASK-AUTH-018
modulo:
  - autenticacao-e-acessos
  - estrutura-organizacional
area: backend
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
  - modulo/estrutura-organizacional
---

# TASK-AUTH-018 — Resolver permissões em Estrutura Organizacional com cache e fail closed

## Objetivo

Fazer a Auth API deixar de ser proprietária de papéis e permissões, passando a consultá-los em Estrutura Organizacional, com cache em Redis, invalidação por mudança e recusa da operação quando a fonte estiver indisponível.

## Contexto

Módulos de Autenticação e Acessos e de Estrutura Organizacional. O [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) torna Estrutura Organizacional proprietária de papel, permissão e vínculos entre usuário e acesso, e mantém a Auth API como o ponto único onde os serviços de domínio consultam autorização.

Esta é a task de maior alcance do conjunto: ela coloca Estrutura Organizacional no caminho do login e no caminho de toda operação autorizada do SURA.

## Escopo

- Consultar papéis e permissões do usuário em Estrutura Organizacional;
- obter `roles` no login, para compor o access token;
- manter o resultado em cache no Redis, com invalidação por mudança de papel, permissão ou vínculo;
- expor `GET /auth/me/permissions` devolvendo objetos com `code` e `scope` opcional;
- recusar a operação com HTTP 503 quando a permissão não puder ser resolvida;
- aplicar timeout, retentativa apenas em operação idempotente e circuit breaker na chamada, conforme a seção 5.4 do HLD geral.

## Fora do escopo

- Implementação do lado de Estrutura Organizacional, que pertence àquele módulo;
- provisionamento do Redis, tratado como infraestrutura;
- avaliação do escopo condicional dentro de cada serviço de domínio, que é responsabilidade de cada módulo.

## Regras e referências

- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), quanto a `roles` no token e ao efeito de mudanças na sessão;
- [ADR-009 — Redis para limite de requisições e cache](../../../docs/02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), quanto ao envelope e ao HTTP 403;
- [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- [HLD geral do SURA, seção 5.4](../../../docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços).

## Requisitos técnicos

- Vocabulário fechado de `scope`: `self`, `team`, `sector`, `property` e `managementChain`;
- o access token carrega `roles` e nunca permissões;
- a indisponibilidade da fonte ou do cache resulta em HTTP 503, nunca em autorização concedida por omissão;
- a invalidação deve alcançar todos os usuários afetados por uma mudança de perfil, e não apenas o usuário editado;
- os serviços de domínio consultam a Auth API, nunca Estrutura Organizacional diretamente.

## Critérios de aceite

- [ ] `GET /auth/me/permissions` devolve o envelope padrão com `data.permissions`, e cada item tem `code` e, quando condicional, `scope`.
- [ ] Todo valor de `scope` devolvido pertence ao conjunto de cinco valores definido no ADR-007.
- [ ] O access token emitido contém `roles` e nenhuma claim de permissão.
- [ ] Uma segunda consulta de permissões do mesmo usuário, dentro da validade do cache, não gera nova chamada a Estrutura Organizacional.
- [ ] Após uma mudança de permissão, a requisição seguinte do usuário afetado já reflete a mudança.
- [ ] Com Estrutura Organizacional indisponível, uma operação que exige permissão retorna HTTP 503 e não é executada.
- [ ] Com o Redis indisponível, o resultado é o mesmo HTTP 503.
- [ ] Uma operação sem a permissão exigida retorna HTTP 403 com `FORBIDDEN` e `details.requiredPermission`.
- [ ] A chamada a Estrutura Organizacional possui timeout configurado e abre o circuito após falhas sucessivas.

## Pendências

> **PENDENTE:** o módulo de Estrutura Organizacional ainda não possui Overview, HLD nem contrato OpenAPI para papéis e permissões em `docs/`. Esta task não pode ser executada antes que esse contrato exista. A dependência é de outro módulo e não se resolve dentro desta entrega.

---

**Área:** [Backend](../../../docs/00-governanca/areas/area-backend.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md) · [Estrutura Organizacional](../../../docs/00-governanca/areas/modulo-estrutura-organizacional.md)
