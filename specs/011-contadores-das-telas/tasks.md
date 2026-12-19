---
description: "Lista de tarefas da SPEC-011 — Contadores e dados agregados das telas"
---

# Tarefas: Contadores e dados agregados das telas

**Entrada**: documentos de desenho em `specs/011-contadores-das-telas/`

**Tarefa no Suricato**: SPEC-011. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md) e os dois contratos, já alterados nesta branch.

**Testes**: cada cenário de aceite tem ao menos uma tarefa de teste, citada pelo número do cenário. Sem migração nesta spec.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo
- **[História]**: US1 a US5, como no `spec.md`
- `OA` = `services/org-api`; `UA` = `services/users-api`; `APP` = `apps/mobile/src`.

---

## Fase 1: Preparação

- [X] T001 [P] Regenerar os mocks dos contratos de Usuários e de Estrutura em `infra/compose/mocks/` (ADR-021)
- [X] T002 [P] Acrescentar os campos e a operação nova às fachadas e aos mocks de propriedades, cargos, setores e vínculos em `apps/mobile/src/services/`

---

## Fase 2: Base (bloqueia todas as histórias)

**⚠️ CRÍTICO**: nenhuma história começa antes desta fase.

- [X] T003 `countJobTitleUserLinks` (até 100 cargos, `sectorId` opcional, `FORBIDDEN` com escopo `property`) em `services/users-api/src/users_api/application/job_title_link_count_queries.py` e na rota de `api/routes.py`, só para o token de `estrutura-organizacional`
- [X] T004 [P] `listPropertyUserPreviews` (até 100 propriedades, `limit` 3, só colaboradores com nome, escopo de `users.users.read` sem `FORBIDDEN` para fora do alcance) em `application/property_user_preview_queries.py` e `api/routes.py`
- [X] T005 [P] `listJobTitleUserPreviews` (sem convidados, `totalCount` omitido com escopo `property`) em `application/job_title_link_count_queries.py` e `api/routes.py`
- [X] T006 Testes de contrato das três rotas (inclusive serviço não autorizado, convidado fora das contagens e das prévias) em `services/users-api/tests/contract/test_link_counts_and_previews_contract.py`, e de integração da consulta em `tests/integration/test_link_counts_and_previews.py`
- [X] T007 As três chamadas no cliente `services/org-api/src/org_api/infrastructure/clients/users_api_collaborator_counter.py` (timeout, retentativa em leitura, circuit breaker, lotes de 100), traduzindo 503, timeout e 404 em indisponível e 403 de escopo em fora do alcance (D3 e D8)
- [X] T008 Testes unitários da regra de representação (`null`, omitido, nunca 0) e do cliente em `services/org-api/tests/unit/test_aggregate_representation.py`

**Ponto de verificação**: o `org-api` obtém as contagens e distingue indisponível de fora do alcance.

---

## Fase 3: História 1 — Números de cargos na lista e no detalhe (P1) 🎯 MVP

**Teste independente**: abrir a lista e o detalhe de cargos e conferir os números com os cadastros.

### Testes

- [X] T009 [US1] Integração de 1.1, 1.2 (inclusive mais de 100 cargos), 1.4, 1.5 e 1.6 em `services/org-api/tests/integration/test_job_title_counts.py`
- [X] T010 [P] [US1] Contrato de `listJobTitles` (1.1 e 1.3) e `getJobTitle` (1.4, 1.5 e 1.6) em `services/org-api/tests/contract/test_job_title_counts_contract.py`
- [X] T011 [P] [US1] App: indicadores, "N vinculados" e "Nenhum vinculado" (1.3), resumo, prévia com **Ver todos (N)** e sem número ou sem seção (1.5 e 1.6) em `apps/mobile/src/features/job-titles/__tests__/job-title-counts.test.js`

### Implementação

