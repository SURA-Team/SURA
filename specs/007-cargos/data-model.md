# Modelo de dados: Cargos — lista, cadastro, detalhe e inativação

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-03 | **Atualizado em**: 2026-12-09

Esta spec não cria tabela, coluna nem migração. O cargo, os perfis do cargo e a inativação já estão no [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) (schemas `JobTitle`, `JobTitleStatus`, `JobTitleInput` e `StatusFilter`), no [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml) (`replaceJobTitleRoles` e `getJobTitleRoles`, sem alteração) e no banco do `org-api` (tabela `job_titles`, com `name_key` único e `updated_at`). Este documento registra só o que muda: o filtro de situação e o `updatedAt` no `org-api`, e o estado das telas no aplicativo.

## 1. `org-api`

### 1.1 Filtro de situação (D1)

`StatusFilter` é o valor do parâmetro `status` de `listJobTitles`, conforme o schema de mesmo nome do contrato. Fica em `domain/status_filter.py` (o mesmo da SPEC-006), separado de `JobTitleStatus`.

| `status` recebido | Situações devolvidas | Origem |
| --- | --- | --- |
| omitido | `active` | RN-ORG-170 e contrato (Vínculos, convite e transferência) |
| `active` | `active` | RN-ORG-168 |
| `inactive` | `inactive` | RN-ORG-167 |
| `all` | `active` e `inactive` | DEC-012 |
| outro valor | — (400 `VALIDATION_ERROR`, `details.field: "status"`) | ADR-011 |

`JobTitleQuery.status` passa a ser o conjunto de situações da segunda coluna (vazio = sem filtro de situação). O repositório aplica a mesma condição na consulta da página e na contagem de `totalItems`, junto com `search`, `sectorType` e `descendantOf`, que não mudam.

### 1.2 `updatedAt` no `JobTitle` (D2)

| Campo do contrato | Origem | Regra |
| --- | --- | --- |
| `updatedAt` (`date-time`, `readOnly`, opcional) | coluna `job_titles.updated_at` (`JobTitle.updated_at` no domínio) | ISO 8601 em UTC, com `Z`. Igual a `created_at` no cadastro; muda na edição, na troca do cargo superior, na inativação e na reativação. A troca de perfis (`replaceJobTitleRoles`, no Serviço de Usuários) não o altera |

O campo sai em todas as respostas que usam `present_job_title`: `listJobTitles`, `createJobTitle`, `getJobTitle`, `updateJobTitle`, `updateJobTitleParent`, `activateJobTitle`, `inactivateJobTitle`, `getJobTitleAncestors` e `getSectorJobTitles`.

## 2. Aplicativo

### 2.1 Estado da lista de cargos

| Campo | Valores | Envio em `listJobTitles` |
| --- | --- | --- |
| `search` | texto, com debounce | `search` (omitido se vazio) |
| `filters.status` | `all` (padrão), `active`, `inactive` | `status` (sempre enviado) |
| ordem | fixa | `sortBy=name` e `sortOrder=asc` |
| `loadedPages` | 1, 2, … | `page`, com `pageSize=10` |

O estado de busca e filtro não é guardado no aparelho: ao sair e voltar, a lista abre em "Todas", A–Z (seção 4.4 da Especificação de UX/UI). A tela de Vínculos → Cargos mantém o estado de filtro que tem hoje, sem `all` (D6).

### 2.2 Detalhe do cargo

| Bloco | Origem | Regra |
| --- | --- | --- |
Atualizado em 2026-12-09 (D11 e D15), na ordem da tela (CARG 07.27):

