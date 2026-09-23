---
tipo: task
status: rascunho
identificador: TASK-AUTH-028
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-028 — Padronizar 401, 403 e o catálogo de códigos de erro

## Objetivo

Aplicar a distinção entre HTTP 401 e HTTP 403 definida pelo ADR-019, expor a permissão exigida no 403 e alinhar os códigos de erro emitidos ao catálogo vigente.

## Contexto

Módulo de Autenticação e Acessos, com efeito sobre todo serviço do SURA. O [ADR-019](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) fixa que 401 significa problema de credencial e 403 significa falta de permissão.

A distinção não é estética: é o que permite ao aplicativo decidir entre acionar a renovação do [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) e mostrar uma mensagem de acesso negado. Também é o que dá à auditoria dois eventos distintos, como `RN-AUTH-29` exige.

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

- [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [Regras de negócio de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-13` e `RN-AUTH-29`;
- [Convenções dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md).

## Requisitos técnicos

- `details.requiredPermission` é sempre preenchido no 403, sem variar por ambiente;
- a lista devolvida por `GET /auth/me/permissions` nunca decide acesso: a verificação ocorre no servidor a cada operação;
- um código novo só é introduzido quando o cliente precisa tratá-lo de forma distinta de um existente;
- os códigos por operação de autenticação — `AUTH_LOGIN_FAILED`, `AUTH_REFRESH_FAILED`, `AUTH_LOGOUT_FAILED` — são mantidos: descrevem falhas de domínio, não proibições.

## Critérios de aceite

- [ ] Uma requisição sem cabeçalho de autorização retorna HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`.
- [ ] Uma requisição com token expirado retorna HTTP 401, e não HTTP 403.
- [ ] Uma requisição sobre sessão encerrada retorna HTTP 401.
- [ ] Uma requisição com token válido e sem a permissão exigida retorna HTTP 403 com `FORBIDDEN`.
- [ ] O corpo do 403 traz `details.requiredPermission` com a permissão exigida, em produção e fora dela.
- [ ] Um cliente que apresente permissão apenas na resposta de `/auth/me/permissions`, sem tê-la de fato, continua recebendo 403.
- [ ] Nenhuma resposta do serviço emite `AUTH_CONFIRM_ACTIVITY_FAILED`.
- [ ] Todo código emitido pelo serviço consta do catálogo do ADR-019, verificado sobre a lista de respostas de erro.
- [ ] Os eventos de auditoria de 401 e de 403 são distinguíveis, atendendo `RN-AUTH-29`.

## Pendências

Nenhuma.

---

**Área:** [Backend](../../../docs/00-governanca/areas/area-backend.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
