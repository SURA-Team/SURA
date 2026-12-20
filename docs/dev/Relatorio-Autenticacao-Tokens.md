# Relatório da autenticação atual

## 1. Resumo geral

A autenticação atual existe principalmente como código de aplicação no serviço `services/auth-api`, mas ainda não está exposta como API HTTP pública. O backend tem um `AuthService` com fluxos de `login` e `refresh`, um `JwtTokenService` para gerar access token e refresh token, e um `PasswordService` para bcrypt.

Hoje, a aplicação FastAPI expõe apenas `GET /health`. Não há rota HTTP de login, refresh, logout, validação de usuário autenticado ou middleware global de autenticação no código fonte atual da branch `feature/renovacao-de-token`.

No frontend, não há tela de login, cliente HTTP, interceptor, armazenamento de token ou tratamento de erro `401`. O app React atual apenas mostra informações de configuração, incluindo a URL base da API.

## 2. Arquivos encontrados

- `services/auth-api/src/auth_api/main.py`: cria o app FastAPI e registra apenas o endpoint `GET /health`.
- `services/auth-api/src/auth_api/application/auth_service.py`: contém o caso de uso `AuthService`, com os métodos `login()` e `refresh()`.
- `services/auth-api/src/auth_api/application/token_service.py`: contém `JwtTokenService`, responsável por gerar access token e refresh token e validar refresh token.
- `services/auth-api/src/auth_api/application/password_service.py`: contém `PasswordService`, responsável por gerar e validar hash bcrypt de senha.
- `services/auth-api/src/auth_api/domain/user.py`: contém a entidade `User` e o enum `UserStatus`.
- `services/auth-api/src/auth_api/api/routes/__init__.py`: existe, mas não registra rotas de autenticação.
- `services/auth-api/src/auth_api/api/schemas/__init__.py`: existe, mas não define schemas HTTP de login, refresh ou logout.
- `services/auth-api/tests/unit/test_AuthServiceRefreshToken.py`: testa o comportamento esperado de login e refresh no `AuthService`.
- `services/auth-api/tests/unit/test_JwtTokenServiceRefreshToken.py`: testa geração, validade, vínculo e revogação lógica do refresh token.
- `services/auth-api/tests/contract/test_health_contract.py`: testa apenas o contrato HTTP de `GET /health`.
- `docs/dev/Contratos de API/auth-api-refresh-token.openapi.yaml`: contrato documental para `POST /auth/refresh`; ainda não existe implementação HTTP equivalente no backend.
- `apps/web/src/App.tsx`: app React atual, sem fluxo real de autenticação.
- `apps/web/.env.example`: define `VITE_API_BASE_URL`.
- `infra/compose/.env.example`: define variáveis como `JWT_SECRET` e `REFRESH_SECRET`.
- `infra/compose/docker-compose.yml`: sobe Postgres, Redis, `auth-api` e `web`, e injeta `DATABASE_URL`, `REDIS_URL` e variáveis do `.env` nos containers.
- `services/auth-api/pyproject.toml`: lista dependências do auth-api, incluindo `bcrypt`, `fastapi`, `uvicorn` e `sura-common`.

## 3. Fluxo atual de login

O login existe somente como método de aplicação em `AuthService.login()` no arquivo `services/auth-api/src/auth_api/application/auth_service.py`.

Passo a passo atual:

1. Recebe `email` e `password`.
2. Normaliza o e-mail com `strip().lower()`.
3. Rejeita e-mail vazio.
4. Rejeita senha vazia ou composta só por espaços.
5. Busca usuário por e-mail usando o port interno `UserRepository.get_by_email()`.
6. Se o usuário não existir, retorna erro neutro `AUTH_LOGIN_FAILED`.
7. Se o usuário não estiver com `UserStatus.ACTIVE`, retorna erro neutro.
8. Valida senha com `PasswordService.verify_password()`.
9. Se a senha for inválida, retorna erro neutro.
10. Se tudo passar, retorna resposta padronizada com:
    - `access_token`
    - `refresh_token`
    - `token_type = "Bearer"`
    - `expires_in = 900`
    - dados mínimos do usuário (`id`, `email`)

Ponto importante: não existe endpoint HTTP de login. Não há `POST /auth/login` no `main.py` nem em arquivos de rota.

## 4. Fluxo atual de validação do usuário autenticado

Não existe fluxo implementado para validar usuário autenticado via access token.

O que existe:

- `JwtTokenService.generate_access_token()` gera um JWT.
- Não existe método público equivalente a `validate_access_token()`.
- Não existe dependência FastAPI como `get_current_user`.
- Não existe uso de `Authorization: Bearer`.
- Não existe `HTTPBearer`, `OAuth2PasswordBearer`, middleware ou guard.
- Não há endpoints protegidos.

