---

description: "Lista de tarefas da SPEC-020 — Escopo das permissões no backend e no aplicativo"
---

# Tarefas: Escopo das permissões no backend e no aplicativo

**Entrada**: documentos de desenho em `specs/020-escopo-de-permissoes/`

**Tarefa no Suricato**: SPEC-020. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/casos-de-teste-do-escopo.md](contracts/casos-de-teste-do-escopo.md) e [quickstart.md](quickstart.md)

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado. Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR #157 (princípio VI da constituição). Os resultados esperados de cada operação e perfil (SE, PR, ST, SV e AM) estão na [tabela de casos de teste](contracts/casos-de-teste-do-escopo.md); as tarefas citam a linha da tabela em vez de repetir o resultado.

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente. A ordem de entrega do plano (`users-api`, `org-api`, aplicativo e documentos) é respeitada dentro de cada história.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1, US2, US3 e US4)
- Caminhos abreviados: `users/` = `services/users-api/src/users_api/`, `users-tests/` = `services/users-api/tests/`, `org/` = `services/org-api/src/org_api/`, `org-tests/` = `services/org-api/tests/`, `mobile/` = `apps/mobile/src/`

---

## Fase 1: Preparação

**Objetivo**: branch atualizada e pendência de UX/UI encaminhada antes do código

- [X] T001 Trazer a `dev` para a branch `docs/SPEC-020-escopo-de-permissoes` e rodar as verificações atuais (`python -m pytest services/users-api`, `python -m pytest services/org-api`, `npm --prefix apps/mobile test`) para registrar a linha de base antes das mudanças
- [X] T002 Conferir se alguma operação de histórico (SPEC-012) ou de responsáveis do setor (SPEC-009, SPEC-013) já entrou na `dev`; se entrou, acrescentar nesta lista as tarefas de aplicar o alcance a ela, conforme a pesquisa, D9
- [ ] T003 [P] Pedir à UX/UI o desenho do estado de erro da consulta do aviso de administrador único, em Vínculos (VINC 08), como tarefa no Suricato ou na aba Decisões, com a resposta recomendada do plano ("Pendências que não bloqueiam o plano"). A US4 espera essa resposta; o resto segue

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: função de alcance, vínculo de quem chama e cargas de teste nos dois serviços

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

### `users-api`

- [X] T004 [P] Testes unitários da função de alcance em `users-tests/unit/test_Scope.py`: as cinco linhas da tabela "Alcance" do [modelo de dados](data-model.md) (sem escopo, sem vínculo, `property`, `sector` e soma de perfis), o setor como par propriedade e setor (FR-012) e o usuário-alvo sem vínculo (inativo) fora de qualquer escopo
- [X] T005 Criar `users/domain/scope.py` com o tipo `Reach` e a função que o monta a partir de `Principal.scopes_of` e do vínculo de quem chama; mover `in_scope` de `users/domain/transfer.py` para ele e ajustar a transferência para importar daqui, sem mudar o comportamento (pesquisa, D2)
- [X] T006 [P] Criar a porta do vínculo de quem chama em `users/application/ports/official_link.py` e a implementação em `users/infrastructure/postgres_official_link_repository.py`, lendo `user_official_links` (`data-model.md`, "Vínculo oficial"), fora do `TransferRepository`
- [X] T007 Acrescentar em `users/application/permission_checks.py` a função `resolve_reach` que resolve o alcance de uma permissão para quem chama: sem escopo, irrestrito; só com escopo e sem vínculo, 403 `FORBIDDEN` (FR-011); senão, o `Reach` de T005
- [X] T008 Montar a carga comum da [tabela de casos de teste](contracts/casos-de-teste-do-escopo.md) (`property-1`, `property-2`, `sector-reception`, `sector-kitchen`, os quatro usuários) e os perfis SE, PR, ST, SV e AM, cada um com `user_id`, em `users-tests/contract/scope_support.py` (`seed_scope_users`, `scope_principal` e `ScopeResolver`), seguindo o modelo de `users-tests/contract/test_transfer_contract.py`
- [X] T009 [P] Testes de contrato de `getUserOfficialLink` em `users-tests/contract/test_official_link_contract.py`: usuário com vínculo, sem vínculo (sem `officialLink`), inativo com os ids guardados, inexistente e resposta sem dado pessoal; o token de serviço do ADR-031 fica em `users-tests/contract/test_internal_service_auth_contract.py`
- [X] T010 Implementar `getUserOfficialLink` (`GET /users/{id}/official-link`) em `users/application/official_link_queries.py`, `users/api/schemas.py` e `users/api/routes.py`, com a resposta `UserOfficialLink` do `data-model.md` e a autenticação interna de `users/api/internal_auth.py`

