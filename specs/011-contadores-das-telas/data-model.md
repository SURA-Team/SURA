# Modelo de dados: Contadores e dados agregados das telas

**Data**: 2026-12-18 | **Plano**: [plan.md](plan.md)

**Sem migração e sem tabela nova.** Os números são calculados na consulta (D9). Este documento fixa a origem e a regra de cada número, e as formas das respostas. Os nomes dos campos e dos schemas são os dos contratos alterados nesta branch.

## Origem de cada número

| Dado (spec) | Campo no contrato | Origem | Regra |
| --- | --- | --- | --- |
| Colaboradores no card da propriedade | `Property.collaboratorsCount` (`nullable`) | Usuários, `countPropertyUserLinks` (já existe) | Vínculo oficial vigente, situação `active`, `registration_pending` ou `blocked`; convite pendente não conta (FR-006). `null` com Usuários fora (FR-010) |
| Avatares do card | `Property.collaboratorPreviews` | Usuários, `listPropertyUserPreviews` (nova) | Até 3, em ordem do nome; só quem tem nome; omitido sem `users.users.read`, fora do alcance, com Usuários fora ou com 0 colaboradores |
| Indicadores da lista de cargos | `indicators.activeCount`, `inactiveCount`, `totalCount` | Banco de Estrutura | Sobre o resultado da busca e dos filtros, sem paginação. `totalCount` = ativos + inativos. Aparecem com Usuários fora (FR-005) |
| Indicador "Colaboradores" | `indicators.collaboratorsCount` | Usuários, `countJobTitleUserLinks` | Soma dos `linkedUsersCount` dos cargos do resultado (D2) |
| "N vinculados" e "Colaboradores" do cargo | `JobTitle.collaboratorsCount` | Usuários, `countJobTitleUserLinks` | `linkedUsersCount` do cargo, todas as propriedades |
| "Propriedades" do cargo | `JobTitle.propertiesCount` (só `getJobTitle`) | Usuários, `countJobTitleUserLinks` | Propriedades distintas em que o cargo é ocupado |
| Prévia de "Colaboradores vinculados" | `JobTitle.linkedUsers` (só `getJobTitle`) | Usuários, `listJobTitleUserPreviews` (nova) | Até 3 colaboradores em ordem do nome, sem convidados; `totalCount` só com escopo geral de `users.users.read` (D6) |
| Colaboradores por cargo do setor | `JobTitle.collaboratorsCount` em `getSectorJobTitles` | Usuários, `countJobTitleUserLinks` com `sectorId` | Vínculo oficial no setor, somado nas propriedades |
| "Gestão por unidade" | `SectorPropertyManagement` | Estrutura (propriedades e responsáveis) + Usuários (nomes e equipe) | D7 |
| "Equipe" do hotel | `teamCount` | Usuários, `countSectorUserLinks` (já existe) | `linkedUsersCount` do setor na propriedade; 0 é válido; `null` com Usuários fora; omitido fora do alcance de `users.links.read` (D3) |
| Propriedades por tipo | `PropertyTypeSectors.propertiesCount` | Banco de Estrutura | Todas as situações (DEC-067 q1); omitido com escopo `property` |

## Regra de representação (D3)

| Situação | O campo | A tela |
| --- | --- | --- |
| Valor calculado | o número (pode ser 0) | mostra o número |
| Usuários fora, lento ou com circuit breaker aberto | `null` | "—" ou "indisponível", com o aviso do frame |
| Escopo `property`: o número somaria propriedades fora do alcance | **omitido** | não mostra o número, sem aviso (DEC-067 q3) |
| Quem consulta não tem a permissão de leitura da tela | a resposta é `FORBIDDEN` | frame de sem permissão |

## Formas novas (resumo)

- **`JobTitleIndicators`:** `activeCount`, `inactiveCount`, `totalCount` e `collaboratorsCount?`. Em `data.indicators` de `listJobTitles` (obrigatório).
- **`JobTitleLinkedUsers`:** `items` (até 3 de `JobTitleLinkedUser`: `id`, `name`, `propertyName?`) e `totalCount?`.
- **`SectorPropertyManagement`:** `property` (`id`, `name`, `status`, `region`), `primaryManager?` (`id` e `name?`) e `teamCount?` (`null` = indisponível).
- **`PropertyCollaboratorPreview`:** `id` e `name`.
- **Usuários:** `JobTitleUserLinkCount` (`jobTitleId`, `linkedUsersCount`, `propertiesCount`), `PropertyUserPreviews` (`propertyId` e `users` de `UserPreview`) e `JobTitleUserPreviews` (`items` com `id`, `name` e `propertyId`, e `totalCount?`).

## Limites

- `countJobTitleUserLinks`: até 100 cargos por chamada; o `org-api` divide o resultado em lotes.
- `listPropertyUserPreviews`: até 100 propriedades por chamada e `limit` de 1 a 5 (padrão 3).
- `listSectorPropertyManagement`: `pageSize` do padrão `Pagination`; `teamCount` consulta só a página.
