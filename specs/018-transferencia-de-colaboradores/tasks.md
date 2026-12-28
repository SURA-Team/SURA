---

description: "Lista de tarefas da SPEC-018 — Transferência de colaboradores"
---

# Tarefas: Transferência de colaboradores

**Entrada**: documentos de desenho em `specs/018-transferencia-de-colaboradores/`

**Tarefa no Suricato**: SPEC-018. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (D1 a D11), [data-model.md](data-model.md) e [quickstart.md](quickstart.md).

**Testes**: cada cenário de aceite tem ao menos um teste automatizado, indicado por "(cenário H.C)", história e cenário. Os testes são escritos antes do código e precisam falhar primeiro, menos os de regressão, que estão marcados.

**Organização**: por história de usuário.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US5)
- **[espera #N]**: o código não começa antes do merge do PR

## Convenções de caminho

- `users`: `services/users-api/src/users_api`; `users-tests`: `services/users-api/tests`
- `org`: `services/org-api/src/org_api`; `org-tests`: `services/org-api/tests`
- `mobile`: `apps/mobile/src`

---

## Fase 1: Preparação

**Objetivo**: conhecer as telas e ter a base atualizada.

- [x] T001 Trazer para a branch, por `git merge`, a versão atual da `docs/SPEC-009-setor-na-propriedade` (ou da `dev`, depois do merge do #145) e rodar as verificações do [quickstart.md](quickstart.md#testes-automatizados) antes de mudar código
- [x] T002 Abrir pelo MCP do Figma os PROP 18.01 a 18.24 e responder às 5 perguntas de [research.md, Figma](research.md#figma). Levar ao Tech Lead, como ajuste do `plan.md`, o que mudar a D4, a D5, a D7 ou a D8, e à UX/UI o que o frame não trouxer. Registrar as respostas na descrição do PR

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: a conferência do vínculo no servidor, a lista no serviço do aplicativo e as regras do lote, sem tela.

**⚠️ CRÍTICO**: nenhuma história começa antes desta fase terminar.

### `users-api`: vínculo esperado (D2)

- [x] T003 [P] Testes de contrato de `expectedLink` em `users-tests/contract/test_transfer_contract.py`: igual ao vínculo atual, transfere; propriedade, setor ou cargo diferente, 409 `USER_LINK_CHANGED` sem histórico, sem auditoria de sucesso e sem chamar Estrutura; usuário sem vínculo, 409; destino igual ao vínculo atual com `expectedLink` antigo, `TRANSFER_SAME_DESTINATION`; `null`, incompleto ou com campo desconhecido, 400; sem o campo, comportamento de hoje
- [x] T004 Implementar a conferência: `TransferRequest.expected_link` em `users/domain/transfer.py`, `UserLinkChangedError` em `users/application/errors.py`, a conferência logo depois da de destino igual em `users/application/user_transfer_service.py`, e o campo e o 409 em `users/api/transfer.py`, com as regras de `TransferInput.expectedLink` de [data-model.md](data-model.md#no-contrato). O campo é opcional: sem ele, a operação responde como hoje (FR-016, com o ajuste pedido no `plan.md`; depende de T003)

### Aplicativo: serviços

- [x] T005 [P] Testes em `mobile/services/__tests__/properties-service.api.test.js` e `mobile/services/__tests__/properties-service.mock.test.js`: `listPropertyLinkedUsers` chama `GET /properties/{id}/linked-users` com `page`, `pageSize` e `search`; o modo simulado devolve só `active`, `registration_pending` e `blocked`, na ordem do contrato, e nenhum e-mail para quem não tem `users.personalData.read`
- [x] T006 Criar `listPropertyLinkedUsers` em `mobile/services/properties/properties-service.js`, `mobile/services/properties/properties-service.api.js` e `mobile/services/properties/properties-service.mock.js`, e a constante `USERS_LINKS_READ` em `mobile/services/permissions/permissions-service.js`, com a concessão dela ao administrador, o único perfil da Matriz de Permissões, em `mobile/services/mocks/fixtures/permissions-fixtures.js` (D4 e D11; depende de T005)
- [x] T007 [P] Testes em `mobile/services/__tests__/users-service.api.test.js` e `mobile/services/__tests__/users-service.test.js`: `transferUser` envia `expectedLink` só quando vem, e o modo simulado responde `USER_LINK_CHANGED` e `TRANSFER_SAME_DESTINATION` na ordem do servidor
- [x] T008 Aceitar `expectedLink` em `transferUser` em `mobile/services/users/users-service.js`, `mobile/services/users/users-service.api.js` e `mobile/services/users/users-service.mock.js`, e completar as fixtures do lote em `mobile/services/mocks/fixtures/` (D11; depende de T007)

### Aplicativo: regras do lote

- [x] T009 [P] Testes em `mobile/features/properties/__tests__/collaborator-transfer-model.test.js`: seleção mantida ao paginar e buscar; "N de M" com o total sem busca; corpo com o setor e o cargo do item, `expectedLink` da origem e sem `roles` nem `primaryManagers`; conclusão do lote conforme [data-model.md](data-model.md#conclusão-do-lote)
- [x] T010 [P] Testes em `mobile/features/properties/__tests__/collaborator-transfer-batch.test.js`: uma chamada por vez, na ordem; recusa não para; segundo início ignorado; item sem `jobTitleId` recusado sem chamada
- [x] T011 Criar `mobile/features/properties/collaborator-transfer-model.js`, com os campos e os estados de [data-model.md](data-model.md#no-aplicativo) (depende de T009)
- [x] T012 Criar `mobile/features/properties/collaborator-transfer-batch.js`, a execução em sequência da D7, sem tela nem texto (depende de T010 e T011)

**Ponto de verificação**: o lote roda nos testes, sem tela.

---

## Fase 3: História de usuário 1 - Transferir vários colaboradores (Prioridade: P1) 🎯 MVP

**Objetivo**: da propriedade à conclusão, quando tudo dá certo.

**Teste independente**: com 3 colaboradores e um destino compatível, selecionar 2 e transferir; os 2 saem da origem, e o terceiro fica.

### Testes da história de usuário 1 ⚠️

- [x] T013 [P] [US1] Testes da lista em `mobile/features/properties/__tests__/linked-collaborators-screen.test.js`: nome, cargo, busca, caixas, "N de M selecionados", "Mostrar mais" e a explicação de que é preciso transferir todos para inativar (cenário 1.1; FR-001 e FR-002); **Transferir** indisponível sem seleção (cenário 1.2); sem "Selecionar todos" (DEC-075 q4)
- [x] T014 [P] [US1] Testes dos estados da lista no mesmo formato, em `mobile/features/properties/__tests__/linked-collaborators-states.test.js`: carregando, vazio, sem resultados, erro, indisponível e sem conexão (PROP 18.04 a 18.07, 18.09 e 18.10; FR-013 e SC-006)
- [x] T015 [P] [US1] Testes do destino em `mobile/features/properties/__tests__/transfer-destination-step.test.js`: uma só propriedade, busca, atual desabilitada e avanço só com destino (cenário 1.3; FR-003 e FR-014); carregando, sem resultados, erro e nenhuma outra disponível (PROP 18.13 a 18.15 e 18.17); indisponível e sem conexão com os textos dos PROP 18.09 e 18.10 (DEC-075 q5); permissão só com escopo mostra o PROP 18.17 sem consultar `listProperties` (D6)
- [x] T016 [P] [US1] Testes do envio em `mobile/features/properties/__tests__/collaborator-transfer-screen.test.js`: nada é enviado antes de confirmar, e o andamento aparece no envio (cenário 1.4; FR-005); toque duplo faz uma transferência por pessoa; voltar não sai durante o envio; conclusão e **Voltar para a propriedade** (cenário 1.5; FR-010); de volta à lista, os transferidos não aparecem (cenário 1.6)
- [x] T017 [P] [US1] Teste de contrato em `users-tests/contract/test_transfer_contract.py`: duas pessoas transferidas em sequência saem de `listPropertyUserLinks` da origem, entram na do destino, com um vínculo cada e o anterior no histórico (cenário 1.6; FR-007, FR-011 e SC-002); um evento de auditoria e uma invalidação do cache de autorização por pessoa (cenário 1.7; FR-012). Regressão: passa antes do código
- [x] T018 [P] [US1] Ajustar `mobile/features/properties/__tests__/property-details-screen.test.js`: "Ver colaboradores" do bloqueio abre `/properties/{id}/collaborators` (DEC-075 q6)

### Implementação da história de usuário 1

- [x] T019 [US1] Criar o redutor das etapas em `mobile/features/properties/use-collaborator-transfer.js` (D9; depende de T012)
- [x] T020 [P] [US1] Criar `mobile/features/properties/components/LinkedCollaboratorsStates/index.jsx`, com os estados da T014 e os do destino que usam os mesmos textos
- [x] T021 [US1] Criar `mobile/features/properties/components/LinkedCollaboratorsStep/index.jsx`: lista, busca, seleção, contagem e barra de ação (depende de T006, T011 e T020). Quem ainda não tem nome aparece como "Cadastro pendente", com o cargo e o setor (DEC-109 q4)
- [x] T022 [US1] Criar `mobile/features/properties/components/TransferDestinationStep/index.jsx`, com `listProperties` e a regra do escopo (D6; depende de T020)
- [x] T023 [US1] Criar `mobile/features/properties/components/TransferBatchResult/index.jsx`, com o andamento (PROP 18.19) e a conclusão (PROP 18.20) (depende de T011)
- [x] T024 [US1] Criar a tela `mobile/app/properties/[id]/collaborators.jsx`, com as etapas, a confirmação (PROP 18.18), a trava do botão e de "voltar" no envio e a lista recarregada ao fim, e registrar a rota em `mobile/app/properties/_layout.jsx` (depende de T019, T021, T022 e T023)
- [x] T025 [US1] Trocar o destino de "Ver colaboradores" em `mobile/app/properties/[id]/index.jsx` e o comentário em `mobile/features/properties/property-dialogs.js` (D10; depende de T018 e T024)
- [x] T026 [US1] Conferir com os PROP 18.01 a 18.07, 18.09 a 18.15 e 18.17 a 18.20 pelo MCP do Figma e registrar o resultado, tela por tela, na descrição do PR. "Selecionar todos" no frame não é divergência do código (DEC-075 q4). Os estados indisponível e sem conexão do destino estão nos PROP 18.25 e 18.26 (depende de T024) Feita pelo protótipo público do arquivo WIREFRAME, no navegador, porque o MCP do Figma não estava autorizado; o resultado está na descrição do PR.

**Ponto de verificação**: o caminho feliz funciona de ponta a ponta.

---

## Fase 4: História de usuário 2 - As mesmas regras da transferência individual (Prioridade: P1)

**Objetivo**: cada colaborador com a própria autorização e o próprio resultado.

**Teste independente**: num lote de 3 com um fora do alcance, 2 são transferidos e 1 é recusado.

### Testes da história de usuário 2 ⚠️

- [x] T027 [P] [US2] Teste de contrato em `users-tests/contract/test_transfer_contract.py`: três chamadas em sequência, uma delas para quem tem cargo igual ao de quem transfere; 200, 403 e 200, com o vínculo do recusado intacto (cenário 2.1; FR-006 e SC-003), e o mesmo para quem tem o `admin`. Regressão: passa antes do código
- [x] T028 [P] [US2] Testes em `mobile/features/properties/__tests__/collaborator-transfer-batch.test.js`: 403 no meio do lote não para os demais (cenário 2.1); `TRANSFER_SAME_DESTINATION` no primeiro envio é recusa `alreadyThere` (cenário 2.2); ativo, bloqueado e em cadastro pendente são enviados e transferidos (cenário 2.3); `USER_LINK_CHANGED`, `USER_INVALID_STATE` e `USER_ALREADY_INACTIVE` são recusas (casos de borda)
- [x] T029 [P] [US2] Testes da falta de permissão em `mobile/features/properties/__tests__/linked-collaborators-states.test.js` e `mobile/features/properties/__tests__/transfer-destination-step.test.js`: sem `users.users.transfer`, `users.links.read` ou `structures.properties.read`, aparece o PROP 18.08, e nada é consultado; 403 na lista de destinos mostra o PROP 18.16 (cenário 2.4)

### Implementação da história de usuário 2

- [x] T030 [US2] Criar a tradução da resposta em motivo em `mobile/features/properties/collaborator-transfer-reasons.js`, com todas as linhas da [D8](research.md#d8-recusas-e-o-que-a-tela-diz), e usá-la em `mobile/features/properties/collaborator-transfer-batch.js` (depende de T012 e T028)
- [x] T031 [US2] Conferir as três permissões para a propriedade, com `useUserPermissionsState`, em `mobile/app/properties/[id]/collaborators.jsx`, e o 403 do destino em `mobile/features/properties/components/TransferDestinationStep/index.jsx` (D4; depende de T024 e T029)
- [x] T032 [US2] Conferir com os PROP 18.08 e 18.16 pelo MCP do Figma e registrar o resultado na descrição do PR (depende de T031) Feita pelo protótipo público do arquivo WIREFRAME, no navegador, porque o MCP do Figma não estava autorizado; o resultado está na descrição do PR.

**Ponto de verificação**: o lote não passa de nenhuma trava.

---

## Fase 5: História de usuário 3 - Resultado parcial do lote (Prioridade: P2)

**Objetivo**: dizer quem foi, quem não foi, por quê, e deixar tentar de novo.

**Teste independente**: num lote com um recusado, a tela mostra os dois grupos e o motivo.

### Testes da história de usuário 3 ⚠️

- [x] T033 [P] [US3] Testes em `mobile/features/properties/__tests__/collaborator-transfer-result.test.js`: transferidos e recusados pelo nome, com motivo e sem código técnico (cenário 3.1; FR-009, FR-015 e SC-004); "Tentar novamente" envia só os recusados e mantém os transferidos no resultado (DEC-075 q1); `warnings` aparece como aviso, e não como recusa (T16)
- [x] T034 [P] [US3] Testes da interrupção em `mobile/features/properties/__tests__/collaborator-transfer-batch.test.js`: sem resposta, 429 ou 5xx no meio para o lote; o atual e os seguintes ficam não processados, sem sucesso total (cenário 3.2); na nova tentativa, `TRANSFER_SAME_DESTINATION` de quem ficou sem resposta conta como transferido (D7)
- [x] T035 [P] [US3] Teste da volta em `mobile/features/properties/__tests__/collaborator-transfer-screen.test.js`: depois do resultado parcial, a lista recarregada mostra os que ficaram, e não os transferidos (cenário 3.3)

### Implementação da história de usuário 3

- [x] T036 [US3] Acrescentar a interrupção, a marca de sem resposta e a nova tentativa a `mobile/features/properties/collaborator-transfer-batch.js` e `mobile/features/properties/use-collaborator-transfer.js` (D7; depende de T030 e T034)
- [x] T037 [US3] Acrescentar o resultado parcial (PROP 18.21), o interrompido (PROP 18.22) e a lista depois dele (PROP 18.24) a `mobile/features/properties/components/TransferBatchResult/index.jsx` e `mobile/app/properties/[id]/collaborators.jsx` (depende de T024, T033, T035 e T036). Na falha de serviço, o PROP 18.22 usa o texto do PROP 18.09 (DEC-109 q3)
- [x] T038 [US3] Escrever os textos dos motivos em `mobile/features/properties/collaborator-transfer-reasons.js`, com os textos da DEC-109 q1 ([plan.md, Pendências](plan.md#pendências)) (depende de T030)
- [x] T039 [US3] Mostrar o aviso de limite de responsáveis abaixo do nome da pessoa, entre os transferidos, com o texto do PROP 13.29 (DEC-109 q2), em `mobile/features/properties/components/TransferBatchResult/index.jsx`, com `describeTransferWarnings` de `mobile/features/users/user-transfer.js` (depende de T037)
- [x] T040 [US3] Conferir com os PROP 18.21, 18.22 e 18.24 pelo MCP do Figma e registrar o resultado na descrição do PR (depende de T037 a T039) Feita pelo protótipo público do arquivo WIREFRAME, no navegador, porque o MCP do Figma não estava autorizado; o resultado está na descrição do PR.

**Ponto de verificação**: nenhum lote termina sem a pessoa saber o que falta.

---

## Fase 6: História de usuário 4 - Convites pendentes (Prioridade: P2)

**Objetivo**: avisar dos convites sem deixá-los entrar no lote.

**Teste independente**: com 2 colaboradores e 1 convite, o total é 2, e o aviso mostra 1 convite.

### Testes da história de usuário 4 ⚠️

- [x] T041 [P] [US4] Teste de contrato em `users-tests/contract/test_user_links_contract.py`: `invitation_expired` e `invitation_cancelled` não saem em `listPropertyUserLinks` nem entram no total (cenário 4.1; FR-008). `test_lista_so_os_colaboradores_por_nome_e_sem_nome_por_ultimo` já cobre `invited`; falta incluir os outros dois na `property-1`, em `USERS` ou num caso próprio. Regressão: passa antes do código
- [x] T042 [P] [US4] Testes em `mobile/features/properties/__tests__/linked-collaborators-screen.test.js`: os convites ficam fora da lista, da seleção e do "M" (cenário 4.1); o bloco separado traz "Serão cancelados ao inativar a propriedade." (cenário 4.2; DEC-075 q2); sem a contagem ou com zero, não há bloco; com convites e nenhum colaborador, vale o estado vazio
- [x] T043 [P] [US4] Testes de `pendingInvitationsCount` em `org-tests/contract/test_property_linked_users_contract.py` e `org-tests/unit/test_PropertyServiceLinkedUsers.py`: presente na primeira página; ausente com `page=2`, `sectorId` ou `search`, sem chamar a contagem; ausente, com a lista em 200, quando a contagem falha *(2026-12-20, com a SPEC-010 na `dev`: os cinco casos ficaram em `test_property_linked_users_contract.py`, que passa pela rota, pelo serviço e pela apresentação; o arquivo de unidade não foi criado, porque o montador dos testes de unidade não liga os vínculos nem o catálogo de setores que a listagem exige)*

### Implementação da história de usuário 4

- [x] T044 [US4] Pedir a contagem de `countPropertyUserLinks`, sem cache, em `org/infrastructure/clients/users_api_collaborator_counter.py` e `org/application/property_service.py`, e devolver o campo em `org/api/presenters.py`, conforme `pendingInvitationsCount` de [data-model.md](data-model.md#no-contrato) (D5; depende de T043) *(2026-12-20: o cliente já tinha `count_property_links`, sem cache, da SPEC-010; mudaram só `property_service.py` e `presenters.py`)*
- [x] T045 [US4] Mostrar o bloco de convites em `mobile/features/properties/components/LinkedCollaboratorsStep/index.jsx` e devolver a contagem em `mobile/services/properties/properties-service.mock.js`, com `countPropertyLinks` (depende de T021 e T042)
- [x] T046 [US4] Conferir o bloco com os PROP 18.01 e 18.05 pelo MCP do Figma e registrar o resultado na descrição do PR. Se o frame listar cada convite, levar ao Tech Lead (D5) (depende de T045) Feita pelo protótipo público do arquivo WIREFRAME, no navegador, porque o MCP do Figma não estava autorizado; o resultado está na descrição do PR.

**Ponto de verificação**: convite nunca entra no lote.

---

## Fase 7: História de usuário 5 - Destino sem o setor ou o cargo (Prioridade: P2)

**Objetivo**: recusar só quem não cabe no destino, com o motivo.

**Teste independente**: escolher um destino sem o setor de um dos selecionados; os demais são transferidos.

### Testes da história de usuário 5 ⚠️

- [x] T047 [P] [US5] Teste de contrato em `users-tests/contract/test_transfer_contract.py`: com `expectedLink`, destino sem o setor ou sem o cargo responde 400 com `details.field`, e vínculo e histórico não mudam (cenário 5.1; FR-004)
- [x] T048 [P] [US5] Testes em `mobile/features/properties/__tests__/collaborator-transfer-result.test.js`: setor ou cargo ausente vira recusa com o motivo próprio, e o setor enviado é sempre o atual (cenário 5.1; DEC-075 q3); todos incompatíveis mostram o PROP 18.23, com o motivo e ninguém transferido (cenário 5.2)

### Implementação da história de usuário 5

- [x] T049 [US5] Acrescentar o resultado sem nenhum transferido (PROP 18.23) a `mobile/features/properties/components/TransferBatchResult/index.jsx` (depende de T037 e T048)
- [x] T050 [US5] Conferir com os PROP 18.21 e 18.23 pelo MCP do Figma e registrar o resultado na descrição do PR (depende de T038 e T049) Feita pelo protótipo público do arquivo WIREFRAME, no navegador, porque o MCP do Figma não estava autorizado; o resultado está na descrição do PR.

**Ponto de verificação**: as cinco histórias funcionam.

---

## Fase 8: Acabamento e assuntos transversais

### Dados pessoais na resposta (ADR-055)

- [x] T051 [espera #196] Trazer o contrato da SPEC-015 em `docs/04-contratos/openapi/usuarios.openapi.yaml`: manter `TransferEnvelope.data` em `User`, tirar `transferUser` da descrição de `UserWithEmail`, citar `transferUser` na descrição de `User`, acrescentar o exemplo mascarado à resposta e passar o lint do Redocly (D3)
- [x] T052 [espera #196] Testes em `users-tests/contract/test_transfer_contract.py`: sem `users.personalData.read`, `maskedEmail`, `maskedCpf` e `maskedPhone` no lugar dos completos; com ela, o contrário. Substitui, só para `transferUser`, o teste de regressão da T003 da SPEC-015 (depende de T051)
- [x] T053 [espera #196] Aplicar em `users/api/transfer.py` a regra de `getUser`, no lugar do pedido explícito do dado completo, sem dado pessoal em log (depende de T052)

### Documentos e fechamento

- [x] T054 Atualizar o acervo: fechar as pendências da transferência em lote em `docs/03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md` e na `RN-USER-108` de `docs/03-modulos/estrutura-organizacional/regras-de-negocio.md`, com a DEC-075; trocar o destino de "Ver colaboradores", só no bloqueio da propriedade, em `docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md` e `docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md`
- [x] T055 [P] Atualizar `apps/mobile/docs/product-status.md`, `apps/mobile/docs/api-contract.md` e `apps/mobile/docs/mocks.md`
- [x] T056 Passar `transferUser` a `IMPLEMENTADO` em `docs/04-contratos/openapi/usuarios.openapi.yaml` e `listPropertyLinkedUsers` em `docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml`, tirando delas as pendências da SPEC-018 (depende de T044 e T053). `transferUser` já passou a `IMPLEMENTADO`, com a T053; falta `listPropertyLinkedUsers`, que espera a T044 *(2026-12-20: `listPropertyLinkedUsers` passou a `IMPLEMENTADO`, sem a pendência)*
- [ ] T057 Rodar o [quickstart.md](quickstart.md) inteiro, com as duas medições (SC-001 e D1), e a inativação depois de esvaziar a propriedade (SC-005, com a SPEC-010). Registrar os resultados na descrição do PR (depende de T026, T032, T040, T046 e T050). Em 2026-12-17, o roteiro pela API e a D1 (10,1 s) foram feitos e estão na descrição do PR; faltam a SC-001, medida na tela, e a SC-005, que espera a SPEC-010

---

## Dependências e ordem de execução

### Entre fases

- **Fase 1**: T002 vem antes de qualquer tela.
- **Fase 2**: depende da Fase 1 e bloqueia as histórias.
- **US1** vem antes das demais no aplicativo: cria a tela que as outras completam.
- **US2**, **US3** e **US5** seguem nessa ordem, porque mexem nos mesmos arquivos do lote e do resultado.
- **US4** só depende da US1 e do #189.
- **Fase 8**: T051 a T053 só dependem dos merges; T054 e T055, das histórias; T056 e T057 fecham.

### O que espera merge ou resposta

| Espera | Tarefas |
| --- | --- |
| #189, SPEC-010 | T043 e T044; em T057, só o SC-005 |
| #196, SPEC-015 | T051, T052 e T053 |
| Frames do destino (DEC-075 q5) | T026, só esses dois estados |

### Cobertura

| Cenário | Testes | Cenário | Testes |
| --- | --- | --- | --- |
| 1.1 | T013 | 2.3 | T028 |
| 1.2 | T013 | 2.4 | T029 |
| 1.3 | T015 | 3.1 | T033 |
| 1.4 | T016 | 3.2 | T034 |
| 1.5 | T016 | 3.3 | T035 |
| 1.6 | T016 e T017 | 4.1 | T041 e T042 |
| 1.7 | T017 | 4.2 | T042 e T043 |
| 2.1 | T027 e T028 | 5.1 | T047 e T048 |
| 2.2 | T028 | 5.2 | T048 |

## Exemplo de paralelismo

```bash
# Base, em arquivos diferentes:
Tarefa: "T003 Testes de contrato de expectedLink"
Tarefa: "T005 Testes de listPropertyLinkedUsers no aplicativo"
Tarefa: "T009 Testes do modelo da seleção e do lote"

# Testes da história 1:
Tarefa: "T013 Lista"
Tarefa: "T015 Destino"
Tarefa: "T016 Envio e conclusão"
```

## Estratégia de implementação

1. Fases 1 e 2, com o `users-api` primeiro.
2. **História 1 e história 2 juntas são o mínimo entregável**: sem a 2, uma recusa não teria tratamento.
3. História 3, depois a 5. A 4 entra quando o #189 tiver merge; até lá, o bloco de convites não aparece no modo real.
4. Fase 8 por último. O PR só sai de rascunho depois do merge do #145.

## Observações

- Faça um commit por tarefa ou grupo lógico.
- Marque a tarefa só com os testes dela passando.
- Dúvida sobre regra ou contrato vai ao Tech Lead como ajuste do `plan.md`.
