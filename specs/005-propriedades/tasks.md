# Tarefas: Propriedades — detalhe, edição, inativação, CEP e situação

**Entrada**: documentos de desenho em `specs/005-propriedades/`

**Tarefa no Suricato**: SPEC-005 — Propriedades — detalhe, edição, inativação, CEP e situação. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md) e [quickstart.md](quickstart.md)

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada como "cenário N" na tarefa. Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente. "Dn" é a decisão de mesmo número da [pesquisa](research.md).

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US5)

## Convenções de caminho

- **Serviço**: `services/org-api/src/org_api/` e `services/org-api/tests/`
- **Aplicativo**: `apps/mobile/src/`
- **Contrato**: `docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml`, já alterado no commit do plano

---

## Fase 1: Preparação

**Objetivo**: partir de uma base verde e conhecida

- [X] T001 Conferir que a branch `docs/SPEC-005-propriedades` está em dia com a `dev` e registrar a linha de base rodando, na raiz, `python -m ruff check services/org-api/src services/org-api/tests` e `python -m pytest services/org-api` e, em `apps/mobile/`, `npm test` e `npm run lint`; anotar na descrição do PR qualquer falha que já exista antes da mudança

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: dados de exemplo do aplicativo coerentes com o contrato, porque todas as histórias são testadas no modo de mock (ADR-021)

**⚠️ CRÍTICO**: nenhuma história do aplicativo começa antes de esta fase terminar

- [X] T002 Trocar `implementation` por `active` e `midwest` por `center_west` nos dados de exemplo de apps/mobile/src/services/mocks/fixtures/properties-fixtures.js, conforme data-model.md, Propriedade.status e Propriedade.region, e ajustar os testes que dependiam desses valores em apps/mobile/src/services/__tests__/properties-service.mock.test.js

**Ponto de verificação**: `npm test` verde com os dados novos; as histórias já podem começar em paralelo

---

## Fase 3: História de usuário 1 - Propriedade com só duas situações: Ativa e Inativa (Prioridade: P1) 🎯 MVP

**Objetivo**: a propriedade nasce Ativa, a situação só muda por inativar e reativar, e "Em implantação" deixa de existir no servidor, nos dados e nas telas (ADR-037; D1, D2 e D5)

**Teste independente**: cadastrar uma propriedade e conferir que fica Ativa; enviar `status` no cadastro e na edição e conferir a recusa; rodar a migração num banco com uma propriedade Em implantação

### Testes da história de usuário 1 ⚠️

> Escreva estes testes primeiro e confirme que falham antes da implementação

- [X] T003 [P] [US1] Teste de contrato em services/org-api/tests/contract/test_properties_status_contract.py: `createProperty` sem `status` cria `active` (cenário 1); `createProperty` e `updateProperty` com `status` respondem 400 `VALIDATION_ERROR` e nada é gravado (cenário 2); nenhuma resposta de `listProperties`, `getProperty`, `createProperty` e `updateProperty` traz `implementation` (cenário 5)
- [X] T004 [P] [US1] Atualizar services/org-api/tests/contract/test_property_form_contract.py para esperar `data` com as chaves `types`, `states` e `regions`, sem `statuses` (cenário 5)
- [X] T005 [P] [US1] Testes unitários do schema e do domínio em services/org-api/tests/unit/test_PropertySchemas.py e services/org-api/tests/unit/test_PropertyDomain.py: `PropertyInput` e `PropertyUpdateInput` recusam `status` como campo desconhecido, `PropertyInput.to_domain()` grava `active`, e `PropertyStatus` só tem `active` e `inactive` (data-model.md, Propriedade.status; cenários 1, 2 e 5)
- [X] T006 [P] [US1] Testes unitários das regras que citavam "Em implantação" (cenário 6): edição de propriedade ativa sem responsável recusada e edição que preserva a situação em services/org-api/tests/unit/test_PropertyServiceUpdate.py; reativação de propriedade ativa recusada com `PROPERTY_NOT_INACTIVE` em services/org-api/tests/unit/test_PropertyServiceActivate.py; `propertiesCount` do setor conta só propriedades ativas em services/org-api/tests/unit/test_SectorService.py
- [X] T007 [P] [US1] Teste da migração em services/org-api/tests/unit/test_AlembicMigrations.py, no padrão dos testes de migração do arquivo: propriedade `implementation` passa a `active` com `version` maior, `active` e `inactive` não mudam, e a segunda execução não muda nada (cenário 3; data-model.md, Migração de dados)
- [X] T008 [P] [US1] Teste de integração da migração em services/org-api/tests/integration/test_PostgresPropertyStatusMigration.py, no padrão de test_PostgresPropertyVersion.py: um evento de auditoria `PropertyUpdated` por propriedade migrada, com `userId` nulo e `metadata.origin` `ADR-037`, e nenhum evento na segunda execução (cenário 3)
- [X] T009 [P] [US1] Testes do aplicativo: apps/mobile/src/services/__tests__/property-status.test.js só com `active` e `inactive` (cenário 5); apps/mobile/src/services/__tests__/properties-service.mock.test.js com o mock cadastrando `active` e recusando `status` com `VALIDATION_ERROR` (cenários 1 e 2); apps/mobile/src/features/properties/__tests__/property-create-screen.test.js com o cadastro sem campo de situação, sem `status` no envio e com o texto de que a propriedade entra como Ativa (cenários 1 e 4)
- [X] T010 [P] [US1] Teste da tela de edição em apps/mobile/src/features/properties/__tests__/property-edit-screen.test.js (arquivo novo): em Dados gerais, a situação aparece só para leitura, "Ativa" ou "Inativa", com "A situação muda apenas por Inativar ou Reativar.", e o envio não leva `status` (cenário 4)

