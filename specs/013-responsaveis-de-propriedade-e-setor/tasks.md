---

description: "Lista de tarefas da SPEC-013 — Responsáveis de propriedade e de setor"
---

# Tarefas: Responsáveis de propriedade e de setor

**Entrada**: documentos de desenho em `specs/013-responsaveis-de-propriedade-e-setor/`

**Tarefa no Suricato**: SPEC-013. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md) e [contracts/casos-de-teste-dos-responsaveis.md](contracts/casos-de-teste-dos-responsaveis.md). Contratos oficiais: [Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml). Decisões de mão única: [ADR-040](../../docs/02-arquitetura/adrs/ADR-040-responsaveis-da-propriedade-lista-e-transferencia.md).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado. A tabela de casos liga cada cenário à camada de teste. Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US4)

## Convenções de caminho

- `org/` = `services/org-api/src/org_api/` e `org-tests/` = `services/org-api/tests/`
- `users/` = `services/users-api/src/users_api/` e `users-tests/` = `services/users-api/tests/`
- `mobile/` = `apps/mobile/src/`
- Contratos: `docs/04-contratos/openapi/`

---

## Fase 1: Preparação

**Objetivo**: branch atualizada e linha de base dos testes

- [X] T001 Trazer a `dev` para a branch `docs/SPEC-013-responsaveis-de-propriedade-e-setor` e rodar a linha de base: `python -m pytest services/org-api`, `python -m pytest services/users-api` e `npm --prefix apps/mobile test`. Registrar no PR as falhas que já existiam
- [X] T002 [P] Acrescentar às fixtures de teste as situações da tabela de casos (P1, P2, P5, PI, R, C1, C2 e NC) em `org-tests/unit/property_fixtures.py` e `mobile/services/mocks/fixtures/properties-fixtures.js`

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: a lista de responsáveis no domínio, no banco e no contrato do `org-api`, e o `lookupUsersByIds` no `users-api`, que confere os responsáveis e devolve os nomes (research D3 e D4)

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

### `lookupUsersByIds` no `users-api`

O contrato já existe (TASK-DOC-084), mas a rota não está implementada. A SPEC-020 deixou o critério com `propertyId` "para quem a implementar".

- [X] T003 [P] Testes de contrato de `lookupUsersByIds` (`GET /users/lookup`) em `users-tests/contract/test_users_lookup_contract.py`: até 100 identificadores, inexistentes fora da lista, `managerCandidate` pelo critério de `listPropertyManagerCandidates`, usuário em qualquer situação, 400 acima de 100 e token de serviço como em `test_internal_service_auth_contract.py`
- [X] T004 [P] Testes unitários da consulta em `users-tests/unit/test_UserLookupQueries.py`
- [X] T005 Implementar a consulta em `users/application/user_lookup_queries.py`, reaproveitando o critério de candidato de `users/application/property_manager_candidate_queries.py`
- [X] T006 Expor `GET /users/lookup` em `users/api/routes.py` e `users/api/schemas.py`, antes das rotas `/{id}`, com `users/api/internal_auth.py` e consumidor `estrutura-organizacional`

### Domínio e banco do `org-api`

- [X] T007 [P] Testes unitários das regras da lista em `org-tests/unit/test_PropertyManagersDomain.py`: de 1 a 5, exatamente um principal, item único vira principal, `id` repetido, ordem (principal primeiro), propriedade inativa sem responsáveis e a ordem das recusas do research D3, com o `details.field` de cada uma
- [X] T008 Criar as regras da lista em `org/domain/property_managers.py`, conforme `data-model.md` › Responsável da propriedade (`property_managers.property_id`, `property_managers.user_id`, `property_managers.is_primary` e `property_managers.started_at`) e as regras do domínio dessa entidade
- [X] T009 Trocar `manager_id` pela lista de responsáveis em `PropertyData` e `PropertyUpdate` de `org/domain/property.py`, e sair `manager_id` (`data-model.md` › Propriedade (`properties.manager_id`)). Ajustar os usos em `org/application/property_service.py` sem mudar comportamento além do necessário para compilar
- [X] T010 Criar a migração Alembic `services/org-api/alembic/versions/20261127_spec013a_property_managers.py`: criar `property_managers` e `property_manager_changes`, copiar o `manager_id` das propriedades não inativas como principal, remover a coluna e escrever o `downgrade` (`data-model.md`, seção "Migração"; `data-model.md` › Operação aplicada (`property_manager_changes.operation_id`, `.user_id`, `.kind`, `.request_hash`, `.result` e `.created_at`))
- [X] T011 [P] Teste de integração da migração em `org-tests/integration/test_PostgresPropertyManagersMigration.py`: propriedade ativa com `manager_id` vira uma linha principal, a inativa fica sem linhas e o `downgrade` recria a coluna com o principal
- [X] T012 Criar os modelos SQLAlchemy em `org/infrastructure/database/models/property_managers.py` e retirar `manager_id` de `org/infrastructure/database/models/property.py`, com o índice único parcial de `data-model.md` › `property_managers.is_primary` e o índice em `property_managers.user_id`
- [X] T013 Ler e gravar a lista de responsáveis junto com a propriedade, numa só transação, em `org/infrastructure/repositories/postgres_property_repository.py` e `org/infrastructure/repositories/in_memory_property_repository.py`. Acrescentar a busca das propriedades de um usuário (`property_managers.user_id`) e a leitura em lote para a listagem
- [X] T014 [P] Testes de integração do repositório em `org-tests/integration/test_PostgresPropertyManagers.py`: gravar e ler a lista, trocar o principal numa transação e buscar por usuário
- [X] T015 [P] Teste unitário e implementação do cliente de `lookupUsersByIds` no `org-api`, em `org-tests/unit/test_UsersApiUserLookup.py` e `org/infrastructure/clients/users_api_user_lookup.py`, com a porta em `org/application/ports/user_lookup.py`: lotes de 100, circuit breaker e erro próprio para indisponibilidade (research D4)

### Contrato e aplicativo

