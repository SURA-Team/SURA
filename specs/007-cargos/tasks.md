# Tarefas: Cargos — lista, cadastro, detalhe e inativação

**Entrada**: documentos de desenho em `specs/007-cargos/`

**Tarefa no Suricato**: SPEC-007 — Cargos: lista, cadastro, detalhe e inativação. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md) e [quickstart.md](quickstart.md)

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada como "cenário N" na tarefa. Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente. "Dn" é a decisão de mesmo número da [pesquisa](research.md).

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US4)
- **Texto provisório (UX/UI, item N)** (todos respondidos na DEC-031 em 2026-12-03; o texto do código segue a resposta): a tarefa usa o texto ou a apresentação recomendados no plano, marcados no código com um comentário `PENDENTE` que cita o item N da lista numerada de "Pendências" do [plano](plan.md), igual à numeração do pedido enviado à PO e UX/UI. Quando a resposta chegar, troca-se só o texto ou o detalhe visual
- **Depende da SPEC-0NN**: a tarefa só pode ser concluída depois do merge daquela spec na `dev` e de um novo merge da `dev` nesta branch
- **Depende da PO, item N**: a tarefa espera a resposta da PO ao item N de "Pendências" do plano, que altera o `spec.md` antes de ela começar
- Em cada história, as tarefas que podem dar retrabalho com a resposta da PO ou da UX/UI ficam na seção "Por último", depois do resto da história

## Convenções de caminho

- **Serviço**: `services/org-api/src/org_api/` e `services/org-api/tests/`
- **Aplicativo**: `apps/mobile/src/`
- **Contrato**: `docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml`, já alterado no commit do plano

---

## Fase 1: Preparação

**Objetivo**: partir de uma base verde e conhecida

- [X] T001 Conferir que a branch `docs/SPEC-007-cargos` está em dia com a `dev` e registrar a linha de base rodando, na raiz, `python -m ruff check services/org-api/src services/org-api/tests` e `python -m pytest services/org-api` e, em `apps/mobile/`, `npm test`, `npm run lint` e `npx tsc --noEmit`; anotar na descrição do PR qualquer falha que já exista antes da mudança. Se a SPEC-006 já tiver recebido merge, confirmar que `services/org-api/src/org_api/domain/status_filter.py` e as propriedades opcionais do `ReviewStepForm` existem, para reaproveitá-los em T007 e T027

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: o `org-api` aceita `status=all` na lista e devolve `updatedAt` em cada cargo (D1 e D2), e o mock e o serviço do aplicativo montam as requisições como o contrato pede, porque a lista (US1) e o detalhe (US3) dependem disso e todas as histórias são testadas no modo de mock (ADR-021)

**⚠️ CRÍTICO**: as histórias US1 e US3 não começam antes de esta fase terminar; US2 e US4 podem começar junto com ela

### Testes da base ⚠️

> Escreva estes testes primeiro e confirme que falham antes da implementação

- [X] T002 [P] Teste unitário da tradução do filtro para cargos em services/org-api/tests/unit/test_JobTitleServiceList.py: omitido e `active` → só ativos; `inactive` → só inativos; `all` → sem filtro de situação, somado a `search`, `sectorType` e `descendantOf` (data-model.md, 1.1 Filtro de situação.status); se T007 criar o módulo, também em services/org-api/tests/unit/test_StatusFilter.py
- [X] T003 [P] Teste unitário do presenter em services/org-api/tests/unit/test_JobTitlePresenters.py: `present_job_title` devolve `updatedAt` em ISO 8601 UTC com `Z`, igual a `created_at` no cargo recém-criado (data-model.md, 1.2 updatedAt no JobTitle.updatedAt)
- [X] T004 [P] Testes de contrato em services/org-api/tests/contract/test_job_titles_contract.py: `status=all` devolve ativos e inativos, com `totalItems` dos dois; sem `status`, só ativos; `status=todos` responde 400 `VALIDATION_ERROR` com `details.field: "status"`; `updatedAt` aparece em `listJobTitles`, `createJobTitle` e `getJobTitle` e muda depois de `updateJobTitle` (data-model.md, 1.1 Filtro de situação.status e 1.2 updatedAt no JobTitle.updatedAt; caso de borda dos parâmetros inválidos); em services/org-api/tests/contract/test_job_titles_lifecycle_contract.py, `updatedAt` muda na inativação; em services/org-api/tests/contract/test_job_title_tree_contract.py, muda na troca do cargo superior
- [X] T005 [P] Teste de integração em services/org-api/tests/integration/test_PostgresJobTitleTree.py ou num arquivo novo services/org-api/tests/integration/test_PostgresJobTitleSearch.py: `status=all` devolve ativos e inativos no PostgreSQL, com `totalItems` dos dois, e `updated_at` lido é o gravado (D1 e D2)
- [X] T006 [P] Testes do mock e do serviço do aplicativo: em apps/mobile/src/services/__tests__/job-titles-service.test.js, o mock aceita `status=all` (ativos e inativos), `active` e `inactive`, sem `status` devolve só ativos e cada cargo traz `updatedAt`, atualizado a cada alteração; em apps/mobile/src/services/__tests__/job-titles-service.api.test.js (arquivo novo, no padrão de apps/mobile/src/services/__tests__/sectors-service.api.test.js), `listJobTitles` envia `status` quando informado, `search` só quando não vazio, `sortBy=name`, `sortOrder`, `page` e `pageSize` (data-model.md, 2.1 Estado da lista de cargos.filters.status, 2.1 Estado da lista de cargos.loadedPages; contracts/regras-do-aplicativo.md, seção 6)