### `org-api`

- [X] T011 [P] Atualizar `org-tests/unit/test_Principal.py` (linhas 71 a 77 hoje afirmam a recusa da permissão com escopo) e acrescentar os testes de `scopes_of`
- [X] T012 Acrescentar `scopes_of` ao `Principal`, as constantes `structures.propertySectorManagers.update` e `structures.history.read` e o mapa de escopos aceitos por permissão em `org/domain/permissions.py` (`data-model.md`, "Escopos aceitos por permissão")
- [X] T013 [P] Testes unitários da função de alcance `property` em `org-tests/unit/test_Scope.py`: sem escopo, sem vínculo, propriedade própria, outra propriedade e os alvos de histórico (propriedade e setor na propriedade dentro do alcance; setor e cargo sempre fora para quem tem só escopo, FR-009). Este teste é o que confere o cenário 10 da US1 nesta spec (DEC-016, q7)
- [X] T014 Criar `org/domain/scope.py` com a função de alcance `property` e a regra dos alvos de histórico (pesquisa, D2 e D9)
- [X] T015 [P] Testes unitários do cliente do vínculo em `org-tests/unit/test_UsersApiOfficialLinkClient.py`: 200 com e sem vínculo, 404, falha de rede, tempo esgotado e circuito aberto viram indisponibilidade (503, FR-005), com o identificador de correlação propagado
- [X] T016 Criar a porta `org/application/ports/official_link.py`, a verificação `org/application/scope_checks.py` (`resolve_property_reach`) e o cliente `org/infrastructure/clients/users_api_official_link_client.py`, chamado com o `user_id` do `Principal` e só quando a permissão exigida veio apenas com escopo, sem cache (pesquisa, D1); ligar em `org/api/dependencies.py`
- [X] T017 Criar o stub do `getUserOfficialLink` e os perfis SE, PR, SV e AM (`OfficialLinkStub` e `scope_principal`) em `org-tests/support/users_api_official_link_stub.py`, com a carga comum

**Ponto de verificação**: base pronta; `python -m pytest services/users-api services/org-api` verde, com a transferência sem mudança de comportamento

---

## Fase 3: História de usuário 1 - Quem tem permissão com escopo acessa só o que o escopo alcança (Prioridade: P1) 🎯 MVP

**Objetivo**: o `users-api` e o `org-api` reconhecem o escopo `property` e `sector`, liberam o que está no alcance e recusam o resto

**Teste independente**: os casos de Usuários e de Estrutura Organizacional da [tabela de casos de teste](contracts/casos-de-teste-do-escopo.md), com os perfis SE, PR, ST e SV

### Testes da história de usuário 1 — `users-api` ⚠️

> Escreva estes testes PRIMEIRO e confirme que eles FALHAM antes da implementação