- [X] T016 Trocar `managerId` por `managers` em `PropertyInput`, `PropertyUpdateInput` e `PropertyActivateInput`, e acrescentar `managers` com `managerId` e `managerName` obsoletos à saída, em `org/api/schemas/property.py` e `org/api/presenters.py`, conforme o contrato de Estrutura Organizacional (research D1). Atualizar `org-tests/unit/test_PropertySchemas.py`
- [X] T017 [P] Ler e enviar `managers` nos serviços do aplicativo, com `managerId` e `managerName` só como fallback de leitura, em `mobile/services/properties/properties-service.api.js`, `mobile/services/properties/properties-service.mock.js` e `mobile/services/properties/properties-service.js`. Atualizar `mobile/services/__tests__/properties-service.mock.test.js`

**Ponto de verificação**: a lista existe no domínio, no banco e no contrato do `org-api`; o `lookupUsersByIds` responde no `users-api`; os testes existentes continuam passando, adaptados à lista

---

## Fase 3: História de usuário 1 - Cadastrar e consultar uma propriedade com vários responsáveis (Prioridade: P1) 🎯 MVP

**Objetivo**: cadastro com 1 a 5 responsáveis e um principal; detalhe com todos e lista com o principal

**Teste independente**: cadastrar uma propriedade com dois responsáveis e conferir o detalhe e a lista

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

- [X] T018 [P] [US1] Testes unitários de `PropertyService.create`, `get` e `list` em `org-tests/unit/test_PropertyServiceManagers.py`: cenários 1.1 a 1.5, FR-011 e a borda "sem nome na leitura" da tabela de casos
- [X] T019 [P] [US1] Testes de contrato de `createProperty`, `getProperty` e `listProperties` em `org-tests/contract/test_property_managers_contract.py`: cenários 1.1 a 1.5, FR-011, `managerId` recusado (research D1) e `managers` sem `name` com o Serviço de Usuários indisponível. Regressão do FR-007: `listPropertyManagers` continua repassando `listPropertyManagerCandidates` com a mesma resposta de hoje (`org-tests/contract/test_property_form_contract.py` segue passando), e o banco do `org-api` guarda só o `user_id` dos responsáveis, sem nome, e-mail ou outro dado de usuário (`data-model.md` › Responsável da propriedade)
- [X] T020 [P] [US1] Testes Jest do cadastro (etapa Contato), do detalhe e do card em `mobile/features/properties/__tests__/property-managers.test.js`: adicionar e remover responsáveis, marcar o principal, mostrar todos com o principal em destaque e o principal no card

### Implementação da história de usuário 1

- [X] T021 [US1] Cadastro com a lista em `org/application/property_service.py` (`create`): validar com `org/domain/property_managers.py`, conferir todos os responsáveis numa chamada ao `lookupUsersByIds` (T015), 503 sem gravar nada se ele não responder, e gravar `property_managers.started_at` (`data-model.md` › Responsável da propriedade)
- [X] T022 [US1] Leitura com `managers` em `org/application/property_service.py` (`get`, `list` e `_view`): nomes numa chamada em lotes ao `lookupUsersByIds`, `name` omitido sem resposta, `managerId` e `managerName` iguais ao principal. Retirar `_manager_name_or_none` e o uso de `listPropertyManagerCandidates` na conferência e no nome
- [X] T023 [US1] Ajustar a rota de cadastro e a de leitura em `org/api/routes/properties.py` e o mapeamento dos 400 de `managers` em `org/api/errors.py` e `org/application/errors.py` (`details.field` de cada recusa do research D3)
- [X] T024 [US1] Lista de responsáveis no modelo do formulário em `mobile/features/properties/property-form-model.js`: no máximo 5, um principal, item único principal. Atualizar `mobile/features/properties/__tests__/property-form-model.test.js`
- [X] T025 [US1] Etapa Contato com vários responsáveis em `mobile/features/properties/components/PropertyContactStep/index.jsx`, com `Dropdown`, `Avatar`, `Badge & Chip` ("Principal") e `Text Button` ("Adicionar responsável" e "Remover"), no modelo de PROP 05.1 até a UX/UI entregar o frame (plan.md, Pendências). Os frames chegaram em 2026-12-09: o ajuste é a T072
- [X] T026 [P] [US1] Detalhe com todos os responsáveis e o principal em destaque em `mobile/features/properties/components/PropertyDetails/index.jsx`, e o principal no card em `mobile/features/properties/property-presentation.js`
- [X] T068 [US1] Conferir as telas da história de usuário 1 com os frames do spec.md (PROP 05.1) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa. Feita com o modelo provisório; a conferência com os frames novos é a T073
- [X] T072 [US1] Ajustar as telas da história de usuário 1 aos frames da página SPEC 013 do Figma (spec.md, Telas e frames do Figma): etapa Contato do cadastro em `mobile/features/properties/components/PropertyContactStep/index.jsx`, com a lista de responsáveis (selo "Principal", "Tornar principal", "x" para retirar e contador), "Adicionar responsável" abrindo a folha inferior com busca e seleção múltipla, e os estados inicial, preenchido, sem responsável, sem principal e indisponível (PROP 13.01 a PROP 13.06); detalhe em `mobile/features/properties/components/PropertyDetails/index.jsx`, com o carregando e o nome indisponível (PROP 13.07 a PROP 13.09); e o card da lista em `mobile/features/properties/property-presentation.js` (PROP 13.10). Atualizar os testes de componente que dependem do modelo provisório
- [X] T073 [US1] Conferir as telas da história de usuário 1 com PROP 13.01 a PROP 13.10 pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa. Feita em 2026-12-09 pelo MCP do Figma (083ec008): resultado tela por tela na descrição do PR; ajuste do "Nome indisponível no momento", sem ponto

**Ponto de verificação**: a história de usuário 1 funciona e pode ser testada sozinha

---

## Fase 4: História de usuário 2 - Manter os responsáveis da propriedade (Prioridade: P1)

**Objetivo**: adicionar e remover responsáveis e trocar o principal na edição

**Teste independente**: editar uma propriedade com dois responsáveis, trocar o principal e remover o antigo

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

