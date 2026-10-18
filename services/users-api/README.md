# users-api — Serviço de Usuários

Serviço de Usuários do SURA. Nesta versão, expõe à Auth API as duas consultas da [TASK-USER-001](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-001-expor-consulta-de-usuario-para-a-auth-api.md), conforme o [ADR-025](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) e o [contrato OpenAPI de Usuários](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/usuarios.openapi.yaml).

## Rotas

| Operação | Rota |
| --- | --- |
| `findUserIdentityByEmail` | `GET /api/v1/users/identity?email=` |
| `getUserIdentity` | `GET /api/v1/users/{id}/identity` |
| Health check | `GET /health` |

As duas devolvem só `id`, `email` e `status`. O serviço não guarda nem recebe senha: a credencial fica na Auth API. O e-mail é gravado em minúsculas e comparado de forma exata. O log de acesso troca os valores da query string por `***`, para não gravar o e-mail.

As rotas não têm credencial: a autenticação entre serviços depende de ADR próprio, ainda não criado, e até lá o serviço não pode ser exposto fora do ambiente local.

## Como rodar

Na composição local, `users-api-init` aplica as migrations e a carga inicial e encerra; depois sobe o `users-api`, na porta `8020`, com o banco `sura_usuarios`.

Fora do Docker, da raiz do monorepo, com as variáveis de [`.env.example`](.env.example):

```bash
python -m pip install -e "packages/python/sura-common[dev]" -e "services/users-api[dev]"
python -m ruff check services/users-api/src services/users-api/tests services/users-api/alembic
python -m pytest services/users-api
cd services/users-api
alembic upgrade head
python -m users_api.seed_local
uvicorn users_api.main:app --port 8020
```

A carga inicial (`users_api.seed_local`) só roda com `SURA_ENV=local`, não fica nas migrations e não duplica usuários. Os dados são fictícios e cobrem todas as situações do `UserStatus`. Inclui o `dev-user-local` (`admin@sura.local`), o mesmo usuário de desenvolvimento da auth-api.

## Auth API: mock ou serviço real

Com a TASK-AUTH-029, e até a [TASK-AUTH-030](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-auth-030-separar-credencial-e-consultar-servico-de-usuarios.md), a auth-api consulta o mock do Serviço de Usuários pelo Toxiproxy (`USERS_API_BASE_URL=http://toxiproxy:8667`). Para apontá-la para este serviço, use `USERS_API_BASE_URL=http://users-api:8020/api/v1` dentro do Compose ou `http://localhost:8020/api/v1` fora dele.