- [X] T018 [P] [US1] Testes de contrato de `listUsers` e `getUser` em `users-tests/contract/test_user_queries_scope_contract.py` (novo) e em `users-tests/contract/test_user_queries_contract.py`: as linhas de `listUsers` e `getUser` da tabela de casos, cobrindo os cenários 1, 2, 3, 4, 5, 7 e 9 (inclusive o identificador inexistente com 403 para quem só tem escopo, D3, e `totalItems` coerente) e o cenário 6 (permissão não resolvida, 503); refazer as asserções das linhas 388 a 395 e 647 a 652, que hoje afirmam a recusa da permissão com escopo
- [X] T019 [P] [US1] Teste de integração do filtro de alcance em `users-tests/integration/test_PostgresUserScope.py`: a mesma condição na página e no `COUNT` de `listUsers` e de `listInvitations`, com `property`, `sector` e inativo (cenário 5, SC-002)
- [X] T020 [P] [US1] Testes de contrato das rotas internas de vínculos em `users-tests/contract/test_links_scope_contract.py` (novo), mantendo `users-tests/contract/test_user_links_contract.py` e `users-tests/contract/test_sector_links_contract.py`: as linhas de `listPropertyUserLinks` e `countPropertyUserLinks` da tabela, inclusive o 403 sem contagem parcial (D6; DEC-016, q3), e as linhas de `countSectorUserLinks` e `listPropertyJobTitles`; dar `user_id` com vínculo ao token `com-escopo` (pesquisa, D12) e refazer a linha 236 de `test_user_links_contract.py` e as linhas 225 a 242 de `test_sector_links_contract.py`
- [X] T021 [P] [US1] Testes de contrato do convite em `users-tests/contract/test_invitations_scope_contract.py` (novo), mantendo `users-tests/contract/test_invitation_contract.py`: as três linhas de `inviteUser` da tabela (FR-006, ADR-030), com o `user-gestor` na carga; refazer as linhas 309 a 317
- [X] T022 [P] [US1] Testes de contrato da gestão de convites em `users-tests/contract/test_invitations_scope_contract.py` (novo), mantendo `users-tests/contract/test_invitation_management_contract.py`: `listInvitations`, `resendInvitation` e `cancelInvitation` com "só quem convidou" mais o alcance sobre o vínculo do convite (D8); refazer as linhas 378, 502 e 722
- [X] T023 [P] [US1] Testes dos candidatos a responsável (cenário 8) em `users-tests/contract/test_property_manager_candidates_contract.py` e `users-tests/unit/test_PropertyManagerCandidateQueries.py`: as duas linhas de `listPropertyManagerCandidates` da tabela e o mesmo critério em `lookupUsersByIds` com `propertyId`; refazer as linhas 253 a 256 do teste de contrato. `lookupUsersByIds` ainda não existe no código (contrato: `APROVADO_NAO_IMPLEMENTADO`): o critério fica para quem a implementar

### Implementação da história de usuário 1 — `users-api`

- [X] T024 [US1] Acrescentar a restrição de alcance a `UserSearch` em `users/domain/user_query.py`, combinada com os filtros `property_id` e `sector_id`; filtro fora do alcance devolve a lista vazia (D4)
- [X] T025 [US1] Aplicar a restrição na página e no `COUNT` em `users/infrastructure/postgres_user_directory.py`, com o inativo fora de qualquer escopo (D5)
- [X] T026 [US1] Trocar `require_unrestricted` pelo alcance em `listUsers` e `getUser`, em `users/application/user_queries.py`: com escopo, 403 para usuário inexistente, fora do alcance ou inativo (D3 e D5); atualizar a docstring do módulo, que diz "sem escopo"
- [X] T027 [US1] Aplicar o alcance às rotas internas de vínculos em `users/application/user_link_queries.py`, recusando o pedido inteiro se algum `propertyId` estiver fora do alcance (D6)
- [X] T028 [US1] Aplicar o alcance ao convite em `users/application/invitation_service.py` (destino no alcance e cargo inferior pela porta `JobTitleHierarchy`, D8) e a condição de alcance em `users/infrastructure/postgres_invitation_repository.py`, no `join` com `user_official_links` de `listInvitations`; retirar o PENDENTE das linhas 16 a 18
- [X] T029 [US1] Acrescentar `propertyId` opcional a `listPropertyManagerCandidates` (e a `lookupUsersByIds`, quando ela existir) em `users/api/routes.py` e `users/api/schemas.py`, e separar as concessões sem escopo das só com `property` em `users/application/property_manager_candidate_queries.py` e `users/infrastructure/postgres_authorization_repository.py` (D7)
- [X] T030 [US1] Garantir em `users/api/routes.py` e `users/api/errors.py` o 403 no formato do ADR-019 e o 503 quando a permissão não é resolvida, nas operações alteradas (FR-002 e FR-005)

### Testes da história de usuário 1 — `org-api` ⚠️

