---

description: "Lista de tarefas da SPEC-010 — Bloqueios de inativação e cancelamento de convites"
---

# Tarefas: Bloqueios de inativação e cancelamento de convites

**Entrada**: documentos de desenho em `specs/010-bloqueios-de-inativacao/`

**Tarefa no Suricato**: SPEC-010 — Bloqueios de inativação e cancelamento de convites. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (D1 a D25), [data-model.md](data-model.md), [contracts/casos-de-teste.md](contracts/casos-de-teste.md), [quickstart.md](quickstart.md), o [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), o [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml) e o [ADR-052 — Bloqueios de inativação e de retirada de vínculo](../../docs/02-arquitetura/adrs/ADR-052-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada por "(cenário X.Y)". O cenário 4.5, revisão de textos, tem verificação manual descrita, com o resultado na descrição do PR (princípio VI da constituição).

**Organização**: as tarefas são agrupadas por história de usuário. O backend vem antes do aplicativo (D17), e o `users-api` antes do `org-api` (plano, "Ordem de entrega").

**Entregas de outros papéis**: a revisão das Mensagens de Estrutura Organizacional e de Vínculos (FR-021) e a descrição dos estados nas especificações de UX/UI (FR-022) são da UX/UI, e a validação do SC-005 é feita com ela; não são tarefas desta lista. T064 confere as Mensagens, e T074, as telas.

**Tarefas em espera**: T057 a T064 e T067 a T074, todas de tela, ficam abertas até as SPEC-006, 007 e 008 estarem na `dev` (D17). T080 a T084, que vieram das SPEC-006, 007, 008 e 012, esperam também a SPEC-012 na `dev`: esta spec é a última das cinco a receber merge (DEC-122 q1, D31 no plano). As demais não dependem delas: o backend inteiro, os serviços do aplicativo (T066 e T079) e o acabamento. Não há `[NEEDS CLARIFICATION]` em aberto: a DEC-083 respondeu os quatro pontos.

Escreva em português do Brasil.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US4)

## Convenções de caminho

- `users-api`: `services/users-api/src/users_api/` e `services/users-api/tests/`
- `org-api`: `services/org-api/src/org_api/` e `services/org-api/tests/`
- Aplicativo: `apps/mobile/src/`

---

## Fase 1: Preparação

**Objetivo**: configuração dos dois serviços para as chamadas desta spec.

- [x] T001 [P] Acrescentar ao `org-api` a configuração do segredo do serviço `estrutura-organizacional` (`SERVICE_CLIENT_SECRET`) e o timeout próprio do cancelamento (`USERS_API_CANCELLATION_TIMEOUT_SECONDS`, padrão 15) (D10 e D11) em services/org-api/src/org_api/settings.py e no `.env.example` do serviço, sem valor real versionado
- [x] T002 [P] Conferir que o identificador `estrutura-organizacional` está no cadastro de serviços da Auth API (services/auth-api/src/auth_api/domain/service_client.py, `REGISTERED_SERVICES`) e pode pedir token com `aud=usuarios`, e registrar na descrição do PR o que foi conferido (D11)

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: token de serviço, alvo de contagem e de cancelamento, migração e contagens reais. Nenhuma história começa antes desta fase.

### `users-api`

- [x] T003 [P] Teste unitário de que os clientes da Auth API enviam o token de serviço em `Authorization` (D11) em services/users-api/tests/unit/test_AuthApiServiceToken.py
- [x] T004 Enviar o token de serviço, com o provedor de services/users-api/src/users_api/infrastructure/clients/service_token.py, em services/users-api/src/users_api/infrastructure/clients/auth_api_temporary_password_revoker.py e auth_api_temporary_password_issuer.py, com a constante do destino `autenticacao-e-acessos` em service_token.py e a ligação em services/users-api/src/users_api/api/dependencies.py (D11; depende de T003)
- [x] T005 [P] Teste unitário do alvo: pelo menos um campo, correspondência de todos os campos informados, convites só em `invited` e `invitation_expired`, colaboradores só em `active`, `registration_pending` e `blocked` em services/users-api/tests/unit/test_InvitationTarget.py
- [x] T006 Criar o valor de domínio do alvo em services/users-api/src/users_api/domain/invitation_target.py, com os campos de data-model.md `Alvo.property_ids`, `Alvo.sector_id` e `Alvo.job_title_id` (D3 e D4; depende de T005)
- [x] T007 Criar a migração services/users-api/alembic/versions/20261208_user033a_invitation_cancellation_origin.py, com `down_revision = "20261210_spec017a"` (a head da `dev` depois do merge de 2026-12-17; antes era `20261029_user032b`), e atualizar services/users-api/src/users_api/infrastructure/database/models.py com as colunas de data-model.md `invitation_cancellations.operation_key`, `invitation_cancellations.reason`, `invitation_cancellations.origin_operation`, `invitation_cancellations.origin_resource_type` e `invitation_cancellations.origin_resource_id`, o índice único (`operation_key`, `user_id`) e os índices de `user_official_links.sector_id` e `user_official_links.job_title_id` (D12)
- [x] T008 Estender services/users-api/tests/unit/test_AlembicMigrations.py para `upgrade head` com a `user033a` (colunas e, por asserção própria, porque a comparação atual só olha colunas, os índices) e o `downgrade` dela (depende de T007)
- [x] T009 [P] Testes de contrato e de integração de `countPropertyUserLinks` com `pendingInvitationsCount`, 0 para propriedade sem convites ou desconhecida (FR-010) em services/users-api/tests/contract/test_user_links_contract.py e services/users-api/tests/integration/test_PostgresPropertyLinkCounts.py
- [x] T010 [P] Testes de contrato e de integração de `countStructureUserLinks` por setor, por cargo e por setor e cargo, com o critério de `countSectorUserLinks`, e 403 `FORBIDDEN` com `users.links.read` só com escopo (FR-011, D14) em services/users-api/tests/contract/test_structure_link_counts_contract.py e services/users-api/tests/integration/test_PostgresStructureLinkCounts.py
- [x] T011 Devolver `pendingInvitationsCount` em `countPropertyUserLinks` e implementar a contagem pelo alvo em services/users-api/src/users_api/application/user_link_queries.py e services/users-api/src/users_api/infrastructure/postgres_user_link_repository.py (FR-010 e FR-011; depende de T006, T009)
- [x] T012 Criar a rota `GET /users/structure-link-counts` (`countStructureUserLinks`), com schemas, permissão `users.links.read` sem escopo e o consumidor `estrutura-organizacional`, em services/users-api/src/users_api/api/routes.py, schemas.py e internal_auth.py (FR-011, FR-013, D4 e D14; depende de T010, T011)
- [x] T013 Teste de contrato das rotas internas fora de `local` e `test`: sem token de serviço, 401; serviço fora de `x-sura-consumidor`, 403; e a lista de consumidores igual à do contrato (`test_ListaDeConsumidoresEAMesmaDoContratoDeUsuarios`), com `countStructureUserLinks`; T044 acrescenta `cancelPendingInvitations` à mesma lista, em services/users-api/tests/contract/test_internal_service_auth_contract.py (ADR-031; depende de T012)

