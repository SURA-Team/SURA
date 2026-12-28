---

description: "Lista de tarefas da SPEC-004 — Token de serviço nas rotas internas da Auth API"
---

# Tarefas: Token de serviço nas rotas internas da Auth API

**Entrada**: documentos de desenho em `specs/004-token-de-servico/`

**Tarefa no Suricato**: SPEC-004. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md) e o [Contrato OpenAPI de Autenticação e Acessos](../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), já alterado nesta branch.

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada entre parênteses (por exemplo, "cenário 1.3"). Todos os cenários desta spec são automatizáveis.

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1, US2, US3)

## Convenções de caminho

- Código: `services/auth-api/src/auth_api/`
- Testes: `services/auth-api/tests/unit/` e `services/auth-api/tests/contract/`
- Rode tudo a partir da raiz do repositório.

---

## Fase 1: Preparação (configuração)

**Objetivo**: as variáveis novas existem, com as mesmas regras por ambiente da chave do access token (pesquisa, R2 e R3).

- [X] T001 Acrescentar a `AuthSettings` e a `load_auth_settings` as configurações `SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID`, `SERVICE_TOKEN_PRIVATE_KEY_FILE`, `SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES`, `SERVICE_CLIENT_SECRET_HASHES_SECRET_ID` e `SERVICE_CLIENT_SECRET_HASHES_FILE`, com as validações por ambiente de data-model.md (`Par de chaves de serviço.Chave privada vigente`; `Par de chaves de serviço.Chaves públicas da rotação`; `Serviço cadastrado.secretHashes`): em `production`, só o gerenciador de segredos; arquivo aceito em `local`, `test` e `development`. Campos de segredo com `repr=False`, em services/auth-api/src/auth_api/settings.py
- [X] T002 [P] Testes da configuração nova (padrões, leitura das variáveis e recusa de arquivo ou ausência do gerenciador de segredos em `production`) em services/auth-api/tests/unit/test_AuthSettings.py
- [X] T003 [P] Documentar as variáveis novas no bloco do `auth-api`, junto de `JWT_PRIVATE_KEY_FILE`, com o aviso de que `SURA_ENV=development` exige o PEM do token de serviço e de que o arquivo de hashes fica fora do Git (ADR-022), em .env.example

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: cadastro dos serviços, par de chaves de serviço e evento de auditoria, usados por todas as histórias.

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

- [X] T004 Criar `REGISTERED_SERVICES` (os quatro valores de `ServiceIdentifier`) e as funções puras de formato do identificador e do hash, conforme data-model.md (`Serviço cadastrado.serviceId`; `Serviço cadastrado.secretHashes`), em services/auth-api/src/auth_api/domain/service_client.py
- [X] T005 [P] Testes do domínio do cadastro: formato do identificador, formato do hash, `sura` fora de `REGISTERED_SERVICES`, e `REGISTERED_SERVICES` igual ao enum `ServiceIdentifier` do contrato (valores escritos no teste, como no `users-api`) em services/auth-api/tests/unit/test_ServiceClientDomain.py
- [X] T006 Parametrizar a carga de chaves para montar também o conjunto do token de serviço: criar `load_service_signing_key_set` a partir de `load_signing_key_set`, com as configurações de T001, chave temporária só em `local` e `test`, versão `AWSPREVIOUS` do segredo, mensagens de erro que citam o token de serviço, e recusa na inicialização quando o `kid` vigente de serviço coincide com um `kid` do access token, conforme data-model.md (`Par de chaves de serviço.Chave privada vigente`; `Par de chaves de serviço.Chaves públicas da rotação`) e pesquisa R2, em services/auth-api/src/auth_api/application/signing_keys.py
- [X] T007 [P] Testes da carga das chaves de serviço (origem por ambiente, chave temporária só em `local` e `test`, `AWSPREVIOUS`, chave igual à do access token recusada, nenhum material de chave em mensagem de erro) em services/auth-api/tests/unit/test_SigningKeys.py
- [X] T008 Montar e guardar em cache o conjunto de chaves de serviço em `get_service_signing_key_set`, no mesmo padrão de `_get_or_create_signing_key_set` (cache refeito quando a configuração muda), em services/auth-api/src/auth_api/api/dependencies.py
- [X] T009 Acrescentar `AuditEventType.SERVICE_TOKEN_DENIED` (`serviceTokenDenied`), `AuditResourceType.SERVICE` (`service`), o mapeamento evento → recurso e as chaves `servicesecret`, `service_secret` e `client_secret` em `SENSITIVE_AUDIT_METADATA_KEYS`, conforme data-model.md (`Evento de auditoria serviceTokenDenied.event_type`, `.resource_type`, `.resource_id`, `.reason`, `.success`, `.user_id`, `.ip_address` e `.correlation_id`), em services/auth-api/src/auth_api/domain/audit.py
- [X] T010 [P] Testes do evento novo no catálogo (categoria `security`, recurso `service`) e da remoção das chaves sensíveis novas em services/auth-api/tests/unit/test_AuditDomain.py e services/auth-api/tests/unit/test_AuditEventCatalogSample.py