- [X] T031 [P] [US1] Testes de contrato de `listProperties` e `getProperty` em `org-tests/contract/test_properties_scope_contract.py` (novo): as linhas da tabela de casos de Estrutura Organizacional, cobrindo os cenários 1, 2, 4, 5 e 7, o identificador inexistente com 403 (D3), o cenário 6 (503 quando `getUserOfficialLink` falha, só para quem tem escopo) e o registro de `ACCESS_FORBIDDEN` na recusa
- [X] T032 [P] [US1] Testes unitários do alcance em `org-tests/unit/test_PropertyServiceList.py` e `org-tests/unit/test_PropertyServiceCreateAndGet.py` (lista, `list_selectable` e `get` com PR e SV) e teste de integração do filtro por identificadores na página e no total em `org-tests/integration/test_PostgresPropertySearch.py`
- [X] T033 [P] [US1] Testes de `listPropertyLinkedUsers`, `getPropertyFormOptions` e `listPropertyManagers` em `org-tests/contract/test_property_form_contract.py` e `org-tests/unit/test_PropertyFormService.py`: as linhas da tabela, com e sem `propertyId` (sem `propertyId`, quem tem a leitura só com escopo recebe só os candidatos sem escopo, DEC-016, q5); refazer as linhas 26 a 28 e 76 a 81 de `test_PropertyFormService.py`
- [X] T034 [P] [US1] Testes do responsável (cenário 8) em `org-tests/unit/test_PropertyServiceManagerCandidate.py` e `org-tests/unit/test_UsersApiPropertyManagerDirectory.py`: `propertyId` enviado em `updateProperty` e `activateProperty` e não enviado em `createProperty` (as duas linhas da tabela)
- [X] T035 [P] [US1] Testes da propagação do 403 do `users-api` em `org-tests/unit/test_UsersApiCollaboratorCounter.py`, `org-tests/contract/test_properties_scope_contract.py` e `org-tests/contract/test_authorization_responses_contract.py`: 403 `FORBIDDEN` com o `requiredPermission` recebido, e não 503 (D6); refazer as linhas 210 a 214 do teste de contrato

### Implementação da história de usuário 1 — `org-api`

- [X] T036 [US1] Acrescentar a restrição de identificadores de propriedade ao `PropertyQuery` em `org/application/ports/property_repository.py` e aplicá-la em `org/infrastructure/repositories/postgres_property_repository.py` e `org/infrastructure/repositories/in_memory_property_repository.py`, igual na página e no total (D4)
- [X] T037 [US1] Trocar `_require` pelo alcance em `get`, `list`, `list_linked_users` e `list_selectable` de `org/application/property_service.py`, comparando o `id` do caminho com a propriedade do vínculo antes de ler o banco (D3)
- [X] T038 [US1] Passar `propertyId` na conferência do responsável (`_ensure_manager_candidate`) de `update` e `activate` em `org/application/property_service.py` e em `org/infrastructure/clients/users_api_property_manager_directory.py`; não passar em `create` (D7)
- [X] T039 [US1] Acrescentar `propertyId` opcional a `listPropertyManagers` em `org/api/routes/properties.py` e `org/application/property_form_service.py`: com `structures.properties.read` só com escopo, exige vínculo; com `propertyId`, exige a própria propriedade; sem `propertyId`, repassa a consulta sem propriedade, que devolve só os candidatos sem escopo (D7; DEC-016, q4 e q5). Aplicar o alcance também a `form_options` (`getPropertyFormOptions`): permitida com vínculo e 403 sem vínculo (DEC-016, q5)
- [X] T040 [US1] Propagar o 403 do `users-api` como 403 em `org/infrastructure/clients/users_api_collaborator_counter.py` (hoje qualquer status diferente de 200 vira 503, linhas 312 a 322) e em `org/application/errors.py` e `org/api/errors.py` (D6)

**Ponto de verificação**: os casos de Usuários e de Estrutura Organizacional da tabela passam com os perfis SE, PR, ST e SV; o cenário 10 (histórico) está coberto pelos testes de alcance de T013 (DEC-016, q7) e, se T002 achar operação de histórico na `dev`, pelo teste dela; o teste de contrato das operações de histórico fica com a SPEC-012

---

## Fase 4: História de usuário 2 - O catálogo e o contrato dizem os escopos aceitos (Prioridade: P1)

**Objetivo**: os catálogos registram os escopos aceitos, a concessão fora deles é recusada e os documentos param de contradizer as matrizes

**Teste independente**: a seção "Catálogo e concessão" da tabela de casos e o passo 2 do [quickstart](quickstart.md)

### Testes da história de usuário 2 ⚠️