Na prática, o backend ainda não valida usuário autenticado em requisições HTTP.

## 5. Fluxo atual de expiração do access token

O access token é gerado com expiração, mas a expiração ainda não é validada em nenhum ponto do backend.

No arquivo `services/auth-api/src/auth_api/application/token_service.py`, `JwtTokenService` define por padrão:

- `algorithm = "HS256"`
- `access_token_ttl_minutes = 15`
- `refresh_token_ttl_hours = 1`

O método `generate_access_token()` monta um JWT manualmente com:

- header:
  - `alg`
  - `typ = "JWT"`
- payload:
  - `sub`: `user.user_id`
  - `roles`: lista de roles do usuário
  - `iat`: timestamp de emissão
  - `exp`: timestamp de expiração

A expiração é colocada no claim `exp`, mas não há código que leia esse claim depois. Portanto, quando o access token expira, o comportamento HTTP atual ainda não existe. Não há retorno `401`, mensagem de token expirado, refresh automático ou logout por expiração.

## 6. Situação atual do refresh token

Existe refresh token no `JwtTokenService`, mas ainda sem endpoint HTTP implementado.

Geração atual:

- Arquivo: `services/auth-api/src/auth_api/application/token_service.py`.
- Método: `JwtTokenService.generate_refresh_token()`.
- Validade padrão: 1 hora.
- O token é formado por payload em base64url mais assinatura HMAC SHA-256.
- O payload carrega:
  - `token_id`
  - `user_id`
  - `session_id`
  - `access_context`
  - `iat`
  - `exp`

Persistência atual:

- O valor bruto do refresh token não é salvo no registro.
- É salvo apenas `tokenHash`, usando SHA-256.
- O serviço mantém uma lista em memória: `_saved_refresh_token_records`.
- Opcionalmente, chama um repositório externo via `RefreshTokenRepository.save(record)`.
- O contrato do repositório atual só tem `save()`. Não há port completo para buscar por hash, revogar, listar por sessão ou persistir em banco real.

Campos salvos no registro:

- `refreshTokenId`
- `userId`
- `userEmail`
- `userStatus`
- `userRoles`
- `sessionId`
- `issuedAt`
- `expiresAt`
- `tokenHash`
- `accessContext`, quando informado

Validação atual:

- Método: `JwtTokenService.validate_refresh_token()`.
- Valida formato do token.
- Valida assinatura.
- Procura o registro pelo hash.
- Rejeita se expirou.
- Rejeita se tiver `revokedAt`, `revoked_at` ou `status` igual a `REVOKED` ou `REVOGADO`.
- Compara `token_id`, `user_id`, `session_id` e `access_context`.
- Reconstrói um `User` mínimo a partir do registro.

Rotação:

- No código atual analisado, não há rotação de refresh token implementada por padrão.
- Após uma validação bem-sucedida, o serviço guarda o refresh token em `_last_validated_refresh_token_by_user`.
- Ao gerar refresh token novamente para o mesmo usuário, o serviço reutiliza o token validado se ele ainda não expirou e não foi revogado.

Endpoint:

- Existe contrato documental para `POST /auth/refresh` em `docs/dev/Contratos de API/auth-api-refresh-token.openapi.yaml`.
- Não existe rota FastAPI correspondente no código fonte atual.

Logout e invalidação:

- No código fonte atual desta branch, não existe endpoint nem service de logout.
- A validação de refresh token entende campos de revogação (`revokedAt`, `revoked_at`, `status`), mas não existe implementação concreta que grave essa revogação em banco ou exponha isso via API.

## 7. Situação atual no frontend

O frontend atual não implementa autenticação.

Arquivos analisados:

- `apps/web/src/App.tsx`
- `apps/web/src/main.tsx`
- `apps/web/package.json`
- `apps/web/.env.example`
- `apps/web/README.md`

Situação encontrada:

- Não existe tela de login.
- Não existe rota protegida.
- Não existe `axios` nas dependências.
- Não existe interceptor HTTP.
- Não existe wrapper de `fetch`.
- Não existe uso de `Authorization`.
- Não existe uso de `localStorage`.
- Não existe uso de `sessionStorage`.
- Não existe uso de cookies para autenticação.
- Não existe tratamento de erro `401`.
- Não existe tentativa de refresh automático.
- Não existe redirecionamento para login quando o token expira.

O arquivo `apps/web/src/App.tsx` apenas lê `VITE_API_BASE_URL` e mostra esse valor na tela.

