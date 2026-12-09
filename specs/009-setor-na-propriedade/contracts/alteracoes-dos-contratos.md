# Alterações dos contratos oficiais

Resumo do que esta spec muda nos contratos de `docs/04-contratos/`, alterados neste PR. O contrato oficial é a fonte; este arquivo só aponta onde olhar. Decisões em [research.md](../research.md).

Todas as mudanças são acréscimos opcionais ou descrição de comportamento já aprovado. Nenhuma rota ou campo é removido.

## [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml)

| Operação ou schema | Mudança | Status |
| --- | --- | --- |
| `listPropertyUserLinks` | Parâmetros opcionais `sectorId` e `search` (só no nome) (D5) | `IMPLEMENTADO` → `AJUSTE_APROVADO` |
| `lookupUsersByIds` | Parâmetro opcional `sectorId`, que exige `propertyId` (D4) | Continua `APROVADO_NAO_IMPLEMENTADO` |
| `transferUser` | Descrição: chama Estrutura Organizacional também na troca de setor dentro da mesma propriedade (D3, item 5; DEC-058, q4) | Continua `IMPLEMENTADO` |
| `UserLookupItem` | `status` sempre; `sectorCollaborator` com `sectorId` (D4) | — |

## [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml)

| Operação ou schema | Mudança | Status |
| --- | --- | --- |
| `listPropertyLinkedUsers` | Parâmetro opcional `search`; sai a pendência do filtro por setor (D5) | Continua `AJUSTE_APROVADO` |
| `LinkedUser` | `jobTitle` opcional, `{id, name}` (D5) | — |
| `getPropertySector` | Saem as pendências da contagem de convites (já em `countSectorUserLinks`), da contagem de colaboradores e de `Property.sectors`; nomes por `lookupUsersByIds` (D4) | Continua `APROVADO_NAO_IMPLEMENTADO` |
| `replacePropertySectorManagers` | Saem as duas pendências antigas; quem entra é conferido em `lookupUsersByIds` com `sectorId` (D4); a saída é aplicada pelas operações internas da SPEC-013 (D3); a pendência registrada até o empilhamento saiu em 2026-12-04 | Continua `APROVADO_NAO_IMPLEMENTADO` |
| `getProperty` e `Property.sectors` | Itens passam a `PropertySectorRef`, com `linkStatus` opcional (D6) | Continua `AJUSTE_APROVADO` |
| `inactivateProperty` | Descrição do encerramento dos responsáveis dos setores (D7) | Continua `AJUSTE_APROVADO` |
| `replacePropertyTypeSectors` | Descrição do encerramento dos responsáveis do setor retirado (D7) | Continua `AJUSTE_APROVADO` |

### Operações internas da SPEC-013

Aplicadas em 2026-12-04, com esta branch empilhada na da SPEC-013 (ADR-039, item 3), antes do código da D3:

| Operação ou schema | Mudança |
| --- | --- |
| `UserPropertyManagerChangeInput` | `destinationSectorId` opcional, aceito só em `transfer` (D3) |
| `UserPropertyManagerChangeResult` | `sectorEffects` opcional: `{propertyId, sectorId, change: ended, newPrimaryUserId?}` (D3) |
| `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange` | Descrição do efeito no responsável do setor, sem bloqueio, e `destinationSectorId` recusado em `inactivation`; sai a pendência registrada em `replacePropertySectorManagers`. `IMPLEMENTADO` → `AJUSTE_APROVADO` |
| `applyUserPropertyManagerChange` | `destinationSectorId`, quando informado, entra na identificação da operação; outro setor de destino com a mesma chave é `OPERATION_ID_CONFLICT` (D3, item 4; DEC-058, q3) |

Com a implementação, na mesma branch, as operações entregues passam a `IMPLEMENTADO`, conferidas contra o código antes de o PR sair do rascunho.

## Documentos que citam os arquivos alterados

- [ADR-036 — Permissões dos responsáveis do setor na propriedade](../../../docs/02-arquitetura/adrs/ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md): seção "Consequências" atualizada neste PR.
- [FEAT-ORG-002 — Vínculo de setores ao tipo de propriedade](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md), seção "Pendências": cita as operações, sem descrever as dependências; não muda.
- Specs que esperam este contrato: SPEC-010 (contagens e convites) e SPEC-018 (colaboradores vinculados e transferência).
- SPEC-013 (PR #150): as operações internas que a D3 estende são dela; o plano dela já prevê o acréscimo do efeito no setor.