### Implementação da história de usuário 1

- [X] T011 [US1] Tirar `IMPLEMENTATION` de `PropertyStatus` e atualizar as docstrings que citam "implementation" em services/org-api/src/org_api/domain/property.py (D1; data-model.md, Propriedade.status)
- [X] T012 [US1] Tirar `status` de `PropertyUpdateInput` e `PropertyInput`, com o validador `_recusar_cadastro_inativo`, e fazer `PropertyInput.to_domain()` gravar `PropertyStatus.ACTIVE` em services/org-api/src/org_api/api/schemas/property.py; o `extra="forbid"` já recusa o campo (D1, ADR-011)
- [X] T013 [US1] Em services/org-api/src/org_api/application/property_service.py, a edição preserva a situação atual, sai `_ensure_status_change_allowed`, e as docstrings de `activate` e `inactivate` deixam de citar `implementation` (D1, depende de T011 e T012)
- [X] T014 [P] [US1] Tirar `statuses` de `PropertyFormOptions` em services/org-api/src/org_api/domain/property_form_options.py e de services/org-api/src/org_api/api/property_form_presenters.py, mantendo `regions` (D1; data-model.md, Opções do formulário.statuses e Opções do formulário.regions)
- [X] T015 [US1] Criar a migração services/org-api/alembic/versions/20261202_org052a_property_status_active_only.py, encadeada depois da última revisão: `UPDATE … RETURNING id` de `implementation` para `active` com `version + 1` e `updated_at`, um evento `PropertyUpdated` por propriedade pela trilha de auditoria estruturada, com `metadata` `{"origin": "ADR-037", "changes": {"status": {"from": "implementation", "to": "active"}}}`, e `downgrade` sem efeito, com o motivo em comentário (D2; data-model.md, Propriedade.status, Propriedade.version e Migração de dados)
- [X] T016 [US1] Tirar `IMPLEMENTATION` de apps/mobile/src/services/properties/property-status.js e as opções de situação (`CREATE_STATUS_VALUES`, `filterStatusOptionsForCreate`, `filterStatusOptionsForEditing`, `isStatusEditable`) de apps/mobile/src/features/properties/property-form-model.js; o modelo deixa de enviar `status` (D5)
- [X] T017 [US1] Fazer o mock cadastrar sempre `active` e recusar `status` com `VALIDATION_ERROR` em apps/mobile/src/services/properties/properties-service.mock.js, e retirar `statuses` das opções do formulário do mock (D5)
- [X] T018 [US1] Mostrar a situação conforme os frames em apps/mobile/src/features/properties/components/PropertyDataStep/index.jsx: no cadastro, o texto de que a propriedade entra como Ativa (PROP 02.1); na edição, a situação só para leitura com "A situação muda apenas por Inativar ou Reativar." (PROP 04.1) (D5, depende de T016)
- [X] T019 [US1] Deixar de usar `options.statuses` em apps/mobile/src/app/properties/new.jsx e apps/mobile/src/app/properties/[id]/edit.jsx e tirar a menção a "Em implantação" dos comentários de apps/mobile/src/features/properties/property-list-filters.js e apps/mobile/src/features/properties/property-presentation.js (D5, depende de T016)
- [x] T072 [US1] Conferir as telas da história de usuário 1 com os frames do spec.md (PROP 02.1, PROP 04.1) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 1 funciona sozinha; T003 a T010 verdes

---

## Fase 4: História de usuário 2 - Preencher o endereço pelo CEP, no cadastro e na edição (Prioridade: P1)

**Objetivo**: a consulta de CEP passa a ser feita pelo Serviço de Estrutura Organizacional, e o endereço gravado antes dos campos separados é tratado pela regra de ida e volta (D4, D6 e D7)

**Teste independente**: consultar um CEP existente, um inexistente e um incompleto com o ViaCEP simulado; abrir a edição de uma propriedade com endereço fora do formato

### Testes da história de usuário 2 ⚠️

