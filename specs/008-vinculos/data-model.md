# Modelo de dados: Vínculos — setores do tipo, cargos do setor e cargo superior

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-04

Esta spec não cria tabela, coluna, migração nem campo de contrato (D1 da [pesquisa](research.md)). As entidades persistidas são as do `org-api`, descritas no [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), e não são repetidas aqui. Este arquivo descreve o que o aplicativo lê delas e o estado das telas.

## 1. Dados lidos do contrato

| Entidade da spec | Operação | O que a tela usa |
| --- | --- | --- |
| Tipo de propriedade | `getPropertyTypeSectors` | `type`, `sectors[]` (`id`, `name`) e o cabeçalho `ETag` |
| Setor | `listSectors` (sem `status`: só ativos) | `id`, `name`, `presence`, `status`, quantidade de cargos |
| Lista vinculada — setores do tipo | `getPropertyTypeSectors` e `replacePropertyTypeSectors` | Lista completa de `sectorIds` e o `ETag` enviado em `If-Match` |
| Lista vinculada — cargos do setor | `getSectorJobTitles` e `replaceSectorJobTitles` | Lista completa de `jobTitleIds` e o `ETag` enviado em `If-Match` |
| Cargo | `listJobTitles` (sem `status`: só ativos; `descendantOf` para os cargos abaixo), `getJobTitle` | `id`, `name`, `status`, `parentJobTitleId` |
| Cargo superior | `updateJobTitleParent` | Corpo `{ parentJobTitleId }`, com o id escolhido ou `null` |

## 2. Recusas tratadas

| Operação | Resposta | Código | Tratamento na tela |
| --- | --- | --- | --- |
| `replacePropertyTypeSectors` | 409 | `SECTOR_HAS_LINKED_USERS` | Pop-up de bloqueio com as propriedades e os usuários ativos de `details.sectors[].properties[]`, **Ver colaboradores** (filtro `sectorId`) e **Entendi**; complemento com `details.effects.pendingInvitationsCount` > 0 (D8) |
| `replaceSectorJobTitles` | 409 | `JOB_TITLE_HAS_LINKED_USERS` | Pop-up de bloqueio com `details.jobTitles[]` (nome e ocupantes), **Ver colaboradores** (filtro `jobTitleId`) e **Entendi**; complemento com `details.effects.pendingInvitationsCount` > 0 (D8) |
| `replaceSectorJobTitles` | 409 | `SECTOR_ALREADY_INACTIVE` | Aviso de setor inativo acima da lista; nada muda |
| As duas substituições | 412 / 428 | `PRECONDITION_FAILED` / `PRECONDITION_REQUIRED` | Aviso "Esta lista foi alterada" e **Recarregar e revisar** (D3) |
| As duas substituições | 400 | `VALIDATION_ERROR` | Mensagem de item inexistente ou inativo; nada muda |
| As duas substituições | 403 | `FORBIDDEN` | Pop-up sem o nome técnico da permissão (ADR-019) ou, em setor não permitido, a mensagem da seção 4.5 |
| As duas substituições | 503 | `SERVICE_UNAVAILABLE` | Aviso de erro de gravação; seleção mantida; nova tentativa pelo mesmo botão (D10) |
| `updateJobTitleParent` | 400 / 409 | `VALIDATION_ERROR` em `parentJobTitleId` / `JOB_TITLE_HIERARCHY_CYCLE` | Mensagem no campo; a escolha fica; salvar desabilitado até outra escolha (D7) |
| Todas | 0 | `NETWORK_ERROR` | Leitura: erro de carregamento com **Tentar novamente**; gravação: aviso de erro, seleção mantida (D10) |

## 3. Estado das telas de seleção

Estado local de cada tela, sem persistência.

| Campo | Tipo | Regra |
| --- | --- | --- |
| `choices` | lista de `{ id, name }` | Itens ativos oferecidos mais os já vinculados, por nome (`buildChoices`, já existente). Item inativo fora da lista não é oferecido; item já vinculado que ficou inativo aparece marcado, para poder ser desmarcado |
| `saved` | `{ ids, etag }` | O que veio da última leitura ou gravação com sucesso |
| `selectedIds` | lista de ids | Seleção em andamento |
| `changesCount` | número | `countSelectionChanges(saved.ids, selectedIds)`: tamanho da diferença simétrica (D2) |
| `isDirty` | booleano | `changesCount > 0` e a pessoa pode editar |
| `isConflict` | booleano | Verdadeiro depois de 412 ou 428 até **Recarregar e revisar** |

Transições:

```text
carregando ──leitura ok──> preenchido (ou vazio, sem itens)
carregando ──falha──> erro de carregamento | sem permissão (403)
preenchido ──marca/desmarca/Limpar seleção──> preenchido com N mudanças
preenchido com N > 0 ──Salvar alterações (N)──> [setores do tipo: aviso de alcance] ──> enviando
enviando ──200──> "Alterações salvas"; saved = resposta; N = 0
enviando ──409 bloqueio──> pop-up de bloqueio; seleção mantida
enviando ──412/428──> conflito; botão vira "Recarregar e revisar"
conflito ──Recarregar e revisar──> saved e selectedIds = lista atual; aviso das mudanças
preenchido com N > 0 ──Cancelar/Voltar──> "Descartar alterações?" ──Sim, descartar──> sai
```

## 4. Estado da tela do cargo superior

| Campo | Tipo | Regra |
| --- | --- | --- |
| `savedParent` | id ou `""` | `""` representa "Sem cargo superior" e vai como `null` |
| `selectedParent` | id ou `""` | Escolha em andamento |
| `parentOptions` | lista | "Sem cargo superior" e os cargos ativos fora de `{próprio cargo} ∪ descendentes` (DEC-014), mais o cargo superior atual |
| `rejectedParentIds` | conjunto de ids | Cargos recusados pelo servidor nesta tela (ciclo, próprio cargo, inativo) (D7) |
| `parentFieldError` | texto ou nulo | Mensagem da recusa, associada ao campo |
| `changesCount` | 0 ou 1 | 1 quando `selectedParent !== savedParent` |
| Salvar habilitado | booleano | `changesCount === 1` e `selectedParent ∉ rejectedParentIds` e não está enviando |

O bloco de perfis mantém o estado que já tem hoje (`savedRoles` e `selectedRoles`), com gravação própria (D7).

## 5. Item recém-cadastrado (D6)

Valor em memória do módulo `features/links/created-item-handoff.js`, de vida curta:

| Campo | Tipo | Regra |
| --- | --- | --- |
| `awaiting` | `sector`, `jobTitle` ou nulo | Definido pela seleção ao abrir o cadastro com `origin=links` |
| `item` | `{ id, name }` ou nulo | Definido pelo cadastro ao concluir, só se `awaiting` for do mesmo tipo |

`takeCreatedItem(kind)` devolve o item uma vez e limpa os dois campos. O item só é marcado se estiver entre as `choices` relidas. Nada é gravado no aparelho.