### Implementação da base

- [X] T007 Usar o enum `StatusFilter` (`all`, `active`, `inactive`) de services/org-api/src/org_api/domain/status_filter.py, criado pela SPEC-006; se ela ainda não tiver recebido merge, criar o módulo com o mesmo nome, os mesmos valores e uma função que traduz o filtro para o conjunto de situações do enum recebido como parâmetro, para servir a `SectorStatus` e a `JobTitleStatus`. Se a SPEC-006 tiver recebido merge com a tradução só para `SectorStatus`, generalizá-la do mesmo modo e ajustar a chamada de services/org-api/src/org_api/application/sector_service.py, sem mudar o comportamento de setores (D1; plano, conflito 1; data-model.md, 1.1 Filtro de situação.status)
- [X] T008 Trocar o tipo de `status` de `JobTitleListQuery` por `StatusFilter` em services/org-api/src/org_api/api/schemas/job_title.py, mantendo `extra="forbid"` (D1, ADR-011; depende de T007)
- [X] T009 Fazer `JobTitleQuery.status` ser um conjunto de situações (vazio = sem filtro) em services/org-api/src/org_api/application/ports/job_title_repository.py e aplicá-lo na página e na contagem em services/org-api/src/org_api/infrastructure/repositories/postgres_job_title_repository.py e services/org-api/src/org_api/infrastructure/repositories/in_memory_job_title_repository.py, ajustando services/org-api/tests/unit/test_PostgresJobTitleRepository.py e services/org-api/tests/unit/test_InMemoryJobTitleRepository.py (D1; depende de T007)
- [X] T010 Em services/org-api/src/org_api/application/job_title_service.py, `list` traduz o `StatusFilter` antes de montar a `JobTitleQuery`, inclusive na consulta repetida da última página; sem `status`, continua só com ativos; atualizar a docstring (D1; data-model.md, 1.1 Filtro de situação.status; depende de T008 e T009)
- [X] T011 [P] Acrescentar `updatedAt` a `present_job_title` em services/org-api/src/org_api/api/job_title_presenters.py, a partir de `JobTitle.updated_at`, em UTC, no formato ISO 8601 com `Z` (D2; data-model.md, 1.2 updatedAt no JobTitle.updatedAt)
- [X] T012 [P] No mock do aplicativo, aceitar `status=all` em `listJobTitles` e gravar `updatedAt` no cadastro e em cada alteração, em apps/mobile/src/services/job-titles/job-titles-service.mock.js, apps/mobile/src/services/mocks/job-titles-store.js e apps/mobile/src/services/mocks/fixtures/job-titles-fixtures.js (D1 e D2; data-model.md, 2.4 Fixtures do mock)
- [X] T013 [P] Em apps/mobile/src/services/job-titles/job-titles-service.api.js, `listJobTitles` passa a aceitar `sortBy` e envia `status` sempre que quem chama o informa, sem valor padrão no serviço (a tela de cargos sempre o informa; Vínculos não, e continua sem `status`, como verifica T018); atualizar o comentário de `listJobTitles` (D1 e D5; data-model.md, 2.1 Estado da lista de cargos.search e 2.1 Estado da lista de cargos.filters.status)

**Ponto de verificação**: T002 a T006 verdes; a lista abre no modo API com `status=all`, e `getJobTitle` traz `updatedAt`

---

## Fase 3: História de usuário 1 - Consultar o catálogo de cargos (Prioridade: P1) 🎯 MVP

**Objetivo**: a lista segue CARG 01 a 01.9: carga de 10 em 10 com "Mostrar mais", filtro de situação com "Todas", estados, barra fixa e sem conexão (D5 a D8)

**Teste independente**: no modo de mock, abrir a lista e usar busca, filtro e "Mostrar mais"; repetir sem permissão, sem cargos, com erro e sem conexão

### Testes da história de usuário 1 ⚠️

