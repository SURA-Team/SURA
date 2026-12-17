# Modelo de dados: Setor dentro da propriedade

Decisões em [research.md](research.md) (D1, D2, D3, D5 e D7). Os campos das respostas estão no [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e não são repetidos aqui.

## `org-api`

Migração `20261201_spec009a_property_sector_managers`, depois de `20261023_user017b`. Se outra spec acrescentar migração do `org-api` antes do merge desta, o `down_revision` é ajustado para manter uma única cabeça.

### `property_sector_manager_versions`

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `property_id` | `String(64)`, PK | FK para `properties.id`, `ON DELETE RESTRICT` |
| `sector_id` | `String(64)`, PK | FK para `sectors.id`, `ON DELETE RESTRICT` |
| `version` | `Integer`, não nulo | Começa em 2 na primeira troca; o par sem linha tem a versão 1 (D2) |

### `property_sector_managers`

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `property_id` | `String(64)`, PK | FK composta para `property_sector_manager_versions`, `ON DELETE CASCADE` |
| `sector_id` | `String(64)`, PK | Idem |
| `user_id` | `String(64)`, PK | Sem FK: o usuário é do `users-api` (ADR-001) |
| `is_primary` | `Boolean`, não nulo | No máximo um verdadeiro por par: índice único parcial `ux_property_sector_managers_primary` em `(property_id, sector_id) WHERE is_primary` |
| `position` | `Integer`, não nulo | Ordem enviada na troca; a resposta segue o principal primeiro e depois a posição |
| `assigned_at` | `DateTime(timezone=True)`, não nulo | Início da responsabilidade (`RN-ORG-54`) |
| `assigned_by` | `String(64)`, não nulo | Quem incluiu (`RN-ORG-54`) |

Índice `ix_property_sector_managers_user_id` em `user_id`: o efeito da transferência e da inativação (D3) busca todas as listas em que o usuário está.

Se a SPEC-013 entrar antes na `dev`, a migração dela também mexe na tabela `properties`; a desta spec só acrescenta tabelas e não depende da coluna `manager_id`.

A responsabilidade encerrada não fica nestas tabelas: o encerramento vai para o evento de auditoria (D10). Quem é mantido numa troca conserva `assigned_at` e `assigned_by`.

### Regras da lista (domínio, `domain/property_sector_managers.py`)

Função pura, sem banco nem HTTP, testada em `tests/unit`.

**Troca** (`replacePropertySectorManagers`, entrada `[{userId, primary}]`):

| Entrada | Resultado |
| --- | --- |
| Vazia | Lista vazia; a referência é o responsável da propriedade (`RN-ORG-48`) |
| Um item | Ele é o principal, qualquer que seja `primary` (`RN-ORG-44`) |
| Dois a cinco itens, exatamente um `primary` | Válida (`RN-ORG-45`) |
| Dois ou mais itens sem `primary` ou com mais de um | 400, `details.field` = `managers` (`RN-ORG-38`, `RN-ORG-43` e `RN-ORG-47`) |
| `userId` repetido | 400, `details.field` = `managers[<posição>].userId` |
| Mais de 5 itens | 400, `details.field` = `managers` |

**Conferência de quem entra** (D4), com o resultado de `lookupUsersByIds`:

- quem entra precisa de `sectorCollaborator` verdadeiro e `status` igual a `active`; senão, 400 com `details.field` = `managers[<posição>].userId`;
- o identificador que não volta na resposta é recusado do mesmo jeito;
- quem já era responsável e continua na lista não é consultado.

**Efeito da transferência e da inativação** (D3), aplicado em `applyUserPropertyManagerChange`:

| Operação | Listas de que o usuário sai |
| --- | --- |
| `inactivation` | Todas |
| `transfer` com `destinationSectorId` | Todas, menos a do par `destinationPropertyId` e `destinationSectorId` |
| `transfer` sem `destinationSectorId` | Todas |

**Encerramento automático** (D3 e D7), depois de retirar quem saiu:

| Antes | Depois da retirada | Resultado |
| --- | --- | --- |
| Principal saiu, resta 1 | 1 | O que resta vira o principal (`RN-ORG-44`) |
| Principal saiu, restam 2 ou mais | 2 ou mais | Lista sem principal; `reference.source` = `property` até a próxima troca (`RN-ORG-47`) |
| Adicional saiu | qualquer | O principal continua |
| Todos saíram | 0 | Lista vazia (`RN-ORG-48`) |

**Referência** (`reference` de `getPropertySector` e `getPropertySectorManagers`): `sector` com o principal quando houver; `property` com o responsável da propriedade (o principal dela, depois da SPEC-013) quando a lista está vazia ou sem principal; `reference.manager` omitido na propriedade inativa (`RN-ORG-21`).

**Situação** (`link.status` e `PropertySectorRef.linkStatus`): `withCollaborators` quando `linkedUsersCount + pendingInvitationsCount > 0` em `countSectorUserLinks`; `withoutCollaborators` quando os dois são 0; nulo ou omitido sem resposta do `users-api`.

## `users-api`

Migração `20261201_spec009a_official_link_sector_index`, depois da última revisão da `dev` no momento da implementação (hoje `20261029_user032b`).

| Objeto | Definição |
| --- | --- |
| Índice `ix_user_official_links_property_sector` | `user_official_links (property_id, sector_id)` |

Nenhuma tabela nova. `lookupUsersByIds` lê `users` e `user_official_links`; `sectorCollaborator` usa o critério de colaborador já definido em `COLLABORATOR_STATUSES` (`active`, `registration_pending` e `blocked`).

## Aplicativo

Sem armazenamento. O rascunho da edição fica em memória na tela, como `[{userId, name, jobTitleName, primary}]`, com o `ETag` lido junto. As regras de tela (limite de 5 e principal obrigatório) ficam em `features/properties/property-sector-managers-model.js`, só para resposta rápida (FR-010).
