---

description: "Lista de tarefas da SPEC-008 — Vínculos: setores do tipo, cargos do setor e cargo superior"
---

# Tarefas: Vínculos — setores do tipo, cargos do setor e cargo superior

**Entrada**: documentos de desenho em `specs/008-vinculos/`

**Tarefa no Suricato**: SPEC-008. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (decisões D1 a D15), [data-model.md](data-model.md), [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md) e [quickstart.md](quickstart.md)

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado. Quando o cenário não pode ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição). Os testes rodam no modo de mock do aplicativo (ADR-021), com Jest e `react-test-renderer`, como em `apps/mobile/src/features/links/__tests__/link-screens.test.js`.

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente. Só o aplicativo muda (D1): não há tarefa de `org-api`, de contrato nem de migração.

**Textos provisórios**: onde a tarefa cita "PENDENTE item N", o texto ou o desenho segue a recomendação da pendência N do plano, registrada na DEC-033, e o código leva o comentário `// PENDENTE: DEC-033 qN (item N do plano da SPEC-008)` até a resposta da UX/UI.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US5)
- Os caminhos são relativos à raiz do repositório

## Convenções de caminho

- **Aplicativo**: `apps/mobile/src/`
- **Testes das telas de Vínculos**: um arquivo por história em `apps/mobile/src/features/links/__tests__/`, cada um com o próprio cabeçalho de `jest.mock` (`expo-router`, `react-native-safe-area-context`, `KeyboardAwareScrollView`, `useHardwareBack`, `useDebouncedValue`, `useAuth`) e os auxiliares `render`, `texts`, `pressButton` e `toggle`, como em `link-screens.test.js`
- **Acervo**: `docs/`

---

## Fase 1: Preparação

**Objetivo**: confirmar o ponto de partida antes de mudar o código

- [X] T001 Rodar `npm test`, `npm run lint` e `npx tsc --noEmit` em `apps/mobile/` sobre a branch atual e registrar no PR as falhas que já existiam, para não atribuí-las a esta spec
- [X] T002 Conferir que o `spec.md` está com os ajustes da pendência 6 do plano (feitos em 2026-12-04) e que nenhum ajuste posterior do `spec.md` ficou sem reflexo no `plan.md` e neste arquivo; se houver, avisar o Tech Lead antes da Fase 3, em `specs/008-vinculos/spec.md`

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: mock pelo contrato, funções puras, componentes comuns e a reorganização dos módulos, que as histórias 1 a 4 usam

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

### Reorganização, sem mudança de comportamento (princípio IX: separada da regra)

- [X] T003 Mover `apps/mobile/src/features/properties/property-type-sectors-model.js` para `apps/mobile/src/features/links/link-blocked-removal.js`, com todas as exportações (`BLOCKED_PROPERTIES_PREVIEW`, `describeBlockedRemoval`, `typeSectorsErrorMessage` e `EMPTY_SELECTION_MESSAGE`), e mover para ele `describeBlockedJobTitles` e o auxiliar `occupantsOf` de `apps/mobile/src/features/links/link-messages.js`; mover o teste `apps/mobile/src/features/properties/__tests__/property-type-sectors-model.test.js` para `apps/mobile/src/features/links/__tests__/link-blocked-removal.test.js`; atualizar os imports em `apps/mobile/src/app/links/properties/[type].jsx` e `apps/mobile/src/app/links/sectors/[id].jsx`; sem mudar texto nem regra (D8)
- [X] T004 Mover `typeSectorsReachDialog` e `sectorRemovalBlockedDialog` de `apps/mobile/src/features/properties/property-dialogs.js` para `apps/mobile/src/features/links/link-dialogs.js` e atualizar o import em `apps/mobile/src/app/links/properties/[type].jsx`; sem mudar texto (D3 e D8; depende de T003)

### Mock de cliente pelo contrato (D8)

- [X] T005 [P] Em `apps/mobile/src/services/sectors/sectors-service.mock.js`, fazer `replacePropertyTypeSectors` e `replaceSectorJobTitles` seguirem o contrato: convite pendente não bloqueia a retirada (inclusive o `linkedUsersCount > 0 || pendingInvitationsCount > 0` da retirada de cargo), o 409 traz `details.effects.pendingInvitationsCount` com o total da operação e as contagens zeradas presentes, e a retirada só com convites é gravada; acrescentar em `apps/mobile/src/services/mocks/fixtures/property-sector-fixtures.js` e `apps/mobile/src/services/mocks/fixtures/sectors-fixtures.js` um setor e um cargo só com convites e um caso de 503 `SERVICE_UNAVAILABLE` na retirada (data-model.md §2)
- [X] T006 [P] Testes do mock em `apps/mobile/src/services/__tests__/sectors-service.test.js`: retirada só com convites aceita; 409 com `details.effects.pendingInvitationsCount` nas duas substituições; 503 sem aplicar nada; ajustar os testes que esperavam bloqueio por convite (depende de T005)

### Funções puras e componentes comuns

- [X] T007 Criar `countSelectionChanges(savedIds, selectedIds)` em `apps/mobile/src/features/links/link-messages.js`, pelo data-model.md §3 (`changesCount`, `isDirty`), e os testes da seção 1 de contracts/regras-do-aplicativo.md em `apps/mobile/src/features/links/__tests__/link-model.test.js` (D2; depende de T003, que mexe no mesmo arquivo)
- [X] T008 [P] Criar `apps/mobile/src/features/links/created-item-handoff.js` com `startCreatedItemHandoff(kind)`, `offerCreatedItem(kind, item)` e `takeCreatedItem(kind)`, pelo data-model.md §5 (`awaiting`, `item`), e os testes unitários em `apps/mobile/src/features/links/__tests__/created-item-handoff.test.js`: entrega única, `offer` ignorado sem espera do mesmo tipo, limpeza ao `take` (D6) *(revista pela DEC-045 em T070)*
- [X] T009 Transformar `apps/mobile/src/features/links/components/SelectionActions/index.jsx` na barra de ação fixa (D2): renderizada fora do `ScrollView` pela tela, no estilo `actionBar` de `apps/mobile/src/app/properties/index.jsx`; **Cancelar** como `BUTTON_STYLES.CLEAR`; propriedade `changesCount` que forma **Salvar alterações (N)** ou **Salvar alterações** com 0, desabilitado com 0; "Enviando…" durante a gravação; **Recarregar e revisar** no conflito (PENDENTE item 1); testes em `apps/mobile/src/features/links/__tests__/selection-actions.test.js` (depende de T007)
- [X] T010 [P] Em `apps/mobile/src/features/links/components/LinkChecklist/index.jsx`, acrescentar a propriedade `footer`, mostrada depois das caixas de seleção (D5), e a propriedade `onClear`, que mostra **Limpar seleção** como botão de texto ao lado do contador, desabilitado com 0 marcados e ausente com `disabled` (D4, PENDENTE item 2); testes em `apps/mobile/src/features/links/__tests__/link-card.test.js`
- [X] T011 Em `apps/mobile/src/features/links/link-dialogs.js`, trocar a ação de `discardChangesDialog` para **Sim, descartar** (PENDENTE item 1) e criar `blockedRemovalWithCollaboratorsDialog({ title, description, onShowCollaborators })` com **Ver colaboradores** e **Entendi** (DOC-066 b8); testes em `apps/mobile/src/features/links/__tests__/link-model.test.js` (depende de T004)
- [X] T012 [P] Leitura dos filtros da lista de usuários pela rota (`propertyId`, `sectorId` e `jobTitleId`) numa função única em `apps/mobile/src/features/users/user-list-model.js`, usada por `apps/mobile/src/app/users/index.jsx` ao abrir; se a SPEC-005, a SPEC-006 ou a SPEC-007 já a tiverem entregue na `dev`, só reutilizá-la (conflito 7 do plano); testes em `apps/mobile/src/features/users/__tests__/user-list-and-inactivation.test.js` (D8)
- [X] T013 [P] Aplicar `JOB_TITLE_FORM_PERMISSIONS` (`apps/mobile/src/services/permissions/permissions-service.js`) a um auxiliar `canCreateJobTitle(permissions)` em `apps/mobile/src/features/links/link-permissions.js`, que recebe as permissões da sessão, e não a lista de `linkPermissionsOf`, como em `apps/mobile/src/app/job-titles/index.jsx`; testes em `apps/mobile/src/features/links/__tests__/link-model.test.js`, incluindo um usuário sem o papel `admin` com as três permissões, que vê o botão (D13)

**Ponto de verificação**: `npm test` verde em `apps/mobile/`; as telas ainda com o comportamento antigo, exceto os rótulos de T009 e T011, cujos testes antigos em `link-screens.test.js` são ajustados em cada história

---

## Fase 3: História de usuário 1 - Editar os setores de um tipo de propriedade (Prioridade: P1) 🎯 MVP

**Objetivo**: Vínculos → Propriedades no desenho de VINC 03.1, 03.2, 09.1, 10.1, 11.1, 12.1 e 14, com barra fixa, contagem de mudanças, aviso de alcance revisado, **Limpar seleção** e bloqueio sem convites