- [X] T012 [US1] `indicators` (soma sobre o resultado filtrado, sem paginação) e `collaboratorsCount` por item em `services/org-api/src/org_api/application/job_title_service.py` e nos apresentadores
- [X] T013 [US1] `propertiesCount` e `linkedUsers` em `getJobTitle`, com o nome da propriedade do banco de Estrutura, em `job_title_service.py` e `api/job_title_presenters.py`
- [X] T014 [US1] Indicadores, "N vinculados", "Resumo do cargo" e "Colaboradores vinculados" em `apps/mobile/src/features/job-titles/components/` e nas telas de cargos; **Ver todos** abre a lista de usuários filtrada pelo cargo
- [x] T015 [US1] **Conferência com o Figma**: CARG 11.01 e 11.03 pelo MCP, com o resultado no PR; a seção sem colaborador não tem frame (pedido à UX/UI). Conferido no emulador Android em 2026-12-19 (Expo Go, modo API).

---

## Fase 4: História 2 — Cargos e responsáveis do setor em cada hotel (P1)

**Teste independente**: setor em vários hotéis, com responsáveis e cargos ocupados.

### Testes

- [X] T016 [US2] Integração de 2.1, 2.2, 2.3, 2.4, 2.5 e 2.6 (inclusive escopo `property`, sem principal e propriedade sem colaborador com "Equipe" 0) em `services/org-api/tests/integration/test_sector_property_management.py`
- [X] T017 [P] [US2] Contrato de `listSectorPropertyManagement` e de `getSectorJobTitles` em `services/org-api/tests/contract/test_sector_counts_contract.py`
- [X] T018 [P] [US2] App: quantidade por cargo, card da unidade, busca, filtros, vazio, sem resultados e "Mostrar mais" em `apps/mobile/src/features/sectors/__tests__/sector-management.test.js`

### Implementação

- [X] T019 [US2] `collaboratorsCount` por cargo do setor (`sectorId`) em `services/org-api/src/org_api/application/sector_job_title_service.py`; a resposta do `PUT` não traz o número
- [X] T020 [US2] "Gestão por unidade" (os cinco passos de D7) em `application/sector_property_management_service.py`
- [X] T021 [US2] Rota `GET /sectors/{id}/property-management` em `services/org-api/src/org_api/api/routes/sectors.py`, com parâmetros estritos (ADR-011)
- [X] T022 [US2] "Cargos do setor" e o bloco "Gestão por unidade" em `apps/mobile/src/features/sectors/components/`
- [x] T023 [US2] **Conferência com o Figma**: SET 11.01 pelo MCP, com o resultado no PR; busca, filtros e estados sem frame seguem a lista de propriedades (DEC-067 q3). Conferido no emulador Android em 2026-12-19 (Expo Go, modo API). "Presente em" e o bloco de inativar, que o frame não desenha, ficaram depois de "Cargos do setor" (pedido à UX/UI).

---

## Fase 5: História 4 — Número que não pode ser mostrado (P1)

**Teste independente**: Usuários fora e escopo só de propriedade, em cada tela.

- [X] T024 [US4] Integração de 4.1, 4.3, 4.4, 4.5 e 4.6, com o `users-api` fora (e antigo, 404) e com escopo `property`, nas telas de cargos e setores, em `services/org-api/tests/integration/test_aggregates_unavailable.py`
- [X] T025 [US4] Integração de 4.2 (`collaboratorsCount` `null` na lista de propriedades) em `services/org-api/tests/integration/test_property_counts_unavailable.py`
- [X] T026 [P] [US4] App: "indisponível" nunca como zero, avisos de CARG 11.02, 11.04 e SET 11.02, **Tentar novamente** e número omitido sem aviso, em `apps/mobile/src/features/job-titles/__tests__/unavailable.test.js` e `features/sectors/__tests__/unavailable.test.js`
- [X] T027 [US4] Esses estados nos componentes das histórias 1 e 2
- [x] T028 [US4] **Conferência com o Figma**: CARG 11.02, 11.04 e SET 11.02, com o resultado no PR. Conferido no emulador Android em 2026-12-19 (Expo Go, modo API), com o `users-api` parado.

---

## Fase 6: História 5 — Avatares no card da propriedade (P2)

