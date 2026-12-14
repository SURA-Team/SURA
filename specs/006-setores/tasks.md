# Tarefas: Setores — lista, cadastro, detalhe, edição e relatório

**Entrada**: documentos de desenho em `specs/006-setores/`

**Tarefa no Suricato**: SPEC-006 — Setores: lista, cadastro, detalhe, edição e relatório. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md) e [quickstart.md](quickstart.md)

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada como "cenário N" na tarefa. Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente. "Dn" é a decisão de mesmo número da [pesquisa](research.md).

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US5)
- **Texto provisório (UX/UI, item N)**: a tarefa usa o texto ou a apresentação recomendados no plano, marcados no código com um comentário `PENDENTE` que cita o item N da lista numerada de "Pendências" do [plano](plan.md), igual à numeração do pedido enviado à PO e UX/UI. Quando a resposta chegar, troca-se só o texto ou o detalhe visual
- **Depende da SPEC-0NN**: a tarefa só pode ser concluída depois do merge daquela spec na `dev` e de um novo merge da `dev` nesta branch
- Em cada história, as tarefas que podem dar retrabalho com a resposta da UX/UI ficam na seção "Por último", depois do resto da história

## Convenções de caminho

- **Serviço**: `services/org-api/src/org_api/` e `services/org-api/tests/`
- **Aplicativo**: `apps/mobile/src/`
- **Contrato**: `docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml`, já alterado no commit do plano

---

## Fase 1: Preparação

**Objetivo**: partir de uma base verde e conhecida

- [X] T001 Conferir que a branch `docs/SPEC-006-setores` está em dia com a `dev` e registrar a linha de base rodando, na raiz, `python -m ruff check services/org-api/src services/org-api/tests` e `python -m pytest services/org-api` e, em `apps/mobile/`, `npm test`, `npm run lint` e `npx tsc --noEmit`; anotar na descrição do PR qualquer falha que já exista antes da mudança

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: o `org-api` aceita `status=all` na lista e no relatório (D1), e o mock e o serviço do aplicativo montam as requisições como o contrato pede, porque a lista (US1) e o relatório (US5) dependem disso e todas as histórias são testadas no modo de mock (ADR-021)

**⚠️ CRÍTICO**: as histórias US1 e US5 não começam antes de esta fase terminar; US2, US3 e US4 podem começar junto com ela

### Testes da base ⚠️

> Escreva estes testes primeiro e confirme que falham antes da implementação

- [X] T002 [P] Teste unitário da tradução do filtro em services/org-api/tests/unit/test_StatusFilter.py: omitido e `active` → só ativos; `inactive` → só inativos; `all` → sem filtro de situação (data-model.md, 1.1 Filtro de situação.status)
- [X] T003 [P] Testes de contrato de `listSectors` em services/org-api/tests/contract/test_sectors_search_contract.py: `status=all` devolve ativos e inativos, com `totalItems` dos dois; sem `status`, só ativos; `status=todos` responde 400 `VALIDATION_ERROR` com `details.field: "status"` (data-model.md, 1.1 Filtro de situação.status; caso de borda dos parâmetros inválidos)
- [X] T004 [P] Testes de integração em services/org-api/tests/integration/test_PostgresSectorSearch.py: `presence` devolve só os setores do tipo, com `totalItems` do resultado filtrado, e `status=all` devolve ativos e inativos no PostgreSQL (D3)
- [X] T005 [P] Testes do mock e do serviço do aplicativo: em apps/mobile/src/services/__tests__/sectors-service.test.js, o mock aceita `status=all` (ativos e inativos), `active` e `inactive` e, com o interruptor do Serviço de Usuários fora do ar, devolve `collaboratorsCount` nulo e ranking de colaboradores com `value` e `max` nulos; em apps/mobile/src/services/__tests__/sectors-service.api.test.js, `listSectors` envia `status`, `sortBy=name`, `sortOrder`, `page` e `pageSize=10` (data-model.md, 2.1 Estado da lista de setores.filters.status, 2.1 Estado da lista de setores.sortOrder e 2.1 Estado da lista de setores.loadedPages; 2.8 Mock)

### Implementação da base

