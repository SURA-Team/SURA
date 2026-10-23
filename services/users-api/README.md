# users-api — Serviço de Usuários

Serviço de Usuários do SURA. Nesta versão, expõe à Auth API as duas consultas da [TASK-USER-001](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-001-expor-consulta-de-usuario-para-a-auth-api.md), conforme o [ADR-025](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md); a Estrutura Organizacional, as consultas de vínculos e contagens da [TASK-USER-003](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md), conforme o [ADR-016](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md); e a base de perfis e permissões da [TASK-USER-004](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md), conforme o [ADR-007](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e o [ADR-030](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md). Todas seguem o [contrato OpenAPI de Usuários](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/usuarios.openapi.yaml).

## Rotas

| Operação | Rota | Quem chama |
| --- | --- | --- |
| `findUserIdentityByEmail` | `GET /api/v1/users/identity?email=` | Auth API |
| `getUserIdentity` | `GET /api/v1/users/{id}/identity` | Auth API |
| `getUserAuthorization` | `GET /api/v1/users/{id}/authorization` | Auth API |
| `registerPermissionCatalog` | `PUT /api/v1/permission-catalogs/{service}` | cada serviço |
| `listPropertyUserLinks` | `GET /api/v1/users/links?propertyId=&page=&pageSize=` | Estrutura Organizacional |
| `countPropertyUserLinks` | `GET /api/v1/users/link-counts?propertyId=` (repetido, até 100) | Estrutura Organizacional |
| `countSectorUserLinks` | `GET /api/v1/users/sector-link-counts?sectorId=&propertyId=` (cada um repetido, até 100) | Estrutura Organizacional |
| `listPropertyJobTitles` | `GET /api/v1/users/property-job-titles?propertyId=` (repetido, até 100) | Estrutura Organizacional |
| `listPropertyManagerCandidates` | `GET /api/v1/users/property-manager-candidates?query=&limit=` | Estrutura Organizacional |
| `transferUser` | `POST /api/v1/users/{id}/transfer` | aplicativo, pelo gateway |
| Health check | `GET /health` | — |

As consultas de identidade devolvem só `id`, `email` e `status`. O serviço não guarda nem recebe senha: a credencial fica na Auth API. O e-mail é gravado em minúsculas e comparado de forma exata. O log de acesso troca os valores da query string por `***`, para não gravar o e-mail.

`getUserAuthorization` devolve os perfis do usuário e a união das permissões deles; o `admin` recebe todas as permissões ativas, sem escopo. `registerPermissionCatalog` substitui o catálogo de um serviço: a permissão ausente é descontinuada, sai dos perfis e não volta; nesse caso, o registro só é concluído depois que a Auth API confirma `POST /auth/authorization-cache/invalidations` com `all: true` e, sem a confirmação, responde HTTP 503 sem mudar nada. Todo registro gera evento de auditoria em JSON na saída padrão. O perfil `admin` é criado pela migration.

As consultas de identidade não têm credencial: a autenticação entre serviços depende de ADR próprio, ainda não criado, e até lá o serviço não pode ser exposto fora do ambiente local.

`listPropertyManagerCandidates` ([TASK-USER-011](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-011-buscar-candidatos-a-responsavel-de-propriedade.md)) também não tem credencial. Devolve os usuários `active` cujos perfis concedem `structures.properties.manage`, com ou sem escopo, com o mesmo cálculo de `getUserAuthorization`: o `admin` entra quando a permissão está registrada, e permissão descontinuada não conta. O serviço busca `query` no nome ou no e-mail sem caixa e sem acento, ordena pelo nome sem acento, com desempate por `id`, e corta em `limit` (1 a 50, padrão 8). Usuário sem nome fica de fora, e `phone` nunca vem, porque o serviço não guarda telefone. Cada chamada grava uma linha de log em JSON com o `X-Correlation-ID` e a quantidade de itens, sem o texto buscado.

### Vínculos e contagens

São colaboradores da propriedade os usuários com vínculo oficial nela e situação `active`, `registration_pending` ou `blocked`, conforme a decisão de Eduardo Kipper de 2026-10-15. A lista e a contagem usam o mesmo critério, e propriedade sem colaboradores ou desconhecida devolve zero, e não erro. O colaborador que ainda não concluiu o autocadastro aparece sem `name`, no fim da lista.

A [TASK-USER-012](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-012-contar-vinculos-por-setor.md) acrescenta duas consultas com o mesmo critério de colaborador:

- `countSectorUserLinks` devolve um item por par setor e propriedade, sem repetição, na ordem dos setores e, em cada setor, na das propriedades, com `linkedUsersCount` (colaboradores) e `pendingInvitationsCount` (usuários em `invited` ou `invitation_expired` cujo vínculo indicado no convite está no par). Convites cancelados e usuários inativos não entram. Estrutura Organizacional a usa para recusar a retirada de setor do tipo de propriedade.
- `listPropertyJobTitles` devolve, por propriedade, os `jobTitleId` distintos dos colaboradores, em ordem crescente (por ponto de código, calculada no serviço, e não pela collation do banco), sem filtrar pela situação do cargo nem do setor.

Par ou propriedade sem vínculo, ou desconhecidos, devolvem zero ou lista vazia, e não erro.

As quatro exigem o Bearer de quem chama, repassado por Estrutura Organizacional, e a permissão `users.links.read`, resolvida pela Auth API (`GET /auth/me/permissions`, ADR-007) com timeout, retentativa e circuit breaker. Sem token, a resposta é 401; sem a permissão, 403 `FORBIDDEN`; com a Auth API fora do ar, 503 `SERVICE_UNAVAILABLE`. A falha da Auth API vai para o log em JSON, com o `X-Correlation-ID` recebido e sem o token.

Até a [TASK-AUTH-018](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), a auth-api não responde `getCurrentUserPermissions`, e no Compose essas rotas respondem 503.

### Transferência

`transferUser` (`POST /api/v1/users/{id}/transfer`, [TASK-USER-017](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-017-transferir-usuario.md)) troca o vínculo oficial pelo destino do corpo e devolve o usuário como no `getUser`. O vínculo vigente continua em `user_official_links`, um por usuário; o anterior vai para `user_official_link_history`, com `ended_at` e `ended_by`, na mesma transação.

- Exige `users.users.transfer`. Sem escopo, vale para qualquer destino; com `property` ou `sector`, a origem (vínculo atual) e o destino precisam estar na propriedade (ou na propriedade e no setor) de quem transfere, e o cargo de destino precisa estar abaixo do cargo dele na árvore de cargos. Quem não tem o `admin` só transfere quem está abaixo dele na árvore, e só quem tem o `admin` transfere um `admin` ou um usuário sem vínculo. Recusas respondem 403 `FORBIDDEN`.
- A árvore vem de `getJobTitleAncestors` do org-api (`GET /job-titles/{id}/ancestors`), pelo mesmo cliente da validação do vínculo; resposta inutilizável responde 503. A transferência do `admin` com a permissão sem escopo não a consulta.
- O destino é validado em Estrutura Organizacional pela mesma consulta do convite. Destino igual ao vínculo atual responde 409 `TRANSFER_SAME_DESTINATION`, sem histórico; convite pendente responde 409 `USER_INVALID_STATE`.
- Na troca de cargo, `roles` é obrigatório e substitui os perfis, mantendo o `admin` que o usuário já tenha; a lista vazia só é aceita para quem tem o `admin` (sem ele, 409 `USER_WITHOUT_ROLES`).
- Em toda transferência, o serviço chama `POST /auth/authorization-cache/invalidations` com o `userId` antes de confirmar a transação e, sem a confirmação, responde 503 sem mudar nada. Depois do commit, repete a chamada como melhor esforço: a falha só gera log.
- Cada transferência gera o evento de auditoria `UserTransferred`, com o vínculo anterior, o novo e, quando mudam, os perfis.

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

Os testes de integração contra PostgreSQL de verdade (`tests/integration`) aplicam as migrations e só rodam com `USERS_TEST_POSTGRES_URL` apontando para um banco vazio e descartável; sem a variável, aparecem como ignorados (`skipped`):

```bash
USERS_TEST_POSTGRES_URL=postgresql+psycopg://postgres:SENHA@127.0.0.1:5432/users_test \
    python -m pytest services/users-api/tests/integration
```

A carga inicial (`users_api.seed_local`) só roda com `SURA_ENV=local`, não fica nas migrations e não duplica registros. Os dados são fictícios e cobrem todas as situações do `UserStatus`. Inclui o `dev-user-local` (`admin@sura.local`), o mesmo usuário de desenvolvimento da auth-api, com o perfil `admin`. Na `property-1` há três colaboradores, e a `property-2` só tem convites, com contagem zero.

Para a busca de responsáveis de propriedade, a carga inclui a `user-8` (Ana Prado), ativa, com o perfil `gerente-de-propriedade`, que concede `structures.properties.manage` sem escopo, e a `user-9` (Mariana Souza), ativa, com o perfil `recepcao`, que não a concede. A carga não registra o catálogo de Estrutura Organizacional, para não descontinuar as demais permissões `structures.*`. Se `structures.properties.manage` ainda não estiver registrada, a carga grava o resto, pula só a concessão, avisa para rodar antes o registro do catálogo de Estrutura Organizacional (TASK-ORG-020) e termina com sucesso, para não derrubar o `users-api-init`. Depois do registro, repetir a carga completa a concessão.

## Auth API: mock ou serviço real

Desde a [TASK-AUTH-030](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-auth-030-separar-credencial-e-consultar-servico-de-usuarios.md), a auth-api não guarda e-mail nem situação: lê os dois deste serviço no login, em cada renovação e na redefinição de senha, e responde HTTP 503 quando ele não responde. No Compose, ela consulta por padrão o mock pelo Toxiproxy, que devolve sempre o `user-1` dos exemplos do contrato.

Para usar este serviço real no Compose, defina no `infra/compose/.env`:

```text
AUTH_USERS_API_BASE_URL=http://users-api:8020/api/v1
AUTH_DEV_USER_ENABLED=true
AUTH_DEV_USER_ID=dev-user-local
```

e entre com `admin@sura.local` e a `AUTH_DEV_USER_PASSWORD`. Fora do Docker, use `USERS_API_BASE_URL=http://localhost:8020/api/v1`.
