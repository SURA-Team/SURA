# org-api — Estrutura Organizacional

Serviço de Estrutura Organizacional do SURA. Nesta versão, ele implementa:

- o cadastro e a manutenção de propriedades da [TASK-ORG-008](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md), conforme a [FEAT-ORG-001](https://github.com/SURA-Team/docs-sura/blob/main/docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- o cadastro e a listagem de setores, parte da [TASK-ORG-009](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md), conforme a [FEAT-ORG-003](https://github.com/SURA-Team/docs-sura/blob/main/docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md).

As rotas seguem o [contrato OpenAPI de Estrutura Organizacional](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml).

## Rotas

| Operação | Rota |
| --- | --- |
| `listProperties` | `GET /api/v1/properties` |
| `createProperty` | `POST /api/v1/properties` |
| `getProperty` | `GET /api/v1/properties/{id}` |
| `updateProperty` | `PUT /api/v1/properties/{id}` |
| `inactivateProperty` | `POST /api/v1/properties/{id}/inactivate` |
| `listSectors` | `GET /api/v1/sectors` |
| `createSector` | `POST /api/v1/sectors` |
| Health check | `GET /health` |

O tipo da propriedade (`type`) é informado só no cadastro. A edição usa o `PropertyUpdateInput` do contrato, sem `type`, e responde HTTP 400 com `VALIDATION_ERROR` no campo `type` quando ele é enviado, porque o [ADR-017](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) torna o tipo imutável.

A listagem não devolve as propriedades inativas e aceita `pageSize` até 100, como o contrato. O filtro `status`, a busca e a ordenação (`search`, `type`, `region`, `sortBy` e `sortOrder`) são a TASK-ORG-011 e, até lá, respondem HTTP 400.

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

## Auditoria

Cadastro, edição e inativação emitem um evento da categoria "Alterações de cadastro" do [ADR-008](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) como uma linha JSON na saída padrão, pelo logger `org_api.audit`, com `sura_common.logging`. O evento não é gravado no banco: o ADR-008 rejeita a tabela de auditoria no PostgreSQL, e o [ADR-029](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md) confirma que a trilha vai para a saída do processo. O histórico funcional do ADR-029 não faz parte desta versão.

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
- Foto, `ETag`/`If-Match`, setores, cache da contagem e lista de colaboradores, cargos, busca e filtros ficam nas TASK-ORG-001, TASK-ORG-002, TASK-ORG-005, TASK-ORG-010 e TASK-ORG-011. `photoFileId` e `photoDescription` são guardados como recebidos, sem validação no Serviço de Arquivos.
- A inativação ainda não é bloqueada por convites pendentes (`RN-ORG-16`): os contratos ainda não têm o código de erro nem a contagem de convites por propriedade.
- A lista de propriedades selecionáveis para novos vínculos existe no caso de uso (`PropertyService.list_selectable`), mas o contrato ainda não tem rota para ela.
- Docker e Docker Compose do serviço ficam fora desta entrega.
- Detalhe, edição e inativação de setor ainda não existem: dependem da TASK-DOC-038, que define as operações no contrato, da TASK-ORG-002 (vínculo de setores à propriedade e `If-Match`) e da TASK-ORG-004 (cargos).
- O catálogo de cargos é a TASK-ORG-004. Até lá, nenhum cargo existe: `createSector` aceita `jobTitleIds` vazio e responde HTTP 400 no campo `jobTitleIds` para qualquer cargo informado.
- `propertiesCount` do setor é 0 até a TASK-ORG-002, e `collaboratorsCount` fica de fora até haver o cliente do Serviço de Usuários.