- [X] T041 [P] [US2] Teste do catálogo do `users-api` em `users-tests/unit/test_RegisterPermissionCatalog.py` (cenário 1): `allowedScopes` igual à tabela do `data-model.md`; refazer as linhas 132 a 138
- [X] T042 [P] [US2] Teste do catálogo do `org-api` em `org-tests/unit/test_RegisterPermissionCatalog.py` (cenário 1): as 15 permissões, com `property` nas quatro do `data-model.md`; refazer as linhas 38 a 42
- [X] T043 [P] [US2] Teste de contrato da concessão em `users-tests/contract/test_roles_contract.py` (cenário 2): `users.users.read` com `property` aceito; `structures.sectors.read` com `property`, 400 `VALIDATION_ERROR` (FR-008)

### Implementação da história de usuário 2

- [X] T044 [P] [US2] Registrar `property` e `sector` em `users.users.read` e `property` em `users.links.read` em `users/domain/permissions.py` (D10)
- [X] T045 [P] [US2] Registrar `allowedScopes` a partir do mapa de T012 em `org/register_permission_catalog.py`, com as duas permissões novas (D9 e D10)
- [X] T046 [P] [US2] Corrigir o README dos contratos em `docs/04-contratos/openapi/README.md` para apontar as matrizes de Usuários, de Estrutura Organizacional e de Arquivos (FR-014)
- [X] T047 [P] [US2] Corrigir a [Matriz de Permissões — Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md): seção 5 vira referência à Matriz de Usuários; sai o PENDENTE do registro dos escopos e o parágrafo sobre `allowedScopes: []` (FR-015)
- [X] T048 [P] [US2] Corrigir a [Matriz de Permissões — Usuários](../../docs/03-modulos/usuarios/matriz-de-permissoes.md): a frase que remete à TASK-DOC-075 aponta para a seção "Avaliação do escopo nas operações" do ADR-007 (FR-015)
- [X] T049 [US2] Corrigir os documentos da lista da TASK-DOC-081 citados no plano ("Documentos a corrigir na implementação"): FEAT-USER-004 e TASK-USER-006 (pendência de escopo aponta para a Matriz de Usuários); ADR-013, FEAT-ORG-001, FEAT-ORG-006, TASK-DOC-064, FEAT-USER-007, Especificação de UX/UI de Estrutura Organizacional e Discovery de busca global (perfis da versão anterior trocados pelas permissões e status "em revisão" corrigido) (FR-016). Conferir as linhas antes de alterar, porque a `dev` pode ter mudado
- [X] T050 [US2] Verificação manual do cenário 3 e do cenário 4: conferir, permissão por permissão, os escopos aceitos na descrição geral dos dois contratos, nas matrizes e nos catálogos registrados (SC-004), e procurar em `docs/` por "Usuários não tem matriz" e pelos perfis da versão anterior; registrar o resultado na descrição do PR #157. Feito em 2026-11-26 por script: catálogo e matrizes batem nas 28 permissões, e a descrição geral dos dois contratos lista os mesmos escopos; o resultado entra na descrição do PR com a T069

**Ponto de verificação**: os catálogos registrados coincidem com o contrato e as matrizes, e a US1 passa a ter efeito para perfis cadastrados

---

## Fase 5: História de usuário 3 - O aplicativo esconde a ação que a pessoa não pode fazer (Prioridade: P2)

**Objetivo**: o aplicativo lê o `scope`, esconde a ação fora da permissão ou do alcance e continua mostrando o aviso do 403

**Teste independente**: a seção "Aplicativo" da tabela de casos e o passo 5 do [quickstart](quickstart.md)

### Testes da história de usuário 3 ⚠️

- [X] T051 [P] [US3] Testes de `getUserGrants` na API e no mock em `mobile/services/__tests__/permissions-service.api.test.js` e `mobile/services/__tests__/permissions-service.test.js`: `{ code, scope }` com e sem escopo; refazer as linhas 56 a 77 e 91 a 100 do teste da API
- [X] T052 [P] [US3] Testes de `can(code, alvo)` em `mobile/hooks/__tests__/use-user-permissions.test.js`: sem escopo; com escopo e sem alvo; com escopo e alvo dentro e fora do alcance; vínculo carregado só quando há escopo; falha das permissões sem nenhuma ação concedida (FR-022); falha do vínculo sem as concessões com escopo, com ou sem alvo, e com as sem escopo valendo (DEC-016, q6); erro exposto nos dois casos (cenários 3 e 5)
- [X] T053 [P] [US3] Teste de "Enviar arquivo" em `mobile/features/files/__tests__/file-screens.test.js` (cenário 1): sem `files.files.create`, o botão não aparece e nenhuma requisição de criação é feita
- [X] T054 [P] [US3] Testes das ações de Estrutura Organizacional em `mobile/features/properties/__tests__/property-scope-actions.test.js` (novo) e `mobile/features/job-titles/__tests__/job-title-effective-permissions.test.js` (cenários 2 e 3): ações do detalhe de propriedade e do setor na propriedade com o alvo fora do alcance; "Cadastrar cargo" com as permissões do formulário
- [X] T055 [P] [US3] Testes de Usuários em `mobile/features/users/__tests__/invitations-screen.test.js` e `mobile/features/users/__tests__/users-scope-screens.test.js` (novo) (cenários 2, 4 e 5): botões ocultos sem a permissão; 403 de reenviar e cancelar convite mostra "Sem permissão para esta ação"; falha das permissões mostra o estado de erro, e não "sem acesso"

