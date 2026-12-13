---

description: "Lista de tarefas da SPEC-012 — Histórico de propriedades, setores e cargos"
---

# Tarefas: Histórico de propriedades, setores e cargos

**Entrada**: documentos de desenho em `specs/012-historico-da-estrutura/`

**Tarefa no Suricato**: SPEC-012. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md) e [Casos de teste](contracts/casos-de-teste.md). Contrato oficial: [Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), já alterado nesta branch. Decisão de mão única: ADR-058 (PR #204, sem merge).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, com o cenário citado como história.cenário (por exemplo, 1.4). A conferência com o Figma é manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US4)
- **⏳**: a tarefa espera um merge de fora desta branch, citado no fim dela

## Convenções de caminho

- `org/` = `services/org-api/src/org_api/` e `org-tests/` = `services/org-api/tests/`
- `mobile/` = `apps/mobile/src/`
- `D1` a `D14` são as decisões do [research.md](research.md)

---

## Fase 1: Preparação

**Objetivo**: confirmar a base e o que ainda falta entrar

- [ ] T001 Conferir na `dev` o merge do ADR-058 (#204), da SPEC-009 (#145), da SPEC-010 (#189), da SPEC-006 e da SPEC-007, trazer por `git merge` o que entrou e anotar no PR quais tarefas com ⏳ foram liberadas
- [ ] T002 Conferir com a PO se os ajustes de [plan.md, "Ajustes do `spec.md`"](plan.md#ajustes-do-specmd) entraram na spec; sem eles, as tarefas seguem o plano, e a falta vai na descrição do PR

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: tabela imutável, tipos e registrador único

**CRÍTICO**: a história 1 e a parte do `org-api` das histórias 2 e 3 só começam depois desta fase. As telas com mock e a história 4 não dependem dela

- [ ] T003 [P] Escrever os testes dos construtores do histórico em org-tests/unit/test_HistoryDomain.py: um item por ação, campos da lista fechada, campo igual fora de `changes`, edição sem mudança sem item, ordem de `managers` com o principal primeiro, referências com nome e `origin` (D4 a D7)
- [ ] T004 Criar org/domain/history.py com os tipos de data-model.md, "Tipos do domínio", e de data-model.md, "Item de `changes`" (`FieldChange.field`, `FieldChange.previousValue`, `FieldChange.newValue`, `FieldChange.previousReferences` e `FieldChange.newReferences`), e as funções puras que comparam o estado anterior e o novo da propriedade, do setor e do cargo e montam os itens de responsáveis e de vínculos, até T003 passar (FR-002, D5 e D6)
- [ ] T005 ⏳ Criar o modelo em org/infrastructure/database/models/structure_history.py e a migração services/org-api/alembic/versions/20261213_spec012a_structure_history.py, com os campos de data-model.md, "Tabela `structure_history_entries`" (`structure_history_entries.sequence`, `structure_history_entries.id`, `structure_history_entries.target_type`, `structure_history_entries.property_id`, `structure_history_entries.sector_id`, `structure_history_entries.job_title_id`, `structure_history_entries.action`, `structure_history_entries.origin`, `structure_history_entries.occurred_at`, `structure_history_entries.actor_id`, `structure_history_entries.actor_name`, `structure_history_entries.changes` e `structure_history_entries.reason`), as restrições, os 4 índices parciais e, só no PostgreSQL, a função, os 2 gatilhos e o `REVOKE`; `down_revision` é a cabeça vigente (FR-003, D1, D2 e D14) — espera o merge do ADR-058
- [ ] T006 ⏳ Cobrir a migração em org-tests/unit/test_AlembicMigrations.py (sobe e desce no SQLite, cabeça única) — espera o merge do ADR-058; depende de T005
- [ ] T007 ⏳ Criar a porta org/application/ports/history_repository.py e os repositórios org/infrastructure/repositories/postgres_history_repository.py e in_memory_history_repository.py, com a inserção em lote na sessão recebida e sem método de alterar nem de excluir (D3) — espera o merge do ADR-058; depende de T004 e T005
- [ ] T008 ⏳ Criar org/application/history_recorder.py com o `HistoryRecorder` e o escritor vazio `NO_HISTORY`, e os testes em org-tests/unit/test_HistoryRecorder.py: uma consulta só por operação, nome já conhecido reaproveitado, nome nulo quando o Serviço de Usuários falha ou não devolve a pessoa (D3, FR-014) — espera o merge do ADR-058; depende de T004
- [ ] T009 ⏳ Acrescentar `HISTORY_NAMES_TIMEOUT_SECONDS` (1 segundo) em org/settings.py e ligar em org/api/dependencies.py a consulta de nomes do histórico: o cliente de org/infrastructure/clients/users_api_user_lookup.py com esse limite, sem repetição e com circuit breaker próprio, com teste em org-tests/unit/test_UsersApiUserLookup.py de que a falha do histórico não abre o circuito das outras consultas (D3) — espera o merge do ADR-058; depende de T008

**Ponto de verificação**: a migração sobe e desce, e o registrador monta itens com e sem o Serviço de Usuários

---

## Fase 3: História de usuário 1 - O sistema grava o histórico de cada alteração (Prioridade: P1)

**Objetivo**: toda alteração de uso normal grava o item na mesma transação

**Teste independente**: alterar um registro e conferir o item gravado, sem tela alguma

### Testes da história de usuário 1

> Escreva estes testes primeiro e confirme que eles falham antes da implementação

- [ ] T010 [P] [US1] ⏳ Testes unitários da propriedade (cenários 1.1, 1.3 e 1.4): cadastro, edição de dados, edição de dados e responsáveis com dois itens, edição sem mudança, reativação com `managersChanged` e inativação com os itens da propriedade e de cada setor, inclusive a lista que só aparece na leitura da transação, com o nome nulo, em org-tests/unit/test_PropertyServiceHistory.py — espera o merge do ADR-058
- [ ] T011 [P] [US1] ⏳ Testes unitários do setor e do cargo (cenários 1.2, 1.3 e 1.9): nome, tipo e descrição; inativação e reativação; cargo superior como `linksChanged`; exclusão do cargo sem item dele, em org-tests/unit/test_SectorServiceHistory.py e org-tests/unit/test_JobTitleServiceHistory.py — espera o merge do ADR-058
- [ ] T012 [P] [US1] ⏳ Testes unitários dos responsáveis fora da edição (cenário 1.4): `replacePropertySectorManagers` com lista nova e com lista igual; transferência e inativação de usuário na propriedade e no setor, com `origin` e autor `requestedBy`; repetição com a mesma chave sem item novo, em org-tests/unit/test_PropertySectorService.py e org-tests/unit/test_UserManagerChangeService.py — espera o merge do ADR-058
- [ ] T013 [P] [US1] ⏳ Testes unitários dos vínculos (cenário 1.9): setores do tipo em cada propriedade e em cada setor incluído ou retirado, com os responsáveis encerrados em `sectorRemovedFromType` (1.4); lista de cargos no setor e em cada cargo; lista igual sem item, em org-tests/unit/test_PropertyTypeSectorService.py e org-tests/unit/test_SectorJobTitleService.py — espera o merge do ADR-058
- [ ] T014 [P] [US1] ⏳ Teste de contrato das recusas (cenário 1.5, SC-001): 400, 403, 409, 412 e 428 de cada operação de escrita não deixam item, em org-tests/contract/test_history_recording_contract.py — espera o merge do ADR-058
- [ ] T015 [US1] ⏳ Teste de contrato da falha de nomes (caso de borda, FR-014): com o Serviço de Usuários fora, a edição do cargo e a do setor concluem, e o item fica com `actor.name` nulo, em org-tests/contract/test_history_recording_contract.py — espera o merge do ADR-058; depende de T014
- [ ] T016 [P] [US1] ⏳ Teste de integração da transação (cenários 1.1, 1.2, 1.4, 1.6 e 1.9, FR-001 e SC-001): item e alteração juntos em todas as operações de escrita; falha forçada na inserção do item desfaz a alteração; falha da alteração não deixa item; duas edições simultâneas do cargo com o valor anterior certo, em org-tests/integration/test_PostgresStructureHistory.py — espera o merge do ADR-058
- [ ] T017 [P] [US1] ⏳ Teste de integração da imutabilidade (cenário 1.7, SC-004): `UPDATE`, `DELETE` e `TRUNCATE` com o papel da aplicação são recusados, os privilégios estão revogados, e a recusa continua depois de o dono devolver a si o privilégio, em org-tests/integration/test_PostgresStructureHistoryImmutability.py — espera o merge do ADR-058
- [ ] T018 [P] [US1] ⏳ Teste de que a auditoria não mudou (cenário 1.8, FR-012): mesmos eventos e metadados por operação, com o histórico ligado, em org-tests/unit/test_HistoryKeepsAudit.py — espera o merge do ADR-058

### Implementação da história de usuário 1

- [ ] T019 [US1] ⏳ Tornar `history` obrigatório em `save` e `inactivate` da propriedade e gravar os itens na transação, com o estado anterior da linha travada e as listas de setor encerradas, em org/application/ports/property_repository.py e org/infrastructure/repositories/postgres_property_repository.py e in_memory_property_repository.py — espera o merge do ADR-058; depende de T007
- [ ] T020 [US1] ⏳ Montar os itens de cadastro, edição, inativação e reativação em org/application/property_service.py, reaproveitando os nomes conferidos na edição dos responsáveis — espera o merge do ADR-058; depende de T008 e T019
- [ ] T021 [US1] ⏳ Fazer o mesmo no setor, em org/infrastructure/repositories/postgres_sector_repository.py, in_memory_sector_repository.py, org/application/ports/sector_repository.py e org/application/sector_service.py — espera o merge do ADR-058; depende de T007 e T008
- [ ] T022 [US1] ⏳ Fazer o mesmo no cargo, com `FOR UPDATE` na leitura do valor anterior em `save`, e gravar a troca do cargo superior em `update_parent`, em org/infrastructure/repositories/postgres_job_title_repository.py, in_memory_job_title_repository.py, org/application/ports/job_title_repository.py e org/application/job_title_service.py (D3) — espera o merge do ADR-058; depende de T007 e T008
- [ ] T023 [US1] ⏳ Gravar `managersChanged` na troca dos responsáveis do setor na propriedade, em org/infrastructure/repositories/postgres_property_sector_manager_repository.py, in_memory_property_sector_manager_repository.py e org/application/property_sector_service.py (FR-016) — espera o merge do ADR-058; depende de T007 e T008
- [ ] T024 [US1] ⏳ Gravar os itens da transferência e da inativação de usuário, na propriedade e no setor, em org/infrastructure/repositories/postgres_property_manager_change_repository.py, in_memory_property_manager_change_repository.py e org/application/user_manager_change_service.py, e retirar do docstring a espera pela SPEC-012 (FR-016) — espera o merge do ADR-058; depende de T019 e T023
- [ ] T025 [US1] ⏳ Gravar os vínculos dos setores do tipo, com as propriedades lidas na transação e a inserção em lote, e os responsáveis encerrados, em org/infrastructure/repositories/postgres_property_type_sector_repository.py, in_memory_property_type_sector_repository.py e org/application/property_type_sector_service.py (FR-013, D6) — espera o merge do ADR-058; depende de T023
- [ ] T026 [US1] ⏳ Gravar os vínculos da lista de cargos no setor e em cada cargo, em org/infrastructure/repositories/postgres_sector_job_title_repository.py, in_memory_sector_job_title_repository.py e org/application/sector_job_title_service.py (FR-013, D6) — espera o merge do ADR-058; depende de T007 e T008
- [ ] T027 [US1] ⏳ Passar `NO_HISTORY` de forma explícita em org/seed_local.py e ligar o `HistoryRecorder` aos serviços em org/api/dependencies.py, com org-tests/unit/test_SeedLocal.py e test_OrgDependencies.py ajustados — espera o merge do ADR-058; depende de T019 a T026
- [ ] T028 [US1] ⏳ Escrever os testes e gravar os itens dos efeitos da SPEC-010 (cenário 1.9): setor inativado que perde a lista de cargos (`sectorInactivated`) e cargos religados pela inativação ou exclusão do superior, com a inserção antes do `before_commit`, em org/infrastructure/repositories/postgres_sector_repository.py, postgres_job_title_repository.py, org-tests/unit/test_StructureEffectsHistory.py e org-tests/integration/test_PostgresStructureHistory.py (D6 e D14) — espera o merge do ADR-058 e da SPEC-010; depende de T021, T022 e T026

**Ponto de verificação**: cada operação de escrita deixa os itens de D5 e D6, e nenhum item fica sem a alteração

---

## Fase 4: História de usuário 2 - Consultar o histórico completo, com filtros (Prioridade: P1)

**Objetivo**: consulta, filtros e exportação no servidor e nas quatro telas

**Teste independente**: consultar o histórico de um registro com alterações conhecidas, com e sem filtros

### Testes da história de usuário 2

- [ ] T029 [P] [US2] ⏳ Teste de contrato das quatro consultas (cenários 2.1, 2.2 e 2.3): respostas conferidas com o contrato oficial (DEC-016, q7), ordem, paginação, filtros, período invertido, data sem fuso e parâmetro desconhecido com 400, registro inativo com 200 e inexistente com 404, em org-tests/contract/test_history_contract.py — espera o merge do ADR-058
- [ ] T030 [P] [US2] ⏳ Teste de contrato da autorização (cenários 2.4 e 2.7, SC-003): 403 sem a permissão nas cinco operações; com escopo, a própria propriedade e o setor nela respondem, e outra propriedade, setor, cargo e identificador inexistente dão 403; vínculo indisponível dá 503, em org-tests/contract/test_history_scope_contract.py — espera o merge do ADR-058
- [ ] T031 [P] [US2] ⏳ Teste de contrato de que consultar e exportar não criam item (cenário 2.5, FR-009), em org-tests/contract/test_history_reading_contract.py — espera o merge do ADR-058
- [ ] T032 [P] [US2] ⏳ Teste de integração da leitura (cenários 2.1, 2.2 e 2.6): empate no instante resolvido por `sequence`; histórico do setor na propriedade com os itens do setor e só os daquele par; primeira página com 1.000 itens em até 2 segundos (SC-005), em org-tests/integration/test_PostgresStructureHistoryReading.py — espera o merge do ADR-058
- [ ] T033 [P] [US2] Testes unitários das linhas do CSV (cenário 2.6): uma linha por campo, item sem campos, nomes gravados e nulos, rótulos, hora de Brasília e fórmula neutralizada, em org-tests/unit/test_HistoryReport.py (D9)
- [ ] T034 [P] [US2] ⏳ Teste de contrato da exportação (cenário 2.6): cabeçalhos, colunas e filtros; mais itens que um bloco sem perder nem repetir; teto com 400 e `export_limit_exceeded`; evento `PropertySectorHistoryExported` com filtros e quantidade de linhas, em org-tests/contract/test_history_export_contract.py — espera o merge do ADR-058
- [ ] T035 [P] [US2] Testes Jest do serviço do histórico nos modos API e mock (cenários 2.1, 2.2 e 2.6): endereços, filtros, exportação como arquivo e formato `HistoryEntry`, em mobile/services/__tests__/history-service.test.js e mobile/services/__tests__/history-service.api.test.js
- [ ] T036 [P] [US2] Testes Jest dos modelos (cenários 2.1, 2.2 e 2.3): rótulo de cada ação e campo, valor de situação, tipo e referência, nome nulo, opções do filtro por registro com "Cargo superior" em `linksChanged`, período com o dia final inteiro e período inválido, em mobile/features/history/__tests__/history-models.test.js
- [ ] T037 [P] [US2] Testes Jest das telas de propriedade, setor e cargo (cenários 2.1 a 2.4, FR-010): preenchido, filtrado, sem resultados, período inválido sem consulta, carregando, vazio, erro, indisponível, sem permissão e erro ao carregar mais, em mobile/features/history/__tests__/history-screens.test.js
- [ ] T038 [P] [US2] Testes Jest da tela do setor na propriedade (cenário 2.6, FR-017): sem "Entradas e saídas" e sem filtro por usuário; exportando, concluída, erro e sem conexão; "Ver histórico" no detalhe só com a permissão naquela propriedade, em mobile/features/history/__tests__/property-sector-history-screen.test.js

### Implementação da história de usuário 2 no `org-api`

- [ ] T039 [US2] ⏳ Implementar a leitura paginada, a contagem e a leitura em blocos em org/infrastructure/repositories/postgres_history_repository.py e in_memory_history_repository.py (D8 e D9) — espera o merge do ADR-058; depende de T007
- [ ] T040 [US2] ⏳ Criar org/application/history_service.py com as quatro consultas, a autorização antes da existência por org/application/scope_checks.py e `PropertyReach.covers_history`, e a exportação com o teto `HISTORY_EXPORT_MAX_ITEMS` de org/settings.py (FR-004, FR-007 e FR-008) — espera o merge do ADR-058; depende de T039
- [ ] T041 [P] [US2] Criar org/domain/history_report.py e a escrita em blocos em org/domain/csv_report.py, sem mudar o relatório de setores, até T033 passar (FR-005, D9)
- [ ] T042 [US2] ⏳ Criar org/api/schemas/history.py e org/api/history_presenters.py e as rotas `listPropertyHistory` e `listPropertySectorHistory` em org/api/routes/properties.py, `listSectorHistory` em org/api/routes/sectors.py e `listJobTitleHistory` em org/api/routes/job_titles.py — espera o merge do ADR-058; depende de T040
- [ ] T043 [US2] ⏳ Criar a rota `exportPropertySectorHistory` em fluxo em org/api/routes/properties.py e o evento `PropertySectorHistoryExported` em org/domain/audit.py, emitido antes do primeiro byte (D9) — espera o merge do ADR-058; depende de T040, T041 e T042

### Implementação da história de usuário 2 no aplicativo

- [ ] T044 [US2] Abrir pelo MCP do Figma os frames HIST 12.08 a 12.21, HIST 12.26 e PROP 09.30 a 09.41 antes do código das telas e anotar no PR o que o frame mostra sobre o seletor de período, o filtro por usuário, a origem do efeito automático e a foto alterada; o que divergir do plano ou não estiver desenhado vira pedido à UX/UI (D4 e D11)
- [ ] T045 [P] [US2] Acrescentar `HISTORY_READ` em mobile/services/permissions/permissions-service.js e testar em mobile/hooks/__tests__/use-user-permissions.test.js que, com a permissão só com escopo, `can` com `propertyId` aceita só a própria propriedade e `permissions` não traz o código, que é a conferência de setor e cargo; o hook não muda (FR-008, D12)
- [ ] T046 [US2] Criar mobile/services/history/history-service.js, history-service.api.js e history-service.mock.js e as fixtures mobile/services/mocks/fixtures/history-fixtures.js no formato `HistoryEntry`, até T035 passar; incluir o serviço em mobile/services/__tests__/no-network-in-mock-mode.test.js
- [ ] T047 [US2] Criar os modelos mobile/features/history/history-presentation.js e history-filters.js, até T036 passar
- [ ] T048 [US2] Criar em mobile/features/history/components/ o item da linha do tempo, o ícone do evento, os filtros e a tela comum `HistoryScreen`, com a soma de páginas de mobile/features/properties/property-list-pages.js (D11) — depende de T044, T046 e T047
- [ ] T049 [US2] Criar as rotas mobile/app/properties/[id]/history.jsx, mobile/app/sectors/[id]/history.jsx e mobile/app/job-titles/[id]/history.jsx e registrá-las no `_layout.jsx` de cada pasta, até T037 passar — depende de T045 e T048
- [ ] T050 [US2] Reescrever mobile/app/properties/[id]/sectors/[sectorId]/history.jsx com a tela comum e a exportação e mostrar "Ver histórico" em mobile/app/properties/[id]/sectors/[sectorId]/index.jsx só com a permissão, até T038 passar — depende de T045 e T048
- [ ] T051 [US2] Retirar `isPropertySectorHistoryAvailable`, `listPropertySectorHistory`, `exportPropertySectorHistory` e `SECTOR_HISTORY_*` de mobile/services/property-sectors/ e o formato antigo de mobile/services/mocks/fixtures/property-sector-fixtures.js, e ajustar mobile/services/__tests__/property-sectors-service.test.js e property-sectors-service.api.test.js — depende de T050
- [ ] T052 [US2] Conferir as quatro telas prontas com os frames HIST 12.08 a 12.21, HIST 12.26 e PROP 09.30 a 09.41 e registrar o resultado, tela por tela, no PR — depende de T049 e T050

**Ponto de verificação**: o Administrador consulta, filtra e exporta; quem tem só o escopo vê só a própria propriedade

---

## Fase 5: História de usuário 3 - "Histórico recente" nos detalhes (Prioridade: P2)

**Objetivo**: as 5 alterações mais recentes nos três detalhes, com o caminho para o histórico completo

**Teste independente**: abrir o detalhe com e sem a permissão

### Testes da história de usuário 3

- [ ] T053 [P] [US3] ⏳ Teste de contrato de `history` em `getProperty` (cenários 3.1 e 3.2, FR-007): no máximo 5 itens, do mais novo ao mais antigo, com a permissão; campo ausente sem ela, fora do alcance, com o vínculo indisponível, na listagem e nas respostas de alteração, em org-tests/contract/test_property_history_field_contract.py — espera o merge do ADR-058
- [ ] T054 [P] [US3] Testes Jest do bloco e do detalhe da propriedade (cenários 3.1, 3.2 e 3.3, SC-002): até 5 itens, acesso ao histórico completo em 1 toque, vazio, só o cadastro, carregando, erro com o campo ausente e bloco oculto sem aviso e sem consulta, em mobile/features/history/__tests__/recent-history.test.js e mobile/features/properties/__tests__/property-details-screen.test.js
- [ ] T055 [P] [US3] ⏳ Testes Jest do bloco no setor (cenários 3.1, 3.2 e 3.3): consulta com `pageSize=5`, e nada aparece com a permissão só com escopo, em mobile/features/sectors/__tests__/sector-screens.test.js — espera o merge da SPEC-006
- [ ] T056 [P] [US3] ⏳ Testes Jest do bloco no cargo (cenários 3.1, 3.2 e 3.3), nas mesmas condições de T055, em mobile/features/job-titles/__tests__/job-title-screens.test.js — espera o merge da SPEC-007

### Implementação da história de usuário 3

- [ ] T057 [US3] ⏳ Devolver `history` em `getProperty`, só no alcance de quem consulta, em org/application/history_service.py, org/api/routes/properties.py e org/api/presenters.py (FR-006, D10) — espera o merge do ADR-058; depende de T040 e T042
- [ ] T058 [US3] Abrir os frames HIST 12.01 a 12.07 pelo MCP do Figma e criar o bloco em mobile/features/history/components/RecentHistory/index.jsx, com os estados carregando, vazio, preenchido e erro — depende de T047 e T048
- [ ] T059 [US3] Mostrar o bloco em mobile/app/properties/[id]/index.jsx com `history` do detalhe, e trocar o formato antigo em mobile/services/mocks/fixtures/properties-fixtures.js e mobile/services/properties/properties-service.mock.js, até T054 passar — depende de T045 e T058
- [ ] T060 [US3] ⏳ Mostrar o bloco em mobile/app/sectors/[id]/index.jsx com a primeira página da consulta, até T055 passar — espera o merge da SPEC-006; depende de T045, T046 e T058
- [ ] T061 [US3] ⏳ Mostrar o bloco em mobile/app/job-titles/[id]/index.jsx com a primeira página da consulta, até T056 passar — espera o merge da SPEC-007; depende de T045, T046 e T058
- [ ] T062 [US3] Conferir os três detalhes com os frames HIST 12.01 a 12.07 e registrar o resultado, tela por tela, no PR; o que esperar a SPEC-006 ou a SPEC-007 fica anotado — depende de T059

**Ponto de verificação**: com a permissão, o bloco leva ao histórico completo; sem ela, nada aparece

---

## Fase 6: História de usuário 4 - "Ver alterações" no conflito de edição (Prioridade: P3)

**Objetivo**: completar o conflito já entregue com erro, confirmação do descarte e destaque dos campos

**Teste independente**: provocar o conflito (HTTP 412) com duas edições simultâneas

### Testes da história de usuário 4

- [ ] T063 [P] [US4] Testes Jest na propriedade (cenários 4.1, 4.2 e 4.3): campos com o valor de quando abriu e o atual, inclusive depois de várias edições; erro ao carregar a versão atual com nova tentativa; sem autor nem data, sem exigir a permissão e sem chamar o histórico; descarte com confirmação; revisão com os campos destacados e envio com o `ETag` atual, em mobile/features/properties/__tests__/property-edit-conflict.test.js
- [ ] T064 [P] [US4] ⏳ Testes Jest no setor (cenários 4.1, 4.2 e 4.3), nas mesmas condições de T063, em mobile/features/sectors/__tests__/sector-edit-conflict.test.js — espera o merge da SPEC-006

### Implementação da história de usuário 4

- [ ] T065 [US4] Abrir os frames HIST 12.22 a 12.25 pelo MCP do Figma, comparar com o PROP 05.40 entregue pela SPEC-005 e anotar a diferença no PR; nesta história vale o HIST (D13)
- [ ] T066 [US4] Completar o conflito da propriedade em mobile/app/properties/[id]/edit.jsx, mobile/features/properties/property-dialogs.js e mobile/features/properties/components/PropertyChangesView/index.jsx: erro com nova tentativa, `DiscardChangesModal` no descarte e destaque dos campos em mobile/features/properties/components/PropertyEditForm, até T063 passar (FR-011 e FR-015) — depende de T065
- [ ] T067 [US4] ⏳ Completar o conflito do setor em mobile/app/sectors/[id]/edit.jsx e mobile/features/sectors/sector-dialogs.js, sobre a comparação da SPEC-006, até T064 passar — espera o merge da SPEC-006; depende de T065
- [ ] T068 [US4] Conferir as telas de conflito com os frames HIST 12.22 a 12.25 e registrar o resultado, tela por tela, no PR; o que esperar a SPEC-006 fica anotado — depende de T066

**Ponto de verificação**: nada da outra pessoa é sobrescrito, e a história funciona sem o histórico

---

## Fase 7: Acabamento e assuntos transversais

**Objetivo**: contrato e acervo em dia, e validação de ponta a ponta

- [ ] T069 [P] ⏳ Passar a `IMPLEMENTADO` as cinco operações de histórico em docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml, conferir se `getProperty` ainda tem outro ajuste pendente antes de mudar o dele, acrescentar o ADR-058 à lista de ADRs do contrato e rodar o lint do Redocly — espera o merge do ADR-058; depende de T042, T043 e T057
- [ ] T070 [P] Atualizar docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md: "Ver alterações" sem quem alterou e quando (4.3 e o critério correspondente), as pendências resolvidas e os frames do histórico (4.6)
- [ ] T071 [P] Resolver os PENDENTEs dos vínculos e do escopo em docs/03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md e docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md, com link para a spec e a SPEC-020
- [ ] T072 [P] ⏳ Documentar em services/org-api/README.md as variáveis `HISTORY_NAMES_TIMEOUT_SECONDS` e `HISTORY_EXPORT_MAX_ITEMS` e a regra de passar `history` em todo método de escrita novo, e em apps/mobile/README.md o serviço de histórico — espera o merge do ADR-058
- [ ] T073 ⏳ Rodar as verificações e o passo a passo do [quickstart.md](quickstart.md), abrir o CSV exportado numa planilha e conferir as telas no Android e no iOS, com o resultado no PR — espera os merges do ADR-058 e das SPEC-006, 007 e 010; depende das fases anteriores

---

## Dependências e ordem de execução

### Entre fases

- **Preparação (Fase 1)**: sem dependências.
- **Base (Fase 2)**: T003 e T004 começam já; T005 a T009 esperam o ADR-058.
- **US1 (Fase 3)**: depende da Base. T028 espera também a SPEC-010.
- **US2 (Fase 4)**: no `org-api`, depende da Base e se testa com itens inseridos pelo repositório, sem a US1. No aplicativo, T044 a T052 andam com mock e não esperam o ADR-058.
- **US3 (Fase 5)**: o bloco usa os componentes da US2 (T047 e T048); o campo `history` usa o serviço de T040.
- **US4 (Fase 6)**: independente das outras histórias e do ADR-058.
- **Acabamento (Fase 7)**: depois das histórias entregues.

### Tarefas que esperam de fora

| Espera | Tarefas |
| --- | --- |
| Merge do ADR-058 (#204) | T005 a T032, T034, T039, T040, T042, T043, T053, T057, T069, T072 e T073 |
| Merge da SPEC-010 (#189) | T028 e T073 |
| Merge da SPEC-006 | T055, T060, T064, T067 e T073 |
| Merge da SPEC-007 | T056, T061 e T073 |
| MCP do Figma conectado | T044, T052, T058, T062, T065 e T068 |
| Merge da SPEC-009 (#145) | O PR sair de rascunho (ADR-039, item 3) |

### Paralelismo

- **Agora, sem esperar nada:** T003 com T004, T033 com T041, T035 a T038, T045 a T047, T054 e T063, e a história 4 na propriedade.
- **Depois do ADR-058:** na US1, os testes T010 a T014 e T016 a T018 em paralelo; na implementação, T019, T021, T022, T023 e T026 mexem em repositórios diferentes.
- Com duas pessoas: uma no `org-api` (Fases 2 e 3), outra no aplicativo com mock (T044 em diante).

## Estratégia de implementação

1. **MVP:** Base e US1. O histórico não pode ser refeito depois; quanto antes gravar, melhor. Vale mesmo sem tela.
2. US2 no `org-api`, depois as telas.
3. US3 na propriedade; setor e cargo conforme a SPEC-006 e a SPEC-007 entrarem.
4. US4, que sai da spec e vira continuação se travar por mais de 3 dias úteis (DEC-069, q1).

## Cobertura dos cenários de aceite

| História | Cenário → tarefas de teste |
| --- | --- |
| 1 | 1.1 T010 e T016; 1.2 T011 e T016; 1.3 T010 e T011; 1.4 T010, T012, T013 e T016; 1.5 T014; 1.6 T016; 1.7 T017; 1.8 T018; 1.9 T011, T013, T016 e T028 |
| 2 | 2.1 T029, T032 e T035 a T037; 2.2 T029, T032 e T035 a T037; 2.3 T029, T036 e T037; 2.4 T030 e T037; 2.5 T031; 2.6 T032 a T035 e T038; 2.7 T030 |
| 3 | 3.1 T053 a T056; 3.2 T053 a T056; 3.3 T054 a T056 |
| 4 | 4.1, 4.2 e 4.3 T063 e T064 |

## Observações

- Confirme que os testes falham antes de implementar.
- Faça commit a cada tarefa ou grupo lógico de tarefas.
- Nenhum método de escrita novo entra sem `history`: quem não grava passa `NO_HISTORY` e diz por quê.
- Dúvida de regra ou de desenho vai ao Tech Lead como proposta de ajuste do `plan.md`.