## 8. Situação atual no backend

O backend atual expõe apenas:

- `GET /health`

Arquivo:

- `services/auth-api/src/auth_api/main.py`

Não existe:

- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- middleware global de autenticação
- dependência FastAPI para usuário autenticado
- validação de `Authorization: Bearer`
- proteção de rotas
- diferenciação HTTP entre token inválido, expirado e usuário sem permissão
- configuração explícita de CORS
- configuração de cookies de autenticação

As respostas dos services usam `sura_common.responses`, especialmente:

- `build_success_response()`
- `build_error_response()`

Mas essas respostas ainda não estão conectadas a controllers ou routes HTTP de autenticação.

## 9. Banco de dados e models relacionados

No código fonte atual, não foram encontrados:

- models ORM
- migrations
- Alembic
- SQLAlchemy
- Prisma
- repositórios concretos de usuário
- repositórios concretos de refresh token
- schema real de `Session`
- schema real de `RefreshToken`
- schema real de `AuditLog`
- tabela real de `LoginAttempt`

Existe apenas a entidade de domínio:

- `services/auth-api/src/auth_api/domain/user.py`
  - `User`
  - `UserStatus`

Existe documentação de modelo de dados em:

- `docs/dev/Documentação do Módulo/Módulo de Autenticação/Documento de Entidade e Relacionamento-20260330120034.md`

Essa documentação descreve entidades planejadas:

- `User`
- `Session`
- `RefreshToken`
- `LoginAttempt`
- `UserLock`
- `PasswordResetRequest`
- `AuditLog`
- `Role`
- `Permission`
- `UserRole`
- `RolePermission`

O Docker Compose sobe Postgres e define `DATABASE_URL`, mas o `auth-api` atual ainda não usa banco de dados no código.

## 10. Variáveis de ambiente relacionadas

Variáveis encontradas:

- `.env.example`
  - `SURA_ENV`
  - `SURA_LOG_LEVEL`
  - `SURA_CORRELATION_ID_HEADER`

- `infra/compose/.env.example`
  - `POSTGRES_DB`
  - `POSTGRES_USER`
  - `POSTGRES_PASSWORD`
  - `SURA_ENV`
  - `SURA_LOG_LEVEL`
  - `SURA_CORRELATION_ID_HEADER`
  - `REDIS_URL`
  - `JWT_SECRET`
  - `REFRESH_SECRET`
  - `VITE_APP_TITLE`
  - `VITE_API_BASE_URL`
  - `VITE_APP_ENV`

- `apps/web/.env.example`
  - `VITE_APP_TITLE`
  - `VITE_API_BASE_URL`
  - `VITE_APP_ENV`

- `infra/compose/docker-compose.yml`
  - monta `DATABASE_URL`
  - monta `REDIS_URL`
  - passa variáveis do `env_file`

Pontos importantes:

- `JWT_SECRET` e `REFRESH_SECRET` aparecem no `.env.example`, mas o código Python atual não carrega essas variáveis.
- `JwtTokenService` recebe `secret_key` por construtor.
- Não há `JWT_EXPIRES_IN`.
- Não há `REFRESH_EXPIRES_IN`.
- Não há loader central de configuração para tokens.
- Não há separação efetiva no código entre segredo de access token e segredo de refresh token.

## 11. Problemas, riscos e inconsistências

- O access token é gerado, mas não é validado em nenhum ponto.
- Não existe tratamento de token expirado.
- Não existe endpoint HTTP de login, refresh ou logout.
- Não existe middleware, guard ou dependência para proteger rotas.
- O refresh token é chamado de opaco em documentação/comentários, mas tecnicamente o payload é base64url decodificável e contém `user_id`, `session_id` e outros dados.
- O refresh token é assinado manualmente com HMAC usando `hashlib` e `hmac`, sem biblioteca JWT consolidada para validação completa.
- A implementação de JWT de access token também é manual.
- Não existe validação de `iss`, `aud`, `nbf` ou tipo de token.
- O `RefreshTokenRepository` atual só define `save()`, então ainda não cobre as operações necessárias para renovação por refresh e logout, como buscar por hash e revogar.
- A busca no repositório externo depende de um atributo chamado `SavedRecords`, o que parece acoplamento com testes.
- A persistência real de refresh token ainda não existe.
- Os registros em memória somem ao reiniciar a aplicação.
- `JWT_SECRET` e `REFRESH_SECRET` existem no `.env.example`, mas não são lidos pelo código.
- A rota documental `POST /auth/refresh` diz que o refresh token só deve ser retornado quando houver rotação, mas `AuthService.refresh()` usa `_build_success_token_response()` e sempre inclui `refresh_token`.
- Não há auditoria real para login, refresh, logout ou falhas.
- Não há rate limit no refresh, apesar da documentação citar Redis.
- Não há diferenciação clara, no HTTP, entre token inválido, expirado, revogado, usuário inativo e usuário bloqueado.
- Não há CORS configurado explicitamente no `auth-api`.
- Não há decisão implementada sobre cookies `httpOnly` versus armazenamento no frontend.
- Não há controle de sessão real, apesar de `session_id` existir no refresh token.
- Não existe detecção de reuse para refresh token rotacionado.
- Não existe `replacedByTokenId`, embora apareça como campo esperado na documentação de alto nível.