**Ponto de verificação**: base pronta; as histórias de usuário já podem começar

---

## Fase 3: História de usuário 1 - Serviço obtém o token de serviço (Prioridade: P1) 🎯 MVP

**Objetivo**: `issueServiceToken` emite o token de serviço para serviço cadastrado e recusa, com auditoria, segredo errado e serviço não cadastrado.

**Teste independente**: pedir o token com um serviço cadastrado, conferir as claims, a validade e o `kid` publicado em `getJwks`, e entregar o token ao `ServiceTokenVerifier` do `sura-common`, que o aceita.

### Testes da história de usuário 1 ⚠️

> **Escreva estes testes PRIMEIRO e confirme que eles FALHAM antes da implementação**

- [X] T011 [P] [US1] Testes de contrato de `issueServiceToken` em services/auth-api/tests/contract/test_auth_service_token_contract.py:
  - (cenário 1.1) 200 com `serviceToken`, `tokenType: Bearer` e `expiresIn: 900`; claims `iss` igual a `jwt_issuer`, `sub`, `aud`, `tokenUse: service`, `iat` e `exp = iat + 900`, conforme data-model.md (`Token de serviço.iss`, `.sub`, `.aud`, `.tokenUse`, `.iat` e `.exp`);
  - (cenário 1.2) o `kid` do cabeçalho está em `GET /api/v1/.well-known/jwks.json`, é diferente do `kid` do access token, e um `ServiceTokenVerifier` com `fetch_jwks` apontando para essa rota, pelo cliente de teste, aceita o token e devolve o `sub`;
  - (cenário 1.3) segredo errado e serviço não cadastrado recebem respostas idênticas, HTTP 401 `AUTH_SERVICE_TOKEN_FAILED`, e cada uma grava um `serviceTokenDenied` no repositório de auditoria em memória, com `reason` e `resource_id`, sem o segredo;
  - (cenário 1.4) credenciais certas e `audience` fora do cadastro recebem 400 `VALIDATION_ERROR` com `details.field: audience`; credenciais e `audience` errados ao mesmo tempo recebem 401 (pesquisa, R1);
  - corpo com campo a mais, campo faltando, `serviceSecret` abaixo de 32 caracteres ou identificador fora do formato recebe 400, sem ecoar o valor;
  - a emissão aceita não grava evento de auditoria (FR-016).
- [X] T012 [P] [US1] Testes unitários do cadastro em services/auth-api/tests/unit/test_ServiceClientRegistry.py: leitura do JSON de hashes pelo arquivo e pelo `SecretReader`; recusa na inicialização com identificador fora de `REGISTERED_SERVICES`, mais de dois hashes ou hash inválido; serviço cadastrado sem hash sempre recusado; conferência contra o hash fixo quando o serviço não é cadastrado (pesquisa, R3)
- [X] T013 [P] [US1] Testes unitários do caso de uso da emissão em services/auth-api/tests/unit/test_ServiceTokenService.py: claims e validade com relógio fixo; auditoria só na recusa, com `unknownService` ou `invalidSecret`; logs de emissão e de recusa (com `caplog`) sem segredo, hash, chave ou token (FR-012, SC-006)
- [X] T014 [P] [US1] Teste de contrato de `getJwks` com as duas chaves (access token e token de serviço), `kid` distintos e nenhum membro de chave privada, em services/auth-api/tests/contract/test_auth_signing_keys_contract.py

### Implementação da história de usuário 1

