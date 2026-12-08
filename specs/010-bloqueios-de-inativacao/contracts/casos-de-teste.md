# Casos de teste: Bloqueios de inativação e cancelamento de convites

**Spec**: [spec.md](../spec.md) | **Plano**: [plan.md](../plan.md)

Esta tabela liga cada cenário de aceite ao teste automatizado que o cobre (constituição, VI). Não substitui os contratos oficiais:
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml).

Camadas: **U** é unitário (`tests/unit`), **C** é contrato (`tests/contract`), **I** é integração com PostgreSQL (`tests/integration`) e **J** é Jest no aplicativo.

## História 1 — bloqueios corretos

| Cenário | Caso | Serviço | Camada |
| --- | --- | --- | --- |
| 1.1 | Propriedade com colaboradores: 409 `PROPERTY_HAS_LINKED_USERS`, com `linkedUsersCount`, `effects.pendingInvitationsCount` e a versão inalterada | org | U, C |
| 1.2 | Setor em tipo de propriedade: 409 `SECTOR_HAS_LINKED_USERS`, com `propertyTypes`, `effects.pendingInvitationsCount` e `effects.removedJobTitlesCount`; usuários, convites, responsabilidades e cargos não bloqueiam | org | U, C |
| 1.3 | Cargo com ocupantes: 409 `JOB_TITLE_HAS_LINKED_USERS`; cargo sem ocupantes, com convites e cargos de baixo: concluído | org | U, C |
| 1.4 | Exclusão de cargo em lista de setor ou com ocupantes: 409 `JOB_TITLE_IN_USE` | org | U, C |
| 1.5 | Retirada de setor com usuários ativos numa propriedade do tipo: 409 com as propriedades que impediram | org | U, C |
| 1.6 | Retirada de cargo com ocupantes no setor: 409 `JOB_TITLE_HAS_LINKED_USERS` com `jobTitles` (`RN-ORG-203`) | org | U, C |
| 1.7 | As seis operações sem impedimento são concluídas | org | C |
| 1.8 | Toda recusa traz as contagens com valor zero | org | C |
| 1.9 | `users-api` fora do ar: 503 `SERVICE_UNAVAILABLE` e nada gravado. A substituição que só acrescenta é concluída (D10) | org | U, C |
| FR-006 | Sem `If-Match`: 428; versão antiga: 412, nas operações com controle otimista | org | C |

## História 2 — cancelamento dos convites

| Cenário | Caso | Serviço | Camada |
| --- | --- | --- | --- |
| 2.1 | Propriedade inativada com convites: o `org-api` chama `cancelPendingInvitations` com o alvo `propertyIds` e `reason=property_inactivated` | org | U, C |
| 2.1 | Os convites do alvo passam a `invitation_cancelled`, com `reason`, a origem e `operation_key` gravados | users | C, I |
| 2.2 | Alvos e motivos das outras quatro operações (tabela de D3) | org | U |
| 2.2 | Alvo por `sectorId`, `jobTitleId`, `sectorId` com `propertyIds` e `sectorId` com `jobTitleId` | users | U, I |
| 2.3 | Convites já cancelados e usuários em outras situações não mudam nem entram na quantidade | users | U, I |
| 2.4 | A resposta traz `cancelledCount`, e o evento `cancelled` traz o motivo e a origem | users | C |
| 2.5 | Recusa (409) ou falha antes da confirmação: nenhuma chamada a `cancelPendingInvitations`, ou nada confirmado | org | U, C |
| 2.5 | Falha da Auth API: 503, nenhuma situação muda, e a repetição com a mesma chave retoma (D2) | users | U, C |
| D1 | `users-api` falha duas vezes: o `org-api` desfaz a transação e responde 503 | org | U |
| D1 | A confirmação falha depois do cancelamento: 500, evento `InvitationCancellationWithoutStructureChange` e log de erro (exceção da spec) | org | U |
| D5 | Resposta perdida: a repetição com a mesma `operationKey` devolve a mesma quantidade, e a operação é concluída | org, users | U, C |
| D5 | A mesma chave com outro conteúdo: 409 `IDEMPOTENCY_KEY_CONFLICT` | users | C |
| Borda | Operação de Estrutura repetida depois de concluída: zero convites cancelados | org, users | C |

## História 3 — efeitos que não bloqueiam

| Cenário | Caso | Serviço | Camada |
| --- | --- | --- | --- |
| 3.1 | Setor inativado: a lista de cargos fica vazia, a versão da lista sobe, e os cargos continuam ativos e nas listas dos outros setores | org | U, I |
| 3.2 | Cargo inativado ou excluído com cargos de baixo: sem `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, e os cargos de baixo passam ao superior do removido | org | U, C, I |
| 3.3 | Cargo do topo removido: os de baixo vão para o topo | org | U, I |
| 3.4 | A inativação do setor não devolve `activeResponsibilitiesCount` | org | C |

## História 4 — aplicativo

| Cenário | Caso | Camada |
| --- | --- | --- |
| 4.1 | As cinco confirmações mostram a quantidade de convites da consulta prévia, sem dizer que quem convidou será avisado, nos modos mock e API | J |
| 4.1 | Consulta prévia com `blocked`: abre o bloqueio, sem a confirmação | J |
| 4.1 | Estado de carregamento e estado de falha da consulta prévia, conforme a UX/UI (FR-018) | J |
| 4.6 | A confirmação do setor mostra quantos cargos saem da lista | J |
| 4.2 a 4.5 | Bloqueios e textos: são da SPEC-005 a SPEC-008 e das especificações de UX/UI. A verificação é manual, contra os frames, com o resultado na descrição do PR | Manual |

## Consulta prévia (FR-017)

| Caso | Serviço | Camada |
| --- | --- | --- |
| As cinco consultas devolvem as mesmas contagens que o 409 da ação para o mesmo estado | org | U, C |
| Sem impedimento: `blocked: false`, `code: null` e `details` com os efeitos | org | C |
| Permissão e escopo da ação: 403 sem a permissão | org | C |
| Registro já inativo: o mesmo 409 da ação | org | C |
| `users-api` fora do ar: 503 | org | C |
| Retirada com identificador fora da lista atual: 400 | org | C |

## Contagens e autenticação entre serviços

| Caso | Serviço | Camada |
| --- | --- | --- |
| `countPropertyUserLinks` devolve `pendingInvitationsCount`, 0 para propriedade sem convites ou desconhecida (FR-010) | users | C, I |
| `countStructureUserLinks`: por setor, por cargo e por setor e cargo, com o critério de `countSectorUserLinks` (FR-011) | users | C, I |
| `countStructureUserLinks` com `users.links.read` só com escopo: 403 `FORBIDDEN` | users | C |
| Rotas novas fora de `local` e `test`: sem token de serviço, 401; com serviço fora de `x-sura-consumidor`, 403 (ADR-031) | users | C |
| A lista de consumidores conferida pela implementação é a do contrato (`test_ListaDeConsumidoresEAMesmaDoContratoDeUsuarios`) | users | C |
| O `org-api` envia o token de serviço em `Authorization` e o do usuário em `X-Forwarded-Authorization` | org | U |
| Os clientes da Auth API do `users-api` enviam o token de serviço | users | U |
| Migração `user033a`: `upgrade head` cria as colunas e os índices (`test_AlembicMigrations.py`) | users | U |