### Implementação da história de usuário 3

- [X] T056 [US3] Criar `getUserGrants` em `mobile/services/permissions/permissions-service.api.js`, `mobile/services/permissions/permissions-service.mock.js` e `mobile/services/permissions/permissions-service.js`, mantendo `getUserPermissions` (D11), e acrescentar concessões com escopo em `mobile/services/mocks/fixtures/permissions-fixtures.js`
- [X] T057 [US3] Expor as concessões, o vínculo da própria pessoa (`officialLink` de `getMyProfile`) e `can(code, alvo)` em `mobile/hooks/useUserPermissions.js` (`data-model.md`, "Aplicativo")
- [X] T058 [P] [US3] Conferir `files.files.create` antes de mostrar "Enviar arquivo" em `mobile/app/files/index.jsx` (linhas 238 a 240, 276 e 425 a 437) (FR-020)
- [X] T059 [P] [US3] Passar o alvo (`propertyId` e `sectorId`) às ações dos detalhes em `mobile/app/properties/[id]/index.jsx` e `mobile/app/properties/[id]/sectors/[sectorId]/index.jsx`, conferir `structures.propertySectorManagers.update` (ADR-036) antes da edição do setor na propriedade, também no mock (`mobile/services/property-sectors/property-sectors-service.mock.js`) e enviar `propertyId` aos responsáveis em `mobile/app/properties/[id]/edit.jsx` e na reativação (D7 e D11)
- [X] T060 [P] [US3] Exigir em "Cadastrar cargo" as mesmas permissões do formulário, em `mobile/app/job-titles/index.jsx`
- [X] T061 [P] [US3] Em `mobile/app/users/index.jsx`, `mobile/app/users/invitations.jsx` e `mobile/app/users/[id]/index.jsx`: ações com `can`, estado de erro quando as permissões não carregam e aviso de sem permissão no 403 de reenviar e cancelar convite
- [X] T062 [US3] Verificação manual do cenário 4 (permissão retirada com a tela aberta) e do cenário 3 com perfis reais, conforme o passo 5 do quickstart; registrar o resultado na descrição do PR #157. Feita em 2026-11-26 no app web contra o Compose local, com um interceptador do `fetch` só no navegador, porque o app web não envia `deviceIdentifier` no login

**Ponto de verificação**: `npm --prefix apps/mobile test` verde e as verificações de `apps/mobile/AGENTS.md` aprovadas

---

## Fase 6: História de usuário 4 - Falha do aviso de administrador único deixa de ser silenciosa (Prioridade: P3)

**Objetivo**: a falha da consulta do aviso mostra o estado de erro

**Teste independente**: simular a falha de `hasSingleAdmin` e abrir Vínculos com o `admin`

**Dependência**: o desenho da UX/UI pedido em T003

- [ ] T063 [P] [US4] Testes em `mobile/features/links/__tests__/link-screens.test.js`: falha da consulta mostra o estado de erro (cenário 1); com um só administrador, o aviso aparece como hoje (cenário 2)
- [ ] T064 [US4] Tratar a falha de `hasSingleAdmin` em `mobile/app/links/index.jsx` (linhas 75 a 85 e 127) com o estado de erro desenhado pela UX/UI (FR-021)

**Ponto de verificação**: as quatro histórias funcionam de forma independente

---

## Fase 7: Acabamento e assuntos transversais