- [X] T006 Criar o enum `StatusFilter` (`all`, `active`, `inactive`) e a função que o traduz para o conjunto de `SectorStatus` em services/org-api/src/org_api/domain/status_filter.py (D1; data-model.md, 1.1 Filtro de situação.status)
- [X] T007 Trocar o tipo de `status` de `SectorListQuery` e `SectorReportQuery` por `StatusFilter` em services/org-api/src/org_api/api/schemas/sector.py, mantendo `extra="forbid"` (D1, ADR-011; depende de T006)
- [X] T008 Fazer os repositórios receberem o conjunto de situações, sem assumir `ACTIVE` quando ele vem vazio, na página e na contagem, em services/org-api/src/org_api/infrastructure/repositories/postgres_sector_repository.py e services/org-api/src/org_api/infrastructure/repositories/in_memory_sector_repository.py, e ajustar services/org-api/tests/unit/test_PostgresSectorRepository.py e services/org-api/tests/unit/test_InMemorySectorRepository.py (D1; depende de T006)
- [X] T009 Em services/org-api/src/org_api/application/sector_service.py, a lista e o relatório traduzem o `StatusFilter` antes de chamar o repositório, e o evento `SectorsReportExported` registra `status: "all"` em `metadata.filters` quando enviado (D1; data-model.md, 1.2 Evento de auditoria da exportação.metadata.filters e 1.2 Evento de auditoria da exportação.metadata.rowCount; depende de T007 e T008)
- [X] T010 [P] No mock do aplicativo, aceitar `status=all` em `filterSectors` e na exportação, e criar o interruptor de fixture do Serviço de Usuários fora do ar (contagens e ranking de colaboradores nulos), em apps/mobile/src/services/sectors/sectors-service.mock.js e apps/mobile/src/services/mocks/fixtures/sectors-fixtures.js (D8; data-model.md, 2.8 Mock)
- [X] T011 [P] Em apps/mobile/src/services/sectors/sectors-service.api.js, `listSectors` envia `status` sempre que quem chama o informa, sem valor padrão no serviço (a tela de setores sempre o informa; Vínculos não, e continua sem `status`, como verifica o T016), `search` só quando não vazio, `sortBy=name` e `sortOrder`; `exportSectorsReport` envia só `status`, `search`, `presence` e `type`, sem `page`, `pageSize`, `sortBy` e `sortOrder` (D2; data-model.md, 2.1 Estado da lista de setores.search, 2.1 Estado da lista de setores.filters.status, 2.1 Estado da lista de setores.sortOrder e 2.1 Estado da lista de setores.loadedPages)

**Ponto de verificação**: T002 a T005 verdes; a lista abre no modo API com `status=all`

---

## Fase 3: História de usuário 1 - Encontrar e comparar setores na lista (Prioridade: P1) 🎯 MVP

**Objetivo**: a lista segue SET 01 a 01.9: carga de 10 em 10 com "Mostrar mais", total, ordenação, painel de filtros com "Tipo de propriedade", tipos do servidor e "Todas", estados, barra fixa e sem conexão (D6, D7, D9 e D11)

**Teste independente**: no modo de mock, abrir a lista e usar painel, busca, filtros, ordenação e "Mostrar mais"; repetir sem permissão, sem setores e com erro

### Testes da história de usuário 1 ⚠️

- [X] T012 [P] [US1] Testes dos textos de carga em apps/mobile/src/features/sectors/__tests__/sector-list-pages.test.js (arquivo novo): "Mostrar mais 10", "Mostrar mais 3" e o botão some na última página; "Mostrando X de Y setores" acumulado e no singular; "N setores" e "N setores encontrados"; "Ordenar: A–Z" e "Z–A" (cenário 3; contracts/regras-do-aplicativo.md, seção 1)
- [X] T013 [P] [US1] Testes dos filtros em apps/mobile/src/features/sectors/__tests__/sector-list-filters.test.js (arquivo novo): "Tipo de propriedade" com "Todos os tipos", "Hotel" (`hotels`) e "Sede" (`headquarters`); "Tipo de setor" com as opções recebidas do servidor; "Situação" com Todas (`all`, padrão), Ativas (`active`) e Inativas (`inactive`); chips; "Limpar" volta a `status=all`; a definição de Vínculos continua sem "Todas" (cenários 4 e 5; contracts/regras-do-aplicativo.md, seção 1)
- [X] T014 [P] [US1] Ajustar o caso de setores de apps/mobile/src/features/properties/__tests__/property-list-filters.test.js, que hoje afirma que não há "Todas", para a lista de setores com "Todas" e Vínculos sem ela (D7)
- [X] T015 [P] [US1] Teste da tela de lista em apps/mobile/src/features/sectors/__tests__/sector-list-screen.test.js (arquivo novo), no modo de mock: primeira chamada com `status=all`, A–Z, página 1 e 10 itens; painel com Propriedades e Colaboradores, "Maior alcance" e cards em ordem alfabética (cenário 1); "Mostrar mais" acrescenta itens e atualiza "Mostrando X de Y setores" (cenário 3); "Ver N setores" com 0 e com falha da contagem ("Ver setores"), e a lista só muda ao tocar no botão (cenário 4); "Limpar" (cenário 5); sem resultados, sem o painel (cenário 6); vazio com **Adicionar setor** só para quem tem `structures.sectors.create` (cenário 7); erro com "Tentar novamente" e carregando (cenário 8); sem permissão de leitura (cenário 9); **Adicionar setor** na barra fixa, fora da rolagem (cenário 10); falha de rede mostra o estado offline (caso de borda); setor sem tipo de propriedade mostra em "Presente em" o texto de `SECTOR_WITHOUT_PRESENCE_LABEL` de apps/mobile/src/features/sectors/sector-presentation.js (caso de borda da presença vazia); nenhum texto com `SET-` (SC-005)
- [X] T016 [P] [US1] Teste de Vínculos em apps/mobile/src/features/links/__tests__/link-screens.test.js: a lista de Vínculos → Setores continua sem `status` na primeira chamada e sem a opção "Todas" (D7; contracts/regras-do-aplicativo.md, seção 1)

### Implementação da história de usuário 1