- [X] T014 [P] [US1] Testes dos textos de carga em apps/mobile/src/features/job-titles/__tests__/job-title-list-pages.test.js (arquivo novo): "Mostrar mais 10", "Mostrar mais 3" e o botão some na última página; "Mostrando X de Y cargos" acumulado e no singular (cenário 2; contracts/regras-do-aplicativo.md, seção 1)
- [X] T015 [P] [US1] Testes do filtro em apps/mobile/src/features/job-titles/__tests__/job-title-list-filters.test.js (arquivo novo): "Situação" com Todas (`all`, padrão), Ativas (`active`) e Inativas (`inactive`); nenhum outro campo no painel; chip só com Ativas ou Inativas; "Limpar" volta a `status=all`; "Ver N cargos", "Ver 1 cargo" e "Ver cargos" na falha (cenário 3; FR-006; contracts/regras-do-aplicativo.md, seção 1)
- [X] T016 [P] [US1] Teste da tela de lista em apps/mobile/src/features/job-titles/__tests__/job-title-list-screen.test.js (arquivo novo), no modo de mock: primeira chamada com `status=all`, `sortBy=name`, `sortOrder=asc`, página 1 e 10 itens, em ordem A–Z, sem nenhum texto `CAR-` nem setor (cenário 1); "Mostrar mais" acrescenta itens sem repetir e atualiza "Mostrando X de Y cargos", e a falha da próxima página mantém os itens (cenário 2; caso de borda da lista que muda entre as páginas); "Ver N cargos" muda a cada escolha e a lista só muda ao tocar, com chip e **Limpar filtros** (cenário 3); busca sem correspondência com **Limpar busca** (cenário 4); erro com **Tentar novamente**, que pede a lista de novo (cenário 5); sem `structures.jobTitles.read`, o aviso com **Voltar ao início** (cenário 6); nenhum card com quantidade de colaboradores e nenhuma área de indicadores (cenário 7); **Adicionar cargo** na barra fixa só com `JOB_TITLE_FORM_PERMISSIONS`, e dentro do cartão no estado vazio (cenário 7 da história 2); falha de rede mostra o estado offline e mantém a busca (estado offline); abrir a lista, buscar e filtrar não chamam o serviço de usuários (SC-006)
- [X] T017 [P] [US1] Teste do card em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js: cargo com `code` e nome de 120 caracteres com emoji mostra nome em até duas linhas, badge com texto e descrição, sem `CAR-` (FR-002 e FR-022; caso de borda do nome longo; contracts/regras-do-aplicativo.md, seção 2)
- [X] T018 [P] [US1] Teste de Vínculos em apps/mobile/src/features/links/__tests__/link-screens.test.js: a lista de Vínculos → Cargos continua sem `status` na primeira chamada e sem a opção "Todas" (D6; contracts/regras-do-aplicativo.md, seção 1)

### Implementação da história de usuário 1

- [X] T019 [P] [US1] Criar apps/mobile/src/features/job-titles/job-title-list-pages.js com `formatLoadedSummary` e `formatLoadMoreLabel` de cargos, importando `PROPERTY_LIST_PAGE_SIZE`, `mergePropertyPages` e `hasMoreProperties` de apps/mobile/src/features/properties/property-list-pages.js, sem movê-los (D5)
- [X] T020 [P] [US1] Criar apps/mobile/src/features/job-titles/job-title-list-filters.js com a definição de "Situação" (Todas, Ativas e Inativas, padrão `all`), os filtros vazios e a montagem dos chips, tirando de apps/mobile/src/app/job-titles/index.jsx o `STATUS_FIELD`, `EMPTY_FILTERS`, `buildChips` e o comentário `PENDENTE` do filtro "Setor" (D6; data-model.md, 2.1 Estado da lista de cargos.filters.status)
- [X] T021 [US1] Em apps/mobile/src/app/job-titles/index.jsx, trocar `Pagination` e `PAGE_SIZE = 6` pelo carregamento acumulado de 10 em 10 com "Mostrar mais" e "Mostrando X de Y cargos", sempre com `sortBy=name` e `sortOrder=asc`, com o estado do botão durante a carga e na falha igual ao da lista de propriedades e o anúncio do carregamento a tecnologias assistivas (D5 e D14; data-model.md, 2.1 Estado da lista de cargos.loadedPages e 2.1 Estado da lista de cargos.ordem; depende de T019)
- [X] T022 [US1] Em apps/mobile/src/app/job-titles/index.jsx, ligar o painel à definição de T020, com `status` sempre enviado, "Ver N cargos" pelo `totalItems` de `listJobTitles` com `pageSize=1` a cada escolha, "Ver cargos" na falha, "Limpar", chips e **Limpar filtros** (D6; data-model.md, 2.1 Estado da lista de cargos.filters.status; depende de T020)
- [X] T023 [US1] Mover **Adicionar cargo** para a barra fixa no rodapé, só com `JOB_TITLE_FORM_PERMISSIONS`, no padrão de apps/mobile/src/app/properties/index.jsx, mantendo a ação dentro do cartão no estado vazio, em apps/mobile/src/app/job-titles/index.jsx (D5)
- [X] T024 [P] [US1] Atualizar o comentário de apps/mobile/src/features/job-titles/components/JobTitleCard/index.jsx para citar a SPEC-011 no lugar de "o Serviço de Usuários ainda não tem a contagem", sem mudar o que o card mostra (D7)

