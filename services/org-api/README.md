# org-api — Estrutura Organizacional

Serviço de Estrutura Organizacional do SURA. Nesta versão, ele implementa o cadastro e a manutenção de propriedades da [TASK-ORG-008](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md), conforme a [FEAT-ORG-001](https://github.com/SURA-Team/docs-sura/blob/main/docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md) e o [contrato OpenAPI de Estrutura Organizacional](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml). Também implementa o catálogo de cargos em rota própria da [TASK-ORG-004](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-004-catalogo-de-cargos-em-rota-propria.md), conforme o [ADR-020](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md).

## Rotas

| Operação | Rota |
| --- | --- |
| `listProperties` | `GET /api/v1/properties` |
| `createProperty` | `POST /api/v1/properties` |
| `getProperty` | `GET /api/v1/properties/{id}` |
| `updateProperty` | `PUT /api/v1/properties/{id}` |
| `inactivateProperty` | `POST /api/v1/properties/{id}/inactivate` |
| `listJobTitles` | `GET /api/v1/job-titles` |
| `createJobTitle` | `POST /api/v1/job-titles` |
| `getJobTitle` | `GET /api/v1/job-titles/{id}` |
| `updateJobTitle` | `PUT /api/v1/job-titles/{id}` |
| `deleteJobTitle` | `DELETE /api/v1/job-titles/{id}` |
| `activateJobTitle` | `POST /api/v1/job-titles/{id}/activate` |
| `inactivateJobTitle` | `POST /api/v1/job-titles/{id}/inactivate` |
| Health check | `GET /health` |

O tipo da propriedade (`type`) é informado só no cadastro. A edição usa o `PropertyUpdateInput` do contrato, sem `type`, e responde HTTP 400 com `VALIDATION_ERROR` no campo `type` quando ele é enviado, porque o [ADR-017](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) torna o tipo imutável.

A listagem não devolve as propriedades inativas e aceita `pageSize` até 100, como o contrato. O filtro `status`, a busca e a ordenação (`search`, `type`, `region`, `sortBy` e `sortOrder`) são a TASK-ORG-011 e, até lá, respondem HTTP 400.

## Catálogo de cargos

O catálogo é único em todo o SURA: o cargo não pertence a um setor, e os setores o escolhem no catálogo. O termo `role` fica reservado ao papel de autorização, e o cargo usa `jobTitle` (ADR-020). Por isso `GET /roles` não existe e responde HTTP 404.

- **Cadastro e edição:** o corpo (`JobTitleInput`) tem só `name` e `description`. `code` e `status` são recusados com HTTP 400 em `VALIDATION_ERROR`, porque o código é gerado pelo sistema e a situação muda por rotas próprias. O cargo nasce ativo.
- **Nome único:** o nome é único em todo o catálogo, sem diferenciar caixa, acentos nem espaços repetidos. Nome repetido responde HTTP 409 com `JOB_TITLE_ALREADY_EXISTS`. A unicidade também vale no banco (coluna `name_key`), o que cobre cadastros simultâneos.
- **Código:** `CAR-NNNN`, gerado por uma `SEQUENCE` do PostgreSQL (`job_titles_code_seq`). Um número consumido nunca volta, mesmo que o cadastro falhe, e um nome repetido recusado antes de gravar não gasta número. Sem PostgreSQL (backend em memória), um contador do processo faz esse papel.
- **Listagem:** paginada por `page` e `pageSize` (até 100), com `search` por trecho do nome sem diferenciar caixa, `sortBy` (`name` ou `createdAt`, padrão `name`), `sortOrder` (`asc` ou `desc`) e `status`. Sem `status`, os cargos inativos não aparecem; com `status=inactive`, só eles aparecem. Parâmetro desconhecido ou inválido responde HTTP 400.
- **Situação:** ativar um cargo ativo e inativar um inativo respondem HTTP 409 (`JOB_TITLE_ALREADY_ACTIVE` e `JOB_TITLE_ALREADY_INACTIVE`).
- **Exclusão:** HTTP 204 sem corpo, só para cargo que nunca entrou em uso. Um cargo em uso responde HTTP 409 com `JOB_TITLE_IN_USE`, e a saída é inativá-lo.

Permissões (ADR-007): `structures.jobTitles.read` para consultar, `structures.jobTitles.create` para cadastrar, `structures.jobTitles.update` para editar, ativar e inativar, e `structures.jobTitles.delete` para excluir. Sem a permissão, a resposta é HTTP 403 com `details.requiredPermission`.

## Como rodar

Da raiz do monorepo:

```bash
python -m pip install -e "packages/python/sura-common[dev]" -e "services/org-api[dev]"
python -m ruff check services/org-api/src services/org-api/tests services/org-api/alembic
python -m pytest services/org-api
uvicorn org_api.main:app --port 8010
```

Com PostgreSQL, defina `ORG_REPOSITORY_BACKEND=postgres` e `DATABASE_URL`, e aplique as migrations de dentro de `services/org-api`:

```bash
alembic upgrade head
```

As variáveis estão em [`.env.example`](.env.example).

Os testes de integração contra PostgreSQL de verdade (a sequência do código do cargo e a migration) só rodam com `ORG_TEST_POSTGRES_URL` apontando para um banco vazio e descartável, porque o SQLite dos testes unitários não tem `SEQUENCE`:

```bash
ORG_TEST_POSTGRES_URL=postgresql+psycopg://postgres:SENHA@127.0.0.1:5432/org_test \
    python -m pytest services/org-api/tests/integration
```

Sem a variável, esses testes aparecem como ignorados (`skipped`).

## Auditoria

Cadastro, edição e inativação de propriedade, e as cinco operações de cargo (`JobTitleCreated`, `JobTitleUpdated`, `JobTitleActivated`, `JobTitleInactivated` e `JobTitleDeleted`), emitem um evento da categoria "Alterações de cadastro" do [ADR-008](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) como uma linha JSON na saída padrão, pelo logger `org_api.audit`, com `sura_common.logging`. O evento não é gravado no banco: o ADR-008 rejeita a tabela de auditoria no PostgreSQL, e o [ADR-029](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md) confirma que a trilha vai para a saída do processo. O histórico funcional do ADR-029 não faz parte desta versão.

Exemplo de evento:

```json
{"timestamp": "2026-10-08T12:00:00+00:00", "level": "INFO", "service": "org-api", "env": "local", "message": "Evento de auditoria", "eventType": "audit", "auditEventId": "audit-…", "category": "registration_changes", "action": "PropertyCreated", "resourceType": "property", "resourceId": "property-…", "userId": "user-1", "result": "success", "correlationId": "…", "occurredAt": "2026-10-08T12:00:00+00:00"}
```

## Dependências de outros serviços

| Dependência | Uso | Situação |
| --- | --- | --- |
| Auth API | `GET /auth/me/permissions` (`getCurrentUserPermissions`), com o access token recebido, para resolver as permissões (ADR-007). Variáveis `AUTH_API_*` | A operação está no contrato de Autenticação e Acessos, mas ainda não está implementada no `auth-api`. Indisponível, a operação responde HTTP 503 com `AUTH_PERMISSION_RESOLUTION_UNAVAILABLE` (fail closed) |
| Serviço de Usuários | `GET /users/link-counts` (`countPropertyUserLinks`), com o access token recebido, para contar os colaboradores de até 100 propriedades por chamada (ADR-016). Variáveis `USERS_API_*` | A operação está no contrato de Usuários, mas o serviço ainda não existe. Indisponível, a listagem e o detalhe saem sem `collaboratorsCount`, e a inativação responde HTTP 503 com `SERVICE_UNAVAILABLE` |

As duas chamadas têm timeout, uma retentativa por serem leituras idempotentes, circuit breaker e propagação do `X-Correlation-ID` (HLD geral, seção 5.4). Cada falha (rede, circuito aberto, status inesperado ou resposta fora do contrato) gera uma linha JSON de nível WARNING no logger `org_api.dependencies`, com `dependency`, `reason`, `statusCode` ou `errorType` e `correlationId`, sem o token. A recusa do token (401) e a senha temporária (403 `AUTH_PASSWORD_CHANGE_REQUIRED`) da Auth API não são falhas e não são registradas. As URLs base incluem o prefixo `/api/v1`; o mock de dependência do ADR-021 serve as rotas sem o prefixo, então, com ele, a URL base é só o endereço do Toxiproxy.

## Limites desta versão

- Uma permissão condicional a escopo (`scope`) ainda não autoriza a operação: só a permissão irrestrita autoriza.
- Foto, `ETag`/`If-Match`, setores, cache da contagem e lista de colaboradores, vínculo de cargos ao setor, busca e filtros de propriedade ficam nas TASK-ORG-001, TASK-ORG-002, TASK-ORG-005, TASK-ORG-010 e TASK-ORG-011. `photoFileId` e `photoDescription` são guardados como recebidos, sem validação no Serviço de Arquivos.
- A inativação ainda não é bloqueada por convites pendentes (`RN-ORG-16`): os contratos ainda não têm o código de erro nem a contagem de convites por propriedade.
- A lista de propriedades selecionáveis para novos vínculos existe no caso de uso (`PropertyService.list_selectable`), mas o contrato ainda não tem rota para ela.
- Docker e Docker Compose do serviço ficam fora desta entrega.

### Limites do catálogo de cargos

O contrato marca estes pontos como provisórios ou PENDENTES, e esta versão não escolhe por conta própria:

- **Filtro `sectorType`:** é aceito e validado, mas **não filtra**. O cargo não tem tipo de setor, e o contrato ainda não define a base do filtro (pendência de `createJobTitle`).
- **Formato do código:** `CAR-NNNN` segue o exemplo do contrato, que marca o formato como PENDENTE.
- **Uso do cargo:** a exclusão e a inativação dependem de saber em quais setores o cargo está listado (TASK-ORG-009 e TASK-ORG-010) e de quantos ocupantes e convites pendentes ele tem no Serviço de Usuários, e o contrato de Usuários ainda não conta isso por cargo. Enquanto não há fonte, `NoJobTitleUsageInspector` informa que o cargo não está em uso, e **nem a exclusão nem a inativação são bloqueadas por uso**.
- **Histórico da renomeação** (`RN-ORG-90`): a troca de nome emite o evento `JobTitleUpdated`, mas o histórico funcional (ADR-029) não faz parte desta versão.
- **Permissão de ativar e inativar:** usa `structures.jobTitles.update`, o desenho provisório do contrato; a Matriz de permissões (em revisão) diferencia essas ações da edição.
- **Renomeação de `roleIds`, `roles` e `rolesCount`:** o `org-api` desta versão ainda não tem setores nem `/sectors/form-options`, que chegam na TASK-ORG-009. O campo `jobTitlesCount` da propriedade segue como `0`, sem fonte para a contagem.
- **Migrations:** a `20261014_org004a` parte da `20261005_org008a`. Outra entrega que também parta da `20261005_org008a` cria uma segunda ponta no Alembic, que precisa ser unida na hora do merge.