### `org-api`

- [x] T014 [P] Teste unitário de que os clientes do `users-api` enviam o token de serviço em `Authorization`, com `aud=usuarios`, e o token do usuário em `X-Forwarded-Authorization` (D11) em services/org-api/tests/unit/test_UsersApiServiceToken.py
- [x] T015 Criar o emissor do token de serviço com o `ServiceTokenProvider` do `sura-common` em services/org-api/src/org_api/infrastructure/clients/service_token.py, no molde do `users-api`, e enviá-lo em todas as chamadas do `UsersApiLinkCountClient` (users_api_collaborator_counter.py), com a ligação em services/org-api/src/org_api/api/dependencies.py. Os clientes novos (T016 e T045) usam o mesmo emissor; users_api_official_link_client.py, users_api_property_manager_directory.py e users_api_user_lookup.py ficam com a TASK-USER-034 (D11; depende de T001, T014)
- [x] T016 Criar o cliente de `countStructureUserLinks` em services/org-api/src/org_api/infrastructure/clients/users_api_structure_link_counter.py, com timeout de 2 s e uma repetição, 503 sem resposta e 403 repassado como 403 (`raise_forbidden_from`), e trocar pelas contagens reais os zeros fixos de services/org-api/src/org_api/infrastructure/repositories/property_type_sector_link_inspector.py e sector_list_job_title_usage_inspector.py, com as portas sector_link_inspector.py (sem `active_responsibilities_count`) e job_title_usage_inspector.py e a ligação em services/org-api/src/org_api/api/dependencies.py. Ler também `pendingInvitationsCount` de `countPropertyUserLinks` em users_api_collaborator_counter.py, sem cache quando a contagem decide a inativação. Contar em blocos de até 100 (D24) (FR-007, D4, D10 e D14; depende de T012, T015)
- [x] T017 [P] Criar o valor da avaliação em services/org-api/src/org_api/domain/operation_impact.py, com os campos de data-model.md `Avaliação.blocked`, `Avaliação.code` e `Avaliação.details`, e o teste em services/org-api/tests/unit/test_OperationImpact.py (D6)
- [x] T018 Ajustar services/org-api/src/org_api/application/errors.py e services/org-api/src/org_api/api/errors.py para devolver `details` com as contagens que bloqueiam e `details.effects`, com os valores zero, sem `pendingInvitationsCount` na raiz de `details` (FR-005, D9), e o teste em services/org-api/tests/unit/test_ApiErrors.py

**Ponto de verificação**: contagens reais disponíveis no `users-api` e consumidas pelo `org-api` com o token de serviço.

---

## Fase 3: História de usuário 1 — Inativar ou retirar o vínculo com os bloqueios corretos (P1) 🎯 MVP

**Objetivo**: as seis operações recusam só pelos impedimentos do ADR-052 e da TASK-DOC-066, com as contagens reais e `details.effects`.

**Teste independente**: com o `users-api` real ou os mocks do contrato, executar cada operação com e sem impedimento e conferir código, `details` e o registro inalterado.

### Testes da história de usuário 1