### Por último na história 1 (pode dar retrabalho)

- [X] T025 [US1] Tratar `NETWORK_ERROR` e `REQUEST_TIMEOUT` como estado offline na lista, com `StateCard`, ícone `offline` e **Tentar novamente**, mantendo a busca, no padrão de apps/mobile/src/features/users/components/LoadStates/index.jsx, em apps/mobile/src/app/job-titles/index.jsx; se a SPEC-006 já tiver recebido merge, usar a constante e a função de classificação do erro que ela criou — **texto provisório (UX/UI, item 6)** (D8)
- [ ] T058 [US1] Conferir as telas da história de usuário 1 com os frames do spec.md (CARG 01, CARG 01.1, CARG 01.2, CARG 01.3, CARG 01.4, CARG 01.5, CARG 01.6, CARG 01.7, CARG 01.8, CARG 01.9) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 1 funciona sozinha; T014 a T017 e T018 verdes

---

## Fase 4: História de usuário 2 - Cadastrar um cargo (Prioridade: P1)

**Objetivo**: o cadastro segue CARG 02.1 a 02.8: duas etapas com o tempo estimado, barra fixa, as três ações da conclusão, sem conexão e, depois da SPEC-014, o rascunho (D8 a D10)

**Teste independente**: no modo de mock, cadastrar um cargo com nome inédito e um perfil, ver a conclusão com as três ações, tentar um nome repetido e simular a falha dos perfis

### Testes da história de usuário 2 ⚠️

- [X] T026 [P] [US2] Testes do cadastro em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js: "Etapa 1 de 2 · cerca de 1 min" e "Etapa 2 de 2 · cerca de 1 min", com a barra fixa (FR-007); nome vazio ou só com espaços bloqueia o avanço com o campo indicado (cenário 1); sem perfil não avança, e `admin` não é oferecido (cenário 2); "Enviando…" sem segundo envio, cargo criado, perfis gravados e "Cargo cadastrado" com **Ver cargo**, **Voltar à lista** e **Cadastrar outro cargo**, sem setor nem código, e **Cadastrar outro cargo** reabre o formulário vazio (cenário 3); `JOB_TITLE_ALREADY_EXISTS` mostra "Já existe um cargo com este nome no SURA." no campo Nome, sem chamar `replaceJobTitleRoles` (cenário 4; caso de borda dos cadastros simultâneos); falha de `replaceJobTitleRoles`, inclusive `NETWORK_ERROR`, mostra "Perfis não gravados" com **Ir para Vínculos** (cenário 5; caso de borda da conexão perdida); sem as permissões, o aviso de sem permissão, e `FORBIDDEN` do servidor mostra CARG 07.1 (cenário 7); falha de rede em `createJobTitle` mostra o aviso de sem conexão e mantém o preenchido (estado offline); sem rascunho, **Cancelar** com alterações pede confirmação do descarte (D9) (contracts/regras-do-aplicativo.md, seção 3)
- [X] T027 [P] [US2] Se a SPEC-006 já tiver recebido merge com a T027 dela, que afirma que o cadastro de cargo não mostra texto de progresso nem barra fixa, trocar esse teste em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js pelo de T026; se esta spec chegar antes, acrescentar ao `ReviewStepForm` as duas propriedades opcionais, no desenho do D12 da SPEC-006, em apps/mobile/src/components/ui/ReviewStepForm/index.jsx, com o teste em apps/mobile/src/components/ui/__tests__/review-step-form.test.js (arquivo novo): sem as propriedades, o componente se comporta como hoje (D9; plano, conflito 2)
- [X] T028 [P] [US2] Teste do cadastro aberto por Vínculos em apps/mobile/src/features/links/__tests__/link-screens.test.js: **Adicionar cargo** de Vínculos → Cargos e de Vínculos → Setores abre `/job-titles/new`, o mesmo formulário, sem campo de setor (cenário 8; FR-012)

### Implementação da história de usuário 2

- [X] T029 [P] [US2] Em apps/mobile/src/features/job-titles/job-title-dialogs.js, acrescentar a `jobTitleCreatedDialog` a ação **Cadastrar outro cargo** pelo `tertiaryAction` do `AppModal`, no padrão de apps/mobile/src/features/properties/property-dialogs.js, mantendo o texto da seção 3.3 das Mensagens (D9)
- [X] T030 [US2] Em apps/mobile/src/app/job-titles/new.jsx, passar "Etapa X de 2 · cerca de 1 min" e a barra fixa ao `ReviewStepForm` e ligar **Cadastrar outro cargo**, com a chave do formulário renovada, como em apps/mobile/src/app/properties/new.jsx (D9; depende de T027 e T029)
- [X] T031 [US2] Em apps/mobile/src/app/job-titles/new.jsx, tratar `NETWORK_ERROR` e `REQUEST_TIMEOUT` em `createJobTitle` com o aviso de sem conexão, sem sair do formulário, e no carregamento das permissões e dos perfis com o estado offline; a falha de rede em `replaceJobTitleRoles` continua no pop-up "Perfis não gravados" — **texto provisório (UX/UI, item 6)** (D8)