**Teste independente**: com um tipo que tenha setores, marcar um setor novo, salvar pelo aviso de alcance e ver "Alterações salvas" e a lista atualizada

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

> Em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js` (arquivo novo, com o cabeçalho de mocks das Convenções). Escreva-os primeiro e confirme que falham.

- [X] T014 [US1] Cenário 1: Propriedades mostra Sede e Hotéis com "N setores" e "Pode editar", sem quantidade de propriedades (FR-017); quem só consulta vê "Só consulta" (`apps/mobile/src/app/links/properties/index.jsx`)
- [X] T015 [US1] Cenário 2: marcar um setor e desmarcar outro mostra **Salvar alterações (2)** habilitado e **Cancelar**; desfazer volta a **Salvar alterações** desabilitado; setor inativo fora da lista do tipo não é oferecido, e setor já vinculado que ficou inativo aparece marcado, para poder ser desmarcado (data-model.md §3 `choices`) (seção 1 e 2 de contracts/regras-do-aplicativo.md), em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js`
- [X] T016 [US1] Cenário 3: salvar abre **Esta troca vale para todo o tipo** com **Salvar troca** e **Voltar**; `replacePropertyTypeSectors` só é chamado depois de **Salvar troca**, com a lista completa e o `ETag`; **Voltar** fecha sem gravar e mantém a seleção; o texto não tem dígitos de quantidade, em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js`
- [X] T017 [US1] Cenário 4: gravação com sucesso mostra "Alterações salvas" com **Fechar**, e o botão volta a **Salvar alterações** desabilitado, em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js`
- [X] T018 [US1] Cenário 5: com mudanças, **Cancelar** e o voltar do cabeçalho abrem **Descartar alterações?** com **Sim, descartar** e **Continuar editando**; sem mudanças, a tela fecha sem perguntar, em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js`
- [X] T019 [US1] Cenário 6: com 412, nada é gravado, aparece "Esta lista foi alterada" e o botão vira **Recarregar e revisar**, que relê a lista e o `ETag` sem reenviar, em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js`
- [X] T020 [US1] Cenário 7: retirada de setor com usuários ativos mostra o bloqueio com as propriedades e os usuários ativos, **Ver colaboradores** e **Entendi**, sem convites como impedimento; o complemento dos convites aparece só com `details.effects.pendingInvitationsCount` > 0, sem "e quem enviou cada um será avisado" (PENDENTE item 4); **Ver colaboradores** abre `/users` com `sectorId` do primeiro setor de `details.sectors`; retirada só com convites é gravada, em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js`
- [X] T021 [US1] Cenário 8: com nenhum setor marcado, salvar mostra "Selecione ao menos um setor para o tipo." e não chama `replacePropertyTypeSectors`, em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js`
- [X] T022 [US1] Cenário 9: **Limpar seleção** desmarca todos, o contador vai a "0 de Y selecionados" e o botão mostra **Salvar alterações (Y)**; **Limpar seleção** fica desabilitado com 0 marcados, em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js`
- [X] T023 [US1] Casos de borda: só consulta (caixas desabilitadas, sem barra, sem **Limpar seleção** e sem "+ Adicionar setor"); sem permissão de leitura (estado "sem permissão"); 503 e falha de rede na gravação (aviso de erro, seleção mantida, nova tentativa pelo mesmo botão); 400 e 403 (mensagens da seção 4.5 das Mensagens de Estrutura Organizacional), em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js`

### Implementação da história de usuário 1

- [X] T024 [P] [US1] Em `apps/mobile/src/features/links/link-dialogs.js`, trocar `typeSectorsReachDialog` para **Esta troca vale para todo o tipo**, com o texto sem quantidade de propriedades e as ações **Salvar troca** (não fecha sozinha) e **Voltar** (D3, PENDENTE item 1)
- [X] T025 [P] [US1] Em `apps/mobile/src/features/links/link-blocked-removal.js`, reescrever `describeBlockedRemoval` com o texto da seção 4.5 das Mensagens de Estrutura Organizacional: sem convites como impedimento, lista "Propriedades que impediram a retirada" só com usuários ativos, e o complemento dos convites a partir de `details.effects.pendingInvitationsCount` (D8, PENDENTE item 4); ajustar `apps/mobile/src/features/links/__tests__/link-blocked-removal.test.js`
- [X] T026 [US1] Em `apps/mobile/src/app/links/properties/[type].jsx`: barra fixa fora do `ScrollView` com `changesCount` (T009); "+ Adicionar setor" pelo `footer` do `LinkChecklist`, `BUTTON_STYLES.OUTLINE` de largura total (D5); **Limpar seleção** por `onClear` (D4); o bloqueio pelo `blockedRemovalWithCollaboratorsDialog`, com **Ver colaboradores** levando a `/users?sectorId=<id>` (D8); **Recarregar e revisar** no conflito; data-model.md §3 (`choices`, `saved`, `selectedIds`, `changesCount`, `isDirty`, `isConflict`) (depende de T009 a T012, T024 e T025) *(revista pela DEC-045 em T079)*
- [X] T027 [US1] Ajustar em `apps/mobile/src/features/links/__tests__/link-screens.test.js` os testes de "Propriedades → setores do tipo" que esperavam **Aplicar a todas**, **Recarregar**, **Descartar** ou o "+ Adicionar setor" no cabeçalho do bloco, ou movê-los para `link-property-type-sectors.test.js` sem duplicar (depende de T026)
- [X] T087 [US1] Conferir as telas da história de usuário 1 com os frames do spec.md (VINC 03, VINC 03.1, VINC 03.2, VINC 14, VINC 09.1, VINC 10.1, VINC 11.1, VINC 12.1, PROP 06.3, VINC 15, VINC 16.1) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa *(feita sobre os frames VINC 03.x a 16; refeita sobre os VINC 08.xx em T119)*

**Ponto de verificação**: a história 1 funciona e é testada sozinha; T014 a T023 verdes

---

## Fase 4: História de usuário 2 - Editar os cargos de um setor (Prioridade: P1)

**Objetivo**: Vínculos → Setores no desenho de VINC 04.1, 04.2, 09.2, 10.2, 11.2 e 12.2, com o botão fixo de adicionar setor, a barra fixa da seleção e o bloqueio de cargo com **Ver colaboradores**

**Teste independente**: abrir um setor, marcar um cargo e salvar; o cargo passa a constar do setor

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

> Em `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js` (arquivo novo, com o cabeçalho de mocks das Convenções).

- [X] T028 [US2] Cenário 1: a lista de setores mostra busca, **Filtros**, cards com nome, tipos de propriedade, situação e quantidade de cargos, paginação e **Adicionar setor** na barra fixa, só com `structures.sectors.create` e fora dos estados vazio e sem permissão (`apps/mobile/src/app/links/sectors/index.jsx`)
- [X] T029 [US2] Cenário 2: busca sem resultado mostra o estado "sem resultados" com **Limpar busca**, que limpa a busca e os filtros, em `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js`
- [X] T030 [US2] Cenário 3: na seleção "Cargos do setor", contador, **Salvar alterações (N)**, **Cancelar**, "Alterações salvas" e **Sim, descartar**, como em T015, T017 e T018, em `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js`
- [X] T031 [US2] Cenário 4: desmarcar todos os cargos e salvar envia `jobTitleIds: []` e mostra "Alterações salvas", em `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js`
- [X] T032 [US2] Cenário 5: retirada de cargo com ocupantes mostra "Não é possível retirar o cargo" (um) ou "Não é possível retirar os cargos" (vários), com "{cargo}: {n} ocupantes", **Ver colaboradores** e **Entendi**, sem convites como impedimento; complemento dos convites como em T020; **Ver colaboradores** abre `/users` com `jobTitleId` do primeiro cargo de `details.jobTitles`; retirada só com convites é gravada, em `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js`
- [X] T033 [US2] Cenário 6: com 412, "Esta lista foi alterada" e **Recarregar e revisar**, sem sobrescrever, em `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js`
- [X] T034 [US2] Cenário 7: com `SECTOR_ALREADY_INACTIVE`, aparece a mensagem de setor inativo e nada muda, em `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js`
- [X] T035 [US2] Casos de borda e D13: "+ Adicionar cargo" só com todas as `JOB_TITLE_FORM_PERMISSIONS` (usuário só com `structures.jobTitles.create` não o vê); só consulta sem barra; 503 com o Serviço de Usuários indisponível mantém a seleção; sem permissão de leitura (estado "sem permissão", com o título mantido) na lista e na seleção; erro de carregamento (503 e falha de rede) com **Tentar novamente**, em `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js` *(revista pela DEC-045 em T074)*

### Implementação da história de usuário 2