| Bloco | Origem | Regra |
| --- | --- | --- |
| Topo: nome, badge de situação e data | `name`, `status`, `updatedAt` | Badge sempre com texto (FR-022); "Atualizado em DD/MM/AAAA", no fuso do aparelho; sem `updatedAt`, a data não aparece |
| "Sobre o cargo" | `description` | Sempre presente; sem `description`, "Nenhuma descrição informada." (CARG 07.28) |
| "Perfis do cargo" | `getJobTitleRoles` (contrato de Usuários), `roles[].name` | Só com `users.roles.read`; chips em ordem alfabética; falha (menos `FORBIDDEN`): "Perfis indisponíveis no momento." (CARG 07.43); `FORBIDDEN`: o card não aparece; lista vazia: texto provisório "Nenhum perfil definido." (item 9 de "Pendências" do plano) (DEC-055 q1) |
| "Histórico recente" | `listJobTitleHistory` | Da SPEC-012 (D4) |
| Cards "Inativar cargo" e "Reativar cargo" | `status` e a permissão `structures.jobTitles.update` | Ativo: card "Inativar cargo", com a explicação do efeito (DEC-031 q2); inativo: só o card "Reativar cargo" (DEC-030 q1); sem a permissão, nenhum dos dois aparece (CARG 07.27, 07.29 e 07.30) |
| Barra fixa | `status` e a permissão `structures.jobTitles.update` | **Editar cargo** só no cargo ativo e com a permissão (CARG 07.27 e 07.29; DOC-070 q5) |

`code` e `parentJobTitleId` nunca aparecem. `parentJobTitleId` só escolhe o texto do complemento dos cargos inferiores no bloqueio (D12).

Resultado das duas chamadas do detalhe, feitas juntas a cada foco (D15):

| `getJobTitle` | `getJobTitleRoles` | Tela |
| --- | --- | --- |
| Sucesso | Sucesso ou não chamada (sem `users.roles.read`) | Detalhe completo |
| Sucesso | Falha (503, outro erro ou rede) | Detalhe completo, card "Perfis indisponíveis no momento." |
| Sucesso | `FORBIDDEN` | Detalhe sem o card de perfis |
| Falha de rede, com o cargo já na tela | Qualquer | Dados mantidos, faixa de sem conexão (CARG 07.34; D8) |
| Falha, sem o cargo na tela | Qualquer | Estado de erro conforme o código: não encontrado, sem permissão ou erro de carregamento (CARG 07.32, 07.33) |

### 2.3 Resposta da inativação

| Resposta | Campos lidos | Apresentação |
| --- | --- | --- |
| 200 | `JobTitle` | Aviso "Cargo inativado."; detalhe atualizado |
| 409 `JOB_TITLE_HAS_LINKED_USERS` | `details.linkedUsersCount`, `details.effects.pendingInvitationsCount`, `details.effects.subordinatesCount` | Pop-up "Não é possível inativar", com a mensagem e os complementos da seção 6.2 das Mensagens; **Ver colaboradores** e **Entendi** |
| 409 `JOB_TITLE_ALREADY_INACTIVE` | — | Pop-up "Este cargo já foi inativado"; **Ver situação atual** recarrega o detalhe (CARG 07.41) |
| 403 `FORBIDDEN` | — | Pop-up "Sem permissão para esta ação" com **Entendi** (CARG 07.35) |
| 503 `SERVICE_UNAVAILABLE` ou outra falha | — | Pop-up "Não foi possível salvar", com **Tentar novamente** e **Fechar**; recarrega; continua ativo (CARG 07.40) |
| `NETWORK_ERROR` ou `REQUEST_TIMEOUT` | — | Faixa de sem conexão; nada muda (CARG 07.42; D8) |

### 2.4 Fixtures do mock

| Dado | Uso |
| --- | --- |
| `updatedAt` em cada cargo, atualizado em cada alteração do mock | Detalhe (D11) |
| Ocupantes ativos por cargo (`MOCK_JOB_TITLE_LINKED_USERS`, só ocupantes) | Bloqueio (D12) |
| Convites pendentes por cargo | `details.effects.pendingInvitationsCount`; zerados na inativação |
| Interruptor do Serviço de Usuários fora do ar | 503 na inativação e em `getJobTitleRoles` (D12 e D15) |
| Perfis por cargo (`MOCK_JOB_TITLE_ROLE_SEEDS`), com ao menos um cargo sem perfil | Card "Perfis do cargo" com chips e card vazio (D15) |
| Cargos com e sem cargo superior, com cargos abaixo | Complementos do bloqueio e religação na inativação |