### Por último na história 2 (depende de outra spec)

- [ ] T032 [US2] **Depende da SPEC-014.** Ligar o cadastro de cargo ao mecanismo de rascunho da SPEC-014 em apps/mobile/src/app/job-titles/new.jsx, com nome, perfis e descrição: "Rascunho salvo" ao sair de um campo preenchido, "Continuar de onde parou?" ao reabrir e **Cancelar** sem pop-up de descarte, mantendo o rascunho; acrescentar em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js os testes do selo e da volta ao cadastro (cenário 6; FR-007) (D10). Se o resto da spec estiver pronto e a SPEC-014 não tiver recebido merge há mais de 3 dias úteis, o cenário 6 sai para uma spec de continuação, com a aprovação de quem responde pelo papel de PO
- [ ] T059 [US2] Conferir as telas da história de usuário 2 com os frames do spec.md (CARG 02.1, CARG 02.2, CARG 02.5, CARG 02.6, CARG 02.7, CARG 02.8, CARG 07.1, VINC 07.3, VINC 07.4) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 2 funciona sozinha, menos o rascunho; T026 a T028 verdes

---

## Fase 5: História de usuário 3 - Ver o detalhe do cargo (Prioridade: P2)

**Objetivo**: o detalhe mostra a descrição e a data da última atualização em "Sobre o cargo" e um bloco de ações no fim, sem setor, código nem colaboradores; a reativação segue a resposta da PO (D11 e D13)

**Teste independente**: no modo de mock, abrir um cargo ativo e um inativo, com e sem descrição, com e sem a permissão de edição

### Testes da história de usuário 3 ⚠️

- [X] T033 [P] [US3] Testes da apresentação em apps/mobile/src/features/job-titles/__tests__/job-title-presentation.test.js (arquivo novo): "Atualizado em DD/MM/AAAA" a partir de `updatedAt`, no fuso do aparelho; sem `updatedAt`, nada (data-model.md, 2.2 Detalhe do cargo.updatedAt)
- [X] T034 [P] [US3] Testes do detalhe em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js: cargo ativo com nome, badge, descrição e "Atualizado em", sem `CAR-`, setor nem "Propriedades" (cenário 1, menos o histórico); nenhuma seção de colaboradores vinculados e nenhuma chamada ao serviço de usuários (cenário 2; SC-006); cargo inativo com badge inativo e sem **Inativar cargo** (cenário 3); sem `structures.jobTitles.update`, sem o bloco de ações e sem **Editar cargo** (cenário 4); cargo sem descrição não mostra linha vazia (estado vazio); `JOB_TITLE_NOT_FOUND` com **Voltar à lista**, erro com **Tentar novamente** e falha de rede com o estado offline (estados de erro e offline); com a permissão e cargo ativo, bloco no fim com **Editar cargo**, **Inativar cargo** e a explicação do efeito; nenhuma ação de excluir, com ou sem permissão (FR-019) (contracts/regras-do-aplicativo.md, seção 4)

### Implementação da história de usuário 3

- [X] T035 [P] [US3] Criar em apps/mobile/src/features/job-titles/job-title-presentation.js a formatação da data da última atualização a partir de `updatedAt` (D11; data-model.md, 2.2 Detalhe do cargo.updatedAt)
- [X] T036 [US3] Em apps/mobile/src/app/job-titles/[id]/index.jsx, deixar o cartão de resumo só com nome e badge; em "Sobre o cargo", mostrar a descrição só quando houver e a data de T035, e tirar a linha "Situação"; deixar, depois de "Sobre o cargo", o ponto em que a SPEC-012 encaixa o "Histórico recente" (D4 e D11; data-model.md, 2.2 Detalhe do cargo.name, 2.2 Detalhe do cargo.status e 2.2 Detalhe do cargo.description; depende de T035)
- [X] T037 [US3] Tratar `NETWORK_ERROR` e `REQUEST_TIMEOUT` no carregamento do detalhe com o estado offline e **Tentar novamente**, em apps/mobile/src/app/job-titles/[id]/index.jsx — **texto provisório (UX/UI, item 6)** (D8)

### Por último na história 3 (pode dar retrabalho)

