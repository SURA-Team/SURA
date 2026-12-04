# Pesquisa: Token de serviço nas rotas internas da Auth API

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-11-27

As decisões de produto já estão na spec (seção Esclarecimentos) e no [ADR-031](../../docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md), revisto nesta branch. Aqui ficam só as decisões técnicas do plano. Não restou nenhum `NEEDS CLARIFICATION`.

## R1. Operação de emissão

- **Decisão:** `POST /api/v1/auth/service-tokens`, `operationId` `issueServiceToken`, tag `Interno`, sem token de serviço (`security: []`). Corpo JSON em `camelCase` com `serviceId`, `serviceSecret` e `audience`. Resposta no envelope padrão, com `serviceToken`, `tokenType: Bearer` e `expiresIn: 900`.
- **Motivo:** segue o envelope e o `camelCase` dos contratos ([ADR-010](../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md)), a validação 400 estrita ([ADR-011](../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md)) e o prefixo `/auth` das demais rotas do `auth-api`. Nenhum serviço do SURA usa biblioteca OAuth, então o formato da RFC 6749 não traz ganho.
- **Alternativas:** formulário da RFC 6749 (`grant_type=client_credentials`, `client_id`, `client_secret`), recusado por fugir do envelope e do `camelCase`. Credencial em `Authorization: Basic`, recusada porque o cabeçalho `Authorization` já carrega o token de serviço nas rotas internas, e misturar os dois confunde o log e os testes.
- **Ordem das conferências:** validação do corpo (400) → credenciais (401) → `audience` cadastrado (400). Conferir o destino depois da autenticação impede que alguém sem credencial use a rota para sondar o cadastro. Por isso, no contrato e no schema de entrada do código, `serviceId` e `audience` são validados só pelo formato (`^[a-z][a-z0-9-]*$`, até 64 caracteres), e não pelo enum `ServiceIdentifier`: o cadastro é conferido no caso de uso, depois das credenciais. Com credenciais e destino errados ao mesmo tempo, a resposta é 401.

## R2. Par de chaves do token de serviço

- **Decisão:** um segundo `SigningKeySet`, montado pela mesma função de carga do access token (`application/signing_keys.py`), com configuração própria: `SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID`, `SERVICE_TOKEN_PRIVATE_KEY_FILE` e `SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES`. As regras de origem são as do access token: gerenciador de segredos obrigatório em `production`, arquivo não versionado aceito em `local`, `test` e `development`, e chave temporária do processo só em `local` e `test`. A rotação usa a versão anterior do segredo (`AWSPREVIOUS`), como o access token (ADR-005).
- **`getJwks`:** devolve a união das chaves públicas dos dois conjuntos.
- **Separação das chaves:** a Auth API não inicia se o `kid` vigente do token de serviço coincidir com algum `kid` do access token (a mesma chave configurada nos dois). A verificação do access token na própria Auth API continua usando só o conjunto do access token.
- **Access token × token de serviço:** os demais serviços verificam o access token com `aud` igual a `sura`. Como a emissão só aceita `audience` em `ServiceIdentifier`, que não inclui `sura`, nenhum token de serviço tem o `aud` do access token. O `ServiceTokenVerifier` exige `tokenUse: service`, o que impede o caminho inverso (decisão 1 do `SURA-Team/SURA#126`).
- **Alternativas:** uma classe nova para as chaves de serviço, recusada por duplicar a carga, a rotação e a validação de tamanho que já existem; a mesma chave do access token, recusada pelo ADR-031.

## R3. Cadastro dos serviços e hash do segredo

Decisão de mão única (segurança): o hash do segredo está registrado na seção "Emissão do token e cadastro dos serviços" do ADR-031.

- **Decisão:**
  - os identificadores cadastrados ficam numa constante do código (`REGISTERED_SERVICES`), igual ao enum `ServiceIdentifier` do contrato, e um teste de contrato confere os dois;
  - os hashes ficam num objeto JSON `{"<serviceId>": ["<hash>", "<hash>"]}`, lido na inicialização de `SERVICE_CLIENT_SECRET_HASHES_SECRET_ID` (gerenciador de segredos, obrigatório em `production`) ou de `SERVICE_CLIENT_SECRET_HASHES_FILE` (arquivo não versionado, aceito em `local`, `test` e `development`);
  - a Auth API não inicia com identificador fora de `REGISTERED_SERVICES`, com mais de dois hashes por serviço ou com hash em formato inválido. Um serviço cadastrado sem hash existe, mas toda emissão para ele é recusada;
  - o hash é SHA-256 do segredo, em hexadecimal, comparado com `hmac.compare_digest` contra todos os hashes do serviço. Para serviço não cadastrado, a comparação é feita contra um hash fixo, para que o tempo de resposta não revele se o serviço existe;
  - o segredo é gerado aleatoriamente com pelo menos 32 bytes (por exemplo, `secrets.token_urlsafe(32)`), o que o contrato reforça com `minLength: 32`.