- [X] T020 [P] [US2] Teste de contrato de `lookupPropertyAddressByPostalCode` em services/org-api/tests/contract/test_property_address_lookup_contract.py, com dublê do transporte HTTP do ViaCEP, no padrão de services/users-api/tests/contract/test_address_lookup_contract.py: 200 com `postalCode`, `street`, `district`, `city` e `stateCode`, com e sem máscara no CEP (cenário 1); 404 `ADDRESS_NOT_FOUND` com CEP não encontrado, tempo limite e circuito aberto (cenário 3); 400 `VALIDATION_ERROR` com CEP fora do formato, sem chamar o ViaCEP (cenário 4); 200 com só `structures.properties.create`, 200 com só `structures.properties.update` e 403 sem nenhuma (cenário 6); a rota fixa não é tratada como `/properties/{id}` (data-model.md, PropertyAddressLookup.postalCode, PropertyAddressLookup.street, PropertyAddressLookup.district, PropertyAddressLookup.city e PropertyAddressLookup.stateCode)
- [X] T021 [P] [US2] Testes unitários do cliente do ViaCEP em services/org-api/tests/unit/test_ViaCepAddressProvider.py, no padrão de services/users-api/tests/unit/test_ViaCepAddressProvider.py: resposta encontrada, `erro: true`, tempo limite com 1 nova tentativa, abertura do circuito e log de falha sem o CEP (cenário 3)
- [X] T022 [P] [US2] Testes unitários do serviço em services/org-api/tests/unit/test_AddressLookupService.py: permissão `create` ou `update`, `AddressNotFoundError` para não encontrado e para provedor indisponível (cenários 3 e 6); e da configuração em services/org-api/tests/unit/test_OrgSettings.py, com os padrões e as variáveis `VIACEP_*`
- [X] T023 [P] [US2] Testes do serviço do aplicativo: `lookupPropertyAddress` chama `GET /properties/address-lookup?postalCode=…` em apps/mobile/src/services/__tests__/properties-service.api.test.js, e o mock responde encontrado, `ADDRESS_NOT_FOUND` e `VALIDATION_ERROR` em apps/mobile/src/services/__tests__/properties-service.mock.test.js (cenários 1, 3 e 4)
- [X] T024 [P] [US2] Atualizar apps/mobile/src/features/properties/__tests__/property-address-lookup.test.js para a consulta pelo `properties-service`: encontrado com Estado, Cidade, Logradouro e Bairro bloqueados e Número e Complemento editáveis (cenário 1); "Buscando o endereço…" com o botão desabilitado (cenário 2); não encontrado e indisponível liberando o preenchimento manual (cenário 3); CEP inválido sem consulta (cenário 4); campo vazio do CEP geral de cidade editável (caso de borda)
- [X] T025 [P] [US2] Testes da regra de ida e volta em apps/mobile/src/features/properties/__tests__/property-form-model.test.js, com todos os casos da tabela da seção 1 de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md) e a composição no formato `<logradouro>, <número>, <complemento> — <bairro>` (cenários 7 e 8)
- [X] T026 [P] [US2] Testes da seção Endereço em apps/mobile/src/features/properties/__tests__/property-edit-screen.test.js: abrir a seção não consulta o CEP nem troca os valores (cenário 5); endereço no formato aparece separado nos quatro campos, e endereço fora do formato aparece com os quatro campos vazios e a referência do endereço atual (cenário 8); salvar outra seção reenvia o `addressLine` lido, e salvar a seção Endereço envia o texto composto (cenário 7; data-model.md, Estado do formulário de edição)

### Implementação da história de usuário 2