- [X] T038 [US3] Tirar as ações do cartão de resumo e criar o bloco de ações no fim do detalhe, só com `structures.jobTitles.update`: **Editar cargo** sempre e, no cargo ativo, **Inativar cargo** com a explicação do efeito, em apps/mobile/src/app/job-titles/[id]/index.jsx — **texto provisório (UX/UI, item 5)** (D11; data-model.md, 2.2 Detalhe do cargo.status)
- [X] T039 [US3] Colocar **Reativar cargo** no bloco de ações do cargo inativo, só com `structures.jobTitles.update`, em apps/mobile/src/app/job-titles/[id]/index.jsx, com os testes de reativação de apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js passando (D13; DEC-030 q1 manteve a reativação; depende de T038)
- [ ] T040 [US3] **Depende da SPEC-012** (DEC-030 q2). Verificação manual, depois do merge da SPEC-012: o detalhe mostra o "Histórico recente" para quem tem `structures.history.read` sem escopo (cenário 1, parte do histórico; D4), conforme o [guia de validação](quickstart.md); resultado na descrição do PR
- [ ] T060 [US3] Conferir as telas da história de usuário 3 com os frames do spec.md (CARG 03, CARG 07) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 3 funciona sozinha; T033 e T034 verdes; T040 depois da SPEC-012

---

## Fase 6: História de usuário 4 - Inativar um cargo (Prioridade: P2)

**Objetivo**: a inativação usa os botões da spec, o bloqueio só por ocupantes com os complementos de `details.effects` e **Ver colaboradores**, e trata 503, cargo já inativo e sem conexão; o mock segue o contrato (D12)

**Teste independente**: no modo de mock, inativar um cargo sem ocupantes (com convites e cargos abaixo), tentar inativar um com ocupantes, desistir na confirmação e simular o Serviço de Usuários fora do ar

### Testes da história de usuário 4 ⚠️

- [X] T041 [P] [US4] Testes do mock da inativação em apps/mobile/src/services/__tests__/job-titles-maintenance.test.js: cargo com ocupantes ativos → 409 `JOB_TITLE_HAS_LINKED_USERS` com `details.linkedUsersCount` e `details.effects.pendingInvitationsCount` e `details.effects.subordinatesCount`, presentes com 0 (cenário 2); cargo sem ocupantes é inativado e deixa de aparecer em `listJobTitles` sem `status` (cenário 1); com convites e sem ocupantes, é inativado e os convites ficam zerados (cenário 3); com cargos abaixo, é inativado e cada cargo diretamente abaixo passa ao cargo superior do inativado, ou ao topo (cenário 4); `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` não existe mais; com o interruptor do Serviço de Usuários fora do ar, 503 `SERVICE_UNAVAILABLE` e nada muda (contracts/regras-do-aplicativo.md, seção 6; data-model.md, 2.3 Resposta da inativação.details.linkedUsersCount, 2.3 Resposta da inativação.details.effects.pendingInvitationsCount e 2.3 Resposta da inativação.details.effects.subordinatesCount)
- [X] T042 [P] [US4] Testes das mensagens em apps/mobile/src/features/job-titles/__tests__/job-title-presentation.test.js: bloqueio com n = 1 e n = 15; complemento dos convites com 0, 1 e 4; complemento dos cargos inferiores com 0, 1 e 2, com cargo superior ("abaixo do cargo superior dele") e no topo ("ao topo da hierarquia") (cenário 2; contracts/regras-do-aplicativo.md, seção 5)
- [X] T043 [P] [US4] Testes da inativação na tela em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js: confirmação "Inativar cargo?" com **Sim, inativar** e **Manter ativo**, botão em andamento sem segundo envio, sucesso com "Cargo inativado." e badge inativo (cenário 1); bloqueio com a mensagem e os complementos e **Ver colaboradores** navegando para `/users?jobTitleId={id}` (cenário 2; caso de borda do cargo que ganha ocupantes); **Manter ativo** não chama o serviço (cenário 5); sem a permissão, sem o bloco, e `FORBIDDEN` mostra CARG 07 (cenário 6); 503 mostra "Não foi possível salvar. Tente novamente.", recarrega e continua ativo; `JOB_TITLE_ALREADY_INACTIVE` recarrega e mostra "Cargo já inativo" (caso de borda do cargo inativado por outra pessoa); falha de rede mostra o aviso de sem conexão e não muda a situação (estado offline)
- [X] T044 [P] [US4] Teste da lista de usuários em apps/mobile/src/features/users/__tests__/user-list-and-inactivation.test.js: aberta com `jobTitleId` na rota, aplica o filtro do cargo e mostra o chip (cenário 2; contracts/regras-do-aplicativo.md, seção 5)
- [ ] T045 [US4] Verificação manual no modo API, **depois da SPEC-010**: inativar um cargo sem ocupantes com convites pendentes e cargos abaixo (convites cancelados, cargos religados ao superior ou ao topo), tentar com ocupantes ativos e repetir com o `users-api` parado (503), conforme o [guia de validação](quickstart.md); a notificação a quem convidou depende também da SPEC-028 e da TASK-DOC-086 e fica fora desta spec (cenários 1 a 4; D3); resultado na descrição do PR

### Implementação da história de usuário 4

