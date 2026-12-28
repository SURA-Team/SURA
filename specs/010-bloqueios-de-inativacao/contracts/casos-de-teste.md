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
| 2.4 | A resposta 200 das cinco operações traz `effects.cancelledInvitationsCount` igual ao `cancelledCount` recebido, e zero sem convites ou na substituição que só acrescenta (D19, DEC-061 q2) | org | U, C |
| 2.5 | Recusa (409) ou falha antes da confirmação: nenhuma chamada a `cancelPendingInvitations`, ou nada confirmado | org | U, C |
| 2.5 | Falha da Auth API: 503, nenhuma situação muda, e a repetição com a mesma chave retoma (D2) | users | U, C |
| D1 | `users-api` responde 503 duas vezes: o `org-api` desfaz a transação e responde 503, sem o evento da exceção | org | U |
| D21 | A chamada acontece mesmo com a contagem em zero; a substituição que só acrescenta e o tipo sem propriedade não chamam, e nenhum alvo de `replacePropertyTypeSectors` vai sem `propertyIds` | org | U |
| D22 | Sem resposta depois da repetição: 503 e evento `InvitationCancellationWithoutStructureChange` com `cancellationOutcome: "unknown"`. Resposta 4xx: 503, sem repetição e sem o evento | org | U |
| D23 | Envios incompletos do convite cancelado são apagados | users | U, I |
| D24 | Mais de 100 itens retirados: blocos de 100, quantidades somadas; falha depois de um bloco concluído, evento com `"partial"` | org | U |
| D1 | A confirmação falha depois do cancelamento: 500, evento `InvitationCancellationWithoutStructureChange` e log de erro (exceção da spec) | org | U |
| D5 | Resposta perdida: a repetição com a mesma `operationKey` devolve a mesma quantidade, e a operação é concluída | org, users | U, C |
| D5 | A mesma chave com outro motivo ou outra origem: 409 `IDEMPOTENCY_KEY_CONFLICT`. Só com outros alvos: sem conflito (plano, D27) | users | C |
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
| 4.1 | As cinco confirmações mostram a quantidade de convites da consulta prévia, sem dizer que quem convidou será avisado, nos modos mock e API (PROP, SET, CARG 10.01; VINC 10.01 e 10.04); sem convites, a linha não aparece (10.02; VINC 10.02 e 10.05) | J |
| 4.1 | Consulta prévia com `blocked`: abre o bloqueio, sem a confirmação | J |
| 4.1 | Estado de carregamento da consulta prévia | J |
| FR-024 | A confirmação do cargo mostra quantos cargos logo abaixo passam ao cargo superior, de `effects.subordinatesCount` (CARG 10.01 e 10.02; DEC-083 q3) | J |
| 4.2 | Bloqueio da propriedade: usuários em "O que impede" e, à parte, os convites que seriam cancelados, com **Ver colaboradores** e **Entendi** (PROP 10.03) | J |
| 4.3 | Bloqueio do setor: tipos de propriedade em "O que impede" e **Ver colaboradores**, que abre a busca de usuários filtrada pelo setor, e **Abrir Vínculos → Propriedades** (SET 10.03; DEC-083 q4) | J |
| 4.4 | Retiradas bloqueadas em Vínculos: propriedades com as pessoas ativas (VINC 10.03) ou cargos com pessoas ativas (VINC 10.06), sem convites como impedimento, só com **Entendi** | J |
| 4.5 | Nenhum texto de bloqueio ou retirada cita convites, responsabilidades ou cargos ativos como impedimento: revisão das Mensagens e das telas contra os frames 10.x, com o resultado na descrição do PR | Manual |
| 4.6 | A confirmação do setor informa que os cargos saem da lista e continuam ativos nos demais (SET 10.01 e 10.02) | J |
| 4.7 | Aviso de sucesso com a quantidade de `effects.cancelledInvitationsCount` nas cinco ações (PROP, SET, CARG 10.04 e VINC 10.07, nas duas listas); com zero ou sem o campo, o aviso das specs das telas | J |
| 4.8 | Serviço de Usuários fora (503): a tela diz que nada foi alterado e nenhum convite foi cancelado, com **Tentar novamente** e **Fechar** (PROP, SET, CARG 10.05 e VINC 10.08); na inativação, o título é "Não foi possível inativar agora", também no CARG 10.05 (DEC-083 q2) | J |
| 4.9 | Consulta prévia com falha: a confirmação não abre, e a tela segue o padrão do 10.05, com **Tentar novamente** e **Fechar** (DEC-083 q1) | J |
| Serviços | As cinco consultas prévias e `effects.cancelledInvitationsCount` nos modos API e mock; os mocks seguem os bloqueios do ADR-052 (D25) | J |
| Frames | Conferência de cada tela com os frames 10.x pelo MCP do Figma, com o resultado, tela por tela, na descrição do PR | Manual |

## Consulta prévia (FR-017)

| Caso | Serviço | Camada |
| --- | --- | --- |
| As cinco consultas devolvem as mesmas contagens que o 409 da ação para o mesmo estado | org | U, C |
| Sem impedimento: `blocked: false`, `code: null` e `details` com os efeitos | org | C |
| Permissão e escopo da ação: 403 sem a permissão | org | C |
| Registro já inativo: o mesmo 409 da ação | org | C |
| `users-api` fora do ar: 503 | org | C |
| Retirada com identificador fora da lista atual: 400, com `details.field` igual a `sectorId` ou `jobTitleId` | org | C |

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