- [X] T027 [P] [US2] Criar a porta `AddressProvider`, com `find(postal_code, correlation_id)` e `AddressProviderUnavailableError`, em services/org-api/src/org_api/application/ports/address_lookup.py e o domínio do resultado, no padrão de `company.py`, em services/org-api/src/org_api/domain/address.py (D4; data-model.md, PropertyAddressLookup.postalCode, PropertyAddressLookup.street, PropertyAddressLookup.district, PropertyAddressLookup.city e PropertyAddressLookup.stateCode)
- [X] T028 [P] [US2] Acrescentar `AddressNotFoundError` em services/org-api/src/org_api/application/errors.py e sua resposta 404 `ADDRESS_NOT_FOUND`, com a mensagem do contrato, em services/org-api/src/org_api/api/errors.py (D4)
- [X] T029 [US2] Criar services/org-api/src/org_api/application/address_lookup_service.py: aceita quem tem `structures.properties.create` ou `structures.properties.update` sem escopo e levanta `PermissionDeniedError` sem nenhuma; traduz não encontrado e provedor indisponível em `AddressNotFoundError` (D4, depende de T027 e T028)
- [X] T030 [P] [US2] Criar services/org-api/src/org_api/infrastructure/clients/viacep_address_provider.py, adaptado de services/users-api/src/users_api/infrastructure/clients/viacep_address_provider.py, com o `circuit_breaker.py` e o `dependency_failure_log.py` do `org-api`, sem o CEP no log (D4, depende de T027)
- [X] T031 [P] [US2] Acrescentar `viacep_base_url`, `viacep_timeout_seconds`, `viacep_max_retries`, `viacep_circuit_failure_threshold` e `viacep_circuit_reset_seconds`, lidos de `VIACEP_*`, com os padrões do `users-api` (`https://viacep.com.br/ws`, 2 s, 1, 5 e 30 s), em services/org-api/src/org_api/settings.py (D4)
- [X] T032 [US2] Montar o provedor e o serviço em services/org-api/src/org_api/api/dependencies.py e registrar `GET /properties/address-lookup`, antes de `/properties/{id}`, com o CEP validado e normalizado por `sura_common.formats.normalize_postal_code`, em services/org-api/src/org_api/api/routes/properties.py (D4, depende de T029, T030 e T031)
- [X] T033 [P] [US2] Acrescentar `lookupPropertyAddress(postalCode)` em apps/mobile/src/services/properties/properties-service.js, apps/mobile/src/services/properties/properties-service.api.js e apps/mobile/src/services/properties/properties-service.mock.js, com as respostas do contrato no mock (D6; data-model.md, PropertyAddressLookup.postalCode, PropertyAddressLookup.street, PropertyAddressLookup.district, PropertyAddressLookup.city e PropertyAddressLookup.stateCode)
- [X] T034 [US2] Trocar `lookupAddressByPostalCode` do Serviço de Usuários por `lookupPropertyAddress` em apps/mobile/src/features/properties/use-property-address-lookup.js, sem mudar os estados (D6, depende de T033)
- [X] T035 [US2] Fazer `splitAddressLine` indicar quando não reconhece o formato, sem o caso de reserva que põe o texto inteiro em Logradouro, e aplicar a regra de ida e volta em apps/mobile/src/features/properties/property-form-model.js (D7; data-model.md, Propriedade.address_line)
- [X] T036 [US2] Mostrar a referência do endereço atual quando o texto não passa na ida e volta, com o texto provisório "Endereço atual: …" marcado como pendência da UX/UI, em apps/mobile/src/features/properties/components/PropertyAddressStep/index.jsx (D7, depende de T035)
- [X] T037 [US2] Em apps/mobile/src/app/properties/[id]/edit.jsx, guardar o `addressLine` lido, reenviá-lo ao salvar outra seção ou a seção Endereço sem alteração, enviar o texto composto só ao salvar a seção Endereço com alteração e exigir Logradouro só nesse caso (D7; data-model.md, Propriedade.address_line; contracts/regras-do-aplicativo.md, seção 1; depende de T035)
- [x] T073 [US2] Conferir as telas da história de usuário 2 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: as histórias 1 e 2 funcionam de forma independente; T020 a T026 verdes

---

## Fase 5: História de usuário 3 - Detalhe da propriedade e inativação conforme a revisão de telas (Prioridade: P2)

**Objetivo**: o bloqueio da inativação mostra usuários e convites separados e leva aos colaboradores da propriedade; o contato do detalhe abre a ligação e o e-mail (D9 e D11)

**Teste independente**: abrir o detalhe com e sem foto e com o Serviço de Usuários indisponível; inativar com e sem colaboradores, sem permissão e já inativa

### Testes da história de usuário 3 ⚠️

- [X] T038 [P] [US3] Testes do texto do bloqueio em apps/mobile/src/features/properties/__tests__/property-presentation.test.js, com os casos da seção 3 de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md): usuários e convites separados, convites lidos de `details.effects`, e sem `details.effects` só os usuários (cenário 5; data-model.md, Bloqueio da inativação)
- [X] T039 [P] [US3] Teste dos pop-ups em apps/mobile/src/features/properties/__tests__/property-dialogs.test.js: confirmação do PROP 03.1 (cenário 4) e bloqueio com "Ver colaboradores" e "Entendi" (cenário 5)
- [X] T040 [P] [US3] Teste da tela de detalhe em apps/mobile/src/features/properties/__tests__/property-details-screen.test.js (arquivo novo), no modo de mock: conteúdo do PROP 03, com resumo organizacional, informações agrupadas e "+N setores" (cenário 1); telefone e e-mail chamam `Linking.openURL` com `tel:` e `mailto:` (cenário 2); sem foto e com a quantidade de colaboradores indisponível, sem erro (cenário 3); "Inativar" abre a confirmação (cenário 4); bloqueio com as duas quantidades e "Ver colaboradores" levando a `/users` com `propertyId` (cenário 5); inativação concluída do PROP 03.3 com convites pendentes (cenário 6); `PROPERTY_ALREADY_INACTIVE` recarrega a situação e 412 segue o conflito (cenário 8); propriedade inexistente volta à lista (caso de borda)
- [X] T041 [P] [US3] Estender apps/mobile/src/features/properties/__tests__/property-scope-actions.test.js: sem permissão de inativar, "Inativar" não é oferecido, e a recusa 403 mostra o aviso do PROP 07 (cenário 7)
- [X] T042 [P] [US3] Teste da lista de usuários aberta pela rota com `propertyId`, com o filtro de propriedade já aplicado e o chip visível, em apps/mobile/src/features/users/__tests__/user-list-and-inactivation.test.js (cenário 5)

### Implementação da história de usuário 3

