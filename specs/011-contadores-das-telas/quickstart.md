# Guia de validação: Contadores e dados agregados das telas

**Data**: 2026-12-18 | **Plano**: [plan.md](plan.md)

Ambiente local do [ADR-022](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md): `users-api` e `org-api` rodando, com o Docker Compose das dependências. Os contratos estão em [contracts/README.md](contracts/README.md) e o modelo, em [data-model.md](data-model.md).

## Pré-requisitos

- Dados de exemplo: ao menos 2 propriedades (um hotel e uma sede), 1 setor presente nas duas, 3 cargos ativos e 1 inativo, colaboradores com vínculo oficial em cargos e propriedades diferentes, e responsáveis do setor em uma das propriedades.
- Duas pessoas de teste: uma com escopo geral (`users.links.read` e `users.users.read`) e outra com o escopo `property`.

## Cenários

1. **Cargos (história 1).** `GET /api/v1/job-titles` com a pessoa de escopo geral: `data.indicators` e `collaboratorsCount` em cada item. Repita com `status=active` e `search`: os indicadores acompanham, e "Cargos inativos" mostra 0 com `active`.
2. **Detalhe do cargo.** `GET /api/v1/job-titles/{id}`: `collaboratorsCount`, `propertiesCount` e `linkedUsers` (3 pessoas e `totalCount`). Repita com a pessoa de escopo `property`: os números somados e `totalCount` somem; `linkedUsers.items` traz só pessoas no alcance.
3. **Setor (história 2).** `GET /api/v1/sectors/{id}/job-titles` traz `collaboratorsCount` por cargo. `GET /api/v1/sectors/{id}/property-management` lista as propriedades com `primaryManager` e `teamCount`; teste `search` pelo nome da propriedade e pelo do responsável, `status`, `region` e a segunda página.
4. **Usuários fora (história 4).** Pare o `users-api` e repita 1 a 3 e `GET /api/v1/properties`: HTTP 200, `null` nos números que dependem de Usuários, os indicadores ativos/inativos/total e `propertiesCount` do tipo presentes, e nenhum 0 no lugar de `null`. Suba o serviço e repita: os números voltam.
5. **Propriedades (história 5).** `GET /api/v1/properties`: `collaboratorPreviews` com até 3 nomes e `collaboratorsCount`. Sem `users.users.read`, o campo some e o número fica.
6. **Tipo de propriedade (história 3).** `GET /api/v1/property-types/hotel/sectors`: `propertiesCount` com ativas e inativas. Só depois do merge da SPEC-008, confira a tela.

## Testes automatizados

```bash
python -m pytest services/users-api
python -m pytest services/org-api
python -m ruff check services/users-api/src services/users-api/tests services/org-api/src services/org-api/tests
```

As verificações do aplicativo estão em [`apps/mobile/AGENTS.md`](../../apps/mobile/AGENTS.md). Confira os contratos com `npx @redocly/cli lint` em `docs/04-contratos/openapi/`.

## Conferência com o Figma

Cada tela é aberta pelo MCP do Figma nos frames PROP 11, CARG 11, SET 11 e VINC 11 e conferida contra o app. O resultado vai na descrição do PR.