- **Motivo:** o segredo é aleatório, com 256 bits, e não uma senha escolhida por pessoa. Um hash lento, como o do [ADR-006](../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), protege senhas fracas contra tentativa por força bruta, o que não se aplica aqui, e custaria centenas de milissegundos de CPU a cada emissão. O ADR-006 trata das senhas de usuários, não dos segredos de serviço.
- **Troca do segredo:** (1) o hash novo entra no segredo da Auth API, ao lado do atual, e a Auth API é reimplantada; (2) o serviço chamador passa a usar o segredo novo e é reimplantado; (3) o hash antigo sai, e a Auth API é reimplantada. A partir daí, o segredo antigo recebe `AUTH_SERVICE_TOKEN_FAILED`.
- **Alternativas:** os identificadores também no segredo, recusado porque o cadastro sairia da revisão do PR e do teste de contrato; bcrypt ou Argon2, recusados pelo custo sem ganho; ler os segredos dos chamadores direto do gerenciador de segredos, recusado na clarificação (FR-011).

## R4. Proteção das rotas internas

- **Decisão:** módulo `auth_api/api/internal_auth.py` no mesmo desenho do `files-api` e do `users-api` (TASK-USER-034): `SERVICE_IDENTIFIER = "autenticacao-e-acessos"`, `INTERNAL_OPERATION_CONSUMERS` com a cópia de `x-sura-consumidor` das quatro operações, `SERVICE_TOKEN_EXEMPT_ENVIRONMENTS = {"local", "test"}` e a dependência `require_internal_consumer(operation_id)`. A conferência é do `ServiceTokenVerifier` do `sura-common`.
- **Chaves do verificador:** o `fetch_jwks` do verificador devolve o JWK Set do conjunto de chaves de serviço em memória, sem chamada HTTP à própria Auth API.
- **Respostas:** HTTP 401 `AUTH_ACCESS_TOKEN_FAILED` e HTTP 403 `FORBIDDEN` sem `details.requiredPermission`, como no `files-api` e no `users-api`. A exceção está registrada na seção "Detalhe do 403" do ADR-019, revista nesta branch, e o contrato a cita na resposta `ServiceNotAllowed`.
- **Retirada:** `_require_internal_operation_environment` e `INTERNAL_OPERATION_ENVIRONMENTS` saem de `api/routes/auth.py`. As rotas internas não leem `X-Forwarded-Authorization` (FR-013).
- **Teste de contrato:** a cópia de `x-sura-consumidor` é conferida por teste com os valores do contrato escritos no teste, como no `users-api` e no `files-api`, sem acrescentar dependência para ler o YAML.
- **Alternativas:** pôr a dependência no `sura-common`, recusado nesta spec porque o `files-api` e o `users-api` já têm a sua e unificar as três é reorganização estrutural, que a constituição (princípio IX) separa da regra funcional.

## R5. Auditoria e logs

- **Decisão:** novo `AuditEventType.SERVICE_TOKEN_DENIED = "serviceTokenDenied"` e novo `AuditResourceType.SERVICE = "service"`, na categoria de segurança, como todo evento do `auth-api`. O evento leva `resource_id` com o `serviceId` informado (já validado pelo formato do contrato), `reason` `unknownService` ou `invalidSecret`, `success` falso, a origem (`ip_address`) e o identificador de correlação. `serviceSecret`, `service_secret` e `client_secret` entram em `SENSITIVE_AUDIT_METADATA_KEYS`.
- **Motivo:** a auditoria é interna, e distinguir o motivo ajuda a operação a separar segredo vazado de configuração errada, sem mudar a resposta pública, que é a mesma nos dois casos (FR-010).
- **Logs:** emissão aceita em `info`, com chamador, destino, `kid` e correlação; recusa em `warning`, com o motivo; recusa nas rotas internas em `warning`, com operação, chamador (quando conhecido) e motivo. Nunca o segredo, o hash, a chave privada ou o token.

## R6. Limite de requisições na emissão

Decisão de mão única (segurança): registrada na seção "Emissão do token e cadastro dos serviços" do ADR-031.

- **Decisão:** sem limite de requisições na emissão nesta spec.
- **Motivo:** a rota é interna, fora do gateway de API e acessível só pela rede interna (ADR-031); o segredo tem 256 bits, o que torna a tentativa por força bruta inviável; e toda recusa é auditada. Um limite exigiria o Redis no caminho de toda chamada interna, uma dependência nova para algo que o ADR-031 já protege.
- **Como desfazer:** acrescentar um limite por origem com o limitador que já existe (`RateLimiter`, [ADR-009](../../docs/02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md)), com `AUTH_RATE_LIMIT_EXCEEDED`, numa spec própria. Não muda dado salvo nem contrato já usado.

## R7. Fora do escopo, registrado para a TASK-USER-034

- O envio do token pelos serviços chamadores continua na [TASK-USER-034](../../docs/09-tasks/backend/task-user-034-autenticacao-entre-servicos-e-rotas-internas.md), inclusive quando o chamador é o próprio `auth-api` ao chamar o `users-api`. Até lá, fora de `local` e `test`, as chamadas do `auth-api` ao `users-api` seguem recusadas pelo `users-api`, como hoje.
- Um cliente comum no `sura-common` para pedir, guardar em cache e renovar o token também fica para a TASK-USER-034.
