# Contratos desta spec: Contadores e dados agregados das telas

**Data**: 2026-12-18 | **Plano**: [plan.md](plan.md)

Esta pasta não substitui o contrato oficial. Os contratos estão em `docs/04-contratos/openapi/` e já foram alterados nesta branch, antes do código (constituição, II).

## O que mudou

### [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml)

| Operação | Mudança | Consumidor |
| --- | --- | --- |
| `countJobTitleUserLinks` (`GET /users/job-title-link-counts`) | Nova, interna, `users.links.read`. Até 100 cargos e `sectorId` opcional; devolve `linkedUsersCount` e `propertiesCount`. `FORBIDDEN` com o escopo `property` | `org-api` |
| `listJobTitleUserPreviews` (`GET /users/job-title-user-previews`) | Nova, interna, `users.users.read`, com o token de quem consulta. Até 5 pessoas do cargo, sem convidados, e `totalCount`, omitido com escopo `property` | `org-api` |
| `listPropertyUserPreviews` (`GET /users/property-user-previews`) | Nova, interna, `users.users.read`, com o token de quem consulta. Até 100 propriedades e `limit` de 1 a 5; devolve `id` e `name` | `org-api` |

Situação das três: `APROVADO_NAO_IMPLEMENTADO`. Cabeçalho: `atualizado_em` 2026-12-18 e a linha de origem da SPEC-011. A versão do documento não muda (só acrescenta).

### [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml)

| Operação ou schema | Mudança |
| --- | --- |
| `Property.collaboratorsCount` | Passa a `nullable` (o código já devolvia `null`; D4) |
| `Property.collaboratorPreviews` | Novo, opcional, até 3 (`PropertyCollaboratorPreview`), só em `listProperties` |
| `JobTitle.collaboratorsCount`, `propertiesCount`, `linkedUsers` | Novos, opcionais e `nullable`; `propertiesCount` e `linkedUsers` só em `getJobTitle` |
| `listJobTitles` | `data.indicators` (`JobTitleIndicators`) |
| `getSectorJobTitles` | `collaboratorsCount` por cargo (descrição) |
| `listSectorPropertyManagement` (`GET /sectors/{id}/property-management`) | Nova, `structures.sectors.read`; `APROVADO_NAO_IMPLEMENTADO` |
| `PropertyTypeSectors.propertiesCount` | Novo, opcional, só em `getPropertyTypeSectors` |

Cabeçalho: `Data` 2026-12-18 e a linha de origem da SPEC-011. Os dois contratos passam no lint do Redocly (um aviso de `info.license`, anterior a esta spec).

**Compatibilidade (constituição, II):** nada é removido nem muda de tipo para quem já usa. O único campo existente alterado, `Property.collaboratorsCount`, passa a aceitar o `null` que o código já devolvia. O `indicators` de `listJobTitles` é obrigatório na resposta, mas um app antigo o ignora. Como a rota nova de Usuários só existe depois do deploy, o `org-api` trata o 404 como indisponível (D3).

## Casos de teste por cenário de aceite

Cada cenário do `spec.md` tem ao menos um teste automatizado (constituição, VI). Camadas: **U** unitário, **C** contrato, **I** integração, **A** aplicativo (Jest e RNTL), **M** verificação manual.

| Cenário | Casos |
| --- | --- |
| H1.1 Indicadores sem filtro | C: `listJobTitles` traz `indicators` válido. I: números batem com os cadastros (U: soma e `totalCount`) |
| H1.2 Indicadores com busca e filtro | I: com `status=active`, `inactiveCount` é 0; com `search` e `sectorType`, só o resultado conta. U: soma dos lotes de 100 |
| H1.3 "N vinculados" no card | C: `collaboratorsCount` por item. A: "N vinculados" e "Nenhum vinculado" |
| H1.4 Resumo do cargo | C: `getJobTitle` traz as duas contagens. I: `propertiesCount` conta propriedades distintas |
| H1.5 Colaboradores vinculados | I: `linkedUsers` com 3 pessoas, propriedade e `totalCount`, sem convidado pendente. A: **Ver todos (N)** abre `listUsers` filtrada pelo cargo |
| H1.6 Escopo parcial e sem permissão | I: escopo `property` omite `totalCount` e os números somados; sem `users.users.read`, `linkedUsers` some. A: **Ver todos** sem número; seção ausente |
| H2.1 Cargos do setor | C e I: `getSectorJobTitles` com `collaboratorsCount` somado nas propriedades. A: número em cada cargo |
| H2.2 Gestão por unidade | C: `listSectorPropertyManagement`. A: nome, situação, "Responsável principal" e "Equipe" |
| H2.3 Principal de 1 a 5 responsáveis | I: o `primaryManager` é o principal do setor na propriedade (RN-ORG-43 e RN-ORG-44), igual ao de `getPropertySector` |
| H2.4 Busca | U e I: pelo nome da propriedade, pelo do principal, e uma só vez quando coincide nos dois |
| H2.5 Filtros | I: `status` (padrão `all`, DEC-012) e `region` |
| H2.6 Mostrar mais | I: segunda página e `totalItems`. A: "Mostrando N de M hotéis" |
| H3.1 Quantidade por tipo | C e I: `propertiesCount` conta ativas e inativas. A: VINC 11.01 (depois da SPEC-008) |
| H3.2 Aviso de alcance | A: VINC 11.02 com o número e VINC 11.04 sem ele (depois da SPEC-008) |
| H4.1 Usuários fora em qualquer tela | I: com o `users-api` parado, HTTP 200 e `null`, nunca 0. A: CARG 11.02, CARG 11.04 e SET 11.02 |
| H4.2 Card sem colaboradores indisponíveis como zero | I: `collaboratorsCount` `null`. A: PROP 11.03, sem avatares |
| H4.3 Usuários de volta | I: nova consulta devolve os números (circuit breaker fecha). A: recarregar |
| H4.4 Dado só de Estrutura | I: indicadores ativos, inativos e total e `propertiesCount` do tipo presentes com Usuários fora |
| H4.5 Escopo `property` | I: campo omitido, e não 0 nem `null`. A: o número não aparece e a tela segue |
| H4.6 Equipe indisponível | I: `teamCount` `null` e `primaryManager.name` presente se possível. A: aviso do SET 11.02 |
| H5.1 Avatares | C: `collaboratorPreviews` com até 3. A: iniciais e "N colaboradores" (PROP 11.01) |
| H5.2 Nenhum colaborador | I: `collaboratorsCount` 0 e campo omitido. A: PROP 11.02 |
| H5.3 Sem `users.users.read` | I: `collaboratorPreviews` omitido e o número presente. A: só "N colaboradores" |
| Estados e telas sem automação | M: conferência com o Figma de cada frame, tela por tela, no PR |

Os testes de contrato conferem as respostas contra os dois contratos, e os de integração usam o `users-api` real ou o mock gerado do contrato (ADR-021) enquanto as três rotas novas não existirem.