- [X] T017 [P] [US1] Criar apps/mobile/src/features/sectors/sector-list-pages.js com `formatLoadedSummary`, `formatLoadMoreLabel` e `formatListTotal` de setores, importando `PROPERTY_LIST_PAGE_SIZE`, `mergePropertyPages`, `hasMoreProperties`, `PROPERTY_SORT_ORDERS`, `formatSortLabel` e `toggleSortOrder` de apps/mobile/src/features/properties/property-list-pages.js, sem movê-los (D6)
- [X] T018 [US1] Em apps/mobile/src/features/sectors/sector-list-filters.js, criar a definição da lista de setores ("Tipo de propriedade" Hotel/Sede, "Tipo de setor" a partir das opções recebidas e "Situação" com Todas, Ativas e Inativas, padrão `all`) e manter, com os nomes atuais usados por apps/mobile/src/app/links/sectors/index.jsx, a definição de Vínculos, também com os tipos recebidos; atualizar os comentários `PENDENTE` desatualizados do topo do arquivo (D7; data-model.md, 2.1 Estado da lista de setores.filters.presence, 2.1 Estado da lista de setores.filters.type e 2.1 Estado da lista de setores.filters.status)
- [X] T019 [US1] Deixar de exportar `SECTOR_TYPE_OPTIONS` para filtros em apps/mobile/src/services/sectors/sectors-service.js e carregar os tipos por `getSectorFormOptions` em apps/mobile/src/app/sectors/index.jsx e apps/mobile/src/app/links/sectors/index.jsx (D7; depende de T018)
- [X] T020 [US1] Em apps/mobile/src/app/sectors/index.jsx, trocar `Pagination` e `PAGE_SIZE = 6` pelo carregamento acumulado de 10 em 10 com "Mostrar mais", "Mostrando X de Y setores", o total e "Ordenar", com o estado do botão durante a carga e na falha igual ao da lista de propriedades (D6; data-model.md, 2.1 Estado da lista de setores.sortOrder e 2.1 Estado da lista de setores.loadedPages; depende de T017)
- [X] T021 [US1] Em apps/mobile/src/app/sectors/index.jsx, ligar o painel de filtros à definição nova, com "Ver N setores" pelo `totalItems` de `listSectors` com `pageSize=1` a cada escolha, "Ver setores" na falha, e "Limpar" (D7; depende de T018 e T019)
- [X] T022 [US1] Mover **Adicionar setor** de `topActions` para a barra fixa no rodapé, só com `structures.sectors.create`, no padrão de apps/mobile/src/app/properties/index.jsx, em apps/mobile/src/app/sectors/index.jsx (D9)
- [X] T023 [US1] Tratar `NETWORK_ERROR` como estado offline na lista, com `StateCard`, ícone `offline` e "Tentar novamente", no padrão de apps/mobile/src/features/users/components/LoadStates/index.jsx, em apps/mobile/src/app/sectors/index.jsx — **texto provisório (UX/UI, item 7)** (D11)

### Por último na história 1 (pode dar retrabalho)

- [X] T024 [P] [US1] Testes do Serviço de Usuários fora do ar: em apps/mobile/src/features/sectors/__tests__/sector-presence-card.test.js (arquivo novo), métrica Colaboradores com `max` nulo mostra os setores em ordem alfabética, barras vazias, sem número, sem "Maior alcance" e sem nenhum texto "null" (cenário 2); em apps/mobile/src/features/sectors/__tests__/sector-card.test.js, `collaboratorsCount` nulo esconde o indicador (caso de borda; contracts/regras-do-aplicativo.md, seção 2)
- [X] T025 [US1] Tratar `value` e `max` nulos em apps/mobile/src/features/sectors/components/SectorPresenceCard/index.jsx e `collaboratorsCount` nulo em apps/mobile/src/features/sectors/components/SectorCard/index.jsx, com a apresentação de D8 — **texto provisório (UX/UI, item 6)** (D8; data-model.md, 2.2 Painel de presença.value, 2.2 Painel de presença.max e 2.3 Card e detalhe do setor.collaboratorsCount)
- [ ] T066 [US1] Conferir as telas da história de usuário 1 com os frames do spec.md (SET 01, SET 01.1, SET 01.2, SET 01.3, SET 01.4, SET 01.5, SET 01.6) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 1 funciona sozinha; T012 a T016 e T024 verdes

---

## Fase 4: História de usuário 2 - Cadastrar um setor (Prioridade: P1)

**Objetivo**: o cadastro segue SET 02.1 a 02.8: duas etapas com o tempo estimado, barra fixa, as três ações da conclusão e **Cancelar** sem pop-up e sem rascunho (D12 e D13)

**Teste independente**: no modo de mock, cadastrar um setor com nome inédito, ver a conclusão com as três ações e tentar um nome repetido

### Testes da história de usuário 2 ⚠️