## 12. O que falta para implementar renovação por expiração/401

Tarefas necessárias no backend:

- Criar configuração central para JWT e refresh token.
- Ler `JWT_SECRET`, `REFRESH_SECRET`, TTLs e demais configs de ambiente.
- Implementar validação pública de access token.
- Criar dependência FastAPI para obter usuário autenticado.
- Criar endpoint `POST /auth/login`.
- Criar endpoint `POST /auth/refresh`.
- Definir request/response schemas reais para login e refresh.
- Ajustar o contrato de resposta do refresh para decidir se retorna ou não `refresh_token` em renovação simples.
- Criar repositório real de usuários.
- Criar repositório real de refresh tokens.
- Criar migrations/tabelas para `User`, `Session`, `RefreshToken` e auditoria, ou integrar com os modelos já definidos em outro serviço se eles existirem.
- Persistir refresh token por hash no banco.
- Implementar revogação de refresh token.
- Implementar logout de sessão.
- Implementar auditoria de sucesso e falha no refresh.
- Implementar rate limit usando Redis, se a regra continuar válida.
- Definir status HTTP e códigos de erro para token expirado, inválido, revogado e usuário bloqueado.

Tarefas necessárias no frontend:

- Criar tela ou fluxo de login.
- Criar cliente HTTP centralizado.
- Decidir entre `fetch` wrapper ou `axios`.
- Salvar access token e refresh token conforme decisão de segurança.
- Enviar `Authorization: Bearer <access_token>` nas rotas protegidas.
- Tratar `401`.
- Chamar `POST /auth/refresh` quando o access token expirar.
- Repetir a requisição original após refresh bem-sucedido.
- Redirecionar para login quando o refresh falhar.
- Implementar logout no cliente.
- Limpar tokens no logout ou falha definitiva de sessão.

Tarefas necessárias no banco:

- Criar modelo/tabela de refresh token.
- Criar modelo/tabela de sessão.
- Definir campos obrigatórios:
  - `refreshTokenId`
  - `userId`
  - `sessionId`
  - `tokenHash`
  - `issuedAt`
  - `expiresAt`
  - `revokedAt`
  - `status`
  - `replacedByTokenId`, se houver rotação
- Criar índices para busca por `tokenHash`, `userId` e `sessionId`.
- Garantir que token bruto nunca seja persistido.

## 13. Perguntas/decisões que precisamos tomar antes de implementar

- O frontend vai armazenar tokens em `localStorage`, `sessionStorage`, memória ou cookies `httpOnly`?
- O refresh token será enviado no body JSON ou em cookie seguro?
- Como implementar a renovação apenas como fallback após access token expirado ou HTTP 401 por token expirado, sem timer proativo?
- Como garantir que `/auth/refresh` retorne novo refresh token em toda renovação bem-sucedida?
- Como será implementada a rotação obrigatória do refresh token em todo refresh bem-sucedido, incluindo `replacedByTokenId` e detecção de reuse?
- Quando houver rotação, como detectar reuse e comprometer a sessão?
- Access token e refresh token usarão segredos diferentes?
- Vamos manter implementação manual de HMAC/JWT ou usar biblioteca como `PyJWT`/`python-jose`?
- O access token deve ter `iss` e `aud`?
- As roles no access token são suficientes ou também precisaremos de permissões (`perms`)?
- Qual será o formato final dos erros HTTP para token expirado, inválido e revogado?
- O refresh falho por usuário bloqueado deve retornar `401` ou `403`?
- O backend deve expor `POST /auth/logout` invalidando apenas a sessão atual ou todas as sessões?
- O controle de sessão será por dispositivo, navegador ou login?
- O Redis será obrigatório para rate limit de refresh desde a primeira versão?
- Onde a auditoria será persistida: logs estruturados, banco, fila ou serviço externo?
- Qual branch será a base para integrar logout, refresh e geração de token, já que hoje há trabalho paralelo em autenticação?