- [X] T046 [US4] Fazer o mock da inativação seguir o contrato em apps/mobile/src/services/job-titles/job-titles-service.mock.js, apps/mobile/src/services/mocks/job-titles-store.js e apps/mobile/src/services/mocks/fixtures/job-titles-fixtures.js: bloquear só por ocupantes ativos, devolver `details.linkedUsersCount` e `details.effects` com `pendingInvitationsCount` e `subordinatesCount` (presentes mesmo com 0), passar os cargos diretamente abaixo ao cargo superior do inativado ou ao topo, zerar os convites pendentes do cargo, criar o interruptor do Serviço de Usuários fora do ar (503) e tirar o bloqueio `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` (D12; data-model.md, 2.4 Fixtures do mock; depende de T012)
- [X] T047 [P] [US4] Em apps/mobile/src/features/job-titles/job-title-presentation.js, trocar `describeJobTitleInactivationBlock` pela mensagem da seção 6.2 das Mensagens com `details.linkedUsersCount` e pelos complementos de convites e de cargos inferiores, este escolhido pelo `parentJobTitleId` do cargo carregado, e tirar `describeJobTitleSubordinatesBlock` — **texto provisório (UX/UI, item 7)** (D12; data-model.md, 2.3 Resposta da inativação.details.linkedUsersCount, 2.3 Resposta da inativação.details.effects.pendingInvitationsCount e 2.3 Resposta da inativação.details.effects.subordinatesCount)
- [X] T048 [US4] Em apps/mobile/src/features/job-titles/job-title-dialogs.js, `jobTitleInactivationBlockedDialog` passa a ter **Ver colaboradores** e **Entendi**, e acrescentar o pop-up do 503 com "Não foi possível salvar. Tente novamente." (seção 3.2 das Mensagens) e o aviso de sem conexão — **texto provisório (UX/UI, item 6)** (D8 e D12; depende de T047)
- [X] T049 [US4] Em apps/mobile/src/app/job-titles/[id]/index.jsx, abrir o bloqueio a partir de `details` do 409 com **Ver colaboradores** levando a `/users?jobTitleId={id}`, tirar o caso `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, tratar 503 com recarga do cargo, manter `JOB_TITLE_ALREADY_INACTIVE` como está, deixar o botão de confirmação em andamento e sem segundo envio, e tratar `NETWORK_ERROR` e `REQUEST_TIMEOUT` na inativação com o aviso de sem conexão (D8 e D12; data-model.md, 2.3 Resposta da inativação; depende de T048)
- [X] T050 [P] [US4] Ler o parâmetro de rota `jobTitleId` em apps/mobile/src/app/users/index.jsx e aplicá-lo como filtro inicial, com o chip, pelo filtro `jobTitleId` de apps/mobile/src/features/users/user-list-model.js; se a SPEC-005 ou a SPEC-006 já tiverem recebido merge com `propertyId` ou `sectorId`, acrescentar a chave à função de leitura que elas criaram, em vez de criar outra (D12; plano, conflito 7)

### Por último na história 4 (pode dar retrabalho)

- [X] T051 [US4] Trocar os botões de `jobTitleInactivationConfirmDialog` por **Sim, inativar** e **Manter ativo** em apps/mobile/src/features/job-titles/job-title-dialogs.js, com o comentário `PENDENTE` da divergência com a seção 6.2 das Mensagens — **texto provisório (UX/UI, item 4)** (D12)
- [ ] T061 [US4] Conferir as telas da história de usuário 4 com os frames do spec.md (CARG 03.1, CARG 03.2, CARG 07) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 4 funciona sozinha no modo de mock; T041 a T044 verdes; T045 depois da SPEC-010

---

## Fase 7: Acabamento e assuntos transversais

**Objetivo**: contrato sincronizado, verificações completas e textos provisórios rastreáveis

- [X] T052 Passar `listJobTitles` a `IMPLEMENTADO` em docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml, com a linha do controle do documento atualizada; `inactivateJobTitle` continua `AJUSTE_APROVADO` até a SPEC-010 e `listJobTitleHistory`, `APROVADO_NAO_IMPLEMENTADO` até a SPEC-012 (plano, "Contratos e decisões do acervo")
- [X] T053 [P] Conferir que cada texto provisório tem o comentário `PENDENTE` com o item do pedido à PO e UX/UI e listá-los na descrição do PR, com a situação de cada resposta (itens 1, 2 e 4 a 7 de "Pendências" do plano)
- [X] T054 [P] Conferir em apps/mobile/src que nenhuma tela de cargo mostra `CAR-` nem setor do cargo, e que `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` não aparece mais no código (SC-003; D12)
- [X] T055 Rodar `python -m ruff check services/org-api/src services/org-api/tests` e `python -m pytest services/org-api` na raiz e `npm test`, `npm run lint` e `npx tsc --noEmit` em `apps/mobile/`, e corrigir o que falhar
- [ ] T056 Fazer a conferência manual do [guia de validação](quickstart.md) nos modos de mock e API, registrando na descrição do PR cada estado da tabela de frames da spec como visto ou não visto (SC-005), a medida de tempo do cadastro (SC-001), a acessibilidade do FR-022 (com o TalkBack ou o VoiceOver: o badge é lido com o texto da situação, cada mensagem de validação é lida com o campo dela, o foco entra no pop-up ao abrir e volta ao botão que o abriu ao fechar, e as telas não quebram com a fonte do sistema no maior tamanho) e os cenários que esperam a SPEC-010, a SPEC-012 ou a SPEC-014
- [ ] T057 Depois do merge de cada dependência (SPEC-010, SPEC-012 e SPEC-014) na `dev`, fazer o merge da `dev` nesta branch, concluir T032, T040 e T045 e repetir T055

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências
- **Base (Fase 2)**: depende da Preparação; bloqueia a US1 e a US3. O backend (T002 a T011) e o aplicativo (T006, T012 e T013) podem seguir em paralelo
- **US2 e US4 (Fases 4 e 6)**: podem começar logo depois da Preparação; a US4 usa o mock de T012
- **Acabamento (Fase 7)**: depende das histórias

### Dependências entre histórias de usuário

- **US1 (P1)**: depende da Base
- **US2 (P1)**: independente; T032 depende da SPEC-014
- **US3 (P2)**: depende da Base (`updatedAt`); T040 depende da SPEC-012
- **US4 (P2)**: independente da US3 no mock e no serviço; as tarefas de tela (T049) mexem em apps/mobile/src/app/job-titles/[id]/index.jsx, como a US3, e por isso vêm depois de T036 a T038; T045 depende da SPEC-010

### Dependências de outras specs, da PO e da UX/UI

| Tarefa | Espera |
| --- | --- |
| T032 | Merge da SPEC-014 |
| T040 | Merge da SPEC-012 |
| T045 | Merge da SPEC-010 (e, para a notificação, SPEC-028 e TASK-DOC-086) |
| T007, T027, T025 e T050 | Reaproveitam o que a SPEC-006 ou a SPEC-005 entregarem, se tiverem recebido merge antes; não bloqueiam |

### Dentro de cada história

- Os testes são escritos primeiro e falham antes da implementação
- Mock e serviços antes das telas
- As tarefas de "Por último" ficam depois do resto da história

### Oportunidades de paralelismo

- Na Base, o backend (T002 a T005 e T007 a T011) e o aplicativo (T006, T012 e T013) seguem em paralelo
- US1 e US2 mexem em telas diferentes (`index.jsx` e `new.jsx`) e podem seguir em paralelo; US3 e US4 dividem `[id]/index.jsx`
- O mock e as mensagens da US4 (T046 e T047) podem seguir em paralelo com a US3
- Atenção a apps/mobile/src/features/job-titles/job-title-dialogs.js, apps/mobile/src/features/job-titles/job-title-presentation.js e apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js, compartilhados entre as histórias
- Os testes marcados com [P] de cada história podem ser escritos juntos

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Escrever juntos os testes da história de usuário 1:
Tarefa: "T014 Testes dos textos de carga em apps/mobile/src/features/job-titles/__tests__/job-title-list-pages.test.js"
Tarefa: "T015 Testes do filtro em apps/mobile/src/features/job-titles/__tests__/job-title-list-filters.test.js"
Tarefa: "T016 Teste da tela de lista em apps/mobile/src/features/job-titles/__tests__/job-title-list-screen.test.js"
Tarefa: "T018 Teste de Vínculos em apps/mobile/src/features/links/__tests__/link-screens.test.js"

# Enquanto isso, no backend (Base):
Tarefa: "T010 status=all em services/org-api/src/org_api/application/job_title_service.py"
Tarefa: "T011 updatedAt em services/org-api/src/org_api/api/job_title_presenters.py"
```

