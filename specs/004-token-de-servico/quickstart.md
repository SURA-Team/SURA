# Guia de validação: Token de serviço nas rotas internas da Auth API

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-11-27

Roteiro para conferir a entrega de ponta a ponta. Os campos e as respostas estão no [Contrato OpenAPI de Autenticação e Acessos](../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), e as configurações, no [modelo de dados](data-model.md).

## Pré-requisitos

- Python 3.12 e as dependências do `auth-api` instaladas (`README.md` da raiz).
- Nenhuma conta no provedor de nuvem: em `local`, `test` e `development` as chaves e os hashes vêm de arquivo não versionado.

## 1. Testes automatizados

```bash
python -m ruff check services/auth-api/src services/auth-api/tests
python -m pytest services/auth-api
python -m pytest packages/python/sura-common
```

Resultado esperado: tudo verde, inclusive os testes de contrato da emissão, das quatro rotas internas e da lista de `x-sura-consumidor`.

## 2. Validação manual com o token exigido

Use `SURA_ENV=development`, que exige o token de serviço como homologação e produção (ADR-031) e aceita chaves em arquivo.

1. Gere, fora do repositório, os dois pares de chaves (access token e token de serviço) e um segredo para o `usuarios`:

   ```bash
   openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out ~/sura-chaves/access.pem
   openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out ~/sura-chaves/servico.pem
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

2. Calcule o hash do segredo e grave o arquivo de hashes fora do repositório:

   ```bash
   python -c "import hashlib,sys; print(hashlib.sha256(sys.argv[1].encode()).hexdigest())" "<segredo>"
   # ~/sura-chaves/hashes.json
   # {"usuarios": ["<hash>"]}
   ```

3. Suba o `auth-api` com `SURA_ENV=development`, `JWT_PRIVATE_KEY_FILE`, `SERVICE_TOKEN_PRIVATE_KEY_FILE` e `SERVICE_CLIENT_SECRET_HASHES_FILE` apontando para esses arquivos, pelo comando do `README.md` da raiz.

4. Confira as respostas:

   | Passo | Chamada | Esperado |
   | --- | --- | --- |
   | Emissão | `POST /api/v1/auth/service-tokens` com `serviceId: usuarios`, o segredo e `audience: autenticacao-e-acessos` | 200 com `serviceToken`, `tokenType: Bearer` e `expiresIn: 900` |
   | Segredo errado | o mesmo pedido com outro segredo | 401 `AUTH_SERVICE_TOKEN_FAILED` e evento `serviceTokenDenied` no log de auditoria, sem o segredo |
   | Serviço não cadastrado | `serviceId: inexistente` | 401 `AUTH_SERVICE_TOKEN_FAILED`, igual ao anterior |
   | Destino não cadastrado | `audience: sura` | 400 `VALIDATION_ERROR` |
   | Chaves | `GET /api/v1/.well-known/jwks.json` | Duas chaves, e o `kid` do cabeçalho do token emitido é uma delas, diferente do `kid` do access token |
   | Rota interna sem token | `POST /api/v1/auth/authorization-cache/invalidations` com `{"all": true}` | 401 `AUTH_ACCESS_TOKEN_FAILED`, não 404 |
   | Rota interna com token | a mesma chamada com `Authorization: Bearer <serviceToken>` | 204 (ou 503 sem Redis, que já é a regra da operação) |
   | Serviço não autorizado | token emitido para `arquivos` (com hash próprio no arquivo) e `audience: autenticacao-e-acessos` | 403 `FORBIDDEN` |
   | Access token no lugar | `Authorization: Bearer <accessToken>` de um login | 401 `AUTH_ACCESS_TOKEN_FAILED` |

5. Confira no log que nenhum segredo, hash, chave privada ou token completo aparece.

## 3. Rotação da chave e troca do segredo

- **Chave:** acrescente a chave pública anterior em `SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES`, troque `SERVICE_TOKEN_PRIVATE_KEY_FILE` por um par novo e reinicie. O JWK Set traz as duas chaves de serviço, o token antigo continua aceito até expirar, e um login feito antes da troca continua válido.
- **Segredo:** acrescente o hash de um segredo novo ao lado do atual e reinicie: os dois segredos obtêm token. Retire o hash antigo e reinicie: o segredo antigo recebe 401 `AUTH_SERVICE_TOKEN_FAILED`.

## 4. Ambientes sem exigência

Com `SURA_ENV=local` ou `test`, as quatro rotas internas respondem normalmente sem token, como hoje.