- [X] T026 [P] [US2] Teste do componente em apps/mobile/src/components/ui/__tests__/review-step-form.test.js (arquivo novo): com o texto de progresso, ele aparece nas duas etapas; com a barra fixa, os botões ficam fora da rolagem; sem as duas propriedades, o componente se comporta como hoje (D12; contracts/regras-do-aplicativo.md, seção 6)
- [X] T027 [P] [US2] Teste do cadastro de cargo em apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js: o cadastro não mostra texto de progresso nem barra fixa (D12; contracts/regras-do-aplicativo.md, seção 6)
- [X] T028 [P] [US2] Testes do cadastro de setor em apps/mobile/src/features/sectors/__tests__/sector-screens.test.js: "Etapa 1 de 2 · cerca de 2 min" e "Etapa 2 de 2 · cerca de 2 min", sem etapa de cargos (cenário 1); nome ou tipo ausente bloqueia o avanço com o campo indicado (cenário 2); "Enviando…" e a conclusão com **Vincular a propriedades** (`/links/properties`), **Ver setor** (`/sectors/{id}`) e **Cadastrar outro setor** (formulário vazio, na etapa 1) (cenário 3); `SECTOR_ALREADY_EXISTS` volta à etapa Dados com o campo Nome em destaque (cenário 4); `FORBIDDEN` mostra o aviso de SET 07.1 (cenário 6); o corpo enviado tem só `name` e `type`, e nenhum texto tem `SET-` (cenário 7; SC-007); falha de rede no envio mostra o aviso de sem conexão (caso de borda)

### Implementação da história de usuário 2

- [X] T029 [US2] Acrescentar ao `ReviewStepForm` as propriedades opcionais do texto de progresso e da barra de ação fixa, sem mudar o comportamento padrão, em apps/mobile/src/components/ui/ReviewStepForm/index.jsx (D12)
- [X] T030 [P] [US2] Trocar `sectorCreatedDialog` pela conclusão de SET 02.8, com **Vincular a propriedades**, **Ver setor** e **Cadastrar outro setor** pelo `tertiaryAction` do `AppModal`, no padrão de apps/mobile/src/features/properties/property-dialogs.js, em apps/mobile/src/features/sectors/sector-dialogs.js (D12)
- [X] T031 [US2] Em apps/mobile/src/app/sectors/new.jsx, passar "Etapa X de 2 · cerca de 2 min" e a barra fixa ao `ReviewStepForm`, ligar as três ações (com a chave do formulário renovada em **Cadastrar outro setor**, como em apps/mobile/src/app/properties/new.jsx) e tratar `NETWORK_ERROR` no envio com o aviso de sem conexão — **texto provisório (UX/UI, item 7)** (D11 e D12; depende de T029 e T030)

### Por último na história 2

- [X] T032 [US2] Fazer **Cancelar** sair do cadastro sem pop-up de descarte e sem guardar rascunho, com ou sem campos preenchidos, em apps/mobile/src/app/sectors/new.jsx, tirando o `discardChangesDialog` e o que só servia a ele; acrescentar em apps/mobile/src/features/sectors/__tests__/sector-screens.test.js o teste de **Cancelar** com o nome preenchido, que volta sem abrir pop-up. A edição continua com "Descartar alterações?" (FR-008; DEC-099 q2; D13; contracts/regras-do-aplicativo.md, seção 6). Não depende da SPEC-014: o rascunho está fora desta spec (DEC-099 q1)
- [ ] T067 [US2] Conferir as telas da história de usuário 2 com os frames do spec.md (SET 02.1, SET 02.3, SET 02.5, SET 02.6, SET 02.8, SET 02.7, SET 07.1) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 2 funciona sozinha; T026 a T028 e T032 verdes

---

## Fase 5: História de usuário 3 - Consultar o detalhe e inativar o setor (Prioridade: P2)

**Objetivo**: o detalhe mostra os cargos com sigla e **Ver**; a inativação informa os cargos que saem, mostra o bloqueio por tipo de propriedade com **Ver colaboradores** e trata o 503; o mock segue o contrato (D14 e D15)

**Teste independente**: no modo de mock, abrir um setor com e sem cargos, inativar um setor sem tipo (com cargos e convites), tentar inativar um setor em Hotel e simular o Serviço de Usuários fora do ar

### Testes da história de usuário 3 ⚠️