- [x] T019 [P] [US1] Teste de contrato (cenário 1.1): propriedade com colaboradores, 409 `PROPERTY_HAS_LINKED_USERS` com `linkedUsersCount` e `effects.pendingInvitationsCount`, versão inalterada, em services/org-api/tests/contract/test_property_inactivation_blocks_contract.py
- [x] T020 [P] [US1] Teste de contrato (cenário 1.2): setor em tipo de propriedade, 409 `SECTOR_HAS_LINKED_USERS` com `propertyTypes`, `effects.pendingInvitationsCount` e `effects.removedJobTitlesCount`; usuários, convites, responsabilidades e cargos não bloqueiam, em services/org-api/tests/contract/test_sector_inactivation_blocks_contract.py
- [x] T021 [P] [US1] Teste de contrato (cenário 1.3): cargo com ocupantes, 409 `JOB_TITLE_HAS_LINKED_USERS`; cargo sem ocupantes, com convites e cargos de baixo, concluído, em services/org-api/tests/contract/test_job_title_inactivation_blocks_contract.py
- [x] T022 [P] [US1] Teste de contrato (cenário 1.4): exclusão de cargo em lista de setor ou com ocupantes, 409 `JOB_TITLE_IN_USE` com `sectorsCount` e `linkedUsersCount`, em services/org-api/tests/contract/test_job_titles_lifecycle_contract.py
- [x] T023 [P] [US1] Teste de contrato (cenário 1.5): retirada de setor com usuários ativos numa propriedade do tipo, 409 com as propriedades que impediram, em services/org-api/tests/contract/test_property_type_sectors_users_api_contract.py
- [x] T024 [P] [US1] Teste de contrato (cenário 1.6): retirada de cargo com ocupantes no setor, 409 `JOB_TITLE_HAS_LINKED_USERS` com `jobTitles` (`RN-ORG-203`), em services/org-api/tests/contract/test_sector_job_titles_contract.py
- [x] T025 [P] [US1] Teste de contrato (cenários 1.7 e 1.8 e FR-006): as seis operações sem impedimento são concluídas; toda recusa traz as contagens com valor zero; sem `If-Match`, 428, e versão antiga, 412, em services/org-api/tests/contract/test_inactivation_blocks_contract.py
- [x] T026 [P] [US1] Teste de contrato (cenário 1.9): `users-api` fora do ar, 503 `SERVICE_UNAVAILABLE` sem nada gravado nas seis operações; a substituição que só acrescenta é concluída sem o `users-api` (D10), em services/org-api/tests/contract/test_inactivation_users_api_unavailable_contract.py
- [x] T027 [P] [US1] Testes unitários das avaliações `assess_*` das seis operações, com os impedimentos e efeitos da tabela de data-model.md "Impedimentos e efeitos por operação", em services/org-api/tests/unit/test_OperationAssessments.py

### Implementação da história de usuário 1

- [x] T028 [US1] Implementar a avaliação e a recusa de `inactivateProperty` com `countPropertyUserLinks` (`linkedUsersCount` e `effects.pendingInvitationsCount`) em services/org-api/src/org_api/application/property_service.py (FR-001; depende de T016 a T018)
- [x] T029 [P] [US1] Implementar a avaliação e a recusa de `inactivateSector` só pelo vínculo com tipo de propriedade, com `effects.pendingInvitationsCount` (de `countStructureUserLinks` com `sectorId`) e `effects.removedJobTitlesCount`, em services/org-api/src/org_api/application/sector_service.py (FR-002 e FR-008)
- [x] T030 [P] [US1] Implementar a avaliação e a recusa de `inactivateJobTitle` por ocupantes ativos, com `effects.pendingInvitationsCount` e `effects.subordinatesCount`, e de `deleteJobTitle` com `JOB_TITLE_IN_USE`, em services/org-api/src/org_api/application/job_title_service.py (FR-003 e D9)
- [x] T031 [P] [US1] Implementar a avaliação e a recusa da retirada de setor do tipo com `countSectorUserLinks`, com os convites de cada propriedade em `effects.pendingInvitationsCount` dela e o total em `details.effects.pendingInvitationsCount`, em services/org-api/src/org_api/application/property_type_sector_service.py. Só os usuários ativos bloqueiam: mudar `SectorLinkCount.blocks_removal` em application/ports/sector_link_counter.py e devolver o total pelo inspetor (application/ports/property_type_sector_inspector.py e infrastructure/clients/users_api_property_type_sector_inspector.py), com o teste services/org-api/tests/unit/test_UsersApiPropertyTypeSectorInspector.py atualizado (FR-004 e D21)
- [x] T032 [P] [US1] Implementar a avaliação e a recusa da retirada de cargo do setor com `countStructureUserLinks` (`sectorId` e os `jobTitleId` retirados), com `details.jobTitles` e o total de convites (`RN-ORG-203`), em services/org-api/src/org_api/application/sector_job_title_service.py (FR-004)
- [x] T033 [US1] Aplicar o 503 `SERVICE_UNAVAILABLE` das seis operações quando o `users-api` não responde, exceto na substituição que só acrescenta (FR-007, D10), nos serviços de T028 a T032

**Ponto de verificação**: a regra de bloqueio está correta mesmo sem o cancelamento dos convites.

---

## Fase 4: História de usuário 2 — Cancelar os convites pendentes afetados (P1)

**Objetivo**: ao concluir, as cinco operações cancelam os convites do alcance, numa operação só com o `users-api` (D1), e a resposta 200 informa quantos foram cancelados (D19).

**Teste independente**: inativar uma propriedade sem usuários ativos e com convites pendentes e conferir a situação dos convites, o motivo, a origem e `effects.cancelledInvitationsCount`.

### Testes da história de usuário 2

