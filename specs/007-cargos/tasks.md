# Tarefas: Cargos — lista, cadastro, detalhe e inativação

**Entrada**: documentos de desenho em `specs/007-cargos/`

**Tarefa no Suricato**: SPEC-007 — Cargos: lista, cadastro, detalhe e inativação. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md) e [quickstart.md](quickstart.md)

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada como "cenário N" na tarefa. Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Ajuste de 2026-12-09**: a spec passou aos frames CARG 07.01 a 07.43 da página "SPEC 007 — CARGOS" do Figma e ganhou o card "Perfis do cargo" no detalhe ([DEC-055](https://suricatotask.lovable.app/decisoes) q1). As tarefas T062 a T081 refazem o que já estava implementado e mudou, e as conferências T058 a T061 voltaram a ficar em aberto, com os frames novos. As tarefas concluídas antes dessa data seguiram os frames da página REVIEW TELAS e ficam como registro; onde uma delas e uma tarefa nova divergem, vale a nova, que diz qual parte substitui.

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

**Objetivo**: a lista segue CARG 07.01 a 07.13: carga de 10 em 10 com "Mostrar mais", "Ordenar", filtro de situação com "Todas", estados, barra fixa e a faixa de sem conexão (D5 a D8)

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

- [X] T025 [US1] Tratar `NETWORK_ERROR` e `REQUEST_TIMEOUT` como estado offline na lista, com `StateCard`, ícone `offline` e **Tentar novamente**, mantendo a busca, no padrão de apps/mobile/src/features/users/components/LoadStates/index.jsx, em apps/mobile/src/app/job-titles/index.jsx; se a SPEC-006 já tiver recebido merge, usar a constante e a função de classificação do erro que ela criou — **texto provisório (UX/UI, item 6)** (D8). Substituída em parte por T065

### Ajustes de 2026-12-09 na história 1 (frames CARG 07.01 a 07.13)

- [X] T062 [P] [US1] Testes da faixa de sem conexão em apps/mobile/src/features/job-titles/__tests__/job-title-offline-banner.test.js (arquivo novo): mostra "Sem conexão. Verifique a internet e tente novamente." (DEC-031 q3) e **Tentar novamente**, que chama a função recebida; o texto é anunciado a tecnologias assistivas (D8; contracts/regras-do-aplicativo.md, seções 1, 3, 4 e 5)
- [X] T063 [P] [US1] Testes da lista em apps/mobile/src/features/job-titles/__tests__/job-title-list-screen.test.js, no lugar da parte offline de T016: com cargos na tela, falha de rede numa nova busca mostra a faixa, mantém a busca e os cargos e desabilita **Adicionar cargo**, e **Tentar novamente** repete a carga e tira a faixa (CARG 07.13); falha de rede na primeira carga mostra o erro de carregamento com **Tentar novamente** (CARG 07.10); falha em "Mostrar mais" mostra "Não foi possível carregar mais itens." com **Tentar novamente** abaixo do botão e mantém os itens (cenário 2; CARG 07.11) (D5 e D8; contracts/regras-do-aplicativo.md, seção 1)
- [X] T064 [P] [US1] Criar apps/mobile/src/features/job-titles/components/JobTitleOfflineBanner/index.jsx com o `InlineAlert` e o `Button` do Design System, o texto da DEC-031 q3 e **Tentar novamente**; se a SPEC-006 já tiver recebido merge com uma faixa equivalente, usá-la em vez de criar esta (D8; plano, conflito 10)
- [X] T065 [US1] Em apps/mobile/src/app/job-titles/index.jsx, trocar o `StateCard` offline de T025 pela faixa de T064 quando já houver cargos na tela, com **Adicionar cargo** desabilitado enquanto ela aparece, e mostrar o erro de carregamento quando a falha de rede vier sem nenhuma página carregada ([DEC-056](https://suricatotask.lovable.app/decisoes) q2, pendente); ajustar o aviso da falha de "Mostrar mais" ao CARG 07.11 (D5 e D8; depende de T064)

### Conferência da história 1

- [ ] T058 [US1] Conferir as telas da história de usuário 1 com os frames do spec.md (CARG 07.01 a CARG 07.13; o CARG 07.03 vale só como registro, porque a tela segue a seção 4.4) pelo MCP do Figma, depois de T065, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 1 funciona sozinha; T014 a T018, T062 e T063 verdes

---

## Fase 4: História de usuário 2 - Cadastrar um cargo (Prioridade: P1)

**Objetivo**: o cadastro segue CARG 07.14 a 07.26: duas etapas com o tempo estimado, a folha de perfis, barra fixa, as três ações da conclusão, "Cargo criado sem perfis", a faixa de sem conexão e, depois da SPEC-014, o rascunho (D8 a D10 e D16)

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

- [ ] T032 [US2] **Depende da SPEC-014.** Ligar o cadastro de cargo ao mecanismo de rascunho da SPEC-014 em apps/mobile/src/app/job-titles/new.jsx, com nome, perfis e descrição: "Rascunho salvo" ao sair de um campo preenchido, "Continuar de onde parou?" ao reabrir e **Cancelar** sem pop-up de descarte, mantendo o rascunho; acrescentar em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js os testes do selo e da volta ao cadastro (cenário 6; FR-007; CARG 07.24, com a linha do CARG 07.24 da tabela de divergências da spec: a ação de começar do zero segue o mecanismo da SPEC-014, e o subtítulo é o das demais etapas do cadastro) (D10). Se o resto da spec estiver pronto e a SPEC-014 não tiver recebido merge há mais de 3 dias úteis, o cenário 6 sai para uma spec de continuação, com a aprovação de quem responde pelo papel de PO

### Ajustes de 2026-12-09 na história 2 (frames CARG 07.14 a 07.26)

- [X] T066 [P] [US2] Testes do modo de seleção múltipla do `OptionSheet` em apps/mobile/src/components/ui/__tests__/option-sheet.test.js (arquivo novo): sem `selectedValues` e `onConfirm`, a escolha única funciona como hoje; com eles, tocar marca e desmarca, **Confirmar (N)** mostra a quantidade e entrega a lista escolhida, e fechar sem confirmar não chama `onConfirm` (D16)
- [X] T067 [P] [US2] Testes do cadastro em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js, no lugar das partes correspondentes de T026: "Perfis do cargo" abre a folha sem o Administrador, com **Confirmar (N)**, e os escolhidos aparecem em chips (cenário 2; CARG 07.15 e 07.16); nome vazio e nenhum perfil mostram o aviso da seção 3.4, "Campo obrigatório." e "Selecione uma opção válida." (cenários 1 e 2; CARG 07.19); no envio, "Enviando…" e **Voltar** desabilitados (cenário 3; CARG 07.20); sucesso com o resumo dos perfis e da situação e as três ações (cenário 3; CARG 07.18); `JOB_TITLE_ALREADY_EXISTS` volta à etapa de dados com a mensagem no nome (cenário 4; CARG 07.21); falha genérica de `createJobTitle` mostra o aviso na revisão com **Cadastrar cargo** disponível (CARG 07.22); falha de `replaceJobTitleRoles`, inclusive de rede, mostra "Cargo criado sem perfis" com **Concluir em Vínculos → Cargos** (`/links/job-titles/{id}`) e **Ver cargo** (`/job-titles/{id}`) (cenário 5; CARG 07.23); `FORBIDDEN` mostra "Seu perfil não permite cadastrar cargos. Fale com o administrador do SURA." com **Entendi** (cenário 7; CARG 07.25); falha de rede em `createJobTitle` mostra a faixa, mantém o preenchido e desabilita **Cadastrar cargo**, e **Tentar novamente** com `isOnline` verdadeiro tira a faixa sem reenviar (estado offline; CARG 07.26) (D8, D9 e D16; contracts/regras-do-aplicativo.md, seção 3)
- [X] T068 [P] [US2] Acrescentar ao apps/mobile/src/components/ui/OptionSheet/index.jsx o modo opcional de seleção múltipla, com `selectedValues`, `onConfirm` e **Confirmar (N)**, sem mudar a escolha única (D16)
- [X] T069 [US2] Em apps/mobile/src/features/job-titles/components/JobTitleDataFields/index.jsx, trocar o `CheckboxGroup` pelo campo que abre a folha de T068 e mostra os perfis em chips, mantendo `toRoleOptions` sem o `admin` e a mensagem de erro associada ao campo; em apps/mobile/src/features/job-titles/components/JobTitleReview/index.jsx, nome e perfis no mesmo card (CARG 07.17) (D9 e D16; depende de T068)
- [X] T070 [P] [US2] Em apps/mobile/src/features/job-titles/job-title-dialogs.js, acrescentar a `jobTitleCreatedDialog` o resumo dos perfis e da situação (CARG 07.18), trocar o pop-up "Perfis não gravados" pelo resultado "Cargo criado sem perfis" com **Concluir em Vínculos → Cargos** e **Ver cargo** (CARG 07.23) e passar `jobTitleForbiddenDialog` aos textos da seção 3.1 das Mensagens, com **Entendi** (CARG 07.25 e 07.35) (D9 e D11)
- [X] T071 [US2] Em apps/mobile/src/app/job-titles/new.jsx e apps/mobile/src/features/job-titles/job-title-form-model.js: textos de validação da seção 3.4 com o aviso acima dos campos; **Voltar** desabilitado no envio; falha genérica de `createJobTitle` como aviso na revisão; `JOB_TITLE_ALREADY_EXISTS` de volta à etapa de dados; o resultado de T070 na falha dos perfis; e a falha de rede em `createJobTitle` com a faixa de T064, **Cadastrar cargo** desabilitado e **Tentar novamente** por `isOnline()` de apps/mobile/src/services/network/network-service.js (D8 e D9; depende de T064, T069 e T070)

### Conferência da história 2

- [ ] T059 [US2] Conferir as telas da história de usuário 2 com os frames do spec.md (CARG 07.14 a CARG 07.23, CARG 07.25 e CARG 07.26; o CARG 07.24 junto com T032, depois da SPEC-014; VINC 07.3 e VINC 07.4, da página REVIEW TELAS) pelo MCP do Figma, depois de T071, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 2 funciona sozinha, menos o rascunho; T026 a T028, T066 e T067 verdes

---

## Fase 5: História de usuário 3 - Ver o detalhe do cargo (Prioridade: P2)

**Objetivo**: o detalhe segue CARG 07.27 a 07.35 e 07.43: topo com a data da última atualização, "Sobre o cargo", o card "Perfis do cargo" para quem tem `users.roles.read` (DEC-055 q1), o card de ações e **Editar cargo** na barra fixa só no cargo ativo, sem setor, código nem colaboradores (D11, D13 e D15)

**Teste independente**: no modo de mock, abrir um cargo ativo e um inativo, com e sem descrição, com e sem a permissão de edição, com e sem `users.roles.read`, e com o Serviço de Usuários fora do ar

### Testes da história de usuário 3 ⚠️

- [X] T033 [P] [US3] Testes da apresentação em apps/mobile/src/features/job-titles/__tests__/job-title-presentation.test.js (arquivo novo): "Atualizado em DD/MM/AAAA" a partir de `updatedAt`, no fuso do aparelho; sem `updatedAt`, nada (data-model.md, 2.2 Detalhe do cargo.updatedAt)
- [X] T034 [P] [US3] Testes do detalhe em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js: cargo ativo com nome, badge, descrição e "Atualizado em", sem `CAR-`, setor nem "Propriedades" (cenário 1, menos o histórico); nenhuma seção de colaboradores vinculados e nenhuma chamada ao serviço de usuários (cenário 2; SC-006); cargo inativo com badge inativo e sem **Inativar cargo** (cenário 3); sem `structures.jobTitles.update`, sem o bloco de ações e sem **Editar cargo** (cenário 4); cargo sem descrição não mostra linha vazia (estado vazio); `JOB_TITLE_NOT_FOUND` com **Voltar à lista**, erro com **Tentar novamente** e falha de rede com o estado offline (estados de erro e offline); com a permissão e cargo ativo, bloco no fim com **Editar cargo**, **Inativar cargo** e a explicação do efeito; nenhuma ação de excluir, com ou sem permissão (FR-019) (contracts/regras-do-aplicativo.md, seção 4)

### Implementação da história de usuário 3

- [X] T035 [P] [US3] Criar em apps/mobile/src/features/job-titles/job-title-presentation.js a formatação da data da última atualização a partir de `updatedAt` (D11; data-model.md, 2.2 Detalhe do cargo.updatedAt)
- [X] T036 [US3] Em apps/mobile/src/app/job-titles/[id]/index.jsx, deixar o cartão de resumo só com nome e badge; em "Sobre o cargo", mostrar a descrição só quando houver e a data de T035, e tirar a linha "Situação"; deixar, depois de "Sobre o cargo", o ponto em que a SPEC-012 encaixa o "Histórico recente" (D4 e D11; data-model.md, 2.2 Detalhe do cargo.name, 2.2 Detalhe do cargo.status e 2.2 Detalhe do cargo.description; depende de T035). A regra da descrição ausente e o lugar da data foram substituídos por T076
- [X] T037 [US3] Tratar `NETWORK_ERROR` e `REQUEST_TIMEOUT` no carregamento do detalhe com o estado offline e **Tentar novamente**, em apps/mobile/src/app/job-titles/[id]/index.jsx — **texto provisório (UX/UI, item 6)** (D8)

### Por último na história 3 (pode dar retrabalho)

- [X] T038 [US3] Tirar as ações do cartão de resumo e criar o bloco de ações no fim do detalhe, só com `structures.jobTitles.update`: **Editar cargo** sempre e, no cargo ativo, **Inativar cargo** com a explicação do efeito, em apps/mobile/src/app/job-titles/[id]/index.jsx — **texto provisório (UX/UI, item 5)** (D11; data-model.md, 2.2 Detalhe do cargo.status)
- [X] T039 [US3] Colocar **Reativar cargo** no bloco de ações do cargo inativo, só com `structures.jobTitles.update`, em apps/mobile/src/app/job-titles/[id]/index.jsx, com os testes de reativação de apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js passando (D13; DEC-030 q1 manteve a reativação; depende de T038)
- [ ] T040 [US3] **Depende da SPEC-012** (DEC-030 q2). Verificação manual, depois do merge da SPEC-012: o detalhe mostra o "Histórico recente" para quem tem `structures.history.read` sem escopo (cenário 1, parte do histórico; D4), conforme o [guia de validação](quickstart.md); resultado na descrição do PR

### Ajustes de 2026-12-09 na história 3 (DEC-055 e frames CARG 07.27 a 07.35 e 07.43)

- [X] T072 [P] [US3] Teste do mock dos perfis em apps/mobile/src/services/__tests__/job-title-roles-service.test.js: com o interruptor do Serviço de Usuários fora do ar (`setMockJobTitleUsersServiceAvailable(false)`), `getJobTitleRoles` responde 503 `SERVICE_UNAVAILABLE`; ligado de novo, responde os perfis; o cargo sem perfil das fixtures devolve lista vazia (D15; contracts/regras-do-aplicativo.md, seção 6)
- [X] T073 [P] [US3] Testes do detalhe em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js, no lugar das partes correspondentes de T034: com `users.roles.read`, o card "Perfis do cargo" com um chip por perfil, em ordem alfabética, também no cargo inativo; sem a permissão, sem o card e sem chamar `getJobTitleRoles`, e o resto do detalhe abre (cenário 5); com o Serviço de Usuários fora do ar no mock, e com `NETWORK_ERROR` só em `getJobTitleRoles`, nome, situação, descrição e data aparecem e o card mostra "Perfis indisponíveis no momento." (cenário 6; CARG 07.43); `FORBIDDEN` só em `getJobTitleRoles` esconde o card; cargo ativo com a permissão de edição: card "Inativar cargo" e **Editar cargo** na barra fixa (cenário 1; CARG 07.27); cargo inativo: só "Reativar cargo", sem **Inativar cargo** e sem **Editar cargo** em toda a tela (cenário 3; CARG 07.29); sem `structures.jobTitles.update`: sem o card de ações e sem a barra fixa (cenário 4; CARG 07.30); sem descrição: "Nenhuma descrição informada." (estado vazio; CARG 07.28); falha de rede na primeira carga: erro de carregamento (CARG 07.33); falha de rede na recarga por foco, com o cargo na tela: dados mantidos e a faixa de sem conexão (estado offline; CARG 07.34); a lista de cargos continua sem chamar o Serviço de Usuários (SC-006) (D11 e D15; contracts/regras-do-aplicativo.md, seção 4)
- [X] T074 [US3] No mock, fazer `getJobTitleRoles` de apps/mobile/src/services/job-title-roles/job-title-roles-service.mock.js responder 503 `SERVICE_UNAVAILABLE` com o interruptor de apps/mobile/src/services/mocks/fixtures/job-titles-fixtures.js desligado, e garantir em apps/mobile/src/services/mocks/fixtures/roles-fixtures.js ao menos um cargo ativo sem perfil (D15; data-model.md, 2.4 Fixtures do mock)
- [X] T075 [P] [US3] Criar apps/mobile/src/features/job-titles/components/JobTitleRolesCard/index.jsx: `Card` "Perfis do cargo" com um chip por perfil, em ordem alfabética do `name`, e a variante "Perfis indisponíveis no momento." (CARG 07.27 e 07.43) (D15; data-model.md, 2.2 Detalhe do cargo.roles)
- [X] T076 [US3] Em apps/mobile/src/app/job-titles/[id]/index.jsx, refazer o detalhe pelo CARG 07.27, no lugar das partes correspondentes de T036 e T038: `loadDetails` chama `getJobTitle` e, só com `users.roles.read`, `getJobTitleRoles`, juntas, e mostra a tela quando as duas terminam (`Promise.allSettled`), com a falha dos perfis só no card de T075 e `FORBIDDEN` escondendo o card; topo com nome, badge e "Atualizado em"; "Sobre o cargo" sempre, com "Nenhuma descrição informada." sem descrição; o card de perfis antes do card "Ações do cargo"; **Editar cargo** na barra fixa só com `structures.jobTitles.update` e cargo ativo, e nenhum **Editar cargo** no cargo inativo (DOC-070 q5); sem a permissão de edição, sem card de ações nem barra fixa; no cargo inativo, o card "Reativar cargo" com o texto do CARG 07.29, e a confirmação da reativação com a seção 6.4 das Mensagens (FR-023); textos de carregamento e de cargo não encontrado da seção 3.2 das Mensagens; falha de rede na primeira carga como erro de carregamento e, na recarga com o cargo na tela, a faixa de T064 com **Tentar novamente** (D8, D11, D13 e D15; data-model.md, 2.2 Detalhe do cargo.updatedAt, 2.2 Detalhe do cargo.description, 2.2 Detalhe do cargo.roles e 2.2 Detalhe do cargo.status; depende de T064, T074 e T075)

### Por último na história 3 (pode dar retrabalho)

- [X] T077 [US3] Card "Perfis do cargo" de um cargo sem perfil em apps/mobile/src/features/job-titles/components/JobTitleRolesCard/index.jsx, com o teste em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js: "Nenhum perfil definido.", com o comentário `PENDENTE` — **texto provisório (UX/UI, item 9; [DEC-056](https://suricatotask.lovable.app/decisoes) q1)**; se a UX/UI aprovar, acrescentar **Concluir em Vínculos → Cargos** para quem tem `users.jobTitleRoles.update` (D15; depende de T076)

### Conferência da história 3

- [ ] T060 [US3] Conferir as telas da história de usuário 3 com os frames do spec.md (CARG 07.27 a CARG 07.35 e CARG 07.43) pelo MCP do Figma, depois de T076 e T080, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 3 funciona sozinha; T033, T034, T072 e T073 verdes; T040 depois da SPEC-012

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

### Ajustes de 2026-12-09 na história 4 (frames CARG 07.36 a 07.42)

- [X] T078 [P] [US4] Testes da inativação na tela em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js, no lugar das partes correspondentes de T043: enquanto a resposta não chega, "Inativando…" e **Manter ativo** desabilitados, sem segundo envio (cenário 1; CARG 07.37); sucesso com "Cargo inativado.", badge inativo, o card "Reativar cargo" e sem **Editar cargo** (cenário 1; CARG 07.38); 503 e falha genérica mostram "Não foi possível salvar" com "Não foi possível salvar. Tente novamente. Nada foi alterado e o cargo continua ativo.", **Tentar novamente**, que reabre a confirmação, e **Fechar**, e o cargo continua ativo (CARG 07.40); `JOB_TITLE_ALREADY_INACTIVE` mostra "Este cargo já foi inativado" e **Ver situação atual** recarrega o detalhe (caso de borda; CARG 07.41); `FORBIDDEN` mostra "Seu perfil não permite editar ou inativar cargos. Fale com o administrador do SURA." com **Entendi** (cenário 6; CARG 07.35); falha de rede fecha a confirmação, mostra a faixa e mantém o cargo ativo, e **Tentar novamente** reabre a confirmação (estado offline; CARG 07.42) (D8 e D12; contracts/regras-do-aplicativo.md, seção 5)
- [X] T079 [P] [US4] Em apps/mobile/src/features/job-titles/job-title-dialogs.js, trocar `JOB_TITLE_SAVE_FAILED_DIALOG` pelo pop-up "Não foi possível salvar" do CARG 07.40, com **Tentar novamente** e **Fechar**, e `JOB_TITLE_ALREADY_INACTIVE_DIALOG` pelo "Este cargo já foi inativado" com **Ver situação atual** (CARG 07.41), e tirar `JOB_TITLE_OFFLINE_DIALOG` se nada mais o usar (D12)
- [X] T080 [US4] Em apps/mobile/src/app/job-titles/[id]/index.jsx, na inativação: "Inativando…" com **Manter ativo** desabilitado; 503 e falha genérica com o pop-up de T079, recarga e **Tentar novamente** reabrindo a confirmação; `JOB_TITLE_ALREADY_INACTIVE` sem recarga prévia, com a recarga no toque de **Ver situação atual**; falha de rede com a faixa de T064, cuja ação reabre a confirmação (D8 e D12; depende de T076 e T079)

### Conferência da história 4

- [ ] T061 [US4] Conferir as telas da história de usuário 4 com os frames do spec.md (CARG 07.36 a CARG 07.42 e CARG 07.35) pelo MCP do Figma, depois de T080, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 4 funciona sozinha no modo de mock; T041 a T044 e T078 verdes; T045 depois da SPEC-010

---

## Ajustes de 2026-12-10 (respostas da UX/UI e [DEC-096](https://suricatotask.lovable.app/decisoes))

**Objetivo**: aplicar as respostas da UX/UI à conferência com o Figma (sessão de 2026-12-10 do spec.md) e a DEC-096.

- [X] T082 [US1] Em apps/mobile/src/app/job-titles/index.jsx e apps/mobile/src/features/job-titles/components/JobTitleCard/index.jsx: lista num card único, com uma linha por cargo e divisórias (CARG 07.01); **Adicionar cargo** também na barra fixa no estado vazio (CARG 07.08; DEC-096 q1); "0 cargos" no sem resultados (CARG 07.09; DEC-096 q2). Testes em apps/mobile/src/features/job-titles/__tests__/job-title-list-screen.test.js
- [X] T083 [P] Em apps/mobile/src/features/job-titles/components/JobTitleOfflineBanner/index.jsx: o texto de cada frame (`JOB_TITLE_OFFLINE_MESSAGES`, CARG 07.13, 07.26, 07.34 e 07.42) e **Tentar novamente** só quando a tela passa `onRetry` (DEC-096 q3). Testes em apps/mobile/src/features/job-titles/__tests__/job-title-offline-banner.test.js
- [X] T084 [US2] Em apps/mobile/src/app/job-titles/new.jsx: "cerca de 1 min" nas duas etapas; faixa do CARG 07.26 sem botão, que sai sozinha quando a conexão volta, por apps/mobile/src/features/job-titles/use-reconnect-watch.js (D8); sem conexão ao abrir o cadastro, o erro de carregamento (seção 4.1). Testes em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js
- [X] T085 [US2] Resultado do cadastro num card na própria página, no lugar dos pop-ups (CARG 07.18 e 07.23), por apps/mobile/src/features/job-titles/components/JobTitleResultCard/index.jsx, e o texto do frame no "Cargo criado sem perfis", em apps/mobile/src/features/job-titles/job-title-dialogs.js e apps/mobile/src/app/job-titles/new.jsx (D9)
- [X] T086 [US4] Toast "Cargo inativado." no rodapé (CARG 07.38) pelo componente novo apps/mobile/src/components/ui/Toast/index.jsx, com o teste apps/mobile/src/components/ui/__tests__/toast.test.js, e as faixas do detalhe e da inativação com os textos dos CARG 07.34 e 07.42, em apps/mobile/src/app/job-titles/[id]/index.jsx
- [X] T087 [US3] **Concluir em Vínculos → Cargos** na largura do card "Perfis do cargo" (CARG 07.44); quem só lê vê só o aviso (CARG 07.45), em apps/mobile/src/features/job-titles/components/JobTitleRolesCard/index.jsx
- [X] T088 Conferir no celular e no PC, depois de T082 a T087, os frames CARG 07.01, 07.08, 07.09, 07.13, 07.17, 07.18, 07.23, 07.26, 07.34, 07.38, 07.42, 07.44 e 07.45 (feito em 2026-12-10: PC no modo mock e Android no modo API; o CARG 07.08 só pelo teste de T082, porque o ambiente de teste não tem a lista vazia; as faixas sem conexão com o gateway parado)

## Conferência com o Figma de 2026-12-10 (relatório de diferenças)

**Objetivo**: aproximar as telas de cargo dos frames CARG 07.xx, pelo relatório de diferenças de 2026-12-10, sem mudar as outras telas do aplicativo. Os componentes compartilhados ganham aparências opcionais, ligadas só nas telas de cargo (D17).

- [X] T089 Medidas dos frames só nas telas de cargo: linha da lista de 64 e os espaços acima do card (CARG 07.01); selo de situação de ~44 × 20 (CARG 07.01 e 07.27); perfis em chips pequenos e roxos no campo e na revisão (CARG 07.16 e 07.17) e regulares no detalhe (CARG 07.27); subtítulo da página também na revisão (CARG 07.17 e 07.26); faixa de sem conexão e aviso de "Mostrar mais" com texto de 13 (CARG 07.11, 07.13 e 07.34). Em apps/mobile/src/features/job-titles/job-title-tag-styles.js e nas telas e componentes de cargo
- [X] T090 Aparências opcionais dos componentes compartilhados, ligadas só nas telas de cargo (D17): "Filtros" em pílula e busca com moldura roxa e "x" (`SearchFilterBar`, CARG 07.01, 07.05 e 07.09); painel de filtros em folha (`FilterPanel`, CARG 07.04); chip de filtro roxo (`FilterChips`, CARG 07.05); indicador em barras, com "cerca de 1 min" à direita (`Stepper` e `ReviewStepForm`, CARG 07.14 e 07.17); folha de perfis com caixas de seleção, subtítulo e a nota do Administrador (`OptionSheet`, CARG 07.15); pop-ups com o ícone num disco e título em Inter (`AppModal`, CARG 07.25, 07.36 e 07.41); botão indisponível em cinza (`Button`, CARG 07.13 e 07.26); disco cinza no sem resultados e no não encontrado (`StateCard`, CARG 07.09 e 07.32); seta do **Voltar** azul-marinho (`PageHeading`); borda de erro mais forte nos campos e aviso sem borda (`TextField`, CARG 07.19). Testes em apps/mobile/src/components/ui/__tests__/frame-appearances.test.js e nos testes das telas de cargo
- [X] T091 Conferir no navegador, depois de T089 e T090, os frames com captura (feito em 2026-12-10 no modo API, em 1440 × 1000 e em 390 × 844; sem o celular)

## Conferência com o Figma de 2026-12-11 (pedido do João)

**Objetivo**: deixar as telas de cargo iguais aos frames CARG 07.xx nos pontos da conferência de 2026-12-11, sem mudar as outras telas do aplicativo (D18).

- [X] T092 Ícones Phosphor Regular só nas telas de cargo: conjunto opcional do `Icon`, por contexto, em apps/mobile/src/components/ui/Icon/icon-sets.jsx e apps/mobile/src/components/ui/Icon/phosphor-regular.js, ligado em apps/mobile/src/app/job-titles/_layout.jsx (D18). Testes em apps/mobile/src/components/ui/__tests__/frame-appearances.test.js
- [X] T093 Aparência `FRAME` dos componentes compartilhados, ligada só nas telas de cargo: texto secundário em cinza, cantos, espaços e ícones dos frames (`PageHeading`, `ReviewStepForm`, `InlineNotice`, `StateCard`, `SearchField`, `Card`, `AppModal` e `TextField`), com o ajuste das variações que só as telas de cargo usam (`FilterPanel`, `FilterChips`, `OptionSheet`, `SearchFilterBar`, `Stepper` e `Toast`) (D18). Testes em apps/mobile/src/components/ui/__tests__/frame-appearances.test.js
- [X] T094 Textos do frame: "Ordenar: Nome" ou "Ordenar: Data", **Cadastrar cargo** sem ícone e "Mostrar mais" de fundo transparente na lista (CARG 07.01, 07.02 e 07.08); "Preencha os campos destacados para continuar.", "Informe o nome do cargo." e "Escolha pelo menos um perfil." no cadastro, e o nome já usado sem o aviso (CARG 07.19 e 07.21), em apps/mobile/src/features/job-titles/job-title-form-model.js e nas telas de cargo (D18). Testes em apps/mobile/src/features/job-titles/__tests__/job-title-list-screen.test.js, job-title-screens.test.js, job-title-accounts.test.js e job-title-effective-permissions.test.js
- [ ] T095 Conferir com o João, no celular e no navegador, depois de T092 a T094, as telas de cargo com os frames CARG 07.01 a 07.45

---

## Fase 7: Acabamento e assuntos transversais

**Objetivo**: contrato sincronizado, verificações completas e textos provisórios rastreáveis

- [X] T052 Passar `listJobTitles` a `IMPLEMENTADO` em docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml, com a linha do controle do documento atualizada; `inactivateJobTitle` continua `AJUSTE_APROVADO` até a SPEC-010 e `listJobTitleHistory`, `APROVADO_NAO_IMPLEMENTADO` até a SPEC-012 (plano, "Contratos e decisões do acervo")
- [X] T053 [P] Conferir que cada texto provisório tem o comentário `PENDENTE` com o item do pedido à PO e UX/UI e listá-los na descrição do PR, com a situação de cada resposta (itens 1, 2 e 4 a 7 de "Pendências" do plano)
- [X] T054 [P] Conferir em apps/mobile/src que nenhuma tela de cargo mostra `CAR-` nem setor do cargo, e que `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` não aparece mais no código (SC-003; D12)
- [X] T055 Rodar `python -m ruff check services/org-api/src services/org-api/tests` e `python -m pytest services/org-api` na raiz e `npm test`, `npm run lint` e `npx tsc --noEmit` em `apps/mobile/`, e corrigir o que falhar
- [ ] T056 Fazer a conferência manual do [guia de validação](quickstart.md) nos modos de mock e API, registrando na descrição do PR cada estado da tabela de frames da spec como visto ou não visto (SC-005), a medida de tempo do cadastro (SC-001), a acessibilidade do FR-022 (com o TalkBack ou o VoiceOver: o badge é lido com o texto da situação, cada mensagem de validação é lida com o campo dela, o foco entra no pop-up ao abrir e volta ao botão que o abriu ao fechar, e as telas não quebram com a fonte do sistema no maior tamanho) e os cenários que esperam a SPEC-010, a SPEC-012 ou a SPEC-014
- [ ] T081 Depois de T062 a T080: repetir T054 e T055; conferir que o único texto provisório novo é o do item 9 e listá-lo na descrição do PR, com a situação da resposta; e registrar na descrição do PR o resultado de T058 a T061 com os frames CARG 07.xx (plano, "Pendência de 2026-12-09")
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
- **US4 (P2)**: independente da US3 no mock e no serviço; as tarefas de tela (T049 e T080) mexem em apps/mobile/src/app/job-titles/[id]/index.jsx, como a US3, e por isso vêm depois de T036 a T038 e de T076; T045 depende da SPEC-010
- **Ajustes de 2026-12-09**: a faixa de T064 vem antes de T065, T071, T076 e T080; T068 antes de T069; as conferências T058 a T061 vêm por último em cada história

### Dependências de outras specs, da PO e da UX/UI

| Tarefa | Espera |
| --- | --- |
| T032 | Merge da SPEC-014 |
| T040 | Merge da SPEC-012 |
| T045 | Merge da SPEC-010 (e, para a notificação, SPEC-028 e TASK-DOC-086) |
| T007, T027, T025, T050 e T064 | Reaproveitam o que a SPEC-006 ou a SPEC-005 entregarem, se tiverem recebido merge antes; não bloqueiam |
| T077 | Resposta da UX/UI ao item 9 de "Pendências" do plano ([DEC-056](https://suricatotask.lovable.app/decisoes) q1); até lá, o texto provisório |

### Dentro de cada história

- Os testes são escritos primeiro e falham antes da implementação
- Mock e serviços antes das telas
- As tarefas de "Por último" ficam depois do resto da história

### Oportunidades de paralelismo

- Na Base, o backend (T002 a T005 e T007 a T011) e o aplicativo (T006, T012 e T013) seguem em paralelo
- US1 e US2 mexem em telas diferentes (`index.jsx` e `new.jsx`) e podem seguir em paralelo; US3 e US4 dividem `[id]/index.jsx`
- O mock e as mensagens da US4 (T046 e T047) podem seguir em paralelo com a US3
- Nos ajustes de 2026-12-09, T062, T064, T066, T068, T072, T074 e T075 seguem em paralelo; T070 e T079 mexem no mesmo arquivo (job-title-dialogs.js) e não devem correr juntas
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
6. Ajustes de 2026-12-09 (T062 a T081), história por história, cada uma fechada pela sua conferência (T058 a T061)
7. Tarefas que dependem de outras specs (T032, T040 e T045), depois dos merges

Tudo no mesmo PR (ADR-039, item 3); o PR passa a pronto para revisão quando a implementação termina e os textos provisórios foram validados pela UX/UI.

## Observações

- Tarefas [P] = arquivos diferentes, sem dependências
- O rótulo [História] liga a tarefa à história de usuário, para rastreabilidade
- Confirme que os testes falham antes de implementar
- Faça commit a cada tarefa ou grupo lógico de tarefas
- Os itens citados são os da lista numerada da seção "Pendências que não bloqueiam o plano" do [plano](plan.md): item 1 (reativação), 2 ("Histórico recente"), 4 (botões da confirmação), 5 (bloco de ações), 6 (sem conexão), 7 (complementos do bloqueio) e 9 (card de perfis de um cargo sem perfil, seção "Pendência de 2026-12-09")