- [X] T065 [P] Atualizar `apps/mobile/docs/api-contract.md` (linhas 251 a 258) e `apps/mobile/docs/product-status.md` (linha 60), que registram o escopo ignorado
- [X] T066 Passar a `IMPLEMENTADO` o `x-sura-status` das operações entregues nos contratos de Usuários e de Estrutura Organizacional (`docs/04-contratos/openapi/`), conferindo cada uma contra o código
- [X] T067 Rodar `python -m ruff check` e `python -m pytest` em `services/users-api` e `services/org-api`, `python -m pytest services/files-api` (FR-010, sem mudança) e as verificações de `apps/mobile/AGENTS.md`
- [X] T068 Validar o [quickstart.md](quickstart.md) de ponta a ponta (passos 2 a 5) e registrar o resultado na descrição do PR #157
- [X] T069 Atualizar a descrição do PR #157 com a evidência de cada cenário de aceite, os documentos alterados que citam o ADR-007 e os conflitos com os PRs abertos listados no plano

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências
- **Decisão DEC-016**: de mão única, decidida em 2026-11-25 e registrada no ADR-007 desta branch. Pelo ADR-032 (decisão 3), ela é confirmada na reunião de sexta, sem objeção; até lá o Suricato não a marca como liberando o código. As fases 1 e 2 não dependem dela
- **Base (Fase 2)**: depende da Preparação; BLOQUEIA todas as histórias. O cliente do `org-api` (T016) depende da operação do `users-api` (T010)
- **US1 (Fase 3)**: depende da Base
- **US2 (Fase 4)**: depende da Base. O registro dos escopos (T044 e T045) entra no mesmo deploy da avaliação da US1 (pesquisa, D10): não faça o merge com a US2 pronta e a US1 incompleta
- **US3 (Fase 5)**: depende só da Base no aplicativo; para testar contra a API real, depende da US1 e da US2
- **US4 (Fase 6)**: independe das demais; espera o desenho de T003
- **Acabamento (Fase 7)**: depende das histórias

### Dentro de cada história

- Os testes DEVEM ser escritos e FALHAR antes da implementação
- `users-api` antes do `org-api`, que consome o vínculo e os candidatos
- Domínio e repositório antes dos casos de uso; casos de uso antes das rotas

### Oportunidades de paralelismo

- Fase 2: T004, T006 e T009 (`users-api`) em paralelo com T011, T013 e T015 (`org-api`)
- US1: todos os testes (T018 a T023 e T031 a T035) em paralelo; T024 e T025 em sequência; T027, T028 e T029 em paralelo depois de T007
- US2: T041 a T048 em paralelo
- US3: os testes T051 a T055 em paralelo; as telas T058 a T061 em paralelo depois de T057
- US4 pode rodar em paralelo com qualquer fase depois que a UX/UI responder

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Testes do users-api, juntos:
Tarefa: "T018 Testes de contrato de listUsers e getUser em users-tests/contract/test_user_queries_contract.py"
Tarefa: "T020 Testes das rotas internas de vínculos em users-tests/contract/test_user_links_contract.py"
Tarefa: "T021 Testes do convite em users-tests/contract/test_invitation_contract.py"
Tarefa: "T023 Testes dos candidatos em users-tests/contract/test_property_manager_candidates_contract.py"

# Casos de uso do users-api, juntos, depois de T007:
Tarefa: "T027 Alcance nas rotas internas de vínculos em users/application/user_link_queries.py"
Tarefa: "T028 Alcance no convite em users/application/invitation_service.py"
Tarefa: "T029 propertyId nos candidatos em users/application/property_manager_candidate_queries.py"
```

---

## Estratégia de implementação

### MVP primeiro

1. Fases 1 e 2
2. Fase 3 (US1) e Fase 4 (US2) juntas, porque o escopo só pode ser concedido quando o catálogo o aceita e só deve ser aceito quando a avaliação estiver pronta (D10)
3. **PARAR E VALIDAR**: passos 2 a 4 do quickstart

### Entrega incremental, na mesma branch e no mesmo PR

1. Base → US1 e US2 → backend pronto
2. US3 → aplicativo
3. US4, quando a UX/UI responder
4. Acabamento → PR pronto para revisão (ADR-039, item 3)

## Observações

- Tarefas [P] = arquivos diferentes, sem dependências
- Faça commit a cada tarefa ou grupo lógico de tarefas, citando a SPEC-020 e os identificadores do acervo
- Uma dúvida que o plano não responde vai ao Tech Lead como proposta de ajuste do `plan.md`, na mesma branch