- [x] T034 [P] [US2] Testes de contrato e de integração do `users-api` (cenários 2.1 e 2.4): `cancelPendingInvitations` passa os convites do alvo a `invitation_cancelled`, devolve `cancelledCount` e grava o motivo, a origem e a `operation_key`; o evento `cancelled` traz o motivo e a origem, em services/users-api/tests/contract/test_pending_invitation_cancellations_contract.py e services/users-api/tests/integration/test_PostgresPendingInvitationCancellations.py
- [x] T035 [P] [US2] Testes unitários e de integração do `users-api` (cenários 2.2 e 2.3): alvos por `sectorId`, `jobTitleId`, `sectorId` com `propertyIds` e `sectorId` com `jobTitleId`; convites já cancelados e usuários em outras situações não mudam nem contam, em services/users-api/tests/unit/test_InvitationBatchCancellation.py e services/users-api/tests/integration/test_PostgresPendingInvitationTargets.py
- [x] T036 [P] [US2] Testes do `users-api` (cenário 2.5 e D5): falha da Auth API, 503 sem mudança de situação e retomada com a mesma chave; mesma chave com outro motivo ou outra origem, 409 `IDEMPOTENCY_KEY_CONFLICT` (outros alvos: plano, "Pendências"); envio incompleto do convite apagado na conclusão (D23); convite que sai da situação pendente entre os passos 1 e 3 não conta, em services/users-api/tests/unit/test_InvitationBatchCancellationFailures.py e services/users-api/tests/contract/test_pending_invitation_cancellations_idempotency_contract.py
- [x] T037 [P] [US2] Testes do `org-api` (cenários 2.1, 2.2 e 2.5): cada uma das cinco operações chama `cancelPendingInvitations` com os alvos e o motivo da tabela de D3; a chamada acontece mesmo com a contagem em zero; a substituição que só acrescenta e o tipo sem propriedade não chamam, e nenhum alvo de `replacePropertyTypeSectors` vai sem `propertyIds` (D21); mais de 100 itens vão em blocos (D24); na recusa ou na falha antes da confirmação, nada é cancelado ou confirmado, em services/org-api/tests/unit/test_InvitationCancellationOnCompletion.py e services/org-api/tests/contract/test_inactivation_cancellation_contract.py
- [x] T038 [P] [US2] Testes unitários do `org-api` (D1, D5, D13, D22 e D24): os quatro resultados da tabela de D22 (503 do `users-api` e 4xx sem evento; sem resposta, 503 com o evento e `cancellationOutcome: "unknown"`; 4xx sem repetição) e o bloco que falha depois de outro concluído (`"partial"`); resposta perdida, a repetição com a mesma `operationKey` conclui; a confirmação falha depois do cancelamento, 500, evento `InvitationCancellationWithoutStructureChange` com `success=false` e log de erro, em services/org-api/tests/unit/test_InvitationCancellationFailures.py
- [x] T039 [P] [US2] Teste de contrato do `org-api` (D19 e cenário 2.4): a resposta 200 das cinco operações traz `effects.cancelledInvitationsCount` igual ao `cancelledCount` recebido, e zero sem convites ou na substituição que só acrescenta; `data` igual ao de antes, em services/org-api/tests/contract/test_completion_effects_contract.py
- [x] T040 [P] [US2] Teste de contrato e integração (caso de borda): a mesma operação de Estrutura repetida depois de concluída não cancela de novo e devolve zero, em services/org-api/tests/contract/test_repeated_operation_contract.py

### Implementação da história de usuário 2

- [x] T041 [US2] Implementar o cancelamento em lote em services/users-api/src/users_api/application/invitation_batch_cancellation.py: registro pendente por convite, revogação na Auth API com o `id` do registro como `Idempotency-Key`, segunda transação que passa a `invitation_cancelled` só os ainda pendentes, retomada pela chave e conflito de chave (motivo ou origem diferente), gravando data-model.md `invitation_cancellations.operation_key`, `invitation_cancellations.reason`, `invitation_cancellations.origin_operation`, `invitation_cancellations.origin_resource_type` e `invitation_cancellations.origin_resource_id` (D2, D5 e D12; depende de T004, T006, T007)
- [x] T042 [US2] Implementar a leitura dos registros pendentes por chave, a confirmação, com a exclusão dos envios incompletos do convite (D23), e a substituição de cancelamento pendente em services/users-api/src/users_api/infrastructure/postgres_invitation_repository.py e o motivo e a origem do cancelamento em services/users-api/src/users_api/domain/invitation.py (depende de T041)
- [x] T043 [US2] Registrar a auditoria `InvitationCancelled` e `TemporaryPasswordRevoked` com `reason`, `origin` e `operationKey` em `metadata`, e o autor lido do token encaminhado, em services/users-api/src/users_api/domain/audit.py, e o evento `cancelled` com os mesmos campos em `invitation_events.details` (D13)
- [x] T044 [US2] Criar a rota `POST /users/invitations/pending-cancellations` (`cancelPendingInvitations`), com schemas, token de serviço obrigatório, consumidor `estrutura-organizacional` e sem permissão de usuário, em services/users-api/src/users_api/api/routes.py, schemas.py e internal_auth.py, e acrescentá-la a services/users-api/tests/contract/test_internal_service_auth_contract.py (FR-012, FR-013 e D14; depende de T041 a T043)
- [x] T045 [US2] Criar o cliente de `cancelPendingInvitations` no `org-api`, com a `operationKey` (UUID por requisição), timeout de `USERS_API_CANCELLATION_TIMEOUT_SECONDS`, uma repetição com a mesma chave (nunca em 4xx), os resultados de D22 e os blocos de D24, em services/org-api/src/org_api/infrastructure/clients/users_api_invitation_canceller.py e a porta em services/org-api/src/org_api/application/ports/ (D1, D5 e D10; depende de T015, T044)
- [x] T046 [US2] Acrescentar o `before_commit` às gravações das cinco operações, cada uma numa transação única com a trava de data-model.md "Serviço de Estrutura Organizacional", em services/org-api/src/org_api/infrastructure/repositories/postgres_property_repository.py, postgres_sector_repository.py, postgres_job_title_repository.py, postgres_property_type_sector_repository.py e postgres_sector_job_title_repository.py, e nas versões em memória. A propriedade mantém a gravação de `property_managers` da SPEC-013, e o `save` do cargo, hoje sem trava, passa a ter a da árvore (D1 e D18)
- [x] T047 [US2] Montar, nos casos de uso das cinco operações, o `before_commit` com a avaliação de T028 a T032 (refeita depois da trava) e o cancelamento de T045, com os alvos e motivos da tabela de D3 e as condições de D21, em services/org-api/src/org_api/application/property_service.py, sector_service.py, job_title_service.py, property_type_sector_service.py e sector_job_title_service.py (FR-014 e FR-015; depende de T045, T046)
- [x] T048 [US2] Registrar a exceção da spec: falha da confirmação depois do cancelamento, com 500 `INTERNAL_ERROR`, e resultado desconhecido ou parcial, com 503 (D22 e D24); evento `InvitationCancellationWithoutStructureChange` com `success=false`, `cancellationOutcome`, `operationKey`, operação, recurso e correlação, e log de erro, e levar `operationKey` e `cancelledInvitationsCount` à auditoria de cada operação, somados ao `endedResponsibilities` que `PropertyInactivated` já leva (SPEC-013), em services/org-api/src/org_api/domain/audit.py e nos casos de uso de T047 (D13; depende de T047)
- [x] T049 [US2] Devolver na resposta 200 das cinco operações o envelope com `effects`, conforme data-model.md `CompletedOperationEffects.cancelledInvitationsCount`, montado com `build_success_response` mais `effects` na rota, sem mudar o `sura-common`, em services/org-api/src/org_api/api/routes/properties.py, sectors.py, job_titles.py e property_types.py (D19, DEC-061 q2; depende de T047)