- [X] T033 [P] [US3] Testes do mock da inativação em apps/mobile/src/services/__tests__/sectors-maintenance.test.js: setor vinculado a algum tipo → 409 `SECTOR_HAS_LINKED_USERS` com `details.propertyTypes` e `details.effects.pendingInvitationsCount`, presente com 0 (cenário 5); setor sem tipo com colaboradores, convites e cargos é inativado, os cargos saem da lista dele e continuam ativos e nos demais setores (cenário 4); os convites pendentes do setor passam a cancelados (cenário 6); com o interruptor do Serviço de Usuários fora do ar, 503 `SERVICE_UNAVAILABLE` e nada muda (cenário 7) (contracts/regras-do-aplicativo.md, seção 4; data-model.md, 2.5 Resposta da inativação usada pela tela.details.propertyTypes e 2.5 Resposta da inativação usada pela tela.details.effects.pendingInvitationsCount)
- [X] T034 [P] [US3] Testes das mensagens em apps/mobile/src/features/sectors/__tests__/sector-presentation.test.js: complemento da confirmação com n = 0, 1 e 3 e com a lista de cargos sem carregar; bloqueio com `[hotel]`, `[headquarters]` e `[hotel, headquarters]`; complemento dos convites com 0, 1 e 4; sigla do cargo a partir do nome (cenários 2, 4 e 5; contracts/regras-do-aplicativo.md, seção 3)
- [X] T035 [P] [US3] Testes do detalhe em apps/mobile/src/features/sectors/__tests__/sector-screens.test.js: resumo com nome, situação, propriedades e colaboradores e as propriedades em que o setor está ativo (cenário 1); "Cargos do setor" com sigla, nome e **Ver** (`/job-titles/{id}`), sem `code`, e o setor sem cargos (cenário 2); confirmação com a quantidade de cargos e inativação concluída (cenário 4); bloqueio com os tipos e **Ver colaboradores** navegando para `/users?sectorId={id}` (cenário 5); 503 mostra "Não foi possível salvar. Tente novamente." e o setor continua ativo (cenário 7); `FORBIDDEN` mostra SET 07 (cenário 8); setor inativo com **Reativar** no lugar de **Inativar setor** (cenário 9); falha de rede não muda a situação (caso de borda); setor sem tipo de propriedade mostra a presença vazia com `SECTOR_WITHOUT_PRESENCE_LABEL` (caso de borda); nenhum "Responsáveis por hotel" (FR-011)
- [X] T036 [P] [US3] Teste da lista de usuários em apps/mobile/src/features/users/__tests__/user-list-and-inactivation.test.js: aberta com `sectorId` na rota, aplica o filtro do setor e mostra o chip (cenário 5; contracts/regras-do-aplicativo.md, seção 3)
- [ ] T037 [US3] Verificação manual no modo API, **depois da SPEC-010**: inativar um setor sem tipo com cargos e convites pendentes (os cargos saem da lista, os convites são cancelados) e repetir com o `users-api` parado (503), conforme o [guia de validação](quickstart.md); a notificação a quem convidou depende também da SPEC-028 e da TASK-DOC-086 (cenários 4, 6 e 7; D4); resultado na descrição do PR

### Implementação da história de usuário 3

- [X] T038 [US3] Fazer o mock da inativação seguir o contrato em apps/mobile/src/services/sectors/sectors-service.mock.js, apps/mobile/src/services/mocks/sectors-store.js e apps/mobile/src/services/mocks/sector-job-titles-store.js: bloquear só pelo vínculo com tipo de propriedade, devolver `details.propertyTypes` e `details.effects.pendingInvitationsCount`, retirar os cargos da lista do setor inativado, cancelar os convites pendentes do setor e responder 503 com o interruptor do Serviço de Usuários fora do ar; retirar o bloqueio por `linkedUsersCount` e por `MOCK_SECTOR_PENDING_INVITATIONS` (D15; data-model.md, 2.8 Mock; depende de T010)
- [X] T039 [P] [US3] Em apps/mobile/src/features/sectors/sector-presentation.js, criar a sigla do cargo a partir do nome, reaproveitando o cálculo de iniciais de apps/mobile/src/features/users/user-presentation.js, e as funções do complemento da confirmação e do bloqueio (D14 e D15; data-model.md, 2.4 Cargos do setor no detalhe, 2.5 Resposta da inativação usada pela tela.details.propertyTypes e 2.5 Resposta da inativação usada pela tela.details.effects.pendingInvitationsCount)
- [X] T040 [US3] Em apps/mobile/src/features/sectors/sector-dialogs.js, a confirmação recebe a quantidade de cargos — **texto provisório (UX/UI, item 3)** —, e o bloqueio usa os textos da seção 5.2 das Mensagens de Estrutura Organizacional, com **Ver colaboradores** e **Entendi**, no lugar de `SECTOR_INACTIVATION_BLOCKED_DIALOG` (D15; depende de T039)
- [X] T041 [US3] Mostrar em "Cargos do setor" a sigla, o nome e **Ver** de cada cargo em apps/mobile/src/features/sectors/components/SectorDetails/index.jsx, sem a quantidade de colaboradores por cargo (SPEC-011) e sem "Ver todos os cargos" até a resposta da UX/UI, item 5 (D14; depende de T039)
- [X] T042 [US3] Em apps/mobile/src/app/sectors/[id]/index.jsx, passar à confirmação a quantidade de itens de `getSectorJobTitles`, abrir o bloqueio a partir de `details` do 409 (data-model.md, 2.5 Resposta da inativação usada pela tela.details.propertyTypes e 2.5 Resposta da inativação usada pela tela.details.effects.pendingInvitationsCount) com **Ver colaboradores** levando a `/users?sectorId={id}`, tratar 503 com a mensagem da seção 3.2 das Mensagens e recarga, e tratar `NETWORK_ERROR` na inativação, na reativação e no carregamento com o aviso e o estado de sem conexão — **texto provisório (UX/UI, item 7)** (D11 e D15; depende de T040)
- [X] T043 [P] [US3] Ler o parâmetro de rota `sectorId` em apps/mobile/src/app/users/index.jsx e aplicá-lo como filtro inicial, com o chip, pelo filtro `sectorId` de apps/mobile/src/features/users/user-list-model.js (D15)

### Por último na história 3 (pode dar retrabalho)