---

## Estratégia de implementação

### MVP primeiro (Base e história de usuário 1)

1. Fase 1: Preparação
2. Fase 2: Base (`status=all` e `updatedAt` no `org-api` e no mock)
3. Fase 3: lista de cargos
4. **PARAR E VALIDAR**: lista nos modos de mock e API

### Entrega incremental

1. Base + US1 → lista nova (MVP)
2. US2 → cadastro
3. US3 → detalhe
4. US4 → inativação, no modo de mock
5. Itens "Por último" de cada história, à medida que a PO e a UX/UI respondem
6. Tarefas que dependem de outras specs (T032, T040 e T045), depois dos merges

Tudo no mesmo PR (ADR-039, item 3); o PR passa a pronto para revisão quando a implementação termina e os textos provisórios foram validados pela UX/UI.

## Observações

- Tarefas [P] = arquivos diferentes, sem dependências
- O rótulo [História] liga a tarefa à história de usuário, para rastreabilidade
- Confirme que os testes falham antes de implementar
- Faça commit a cada tarefa ou grupo lógico de tarefas
- Os itens citados são os da lista numerada da seção "Pendências que não bloqueiam o plano" do [plano](plan.md): item 1 (reativação), 2 ("Histórico recente"), 4 (botões da confirmação), 5 (bloco de ações), 6 (sem conexão) e 7 (complementos do bloqueio)