- [X] T036 [P] [US2] Em `apps/mobile/src/features/links/link-blocked-removal.js`, reescrever `describeBlockedJobTitles` com os textos da seção 5.1 do Conteúdo e Mensagens — Vínculos, sem convites como impedimento e com o complemento a partir de `details.effects.pendingInvitationsCount` (D8, PENDENTE item 4); ajustar `apps/mobile/src/features/links/__tests__/link-blocked-removal.test.js`
- [X] T037 [P] [US2] Em `apps/mobile/src/app/links/sectors/index.jsx`, mover **Adicionar setor** do topo para a barra fixa no rodapé, no padrão de `apps/mobile/src/app/properties/index.jsx`, fora dos estados vazio e sem permissão (D9)
- [X] T038 [US2] Em `apps/mobile/src/app/links/sectors/[id].jsx`: barra fixa com `changesCount`; "+ Adicionar cargo" pelo `footer`, só com `canCreateJobTitle` (D5 e D13); o bloqueio pelo `blockedRemovalWithCollaboratorsDialog`, com **Ver colaboradores** levando a `/users?jobTitleId=<id>` (D8); **Recarregar e revisar**; data-model.md §3 (`choices`, `saved`, `selectedIds`, `changesCount`, `isDirty`, `isConflict`) (depende de T009 a T013 e T036) *(revista pela DEC-045 em T080)*
- [X] T039 [US2] Ajustar em `apps/mobile/src/features/links/__tests__/link-screens.test.js` os testes de "Setores → cargos do setor" afetados pelos novos rótulos e pela barra fixa, ou movê-los para `link-sector-job-titles.test.js` sem duplicar (depende de T038)
- [X] T088 [US2] Conferir as telas da história de usuário 2 com os frames do spec.md (VINC 04.1, VINC 04.1.3, VINC 04.2, VINC 09.2, VINC 10.2, VINC 12.2, VINC 11.2, VINC 16) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa *(feita sobre os frames VINC 03.x a 16; refeita sobre os VINC 08.xx em T119)*

**Ponto de verificação**: as histórias 1 e 2 funcionam de forma independente

---

## Fase 5: História de usuário 3 - Definir o cargo superior de um cargo (Prioridade: P1)

**Objetivo**: Vínculos → Cargos no desenho de VINC 05.1, 05.2, 05.2.2, 13.1 e 13.2, com a barra fixa do cargo superior, a recusa mantida no campo e o bloco de perfis preservado

**Teste independente**: abrir um cargo, escolher outro cargo ativo como superior e salvar; a lista mostra o novo cargo superior

### Testes da história de usuário 3 (ao menos um por cenário de aceite) ⚠️

> Em `apps/mobile/src/features/links/__tests__/link-job-title-parent.test.js` (arquivo novo, com o cabeçalho de mocks das Convenções).

- [X] T040 [US3] Cenário 1: a lista de cargos mostra cards com nome, "Cargo superior: {cargo}" ou "Sem cargo superior", situação e quantidade de perfis, busca, **Filtros**, paginação e **Adicionar cargo** na barra fixa, só com todas as `JOB_TITLE_FORM_PERMISSIONS` (D9 e D13; `apps/mobile/src/app/links/job-titles/index.jsx`)
- [X] T041 [US3] Cenário 2: a tela abre com "Cargo superior — {cargo}", "Defina quem fica acima deste cargo.", o bloco "Árvore de cargos", o seletor sem o próprio cargo e os de baixo (DEC-014) e a opção "Sem cargo superior", em `apps/mobile/src/features/links/__tests__/link-job-title-parent.test.js`
- [X] T042 [US3] Cenário 3: mudar a escolha mostra **Salvar alterações (1)**; salvar chama só `updateJobTitleParent` com `{ parentJobTitleId }` ("Sem cargo superior" como `null`), sem chamar `replaceJobTitleRoles` nem enviar o nome, em `apps/mobile/src/features/links/__tests__/link-job-title-parent.test.js`
- [X] T043 [US3] Cenário 4: com a árvore alterada no mock depois da carga, `JOB_TITLE_HIERARCHY_CYCLE` mostra a mensagem no campo, mantém a escolha e desabilita o salvar; escolher outro cargo o reabilita, em `apps/mobile/src/features/links/__tests__/link-job-title-parent.test.js`
- [X] T044 [US3] Cenário 5: com o cargo escolhido inativado no mock depois da carga, a mensagem de cargo inativo aparece no campo e o salvar fica desabilitado, em `apps/mobile/src/features/links/__tests__/link-job-title-parent.test.js`
- [X] T045 [US3] Cenário 6: com um único cargo cadastrado, aparece "Nenhum cargo disponível" com **Adicionar cargo**, só com todas as `JOB_TITLE_FORM_PERMISSIONS`, em `apps/mobile/src/features/links/__tests__/link-job-title-parent.test.js`
- [X] T046 [US3] Bloco de perfis preservado (D7): continua com **Cancelar** e "Salvar perfil" dentro do bloco, grava só os perfis, e sair com mudança só nos perfis pede o descarte; casos de borda da lista e da tela do cargo superior: sem permissão de leitura (estado "sem permissão", com o título mantido) e erro de carregamento (503 e falha de rede) com **Tentar novamente**, em `apps/mobile/src/features/links/__tests__/link-job-title-parent.test.js`

### Implementação da história de usuário 3

- [X] T047 [P] [US3] Em `apps/mobile/src/app/links/job-titles/index.jsx`, mover **Adicionar cargo** para a barra fixa no rodapé e condicioná-lo a `canCreateJobTitle` (D9 e D13)
- [X] T048 [US3] Em `apps/mobile/src/app/links/job-titles/[id].jsx`: título "Cargo superior — {cargo}" e subtítulo; bloco "Árvore de cargos" com o campo "Cargo superior" e a ajuda; barra fixa só do cargo superior, com `changesCount` 0 ou 1; recusa que mantém a escolha e acrescenta o cargo a `rejectedParentIds`, com salvar desabilitado enquanto a escolha estiver nele; **Adicionar cargo** do estado vazio com `canCreateJobTitle`; bloco de perfis abaixo, com os próprios **Cancelar** e "Salvar perfil" (PENDENTE item 3); data-model.md §4 (`savedParent`, enviado como `null` quando vazio; `selectedParent`; `parentOptions`; `rejectedParentIds`; `parentFieldError`; `changesCount`; salvar habilitado) (D7; depende de T009 e T013)
- [X] T049 [US3] Ajustar em `apps/mobile/src/features/links/__tests__/link-screens.test.js` os testes de "Cargos → perfis e cargo superior" afetados (título, rótulos, a recusa que antes tirava a opção e voltava à escolha gravada), ou movê-los para `link-job-title-parent.test.js` sem duplicar (depende de T048)
- [X] T089 [US3] Conferir as telas da história de usuário 3 com os frames do spec.md (VINC 05.1, VINC 05.2, VINC 13.1, VINC 13.2, VINC 05.2.2) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa *(feita sobre os frames VINC 03.x a 16; refeita sobre os VINC 08.xx em T119)*

**Ponto de verificação**: as histórias 1, 2 e 3 funcionam de forma independente

---

## Fase 6: História de usuário 4 - Cadastros de setor e de cargo abertos pelos botões de adicionar (Prioridade: P2)

**Objetivo**: os botões de adicionar de Vínculos abrem os mesmos cadastros das telas de setores e de cargos, e a volta traz o item novo já marcado (FR-018); desde a DEC-045, o cadastro é aberto pela lista completa e volta a ela (Fase 6A)

**Teste independente**: tocar em "+ Adicionar setor" numa seleção, concluir o cadastro e ver o setor novo marcado, sem gravação até **Salvar alterações**

### Testes da história de usuário 4 (ao menos um por cenário de aceite) ⚠️

> Em `apps/mobile/src/features/links/__tests__/link-created-item.test.js` (arquivo novo, com o cabeçalho de mocks das Convenções), salvo indicação.

- [ ] T050 [US4] Cenários 1 e 2 (dependência da SPEC-006, da SPEC-007 e da SPEC-014): depois do merge delas na `dev` e de um novo merge nesta branch, rodar os testes de cadastro delas (`apps/mobile/src/features/sectors/__tests__/sector-screens.test.js` e `apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js`) e conferir "Etapa X de 2", "Rascunho salvo", barra fixa, setor sem cargos e cargo com ao menos um perfil e sem setor; registrar o resultado no PR. Antes do merge delas, registrar no PR que os cenários seguem pendentes dessa dependência (D11). Se o merge delas não vier em até 3 dias úteis depois de o restante do PR ficar pronto, os cenários 1 e 2 saem da spec e viram spec de continuação, com aprovação de quem responde pelo papel de PO num comentário (`AGENTS.md`, regra 9 de Spec-Driven Development)
- [X] T051 [US4] Cenário 3: **Adicionar setor** e **Adicionar cargo** das listas de Vínculos e **Adicionar cargo** do estado vazio do cargo superior abrem `/sectors/new` e `/job-titles/new` sem `origin`; "+ Adicionar setor" e "+ Adicionar cargo" das seleções abrem com `origin=links`, em `apps/mobile/src/features/links/__tests__/link-created-item.test.js` *(revista pela DEC-045 em T076)*
- [X] T052 [US4] Cenário 4: com um setor já marcado na seleção, abrir o cadastro, concluir e voltar: o setor novo aparece marcado, a marca anterior continua, o botão mostra **Salvar alterações (2)** e nenhuma substituição foi chamada; o mesmo para o cargo nos cargos do setor; cancelar o cadastro volta sem marcar nada, em `apps/mobile/src/features/links/__tests__/link-created-item.test.js` *(revista pela DEC-045 em T076)*
- [X] T053 [US4] Cadastro com `origin=links`: em `apps/mobile/src/features/sectors/__tests__/sector-screens.test.js` e `apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js`, concluir chama `offerCreatedItem` e `router.back()`, sem a confirmação de três ações; sem `origin`, a confirmação continua; cargo com falha em `replaceJobTitleRoles` mostra "Perfis não gravados" e, ao fechar, oferece o cargo e volta *(revista pela DEC-045 em T081)*