- [X] T044 [P] [US3] Testes do bloco de ações em apps/mobile/src/features/sectors/__tests__/sector-screens.test.js: com `structures.sectors.update`, **Editar setor** e **Inativar setor** (ou **Reativar**) ficam num bloco no fim da tela, com a explicação do efeito; sem a permissão, o bloco não aparece (cenário 3)
- [X] T045 [US3] Tirar **Editar** e **Inativar** do card de resumo e criar o bloco de ações no fim do detalhe, com **Editar setor**, **Inativar setor** e **Reativar**, em apps/mobile/src/features/sectors/components/SectorDetails/index.jsx e apps/mobile/src/app/sectors/[id]/index.jsx — **texto provisório (UX/UI, item 4)** (D14)
- [X] T046 [US3] Tratar 412 na inativação com "Ver alterações": mostrar o que a outra pessoa alterou e oferecer **Cancelar** ou confirmar de novo sobre a versão atual, com o `ETag` dela, em apps/mobile/src/app/sectors/[id]/index.jsx, usando a comparação de T053 e com teste em apps/mobile/src/features/sectors/__tests__/sector-screens.test.js — **texto provisório (UX/UI, item 8)** (D15 e D16; caso de borda da versão desatualizada; depende de T053) — **Decisão da Bee em 2026-12-13 (opção A):** fica como o frame SET 06.46, sem "Ver alterações": "Ver situação atual" fecha o pop-up, a tela já mostra a versão atual recarregada, e quem quiser toca em **Inativar** de novo, com o `ETag` novo (teste "HTTP 412 mostra o SET 06.46" em apps/mobile/src/features/sectors/__tests__/sector-screens.test.js)
- [x] T068 [US3] Conferir as telas da história de usuário 3 com os frames do spec.md (SET 03, SET 03.3, SET 03.1, SET 03.2, SET 07) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa — Conferido em 2026-12-13 com os frames SET 06.32 a 06.48 exportados do Figma (a cota do MCP acabou): 06.37, 06.40 e 06.43 em captura; 06.38, 06.39 e 06.41 em teste, porque o mock não força esses estados no navegador. Resultado e divergências na descrição do PR #142

**Ponto de verificação**: a história 3 funciona sozinha no modo de mock; T033 a T036 e T044 verdes; T037 depois da SPEC-010

---

## Fase 6: História de usuário 4 - Editar os dados gerais do setor (Prioridade: P2)

**Objetivo**: a edição mostra "Antes de confirmar" só na troca de nome e "Ver alterações" com os valores no conflito (D16)

**Teste independente**: no modo de mock, trocar o nome e confirmar; trocar só o tipo; salvar com versão antiga

### Testes da história de usuário 4 ⚠️

- [X] T047 [P] [US4] Testes da regra do pop-up em apps/mobile/src/features/sectors/__tests__/sector-presentation.test.js: só o tipo mudou → sem pop-up; nome com espaço a mais nas pontas → sem pop-up; nome novo → pop-up (cenário 2; contracts/regras-do-aplicativo.md, seção 5)
- [X] T048 [P] [US4] Testes da edição em apps/mobile/src/features/sectors/__tests__/sector-screens.test.js: dados gerais sem seção de cargos, sem "Seção da edição" e com o aviso do histórico (cenário 1); "Antes de confirmar" com **Confirmar mesmo assim** e **Cancelar**, e **Cancelar** não chama `updateSector` (cenário 2); "Alterações salvas" depois de salvar, com o corpo de `updateSector` só com `name` e `type`, sem `jobTitleIds` (cenário 3; SC-007); descarte ao sair com alterações (cenário 5); `SECTOR_ALREADY_EXISTS` no campo Nome (cenário 6); `FORBIDDEN` mostra SET 07.2 (cenário 7); falha de rede ao salvar não altera nada (caso de borda)
- [ ] T049 [US4] Verificação manual, **depois da SPEC-012**: a troca de nome aparece no histórico do setor com o nome anterior e o novo (cenário 3; D5), conforme o [guia de validação](quickstart.md); resultado na descrição do PR

### Implementação da história de usuário 4

- [X] T050 [P] [US4] Criar em apps/mobile/src/features/sectors/sector-presentation.js a função que diz se o nome mudou, comparando os textos sem espaços nas pontas (D16)
- [X] T051 [US4] Criar o pop-up "Antes de confirmar" com o texto da seção 6.4 da Especificação de UX/UI em apps/mobile/src/features/sectors/sector-dialogs.js e abri-lo ao salvar só quando o nome mudou, em apps/mobile/src/app/sectors/[id]/edit.jsx, retirando o comentário `PENDENTE` sobre a ação que abre o pop-up (D16; depende de T050)
- [X] T052 [US4] Tratar `NETWORK_ERROR` ao salvar com o aviso de sem conexão em apps/mobile/src/app/sectors/[id]/edit.jsx — **texto provisório (UX/UI, item 7)** (D11)

### Por último na história 4 (pode dar retrabalho)

