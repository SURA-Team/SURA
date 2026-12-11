# Guia de validação: Limite de requisições entre gateway e Auth API

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Modelo de dados**: [data-model.md](data-model.md)

Roteiro para provar, de ponta a ponta, os cenários de aceite. Cada bloco aponta a história e os cenários que cobre. Os testes automatizados de cada cenário ficam no `tasks.md`; este guia é a verificação manual e a da homologação.

## Pré-requisitos

- O ambiente local do [README da raiz](../../README.md), com o Docker Compose de `infra/compose/` (ADR-022): `postgres`, `redis`, `mailpit`, `toxiproxy`, `auth-api` e `gateway`.
- Um usuário ativo de teste com senha conhecida. Use o administrador inicial ou um convite concluído, conforme o README da `auth-api`.
- `curl` e acesso ao Mailpit (`http://localhost:8025`).
- Para a história 3 e a conferência na nuvem: o ambiente de homologação com o gateway de API e o WAF da TASK-INFRA-009 e o Redis da TASK-INFRA-002.

Nos exemplos, `GW=http://localhost:8080/api/v1` é o gateway local, e `API=http://localhost:8000/api/v1` é a Auth API direta. Confira as portas no `docker-compose.yml`.

## Testes automatizados

```bash
python -m ruff check services/auth-api/src services/auth-api/tests
python -m pytest services/auth-api
# Integração com Redis real e descartável (R10 da pesquisa):
AUTH_TEST_REDIS_URL=redis://127.0.0.1:6379/15 python -m pytest services/auth-api/tests/integration
```

Resultado esperado: tudo verde; os testes de integração rodam, sem ser pulados, quando `AUTH_TEST_REDIS_URL` está definida.

## 1. Bloqueio por identidade (história 1)

1. **Contagem e bloqueio (cenários 1 e 2):** faça 5 logins com senha errada para o usuário de teste, por `$GW/auth/login`, trocando o `deviceIdentifier`. Antes de cada nova tentativa, espere 61 segundos ou use origens diferentes, para não esbarrar no limite por rota de 5 em 60 segundos. As 5 respostas são 401 `AUTH_LOGIN_FAILED`. A sexta, mesmo com a senha certa, é 429 `AUTH_RATE_LIMIT_EXCEEDED`, com `Retry-After` de no máximo 300.
2. **Fim pela espera (cenário 4):** passados os segundos do `Retry-After`, o login com a senha certa é 200. Na auditoria (saída da `auth-api`), aparecem `loginBlocked` e, nessa tentativa, `loginUnblocked` com `reason: expired`.
3. **Conta inexistente (cenário 5):** repita o passo 1 com um e-mail não cadastrado. As respostas, os códigos e o `Retry-After` são iguais aos da conta existente, e o Mailpit não recebe e-mail (cenário 12).
4. **Zeramento pelo sucesso (cenário 6):** 4 falhas, 1 sucesso e mais 4 falhas não bloqueiam.
5. **Zeramento por tempo (cenário 7):** 4 falhas, 15 minutos de espera e mais 1 falha não bloqueiam. No Redis, `TTL auth-api:login-failures:<fp>` mostra a expiração de 900 segundos.
6. **Redefinição encerra o bloqueio (cenários 8 e 9):** bloqueie a conta. Solicite a redefinição e erre o código uma vez: o login continua 429. Conclua a redefinição com o código do Mailpit: o login com a nova senha é 200, e a auditoria mostra `loginUnblocked` com `reason: passwordReset`.
7. **E-mail de aviso (cenários 10 e 11):** no primeiro bloqueio, o Mailpit recebe 1 e-mail com a orientação para redefinir a senha, sem senha, token nem código. Bloqueie de novo em menos de 1 hora: nenhum e-mail novo.
8. **Duas instâncias (cenário 3):** suba uma segunda Auth API apontando para o mesmo Redis, por exemplo outro `uvicorn` na porta 8001 com as mesmas variáveis. Alterne as 5 falhas entre as portas 8000 e 8001: o bloqueio começa na quinta, como com uma instância só.

## 2. Origem real e chaves protegidas (história 2)

1. **Duas origens pelo gateway (cenário 1):** com `TRUSTED_PROXY_CIDRS` igual ao IP fixo do contêiner `gateway`, esgote o limite de login de uma conta a partir de uma origem. Uma requisição da mesma conta vinda de outro endereço não recebe o 429 por rota. Use outro contêiner na rede do Compose ou outra máquina na mesma rede.
2. **Cabeçalho forjado (cenário 2):** chame `$API/auth/login` direto, com `X-Forwarded-For: 203.0.113.9`, várias vezes. O limite conta pelo endereço da conexão, e a auditoria registra esse endereço, não o `203.0.113.9`.
3. **Chaves sem dado pessoal (cenário 3):** depois dos testes, rode `redis-cli --scan --pattern 'auth-api:*'`. Nenhuma chave contém `@`, e-mail, token ou senha (SC-004).

## 3. Limite por origem no gateway (história 3, só na nuvem)

1. **Excesso recusado no gateway (cenário 1):** em homologação, com a regra do WAF em modo de bloqueio, gere a partir de um IP só mais requisições que o limite por origem em 5 minutos. As excedentes recebem 429 com o corpo de `RateLimitExceeded`, e o registro de acesso da Auth API não mostra essas requisições (SC-006).
2. **Sem identidade (cenário 2):** confira no Terraform que a regra agrega só pelo IP, sem e-mail, token ou corpo.
3. **Ambientes independentes (cenário 3):** mude o limite da variável de homologação e aplique. O WAF de desenvolvimento e o de produção continuam com o valor anterior.

## 4. Várias instâncias e Redis indisponível (história 4)

1. **Contador compartilhado (cenário 1):** como no passo 8 do bloco 1, para o limite por rota da renovação.
2. **Redis fora (cenário 2):** pelo Toxiproxy, ou com `docker compose stop redis`, derrube o Redis. Login, renovação e as rotas de recuperação respondem 503 `AUTH_RATE_LIMIT_UNAVAILABLE`, e nada é executado (SC-003). Religue o Redis: as rotas voltam a funcionar.
3. **Código esgotado (cenário 3):** erre o código de recuperação 5 vezes. A sexta é 400 `PASSWORD_CODE_ATTEMPTS_EXCEEDED`, distinta do 429 da rota.

## O que vai na descrição do PR

O resultado dos blocos 3 e 4 na homologação na nuvem e a confirmação visual do e-mail no Mailpit, conforme o princípio VI da constituição e a regra 9 da seção "Spec-Driven Development" do `AGENTS.md`.