### Implementação da história de usuário 4

- [X] T054 [P] [US4] Em `apps/mobile/src/app/sectors/new.jsx`, ler `origin` da rota e, com `origin=links`, ao concluir chamar `offerCreatedItem("sector", { id, name })` e `router.back()` em vez da confirmação de conclusão; sem o parâmetro, nada muda (D6) *(revista pela DEC-045 em T081)*
- [X] T055 [P] [US4] Em `apps/mobile/src/app/job-titles/new.jsx`, o mesmo com `offerCreatedItem("jobTitle", …)`, inclusive depois do pop-up "Perfis não gravados", ao ser fechado (D6) *(revista pela DEC-045 em T081)*
- [X] T056 [US4] Em `apps/mobile/src/app/links/properties/[type].jsx` e `apps/mobile/src/app/links/sectors/[id].jsx`, chamar `startCreatedItemHandoff` antes de abrir o cadastro com `origin=links` e, no `useFocusEffect` que relê os itens ativos, chamar `takeCreatedItem` e marcar o item se ele estiver entre as opções, mantendo a seleção em andamento; data-model.md §5 (`awaiting`, `item`) (D6; depende de T008, T026, T038, T054 e T055) *(revista pela DEC-045 em T079 e T080)*
- [X] T090 [US4] Conferir as telas da história de usuário 4 com os frames do spec.md (VINC 07.1, VINC 07.3) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa *(feita sobre os frames VINC 03.x a 16; refeita sobre os VINC 08.xx em T119)*

**Ponto de verificação**: as histórias 1 a 4 funcionam de forma independente

---

## Fase 6A: Ajuste da DEC-045 — seleções só com os vinculados e lista completa (US1, US2 e US4)

**Objetivo**: as seleções VINC 03.2 e 04.2 mostram só os itens vinculados, e o "+ Adicionar" abre a lista completa dos VINC 15, 16 e 16.1, com "+ Cadastrar novo" dentro dela (DEC-045, Bee, 2026-12-07; sessão de clarificação de 2026-12-07; FR-002 e FR-018; D5, D6, D13, D14 e D15)

**Teste independente**: abrir Hotéis, ver só os setores do tipo, tocar em "+ Adicionar setor", escolher dois setores, tocar em "Adicionar 2 setores" e ver **Salvar alterações (2)** na seleção, sem gravação até **Salvar troca**

> Revê o que T008, T026, T035, T038, T051 a T053 e T056 entregaram; os testes antigos dessas tarefas são ajustados aqui, sem duplicar. Onde a tarefa cita "PENDENTE item 7", o código leva `// PENDENTE: DEC-046 qN (item 7 do plano da SPEC-008)` até a resposta da UX/UI.

### Base

- [X] T070 Trocar `apps/mobile/src/features/links/created-item-handoff.js` por `apps/mobile/src/features/links/item-handoff.js`, com `HANDOFF_KINDS` (`sectorsToAdd`, `jobTitlesToAdd`, `createdSector`, `createdJobTitle`), uma espera por tipo e as funções `startItemHandoff(kind, context)`, `getItemHandoffContext(kind)`, `offerItemHandoff(kind, value)` e `takeItemHandoff(kind)` (data-model.md §5, D6 revista); atualizar os imports de `apps/mobile/src/app/links/properties/[type].jsx`, `apps/mobile/src/app/links/sectors/[id].jsx`, `apps/mobile/src/app/sectors/new.jsx` e `apps/mobile/src/app/job-titles/new.jsx`; trocar o teste por `apps/mobile/src/features/links/__tests__/item-handoff.test.js`, com entrega única, `offer` ignorado sem espera, contexto lido pela tela de destino e duas esperas de tipos diferentes abertas ao mesmo tempo sem se sobrescrever
- [X] T071 [P] Em `apps/mobile/src/features/links/components/SelectionActions/index.jsx`, acrescentar a propriedade opcional `saveLabel`, que substitui o rótulo **Salvar alterações (N)** e mantém o salvar desabilitado com `changesCount` 0 (D15); teste em `apps/mobile/src/features/links/__tests__/selection-actions.test.js`

### Testes (ao menos um por cenário de aceite novo ou revisto) ⚠️

- [X] T072 [US1] Cenário 10 da história 1: a seleção mostra só os setores do tipo, com "X de Y selecionados" sobre eles, e não chama `listSectors`; setor do tipo que ficou inativo aparece marcado, em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js` (seção 2 de contracts/regras-do-aplicativo.md)
- [X] T073 [US1] Cenário 11 da história 1, lado da seleção: "+ Adicionar setor" aparece para quem pode editar o tipo, inclusive no estado vazio, e não para quem só consulta; abre `/links/properties/add-sectors` com `type` e o contexto `{ lockedIds }`; na volta com dois setores, eles aparecem marcados, as marcas anteriores continuam, o botão mostra **Salvar alterações (2)** e `replacePropertyTypeSectors` não é chamado; **Recarregar e revisar** descarta os setores acrescentados, em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js`
- [X] T074 [US2] Cenário 8 da história 2, lado da seleção: só os cargos do setor, sem chamar `listJobTitles`; "+ Adicionar cargo" para quem pode editar os cargos do setor, sem exigir `JOB_TITLE_FORM_PERMISSIONS`; abre `/links/sectors/add-job-titles` com `sectorId` e o contexto `{ lockedIds, name }`; volta com os cargos marcados, sem gravar, em `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js` (seção 3 de contracts/regras-do-aplicativo.md)
- [X] T075 [US1] [US2] Cenários 11 e 12 da história 1 e 8 da história 2, lado da lista completa: textos dos VINC 15 e 16; leitura sem `status`, 8 por página, com a busca; "· já vinculado" desabilitado; "N novos selecionados" e "Adicionar N setores/cargos" no singular e no plural, desabilitado com 0; escolha mantida entre buscas e **Mostrar mais**; sem resultados do VINC 16.1; "+ Cadastrar novo" com e sem permissão (D13); **Adicionar N** oferece os itens e volta sem gravar; **Cancelar** com e sem escolha (PENDENTE item 7); sem contexto volta à seleção; erro de carregamento com **Tentar novamente**, em `apps/mobile/src/features/links/__tests__/link-add-list.test.js` (arquivo novo, seção 5A de contracts/regras-do-aplicativo.md)
- [X] T076 [US4] Cenários 3 e 4 da história 4 revistos: "+ Cadastrar novo setor" e "+ Cadastrar novo cargo" da lista completa abrem `/sectors/new` e `/job-titles/new` com `origin=links`; os botões das listas e o do estado vazio do cargo superior, sem `origin`; concluir o cadastro volta à lista completa com o item entre os novos selecionados, e **Adicionar N** o leva marcado à seleção, sem gravar; cancelar o cadastro volta sem marcar nada; ajustar os testes de T051 e T052, em `apps/mobile/src/features/links/__tests__/link-created-item.test.js`

### Implementação