- [X] T053 [P] [US4] Criar em apps/mobile/src/features/sectors/sector-presentation.js a comparação de `name` e `type` entre a versão aberta e a atual, com o valor anterior e o novo de cada campo que difere, e testá-la em apps/mobile/src/features/sectors/__tests__/sector-presentation.test.js; se a SPEC-005 já tiver recebido merge, usar a função de comparação dela em vez de criar outra (D16; data-model.md, 2.6 Versões na edição em conflito)
- [X] T054 [US4] Trocar `sectorChangesDialog` por "Ver alterações" com os campos que diferem, o valor anterior e o novo, e as escolhas "Descartar minhas alterações" (fica com a versão atual) e "Revisar sobre a versão atual" (mantém as mudanças do colaborador, destaca os campos em conflito e salva com o `ETag` novo), em apps/mobile/src/features/sectors/sector-dialogs.js e apps/mobile/src/app/sectors/[id]/edit.jsx, com testes em apps/mobile/src/features/sectors/__tests__/sector-screens.test.js — **texto provisório (UX/UI, item 8)** (cenário 4; D16; data-model.md, 2.6 Versões na edição em conflito; contracts/regras-do-aplicativo.md, seção 5; depende de T053)
- [ ] T069 [US4] Conferir as telas da história de usuário 4 com os frames do spec.md (SET 04.1, SET 04, SET 04.5, SET 04.6, SET 04.7, SET 07.2) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 4 funciona sozinha; T047, T048, T053 e T054 verdes; T049 depois da SPEC-012

---

## Fase 7: História de usuário 5 - Exportar o relatório de setores em CSV (Prioridade: P2)

**Objetivo**: o CSV traz as mesmas linhas da lista filtrada, com `status=all` em "Todas", e a exportação no aplicativo mostra "Gerando relatório…" e permite tentar de novo (D2, D3 e D10)

**Teste independente**: no `org-api`, comparar as linhas do CSV com as da lista para cada filtro; no aplicativo, exportar com Hotel e "Todas" e simular uma falha

### Testes da história de usuário 5 ⚠️

- [X] T055 [P] [US5] Testes de contrato em services/org-api/tests/contract/test_sectors_report_contract.py: as linhas do CSV são as mesmas de `listSectors` em todas as páginas, para `presence`, `type`, `status` (inclusive `all`), `search` e combinações (cenários 1 e 2; SC-004); `sortBy` no relatório responde 400 `VALIDATION_ERROR` (D2); o evento `SectorsReportExported` traz `status: "all"` em `metadata.filters` e `rowCount` (cenário 5); sem `structures.sectors.read`, 403 (cenário 6); conferir que o teste existente de cabeçalho, BOM e separador cobre as colunas Setor, Tipo, Presença, Propriedades, Colaboradores e Status (cenário 4)
- [X] T056 [P] [US5] Teste de contrato em services/org-api/tests/contract/test_sectors_collaborators_contract.py: com o Serviço de Usuários fora do ar, o relatório responde 200 com a coluna Colaboradores vazia (caso de borda; D3)
- [X] T057 [P] [US5] Testes do aplicativo: em apps/mobile/src/services/__tests__/sectors-service.api.test.js, o relatório envia só `status`, `search`, `presence` e `type`, com o cabeçalho `Authorization` e sem token na URL (cenário 1); em apps/mobile/src/features/sectors/__tests__/sector-list-screen.test.js, com Hotel e "Todas" aplicados e a lista em Z–A, a exportação envia `presence=hotels` e `status=all`, sem ordem (cenários 1 e 2); durante a geração, o botão mostra "Gerando relatório…" e fica bloqueado; na falha, "Tentar novamente" repete com os mesmos filtros (cenário 3); a ação aparece também nos estados sem resultados, vazio e erro de carregamento (SET 01.2 a 01.4); sem permissão de leitura, a ação não aparece (cenário 6) (contracts/regras-do-aplicativo.md, seção 7)
- [ ] T058 [US5] Verificação manual: abrir no Excel em português do Brasil um arquivo exportado pelo aplicativo no modo API e conferir as colunas e os acentos (cenário 4), conforme o [guia de validação](quickstart.md); resultado na descrição do PR

### Implementação da história de usuário 5

- [X] T059 [US5] Em apps/mobile/src/app/sectors/index.jsx, exportar com os filtros e a busca aplicados (inclusive `status=all`), mostrar "Gerando relatório…" no botão bloqueado durante a geração, tratar `NETWORK_ERROR` com o aviso de sem conexão — **texto provisório (UX/UI, item 7)** — e manter a ação visível nos estados sem resultados, vazio e erro de carregamento, como mostram os frames SET 01.2 a 01.4 (D9, D10 e D11; data-model.md, 2.1 Estado da lista de setores.search e 2.1 Estado da lista de setores.filters.status)
- [X] T060 [US5] Acrescentar "Tentar novamente" à mensagem de falha da exportação, com os textos da seção 5.3 das Mensagens de Estrutura Organizacional, em apps/mobile/src/features/sectors/sector-dialogs.js e apps/mobile/src/app/sectors/index.jsx (D10)
- [ ] T070 [US5] Conferir as telas da história de usuário 5 com os frames do spec.md (SET 01.2) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a história 5 funciona sozinha; T055 a T057 verdes; T058 feito

---

## Fase 8: Acabamento e assuntos transversais

**Objetivo**: contrato sincronizado, verificações completas e textos provisórios rastreáveis

