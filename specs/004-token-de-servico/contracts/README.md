# Contratos da SPEC-004

Esta pasta não guarda contrato. O contrato oficial é o [Contrato OpenAPI de Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), alterado nesta branch antes do código (constituição, princípio II).

## O que mudou no contrato

| Parte | Mudança |
| --- | --- |
| `issueServiceToken` (`POST /auth/service-tokens`) | Operação nova, interna, sem token de serviço. Respostas 200, 400 e 401 `AUTH_SERVICE_TOKEN_FAILED` |
| `serviceToken` | Esquema de segurança novo, com as claims do token de serviço e as respostas do destino |
| `ServiceIdentifier` | Enum novo com os serviços cadastrados: é o cadastro do ADR-031 |
| `ServiceTokenRequest` e `ServiceTokenIssued` | Schemas novos da emissão |
| `ServiceTokenFailed`, `ServiceNotAllowed` e `ServiceCredentialsFailed` | Respostas novas: 401 `AUTH_ACCESS_TOKEN_FAILED` e 403 `FORBIDDEN` das rotas internas, e 401 `AUTH_SERVICE_TOKEN_FAILED` da emissão |
| `getJwks` | Passa a publicar também a chave do token de serviço; `x-sura-status` vai a `AJUSTE_APROVADO` |
| `invalidateAuthorizationCache`, `revokeUserSessions`, `issueTemporaryPassword` e `revokeTemporaryPassword` | `security: serviceToken`, respostas 401 e 403, sem a pendência que as limitava a `local` e `test`. `x-sura-consumidor` de `invalidateAuthorizationCache` passa a lista |

## Decisões que acompanham o contrato

- [ADR-031 — Autenticação entre serviços e exposição das rotas internas](../../../docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md), revisão de 2026-11-27: emissão e cadastro dos serviços.
- [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), revisão de 2026-11-27: `AUTH_SERVICE_TOKEN_FAILED` no catálogo.

## Mocks

Os serviços chamadores usam os mocks gerados do contrato enquanto a emissão não está implantada ([ADR-021](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md)).