**Ponto de verificação**: as cinco operações concluídas cancelam os convites e informam a quantidade; com falha, nada é aplicado.

---

## Fase 5: História de usuário 3 — Efeitos que não bloqueiam (P2)

**Objetivo**: retirada dos cargos da lista do setor inativado e herança do cargo superior.

**Teste independente**: um setor com cargos na lista e um cargo com cargos de baixo, sem outros impedimentos.

### Testes da história de usuário 3

- [x] T050 [P] [US3] Testes unitário e de integração (cenário 3.1): setor inativado, lista de cargos vazia, versão da lista + 1, cargos ativos e nas listas dos outros setores, em services/org-api/tests/unit/test_SectorInactivationEffects.py e services/org-api/tests/integration/test_PostgresSectorInactivation.py
- [x] T051 [P] [US3] Testes unitário, de contrato e de integração (cenários 3.2 e 3.3): cargo inativado ou excluído com cargos de baixo, sem `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, e os de baixo passam ao superior do removido, ou ao topo, em services/org-api/tests/unit/test_JobTitleInheritance.py, services/org-api/tests/contract/test_job_titles_lifecycle_contract.py e services/org-api/tests/integration/test_PostgresJobTitleTree.py
- [x] T052 [P] [US3] Teste de contrato (cenário 3.4): a inativação do setor não devolve `activeResponsibilitiesCount`, em services/org-api/tests/contract/test_sector_maintenance_contract.py

### Implementação da história de usuário 3

- [x] T053 [US3] Apagar as linhas de `sector_job_titles` do setor e subir a versão em `sector_job_title_versions` na transação da inativação do setor, e tirar `activeResponsibilitiesCount` da resposta, em services/org-api/src/org_api/infrastructure/repositories/postgres_sector_repository.py e services/org-api/src/org_api/application/sector_service.py (FR-008, D8; depende de T046)
- [x] T054 [US3] Religar os cargos diretamente abaixo ao superior do removido, ou ao topo, com `pg_advisory_xact_lock(57001)`, na inativação e antes de apagar na exclusão, em services/org-api/src/org_api/infrastructure/repositories/postgres_job_title_repository.py e services/org-api/src/org_api/application/job_title_service.py, e levar os cargos religados à auditoria (FR-009, D7 e D13)
- [x] T055 [US3] Retirar `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` do código e do tratador em services/org-api/src/org_api/api/errors.py e services/org-api/src/org_api/application/errors.py, e atualizar os testes que descrevem a regra antiga em services/org-api/tests/: contract/test_job_title_tree_contract.py, contract/test_job_titles_lifecycle_contract.py, contract/test_authorization_responses_contract.py, contract/test_sector_maintenance_contract.py, unit/test_JobTitleServiceLifecycle.py e unit/test_SectorServiceMaintenance.py (FR-009)

### Histórico dos efeitos (vindo da SPEC-012)

**Em espera**: T080 e T081 começam depois do merge da SPEC-012 na `dev` e de um novo merge nesta branch (DEC-122 q1, D31 no plano).

- [x] T080 [US3] Testes unitário e de integração (cenário 3.5, FR-025): o setor inativado que perde a lista de cargos grava o item de vínculos no histórico do setor e no de cada cargo retirado, com `origin` `sectorInactivated`; cada cargo religado pela inativação ou pela exclusão do superior grava o item no próprio histórico, com `parentJobTitleInactivated` ou `parentJobTitleDeleted`; com falha na gravação do item, a operação é desfeita e nenhum convite é cancelado, em services/org-api/tests/unit/test_StructureEffectsHistory.py e services/org-api/tests/integration/test_PostgresStructureHistory.py (research da SPEC-012, D6 e D14)
- [x] T081 [US3] Gravar esses itens na transação única, com a inserção antes do `before_commit` de T047, pelo `history` da SPEC-012, em services/org-api/src/org_api/infrastructure/repositories/postgres_sector_repository.py e postgres_job_title_repository.py (FR-025; era a T028 da SPEC-012; depende de T053, T054 e T080)

**Ponto de verificação**: a estrutura fica consistente depois de inativar setor e cargo.

---

## Fase 6: História de usuário 4 — Aviso de convites a cancelar e detalhe dos bloqueios (P2)

**Objetivo**: consulta prévia no backend; no aplicativo, a quantidade de convites a cancelar nas cinco confirmações, a quantidade cancelada no aviso de sucesso e os bloqueios e o 503 conforme os frames 10.x (D16, D19 e D20).

**Em espera**: só T056, T065, T066 e T079 são feitas antes das SPEC-006, 007 e 008 na `dev`. T057 a T064 e T067 a T074 ficam abertas.

**Teste independente**: pelas telas, nos modos API e mock, abrir cada confirmação com e sem convites, concluir com convites, provocar cada bloqueio e o 503, e conferir contra os frames.

### Testes da história de usuário 4

- [x] T056 [P] [US4] Testes unitário e de contrato das cinco consultas prévias (FR-017): mesmas contagens do 409 da ação; sem impedimento, `blocked: false`, `code: null` e `details` com os efeitos; 403 sem a permissão; registro já inativo, o mesmo 409; `users-api` fora, 503; retirada com identificador fora da lista atual, 400, em services/org-api/tests/contract/test_operation_impact_contract.py
- [x] T057 [P] [US4] Teste Jest (cenário 4.1): as cinco confirmações mostram a quantidade de convites da consulta prévia, sem dizer que quem convidou será avisado (PROP, SET e CARG 10.01; VINC 10.01 e 10.04), e sem convites a linha não aparece (PROP, SET e CARG 10.02; VINC 10.02 e 10.05); consulta prévia com `blocked` abre o bloqueio sem a confirmação, nos modos API e mock, em apps/mobile/src/features/{properties,sectors,job-titles,links}/__tests__/*-confirmation-impact.test.js
- [x] T058 [P] [US4] Teste Jest (cenário 4.2): bloqueio da propriedade com os usuários em "O que impede" e, à parte, os convites que seriam cancelados, com **Ver colaboradores** e **Entendi** (PROP 10.03), em apps/mobile/src/features/properties/__tests__/property-inactivation-block.test.js
- [x] T059 [P] [US4] Teste Jest (cenário 4.3): bloqueio do setor com os tipos de propriedade em "O que impede" e **Ver colaboradores**, que abre a busca de usuários filtrada pelo setor (SET 10.03); a ação **Abrir Vínculos → Propriedades** é testada em T073, em apps/mobile/src/features/sectors/__tests__/sector-inactivation-block.test.js
- [x] T060 [P] [US4] Teste Jest (cenário 4.4): retirada de setor do tipo bloqueada lista as propriedades com as pessoas ativas de cada uma (VINC 10.03), e a de cargo do setor lista os cargos com pessoas ativas (VINC 10.06), sem citar convites como impedimento e só com **Entendi** (DEC-033 q5), em apps/mobile/src/features/links/__tests__/link-removal-blocks.test.js
- [x] T061 [P] [US4] Teste Jest (cenário 4.6): a confirmação do setor informa que os cargos saem da lista e continuam ativos nos demais (SET 10.01 e 10.02), em apps/mobile/src/features/sectors/__tests__/sector-confirmation-job-titles.test.js
- [x] T062 [P] [US4] Teste Jest (cenário 4.7): depois de concluir com `effects.cancelledInvitationsCount` > 0, o aviso de sucesso informa quantos convites foram cancelados (PROP, SET e CARG 10.04; VINC 10.07, nas duas listas); com zero ou sem o campo, vale o aviso das specs das telas, em apps/mobile/src/features/{properties,sectors,job-titles,links}/__tests__/*-success-notice.test.js
- [x] T063 [P] [US4] Teste Jest (cenário 4.8): com 503 na ação, a tela informa que nada foi alterado e nenhum convite foi cancelado, com **Tentar novamente** e **Fechar** (PROP, SET e CARG 10.05; VINC 10.08), em apps/mobile/src/features/{properties,sectors,job-titles,links}/__tests__/*-unavailable.test.js
- [x] T064 [US4] Verificação manual (cenário 4.5): revisar os textos de bloqueio e de retirada das telas e das Mensagens de Estrutura Organizacional e de Vínculos contra os frames 10.x e confirmar que nenhum cita convites, responsabilidades ou cargos ativos como impedimento nem promete aviso a quem convidou (DEC-060); registrar o resultado, texto por texto, na descrição do PR

### Implementação da história de usuário 4

- [x] T065 [US4] Criar as cinco consultas prévias (`getPropertyInactivationImpact`, `getSectorInactivationImpact`, `getJobTitleInactivationImpact`, `getPropertyTypeSectorsRemovalImpact` e `getSectorJobTitlesRemovalImpact`), com a mesma permissão e escopo da ação e a avaliação sem trava, em services/org-api/src/org_api/api/routes/properties.py, sectors.py, job_titles.py e property_types.py, com os schemas e os presenters. Nas retiradas, de 1 a 100 itens, e o item fora da lista atual é 400 `VALIDATION_ERROR` com `details.field` igual a `sectorId` ou `jobTitleId`, e não ao `sectorIds` e `jobTitleIds` dos erros atuais (FR-017, D6; depende de T028 a T032)
- [x] T066 [P] [US4] Acrescentar a consulta prévia nos modos API e mock e `effects.cancelledInvitationsCount` na resposta da ação mockada, com as contagens do mock pela mesma regra das recusas, em apps/mobile/src/services/http/client.js (opção `withEffects`) e apps/mobile/src/services/properties/, sectors/ (setor, setores do tipo e cargos do setor) e job-titles/. Levar à regra do ADR-052 os mocks que ainda bloqueiam pela antiga: cargo por convites e cargos inferiores, setor por usuários e convites, e retirada de cargo da lista por convites (D16, D19 e D25)
- [x] T067 [US4] Chamar a consulta prévia ao tocar em inativar ou em confirmar a retirada, com o estado de carregamento, e abrir o bloqueio ou a confirmação com a quantidade de convites a cancelar e, no setor, a saída dos cargos da lista, em apps/mobile/src/features/properties/property-dialogs.js, sectors/sector-dialogs.js, job-titles/job-title-dialogs.js, links/link-dialogs.js e nas telas de apps/mobile/src/app/ (FR-024, D16; depende de T065, T066)
- [x] T068 [US4] Mostrar no aviso de sucesso das cinco ações a quantidade de `effects.cancelledInvitationsCount`, com o texto dos frames PROP, SET e CARG 10.04 e VINC 10.07, nos arquivos de T067 (FR-024, D19; DEC-061 q2)
- [x] T069 [US4] Ajustar, sobre a versão das SPEC-005 a SPEC-008 na `dev`, os bloqueios PROP, SET e CARG 10.03 e VINC 10.03 e 10.06 (título "Não é possível inativar", "O que impede" separado do que seria cancelado, contagens zero, **Ver colaboradores** só na propriedade, no setor e no cargo, só **Entendi** em Vínculos) e o 503 do PROP e do SET 10.05 e do VINC 10.08, nos arquivos de T067 (FR-019, FR-020 e D20)
- [x] T070 [US4] Implementar a falha da consulta prévia (cenário 4.9; FR-018 e DEC-083 q1): a confirmação não abre, e a tela segue o padrão do 10.05, com **Tentar novamente**, que repete a consulta, e **Fechar**, com o teste Jest, nos arquivos de T067
- [x] T071 [US4] Ajustar o 503 da inativação do cargo ao CARG 10.05, com o título "Não foi possível inativar agora" (cenário 4.8; DEC-083 q2), em apps/mobile/src/features/job-titles/job-title-dialogs.js
- [x] T072 [US4] Mostrar `effects.subordinatesCount` da consulta prévia na confirmação do cargo, como a quantidade de cargos logo abaixo que passam ao cargo superior (CARG 10.01 e 10.02; FR-024 e DEC-083 q3), com o teste Jest, em apps/mobile/src/features/job-titles/
- [x] T073 [US4] Acrescentar ao bloqueio do setor a ação **Abrir Vínculos → Propriedades** (cenário 4.3; SET 10.03, FR-019 e DEC-083 q4), com o teste Jest, em apps/mobile/src/features/sectors/
- [x] T074 [US4] Conferência com o Figma: pelo MCP do Figma, abrir antes de codificar e conferir depois de pronta cada tela contra os frames da página SPEC 010 — BLOQUEIOS E CANCELAMENTO DE CONVITES (PROP, SET e CARG 10.01 a 10.05; VINC 10.01 a 10.08), e registrar o resultado, tela por tela, na descrição do PR; divergência com regra ou contrato vai como pedido à UX/UI; o NOTIF 10.01 é da SPEC-040 e não é implementado
- [x] T079 [P] [US4] Testes Jest dos serviços do aplicativo, nos modos API e mock: as cinco consultas prévias devolvem `blocked`, `code` e `details` iguais aos da recusa; `effects.cancelledInvitationsCount` chega na resposta das cinco ações, com zero sem o campo; e os mocks seguem os bloqueios do ADR-052. Arquivos novos em apps/mobile/src/services/__tests__/ (operation-impact.api.test.js, operation-impact.mock.test.js e http-client-effects.test.js) e os testes da regra antiga atualizados (job-titles-maintenance.test.js e sectors-maintenance.test.js) (D16, D19 e D25; escrita antes de T066)

**Ponto de verificação**: as cinco ações mostram, no aplicativo, o que será e o que foi cancelado, e os bloqueios seguem os frames.

---

## Fase 7: Acabamento e assuntos transversais

- [x] T075 Atualizar o `x-sura-status` das operações implementadas em docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml e docs/04-contratos/openapi/usuarios.openapi.yaml, conferido contra o código, e validar com `npx @redocly/cli lint`
- [x] T076 [P] Retirar de services/org-api/README.md as pendências atendidas por esta spec (a inativação que "ainda não é bloqueada por convites pendentes" e o "Uso do cargo", que ainda não conta ocupantes) e documentar a configuração do segredo do serviço
- [x] T077 [P] Rodar `python -m ruff check` e `python -m pytest` em services/users-api e services/org-api e `npm --prefix apps/mobile test` e o lint do aplicativo, conforme o AGENTS.md e o apps/mobile/AGENTS.md
- [x] T078 Verificação manual: validar o quickstart.md no ambiente local (seções 1 a 5 com o backend pronto; seção 6 quando as telas estiverem prontas) e registrar o resultado na descrição do PR. Feita, menos as duas confirmações de Vínculos no modo de mock, vistas só no modo API
- [x] T082 Verificação manual pelo aplicativo no modo API, vinda da T037 da SPEC-006 (DEC-122 q1): inativar um setor sem tipo com cargos e convites pendentes (os cargos saem da lista e os convites são cancelados) e repetir com o `users-api` parado (503), conforme o [guia de validação da SPEC-006](../006-setores/quickstart.md) (cenários 4, 6 e 7 da US3 dela); o aviso a quem convidou é da SPEC-040 (DEC-060); resultado na descrição do PR
- [x] T083 Verificação manual pelo aplicativo no modo API, vinda da T045 da SPEC-007 (DEC-122 q1): inativar um cargo sem ocupantes com convites pendentes e cargos abaixo (convites cancelados, cargos religados ao superior ou ao topo), tentar com ocupantes ativos e repetir com o `users-api` parado (503), conforme o [guia de validação da SPEC-007](../007-cargos/quickstart.md) (cenários 1 a 4 da US4 dela); o aviso a quem convidou é da SPEC-040 (DEC-060); resultado na descrição do PR
- [ ] T084 Verificação manual pelo aplicativo no modo API, vinda da T068 da SPEC-008 (DEC-122 q1): roteiro da seção 3 do [guia de validação da SPEC-008](../008-vinculos/quickstart.md) (retirada só com convites gravada, complemento dos convites, 503 com o `users-api` parado), com o SC-003 e o SC-004 da SPEC-008 no modo API; resultado na descrição do PR. Falta ver no modo API: lista alterada por outra pessoa, troca de cargo superior e falta de internet (passos 12 e 22 e o item sem internet do guia)

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)** e **Base (Fase 2)**: bloqueiam todas as histórias. Na Base, o `users-api` (T003 a T013) vem antes dos clientes do `org-api` que o usam (T015 e T016).
- **US1 (Fase 3)**: depende da Base.
- **US2 (Fase 4)**: depende da Base e das avaliações da US1 (T028 a T032), que o `before_commit` refaz depois da trava.
- **US3 (Fase 5)**: depende do `before_commit` da US2 (T046) nas gravações do setor e do cargo. T080 e T081 esperam a SPEC-012 na `dev` (D31).
- **US4 (Fase 6)**: a consulta prévia (T065) depende da US1; o aviso de sucesso (T068) depende de T049; as telas (T057 a T064 e T067 a T074) dependem das SPEC-006, 007 e 008 na `dev` (D17), e não da SPEC-012: o conflito de texto com ela nas telas de setor e de cargo é resolvido aqui (D31). T066 depende só do contrato, e não das telas.
- **Acabamento (Fase 7)**: T075 a T077 depois do backend, de T066 e de T079, sem esperar as telas; T077 é repetida quando as telas entrarem. A parte de aplicativo da T078 espera as telas. T082 a T084 esperam as telas e a SPEC-012 na `dev`, e são as últimas antes de o PR ir à revisão.

### Dentro de cada história

- Os testes são escritos antes e falham antes da implementação.
- Domínio antes dos casos de uso, casos de uso antes das rotas, backend antes do aplicativo.

### Implantação

O `users-api` antes do `org-api`, e o segredo do `org-api` no gerenciador de segredos antes da implantação fora de `local` (plano, "Ordem de entrega").

## Oportunidades de paralelismo

- T001 e T002; T003, T005, T009, T010 e T014; T017 e T018.
- Na US1, os testes T019 a T027 e as avaliações T029 a T032 (arquivos diferentes).
- Na US2, os testes T034 a T040; o `users-api` (T041 a T044) e o `before_commit` do `org-api` (T046) em paralelo, até o cliente T045.
- Na US3, os testes T050 a T052.
- Na US4, os testes Jest T057 a T063 (quando saírem da espera) e os serviços do aplicativo T079 e T066, nesta ordem, em paralelo com a consulta prévia T065.

## Exemplo de paralelismo: história de usuário 1

```text
Tarefa: "T019 Teste de contrato (cenário 1.1) em services/org-api/tests/contract/test_property_inactivation_blocks_contract.py"
Tarefa: "T023 Teste de contrato (cenário 1.5) em services/org-api/tests/contract/test_property_type_sectors_users_api_contract.py"
Tarefa: "T024 Teste de contrato (cenário 1.6) em services/org-api/tests/contract/test_sector_job_titles_contract.py"
Tarefa: "T029 Avaliação de inactivateSector em services/org-api/src/org_api/application/sector_service.py"
Tarefa: "T030 Avaliação de inactivateJobTitle em services/org-api/src/org_api/application/job_title_service.py"
```

## Estratégia de implementação

### MVP

1. Fases 1 e 2.
2. Fase 3 (US1): bloqueios corretos com contagens reais. Validar sozinha.
3. Fase 4 (US2): cancelamento numa operação só. Sem ela, a US1 não pode ir para produção, porque o ADR-052 manda cancelar os convites ao concluir.

### Entrega incremental

1. US1 + US2 (backend P1) → US3 (efeitos) → consulta prévia e serviços do aplicativo (T056, T065, T079 e T066).
2. As telas da US4 (T057 a T064 e T067 a T074) entram quando as SPEC-006, 007 e 008 estiverem na `dev`.
3. O histórico dos efeitos (T080 e T081) e as verificações vindas das outras specs (T082 a T084) entram quando a SPEC-012 também estiver na `dev`.

## Observações

- Cobertura dos cenários de aceite: 1.1 T019; 1.2 T020; 1.3 T021; 1.4 T022; 1.5 T023; 1.6 T024; 1.7 e 1.8 T025; 1.9 T026; 2.1 T034 e T037; 2.2 T035 e T037; 2.3 T035; 2.4 T034 e T039; 2.5 T036 a T038; 3.1 T050; 3.2 e 3.3 T051; 3.4 T052; 3.5 T080; 4.1 T057; 4.2 T058; 4.3 T059 e T073; 4.4 T060; 4.5 T064 (manual); 4.6 T061; 4.7 T062; 4.8 T063 e T071; 4.9 T070.
- Conferência com o Figma: uma tarefa (T074) para a única história com tela, a US4.
- Cada etapa termina com o commit do gancho `sura.commit`, sem push.