- [X] T061 Passar `listSectors` e `exportSectorsReport` a `IMPLEMENTADO` em docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml, com a linha do controle do documento atualizada; `inactivateSector` continua `AJUSTE_APROVADO` até a SPEC-010 (plano, "Contratos e decisões do acervo")
- [X] T062 [P] Conferir que cada texto provisório tem o comentário `PENDENTE` com o item do pedido à UX/UI e listá-los na descrição do PR, com a situação de cada resposta (itens 3 a 8 de "Pendências" do plano)
- [X] T063 Rodar `python -m ruff check services/org-api/src services/org-api/tests` e `python -m pytest services/org-api` na raiz e `npm test`, `npm run lint` e `npx tsc --noEmit` em `apps/mobile/`, e corrigir o que falhar
- [ ] T064 Fazer a conferência manual do [guia de validação](quickstart.md) nos modos de mock e API, registrando na descrição do PR cada estado da tabela de frames da spec como visto ou não visto (SC-003) e os cenários que esperam a SPEC-010 ou a SPEC-012
- [ ] T065 Depois do merge de cada dependência (SPEC-010 e SPEC-012) na `dev`, fazer o merge da `dev` nesta branch, concluir T037 e T049 e repetir T063

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências
- **Base (Fase 2)**: depende da Preparação; bloqueia a US1 e a US5. O backend (T002 a T009) e o aplicativo (T005, T010 e T011) podem seguir em paralelo
- **US2, US3 e US4 (Fases 4 a 6)**: podem começar logo depois da Preparação; a US3 usa o interruptor do mock de T010
- **Acabamento (Fase 8)**: depende das histórias

### Dependências entre histórias de usuário

- **US1 (P1)**: depende da Base
- **US2 (P1)**: independente
- **US3 (P2)**: independente; T046 usa a comparação de T053 (US4); T037 depende da SPEC-010
- **US4 (P2)**: independente; T049 depende da SPEC-012
- **US5 (P2)**: depende da Base; as tarefas da tela (T059 e T060) mexem em apps/mobile/src/app/sectors/index.jsx, como a US1, e por isso vêm depois de T020 a T023

### Dependências de outras specs e da UX/UI

| Tarefa | Espera |
| --- | --- |
| T037 | Merge da SPEC-010 (e, para a notificação, SPEC-028 e TASK-DOC-086) |
| T049 | Merge da SPEC-012 |
| T023, T025, T031, T040, T042, T045, T046, T052, T054 e T059 | Resposta da UX/UI para trocar o texto provisório; não bloqueiam a implementação, mas o PR só passa a pronto para revisão com elas |
| T041 ("Ver todos os cargos") | Resposta da UX/UI, item 5, para acrescentar o link |

### Dentro de cada história

- Os testes são escritos primeiro e falham antes da implementação
- Mock e serviços antes das telas
- As tarefas de "Por último" ficam depois do resto da história

### Oportunidades de paralelismo

- Na Base, o backend (T002 a T004 e T006 a T009) e o aplicativo (T005, T010 e T011) seguem em paralelo
- US2, US3 e US4 mexem em telas diferentes (`new.jsx`, `[id]/index.jsx` e `[id]/edit.jsx`) e podem seguir em paralelo com a US1; atenção a apps/mobile/src/features/sectors/sector-dialogs.js, apps/mobile/src/features/sectors/sector-presentation.js e apps/mobile/src/features/sectors/__tests__/sector-screens.test.js, compartilhados entre elas
- Os testes marcados com [P] de cada história podem ser escritos juntos

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Escrever juntos os testes da história de usuário 1:
Tarefa: "T012 Testes dos textos de carga em apps/mobile/src/features/sectors/__tests__/sector-list-pages.test.js"
Tarefa: "T013 Testes dos filtros em apps/mobile/src/features/sectors/__tests__/sector-list-filters.test.js"
Tarefa: "T015 Teste da tela de lista em apps/mobile/src/features/sectors/__tests__/sector-list-screen.test.js"
Tarefa: "T016 Teste de Vínculos em apps/mobile/src/features/links/__tests__/link-screens.test.js"

# Enquanto isso, no backend (Base):
Tarefa: "T006 Criar o enum StatusFilter em services/org-api/src/org_api/domain/status_filter.py"
```

---

## Estratégia de implementação

### MVP primeiro (Base e história de usuário 1)

1. Fase 1: Preparação
2. Fase 2: Base (`status=all` no `org-api` e mock)
3. Fase 3: lista de setores
4. **PARAR E VALIDAR**: lista nos modos de mock e API

### Entrega incremental

1. Base + US1 → lista nova (MVP)
2. US2 → cadastro
3. US3 → detalhe e inativação, no modo de mock
4. US4 → edição
5. US5 → relatório
6. Itens "Por último" de cada história, à medida que a UX/UI responde
7. Tarefas que dependem de outras specs (T037 e T049), depois dos merges

Tudo no mesmo PR (ADR-039, item 3); o PR passa a pronto para revisão quando a implementação termina e os textos provisórios foram validados pela UX/UI.

## Observações

- Tarefas [P] = arquivos diferentes, sem dependências
- O rótulo [História] liga a tarefa à história de usuário, para rastreabilidade
- Confirme que os testes falham antes de implementar
- Faça commit a cada tarefa ou grupo lógico de tarefas
- Os itens de UX/UI citados são os da lista numerada da seção "Pendências que não bloqueiam o plano" do [plano](plan.md): item 3 (quantidade de cargos), 4 (bloco de ações), 5 ("Ver todos os cargos"), 6 (Serviço de Usuários fora do ar), 7 (sem conexão) e 8 ("Ver alterações")