- [X] T077 [US1] [US2] Criar `apps/mobile/src/features/links/components/LinkAddList/index.jsx` pelo D15 e pelo data-model.md §6: cabeçalho, `LinkSection`, busca com `useDebouncedValue`, `useLoadMoreList` com 8 por página, linhas no estilo do `LinkChecklist` com "· já vinculado", `picked`, contador, `LinkLoadMore`, estados de carregando, erro, sem resultados e vazio (PENDENTE item 7), "+ Cadastrar novo" com a passagem `createdSector` ou `createdJobTitle`, barra fixa pelo `SelectionActions` com `saveLabel` e saída pelo `useLeaveGuard` (PENDENTE item 7) (depende de T070 e T071)
- [X] T078 [US1] [US2] Criar `apps/mobile/src/app/links/properties/add-sectors.jsx` (VINC 15, `listSectors`, `structures.sectors.create`) e `apps/mobile/src/app/links/sectors/add-job-titles.jsx` (VINC 16 e 16.1, `listJobTitles`, `canCreateJobTitle`), que montam o `LinkAddList` com os textos de cada lista; sem a permissão de editar a seleção, o estado "sem permissão" (D15; depende de T077)
- [X] T079 [US1] Em `apps/mobile/src/app/links/properties/[type].jsx`: `choices` só com os setores do tipo e os acrescentados pela lista completa (D14, data-model.md §3); a carga sem `listAllActiveSectors`; o `useFocusEffect` só com `takeItemHandoff("sectorsToAdd")`; "+ Adicionar setor" com `startItemHandoff("sectorsToAdd", { lockedIds })` e a rota da lista completa, para quem pode editar, também no estado vazio (PENDENTE item 7); **Recarregar e revisar** descarta os acrescentados (depende de T070 e T078)
- [X] T080 [US2] Em `apps/mobile/src/app/links/sectors/[id].jsx`, o mesmo de T079 para os cargos do setor, com `jobTitlesToAdd`, `{ lockedIds, name }` e o "+ Adicionar cargo" sem `canCreateJobTitle` (D13 revista, D14; depende de T070 e T078)
- [X] T081 [P] [US4] Em `apps/mobile/src/app/sectors/new.jsx` e `apps/mobile/src/app/job-titles/new.jsx`, com `origin=links`, oferecer o item como `createdSector` ou `createdJobTitle` pelo `offerItemHandoff`, inclusive depois de "Perfis não gravados"; ajustar os testes de T053 em `apps/mobile/src/features/sectors/__tests__/sector-screens.test.js` e `apps/mobile/src/features/job-titles/__tests__/job-title-screens.test.js` (D6 revista; depende de T070)
- [X] T082 Tirar `listAllActiveSectors` e `listAllActiveJobTitles` de `apps/mobile/src/features/links/link-loaders.js` se nenhuma tela os usar mais depois de T079 e T080, com os testes deles (D14). Saiu só `listAllActiveSectors`: `listAllActiveJobTitles` continua, usado pelo seletor do cargo superior em `apps/mobile/src/app/links/job-titles/[id].jsx`

### Documentos

- [X] T083 [P] [US5] Em `docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md` (5.3, 6.2 e 6.3) e em `docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md`, trocar o fluxo do "Adicionar" registrado por T058 e T059 (DOC-071 q4) pelo da DEC-045: seleção só com os vinculados, lista completa dos VINC 15, 16 e 16.1 e "+ Cadastrar novo" dentro dela, citando Bee, 2026-12-07 e a DEC-045 (D12 revista)
- [X] T084 Registrar a pendência 7 do plano na aba Decisões do Suricato como decisão de tela, com as três recomendações (DEC-046, 2026-12-07); citar o id no plano e no PR. Quando houver resposta diferente da recomendação, ajustar o código e os testes marcados "PENDENTE item 7"
- [X] T085 [P] Atualizar `specs/008-vinculos/quickstart.md` (roteiro da seção 2 com a seleção só com os vinculados e a lista completa, e os passos novos dos VINC 15, 16 e 16.1) e `apps/mobile/docs/product-status.md` (situação de Vínculos)
- [X] T086 Rodar `npm test`, `npm run lint` e `npx tsc --noEmit` em `apps/mobile/` e registrar o resultado no PR

**Ponto de verificação**: os cenários 10 a 12 da história 1, o 8 da história 2 e os 3 e 4 revistos da história 4 verdes; nenhum uso de `created-item-handoff.js`

---

## Fase 6B: Ajuste da revisão dos frames de 2026-12-09 — vale a tela (US1, US2, US4 e US5)

**Objetivo**: as seleções VINC 08.06 e 08.29 mostram todos os itens ativos, com os vinculados marcados; o "+ Adicionar" abre direto o cadastro e volta com o item marcado (VINC 08.13 e 08.34), sem lista completa; e os bloqueios VINC 08.20 e 08.41 têm só **Entendi** (esclarecimento de 2026-12-09 do spec.md, que substitui a DEC-045 e a DOC-066 b8 nesta spec; FR-002, FR-008 e FR-018; D5, D6, D8, D12, D13 e D14 revistas, D15 sai)

**Teste independente**: abrir Hotéis, ver todos os setores ativos com os do tipo marcados, tocar em "+ Adicionar setor", cadastrar um setor e voltar com ele marcado, "Setor cadastrado e marcado. Salve para aplicar." e **Salvar alterações (1)**, sem gravação até **Salvar troca**; retirar um setor com pessoas ativas e ver o bloqueio só com **Entendi**

> Revê o que a Fase 6A (T070 a T082) e T011, T020, T026, T032 e T038 entregaram; os testes antigos são ajustados, sem duplicar.

### Testes ⚠️

- [X] T091 [US1] Cenários 10 a 12 da história 1: a seleção mostra todos os setores ativos com os do tipo marcados e "X de Y selecionados" sobre eles; setor do tipo inativo aparece marcado; sem setor ativo, o vazio do VINC 08.15; "+ Adicionar setor" só com `structures.sectors.create`, abre `/sectors/new?origin=links`; na volta, o setor novo marcado, as marcas anteriores mantidas, o aviso "Setor cadastrado e marcado. Salve para aplicar." e nenhuma chamada a `replacePropertyTypeSectors`; cancelar o cadastro volta sem marcar; ajustar T072 e T073, em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js`
- [X] T092 [US2] Cenário 8 da história 2: o mesmo de T091 para os cargos do setor, com todos os cargos ativos do catálogo, o vazio do VINC 08.36, "+ Adicionar cargo" só com `canCreateJobTitle` e o aviso "Cargo cadastrado e marcado. Salve para aplicar."; ajustar T074, em `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js`
- [X] T093 [US1] [US2] Cenário 7 da história 1 e cenário 5 da história 2: os pop-ups de bloqueio têm só **Entendi**, sem **Ver colaboradores**; ajustar T020 e T032, em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js` e `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js`
- [X] T094 [US4] Cenários 3 e 4 da história 4: os "+ Adicionar" das seleções abrem o cadastro com `origin=links`, e o cadastro concluído volta à seleção com o item marcado, inclusive depois de "Perfis não gravados"; ajustar T076 e o teste de `item-handoff` (só `createdSector` e `createdJobTitle`), em `apps/mobile/src/features/links/__tests__/link-created-item.test.js` e `apps/mobile/src/features/links/__tests__/item-handoff.test.js`

### Implementação

- [X] T095 [US1] Em `apps/mobile/src/app/links/properties/[type].jsx`: `choices` com todos os setores ativos e os vinculados (D14 revista, data-model.md §3), com `listAllActiveSectors` de volta em `apps/mobile/src/features/links/link-loaders.js`; "+ Adicionar setor" só com `structures.sectors.create`, com `startItemHandoff("createdSector")` e a rota `/sectors/new?origin=links`; no `useFocusEffect`, reler os ativos, receber o setor cadastrado, marcá-lo e mostrar o aviso do VINC 08.13; vazio com os textos do VINC 08.15; bloqueio só com **Entendi** (D5, D6, D8 e D13 revistas)
- [X] T096 [US2] Em `apps/mobile/src/app/links/sectors/[id].jsx`, o mesmo de T095 para os cargos do setor, com `listAllActiveJobTitles`, `createdJobTitle`, `canCreateJobTitle`, o aviso do VINC 08.34 e o vazio do VINC 08.36
- [X] T097 [US4] Em `apps/mobile/src/features/links/item-handoff.js`, deixar só `createdSector` e `createdJobTitle`; em `apps/mobile/src/app/sectors/new.jsx` e `apps/mobile/src/app/job-titles/new.jsx`, conferir que o cadastro com `origin=links` volta à tela que o abriu, agora a seleção (D6 revista)
- [X] T098 Tirar a lista completa: `apps/mobile/src/features/links/components/LinkAddList/`, `apps/mobile/src/app/links/properties/add-sectors.jsx`, `apps/mobile/src/app/links/sectors/add-job-titles.jsx`, `apps/mobile/src/features/links/__tests__/link-add-list.test.js`, a propriedade `saveLabel` do `SelectionActions` e `blockedRemovalWithCollaboratorsDialog` de `apps/mobile/src/features/links/link-dialogs.js`, se nada mais os usar, e os comentários `PENDENTE: DEC-046` (D8 e D15)

### Documentos e decisões

- [X] T099 Pedir a atualização no Suricato da DEC-045 (substituída nesta spec pelo esclarecimento de 2026-12-09), da DOC-066 b8 e da DEC-033 q5 no ponto de **Ver colaboradores** nos bloqueios de Vínculos, e registrar que a DEC-046 perdeu o objeto; citar no PR. Feito por Bee em 2026-12-09: DEC-045 q1 (seleções com todos os itens e "+ Adicionar" direto ao cadastro), DEC-033 q5 (bloqueios só com **Entendi**, o que substitui a DOC-066 b8 em Vínculos) e DEC-046 q1 a q3 ("não se aplica"), conferido no Suricato em 2026-12-13
- [X] T100 [P] [US5] Depois de T099, voltar ao que a tela mostra o que T058 a T061 e T083 registraram: `docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md` (5.3, 6.2, 6.3 e as retiradas bloqueadas), `docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md` (fluxo do "Adicionar" e retiradas bloqueadas), `docs/05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md` (o "+ Adicionar"), a seção 5.1 de `docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md` e a seção 4.5 de `docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md` (D12 revista)
- [X] T101 [P] Atualizar `apps/mobile/docs/product-status.md` (situação de Vínculos) e rodar `npm test`, `npm run lint` e `npx tsc --noEmit` em `apps/mobile/`, com o resultado no PR