- [X] T043 [US3] Reescrever `describeInactivationBlock` em apps/mobile/src/features/properties/property-presentation.js para ler `details.linkedUsersCount` e `details.effects.pendingInvitationsCount` e montar as duas quantidades separadas, com o texto do frame PROP 03.2 (D9)
- [X] T044 [US3] Acrescentar "Ver colaboradores" a `inactivationBlockedDialog` em apps/mobile/src/features/properties/property-dialogs.js, recebendo a ação por parâmetro, e tirar o comentário da pendência de destino (D9)
- [X] T045 [US3] Ligar "Ver colaboradores" à navegação `router.push({ pathname: "/users", params: { propertyId } })` em apps/mobile/src/app/properties/[id]/index.jsx (D9, depende de T043 e T044)
- [X] T046 [P] [US3] Ler o parâmetro de rota `propertyId` em apps/mobile/src/app/users/index.jsx e abrir a lista com o filtro de propriedade aplicado, usando o que apps/mobile/src/features/users/user-list-model.js já tem (D9)
- [X] T047 [P] [US3] Fazer o mock de `inactivateProperty` responder o 409 com `details.linkedUsersCount` e `details.effects.pendingInvitationsCount`, como o contrato, em apps/mobile/src/services/properties/properties-service.mock.js (D9)
- [X] T048 [P] [US3] Tornar telefone e e-mail clicáveis com `Linking.openURL` (`tel:` com os dígitos gravados e `mailto:`) em apps/mobile/src/features/properties/components/PropertyDetails/index.jsx (D11)
- [X] T049 [US3] Verificação manual do detalhe e da inativação contra os frames PROP 03, 03.1, 03.2, 03.3 e 07, no modo de mock e no modo API, conforme o passo 4 do [quickstart.md](quickstart.md), conferindo um a um os estados da tabela "Telas e estados" da spec: no detalhe, carregando, erro de carregamento, preenchido, sem foto, Serviço de Arquivos indisponível, Serviço de Usuários indisponível, propriedade inexistente e sem permissão de edição; na inativação, confirmação, enviando, bloqueada por usuários vinculados, concluída, já inativa, conflito de edição, sem permissão e indisponível. No modo API, a linha de convites só aparece depois da SPEC-010. Resultado, estado por estado, na descrição do PR (cenários 1, 5 e 7, parte visual; SC-006) (resultado e estados não conferidos na descrição do PR #144)
- [x] T074 [US3] Conferir as telas da história de usuário 3 com os frames do spec.md (PROP 03.1, PROP 03.2, PROP 03.3, PROP 07, PROP 03) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: as histórias 1 a 3 funcionam de forma independente

---

## Fase 6: História de usuário 4 - Edição da propriedade por seções, com todos os estados (Prioridade: P2)

**Objetivo**: a edição cobre todos os estados dos frames, e "Ver alterações" mostra os valores anteriores e novos, com as escolhas de descartar e revisar (D10)

**Teste independente**: editar cada seção; provocar um conflito; sair com alterações; remover a foto; abrir a edição sem permissão

### Testes da história de usuário 4 ⚠️

- [X] T050 [P] [US4] Testes de `describePropertyChanges` em apps/mobile/src/features/properties/__tests__/property-presentation.test.js com os casos da seção 2 de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md): campos comparados, valores formatados e situação fora da lista (cenário 9)
- [X] T051 [P] [US4] Testes do pop-up de "Ver alterações" com as duas escolhas em apps/mobile/src/features/properties/__tests__/property-dialogs.test.js (cenário 9)
- [X] T052 [US4] Testes da tela em apps/mobile/src/features/properties/__tests__/property-edit-screen.test.js, no modo de mock: resumo, seletor "Seção da edição" com as quatro seções e barra com "Cancelar" e "Salvar alterações" (cenário 1); tipo bloqueado com a explicação e CNPJ editável (cenário 2); "Alterações salvas" com o texto do PROP 04.5 (cenário 3, parte da tela); CNPJ de outra propriedade indicado no campo, sem gravar (cenário 4); 412 com "Edição em conflito", sem reenviar (cenário 5); "Descartar alterações?" só com alterações (cenário 6); "Remover foto?" e a seção sem foto com "Salvar alterações" desabilitado (cenário 7); "Ver alterações" e as escolhas descartar e revisar, com o `ETag` novo no envio seguinte (cenário 9); sem conexão, aviso sem perder o digitado (caso de borda); propriedade inativa sem reativação pela edição (caso de borda). Depende de T010 e T026, que criam o arquivo
- [X] T053 [P] [US4] Estender apps/mobile/src/features/properties/__tests__/property-routes-without-permission.test.js: abrir a edição sem permissão mostra o aviso do PROP 07.2 (cenário 8)
- [X] T054 [P] [US4] Conferir que os testes de contrato do `org-api` já cobrem o CNPJ duplicado (`PROPERTY_ALREADY_EXISTS`) e o 412 da edição, em services/org-api/tests/contract/test_properties_contract.py e services/org-api/tests/contract/test_properties_optimistic_contract.py, e acrescentar o que faltar (cenários 4 e 5)