- [X] T015 [US1] Implementar o cadastro dos serviços em services/auth-api/src/auth_api/application/service_client_registry.py: carga do JSON de hashes (arquivo de `SERVICE_CLIENT_SECRET_HASHES_FILE` ou `SecretReader` com `SERVICE_CLIENT_SECRET_HASHES_SECRET_ID`), validação conforme data-model.md (`Serviço cadastrado.serviceId`; `Serviço cadastrado.secretHashes`), `authenticate(service_id, secret)` com SHA-256 e `hmac.compare_digest` contra todos os hashes, e o hash fixo para serviço não cadastrado (pesquisa, R3). Depende de T004
- [X] T016 [US1] Implementar o caso de uso `ServiceTokenService.issue` em services/auth-api/src/auth_api/application/service_token_service.py: autentica (T015), confere `audience` em `REGISTERED_SERVICES` só depois, assina com o conjunto de T006 as claims de data-model.md (`Token de serviço.iss`, `.sub`, `.aud`, `.tokenUse`, `.iat` e `.exp`), grava `serviceTokenDenied` na recusa (T009) e registra os logs da pesquisa R5. Depende de T006, T009 e T015
- [X] T017 [P] [US1] Criar o schema `ServiceTokenRequest` (`serviceId`, `serviceSecret` e `audience`, validados só pelo formato do contrato, sem o enum; campos a mais recusados) em services/auth-api/src/auth_api/api/schemas/auth.py e exportá-lo em services/auth-api/src/auth_api/api/schemas/__init__.py
- [X] T018 [US1] Montar `get_service_client_registry` e `get_service_token_service` em services/auth-api/src/auth_api/api/dependencies.py, com o `AwsSecretsManagerReader` como nas chaves. Depende de T008, T015 e T016
- [X] T019 [US1] Criar a rota `POST /auth/service-tokens` (`issueServiceToken`) em services/auth-api/src/auth_api/api/routes/auth.py: 200 no envelope com `serviceToken`, `tokenType` e `expiresIn`; 401 `AUTH_SERVICE_TOKEN_FAILED` com a mensagem do contrato; 400 `VALIDATION_ERROR` com `details.field: audience` para destino não cadastrado. Depende de T017 e T018
- [X] T020 [US1] Publicar em `getJwks` a união das chaves públicas do access token e do token de serviço em services/auth-api/src/auth_api/api/routes/keys.py. Depende de T008

**Ponto de verificação**: a emissão funciona sozinha; um serviço cadastrado obtém o token que o `users-api` e o `files-api` já aceitam

---

## Fase 4: História de usuário 2 - Rotas internas da Auth API exigem o token de serviço (Prioridade: P1)

**Objetivo**: as quatro rotas internas deixam de responder 404 fora de `local` e `test` e passam a aceitar só o token de serviço de um serviço listado em `x-sura-consumidor`.

**Teste independente**: com `SURA_ENV` fora de `local` e `test`, chamar cada rota sem token, com token inválido e com token válido de serviço autorizado e não autorizado.

### Testes da história de usuário 2 ⚠️

- [X] T021 [P] [US2] Testes de contrato das quatro rotas internas em services/auth-api/tests/contract/test_auth_internal_service_auth_contract.py, no desenho de services/users-api/tests/contract/test_internal_service_auth_contract.py, para `SURA_ENV` `development` e `production`:
  - (cenário 2.1) sem token, token malformado, assinatura de outra chave, expirado, `aud` de outro serviço e access token de usuário (sem `tokenUse: service`) recebem 401 `AUTH_ACCESS_TOKEN_FAILED`, nunca 404;
  - (cenário 2.2) token válido de `usuarios` passa da autenticação e a operação responde como hoje (com os serviços de aplicação substituídos nos testes);
  - (cenário 2.3) token válido de `arquivos` recebe 403 `FORBIDDEN`, com `details` vazio;
  - (cenário 2.4) com `SURA_ENV` `local` e `test`, a chamada sem token responde como hoje;
  - (cenário 2.5) `INTERNAL_OPERATION_CONSUMERS` é igual a `x-sura-consumidor` das quatro operações do contrato (valores escritos no teste) e cobre exatamente as operações com tag `Interno` que exigem `serviceToken`;
  - (FR-013) só `X-Forwarded-Authorization` com access token válido, sem token de serviço em `Authorization`, recebe 401 `AUTH_ACCESS_TOKEN_FAILED`, e um token de serviço válido com `X-Forwarded-Authorization` inválido é aceito, porque o cabeçalho não é lido;
  - ao menos um caso usa um token emitido de verdade por `POST /api/v1/auth/service-tokens`, de ponta a ponta;
  - o log da recusa traz operação e motivo, sem o token (FR-012).
