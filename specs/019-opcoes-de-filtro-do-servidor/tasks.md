---

description: "Lista de tarefas da SPEC-019 — Opções de filtro e situação \"Todas\" vindas do servidor"
---

# Tarefas: Opções de filtro e situação "Todas" vindas do servidor

**Entrada**: documentos de desenho em `specs/019-opcoes-de-filtro-do-servidor/`

**Tarefa no Suricato**: SPEC-019. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/casos-de-teste-das-opcoes.md](contracts/casos-de-teste-das-opcoes.md) e [quickstart.md](quickstart.md). Contratos oficiais, já alterados nesta branch: [Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado. Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição). Os códigos entre parênteses (L1, F2, I5, T3a, M8…) são os casos de [contracts/casos-de-teste-das-opcoes.md](contracts/casos-de-teste-das-opcoes.md); "H2.5" é o cenário 5 da história 2 do spec.md.

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US5)
- Abreviações de caminho: `org/` = `services/org-api/src/org_api/`, `org-tests/` = `services/org-api/tests/`, `users/` = `services/users-api/src/users_api/`, `users-tests/` = `services/users-api/tests/`, `mobile/` = `apps/mobile/src/`

---

## Fase 1: Preparação

**Objetivo**: base da branch e massa de teste comum

- [ ] T001 Trazer a `dev` para a branch com `git merge` e conferir se `org/domain/status_filter.py` já existe nela (merge da SPEC-006 ou da SPEC-007); registrar o resultado na descrição do PR, porque decide a T019 ([research D1](research.md#d1-statusall-em-listproperties-e-o-statusfilter))
- [ ] T002 [P] Montar a massa comum dos casos (propriedades, setores, cargos e pessoas `ana`, `bruno`, `carla`, `davi` e `admin`) como apoio de teste em `org-tests/contract/structure_tree_support.py` e `users-tests/contract/structure_options_support.py`, conforme [contracts/casos-de-teste-das-opcoes.md](contracts/casos-de-teste-das-opcoes.md#massa)

---

## Fase 2: Base (pré-requisitos das histórias 2 a 5)

**Objetivo**: a estrutura ativa entre serviços, o corte da árvore no `users-api` e o formato do contrato no aplicativo. A história 1 não depende desta fase.

**⚠️ CRÍTICO**: as histórias 2 a 5 só começam depois desta fase

### Testes da base

- [ ] T003 [P] Testes de contrato de `getActiveStructureTree` em `org-tests/contract/test_active_structure_tree_contract.py`: só ativos, ordem por nome, `parentJobTitleId` nulo no topo (A1), parâmetro desconhecido com 400 (A2), sem token fora de `local`/`test` com 401 (A3) e token de outro serviço com 403 (A4); resposta conferida contra `ActiveStructureTree` do contrato oficial
- [ ] T004 [P] Teste de integração no PostgreSQL em `org-tests/integration/test_PostgresActiveStructureTree.py`: propriedade, setor e cargo inativos fora; setores do tipo (ADR-017); cargos da lista do setor; superior inativo como `null` (data-model.md, `ActiveStructureJobTitle.parentJobTitleId`)
- [ ] T005 [P] Testes unitários do corte em `users-tests/unit/test_structure_options.py`, pela tabela do [research D6](research.md#d6-onde-e-como-o-escopo-e-as-travas-cortam-a-árvore) e pelas regras 1 a 6 de [data-model.md, seção 4](data-model.md#4-opções-users-api-domínio): sem escopo, `property`, só `sector`, `property` e `sector` somados, concessão sem escopo prevalecendo, propriedade do vínculo inativa, `fixed` (`FixedOptionFields.propertyId` e `FixedOptionFields.sectorId`), ramo vazio mantido (D7), hierarquia por descendência sem incluir o próprio cargo e ciclo sem laço (seção 5)
- [ ] T006 [P] Testes unitários do cliente em `users-tests/unit/test_org_api_active_structure.py`: token de serviço com destino `estrutura-organizacional`, correlação repassada, timeout, 1 retentativa, circuito aberto, 401/403/5xx/erro de rede viram `StructureUnavailableError`, log JSON sem o token ([research D9](research.md#d9-indisponibilidade-de-estrutura-organizacional-e-cache))
- [ ] T007 [P] Teste Jest do adaptador em `mobile/services/__tests__/structure-options.test.js`: `fixed` → `scope` só com os campos não nulos, `currentLink` → `current` (inclusive `null`), árvore → listas planas sem repetição e em ordem alfabética ([data-model.md, seção 7](data-model.md#7-formato-no-aplicativo))

### Implementação da base

- [ ] T008 Consulta da estrutura ativa em `org/application/active_structure_tree_queries.py`, com uma consulta por lista nos repositórios existentes de propriedade, tipo e setor, setor e cargo e cargo ([data-model.md, seção 2](data-model.md#2-estrutura-ativa-org-api--users-api)); `ActiveStructureJobTitle.parentJobTitleId` conforme data-model.md, seção 2 (superior ausente ou inativo vira `null`)
- [ ] T009 Rota `GET /api/v1/structure-tree` (`getActiveStructureTree`) em `org/api/routes/structure_tree.py`, registrada em `org/main.py`, com `require_internal_consumer("getActiveStructureTree")`, recusa de qualquer parâmetro com 400 (ADR-011) e `INTERNAL_OPERATION_CONSUMERS` acrescido de `getActiveStructureTree: {"usuarios"}` em `org/api/internal_auth.py`; atualizar a conferência de `INTERNAL_OPERATION_CONSUMERS` em `org-tests/contract/test_structure_lookup_contract.py` (depende de T008)
- [ ] T010 Corte da árvore e hierarquia em `users/domain/structure_options.py` (`build_structure_options`), conforme [data-model.md, seções 4 e 5](data-model.md#4-opções-users-api-domínio), inclusive `FixedOptionFields.propertyId` e `FixedOptionFields.sectorId` (regra 4 da seção 4)
- [ ] T011 Porta `users/application/ports/active_structure.py` e cliente `users/infrastructure/clients/org_api_active_structure.py` (`GET structure-tree` no `ORG_API_BASE_URL`, com os ajustes `ORG_API_*` e o circuit breaker que já existem); constante do destino `estrutura-organizacional` em `users/infrastructure/clients/service_token.py`, a mesma que a SPEC-013 usar (T084 dela), e ligação em `users/api/dependencies.py` (depende de T010)
- [ ] T012 Teste de integração `users-api` → `org-api` em `users-tests/integration/test_org_api_active_structure.py`, com o `org-api` de teste servindo a massa da T002 e o token dispensado em `test` (depende de T009 e T011)
- [ ] T013 [P] Adaptador `mobile/services/users/structure-options.js` (D10)
- [ ] T014 Mock no formato do contrato em `mobile/services/users/users-service.mock.js`: a estrutura simulada ganha cargo superior e itens inativos; as três funções de opções montam `StructureOptions`/`TransferOptions` com o corte por escopo e pela hierarquia e passam pelo adaptador da T013; testes em `mobile/services/__tests__/users-service.test.js` (ADR-021, FR-013) (depende de T013)

**Ponto de verificação**: estrutura ativa servida pelo `org-api`, corte testado no `users-api` e mock do aplicativo no formato do contrato

---

## Fase 3: História de usuário 1 - Lista com "Todas" vinda do servidor (Prioridade: P1) 🎯 MVP

**Objetivo**: `listProperties` aceita `status=all`, e o aplicativo abre a lista de Propriedades em "Todas"

**Teste independente**: com propriedades ativas e inativas, pedir a lista com `status=all`, `active`, `inactive` e sem `status` e conferir itens, total de itens e total de páginas (quickstart, seção 2)

### Testes da história de usuário 1

- [ ] T015 [P] [US1] Testes de contrato em `org-tests/contract/test_properties_status_filter_contract.py`: `status=all` com todos os itens e `totalItems`/`totalPages` reais (H1.1, L1, SC-001); `active` e `inactive` só com a situação pedida (H1.3, L3, L4); sem `status`, inativas fora (H1.4, L5); `implementation`, valor desconhecido e `status` repetido com 400 `VALIDATION_ERROR` sem ecoar o valor (H1.5, L6); sem `structures.properties.read`, 403 (H1.7, L7)
- [ ] T016 [P] [US1] Teste de integração no PostgreSQL em `org-tests/integration/test_PostgresPropertyStatusFilter.py`: `status=all` em mais de uma página, com total e ordem por nome mantidos (caso de borda, L2) e combinado com o escopo `property` (L8)
- [ ] T017 [P] [US1] Teste unitário da tradução no repositório de memória em `org-tests/unit/test_property_status_filter.py` ([data-model.md, seção 1](data-model.md#1-statusfilter-org-api-domínio))
- [ ] T018 [P] [US1] Testes Jest em `mobile/features/properties/__tests__/property-list-filters.test.js` e `mobile/services/__tests__/properties-service.mock.test.js`: a lista abre em "Todas" e envia `status=all` (H1.1 no aplicativo, FR-012, M1); "Ativas" e "Inativas" enviam `active` e `inactive` (H1.3, M2); "Todas" não conta como filtro aplicado; o mock aceita os três valores e recusa os demais

### Implementação da história de usuário 1

- [ ] T019 [US1] `StatusFilter` em `org/domain/status_filter.py`: se a T001 achou o arquivo, só importar; senão criar só o enum, com o nome `StatusFilter`, os membros `ALL`, `ACTIVE` e `INACTIVE` e os valores `all`, `active` e `inactive`, iguais aos da SPEC-006 e da SPEC-007, sem as funções de setor e de cargo (C1; [data-model.md, seção 1](data-model.md#1-statusfilter-org-api-domínio))
- [ ] T020 [US1] `PropertyListQuery.status: StatusFilter | None` em `org/api/schemas/property.py`; auxiliar que recusa parâmetro de consulta repetido em `org/api/schemas/listing.py`, chamado em `listProperties` em `org/api/routes/properties.py` ([research D2](research.md#d2-parâmetro-status-repetido)) (depende de T019)
- [ ] T021 [US1] `status: StatusFilter | None` em `org/application/property_service.py` e na consulta da porta `org/application/ports/property_repository.py`; tradução de `PropertyQuery.status` conforme a tabela de data-model.md, seção 1, em `org/infrastructure/repositories/postgres_property_repository.py` e `org/infrastructure/repositories/in_memory_property_repository.py`, com a mesma condição na contagem (depende de T020)
- [ ] T022 [US1] "Todas" (padrão, `all`), "Ativas" (`active`) e "Inativas" (`inactive`) em `mobile/features/properties/property-list-filters.js`, com o comentário do arquivo atualizado (ADR-048); `status=all` aceito em `mobile/services/properties/properties-service.mock.js` ([research D3](research.md#d3-todas-no-aplicativo-na-lista-de-propriedades))
- [ ] T023 [US1] Conferir a lista de Propriedades com o frame PROP 19.01 pelo MCP do Figma (item 8 de Spec-Driven Development do `AGENTS.md`): abrir o frame antes de mexer na tela e comparar a tela pronta; registrar o resultado na descrição do PR

**Ponto de verificação**: a história 1 funciona sozinha, sem as opções de Usuários

---

## Fase 4: História de usuário 2 - Opções do convite com campos travados pelo escopo (Prioridade: P1)

**Objetivo**: `getInvitationOptions` devolve as opções do alcance de quem convida, com `fixed`, e o convite as usa

**Teste independente**: com escopo `property` e com escopo `sector`, abrir "Convidar colaborador" e conferir opções e campos travados (quickstart, seção 3)

### Testes da história de usuário 2

- [ ] T024 [P] [US2] Testes de contrato em `users-tests/contract/test_invitation_options_contract.py`: escopo `property` com a propriedade em `fixed` e setores e cargos do alcance (H2.1, I1); escopo `sector` com propriedade e setor em `fixed` (H2.2, I2); sem escopo, nada fixo e todas as propriedades ativas (H2.3, I3); só cargos inferiores pelo ADR-030 (H2.4, I1, I2); sem `users.invitations.create`, 403 (H2.6, I4); escopo sem vínculo oficial, 403; parâmetro desconhecido, 400; setor sem cargo no alcance com lista vazia (caso de borda, I5); Estrutura fora do ar, 503 sem opções parciais (I6); resposta conferida contra `StructureOptions`
- [ ] T025 [P] [US2] Testes unitários do caso de uso do convite em `users-tests/unit/test_invitation_options_queries.py`: permissão `users.invitations.create`, `restrict_job_titles` verdadeiro e o vínculo de quem convida lido do repositório próprio
- [ ] T026 [P] [US2] Testes Jest em `mobile/features/users/__tests__/invitation-options-screen.test.js`: propriedade travada com `fixed.propertyId` e opções do alcance (H2.1, M5); propriedade e setor travados com escopo `sector` (H2.2); nada travado sem escopo (H2.3); cargos da lista recebida (H2.4); trocar propriedade ou setor limpa setor e cargo (H2.5, M6); 403 ao abrir mostra o sem permissão (H2.6); 403 no envio mostra o pop-up do USR 15.22 (H2.7, M7); 503 deixa propriedade, setor e cargo "Indisponível", desabilita o envio e mostra "Opções indisponíveis" com "Tentar novamente", mantendo e-mail e data (FR-014, DEC-070 q3, M8); carregando (USR 19.05); sem conexão (USR 19.07, M11); campo sem opção desabilitado com "Nenhuma opção disponível" (DEC-070 q2, M10); campo inativado entre a abertura e o envio destacado pelo `VALIDATION_ERROR` (caso de borda)

### Implementação da história de usuário 2

- [ ] T027 [US2] Caso de uso `invitation_options` em `users/application/structure_options_queries.py`: `resolve_reach(principal, INVITATIONS_CREATE, links)`, vínculo de quem convida, estrutura ativa pela porta da T011 e corte da T010 com `restrict_job_titles` verdadeiro (data-model.md, seções 3 e 4)
- [ ] T028 [US2] Rota `GET /users/invitation-options` (`getInvitationOptions`) em `users/api/routes.py`, registrada antes de `GET /users/{id}`, com recusa de qualquer parâmetro (400), 503 `SERVICE_UNAVAILABLE` na `StructureUnavailableError` e o envelope `StructureOptionsEnvelope` (depende de T027)
- [ ] T029 [US2] `getInvitationOptions` com uma só chamada a `/users/invitation-options` e o adaptador da T013 em `mobile/services/users/users-service.api.js`; comentários de `mobile/services/users/users-service.js` sem o "Fora do contrato"
- [ ] T030 [US2] Estados do convite em `mobile/app/users/invite.jsx`, `mobile/features/users/invitation-form-model.js` e `mobile/features/users/components/InvitationForm/index.jsx`: carregando (USR 19.05), indisponível (USR 19.06), sem conexão (USR 19.07), campo sem opção (DEC-070 q2) e travas pelo `scope` que já existem. Se a SPEC-015 tiver merge antes, aplicar nas telas dela ([research D11](research.md#d11-ordem-e-dependências-da-implementação))
- [ ] T031 [US2] Conferir o convite com os frames USR 19.05, 19.06, 19.07, USR 15.19 e USR 15.22 pelo MCP do Figma e registrar o resultado, tela por tela, na descrição do PR. **Espera o frame** do campo sem opção no alcance (DEC-070 q2, a desenhar pela UX/UI); até lá, a verificação desse estado é manual e descrita no PR

**Ponto de verificação**: o convite trava os campos pelo escopo no modo real

---

## Fase 5: História de usuário 3 - Opções do filtro da lista de usuários (Prioridade: P2)

**Objetivo**: `getUserFilterOptions` devolve as opções numa chamada, e o painel "Filtrar usuários" as usa

**Teste independente**: abrir o painel de filtros e ver uma única chamada de opções, com as opções do alcance (quickstart, seção 4)

### Testes da história de usuário 3

- [ ] T032 [P] [US3] Testes de contrato em `users-tests/contract/test_user_filter_options_contract.py`: sem escopo, todas as ativas, setores e cargos ativos (H3.1, F1); escopo `property` e `sector` só com o alcance (H3.2, F2, F3); sem `users.users.read`, 403 (H3.3, F4); escopo sem vínculo, 403 (F5); Estrutura fora do ar, 503 (H3.4, F6); parâmetro desconhecido, 400 (H3.5, F7); resposta conferida contra `StructureOptions`
- [ ] T033 [P] [US3] Testes unitários do caso de uso do filtro em `users-tests/unit/test_user_filter_options_queries.py`: permissão `users.users.read` e `restrict_job_titles` falso (todos os cargos do setor no alcance)
- [ ] T034 [P] [US3] Testes Jest em `mobile/features/users/__tests__/user-filter-options.test.js`: uma só chamada a `/users/filter-options` e nenhuma às listagens de Estrutura (H3.1, M3); carregando (USR 19.01); opções do alcance (H3.2, USR 19.02); 403 sem filtros de propriedade, setor e cargo (H3.3); 503 com erro e "Tentar novamente", sem opções parciais, e situação e data funcionando (H3.4, USR 19.03, M4); sem conexão (USR 19.04, M11)

### Implementação da história de usuário 3

- [ ] T035 [US3] Caso de uso `filter_options` em `users/application/structure_options_queries.py`, com `USERS_READ` e `restrict_job_titles` falso (depende de T027 por compartilhar o arquivo)
- [ ] T036 [US3] Rota `GET /users/filter-options` (`getUserFilterOptions`) em `users/api/routes.py`, antes de `GET /users/{id}`, com as mesmas recusas da T028 (depende de T035)
- [ ] T037 [US3] `getUserFilterOptions(context)` com uma só chamada e as listas planas do adaptador em `mobile/services/users/users-service.api.js` e `mobile/services/users/users-service.js`; estados de carregando, erro com "Tentar novamente" e sem conexão em `mobile/app/users/index.jsx` e `mobile/features/users/components/UserFilterPanel/index.jsx`, sem outra mudança visual
- [ ] T038 [US3] Conferir o painel "Filtrar usuários" com os frames USR 19.01 a 19.04 pelo MCP do Figma e registrar o resultado na descrição do PR

**Ponto de verificação**: o filtro abre com uma chamada e só com opções do alcance

---

## Fase 6: História de usuário 4 - Opções da transferência (Prioridade: P2)

**Objetivo**: `getUserTransferOptions` devolve a origem e os destinos do alcance, e a transferência as usa

**Teste independente**: com escopo `property` e `sector`, abrir "Transferir usuário" e ver só destinos do alcance e cargos inferiores (quickstart, seção 5)

**⚠️ As tarefas de aplicativo desta fase (T041 e T044) esperam o merge da SPEC-013 (#150) na `dev` e o `git merge` da `dev` nesta branch**: a SPEC-013 altera `transfer.jsx`, `user-transfer.js` e `users-service.*` ([research D11](research.md#d11-ordem-e-dependências-da-implementação))

### Testes da história de usuário 4

- [ ] T039 [P] [US4] Testes de contrato em `users-tests/contract/test_user_transfer_options_contract.py`: escopo `property`, só a propriedade dele, setores ativos e cargos inferiores, com `fixed.propertyId` (H4.1, T1); escopo `sector`, propriedade e setor em `fixed` (H4.2, T2); sem escopo, qualquer cargo ativo do setor (H4.3, T3); `currentLink` com os nomes e `null` sem vínculo (H4.4, T1, T10); sem `users.users.transfer`, 403 (H4.5, T4); Estrutura fora do ar, 503 (H4.6, T11); recusas de origem fora do alcance, trava do cargo, trava do `admin`, inativo, convite pendente e id inexistente com e sem escopo (T3a, T5 a T9); a resposta não traz perfis, e a transferência nunca oferece atribuir nem remover o `admin` (FR-007); resposta conferida contra `TransferOptions`
- [ ] T040 [P] [US4] Testes unitários da ordem das recusas em `users-tests/unit/test_user_transfer_options_queries.py`, conforme [data-model.md, seção 6](data-model.md#6-recusas-da-transferência-antes-das-opções), e de `TransferOptions.currentLink` (data-model.md, seção 4)
- [ ] T041 [P] [US4] Testes Jest em `mobile/features/users/__tests__/user-transfer-options.test.js`: "Hoje: <cargo> · <setor> · <propriedade>" só leitura e destino vazio (H4.4, USR 19.08, M9); propriedade travada com escopo `property` e só cargos recebidos (H4.1, USR 19.11); propriedade e setor travados com escopo `sector` (H4.2); qualquer cargo sem escopo (H4.3); 403 com o USR 19.18 (H4.5); "Carregando os destinos…" com campos desabilitados (H4.6, USR 19.09); 503 com "Opções indisponíveis", campos bloqueados e "Transferir" desabilitado (H4.6, USR 19.17, M8); sem conexão (USR 19.19, M11); campo sem opção (DEC-070 q2, M10); campo inativado entre a abertura e o envio com a mensagem do USR 19.14 (caso de borda) (espera a SPEC-013)

### Implementação da história de usuário 4

- [ ] T042 [US4] Caso de uso `transfer_options` em `users/application/structure_options_queries.py`: recusas na ordem de [data-model.md, seção 6](data-model.md#6-recusas-da-transferência-antes-das-opções) (reaproveitando as travas de `users/application/user_transfer_service.py` sem duplicá-las), `TransferOptions.currentLink` conforme data-model.md, seção 4 (nomes da estrutura ativa, ou da consulta de nomes de `getUser` quando algum registro do vínculo foi inativado; `null` sem vínculo) e corte com `restrict_job_titles` verdadeiro ([research D8](research.md#d8-recusas-de-getusertransferoptions-antes-das-opções)) (depende de T035)
- [ ] T043 [US4] Rota `GET /users/{id}/transfer-options` (`getUserTransferOptions`) em `users/api/routes.py`, com 404, 409 e 503 do contrato; `transfer-options` acrescentado à regra de cliente de `infra/compose/gateway/nginx.conf` (depende de T042)
- [ ] T044 [US4] `getTransferOptions(userId, context)` com uma só chamada em `mobile/services/users/users-service.api.js` e `mobile/services/users/users-service.js`; em `mobile/features/users/user-transfer.js` e `mobile/app/users/[id]/transfer.jsx`, destino inicial vazio, origem "Hoje" só leitura e os estados USR 19.09, 19.17, 19.18 e 19.19, sem mexer no bloco de perfis nem no de responsáveis da SPEC-013 (espera a SPEC-013)
- [ ] T045 [US4] Conferir a transferência com os frames USR 19.08 a 19.19 pelo MCP do Figma e registrar o resultado, tela por tela, na descrição do PR. **Esperam o frame** a transferência com escopo `sector` e o campo sem opção no alcance (DEC-070 q2, a desenhar pela UX/UI); até lá, a verificação desses dois estados é manual e descrita no PR

**Ponto de verificação**: a transferência oferece só destinos do alcance, com a origem só para leitura

---

## Fase 7: História de usuário 5 - Aplicativo sem paginação completa no cliente (Prioridade: P3)

**Objetivo**: nenhuma das três telas percorre listagens; o modo simulado segue o contrato

**Teste independente**: no modo real e no simulado, abrir filtro, convite e transferência e ver uma chamada de opções por tela (quickstart, seção 6)

### Testes da história de usuário 5

- [ ] T046 [P] [US5] Teste Jest em `mobile/services/__tests__/users-service.api.test.js`: no modo real, cada uma das três funções faz uma única requisição à operação dela e nenhuma a `/properties`, `/sectors`, `/job-titles` ou `/property-types` (H5.1, SC-002)
- [ ] T047 [P] [US5] Teste Jest em `mobile/services/__tests__/users-service.test.js`: no modo simulado, as respostas das três funções têm os campos obrigatórios de `StructureOptions` e `TransferOptions` do contrato antes do adaptador, e nenhuma chamada de rede sai (H5.2, M12, junto de `no-network-in-mock-mode.test.js`)
- [ ] T048 [US5] Verificação de H5.3 em `mobile/services/__tests__/users-service.api.test.js`: `users-service.api.js` não importa mais `listProperties`, `listSectors`, `listJobTitles`, `getPropertyTypeSectors` nem `getSectorJobTitles` para montar opções; enquanto a operação não estiver no serviço, a tela é entregue no modo simulado (ADR-021). Descrever no PR em qual modo cada tela foi homologada

### Implementação da história de usuário 5

- [ ] T049 [US5] Retirar `listAll` e as importações de listagens que só serviam às opções em `mobile/services/users/users-service.api.js`, deixando as demais funções como estão (depende de T029, T037 e T044)

**Ponto de verificação**: nenhuma tela do escopo monta opções no cliente

---

## Fase 8: Acabamento e assuntos transversais

**Objetivo**: contrato, acervo, gateway e medição

- [ ] T050 [P] `x-sura-status` em `docs/04-contratos/openapi/usuarios.openapi.yaml` e `docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml`: `getUserFilterOptions`, `getInvitationOptions`, `getUserTransferOptions` e `getActiveStructureTree` a `IMPLEMENTADO`; `listProperties` a `IMPLEMENTADO` só se nenhuma outra spec tiver ajuste pendente nela; o texto de `inviteUser` que manda o cliente usar `listJobTitles` com `descendantOf` passa a citar `getInvitationOptions`. Sem mexer no cabeçalho (C11), salvo se este for o último PR a receber merge: aí usar o texto do [plan.md](plan.md#contratos-e-decisões-do-acervo)
- [ ] T051 [P] FEAT-USER-008, FEAT-USER-012 e FEAT-USER-005 citam as operações pelo `operationId` em `docs/03-modulos/usuarios/features/` (FR-015); a seção 9 da Especificação de UX/UI de Usuários passa a limitar setor e cargo ao escopo, as pendências das seções 5.1 e 12.2 sobre a operação de opções saem, e o texto da seção 12.2 que propõe o destino preenchido com o vínculo atual passa a seguir o USR 19.08 (destino vazio, cenário 4 da história 4), em `docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md` (FR-008). Listar no PR os documentos que citam esses arquivos (AGENTS.md, Documentos, item 6)
- [ ] T052 Verificação manual do gateway (quickstart, seção 8): `/api/v1/structure-tree` responde 404 (A5) e as três rotas novas chegam ao `users-api`; resultado no PR
- [ ] T053 Medição do SC-005 (quickstart, seção 7): p95 das três operações no ambiente local, registrado no PR; acima de 2 s, propor o cache do research D9 ao Tech Lead
- [ ] T054 Rodar as verificações do [quickstart.md](quickstart.md#1-verificações-automáticas) (ruff, pytest dos dois serviços e do `sura-common`, lint e Jest do aplicativo, lint do Redocly) e montar na descrição do PR a tabela cenário de aceite → teste, com os resultados das verificações manuais e das conferências com o Figma

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências
- **Base (Fase 2)**: depende da Preparação; bloqueia as histórias 2 a 5
- **História 1 (Fase 3)**: depende só da Preparação (T001 decide a T019); pode correr junto da Base
- **Histórias 2 a 4 (Fases 4 a 6)**: dependem da Base; no `users-api`, compartilham `structure_options_queries.py` e `routes.py` (T027 → T035 → T042)
- **História 5 (Fase 7)**: depende do aplicativo das histórias 2 a 4
- **Acabamento (Fase 8)**: depende das histórias entregues

### Dependências externas

- **SPEC-013 (#150)**: T041 e T044 esperam o merge dela na `dev`
- **SPEC-006 (#142) e SPEC-007 (#141)**: T019 importa o `StatusFilter` delas, se já tiverem merge
- **SPEC-015 (#196)**: se entrar antes, T030 e T037 se aplicam às telas dela
- **UX/UI**: frames do campo sem opção e da transferência com escopo `sector` (DEC-070 q2) para T031 e T045

### Dentro de cada história

- Os testes são escritos antes e falham antes da implementação
- Domínio antes do caso de uso; caso de uso antes da rota; serviço antes da tela
- Conferência com o Figma antes de pedir a revisão do PR

### Oportunidades de paralelismo

- T003 a T007 (testes da Base) em paralelo; T008/T009 (`org-api`) em paralelo com T010/T011 (`users-api`) e com T013 (aplicativo)
- A história 1 inteira em paralelo com a Base
- Os testes [P] de cada história em paralelo

---

## Exemplo de paralelismo: Base

```bash
Tarefa: "T003 Testes de contrato de getActiveStructureTree em org-tests/contract/test_active_structure_tree_contract.py"
Tarefa: "T005 Testes unitários do corte em users-tests/unit/test_structure_options.py"
Tarefa: "T007 Teste Jest do adaptador em mobile/services/__tests__/structure-options.test.js"
```

## Exemplo de paralelismo: história de usuário 2

```bash
Tarefa: "T024 Testes de contrato em users-tests/contract/test_invitation_options_contract.py"
Tarefa: "T025 Testes unitários em users-tests/unit/test_invitation_options_queries.py"
Tarefa: "T026 Testes Jest em mobile/features/users/__tests__/invitation-options-screen.test.js"
```

---

## Estratégia de implementação

### MVP primeiro (história 1)

1. Fase 1 e Fase 3: "Todas" na lista de Propriedades, sem depender da Base
2. **Parar e validar** com a seção 2 do quickstart

### Entrega incremental

1. Base → estrutura ativa e corte prontos
2. História 2 (convite com travas: a única que corrige comportamento errado hoje) → validar
3. História 3 (filtro) → validar
4. História 4 (transferência), depois do merge da SPEC-013 → validar
5. História 5 e Acabamento

## Observações

- Tarefas [P] = arquivos diferentes, sem dependências
- Cada etapa termina com o commit do gancho `sura.commit`, sem push
- Não marcar critérios de aceite no spec.md: a comprovação vai na descrição do PR