### Implementação da história de usuário 4

- [X] T055 [US4] Fazer `describePropertyChanges` devolver `{ field, label, before, after }`, com os valores formatados da seção 2 de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md) e sem `status` em `CHANGE_LABELS`, em apps/mobile/src/features/properties/property-presentation.js (D10)
- [X] T056 [US4] Reescrever `changesDialog` em apps/mobile/src/features/properties/property-dialogs.js para listar os campos com o valor anterior e o novo e oferecer "Descartar minhas alterações" e "Revisar sobre a versão atual", com os textos provisórios marcados como pendência da UX/UI (D10, depende de T055)
- [X] T057 [US4] Em apps/mobile/src/app/properties/[id]/edit.jsx, no 412, guardar a versão aberta, a atual e o rascunho; "descartar" carrega a versão atual, e "revisar" aplica sobre ela os campos que o rascunho mudou, com o `ETag` novo (D10; data-model.md, Estado do formulário de edição; depende de T037 e T056)
- [X] T058 [P] [US4] Fazer o mock de `updateProperty` responder 412 `PRECONDITION_FAILED` quando o `ETag` não é o atual, se ainda não responde, em apps/mobile/src/services/properties/properties-service.mock.js (D10)
- [X] T059 [US4] Verificação manual da edição contra os frames PROP 04.1 a 04.9 e 07.2, com o conflito em dois aparelhos, conforme o passo 4 do [quickstart.md](quickstart.md), conferindo um a um os estados da tabela "Telas e estados" da spec: em Dados gerais, preenchido, erro de validação, enviando, CNPJ duplicado, e tipo e situação só para leitura; em Endereço, preenchido, consultando o CEP, CEP encontrado, CEP não encontrado ou serviço indisponível, CEP inválido e enviando; em Contato, preenchido, erro de validação e enviando; em Foto, com foto, sem foto, pré-visualização, erro de envio da foto, confirmação de remoção e enviando; no resultado, sucesso, conflito, confirmação de descarte, sem permissão e offline. Resultado, estado por estado, na descrição do PR (SC-006). O registro no histórico (cenário 3 e FR-023) só é verificável depois da SPEC-012 (D13), e isso vai anotado no PR (resultado e estados não conferidos na descrição do PR #144)
- [x] T075 [US4] Conferir as telas da história de usuário 4 com os frames do spec.md (PROP 04.5, PROP 04.6, PROP 04.8, PROP 04.7, PROP 04.9, PROP 07.2, PROP 04.1) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: as histórias 1 a 4 funcionam de forma independente

---

## Fase 7: História de usuário 5 - Região da propriedade e filtro de Região sem lista fixa no aplicativo (Prioridade: P3)

**Objetivo**: o filtro de Região usa as opções que o servidor informa (D3 e D8)

**Teste independente**: abrir o filtro de Região nos modos de mock e API e conferir as opções e os rótulos

### Testes da história de usuário 5 ⚠️

- [X] T060 [P] [US5] Conferir `regions` de `getPropertyFormOptions` contra o schema do contrato, com as cinco regiões na ordem da DOC-060, em services/org-api/tests/contract/test_property_form_contract.py (cenário 1; data-model.md, Propriedade.region)
- [X] T061 [P] [US5] Conferir que `listProperties?region=center_west` devolve só propriedades do Centro-Oeste e que `region=midwest` responde 400, em services/org-api/tests/contract/test_properties_search_contract.py, e que as 27 UFs têm região em services/org-api/tests/unit/test_BrazilianStates.py (cenário 2)
- [X] T062 [P] [US5] Testes do filtro em apps/mobile/src/features/properties/__tests__/property-list-filters.test.js: opções montadas a partir de `regions`, com "Todas as regiões" primeiro e sem enviar `region` (cenário 1); rótulo novo informado pelo servidor aparece sem mudar o código (cenário 3)
- [X] T063 [P] [US5] Testes dos estados do campo Região em apps/mobile/src/features/properties/__tests__/property-list-states.test.js: carregando, disponível e erro ao obter as opções, com a lista e os outros filtros funcionando (estados da tabela "Telas e estados" da spec)

### Implementação da história de usuário 5

- [X] T064 [US5] Trocar a lista fixa de regiões por uma função que monta as opções a partir de `regions`, com "Todas as regiões" de valor vazio, em apps/mobile/src/features/properties/property-list-filters.js (D8)
- [X] T065 [US5] Obter as opções com `getPropertyFormOptions` na lista em apps/mobile/src/app/properties/index.jsx e mostrar os estados do campo Região em apps/mobile/src/features/properties/components/PropertyList/index.jsx (D8, depende de T064)
- [X] T066 [P] [US5] Fazer o mock de `getPropertyFormOptions` devolver `regions` com os valores e rótulos do contrato em apps/mobile/src/services/properties/properties-service.mock.js (D8; data-model.md, Opções do formulário.regions e Propriedade.region)
- [x] T076 [US5] Conferir as telas da história de usuário 5 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: todas as histórias funcionam de forma independente

---

## Fase 8: Acabamento e assuntos transversais

- [X] T067 Atualizar o `x-sura-status` em docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml: `lookupPropertyAddressByPostalCode` para `IMPLEMENTADO`; `createProperty`, `updateProperty` e `getPropertyFormOptions` para `IMPLEMENTADO`, se nenhuma outra spec com merge na `dev` tiver deixado ajuste aprovado neles; registrar a mudança no controle do documento (plano, "Contratos e decisões do acervo")
- [X] T068 [P] Documentar as variáveis `VIACEP_*` e a saída para a internet que a consulta de CEP exige (ADR-027) em services/org-api/README.md
- [X] T069 Rodar `python -m ruff check services/org-api/src services/org-api/tests`, `python -m pytest services/org-api` e, em `apps/mobile/`, `npm test` e `npm run lint`, e corrigir o que falhar
- [X] T070 Rodar o [quickstart.md](quickstart.md), passos 2 a 4 (migração no banco local, consulta de CEP contra o ViaCEP real e verificação manual), conferindo um a um os estados das linhas "Cadastro — Dados básicos" e "Cadastro — Endereço" da tabela "Telas e estados" da spec, e registrar os resultados e as verificações manuais de T049 e T059 na descrição do PR (SC-006) (resultado e estados não conferidos na descrição do PR #144)
- [X] T071 Listar na descrição do PR as pendências da UX/UI (textos provisórios de "Ver alterações", das escolhas e da referência do endereço) e as dependências da SPEC-010 e da SPEC-012, conforme as seções "Dependências" e "Pendências" de specs/005-propriedades/plan.md

---

## Fase 9: Ajuste aos frames PROP 05.xx (2026-12-09 e 2026-12-10)

**Objetivo**: alinhar o aplicativo aos frames PROP 05.01 a 05.53 e PROP 13.01 a 13.05 e 13.15 a 13.17, para os quais a spec passou depois das conferências T072 a T076, e aplicar o FR-026 e o FR-027 (DEC-082 q1 e q2). Responde ao pedido de mudança da revisão do QA (B1 do PR #144).

- [x] T077 [US1] [US2] [US3] [US4] [US5] Trocar os textos das telas de propriedade pelos dos frames PROP 05.xx: mensagens de campo ("Preencha este campo.", "Escolha uma das opções.", "Confira o CEP: são 8 números.", "Informe o logradouro."), CEP indisponível separado do CEP não encontrado (PROP 05.09), referência do endereço salvo antes (PROP 05.31), detalhe (PROP 05.12 a 05.19), inativação (PROP 05.20 e 05.22 a 05.28, com o já inativa como aviso na tela, o conflito e o indisponível próprios), edição (PROP 05.29 a 05.48, com "O que editar" e "Sem internet…"), foto e filtro de Região (PROP 05.49 a 05.51), em apps/mobile/src/features/properties/ e apps/mobile/src/app/properties/, com os testes de apps/mobile/src/features/properties/__tests__/
- [x] T078 [US2] Número e Bairro opcionais no endereço, como manda o FR-011 (`RN-ORG-198`): só o Logradouro é obrigatório. Para não separar errado um endereço antigo sem número, o texto gravado só se separa nos campos quando tem número ou o separador " — " do bairro (D7), em apps/mobile/src/features/properties/property-form-model.js e seu teste
- [x] T079 [US2] Esqueleto do cadastro (FR-026; DEC-082 q1): indicador de etapas em barras (apps/mobile/src/components/ui/StepProgress/), subtítulo por etapa, "Opcional" à direita do rótulo (`TextField`, `SelectField` e `FormSection`), Observações só na edição e a etapa "Revisão" no lugar de "Foto" (apps/mobile/src/features/properties/components/PropertyReviewStep/; PROP 05.52 e 05.53), com os testes em property-create-screen.test.js e property-form-model.test.js
- [x] T080 [US4] Barra de ações fixa da edição (FR-027; DEC-082 q2): "Cancelar" e "Salvar alterações" fora da rolagem, "Salvando…" e o rodapé "As mudanças ficam no histórico da propriedade." em todas as seções (PROP 05.29, 05.37, 13.15 a 13.17), e "Editar propriedade" fixo no rodapé do detalhe (PROP 05.12), em PropertyEditForm, [id]/edit.jsx e [id]/index.jsx, com os testes de tela
- [x] T081 [US4] "Ver alterações" como tela (PROP 05.40; FR-021, D10), aberta pelo pop-up do PROP 05.39, com "Revisar com a versão mais nova" e "Descartar minhas alterações", em apps/mobile/src/features/properties/components/PropertyChangesView/ e [id]/edit.jsx, com os testes em property-edit-screen.test.js e property-dialogs.test.js
- [x] T082 Refazer as conferências T072 a T076 contra os frames PROP 05.01 a 05.53 e PROP 13.01 a 13.05 e 13.15 a 13.17 pelo MCP do Figma, frame por frame, e registrar o resultado e as divergências levadas à UX/UI na descrição do PR
- [x] T083 Rodar, em `apps/mobile/`, `npm test`, `npm run lint` e `npx tsc --noEmit`, e atualizar apps/mobile/docs/product-status.md e apps/mobile/docs/testing.md
- [x] T084 [US3] Ajustar o detalhe às medidas do PROP 05.12, apontadas na homologação de 2026-12-11: faixa da foto no topo (sem foto, o prédio em fundo cinza, PROP 05.15), quadros do "Resumo" centralizados, "Dados da propriedade" com rótulo à esquerda, valor à direita e traço entre os grupos, aviso de colaboradores abaixo do card (PROP 05.16), "+N setores" com borda, bloco "Inativar propriedade" branco com botão de contorno vermelho e "Editar propriedade" sem ícone, em apps/mobile/src/features/properties/components/PropertyDetails/ e [id]/index.jsx
- [x] T085 [US1] Busca com radius 12 e "Filtros" em pílula branca com borda cinza na lista de propriedades (PROP 05.49 a 05.51), pela variante `pill` de apps/mobile/src/components/ui/SearchFilterBar/, sem mudar as outras listas

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências
- **Base (Fase 2)**: depende da Preparação; bloqueia as tarefas do aplicativo de todas as histórias. As tarefas do `org-api` não dependem dela
- **Histórias (Fases 3 a 7)**: dependem da Base; depois disso, podem seguir em paralelo ou na ordem de prioridade (P1 → P2 → P3)
- **Acabamento (Fase 8)**: depende das histórias

### Dependências entre histórias

- **US1 (P1)**: não depende de outras histórias
- **US2 (P1)**: não depende de outras histórias. T026 e T037 mexem em `edit.jsx` e no teste da edição, também tocados pela US1 (T010 e T019) e pela US4 (T052 e T057): faça essas tarefas em sequência
- **US3 (P2)**: não depende de outras histórias. A linha de convites no modo API depende da SPEC-010 (PR #189)
- **US4 (P2)**: T057 depende de T037 (US2), porque as duas mexem no estado do formulário em `edit.jsx`. O registro no histórico depende da SPEC-012 (PR #193)
- **US5 (P3)**: não depende de outras histórias

### Arquivos compartilhados (não paralelizar entre si)

- apps/mobile/src/services/properties/properties-service.mock.js: T017, T033, T047, T058 e T066
- apps/mobile/src/app/properties/[id]/edit.jsx: T019, T037 e T057
- apps/mobile/src/features/properties/__tests__/property-edit-screen.test.js: T010, T026 e T052
- apps/mobile/src/features/properties/property-presentation.js e seu teste: T043, T055, T038 e T050
- apps/mobile/src/features/properties/property-dialogs.js e seu teste: T044, T056, T039 e T051
- services/org-api/tests/contract/test_property_form_contract.py: T004 e T060

### Dentro de cada história

- Os testes são escritos e falham antes da implementação
- No `org-api`: domínio e portas, depois serviço, depois rota
- No aplicativo: serviço e mock, depois modelo, depois tela

## Exemplo de paralelismo: história de usuário 2

```bash
# Testes do backend e do aplicativo juntos:
Tarefa: "T020 Teste de contrato de lookupPropertyAddressByPostalCode em services/org-api/tests/contract/test_property_address_lookup_contract.py"
Tarefa: "T021 Testes do cliente do ViaCEP em services/org-api/tests/unit/test_ViaCepAddressProvider.py"
Tarefa: "T025 Testes da regra de ida e volta em apps/mobile/src/features/properties/__tests__/property-form-model.test.js"

# Peças independentes do backend:
Tarefa: "T030 Cliente do ViaCEP em services/org-api/src/org_api/infrastructure/clients/viacep_address_provider.py"
Tarefa: "T031 Configuração do ViaCEP em services/org-api/src/org_api/settings.py"
```

## Estratégia de implementação

### MVP primeiro (história 1)

1. Fases 1 e 2
2. Fase 3 (US1): situação só Ativa e Inativa, com a migração
3. Parar e validar: T003 a T010 verdes e a migração no banco local (quickstart, passo 2)

### Entrega incremental

1. US1 → situação (ADR-037), que as telas das outras histórias usam
2. US2 → consulta de CEP no `org-api` e endereço antigo
3. US3 → detalhe e inativação
4. US4 → edição e "Ver alterações"
5. US5 → filtro de Região
6. Acabamento → `x-sura-status`, README e guia de validação

O backend (US1 e US2) e o aplicativo podem andar em paralelo, porque o aplicativo trabalha sobre os mocks (ADR-021). Tudo entra nesta branch e neste PR (ADR-039, item 3).

## Observações

- Cada cenário de aceite do spec.md tem ao menos um teste indicado como "cenário N" numa tarefa; os que dependem de tela são conferidos também na verificação manual (T049 e T059)
- Faça commit a cada tarefa ou grupo lógico de tarefas
- Textos que a UX/UI ainda não definiu entram como provisórios, marcados no código, e são listados no PR