- [X] T022 [P] [US2] Trocar as asserções de 404 fora de `local` e `test` por 401 `AUTH_ACCESS_TOKEN_FAILED` sem token em services/auth-api/tests/contract/test_auth_temporary_password_contract.py e services/auth-api/tests/contract/test_auth_revocation_contract.py, e conferir os testes de `invalidateAuthorizationCache` em services/auth-api/tests/contract/test_auth_permissions_contract.py

### Implementação da história de usuário 2

- [X] T023 [US2] Criar services/auth-api/src/auth_api/api/internal_auth.py no desenho de services/files-api/src/files_api/api/internal_auth.py: `SERVICE_IDENTIFIER = "autenticacao-e-acessos"`, `INTERNAL_OPERATION_CONSUMERS` conforme data-model.md (`Consumidores das rotas internas.invalidateAuthorizationCache`, `.revokeUserSessions`, `.issueTemporaryPassword` e `.revokeTemporaryPassword`), `SERVICE_TOKEN_EXEMPT_ENVIRONMENTS`, `get_service_token_verifier` com `fetch_jwks` sobre o conjunto de chaves de serviço em memória (sem chamada HTTP, pesquisa R4) e `require_internal_consumer(operation_id)`, que não lê `X-Forwarded-Authorization` (FR-013) e registra o log da recusa. Depende de T008
- [X] T024 [US2] Registrar os tratadores das exceções de T023 (401 `AUTH_ACCESS_TOKEN_FAILED` e 403 `FORBIDDEN` com `details` vazio, no envelope padrão) em services/auth-api/src/auth_api/main.py. Depende de T023
- [X] T025 [US2] Trocar `_require_internal_operation_environment` por `require_internal_consumer` nas quatro rotas internas e retirar `_require_internal_operation_environment` e `INTERNAL_OPERATION_ENVIRONMENTS` em services/auth-api/src/auth_api/api/routes/auth.py. Depende de T023 e T024

**Ponto de verificação**: as rotas internas funcionam fora de `local` e `test` com o token de serviço

---

## Fase 5: História de usuário 3 - Rotação da chave de serviço e troca de segredo (Prioridade: P2)

**Objetivo**: girar a chave de serviço e trocar o segredo de um serviço sem afetar o login nem interromper as chamadas internas. O código vem da Base (T006) e da US1 (T015); esta fase prova o comportamento e documenta o procedimento. Se T026 falhar, a correção é feita em T006 ou T015.

**Teste independente**: publicar um par novo e conferir as duas chaves no JWK Set e o access token válido; trocar o segredo com dois hashes e depois retirar o antigo.

### Testes da história de usuário 3 ⚠️

- [X] T026 [P] [US3] Testes de contrato da rotação e da troca em services/auth-api/tests/contract/test_auth_service_token_rotation_contract.py:
  - (cenário 3.1) com a chave anterior em `SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES` e um par novo vigente, `getJwks` traz as duas chaves de serviço, e um token assinado com a anterior antes da troca continua aceito pelo verificador até expirar;
  - (cenário 3.2) um access token emitido por login antes da troca da chave de serviço continua aceito em `getCurrentUser`, e o `kid` do access token não muda;
  - (cenário 3.3) com dois hashes para `usuarios`, os dois segredos obtêm token; sem o hash antigo, o segredo antigo recebe 401 `AUTH_SERVICE_TOKEN_FAILED`.

### Implementação da história de usuário 3

- [X] T027 [US3] Documentar os passos da rotação da chave de serviço e da troca do segredo (pesquisa, R3; data-model.md, `Par de chaves de serviço.Chaves públicas da rotação` e `Serviço cadastrado.secretHashes`) na seção do `auth-api` do README.md da raiz

**Ponto de verificação**: todas as histórias de usuário funcionam de forma independente

---