- [X] T029 [US5] Integração de 5.2 e 5.3 e contrato de 5.1 (`collaboratorPreviews` só em `listProperties`, uma chamada por página) em `services/org-api/tests/integration/test_property_previews.py` e `tests/contract/test_property_previews_contract.py`
- [X] T030 [P] [US5] App: iniciais e "N colaboradores" (5.1), "Nenhum colaborador" (5.2) e sem avatar sem permissão (5.3) em `apps/mobile/src/features/properties/__tests__/property-card-collaborators.test.js`
- [X] T031 [US5] `collaboratorPreviews` em `services/org-api/src/org_api/application/property_service.py` e `api/presenters.py`
- [X] T032 [US5] Avatares e estados do card em `apps/mobile/src/features/properties/components/`
- [x] T033 [US5] **Conferência com o Figma**: PROP 11.01 a 11.03, com o resultado no PR. Conferido no emulador Android em 2026-12-19 (Expo Go, modo API). O frame desenha a lista num cartão só, e o app mantém os cartões separados (pedido à UX/UI).

---

## Fase 7: História 3 — Propriedades por tipo em Vínculos (P2)

**⚠️ Espera o merge da SPEC-008**, menos T034 a T036.

- [X] T034 [US3] `propertiesCount` (ativas e inativas, omitido com escopo `property`, só no `GET`) em `services/org-api/src/org_api/application/property_type_sector_service.py` e `api/property_type_presenters.py`
- [X] T035 [US3] Integração e contrato de 3.1 (DEC-067 q1, com o `users-api` fora) em `services/org-api/tests/integration/test_property_type_counts.py`
- [X] T036 [P] [US3] Conferir que `replacePropertyTypeSectors` não devolve o campo, em `services/org-api/tests/contract/test_property_type_counts_contract.py`
- [X] T037 [US3] **Depois da SPEC-008**: quantidade na escolha do tipo e no aviso de alcance, com e sem o número (3.1 e 3.2), em `apps/mobile/src/features/links/`, com teste em `features/links/__tests__/property-type-counts.test.js`
- [x] T038 [US3] **Depois da SPEC-008**: **Conferência com o Figma** de VINC 11.01, 11.02 e 11.04, com o resultado no PR. Conferido no emulador Android em 2026-12-19 (Expo Go, modo API); o 11.04 foi visto retirando a quantidade da resposta por um proxy local.

---

## Fase 8: Acabamento

- [x] T039 [P] Conferir FR-007: nenhuma tela mostra dado fora do MVP nem reserva espaço para ele (SC-005), na conferência com o Figma, com o resultado no PR. Conferido no emulador Android em 2026-12-19 (Expo Go, modo API). A tabela da spec não marca nenhum dado como fora do MVP.
- [X] T040 [P] Atualizar os `README.md` de `org-api` e `users-api` e `apps/mobile/docs/architecture.md`
- [X] T041 Conferir SC-004 por amostra e SC-002 (sem consulta por item: número de chamadas a Usuários por página, teste em `services/org-api/tests/integration/test_aggregate_calls.py`)
- [x] T042 Rodar `ruff` e `pytest` dos dois serviços, as verificações do app, o lint dos contratos e o `quickstart.md`, com o resultado no PR. Feito, inclusive o `quickstart.md` com os serviços no ar e a integração do `users-api` contra um PostgreSQL. Os erros que o lint ainda aponta no contrato de Usuários vêm da `dev`.

---

## Dependências e ordem

- Fase 1 → Fase 2 → US1 → US2 → US4 → US5 → US3 → Acabamento.
- T003 a T005 antes de T007. US4 usa os componentes de US1 e US2.
- Se a SPEC-008 demorar mais de 3 dias úteis depois do resto pronto, a história 3 sai para uma spec de continuação, com aprovação do papel de PO (AGENTS.md, regra 9 de Spec-Driven Development).

## Paralelismo

- Fase 2: T004 e T005. US1: T010 e T011. US2: T017 e T018.

## Estratégia

MVP: Fases 1 a 3. Depois US2 e US4; US5 e US3 são P2.