**Ponto de verificação**: os cenários 7, 10 a 12 da história 1, 5 e 8 da história 2 e 3 e 4 da história 4 verdes; nenhum uso de `LinkAddList`, `sectorsToAdd` ou `jobTitlesToAdd`

---

## Fase 6C: Ajuste aos frames VINC 08.xx e à DEC-064 (US1, US2, US3 e US5)

**Objetivo**: as telas seguem os textos, os estados e o desenho dos frames VINC 08.01 a 08.61 (página SPEC 008 — VÍNCULOS, lidos em 2026-12-13), que a Fase 6B não cobre, e a [DEC-064](https://suricatotask.lovable.app/decisoes) (Bee, 2026-12-09): selo "Adicionado", "Retirado" ou "Novo" (FR-021), confirmação do VINC 08.31 (FR-022) e botão fixo das listas com o texto do frame (FR-009). Onde as Mensagens ou uma decisão anterior de texto (DEC-033 q1) divergem do frame, vale o frame, e as Mensagens são alinhadas (frase final de "Telas e frames do Figma" do `spec.md`; D16 da [pesquisa](research.md))

**Teste independente**: abrir Hotéis, marcar um setor e ver o selo "Adicionado" e **Salvar alterações (1)**; salvar, ver "A mudança vale para todas as propriedades deste tipo", confirmar com **Salvar alterações** e ver "Alterações salvas." no aviso da tela; num setor, desmarcar todos os cargos, salvar e ver a confirmação com **Salvar mesmo assim** e **Voltar**

> Revê os textos que T009, T011, T024, T025, T036, T048, T060 e T061 adotaram pela DEC-033 q1 e pelas Mensagens; os testes antigos são ajustados, sem duplicar. Feita junto com a Fase 6B, nas mesmas telas.

### Testes ⚠️

- [X] T102 [US1] [US2] Selos (FR-021, DEC-064 q1): na seleção, o item marcado que não estava na lista carregada mostra "Adicionado"; o desmarcado que estava, "Retirado"; o recém-cadastrado, "Adicionado" e "Novo"; desfazer a mudança tira o selo; depois de "Alterações salvas." nenhum selo fica; só consulta sem selo (VINC 08.07, 08.11, 08.13, 08.30 e 08.34), em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js` e `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js`
- [X] T103 [US2] Cenário 4 da história 2 (FR-022, DEC-064 q2): com nenhum cargo marcado, salvar abre "O setor vai ficar sem cargos" com **Salvar mesmo assim** e **Voltar**, sem chamar `replaceSectorJobTitles`; **Salvar mesmo assim** envia `jobTitleIds: []`; **Voltar** fecha sem gravar e mantém a seleção; ajustar T031, em `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js`
- [X] T104 [US1] Textos e estados dos setores do tipo (VINC 08.06 a 08.22): cada linha com o nome e os tipos de propriedade do setor ("Hotéis", "Hotéis e Sede"); aviso de alcance "A mudança vale para todas as propriedades deste tipo" com **Salvar alterações** e **Voltar**; "Salvando…" na gravação; "Alterações salvas." no aviso da tela, sem pop-up; "Marque pelo menos um setor para salvar."; só consulta com "Você pode ver, mas não editar, os setores deste tipo."; conflito com "Outra pessoa mudou os setores enquanto você editava. Atualize a tela para ver como está agora." e **Atualizar e revisar**; bloqueio "Não é possível retirar o setor" com as propriedades e "N pessoas" em linhas, "Convites pendentes não impedem: eles serão cancelados ao retirar." e **Entendi**; 503 com "Serviço indisponível" e **Tentar novamente**, que repete a gravação; falha de rede com "Sem internet. Suas marcações continuam aqui e podem ser salvas quando a internet voltar." e **Tentar novamente**; carregando, erro ("Não foi possível carregar os setores do tipo", "Confira sua internet e tente novamente."), vazio ("Nenhum setor ativo cadastrado", "Cadastre um setor para vinculá-lo a este tipo de propriedade.") e sem permissão ("Peça acesso a um administrador para ver os vínculos.") ; carregando, erro e vazio com a barra de ação, salvar desabilitado, e sem permissão sem a barra (VINC 08.17); ajustar T014 a T023, T072, T073 e T091, em `apps/mobile/src/features/links/__tests__/link-property-type-sectors.test.js`
- [X] T105 [US2] Textos e estados dos cargos do setor (VINC 08.29 a 08.43), como em T104, sem **Limpar seleção** e com as linhas só com o nome: conflito "Outra pessoa mudou os cargos do setor enquanto você editava. …"; bloqueio "Não é possível retirar o cargo" com "Estes cargos têm pessoas ativas no setor {setor}. Transfira as pessoas antes de retirar. Nada foi alterado.", os cargos e "N pessoas ativas" em linhas, a nota dos convites e **Entendi**; setor inativo como pop-up "Este setor está inativo" com **Entendi**; vazio "Nenhum cargo ativo no catálogo"; erro "Não foi possível carregar os cargos do setor"; ajustar T028 a T035, T074 e T092, em `apps/mobile/src/features/links/__tests__/link-sector-job-titles.test.js`
- [X] T106 [US1] [US2] [US3] Listas e tipos (VINC 08.01 a 08.05, 08.23 a 08.28 e 08.44 a 08.49): "Só ver" no card do tipo para quem só consulta; erro "Não foi possível carregar os tipos de propriedade"; subtítulo de Cargos "Escolha um cargo para definir o cargo superior."; "Mostrar mais 10"; estados das listas com os textos dos frames ("Carregando setores…", "Cadastre um setor para escolher os cargos dele.", "Nenhum setor corresponde a "{busca}".", "Cadastre um cargo para definir a árvore de cargos.", "Não encontramos cargos com "{busca}"."); botão fixo **Adicionar setor** ou **Adicionar cargo** também nos estados carregando, vazio, sem resultados e erro, e fora do sem permissão (FR-009, DEC-064 q3); ajustar T028, T029 e T040, em `apps/mobile/src/features/links/__tests__/link-screens.test.js`, `link-sector-job-titles.test.js` e `link-job-title-parent.test.js`
- [X] T107 [US3] Cargo superior (VINC 08.50 a 08.61): o bloco "Árvore de cargos" mostra os cargos acima, o próprio cargo com "Este cargo" e os de baixo; o campo "Cargo superior" fica num bloco próprio, com a ajuda "Quem fica acima deste cargo na árvore de cargos." e a nota "Ao salvar, muda só o cargo superior. O nome e os perfis continuam iguais."; a folha "Cargo superior" com "Escolha quem fica acima", as opções com botão de opção, "O próprio cargo e os que estão abaixo dele não aparecem aqui." e **Confirmar**, que só muda a escolha na tela; erros no campo "Escolha outro cargo. Este já está abaixo do cargo que você está editando." e "Este cargo foi inativado. Escolha outro cargo."; "Alterações salvas." no aviso da tela; vazio "Não há outro cargo ativo para ficar acima deste. Cadastre um cargo ou deixe este no topo."; erro "Não foi possível carregar a árvore de cargos"; sem internet "Sem internet. Sua escolha continua aqui e pode ser salva quando a internet voltar."; o bloco de perfis continua abaixo (DEC-033 q3); ajustar T041 a T046, em `apps/mobile/src/features/links/__tests__/link-job-title-parent.test.js`

### Implementação

- [X] T108 [US1] [US2] Em `apps/mobile/src/features/links/components/LinkChecklist/index.jsx`, a linha dos VINC 08.06 e 08.29: separador entre as linhas, nome em destaque quando marcado, a linha secundária opcional (`description`), a caixa de seleção à direita e o selo pela propriedade `badges` (FR-021); "+ Adicionar" como botão de texto no fim da lista; e em `apps/mobile/src/features/links/link-messages.js` a função pura `selectionBadges(savedIds, selectedIds, createdIds)`, com os testes em `apps/mobile/src/features/links/__tests__/link-model.test.js`
- [X] T109 [P] Criar `apps/mobile/src/features/links/components/LinkToast/index.jsx`: aviso escuro acima da barra de ação, com ícone de confirmação, para "Alterações salvas." e "… cadastrado e marcado. Salve para aplicar." (VINC 08.10, 08.13, 08.32, 08.34 e 08.54), que some sozinho depois de alguns segundos ou na próxima mudança; teste em `apps/mobile/src/features/links/__tests__/link-toast.test.js`
- [X] T110 [P] Em `apps/mobile/src/components/ui/InlineAlert/index.jsx`, acrescentar a propriedade opcional `action` (`{ label, onPress }`), mostrada como botão de texto abaixo da descrição, para o **Tentar novamente** dos VINC 08.21, 08.22, 08.43 e 08.61; teste em `apps/mobile/src/features/links/__tests__/link-toast.test.js`
- [X] T111 Em `apps/mobile/src/features/links/link-dialogs.js` e `apps/mobile/src/features/links/link-blocked-removal.js`: aviso de alcance do VINC 08.08; `emptySectorJobTitlesDialog` do VINC 08.31 (FR-022); `inactiveSectorDialog` do VINC 08.42; bloqueios dos VINC 08.20 e 08.41 como `{ title, description, items }`, com as linhas pelo `children` do `AppModal` e a nota fixa dos convites; `savedDialog` sai das seleções e do cargo superior; textos de conflito, só consulta, 503 e sem internet em `apps/mobile/src/features/links/link-messages.js`; `EMPTY_SELECTION_MESSAGE` do VINC 08.11; ajustar `apps/mobile/src/features/links/__tests__/link-blocked-removal.test.js` e `link-model.test.js` (D8 e D16)
- [X] T112 Em `apps/mobile/src/features/links/components/LinkStates/index.jsx` e `apps/mobile/src/features/links/components/SelectionActions/index.jsx`: "Confira sua internet e tente novamente." e "Peça acesso a um administrador para ver os vínculos." nos estados; **Atualizar e revisar** no conflito; "Salvando…" na gravação
- [X] T113 [US1] Em `apps/mobile/src/app/links/properties/[type].jsx`, sobre T095: linhas com os tipos de propriedade do setor (`describeSectorTypes`), selos, aviso de alcance, `LinkToast`, os avisos de 503 e de falha de rede com **Tentar novamente**, o aviso de só consulta e a barra de ação também nos estados carregando, erro e vazio, com o salvar desabilitado (VINC 08.14 a 08.16)
- [X] T114 [US2] Em `apps/mobile/src/app/links/sectors/[id].jsx`, sobre T096, o mesmo de T113 para os cargos do setor, mais a confirmação do VINC 08.31 antes de gravar a lista vazia e o pop-up do VINC 08.42 no lugar do aviso de setor inativo
- [X] T115 [P] [US1] [US2] [US3] Em `apps/mobile/src/app/links/properties/index.jsx` ("Só ver" e o erro do VINC 08.04, com `apps/mobile/src/features/links/link-presentation.js`), `apps/mobile/src/app/links/sectors/index.jsx` e `apps/mobile/src/app/links/job-titles/index.jsx` (textos dos estados, subtítulo, "Mostrar mais 10" e o botão fixo nos estados dos VINC 08.24 a 08.27 e 08.45 a 08.48) (D9 revista)
- [X] T116 [US3] Em `apps/mobile/src/app/links/job-titles/[id].jsx`: a árvore do VINC 08.50, montada com `parentJobTitleId` dos cargos ativos já lidos para o seletor (`listAllActiveJobTitles`), sem leitura nova; o campo no bloco próprio, com a folha do VINC 08.51 (`OptionSheet` ou o `SelectField` com título, ajuda e **Confirmar**); os textos de erro dos VINC 08.55 e 08.56 em `apps/mobile/src/features/links/link-messages.js`; `LinkToast` no lugar do pop-up "Alterações salvas"; vazio, erro e sem internet dos VINC 08.57, 08.59 e 08.61; o bloco de perfis abaixo, sem mudança (D7 e DEC-033 q3)
- [X] T117 [P] Atualizar `specs/008-vinculos/quickstart.md` com os textos dos VINC 08.xx, os selos e a confirmação do VINC 08.31

### Documentos

- [X] T118 [P] [US5] Alinhar ao que os frames VINC 08.xx mostram, junto com T100: a seção 3.2 e o VINC 14 (agora VINC 08.08) de `docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md` (aviso de alcance, **Atualizar e revisar**, "Alterações salvas.", estados) e a seção 5.1 (bloqueio de cargo, setor inativo, confirmação da lista vazia); a seção 4.5 de `docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md` (bloqueio de setor e aviso de alcance); as seções 5.2, 5.4 e 6.2 a 6.4 de `docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md` (selos, confirmação do VINC 08.31, aviso "Alterações salvas.", botão fixo nos estados, árvore de cargos), citando a DEC-064 e a revisão dos frames de 2026-12-09 (D12 e D16)

### Conferência e verificação manual (refazer sobre os frames VINC 08.xx)

> T066, T067 e T087 a T090 foram feitas em 2026-12-07 e 2026-12-08 contra os frames VINC 03.x a 16, que a página SPEC 008 — VÍNCULOS substituiu. Ficam marcadas como registro, e a conferência é refeita aqui.

- [ ] T119 [US1] [US2] [US3] [US4] Conferir pelo MCP do Figma, tela por tela, as telas das histórias 1 a 4 com os frames VINC 08.01 a 08.61 e com os cadastros SET 06.21 a 06.31 e CARG 07.14 a 07.26 apontados pelo `spec.md`, conforme o item 8 de Spec-Driven Development do `AGENTS.md`, e registrar o resultado na descrição do PR; a divergência que contradiz uma regra ou decisão registrada vai à UX/UI
- [ ] T120 Verificação manual no Android, pelo roteiro das seções 2 e 4 de [quickstart.md](quickstart.md), de cada estado da tabela "Telas e frames do Figma" (SC-002), com o resultado em texto na descrição do PR, sem prints; os estados que o modo de mock não reproduz ficam com os testes automatizados (como em T066)
- [ ] T121 Medir de novo o SC-001 (abrir Hotéis, alterar os setores e chegar a "Alterações salvas." em até 1 minuto) e registrar no PR
- [X] T122 Rodar `npm test`, `npm run lint` e `npx tsc --noEmit` em `apps/mobile/` e registrar o resultado no PR, comparado com T001. Resultado de 2026-12-13: `npm test` com 100 suítes e 1580 testes passando, `npm run lint` e `npx tsc --noEmit` sem erros

**Ponto de verificação**: todos os cenários de aceite do `spec.md` verdes com os textos dos frames VINC 08.xx; nenhum "Recarregar e revisar", "Salvar troca", "Enviando…" ou "Esta troca vale para todo o tipo" em `apps/mobile/src/app/links/` e `apps/mobile/src/features/links/`

---

## Fase 7: História de usuário 5 - Registrar as decisões sobre as divergências dos frames (Prioridade: P2)

**Objetivo**: as decisões já tomadas (DOC-071, DOC-066 b8, DEC-014, sessão de clarificação de 2026-11-27) e as respostas da DEC-033 ficam registradas no acervo, para que as telas tenham uma única fonte (D12)

**Teste independente**: cada divergência da lista do cenário 1 da história 5 tem decisão, quem decidiu e a data na Especificação de UX/UI — Vínculos, na FEAT-ORG-008 e no Conteúdo e Mensagens — Vínculos

> As tarefas T058 a T061 esperam a resposta da DEC-033. Os documentos são alterados no próprio arquivo, nesta branch (`AGENTS.md`, "Documentos"), sem `aprovado_por` nem `aprovado_em`.

- [X] T057 [US5] Conferir na aba Decisões do Suricato a resposta da DEC-033 (q1 a q5) e, se alguma resposta diferir da recomendação, ajustar o código das tarefas marcadas "PENDENTE item N" e os testes correspondentes antes de seguir; registrar no PR (depende das Fases 3 a 6), em `specs/008-vinculos/tasks.md` (tarefas PENDENTE)
- [X] T058 [P] [US5] Em `docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md`: seção 4 (o "Adicionar" de cargo exige as permissões do cadastro de cargo, D13), 5.2 (barra fixa e **Salvar alterações (N)**, **Sim, descartar**), 5.3 (os dois PENDENTE resolvidos pela DOC-071 q4 e pelo FR-018), 5.4 (**Recarregar e revisar**), 6.2 (fonte única VINC 03.x pela DOC-071 q5, PROP 06.x não vale, **Limpar seleção**, VINC 14, bloqueio com **Ver colaboradores**), 6.3 (bloqueio com **Ver colaboradores**), 6.4 (VINC 05.2 revisado e o bloco de perfis) e 7.1 (ajustes de frame da DEC-033 q5), citando quem decidiu, a data e o id *(revista pela DEC-045 em T083)*
- [X] T059 [P] [US5] Em `docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md`: o "Adicionar" das seleções abre o cadastro e volta com o item marcado (DOC-071 q4 e FR-018), a edição dos setores do tipo só em Vínculos → Propriedades (DOC-071 q5) e **Ver colaboradores** nas retiradas bloqueadas (DOC-066 b8) *(revista pela DEC-045 em T083)*
- [X] T060 [P] [US5] Em `docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md`: rótulos da seção 3.2 (descartar e conflito) e do VINC 14 conforme a DEC-033 q1, o PENDENTE (conflito) do VINC 14 resolvido, e na seção 5.1 a ação **Ver colaboradores** e o complemento dos convites conforme a DEC-033 q4
- [X] T061 [P] [US5] Em `docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md`, seção 4.5: **Ver colaboradores** na retirada bloqueada (DOC-066 b8), o complemento dos convites conforme a DEC-033 q4 e o aviso de alcance do VINC 14 no lugar do PROP 06.1, conforme a DEC-033 q1
- [X] T062 [US5] Verificação manual do teste independente: conferir, em T058 a T061, que cada divergência do cenário 1 da história 5 (fonte única da edição dos setores do tipo; card de cargo e "Sem cargo superior"; fluxo do "Adicionar"; textos de VINC 12.1, 12.2 e 14) tem decisão, quem decidiu e a data; listar no PR os documentos que citam os arquivos alterados (`AGENTS.md`, "Documentos", item 6); e conferir no diff que os documentos aprovados foram alterados no próprio arquivo, sem `aprovado_por` nem `aprovado_em` (cenário 2 da história 5) (depende de T058 a T061), na descrição do PR, a partir de `specs/008-vinculos/spec.md`

**Ponto de verificação**: acervo alinhado às telas; nenhum PENDENTE da DEC-033 restante no código

---

## Fase 8: Acabamento e assuntos transversais

**Objetivo**: documentação técnica, verificação completa e validação manual

- [X] T063 [P] Atualizar `apps/mobile/docs/product-status.md` (situação de Vínculos: barra fixa, volta com o item marcado, bloqueios pelo contrato, modo API das retiradas dependente da SPEC-010) e, se o roteiro manual mudar, `apps/mobile/docs/testing.md`
- [X] T064 Procurar em `apps/mobile/src/app/links/` e `apps/mobile/src/features/links/` comentários que ainda citem PROP 06.x, TASK-ORG-012 ou "Aplicar a todas" como fonte de Vínculos e trocá-los pelas referências do VINC 03.x e da SPEC-008, sem mudar comportamento
- [X] T065 Rodar `npm test`, `npm run lint` e `npx tsc --noEmit` em `apps/mobile/` e registrar o resultado no PR, comparado com T001
- [X] T066 *(feita sobre os frames VINC 03.x a 16; refeita em T120)* Verificação manual, tela a tela, de cada estado da tabela "Telas e estados" do `specs/008-vinculos/spec.md` contra o frame indicado (SC-002), inclusive a lista completa dos VINC 15, 16 e 16.1 (DEC-045), e dos detalhes visuais pelo roteiro das seções 2 e 4 de [quickstart.md](quickstart.md) no Android, sem o iOS (barra fixa sobre a área segura, botão de contorno no fim da lista, posição de **Limpar seleção**, linhas "já vinculado", erro no campo do VINC 13.1, bloco de perfis), com o resultado em texto na descrição do PR, sem prints (SC-002); os estados que o modo de mock não reproduz (carregando, erro de carregamento, offline, sem permissão, vazio, VINC 13.1 e VINC 13.2) ficam cobertos pelos testes automatizados
- [X] T067 *(refeita em T121)* Medir o SC-001 no roteiro manual (abrir Hotéis, alterar os setores e chegar a "Alterações salvas" em até 1 minuto) e registrar no PR, pelo roteiro de `specs/008-vinculos/quickstart.md`
- [ ] T068 Depois do merge da SPEC-010 na `dev` e de um novo merge nesta branch: roteiro da seção 3 de [quickstart.md](quickstart.md) no modo API (retirada só com convites gravada, complemento dos convites, 503 com o `users-api` parado), com o resultado no PR (SC-003 e SC-004 no modo API); antes disso, registrar no PR que essa verificação está pendente da SPEC-010
- [X] T069 Conferir no `plan.md` e no PR que nenhum `x-sura-status` do contrato de Estrutura Organizacional mudou nesta spec (D1) e que o PR lista as dependências (SPEC-010, SPEC-006, SPEC-007, SPEC-014) e a DEC-033, em `docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml`

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências
- **Base (Fase 2)**: depende da Preparação; BLOQUEIA as histórias 1 a 4. T003 → T004 → T011; T003 → T007 → T009; T005 → T006; T007, T011 e T013 escrevem em `link-model.test.js`, uma depois da outra; as demais em paralelo
- **História 1 (Fase 3)**, **História 2 (Fase 4)** e **História 3 (Fase 5)**: dependem só da Base; podem seguir em paralelo, porque cada uma tem o próprio arquivo de teste e as próprias telas. O único arquivo comum é `link-blocked-removal.js`, tocado por T025 (US1) e T036 (US2) em funções diferentes: fazer um depois do outro ou combinar o commit
- **História 4 (Fase 6)**: depende da Base e das telas de seleção das histórias 1 e 2 (T026 e T038), porque T056 altera as mesmas telas; os cenários 1 e 2 dependem do merge da SPEC-006, da SPEC-007 e da SPEC-014
- **Ajuste da DEC-045 (Fase 6A)**: depende das Fases 3 a 6, que ele revê. T070 e T071 → T077 → T078 → T079 e T080; T081 depende só de T070; os testes T072 a T076 antes da implementação; T083 a T085 em paralelo com o código
- **Ajuste da revisão dos frames (Fase 6B)**: depende da Fase 6A, que ele revê. Os testes T091 a T094 antes da implementação; T097 → T095 e T096 → T098; T100 depende de T099
- **Ajuste aos frames VINC 08.xx e à DEC-064 (Fase 6C)**: feita junto com a Fase 6B, nas mesmas telas. Os testes T102 a T107 antes da implementação; T108 a T112 → T113 e T114 (sobre T095 e T096); T115 e T116 em paralelo; T118 junto com T100; T119 a T122 por último
- **História 5 (Fase 7)**: depende da resposta da DEC-033 e, para descrever o comportamento entregue, das Fases 3 a 6
- **Acabamento (Fase 8)**: depende das histórias desejadas; T068 depende do merge da SPEC-010

### Dependências entre histórias de usuário

- **US1 (P1)**: começa depois da Base; não depende de outras histórias
- **US2 (P1)**: começa depois da Base; não depende de outras histórias (partilha `link-blocked-removal.js` com a US1, em funções diferentes)
- **US3 (P1)**: começa depois da Base; não depende de outras histórias
- **US4 (P2)**: depende das telas de seleção da US1 e da US2 (T056); o cadastro (T054 e T055) pode ser feito em paralelo
- **US5 (P2)**: depende da DEC-033; documenta o que as US1 a US4 entregaram

### Dentro de cada história de usuário

- Os testes DEVEM ser escritos e FALHAR antes da implementação
- Textos e funções puras antes das telas
- Telas antes do ajuste dos testes antigos de `link-screens.test.js`
- História concluída antes de passar para a próxima prioridade, se houver uma só pessoa

### Oportunidades de paralelismo

- Base: T005, T008, T010, T012 e T013 em paralelo; T007 depois de T003 e T011 depois de T004
- Terminada a Base, as histórias 1, 2 e 3 podem começar em paralelo
- Dentro de cada história, os textos ([P]) e a tela de lista ([P]) podem andar junto com os testes, que ficam num arquivo só e por isso não são [P] entre si
- US4: T054 e T055 em paralelo
- US5: T058 a T061 em paralelo

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Depois de escrever T014 a T023 em link-property-type-sectors.test.js:
Tarefa: "T024 Aviso de alcance revisado em apps/mobile/src/features/links/link-dialogs.js"
Tarefa: "T025 Texto do bloqueio de setor em apps/mobile/src/features/links/link-blocked-removal.js"

# Em paralelo com a US1, outras pessoas:
Tarefa: "T037 Adicionar setor na barra fixa em apps/mobile/src/app/links/sectors/index.jsx" (US2)
Tarefa: "T047 Adicionar cargo na barra fixa em apps/mobile/src/app/links/job-titles/index.jsx" (US3)
```

---

## Estratégia de implementação

### MVP primeiro (só a história de usuário 1)

1. Concluir a Fase 1: Preparação
2. Concluir a Fase 2: Base (CRÍTICO, bloqueia todas as histórias)
3. Concluir a Fase 3: História de usuário 1
4. **PARAR E VALIDAR**: testar a história 1 sozinha, pelos passos 1 a 8 do roteiro de [quickstart.md](quickstart.md)
5. Demonstrar, se estiver pronta

### Entrega incremental

1. Preparação + Base → base pronta
2. História 1 → testar sozinha → demonstrar (MVP)
3. História 2 → testar sozinha → demonstrar
4. História 3 → testar sozinha → demonstrar
5. História 4 → testar sozinha (cenários 3 e 4; 1 e 2 depois das specs de cadastro)
5a. Ajuste da DEC-045 (Fase 6A) → testar pelo teste independente da fase
5b. Ajuste da revisão dos frames (Fases 6B e 6C) → testar pelos testes independentes das duas fases e refazer a conferência com os frames VINC 08.xx (T119 a T121)
6. História 5 → depois da resposta da DEC-033
7. Acabamento → PR pronto para revisão, com a homologação do QA (ADR-039, item 3)

## Observações

- Tarefas [P] = arquivos diferentes, sem dependências
- O rótulo [História] liga a tarefa à história de usuário, para rastreabilidade
- Confirme que os testes falham antes de implementar
- Cada etapa do `/speckit-implement` termina com o commit do gancho `sura.commit`
- O PR só passa a pronto para revisão com a DEC-033 e a pendência 7 respondidas ou com o provisório aceito pela UX/UI (plano, "Dependências"). Respondidas: DEC-033 (2026-12-04 e 2026-12-09), DEC-046 (sem objeto desde 2026-12-09) e DEC-064 (2026-12-09)
