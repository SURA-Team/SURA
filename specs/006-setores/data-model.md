# Modelo de dados: Setores — lista, cadastro, detalhe, edição e relatório

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-03

Esta spec não cria tabela, coluna nem migração. O setor, a presença, os cargos do setor e o relatório já estão no [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) (schemas `Sector`, `SectorPresence`, `SectorType`, `StatusFilter` e `JobTitle`) e no banco do `org-api` (tabela `sectors`, com `normalized_name` único). Este documento registra só o que muda: o filtro de situação no `org-api` e o estado das telas no aplicativo.

## 1. `org-api`

### 1.1 Filtro de situação (D1)

`StatusFilter` é o valor do parâmetro `status` de `listSectors` e `exportSectorsReport`, conforme o schema de mesmo nome do contrato. Fica em `domain/status_filter.py`, separado de `SectorStatus`.

| `status` recebido | Situações devolvidas | Origem |
| --- | --- | --- |
| omitido | `active` | RN-ORG-170 |
| `active` | `active` | RN-ORG-168 |
| `inactive` | `inactive` | RN-ORG-167 |
| `all` | `active` e `inactive` | DEC-012 |
| outro valor | — (400 `VALIDATION_ERROR`, `details.field: "status"`) | ADR-011 |

O repositório recebe o conjunto de situações da segunda coluna (vazio = sem filtro de situação) e aplica a mesma condição na consulta da página e na contagem de `totalItems`.

### 1.2 Evento de auditoria da exportação

Sem mudança de formato: `SectorsReportExported`, com `metadata.filters` (só os filtros informados, agora com `status: "all"` quando enviado) e `metadata.rowCount`, gravado pelo port `AuditTrail` (ADR-008 e ADR-018).

## 2. Aplicativo

### 2.1 Estado da lista de setores

| Campo | Valores | Envio em `listSectors` | Envio em `exportSectorsReport` |
| --- | --- | --- | --- |
| `search` | texto, com debounce | `search` (omitido se vazio) | `search` (omitido se vazio) |
| `filters.presence` | `""`, `hotels`, `headquarters` | `presence` (omitido se `""`) | `presence` (omitido se `""`) |
| `filters.type` | `""` ou um `value` de `getSectorFormOptions().types` | `type` (omitido se `""`) | `type` (omitido se `""`) |
| `filters.status` | `all` (padrão), `active`, `inactive` | `status` (sempre enviado) | `status` (sempre enviado) |
| `sortOrder` | `asc` (padrão), `desc` | `sortBy=name` e `sortOrder` | não enviado (D2) |
| `loadedPages` | 1, 2, … | `page`, com `pageSize=10` | não enviado |

O estado de filtros e de ordem não é guardado no aparelho: ao sair e voltar, a lista abre em "Todas", A–Z (seção 4.4 da Especificação de UX/UI).

A tela de Vínculos → Setores mantém o estado de filtros que tem hoje, sem `all` (D7).

### 2.2 Painel de presença

Vem de `getSectorPresenceRanking` (`metric` = `properties` ou `collaborators`), sem os filtros da lista.

| Situação | `value` / `max` | Apresentação |
| --- | --- | --- |
| Normal | números | barra proporcional a `value / max`, número e destaque "Maior alcance" no primeiro |
| Serviço de Usuários fora do ar (`collaborators`) | `null` / `null` | ordem alfabética, barras vazias, sem número e sem destaque (D8) |
| Lista vazia, sem resultados ou com erro | — | painel oculto (FR-001) |

### 2.3 Card e detalhe do setor

Sem campo novo. `collaboratorsCount` nulo esconde o indicador de colaboradores no card e no detalhe (D8). `code` nunca é lido pelas telas (RN-ORG-66).

### 2.4 Cargos do setor no detalhe

Vêm de `getSectorJobTitles`. Por item: sigla (iniciais de `name`, calculadas na tela), `name` e **Ver** (`/job-titles/{id}`). A quantidade de itens alimenta a confirmação da inativação (D15). A quantidade de colaboradores por cargo não existe no contrato e depende da SPEC-011 (D14).

### 2.5 Resposta da inativação usada pela tela

| Resposta | Campos lidos | Uso |
| --- | --- | --- |
| 200 | `SectorEnvelope`, `ETag` | atualiza o detalhe; ação passa a **Reativar** |
| 409 `SECTOR_HAS_LINKED_USERS` | `details.propertyTypes`, `details.effects.pendingInvitationsCount` | bloqueio SET 03.2 (D15) |
| 409 `SECTOR_ALREADY_INACTIVE` | — | aviso e recarga |
| 412 | — | recarga e conflito, com "Ver alterações" (D15) |
| 503 `SERVICE_UNAVAILABLE` | — | "Não foi possível salvar. Tente novamente." e recarga (D15) |
| `NETWORK_ERROR` | — | aviso de sem conexão, sem alteração (D11) |

### 2.6 Versões na edição em conflito

Depois do 412, a tela guarda três versões de `name` e `type`: a aberta (lida antes de editar), a atual (recarregada) e a do formulário. "Ver alterações" compara a aberta com a atual; "Revisar sobre a versão atual" parte da atual, com os campos que o colaborador e a outra pessoa mudaram destacados, e salva com o `ETag` da atual (D16).

### 2.7 Rascunho do cadastro

Definido pela SPEC-014 (um rascunho de setor no aparelho, com `name` e `type`). Esta spec só liga o cadastro ao mecanismo (D13).

### 2.8 Mock

O mock de setores (`services/sectors/sectors-service.mock.js` e `services/mocks/sectors-store.js`) passa a:

- aceitar `status=all` na lista e no relatório;
- devolver contagens e ranking de colaboradores nulos com o interruptor de Serviço de Usuários fora do ar, e 503 na inativação nesse caso;
- bloquear a inativação só pelo vínculo com tipo de propriedade, com `details.propertyTypes` e `details.effects.pendingInvitationsCount`, retirar os cargos da lista do setor inativado e cancelar os convites pendentes do setor (D15).
