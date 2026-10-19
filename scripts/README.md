# SCRIPTS

## Script de bootstrap do admin

O script operacional para criar o primeiro administrador fica em `scripts/create_admin_user.py` e carrega automaticamente o arquivo `infra/compose/.env`.

O script grava somente a credencial (hash da senha e roles) no banco da Auth API. O e-mail e a situacao ficam no Servico de Usuarios, onde o usuario com o mesmo identificador precisa existir (ADR-025, TASK-AUTH-030).

Variaveis usadas:

- `DATABASE_URL`: conexao com o banco onde a credencial sera criada.
- `AUTH_DEV_USER_PASSWORD`: senha em texto puro que sera convertida usando o `PasswordService` do Auth-api.
- `AUTH_DEV_USER_ID`: opcional, identificador do usuario no Servico de Usuarios. Se vazio, o padrao do servico e `user-1`, o dos exemplos do contrato.
- `AUTH_DEV_USER_ROLES`: opcional. O script sempre garante a role `admin`; roles adicionais sao preservadas.

Execucao:

```bash
python scripts/create_admin_user.py
```

Comportamento:

- Se a credencial do identificador ainda nao existir, cria exatamente uma diretamente no banco.
- Se ela ja existir, nao duplica o registro e informa isso claramente na saida.
- O script nao depende de rota HTTP, token, sessao ou permissao previa.

## Verificação das permissões de Estrutura Organizacional

O script `scripts/verificar_permissoes_estrutura.py` repete, contra a Auth API e o Serviço de Usuários reais, os critérios de permissão (HTTP 403) da [TASK-ORG-002](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-002-controle-otimista-e-vinculo-de-setores.md) e da [TASK-ORG-004](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-004-catalogo-de-cargos-em-rota-propria.md). Esses critérios foram levados para a [TASK-AUTH-018](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), e o [HLD geral, seção 5.4](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços), não aceita resultado contra mock como prova de integração.

Cadeia exercitada: `org-api` → Auth API (`GET /api/v1/auth/me/permissions`) → Serviço de Usuários (`getUserAuthorization`), com o cache de autorização no Redis.

Para cada cenário, o script:

1. deixa o usuário de teste só com o perfil `verificacao-estrutura`, com as permissões do cenário;
2. invalida o cache de autorização da Auth API (`invalidateAuthorizationCache`);
3. chama a operação do `org-api` e confere o status e, no 403, o `FORBIDDEN` com `details.requiredPermission`.

No fim, devolve os perfis originais do usuário e apaga o perfil de verificação, mesmo quando um cenário falha.

Antes dos cenários, o catálogo `structures` é registrado pela operação real `registerPermissionCatalog`. Ainda não existe operação HTTP para manter perfis, por isso a troca de perfis é feita direto no banco do Serviço de Usuários. Use o script **somente no ambiente local**.

Pré-requisitos: Auth API com `AUTHORIZATION_CACHE_BACKEND=redis` e `USERS_API_BASE_URL` apontando para o Serviço de Usuários real, Serviço de Usuários com a carga local (`dev-user-local`) e `org-api` com `AUTH_API_BASE_URL` apontando para a Auth API real. O pacote `psycopg` precisa estar instalado no Python que executa o script.

Variáveis usadas (os padrões são os do Docker Compose local):

| Variável | Padrão | Uso |
| --- | --- | --- |
| `VERIF_AUTH_URL` | `http://localhost:8000/api/v1` | Auth API |
| `VERIF_USERS_URL` | `http://localhost:8020/api/v1` | Serviço de Usuários |
| `VERIF_ORG_URL` | `http://localhost:8080/api/v1` | `org-api`, pelo ponto de entrada único |
| `VERIF_USERS_DATABASE_URL` | montada com `USUARIOS_DB_PASSWORD` | banco do Serviço de Usuários |
| `VERIF_USER_ID` | `dev-user-local` | usuário de teste |
| `VERIF_EMAIL` | `admin@sura.local` | login do usuário de teste |
| `VERIF_PASSWORD` | `AUTH_DEV_USER_PASSWORD` | senha do usuário de teste |

Execução:

```bash
python scripts/verificar_permissoes_estrutura.py
```

A saída lista cada cenário como `ok` ou `FALHOU`, com o esperado e o obtido nas falhas. O código de saída é `0` quando todos passam e `1` quando algum falha. Um cenário que depende de uma permissão que o catálogo do Serviço de Usuários recusa aparece como `FALHOU` com `nao executado`.
