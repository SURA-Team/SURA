---

description: "Lista de tarefas da SPEC-009 — Setor dentro da propriedade"
---

# Tarefas: Setor dentro da propriedade

**Entrada**: documentos de desenho em `specs/009-setor-na-propriedade/`

**Tarefa no Suricato**: SPEC-009. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/casos-de-teste.md](contracts/casos-de-teste.md), [contracts/alteracoes-dos-contratos.md](contracts/alteracoes-dos-contratos.md) e [quickstart.md](quickstart.md)

**Testes**: cada cenário de aceite das histórias 1 e 2 tem ao menos uma tarefa de teste automatizado. Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR #145 (princípio VI da constituição). O resultado esperado de cada cenário está na [tabela de casos de teste](contracts/casos-de-teste.md); as tarefas citam a linha (por exemplo, US2-5) em vez de repetir o resultado.

**Fora desta lista**: o histórico do setor na propriedade (PROP 09.30 a PROP 09.41, exportação e `managersChanged`), que passou para a SPEC-012 pela [DEC-020](https://suricatotask.lovable.app/decisoes), e a foto nas listas de pessoas, decidida à parte pela [DEC-021](https://suricatotask.lovable.app/decisoes).

**Organização**: as tarefas são agrupadas por história de usuário. Dentro de cada história, a ordem é `users-api`, `org-api` e aplicativo. As tarefas T045 a T049 (D3) usam o código da SPEC-013 (PR #150), em que esta branch está empilhada na branch da SPEC-013 desde 2026-12-04 (ADR-039, item 3).

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 e US2)
- Caminhos abreviados: `users/` = `services/users-api/src/users_api/`, `users-tests/` = `services/users-api/tests/`, `org/` = `services/org-api/src/org_api/`, `org-tests/` = `services/org-api/tests/`, `mobile/` = `apps/mobile/src/`

---

## Fase 1: Preparação

**Objetivo**: linha de base registrada e dependências conferidas antes do código

- [x] T001 Rodar as verificações atuais (`python -m pytest services/users-api`, `python -m pytest services/org-api`, `npm --prefix apps/mobile test` e `npm --prefix apps/mobile run lint`) e registrar no PR #145 a linha de base, com as falhas de lint já conhecidas do aplicativo
- [X] T002 Trazer de novo a branch da SPEC-013 (`docs/SPEC-013-responsaveis-de-propriedade-e-setor`), com merge, se ela tiver mudado desde o empilhamento de 2026-12-04, e de novo depois do merge dela na `dev`. Conferir se a SPEC-012, a SPEC-010 ou a SPEC-018 já entraram na `dev`. Se a SPEC-012 entrou, conferir com o Tech Lead como ela grava `managersChanged` na troca e no encerramento (DEC-020) e se "Ver histórico" já pode aparecer no modo API
- [X] T003 [P] Conferir que os estados sem frame e a lista "Ver todos" estão desenhados nos PROP 09.07 a PROP 09.13, PROP 09.42 a PROP 09.48 e PROP 09.20 a PROP 09.29 (spec, "Telas e frames do Figma"). Conferida em 2026-12-09 pelo MCP do Figma: estão na página SPEC 009 do Figma, entregue pela UX/UI em aa8a24c2, o que fecha a pendência 4 do plan.md. Antes da troca dos frames, a tarefa era confirmar com a UX/UI os estados sem frame do PROP 05 e do PROP 05.1 (nomes antigos do PROP 09.03 e do PROP 09.14), de que as tarefas de tela (T030 a T033 e T044) dependiam

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: contrato de Usuários implementado, tabelas, regras de domínio, cliente e serviço do aplicativo

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

### `users-api`

- [X] T004 [P] Testes de contrato de `listPropertyUserLinks` com `sectorId` e `search` em `users-tests/contract/test_user_links_contract.py`: só o setor pedido; total igual ao `linkedUsersCount` de `countSectorUserLinks`; busca no nome sem diferenciar maiúsculas e acentos; sem resultado pelo e-mail; colaborador sem nome fora da busca; sem os parâmetros, o comportamento atual (casos "Contrato de Usuários")
- [X] T005 [P] Teste de integração do filtro por setor e da busca no PostgreSQL em `users-tests/integration/test_PostgresUserLinks.py`, seguindo `test_PostgresSectorLinkCounts.py`
- [X] T006 Criar a migração `services/users-api/alembic/versions/20261201_spec009a_official_link_sector_index.py` com o índice `ix_user_official_links_property_sector` (`data-model.md`, seção `users-api`), com `down_revision` na última revisão da `dev`
- [X] T007 Implementar `sectorId` e `search` em `users/api/schemas.py` (`UserLinksQuery`), `users/application/user_link_queries.py` (`list_links`) e `users/infrastructure/postgres_user_link_repository.py` (`list_by_property`), com a normalização de `normalize_search_text` de `users/application/property_manager_candidate_queries.py` (pesquisa, D5)
- [X] T008 [P] Testes de contrato de `lookupUsersByIds` em `users-tests/contract/test_user_lookup_contract.py`: ordem pedida, repetidos uma vez, inexistentes omitidos, mais de 100, nenhum ou identificador longo dão 400, `status` sempre presente, `managerCandidate` pelo critério de `listPropertyManagerCandidates` (com e sem `propertyId`), `sectorCollaborator` só com `sectorId` e verdadeiro só com vínculo no par e situação de colaborador, `sectorId` sem `propertyId` dá 400 com `details.field` = `propertyId`; acrescentar a operação em `REQUESTS` e na lista de `users-tests/contract/test_internal_service_auth_contract.py`
- [X] T009 Implementar `lookupUsersByIds` (`GET /users/lookup`) em `users/application/user_lookup_queries.py`, `users/api/schemas.py` e `users/api/routes.py`, com a leitura de `users` e `user_official_links` num repositório próprio, e registrar `lookupUsersByIds: estrutura-organizacional` em `INTERNAL_OPERATION_CONSUMERS` de `users/api/internal_auth.py` (pesquisa, D4 e D8)

### `org-api`

- [X] T010 Criar os modelos em `org/infrastructure/database/models/property_sector_managers.py` e a migração `services/org-api/alembic/versions/20261201_spec009a_property_sector_managers.py` com as tabelas `property_sector_manager_versions` e `property_sector_managers`, conforme `data-model.md`: `property_sector_manager_versions.property_id`, `property_sector_manager_versions.sector_id`, `property_sector_manager_versions.version`, `property_sector_managers.property_id`, `property_sector_managers.sector_id`, `property_sector_managers.user_id`, `property_sector_managers.is_primary` (com `ux_property_sector_managers_primary`), `property_sector_managers.position`, `property_sector_managers.assigned_at`, `property_sector_managers.assigned_by` e o índice `ix_property_sector_managers_user_id`; conferir que `org-tests/unit/test_AlembicMigrations.py` sobe e desce até a cabeça
- [X] T011 [P] Testes unitários das regras da lista em `org-tests/unit/test_PropertySectorManagers.py`: as tabelas "Troca", "Efeito da transferência e da inativação", "Encerramento automático", "Referência" e "Situação" do `data-model.md` (casos US2-2 a US2-5 e "Troca sem mudança")
- [X] T012 Criar `org/domain/property_sector_managers.py` com as funções puras das regras do T011 (pesquisa, D2 e D3)
- [X] T013 [P] Testes de integração do repositório em `org-tests/integration/test_PostgresPropertySectorManagers.py`, seguindo `test_PostgresPropertyTypeSectors.py`: par sem linha com versão 1, troca com a versão certa, 412 com versão antiga, duas trocas simultâneas com `Barrier` (uma passa e a outra recebe 412), criação concorrente da primeira linha de versão, `assigned_at` e `assigned_by` preservados para quem fica, retirada por propriedade, por setor do tipo e por usuário
- [x] T014 Criar a porta `org/application/ports/property_sector_manager_repository.py` e `org/infrastructure/repositories/postgres_property_sector_manager_repository.py`, com leitura da lista e da versão, troca com `FOR UPDATE` e retiradas por propriedade, por setor e por usuário, cada uma incrementando a versão de cada par alterado (pesquisa, D1, D2 e D7); ligar em `org/api/dependencies.py`, com o dublê em memória para os testes
- [X] T015 [P] Testes do cliente de `lookupUsersByIds` em `org-tests/contract/test_users_api_user_lookup_contract.py`, com `httpx.MockTransport`: parâmetros `id` repetidos, `propertyId` e `sectorId`, divisão acima de 100, 5xx, rede e circuito aberto viram indisponibilidade, correlação propagada e chamada sem credencial de usuário
- [X] T016 Criar a porta `org/application/ports/user_lookup.py`, o cliente `org/infrastructure/clients/users_api_user_lookup_client.py` (com o circuit breaker do `users-api`) e o stub `org-tests/support/users_api_user_lookup_stub.py` para os testes de contrato
- [X] T017 [P] Acrescentar `PropertySectorManagersReplaced` e `PropertySectorManagersEnded` a `AuditAction` em `org/domain/audit.py`, com os campos da pesquisa, D10, e o teste em `org-tests/unit/test_StructuredLogAuditTrail.py` de que o evento não traz nome, e-mail, telefone nem CPF
- [X] T018 Criar a porta `org/application/ports/property_manager_reference.py`, que devolve o principal da propriedade a partir de `property_managers`, da SPEC-013 (pesquisa, D7, "Referência da propriedade"), e ligá-la em `org/api/dependencies.py`. **Retirada** pela [DEC-058](https://suricatotask.lovable.app/decisoes) (q1), do Tech Lead, em 2026-12-09: o serviço já lê o principal pelo repositório de propriedades, que traz os responsáveis da SPEC-013. Como desfazer: criar a porta e usá-la no serviço

### Aplicativo

- [x] T019 [P] Testes do serviço em `mobile/services/__tests__/property-sectors-service.api.test.js`, no modelo de `sectors-service.api.test.js`: caminhos, `withEtag`, `If-Match` na troca, corpo `{managers: [{userId, primary}]}`, `page`, `pageSize`, `search` e `sectorId` na lista de colaboradores; atualizar `mobile/services/__tests__/property-sectors-service.test.js` e incluir as funções novas em `mobile/services/__tests__/no-network-in-mock-mode.test.js`
- [x] T020 Criar `mobile/services/property-sectors/property-sectors-service.api.js`, trocar a fachada `mobile/services/property-sectors/property-sectors-service.js` para `selectServiceImplementation`, retirar `isPropertySectorDetailAvailable` e alinhar `property-sectors-service.mock.js` e `mobile/services/mocks/fixtures/property-sector-fixtures.js` ao contrato, sem "Inativar" nem "Exportar dados" (pesquisa, D9); o histórico do mock fica como está

**Ponto de verificação**: base pronta; as histórias 1 e 2 já podem começar em paralelo

---

## Fase 3: História de usuário 1 - Ver o setor dentro da propriedade (Prioridade: P1) 🎯 MVP

**Objetivo**: o PROP 09.03 mostra com dados reais a situação, os responsáveis, os colaboradores e os cargos, e o detalhe da propriedade abre o setor no modo API

**Teste independente**: com a propriedade e o setor existentes, abrir o detalhe no modo API e conferir os dados contra o que o serviço devolve, sem usar o mock

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

> **OBSERVAÇÃO: escreva estes testes PRIMEIRO e confirme que eles FALHAM antes da implementação**

- [X] T021 [P] [US1] Testes de contrato de `getPropertySector` em `org-tests/contract/test_property_sector_contract.py`: US1-1 (com o convite pendente), US1-2, US1-4, US1-5 (inclusive o 403 do inexistente com escopo, DEC-016, q1), o `ETag` e o `users-api` indisponível (casos de borda)
- [X] T022 [P] [US1] Testes de contrato de `listPropertyLinkedUsers` com `sectorId` e `search` em `org-tests/contract/test_property_linked_users_contract.py`: US1-3, `jobTitle` presente e omitido, `SECTOR_NOT_FOUND` e e-mail só com `users.personalData.read`
- [X] T023 [P] [US1] Testes de contrato de `getProperty` em `org-tests/contract/test_properties_contract.py`: `Property.sectors[].linkStatus` com e sem colaboradores, com convite pendente e omitido com o `users-api` fora (pesquisa, D6)
- [x] T024 [P] [US1] Testes da tela PROP 09.03 em `mobile/features/properties/__tests__/property-sector-screen.test.js`, no modelo de `property-scope-actions.test.js`: US1-1, US1-2, US1-4, US1-5, 503, offline e a ausência de "Inativar", "Exportar dados" e "Ver histórico" no modo API (FR-009)
- [x] T025 [P] [US1] Testes de "Ver todos" e do detalhe da propriedade em `mobile/features/properties/__tests__/property-sector-collaborators.test.js`: US1-3 (10 por página, "Mostrar mais"), US1-6 (o toque no setor abre o PROP 09.03 no modo API; "+n setores" na mesma tela) e os setores `withoutCollaborators` ocultos, ou todos sem o campo

### Implementação da história de usuário 1

- [X] T026 [US1] Implementar `get_detail` em `org/application/property_sector_service.py`: 404 de propriedade, setor e setor fora do tipo; alcance de `structures.properties.read` por `resolve_property_reach`; `countSectorUserLinks` e `lookupUsersByIds` em paralelo; referência pela porta do T018; cargos de `getSectorJobTitles`; `ETag` da versão; degradação sem o `users-api` (data-model, "Referência" e "Situação")
- [X] T027 [US1] Criar a rota `GET /api/v1/properties/{property_id}/sectors/{sector_id}` em `org/api/routes/properties.py` e o apresentador de `PropertySectorDetail` em `org/api/presenters.py`, com o header `ETag`
- [X] T028 [US1] Acrescentar `sectorId` e `search` a `PropertyLinkedUsersQuery` em `org/api/schemas/property.py`, repassá-los em `PropertyService.list_linked_users` (`org/application/property_service.py`) e em `list_property_user_links` de `org/infrastructure/clients/users_api_collaborator_counter.py`, responder `SECTOR_NOT_FOUND` e resolver `LinkedUser.jobTitle` na tabela de cargos (pesquisa, D5)
- [X] T029 [US1] Acrescentar `linkStatus` a `Property.sectors` em `getProperty`, em `_type_sector_refs` de `org/application/property_service.py` e no apresentador, com uma chamada a `countSectorUserLinks` e o campo omitido em `listProperties` e com o `users-api` fora (pesquisa, D6)
- [x] T030 [US1] Acrescentar os estados `forbidden`, `unavailable` e `offline` a `mobile/features/properties/use-property-sector.js` e a `mobile/features/properties/components/PropertySectorStates/index.jsx`, com os textos validados pela UX/UI. Feita em 2026-12-06 e ajustada aos frames PROP 09.07 a PROP 09.13 na T057. Os textos de conflito, propriedade inativa e indisponível (PROP 09.24, 09.25 e 09.27) foram validados pela UX/UI na [DEC-078](https://suricatotask.lovable.app/decisoes) (q9), que os leva à seção 4.6 da especificação de UX/UI
- [x] T031 [US1] Atualizar o PROP 09.03 em `mobile/app/properties/[id]/sectors/[sectorId]/index.jsx`: retirar "Inativar" e "Exportar dados", mostrar 5 colaboradores com nome e cargo, "Ver todos", "Editar responsável" só com `can(PROPERTY_SECTOR_MANAGERS_UPDATE, {propertyId})` e "Ver histórico" oculto no modo API (pesquisa, D9)
- [x] T032 [US1] Criar a lista "Ver todos" em `mobile/app/properties/[id]/sectors/[sectorId]/collaborators.jsx`, com o padrão de `mobile/features/properties/property-list-pages.js` e 10 por página, e declará-la em `mobile/app/properties/_layout.jsx`
- [x] T033 [US1] Abrir o setor no modo API e ocultar os setores `withoutCollaborators` em `mobile/app/properties/[id]/index.jsx` e `mobile/features/properties/components/PropertyDetails/index.jsx` (DOC-068, q5)
- [x] T055 [US1] Conferir as telas da história de usuário 1 com os frames do spec.md (PROP 05) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa
- [X] T057 [US1] Conferir as telas da história de usuário 1 com os frames da página SPEC 009 do Figma (PROP 09.01 a PROP 09.13 e PROP 09.42 a PROP 09.47), que substituíram o PROP 05 conferido na T055, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa. Inclui o ajuste de `PropertySectorStates` aos PROP 09.09 a PROP 09.13 (T030, textos antes provisórios) e os estados de "Ver todos" (T032). Feita em 2026-12-09 (17f8206d): detalhe do setor, "Ver todos" e setores no detalhe da propriedade ajustados; resultado tela por tela na descrição do PR

**Ponto de verificação**: a história 1 funciona e pode ser testada sozinha

---

## Fase 4: História de usuário 2 - Trocar os responsáveis do setor na propriedade (Prioridade: P1)

**Objetivo**: quem tem `structures.propertySectorManagers.update` troca de 0 a 5 responsáveis, com o principal, e a lista se mantém certa quando a propriedade é inativada, o setor sai do tipo ou o responsável é transferido ou inativado

**Teste independente**: trocar a lista de responsáveis e reabrir o detalhe, que mostra a nova lista; o log do `org-api` traz o evento de auditoria

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

- [X] T034 [P] [US2] Testes de contrato de `getPropertySectorManagers` e `replacePropertySectorManagers` em `org-tests/contract/test_property_sector_managers_contract.py`: US2-1 a US2-8, 428 sem `If-Match`, a ordem das respostas da pesquisa (D8), "Troca sem mudança", "Troca sem quem entra" e 503 sem o `users-api`
- [X] T035 [P] [US2] Testes de contrato dos efeitos em `org-tests/contract/test_property_sector_managers_effects_contract.py`: `inactivateProperty` encerra os responsáveis dos setores e `replacePropertyTypeSectors` encerra os do setor retirado, com `PropertySectorManagersEnded` e o detalhe respondendo 404 depois da retirada (casos de borda)
- [x] T036 [P] [US2] Testes do modelo da edição em `mobile/features/properties/__tests__/property-sector-managers-model.test.js`: limite de 5, principal obrigatório com dois ou mais, um único vira o principal e "Tornar principal"
- [x] T037 [P] [US2] Testes da tela PROP 09.14 em `mobile/features/properties/__tests__/property-sector-managers-screen.test.js`: US2-1, US2-3, US2-5 (`details.field`), US2-6 (412 relê e avisa), US2-7 (ação oculta), US2-8, 503 sem gravar, 404 do setor retirado do tipo durante a edição (volta ao detalhe da propriedade com a mensagem), offline sem salvar e descarte na saída (casos de borda)

### Implementação da história de usuário 2

- [X] T038 [US2] Generalizar `resolve_property_reach` em `org/application/scope_checks.py` para receber a permissão e usá-la com `structures.propertySectorManagers.update`, com o escopo `property` (ADR-036 e pesquisa, D8); atualizar `org-tests/unit/test_Scope.py`
- [X] T039 [US2] Implementar `get_managers` e `replace` em `org/application/property_sector_service.py`: a ordem das respostas da pesquisa, D8; `lookupUsersByIds` só com quem entra, com `sectorId` (`data-model.md`, "Conferência de quem entra"); `PROPERTY_ALREADY_INACTIVE`; versão por `If-Match`; `property_sector_managers.assigned_at` e `property_sector_managers.assigned_by` preservados para quem fica (`data-model.md`); evento `PropertySectorManagersReplaced`; troca sem mudança sem evento nem nova versão
- [X] T040 [US2] Criar as rotas `GET` e `PUT /api/v1/properties/{property_id}/sectors/{sector_id}/managers` em `org/api/routes/properties.py`, o schema `PropertySectorManagersInput` em `org/api/schemas/property.py` (`extra="forbid"`, ADR-011) e o apresentador de `PropertySectorManagers`
- [X] T041 [US2] Encerrar os responsáveis dos setores na inativação da propriedade, na mesma transação, em `org/application/property_service.py` (`inactivate`) e no repositório da propriedade, com `PropertySectorManagersEnded` e o motivo `propertyInactivated` (pesquisa, D7)
- [X] T042 [US2] Encerrar os responsáveis do setor retirado do tipo, na mesma transação, em `org/application/property_type_sector_service.py` (`replace`) e `org/infrastructure/repositories/postgres_property_type_sector_repository.py`, com o motivo `sectorRemovedFromType` (pesquisa, D7)
- [x] T043 [US2] Criar `mobile/features/properties/property-sector-managers-model.js` com o rascunho `{userId, name, jobTitleName, primary}` e as regras de tela do T036, só para resposta rápida (FR-010)
- [x] T044 [US2] Reescrever o PROP 09.14 em `mobile/app/properties/[id]/sectors/[sectorId]/edit.jsx`: principal destacado com "Tornar principal", busca de 10 em 10 em `listPropertyLinkedUsers` com `sectorId` e `search`, limite de 5, `If-Match`, 412 e 428 no padrão de `mobile/app/links/sectors/[id].jsx`, diálogos de `mobile/features/properties/property-dialogs.js` para 403, 409 e 503, volta ao detalhe da propriedade com a mensagem no 404 do setor, `details.field` no erro de validação e a guarda de saída de `mobile/features/links/use-leave-guard.js` (FR-012 e pesquisa, D9)

### Saída do responsável pela transferência e pela inativação (D3, sobre a SPEC-013 empilhada)

- [x] T045 [US2] Alterar o [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) conforme a seção "Operações internas da SPEC-013" de [contracts/alteracoes-dos-contratos.md](contracts/alteracoes-dos-contratos.md), retirando a pendência de `replacePropertySectorManagers`, antes do código de T046 a T049. Feita no planejamento, em 2026-12-04, sobre a SPEC-013 empilhada, com o lint do Redocly sem erro
- [x] T046 [P] [US2] Testes do efeito no setor: unitários em `org-tests/unit/test_PropertySectorManagers.py` (tabela "Efeito da transferência e da inativação") e de contrato e integração de `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange` nos arquivos de teste que a SPEC-013 criar para elas: US2-9 (as três linhas), `sectorEffects`, sem bloqueio, mesma transação e idempotência pela chave
- [x] T047 [US2] Acrescentar o efeito no responsável do setor ao caso de uso de `check` e `apply` da SPEC-013 no `org-api`, com a retirada por usuário do T014, as regras do `data-model.md` e `PropertySectorManagersEnded` com `userTransferred` ou `userInactivated`, o `requestedBy` e o `operationId` (pesquisa, D3 e D10)
- [x] T048 [US2] Enviar `destinationSectorId` em `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange` na transferência, em `users/application/user_transfer_service.py` e no cliente do `org-api` que a SPEC-013 criar, com o teste de contrato no `users-api` (caso US2-9)
- [x] T049 [US2] Trocar a implementação da porta do T018 para ler o principal de `property_managers` da SPEC-013, se ela entrou depois do T018, e rodar de novo T021 e T034. Dispensada pelo empilhamento de 2026-12-04: o T018 já nasce lendo `property_managers`. Com a T018 retirada (DEC-058, q1), não há porta a trocar
- [x] T056 [US2] Conferir as telas da história de usuário 2 com os frames do spec.md (PROP 05.1) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa
- [X] T058 [US2] Conferir as telas da história de usuário 2 com os frames da página SPEC 009 do Figma (PROP 09.14 a PROP 09.29 e PROP 09.48), que substituíram o PROP 05.1 conferido na T056, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa. Inclui o 404 do setor retirado do tipo, com a mensagem do PROP 09.10 e "Voltar à propriedade", e o 412 com "Atualizar a tela" (PROP 09.24), de T037 e T044. Feita em 2026-12-09 (4985df1c e 17f8206d): a edição passou a "Editar responsáveis", com a lista e a folha de busca dos responsáveis; resultado tela por tela na descrição do PR

**Ponto de verificação**: as histórias 1 e 2 funcionam de forma independente

---

### Decisões de 2026-12-09 ([DEC-057](https://suricatotask.lovable.app/decisoes), [DEC-058](https://suricatotask.lovable.app/decisoes) e [DEC-059](https://suricatotask.lovable.app/decisoes))

- [X] T059 [US2] Troca dos responsáveis com uma só chamada a `lookupUsersByIds`, com o setor, com todos da lista e o principal da referência, conferindo a elegibilidade só de quem entra (DEC-058, q2), em `org/application/property_sector_service.py`; sem ninguém entrando, a troca segue sem os nomes quando o Serviço de Usuários não responde. Testes em `org-tests/unit/test_PropertySectorService.py`. Pesquisa D4 atualizada
- [X] T060 [US2] `destinationSectorId`, quando informado, na identificação da operação de `applyUserPropertyManagerChange` (DEC-058, q3), em `org/domain/user_manager_change.py`, sem mudar o resumo das operações já gravadas sem o setor; descrição da idempotência e de `OPERATION_ID_CONFLICT` no contrato de Estrutura Organizacional. Teste em `org-tests/unit/test_UserManagerChangeDomain.py`
- [X] T061 [US2] Registrar na pesquisa (D3, item 5) e na descrição de `transferUser`, no contrato de Usuários, que o Serviço de Usuários chama Estrutura Organizacional também na troca de setor dentro da mesma propriedade (DEC-058, q4)
- [X] T062 Reescrever o passo 9 do [quickstart.md](quickstart.md): "Transferir os colaboradores para outra propriedade, inativar a propriedade e reabrir o setor" (DEC-058, q5)
- [X] T063 [US1] Detalhe do setor em `mobile/app/properties/[id]/sectors/[sectorId]/index.jsx`: os cargos só na contagem "Cargos ativos", sem a lista (DEC-057, q6); na propriedade inativa, "Sem responsável" e sem "Editar" (DEC-057, q8); sem `users.links.read`, a lista de colaboradores mostra "Seu perfil não permite ver os colaboradores deste setor.", sem "Tentar novamente" (DEC-057, q9; DEC-059). Testes em `mobile/features/properties/__tests__/property-sector-screen.test.js`. A DEC-057 q7 (ações numa segunda linha) já é atendida pela lista de responsáveis da SPEC-013, usada desde a T058
- [X] T064 Conferência visual tela a tela com os frames da página SPEC 009 do Figma (PROP 09.01 a PROP 09.29 e PROP 09.42 a PROP 09.50; os 09.30 a 09.41 são da SPEC-012), a pedido do dono da spec em 2026-12-09: cada frame, recortado pelo MCP do Figma, ao lado da captura do aplicativo no mesmo estado (Expo web, modo mock, 390 px de largura e a altura do frame). Ajustes nos setores do detalhe da propriedade (09.01 e 09.02), no detalhe do setor (09.03, 09.04 e 09.49, com a cidade da propriedade e o selo "Propriedade inativa"), no "Ver todos" (09.05), na edição dos responsáveis (09.14 a 09.21, 09.27 e 09.48) e nos estados de erro (09.09 a 09.11), com os valores do frame em `PersonRow`, `Card`, `Chip`, `StateCard` e `InlineAlert`. Testes em `mobile/features/properties/__tests__/`. O que fica fora desta spec está na descrição do PR

## Fase 5: Acabamento e assuntos transversais

**Objetivo**: contratos com o status certo, documentação técnica do aplicativo e validação de ponta a ponta

- [x] T050 Atualizar `x-sura-status` nos dois contratos conforme o que foi entregue: `listPropertyUserLinks` e `lookupUsersByIds` no de Usuários; `getPropertySector`, `getPropertySectorManagers`, `replacePropertySectorManagers` e `listPropertyLinkedUsers` no de Estrutura Organizacional, conferidos contra o código antes de o PR sair do rascunho ([contracts/alteracoes-dos-contratos.md](contracts/alteracoes-dos-contratos.md))
- [x] T051 [P] Atualizar a documentação técnica do aplicativo sobre o setor na propriedade, que hoje o descreve só em mock: `apps/mobile/docs/api-contract.md`, `apps/mobile/docs/mocks.md`, `apps/mobile/docs/product-status.md`, `apps/mobile/docs/architecture.md` e `apps/mobile/docs/testing.md`
- [x] T052 Rodar as verificações do [quickstart](quickstart.md) (ruff e pytest dos dois serviços, com os testes de integração no PostgreSQL, e `npm test` e `npm run lint` no aplicativo) e registrar o resultado no PR #145, comparado com a linha de base do T001
- [x] T053 Verificação manual, com o resultado na descrição do PR #145: estados visuais do detalhe e da edição do setor contra os frames da UX/UI (então PROP 05 e PROP 05.1), nos modos mock e API, e SC-003 (troca em até 1 minuto, num setor de 20 colaboradores), conforme a seção "Verificação manual" de [contracts/casos-de-teste.md](contracts/casos-de-teste.md). Modo mock em 2026-12-07 e modo API em 2026-12-09, na pilha local do Docker Compose. A conferência com os frames PROP 09, que os substituíram, é a T057 e a T058
- [x] T054 Percorrer o roteiro manual do [quickstart](quickstart.md); o passo 6 só depois de T045 a T049. Percorrido em 2026-12-09, pela API e pelo aplicativo no modo API; no passo 9, os colaboradores saíram da propriedade antes da inativação, que a regra vigente recusa com colaboradores (`PROPERTY_HAS_LINKED_USERS`)

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências
- **Base (Fase 2)**: depende da Preparação; BLOQUEIA as histórias
- **US1 (Fase 3) e US2 (Fase 4)**: dependem da Base; podem seguir em paralelo, com uma exceção: a tela de edição da US2 (T044) usa a busca de `listPropertyLinkedUsers` do T028, da US1. O backend da US2 (T034 a T042) não depende da US1
- **T046 a T048**: dependem de T014
- **Acabamento (Fase 5)**: depende das histórias; T054, passo 6, depende de T045 a T049

### Dentro da Base

- T006 → T007; T004 e T005 antes de T007
- T008 antes de T009
- T010 → T013 → T014; T011 → T012
- T015 → T016
- T019 → T020

### Dentro de cada história

- Testes antes da implementação, falhando
- US1: T026 → T027; T028 e T029 independentes de T026; T030 → T031; T032 e T033 depois de T020
- US2: T038 → T039 → T040; T041 e T042 depois de T014; T043 → T044
- T044 usa a lista do T028 para a busca

---

## Exemplo de paralelismo: Base

```bash
# users-api, org-api e aplicativo em paralelo:
Tarefa: "T004 Testes de contrato de listPropertyUserLinks em users-tests/contract/test_user_links_contract.py"
Tarefa: "T011 Testes unitários das regras da lista em org-tests/unit/test_PropertySectorManagers.py"
Tarefa: "T019 Testes do serviço em mobile/services/__tests__/property-sectors-service.api.test.js"
```

## Exemplo de paralelismo: história de usuário 1

```bash
Tarefa: "T021 Testes de contrato de getPropertySector em org-tests/contract/test_property_sector_contract.py"
Tarefa: "T022 Testes de contrato de listPropertyLinkedUsers em org-tests/contract/test_property_linked_users_contract.py"
Tarefa: "T024 Testes da tela PROP 09.03 em mobile/features/properties/__tests__/property-sector-screen.test.js"
```

## Exemplo de paralelismo: história de usuário 2

```bash
Tarefa: "T034 Testes de contrato da troca em org-tests/contract/test_property_sector_managers_contract.py"
Tarefa: "T035 Testes de contrato dos efeitos em org-tests/contract/test_property_sector_managers_effects_contract.py"
Tarefa: "T036 Testes do modelo da edição em mobile/features/properties/__tests__/property-sector-managers-model.test.js"
```

---

## Estratégia de implementação

### MVP primeiro (história 1)

1. Fases 1 e 2
2. Fase 3: o detalhe do setor com dados reais
3. **PARAR E VALIDAR**: o detalhe abre no modo API, sem mock, com os estados de erro

### Entrega incremental

1. Base → contrato de Usuários e tabelas prontos
2. História 1 → detalhe, "Ver todos" e detalhe da propriedade
3. História 2 → troca dos responsáveis e efeitos na inativação da propriedade e na retirada do setor
4. T046 a T048 (saída pela transferência e pela inativação)

O PR fica em rascunho até o merge da SPEC-013, em que esta branch está empilhada (plano, Pendências).

## Observações

- [P] = arquivos diferentes, sem dependências
- Cada etapa do `/speckit-implement` termina com o commit do gancho `sura.commit`
- Dúvida durante a implementação vai ao Tech Lead como proposta de ajuste do `plan.md` (ADR-039, item 4)
