# Modelo de dados: Token de serviço nas rotas internas da Auth API

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-11-27

Esta funcionalidade **não cria tabela nem migração**. O cadastro dos serviços vive na configuração da Auth API, os tokens não são guardados, e a auditoria segue o destino atual do `auth-api` (log estruturado, ADR-008). As decisões estão na [pesquisa](research.md).

## Serviço cadastrado

Configuração lida na inicialização da Auth API. Muda só por implantação (FR-011).

| Campo | Tipo | Origem | Regras |
| --- | --- | --- | --- |
| `serviceId` | texto | constante `REGISTERED_SERVICES` no código | Um dos valores de `ServiceIdentifier` no contrato: `autenticacao-e-acessos`, `usuarios`, `estrutura-organizacional`, `arquivos`. Formato `^[a-z][a-z0-9-]*$`, até 64 caracteres. Nunca `sura`, que é o `aud` do access token |
| `secretHashes` | lista de 0 a 2 textos | `SERVICE_CLIENT_SECRET_HASHES_SECRET_ID` (gerenciador de segredos) ou `SERVICE_CLIENT_SECRET_HASHES_FILE` (arquivo não versionado) | SHA-256 do segredo, em 64 caracteres hexadecimais minúsculos. Dois hashes só durante a troca do segredo |

Validações na inicialização (a Auth API não inicia se falharem):

- identificador no JSON de hashes que não está em `REGISTERED_SERVICES`;
- mais de dois hashes para o mesmo serviço, ou hash fora do formato;
- em `production`, hashes fora do gerenciador de segredos.

Um serviço cadastrado sem hash é aceito como destino (`audience`), mas não consegue pedir token.

## Token de serviço

JWT RS256, não persistido. Claims exigidas pelo `ServiceTokenVerifier` do `sura-common` (FR-002):

| Claim | Valor |
| --- | --- |
| `iss` | `jwt_issuer` da Auth API (`sura-auth-api`), o mesmo do access token |
| `sub` | `serviceId` do chamador |
| `aud` | `audience` pedido, sempre um serviço cadastrado |
| `tokenUse` | `service` |
| `iat` | instante da emissão, em segundos |
| `exp` | `iat` + 900 |

Cabeçalho: `alg: RS256`, `typ: JWT` e `kid` da chave de serviço vigente.

## Par de chaves de serviço

Segundo `SigningKeySet`, separado do access token (FR-003, FR-004).

| Item | Origem | Regras |
| --- | --- | --- |
| Chave privada vigente | `SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID` ou `SERVICE_TOKEN_PRIVATE_KEY_FILE`; chave temporária do processo só em `local` e `test` | RSA de pelo menos 2048 bits. O `kid` é o thumbprint da RFC 7638 e nunca coincide com um `kid` do access token |
| Chaves públicas da rotação | `SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES` e a versão `AWSPREVIOUS` do segredo | Publicadas em `getJwks` até que todo token assinado com elas tenha expirado (ADR-005) |

Ciclo da rotação: par novo publicado → as duas chaves públicas valem → depois de 15 minutos sem token assinado com a anterior, ela sai da configuração. O access token não muda em nenhuma etapa.

## Evento de auditoria `serviceTokenDenied`

Novo tipo no catálogo do `auth-api` (`domain/audit.py`), categoria `security` (FR-016).

| Campo do `AuditEvent` | Valor |
| --- | --- |
| `event_type` | `serviceTokenDenied` |
| `resource_type` | `service` (novo `AuditResourceType`) |
| `resource_id` | `serviceId` informado no pedido, já validado pelo formato |
| `reason` | `unknownService` ou `invalidSecret` (só na auditoria interna; a resposta pública é a mesma) |
| `success` | `false` |
| `user_id` | vazio: não há usuário |
| `ip_address` | origem da requisição |
| `correlation_id` | identificador de correlação da requisição |

Nunca entram no evento: `serviceSecret`, hash do segredo, token ou chave. As chaves `servicesecret`, `service_secret` e `client_secret` entram em `SENSITIVE_AUDIT_METADATA_KEYS`.

A emissão aceita não gera evento de auditoria.

## Consumidores das rotas internas

Cópia de `x-sura-consumidor` em `api/internal_auth.py`, conferida por teste de contrato (FR-006):

| Operação | Consumidores |
| --- | --- |
| `invalidateAuthorizationCache` | `usuarios` |
| `revokeUserSessions` | `usuarios` |
| `issueTemporaryPassword` | `usuarios` |
| `revokeTemporaryPassword` | `usuarios` |