## Fase 6: Acabamento e assuntos transversais

**Objetivo**: contrato sincronizado com o código, verificações verdes e PR pronto para o QA.

- [X] T028 Atualizar `x-sura-status` no contrato depois da implementação: `issueServiceToken`, `getJwks` e as quatro rotas internas para `IMPLEMENTADO`, conferindo se `invalidateAuthorizationCache` continua dependendo da TASK-AUTH-018 para a regra de negócio, em docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml
- [X] T029 [P] Rodar `python -m ruff check services/auth-api/src services/auth-api/tests`, `python -m pytest services/auth-api` e `python -m pytest packages/python/sura-common` e corrigir o que falhar
- [X] T030 [P] Conferir por busca no código e nos testes que nenhum log, evento de auditoria ou mensagem de erro inclui `serviceSecret`, hash, chave privada ou token completo (SC-006), em services/auth-api/src/auth_api/
- [X] T031 Executar o [quickstart.md](quickstart.md) com `SURA_ENV=development` e registrar o resultado na descrição do PR
- [X] T032 Listar na descrição do PR os documentos que citam o ADR-031 e o ADR-019 (AGENTS.md, Documentos, regra 6), confirmar que o gateway local (infra/compose/gateway/nginx.conf) não expõe `/auth/service-tokens` nem as rotas internas (FR-014), e apontar que a TASK-USER-034 segue responsável pelo envio do token pelos chamadores, inclusive o `auth-api` (pesquisa, R7)

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências
- **Base (Fase 2)**: depende de T001; BLOQUEIA todas as histórias
- **US1 (Fase 3)** e **US2 (Fase 4)**: dependem da Base. A US2 não depende da US1 para os testes, que usam tokens de teste, mas o caso de ponta a ponta de T021 precisa de T019
- **US3 (Fase 5)**: depende da US1 (cadastro e emissão) e da Base (chaves)
- **Acabamento (Fase 6)**: depende das histórias concluídas

### Dentro de cada história

- Testes escritos e falhando antes da implementação
- Domínio e cadastro antes do caso de uso; caso de uso antes da rota
- `routes/auth.py` é alterado por T019 e T025: faça os dois em sequência, nunca em paralelo

### Oportunidades de paralelismo

- T002 e T003, depois de T001
- T005, T007 e T010, cada um depois da sua implementação, em arquivos diferentes
- Na US1: T011, T012, T013 e T014 juntos; T017 em paralelo com T015 e T016
- US1 e US2 podem seguir em paralelo depois da Base, com uma pessoa em cada, respeitando a ordem de T019 e T025 no mesmo arquivo

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Testes da US1, juntos:
Tarefa: "T011 Testes de contrato de issueServiceToken em services/auth-api/tests/contract/test_auth_service_token_contract.py"
Tarefa: "T012 Testes unitários do cadastro em services/auth-api/tests/unit/test_ServiceClientRegistry.py"
Tarefa: "T013 Testes unitários da emissão em services/auth-api/tests/unit/test_ServiceTokenService.py"
Tarefa: "T014 Teste de contrato de getJwks em services/auth-api/tests/contract/test_auth_signing_keys_contract.py"

# Schema em paralelo com o cadastro:
Tarefa: "T017 Schema ServiceTokenRequest em services/auth-api/src/auth_api/api/schemas/auth.py"
Tarefa: "T015 Cadastro em services/auth-api/src/auth_api/application/service_client_registry.py"
```

---

## Estratégia de implementação

### MVP primeiro (US1)

1. Fase 1 e Fase 2
2. Fase 3 (US1): a emissão já destrava os critérios 2 e 3 da TASK-USER-034, porque o `users-api` e o `files-api` já conferem o token
3. **Parar e validar**: T011 a T014 verdes

### Entrega incremental

1. Base → US1 (emissão) → validar
2. US2 (rotas internas da Auth API) → validar
3. US3 (rotação e troca) → validar
4. Acabamento → PR pronto para revisão do QA

## Observações

- O commit de cada etapa do `/speckit-implement` é feito pelo gancho `sura.commit`
- Uma dúvida durante a implementação vai ao Tech Lead como proposta de ajuste do `plan.md` (ADR-039, item 4)
- Não mude o contrato sem alterar o `plan.md` e o `spec.md` na mesma branch