- [X] T027 [P] [US2] Testes unitários de `PropertyService.update` em `org-tests/unit/test_PropertyServiceUpdateManagers.py`: cenários 2.1 a 2.4 e 2.7. No 2.1, só o responsável novo vai ao `lookupUsersByIds`; a troca de responsáveis incrementa a versão
- [X] T028 [P] [US2] Testes de contrato de `updateProperty` em `org-tests/contract/test_property_managers_update_contract.py`: cenários 2.1 a 2.7, inclusive 412 com versão desatualizada (2.5) e 403 sem `structures.properties.update` (2.6)
- [X] T029 [P] [US2] Teste unitário da auditoria (FR-009) em `org-tests/unit/test_PropertyServiceManagersAudit.py`: o evento `PROPERTY_MANAGERS_CHANGED` com a origem `update`, a lista anterior e a nova (research D8)
- [X] T030 [P] [US2] Testes Jest da edição em `mobile/features/properties/__tests__/property-edit-managers.test.js`: trocar o principal mantendo o anterior como adicional numa edição só (SC-004), "Adicionar responsável" desativado com 5 (2.7) e edição não oferecida sem permissão (2.6)

### Implementação da história de usuário 2

- [X] T031 [US2] Edição com a lista em `org/application/property_service.py` (`update`): conferir só os responsáveis novos, recusar sem principal ou com a lista vazia em propriedade ativa, recusar `managers` com itens em propriedade inativa e incrementar `properties.version` quando a lista muda (`data-model.md` › Propriedade (`properties.version`))
- [X] T032 [US2] Evento de auditoria `PROPERTY_MANAGERS_CHANGED` em `org/domain/audit.py` e `org/application/property_service.py`, com origem, lista anterior e lista nova (ADR-008, research D8)
- [X] T033 **Transferida para a SPEC-012 em 2026-12-06** ([#148](https://github.com/SURA-Team/SURA/pull/148)), por decisão do Tech Lead no [#150](https://github.com/SURA-Team/SURA/pull/150#issuecomment-7463237699), que a considerou não bloqueante para a entrega. A tarefa é gravar a entrada `managersChanged` no histórico da propriedade, com quem fez, quando e a lista anterior e a nova, em toda troca de responsáveis: edição, reativação, transferência e inativação de usuário (ADR-029, research D8). Ela passa a ser feita pela SPEC-012, que cria o histórico. Até lá, a auditoria registra cada troca (`PROPERTY_MANAGERS_CHANGED`, com a origem e, nas operações internas, a chave da operação)
- [X] T034 [US2] Edição dos responsáveis no formulário de edição em `mobile/features/properties/components/PropertyEditForm/` e `mobile/app/properties/[id]/edit.jsx`, reaproveitando a etapa Contato (T025) e o conflito de edição (412) que a tela já trata
- [X] T069 [US2] Conferir as telas da história de usuário 2 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa
- [X] T074 [US2] Ajustar a edição dos responsáveis aos frames PROP 13.11 a PROP 13.17 e PROP 13.30 em `mobile/features/properties/components/PropertyEditForm/` e `mobile/app/properties/[id]/edit.jsx`, reaproveitando a etapa Contato da T072: principal retirado sem novo principal (PROP 13.12), último responsável (PROP 13.13), confirmação da troca do principal ao tocar em "Tornar principal", sem salvar (PROP 13.14 e SC-004, conforme a spec, Clarifications, sessão 2026-12-09), salvando, alterações salvas com aviso flutuante e limite de 5 com "Adicionar responsável" desabilitado. O conflito de edição, a barra de ações fixa, o "Salvando…" e o rodapé seguem a edição já entregue (PROP 04.6), porque PROP 13.17 e os demais alcançam toda a edição de propriedade (plan.md, Pendências, divergências)
- [X] T075 [US2] Conferir as telas da história de usuário 2 com PROP 13.11 a PROP 13.17 e PROP 13.30 pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa. Feita em 2026-12-09 pelo MCP do Figma: a edição confere com os frames; o rodapé, o "Salvando…" e o conflito do PROP 13.17 seguem o "Frame sem requisito" da spec

**Ponto de verificação**: as histórias de usuário 1 e 2 funcionam de forma independente

---

## Fase 5: História de usuário 3 - Reativar a propriedade com responsáveis (Prioridade: P2)

**Objetivo**: a reativação pede um ou mais responsáveis, com um principal; a inativação encerra todos

**Teste independente**: reativar uma propriedade inativa escolhendo dois responsáveis

### Testes da história de usuário 3 (ao menos um por cenário de aceite) ⚠️

- [X] T035 [P] [US3] Testes unitários em `org-tests/unit/test_PropertyServiceActivate.py` e `org-tests/unit/test_PropertyServiceInactivate.py`: cenários 3.1 a 3.3; a inativação apaga as linhas de `property_managers` e audita o encerramento de cada responsável (`RN-ORG-21` e `RN-ORG-40`)
- [X] T036 [P] [US3] Testes de contrato de `activateProperty` e `inactivateProperty` em `org-tests/contract/test_activate_sector_and_property_contract.py`: `managers` no corpo, as recusas de `createProperty` e a propriedade inativa sem `managers`, `managerId` e `managerName`
- [X] T037 [P] [US3] Teste Jest do pop-up de reativação com um ou mais responsáveis em `mobile/features/properties/__tests__/property-reactivation-screen.test.js`

### Implementação da história de usuário 3

- [X] T038 [US3] Reativação com a lista em `org/application/property_service.py` (`activate`), com as mesmas regras e a mesma conferência do cadastro (T021), e inativação que encerra todos os responsáveis (`inactivate` e `_ended_manager_metadata`)
- [X] T039 [US3] Pop-up de reativação com vários responsáveis em `mobile/features/properties/property-dialogs.js` e `mobile/app/properties/[id]/index.jsx`, até a UX/UI entregar o frame (plan.md, Pendências). Os frames chegaram em 2026-12-09: o ajuste é a T076
- [X] T070 [US3] Conferir as telas da história de usuário 3 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa
- [X] T076 [US3] Ajustar o pop-up de reativação aos frames PROP 13.18 a PROP 13.23 em `mobile/features/properties/property-dialogs.js` e `mobile/app/properties/[id]/index.jsx`: inicial, responsáveis escolhidos, sem responsável, enviando, propriedade reativada (volta ao detalhe com aviso flutuante) e indisponível, reaproveitando a lista e a folha inferior da T072. Feita em 2026-12-09 (083ec008): título com o nome, texto e ícone do PROP 13.18, "Reativar" habilitado com o erro do PROP 13.20, "Reativando…" no PROP 13.21 (`loadingLabel` no `AppModal`) e o aviso flutuante do PROP 13.22
- [X] T077 [US3] Conferir as telas da história de usuário 3 com PROP 13.18 a PROP 13.23 pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa. Feita em 2026-12-09 pelo MCP do Figma, depois da T076

**Ponto de verificação**: as histórias 1, 2 e 3 funcionam de forma independente

---

## Fase 6: História de usuário 4 - Quem lê "o responsável" continua funcionando (Prioridade: P2)

**Objetivo**: a referência organizacional do setor e o gestor derivado passam a ler o principal da propriedade

**Teste independente**: consultar a referência organizacional e o gestor derivado numa propriedade com dois responsáveis

### Testes da história de usuário 4 (ao menos um por cenário de aceite) ⚠️

- [X] T040 [P] [US4] Teste unitário da referência do setor (cenário 4.1) e da separação das responsabilidades (4.2) em `org-tests/unit/test_PropertyManagersDomain.py`: a referência é o principal da propriedade, e os responsáveis do setor não entram em `managers`. O teste de contrato de `getPropertySector` vem com a SPEC-009 (#145), que implementa a rota
- [X] T041 [P] [US4] Teste unitário do gestor derivado (cenário 4.3, `RN-ORG-118`) pelo principal de `managers` em `users-tests/unit/test_OrgApiStructureDirectory.py`

### Implementação da história de usuário 4

- [X] T042 [US4] Expor o principal da propriedade como referência organizacional em `org/domain/property_managers.py`, para o `getPropertySector` da SPEC-009 usar em `reference.manager` (`RN-ORG-46`)
- [X] T043 [US4] Gestor derivado pelo principal de `managers`, com `managerId` e `managerName` como fallback, em `users/infrastructure/clients/org_api_structure_directory.py` (`_manager`)

**Ponto de verificação**: as histórias 1 a 4 funcionam de forma independente

---

## Fase 7: História de usuário 5 - Transferir e inativar quem é responsável da propriedade (Prioridade: P2)

**Objetivo**: a transferência e a inativação de usuário tratam as responsabilidades pela propriedade

**Teste independente**: inativar um usuário que seja um de dois responsáveis e transferir o principal de uma propriedade escolhendo o novo principal

### Testes da história de usuário 5 (ao menos um por cenário de aceite) ⚠️

- [X] T044 [P] [US5] Testes unitários do efeito em `org-tests/unit/test_UserManagerChangeDomain.py`: cenários 5.1 a 5.8 da tabela de casos (propriedades afetadas por tipo de operação, bloqueio do único responsável antes do principal, aviso de limite, já responsável pelo destino e transferência na mesma propriedade), research D6
- [X] T045 [P] [US5] Testes unitários da idempotência em `org-tests/unit/test_UserManagerChangeService.py`: mesma chave e mesmo corpo devolvem o resultado gravado; mesma chave e outro corpo dão `OPERATION_ID_CONFLICT` (`data-model.md` › Operação aplicada (`property_manager_changes.request_hash` e `.result`))
- [X] T046 [P] [US5] Testes de contrato das operações internas em `org-tests/contract/test_property_manager_changes_contract.py`: `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`, com os 409, o 400 de `primaryManagers`, o aviso e o 401 sem token de serviço (ADR-031)
- [X] T047 [P] [US5] Teste de integração da aplicação em `org-tests/integration/test_PostgresUserManagerChange.py`: `apply` numa transação, versão incrementada, linha em `property_manager_changes` e repetição sem aplicar de novo
- [X] T048 [P] [US5] Testes unitários da transferência em `users-tests/unit/test_UserTransferPropertyManagers.py`: `check` depois do alcance e das travas, ordem invalidação da Auth API → `apply` → commit, falha na Auth API sem chamar `apply`, falha no `apply` com 503 e nada gravado, transferência na mesma propriedade sem `apply`, e `warnings` na resposta
- [X] T049 [P] [US5] Testes unitários da inativação em `users-tests/unit/test_UserInactivationPropertyManagers.py`: `check` antes de iniciar (409 sem alterar a situação nem revogar sessões), `apply` com o `inactivationId` antes da revogação e retomada com a mesma chave depois de falha
- [X] T050 [P] [US5] Testes de contrato em `users-tests/contract/test_transfer_contract.py` e `users-tests/contract/test_inactivation_contract.py`: cenários 5.1 a 5.3 e 5.5 a 5.8, com `primaryManagers`, `USER_IS_LAST_PROPERTY_MANAGER`, `USER_IS_PRIMARY_PROPERTY_MANAGER` com `remainingManagers` (`id` e `name`) e `TransferEnvelope.warnings`
- [X] T051 [P] [US5] Testes Jest da inativação e da transferência em `mobile/features/users/__tests__/user-transfer-screen.test.js` e `mobile/features/users/__tests__/user-inactivation.test.js`: mensagem dos dois 409 e do aviso de limite

### Implementação da história de usuário 5

- [X] T052 [US5] Calcular o efeito em `org/domain/user_manager_change.py`: propriedades afetadas, bloqueios, validação de `primaryManagers` e aviso (research D6)
- [X] T053 [US5] Casos de uso `check` e `apply` em `org/application/user_manager_change_service.py`, com a idempotência pela chave, a gravação numa transação, a versão, o evento `PROPERTY_MANAGERS_CHANGED` com origem e `operationId`, e a entrada `managersChanged` quando o histórico existir (T033)
- [X] T054 [US5] Repositório das operações aplicadas em `org/infrastructure/repositories/postgres_property_manager_change_repository.py` e na versão em memória, com a porta em `org/application/ports/property_manager_change_repository.py` (`data-model.md` › Operação aplicada)
- [X] T055 [US5] Autenticação do serviço chamador no `org-api` em `org/api/internal_auth.py`, no padrão de `users/api/internal_auth.py` e com `sura_common.service_auth`: só o consumidor `usuarios`, sem exigir token em `local` e `test` (ADR-031). Enquanto nenhum serviço emite o token, vale a exceção do plan.md ("Acompanhamento de complexidade"); o teste de contrato T046 cobre o 401 com um token inválido ou de outro serviço, usando o `ServiceTokenIssuer` de teste
- [X] T056 [US5] Rotas internas `POST /property-managers/user-changes/check` e `PUT /property-managers/user-changes/{operationId}` em `org/api/routes/property_manager_changes.py`, registradas em `org/api/routes/__init__.py`, com os schemas e os erros do contrato
- [X] T057 [US5] Cliente das operações internas no `users-api` em `users/infrastructure/clients/org_api_property_managers.py`, com a porta em `users/application/ports/property_managers.py`, propagação do identificador de correlação e 503 quando o `org-api` não responde. Sem token de serviço, como as demais chamadas internas, até a TASK-USER-034 (plan.md, "Acompanhamento de complexidade"); deixar o ponto de injeção do cabeçalho `Authorization` pronto para ela
- [X] T058 [US5] Transferência em `users/application/user_transfer_service.py` e `users/api/transfer.py`: `check` depois do alcance e das travas, 409 com os nomes dos responsáveis que ficam (research D9), `apply` entre a invalidação da Auth API e o commit, log com a chave da transferência se o commit falhar depois do `apply` (research D5) e `warnings` na resposta
- [X] T059 [US5] Inativação em `users/application/user_inactivation_service.py` e `users/application/ports/inactivation.py`: `check` antes de `start`, `apply` com o `inactivationId` antes da revogação, repetido na retomada
- [X] T060 [US5] `primaryManagers`, os dois 409 e `TransferEnvelope` em `users/api/schemas.py`, `users/api/routes.py` e `users/api/errors.py`
- [X] T061 [US5] Mensagens dos dois 409 e do aviso de limite em `mobile/features/users/user-inactivation.js`, `mobile/features/users/user-transfer.js`, `mobile/app/users/[id]/inactivate.jsx`, `mobile/app/users/[id]/transfer.jsx` e `mobile/services/users/users-service.api.js`. O passo de escolha do novo principal espera o frame da UX/UI (plan.md, Pendências); até lá, a tela mostra a mensagem do servidor e a verificação manual vai na descrição do PR. Os frames chegaram em 2026-12-09: o passo de escolha é a T078. A tela de inativação é da SPEC-015, por decisão do Tech Lead (T4 do mapa de contrato do G2; revisão de 2026-12-09 no [#150](https://github.com/SURA-Team/SURA/pull/150)); as mensagens dos 409 desta tarefa continuam nesta spec
- [X] T071 [US5] Conferir as telas da história de usuário 5 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa
- [X] T078 [US5] Escolha do novo principal na transferência de usuário, conforme os frames PROP 13.27 a PROP 13.29, em `mobile/features/users/user-transfer.js` e `mobile/app/users/[id]/transfer.jsx`: "Responsáveis que ficam" no pop-up de transferência (PROP 13.27); bloqueio pelo último responsável (PROP 13.28), com o nome da propriedade de `details.properties` (research D11); e aviso de destino com 5 responsáveis depois da transferência concluída (PROP 13.29). O bloco aparece depois do primeiro envio: os responsáveis que ficam vêm do 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`, sem ninguém escolhido e com a mensagem de PROP 13.25; o reenvio leva `primaryManagers` e mantém o que já foi preenchido (research D12). Cada responsável que fica mostra "cargo · propriedade" quando o 409 traz `jobTitleName` e `linkPropertyName` (research D10). Testes em `mobile/features/users/__tests__/`, cobrindo os cenários 5.5, 5.6 e 5.8 do lado do aplicativo, na transferência. Feita em 2026-12-09, com textos provisórios no padrão das telas de responsáveis, para a validação da UX/UI; a conferência com os frames é a T079. A parte da inativação (bloco "Novo principal da <propriedade>", um por propriedade de `details.properties`, erro sem novo principal e bloqueio pelo último responsável, PROP 13.24 a PROP 13.26, em `mobile/features/users/user-inactivation.js` e `mobile/app/users/[id]/inactivate.jsx`) passou para a SPEC-015 por decisão do Tech Lead (T4 do mapa de contrato do G2; revisão de 2026-12-09 no [#150](https://github.com/SURA-Team/SURA/pull/150)); já está implementada nesta branch (63c674a3 e 083ec008) e é a base da SPEC-015. O código não é revertido: `NewPrimaryManagersField`, `new-primary-managers.js` e `property-manager-blocks.js` são compartilhados com a transferência e ficam nesta spec
- [X] T079 [US5] Conferir as telas da transferência de usuário com PROP 13.27 a PROP 13.29 pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa. Feita em 2026-12-09 pelo MCP do Figma (083ec008): "Responsáveis que ficam" com a lista de responsáveis ("Principal" e "Tornar principal") e os textos dos PROP 13.27 e 13.29; o nome da propriedade vem depois de "propriedade", pedido à UX/UI no PR. A conferência dos PROP 13.24 a PROP 13.26 (inativação) é da SPEC-015, junto com USR 15.44 a USR 15.55; a feita nesta branch fica registrada no PR como ponto de partida

**Ponto de verificação**: todas as histórias de usuário funcionam de forma independente

---

## Fase 8: Acabamento e assuntos transversais

**Objetivo**: documentação, contrato sincronizado e validação de ponta a ponta

- [X] T062 [P] Atualizar `x-sura-status` das operações entregues para `IMPLEMENTADO` em `docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml` e `docs/04-contratos/openapi/usuarios.openapi.yaml` (`createProperty`, `updateProperty`, `activateProperty`, `inactivateProperty`, `getProperty`, `listProperties`, as duas internas, `lookupUsersByIds`, `transferUser` e `inactivateUser`), e retirar a pendência de `lookupUsersByIds` que só falava da implementação
- [X] T063 [P] Atualizar os documentos que citam o responsável único (plan.md, "Ordem de entrega"): `docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md`, a nota na `RN-ORG-51` em `docs/03-modulos/estrutura-organizacional/regras-de-negocio.md` (ADR-040, decisão 3) e `apps/mobile/docs/api-contract.md`
- [X] T064 [P] Atualizar `services/org-api/README.md` e `services/users-api/README.md` com as rotas internas novas e o `lookupUsersByIds`
- [X] T065 Rodar as verificações do quickstart: `python -m ruff check` nos dois serviços, `python -m pytest services/org-api`, `python -m pytest services/users-api`, `npm --prefix apps/mobile test`, `npm --prefix apps/mobile run lint` e `npx tsc --noEmit` em `apps/mobile`
- [X] T066 Percorrer o roteiro manual de [quickstart.md](quickstart.md) (passos 1 a 14) e registrar o resultado na descrição do PR, com a verificação manual das telas que ainda esperam o frame da UX/UI
- [X] T067 (revisão do QA no [#150](https://github.com/SURA-Team/SURA/pull/150)) Bloqueios: (1) `/api/v1/users/lookup` (`lookupUsersByIds`, interna) passa a 404 no gateway, em `infra/compose/gateway/nginx.conf`, e entra na lista do `README.md` (ADR-031); (2) o `request_hash` de `applyUserPropertyManagerChange` identifica só a operação (`userId`, `kind`, `originPropertyId` e `destinationPropertyId`), sem `requestedBy` e `primaryManagers`, para a retomada de uma inativação pendente por outra pessoa ou sem `primaryManagers` devolver o resultado gravado (research D5), em `org/domain/user_manager_change.py`, com os testes em `org-tests/unit/test_UserManagerChangeService.py`, `org-tests/contract/test_property_manager_changes_contract.py` e `users-tests/unit/test_UserInactivationPropertyManagers.py`. Pontos que não bloqueiam: na gravação da propriedade, só a violação do CNPJ único vira `PROPERTY_ALREADY_EXISTS`, em `org/infrastructure/repositories/postgres_property_repository.py`, com os testes em `org-tests/integration/test_PostgresPropertyManagers.py`; a descrição de `inactivateUser` registra a retomada por outra pessoa e o 409 dos responsáveis depois de iniciar; o comentário do destino inativo na transferência; as operações internas novas na tabela do ADR-031; e o link da TASK-DOC-083 para a spec. Contrato, `data-model.md` e research D5 acompanham a regra da idempotência
- [X] T080 [P] Atualizar as seções 5.2, 5.3, 5.4 e 5.8 da `docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md` com os vários responsáveis e os links dos frames PROP 13.01 a PROP 13.30 (plan.md, "Ordem de entrega") (feito em 2026-12-09 com os frames citados no spec.md, sem abrir o Figma, cujo MCP não estava autorizado: os textos dos frames não foram transcritos; a lista de responsáveis ficou na nova 5.2.3, o card da lista ganhou o principal em 5.1, e a linha da reativação de propriedade na seção 11 passou a apontar o que ainda falta desenhar)
- [X] T081 Depois de T072 a T080 e T085, rodar de novo as verificações do aplicativo da T065 (`npm --prefix apps/mobile test`, `npm --prefix apps/mobile run lint` e `npx tsc --noEmit` em `apps/mobile`) e os passos de telas do [quickstart.md](quickstart.md), e registrar o resultado na descrição do PR. Feita em 2026-12-09: aplicativo com 1358 testes, lint e tipos sem erro; passos de tela 2, 4, 6, 8, 9 e 10 do quickstart no Expo web, modo mock, todos conforme o esperado (resultado na descrição do PR). A inativação de usuário saiu dos passos de tela desta tarefa, porque a tela é da SPEC-015 (T078); o passo 12 também foi percorrido e passou, e fica no PR como registro

### Revisão do plano com os frames PROP 13.01 a PROP 13.30 (research D10 a D12)

Decisões do Tech Lead de 2026-12-09 (plan.md, Pendências). O contrato já está alterado, nesta branch, antes do código.

- [X] T082 [P] `propertyId` e `jobTitleId` do vínculo oficial vigente, opcionais, em `lookupUsersByIds` (`UserLookupItem`) e `listPropertyManagerCandidates` (`PropertyManagerCandidate`), em `users/application/user_lookup_queries.py`, na consulta de candidatos e em `users/api/schemas.py`, ausentes sem vínculo (research D10). Testes de contrato das duas operações em `users-tests/contract/` e unitários das consultas
- [X] T083 `jobTitleName` e `linkPropertyName` opcionais em `PropertyManager` (`getProperty` e `listProperties`) e em `Manager` (`listPropertyManagers`), com os nomes do cargo e da propriedade lidos do banco do `org-api` em lote, a partir do `jobTitleId` e do `propertyId` que T082 devolve, sem devolver os identificadores e sem chamada nova ao Serviço de Usuários (research D10), em `org/infrastructure/clients/users_api_user_lookup.py`, no cliente dos candidatos, em `org/api/routes/presenters.py` e em `org/api/schemas/property.py`. No `check`, `details.properties` (`propertyId` e `propertyName`) no 409 `USER_IS_LAST_PROPERTY_MANAGER`, mantendo `details.propertyIds` (research D11), em `org/domain/user_manager_change.py` e na rota. `lookupPropertiesByIds` e `lookupJobTitlesByIds` passam a aceitar o consumidor `usuarios` (ADR-031). Testes: unitários da resolução dos nomes (sem vínculo, cargo ou propriedade inexistente, Serviço de Usuários sem resposta), contrato das cinco operações e integração da leitura em lote. Depende de T082 só no ponto de integração; o teste de contrato usa o dublê do Serviço de Usuários
- [X] T084 No `users-api`, cada item de `remainingManagers` do 409 `USER_IS_PRIMARY_PROPERTY_MANAGER` ganha `jobTitleName` e `linkPropertyName`: o vínculo vem da própria base, e os nomes vêm de `lookupPropertiesByIds` e `lookupJobTitlesByIds` do `org-api`, numa chamada de cada, só nesse caminho. Se elas falharem, os campos ficam ausentes e o 409 segue, sem 503 (research D10). O 409 `USER_IS_LAST_PROPERTY_MANAGER` repassa `details.properties` (research D11). Em `users/infrastructure/clients/` (cliente novo das duas consultas, com a porta em `users/application/ports/`, a correlação e o mesmo tratamento do token de serviço das demais chamadas internas), `users/api/errors.py`, `users/application/user_transfer_service.py` e `users/application/user_inactivation_service.py`. Testes unitários e de contrato de `transferUser` e `inactivateUser`, inclusive com as consultas indisponíveis. Depende de T083
- [X] T085 [P] Aplicativo: "cargo · propriedade" abaixo do nome na lista de responsáveis, na folha de busca e no detalhe (PROP 13.02, 13.03, 13.07 e 13.11), em `mobile/features/properties/components/PropertyManagersList/index.jsx` e `mobile/features/properties/components/PropertyManagersSheet/index.jsx`, só com os campos presentes, sem o separador quando falta um deles (research D10); `jobTitleName`, `linkPropertyName` e `details.properties` em `mobile/services/properties/`, `mobile/services/users/` e nos mocks e fixtures de `mobile/services/mocks/`, para a T078 e esta tarefa não esperarem o backend. Testes de componente da lista e da folha
- [X] T086 Depois de T082 a T085, rodar `python -m ruff check` e `python -m pytest` no `org-api` e no `users-api` e as verificações do aplicativo, devolver a `IMPLEMENTADO` o `x-sura-status` das operações que a revisão passou a `AJUSTE_APROVADO` (`listPropertyManagers`, `checkUserPropertyManagerChange`, `lookupPropertiesByIds`, `lookupJobTitlesByIds`, `lookupUsersByIds`, `listPropertyManagerCandidates`, `transferUser` e `inactivateUser`), atualizar `apps/mobile/docs/api-contract.md` com os campos novos e registrar o resultado na descrição do PR

### Revisão do Tech Lead de 2026-12-09 e DEC-078

- [X] T087 [US5] Bloqueio no `apply` de uma inativação já iniciada (revisão do Tech Lead no [#150](https://github.com/SURA-Team/SURA/pull/150), item 1; ADR-040, decisão 6): com `USER_IS_LAST_PROPERTY_MANAGER`, `USER_IS_PRIMARY_PROPERTY_MANAGER` ou o 400 em `primaryManagers`, revogar as sessões mesmo assim, sem confirmar a revogação, para a inativação ficar pendente das responsabilidades, e responder o 409, em `users/application/user_inactivation_service.py`. Descrição de `inactivateUser` no contrato de Usuários (o 409 também na retomada) e research D5. Testes em `users-tests/unit/test_UserInactivationPropertyManagers.py`: bloqueio na primeira chamada, entre o `check` e o `apply`; bloqueio na retomada; e retomada que conclui depois de definido outro responsável
- [X] T088 [P] Token de serviço nas chamadas do `users-api` ao `org-api` (item 2 da revisão): `service_token_for` em `users/infrastructure/clients/service_token.py`, com o destino `estrutura-organizacional`, em `get_property_managers` e `get_structure_names` de `users/api/dependencies.py`; teste de que o `Authorization` sai em `users-tests/unit/test_OrgApiServiceToken.py`. Sai a `x-sura-pendencia` de `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`; plan.md ("Acompanhamento de complexidade") e o docstring de `org/api/internal_auth.py` passam a tratar só a lacuna do `org-api` para o `users-api`, até a TASK-USER-034
- [X] T089 [P] Passo 4 do [quickstart.md](quickstart.md) sem o `managersChanged`, que vem com a SPEC-012 (T033) (item 4 da revisão)
- [X] T090 [P] Em `mobile/app/users/[id]/transfer.jsx`, a descrição da transferência concluída sem aviso deixa de juntar `warningsDescription`, sempre vazio nesse ramo (item 6 da revisão)
- [X] T091 [P] Busca sem resultado na folha dos responsáveis da propriedade no padrão do PROP 09.48, com "Nenhuma pessoa encontrada", a frase e "Limpar busca" ([DEC-078](https://suricatotask.lovable.app/decisoes), q5), em `mobile/features/properties/components/PropertyManagersSheet/index.jsx`, na mesma versão da SPEC-009; "Limpar busca" volta aos candidatos iniciais. Teste em `mobile/features/properties/__tests__/property-managers.test.js`. As perguntas 1, 2, 4 e 6 da DEC-078 já estavam atendidas pelo aplicativo, e a 3, a 7 e a 8 são da UX/UI ou de um Retoque à parte
- [X] T092 Conferência visual tela a tela com os frames PROP 13.01 a PROP 13.30 (menos 13.24 a 13.26, da SPEC-015), a pedido do dono da spec em 2026-12-09: cada frame, recortado da página SPEC 013 do Figma pelo MCP, ao lado da captura do aplicativo no mesmo estado (Expo web, modo mock, 390 px). Ajustes na lista de responsáveis (avatar colorido com iniciais brancas, nome em 16, "cargo · propriedade" em 13 que quebra a linha, "x" simples numa área de 44, moldura com raio 16), na folha de busca (campo de busca que sumia espremido pela lista, título em 18, "x" simples, busca sem resultado no padrão do PROP 09.48 e "Adicionar" cinza quando desabilitado), na frase da pessoa principal (só no cadastro), no erro do principal retirado na edição (na hora, PROP 13.12) e no ícone da transferência com o destino cheio (atenção, PROP 13.29). O que fica fora desta spec está na descrição do PR

### Homologação do Tech Lead de 2026-12-10

- [X] T093 [US1] Folha "Adicionar responsáveis" acima do teclado, no iPhone e no Android (homologação no [#150](https://github.com/SURA-Team/SURA/pull/150), item 1): a folha sobe a parte que o teclado cobre (`keyboardOverlap`), medida entre o fim da camada escura e o topo do teclado, e usa o espaço que sobra acima dele, com a busca e a lista visíveis e a lista rolando entre elas e "Adicionar". Quando a janela já encolhe com o teclado, nada sobe. Em `mobile/features/properties/components/PropertyManagersSheet/index.jsx`, que a folha do setor da SPEC-009 também usa. Testes em `mobile/features/properties/__tests__/property-managers.test.js`. A conferência no aparelho, inclusive o primeiro toque em "Limpar busca" com o teclado aberto, fica na nova homologação
- [X] T094 [US2] "x" do único responsável na edição (PROP 13.13; item 2): em cinza 400, mais claro que o "x" ativo do PROP 13.11, como no frame, em `mobile/features/properties/components/PropertyManagersList/index.jsx`; a orientação continua o texto fixo abaixo da lista, como o frame desenha. O que o frame não define (o que acontece ao tocar no "x" desabilitado) vai na descrição do PR como pedido à UX/UI. Teste em `mobile/features/properties/__tests__/property-edit-managers.test.js`
- [X] T095 [P] Textos (item 3): PROP 13.27 sem gênero ("…onde é responsável principal"), em `mobile/features/users/new-primary-managers.js`, e o subtítulo da edição no plural ("Atualize os responsáveis e as informações de contato."), em `mobile/app/properties/[id]/edit.jsx`. Teste em `mobile/features/users/__tests__/user-transfer-screen.test.js`

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências
- **Base (Fase 2)**: depende da Preparação; BLOQUEIA todas as histórias
- **US1 e US2 (P1)**: dependem da Base; a US2 reaproveita a etapa Contato da US1 no aplicativo (T034 depende de T025)
- **US3 (P2)**: depende da Base; reaproveita a conferência do cadastro (T038 depende de T021)
- **US4 (P2)**: depende da Base; não depende das outras histórias
- **US5 (P2)**: depende da Base; não depende das outras histórias no backend
- **Acabamento (Fase 8)**: depende das histórias entregues
- **Revisão de 2026-12-09 (T082 a T086)**: T084 depende de T083; T085 e T078 usam os mocks e não esperam o backend; T086 vem depois de T082 a T085

### Dependências externas

- **SPEC-012 (#148)**: histórico da propriedade. A T033, que grava a troca de responsáveis nesse histórico, foi transferida para ela por decisão do Tech Lead de 2026-12-06, e o merge da SPEC-013 não espera o dela (plan.md, "Ordem de entrega", item 5)
- **TASK-USER-034**: emissão do token de serviço; até ela, as chamadas internas novas seguem a exceção do plan.md
- **SPEC-009 (#145)**: rota `getPropertySector`, para o teste de contrato do cenário 4.1 (T040)
- **SPEC-020 (#157)**: se receber merge antes, a conferência de candidato com escopo (`propertyId`) vale para cada item de `managers` em T021 e T031
- **UX/UI**: os frames da lista de responsáveis, do pop-up de reativação e da escolha do novo principal foram entregues em 2026-12-09 (página SPEC 013 do Figma, PROP 13.01 a PROP 13.30); o ajuste do aplicativo é T072 a T079 e T085, com o backend de T082 a T084. As pendências que ainda restam estão nos avisos "Telas a desenhar" e "Frame sem requisito" da seção "Telas e frames do Figma" do spec.md e não bloqueiam essas tarefas. A tela de inativação de usuário (PROP 13.24 a PROP 13.26) é da SPEC-015 (T078)

### Dentro de cada história de usuário

- Os testes são escritos antes e falham antes da implementação
- Domínio antes dos casos de uso, casos de uso antes das rotas, backend antes do aplicativo

### Oportunidades de paralelismo

- Fase 2: o bloco do `users-api` (T003 a T006) corre em paralelo com o domínio e o banco do `org-api` (T007 a T014); T015 e T017 também são independentes
- Depois da Base, a US4 e a US5 no backend correm em paralelo com a US1 e a US2
- Dentro da US5, os testes T044 a T051 são todos [P]; o `org-api` (T052 a T056) e o `users-api` (T057 a T060) só se encontram no contrato, que já está definido

---

## Exemplo de paralelismo: história de usuário 5

```bash
# Testes juntos:
Tarefa: "Testes unitários do efeito em org-tests/unit/test_UserManagerChangeDomain.py"
Tarefa: "Testes de contrato das operações internas em org-tests/contract/test_property_manager_changes_contract.py"
Tarefa: "Testes unitários da transferência em users-tests/unit/test_UserTransferPropertyManagers.py"

# org-api e users-api em paralelo, guiados pelo contrato:
Tarefa: "Casos de uso check e apply em org/application/user_manager_change_service.py"
Tarefa: "Cliente das operações internas em users/infrastructure/clients/org_api_property_managers.py"
```

---

## Estratégia de implementação

### MVP primeiro (só a história de usuário 1)

1. Fases 1 e 2
2. Fase 3 (US1): cadastro e leitura com a lista
3. **PARAR E VALIDAR**: cadastrar com dois responsáveis e conferir detalhe e lista

### Entrega incremental

1. Base → US1 → US2: a propriedade passa a ter e manter vários responsáveis
2. US3: reativação e inativação coerentes com a lista
3. US4: quem lê o responsável passa a ler o principal
4. US5: transferência e inativação de usuário. A migração e a leitura nova do `users-api` saem no mesmo deploy (plan.md, "Ordem de entrega")

## Observações

- [P] = arquivos diferentes, sem dependências
- Faça commit a cada tarefa ou grupo lógico de tarefas
- Os testes de cada cenário citam o identificador do cenário (por exemplo, "cenário 5.6") no nome ou na docstring
- Código, comentários, logs e testes em português do Brasil, citando `RN-ORG-…`, `ADR-040` e `SPEC-013`
