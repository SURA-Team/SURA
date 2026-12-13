---

description: "Lista de tarefas da SPEC-015 — Usuários: lista, convite, detalhe e inativação"
---

# Tarefas: Usuários — lista, convite, detalhe e inativação

**Entrada**: documentos de desenho em `specs/015-usuarios-lista-convite-e-detalhe/`

**Tarefa no Suricato**: SPEC-015. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md) e [contracts/casos-de-teste-de-usuarios.md](contracts/casos-de-teste-de-usuarios.md). Contrato oficial: [Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml). Textos e estados das telas: [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, citada como "cenário H.N" (história.cenário). A tabela de casos liga cada cenário à camada de teste. O que não pode ser automatizado vira verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US4)
- **[espera …]**: a tarefa não começa antes do merge ou da resposta indicada. As demais não dependem dela

| Marca | O que precisa acontecer |
| --- | --- |
| `[espera #205]` | Merge do ADR-055 — Mascaramento de dados pessoais em Usuários ([PR #205](https://github.com/SURA-Team/SURA/pull/205)) |
| `[espera complemento do ADR-055]` | Merge do ADR que estende a regra à resposta de `inactivateUser` (plan.md, "ADR a escrever") |
| `[espera DEC A]`, `[espera DEC B]` e `[espera DEC C]` | Resposta da UX/UI ao ponto de mesmo nome do plan.md, "Decisões de tela" |

## Convenções de caminho

- `users/` = `services/users-api/src/users_api/` e `users-tests/` = `services/users-api/tests/`
- `mobile/` = `apps/mobile/src/`
- "USR 15.NN" e "PROP 13.NN" são os frames da tabela "Telas e frames do Figma" do spec.md. Antes de escrever o código de uma tela, abra o frame pelo MCP do Figma. Os USR 15.56 a 15.59 estão na mesma página: [15.56](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3343-6690), [15.57](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3343-6796), [15.58](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3343-6942) e [15.59](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3343-6949)

**Fora desta lista**: rascunho do convite (DEC-099), botão "Reativar usuário" (SPEC-016), edição de outro usuário (ADR-034) e as operações de opções (SPEC-019). A inativação no servidor, com o bloco "Novo principal" e as recusas, já está pronta (SPEC-013).

---

## Fase 1: Preparação

**Objetivo**: branch atualizada e linha de base dos testes

- [ ] T001 Trazer a `dev` para a branch `feat/SPEC-015-usuarios-lista-convite-e-detalhe` e rodar a linha de base: `python -m pytest services/users-api`, `npm --prefix apps/mobile test` e `npm --prefix apps/mobile run lint`. Registrar no PR as falhas que já existiam. Conferir se a SPEC-019 (PR #199) já tem merge: se tiver, seguir o [research D7](research.md#d7-convivência-com-a-spec-019-sem-travar-nenhuma-das-duas) e manter os estados USR 19.01 a 19.07 em T027, T030, T039 e T042
- [ ] T002 [P] Acrescentar às fixtures do aplicativo a massa da [tabela de casos](contracts/casos-de-teste-de-usuarios.md#massa) que faltar (convidado, convite expirado, convite cancelado, cadastro pendente, bloqueado, inativo com motivo, celular e telefone fixo) em `mobile/services/mocks/fixtures/users-fixtures.js`

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: a regra única dos dados pessoais no servidor e as peças de tela usadas por mais de uma história

**CRÍTICO**: o bloco "Aplicativo" termina antes das telas das histórias. O bloco "Dados pessoais" espera o ADR-055 e não bloqueia o resto: as telas seguem com os mocks (ADR-021)

### Dados pessoais no `users-api` (research D3)

- [ ] T003 Testes de regressão que continuam exigindo o `email` completo em `getMyProfile`, `inviteUser`, `listInvitations`, `resendInvitation`, `cancelInvitation` e `transferUser`, para quem não tem `users.personalData.read`, em `users-tests/contract/test_self_registration_contract.py`, `users-tests/contract/test_invitation_contract.py`, `users-tests/contract/test_invitation_management_contract.py` e `users-tests/contract/test_transfer_contract.py`. Passam antes da mudança e protegem a SPEC-017 e a SPEC-018
- [ ] T004 [P] [espera #205] Testes unitários das máscaras e de quem vê o dado completo em `users-tests/unit/test_PersonalDataMasks.py`: CPF, e-mail com um caractere antes do `@` e com vários, celular, fixo, formato inesperado devolvendo nulo, e `can_see_full_data` com a permissão, com a própria pessoa e com os demais (data-model, seção 2; FR-026; cenários 3.2 e 3.7)
- [ ] T005 [espera #205] Criar `mask_cpf`, `mask_email`, `mask_phone` e `can_see_full_data` em `users/domain/personal_data.py`, pelas tabelas da seção 2 do `data-model.md`, sem importar HTTP nem banco (depende de T004)
- [ ] T006 [P] [espera #205] Testes de integração da leitura do telefone e da marca de quem convidou sem nome em `users-tests/integration/test_PostgresUserDirectory.py` (novo)
- [ ] T007 [espera #205] Ler `users.phone` no campo novo (`data-model.md` › `UserRecord.phone`), em `users/domain/user_query.py` e `_record` de `users/infrastructure/postgres_user_directory.py`, e marcar quem convidou sem nome (`data-model.md` › `Inviter.name_is_email`), em `users/domain/invitation.py` e `inviter_of` de `users/infrastructure/postgres_invitation_repository.py` (depende de T006)
- [ ] T008 [espera #205] Testes de contrato de `listUsers` e `getUser` em `users-tests/contract/test_user_queries_contract.py`, conferidos contra os schemas `User` e `UserDetailEnvelope` do contrato oficial (cenários 3.1, 3.2 e 3.7; FR-026):
  - sem a permissão, o corpo inteiro não contém `cpf`, `email`, `phone`, `address` nem o valor completo em nenhum ponto, inclusive em `invitation.invitedBy`;
  - com a permissão, os campos completos e nenhum mascarado; o próprio usuário sempre completo, na lista e no detalhe;
  - campo mascarado omitido quando o dado não existe; `phone` devolvido na lista e no detalhe
- [ ] T009 [espera #205] Aplicar a regra em `_present_user`, `list_users` e `get_user` de `users/api/routes.py` e nos schemas de saída de `users/api/schemas.py`: `maskedCpf`, `maskedEmail` e `maskedPhone`, com o mascarado como padrão de quem chama o apresentador. `users/api/self_registration.py` e `users/api/transfer.py` pedem o dado completo de forma explícita (T003 continua passando). Nenhum dado completo em log (depende de T003, T005, T007 e T008)
- [ ] T010 [P] [espera #205] Atualizar a descrição de `PERSONAL_DATA_READ` em `users/domain/permissions.py`, como na [Matriz de Permissões de Usuários](../../docs/03-modulos/usuarios/matriz-de-permissoes.md), e `users-tests/unit/test_RegisterPermissionCatalog.py`

### Aplicativo: peças compartilhadas (research D9 e D12)

- [ ] T011 [P] Criar `isNetworkFailure(error)` em `mobile/services/http/network-failure.js`, com os testes em `mobile/services/__tests__/network-failure.test.js`: `NETWORK_ERROR`, `REQUEST_TIMEOUT` e `status` 0 são falha de conexão; 503 e os demais, não
- [ ] T012 [P] Criar `BottomSheet` em `mobile/components/ui/BottomSheet/index.jsx` (alça, título, fechar, rolagem, rodapé e rótulos de acessibilidade), com os testes em `mobile/components/ui/__tests__/bottom-sheet.test.js`
- [ ] T013 [P] Acrescentar `action` opcional a `mobile/components/ui/InlineAlert/index.jsx`, com os testes em `mobile/components/ui/__tests__/inline-alert.test.js`: sem a propriedade, nada muda nas telas que já o usam
- [ ] T014 [P] Acrescentar `description`, `discardLabel` e `destructive` opcionais a `mobile/components/ui/DiscardChangesModal/index.jsx`, com os testes em `mobile/components/ui/__tests__/discard-changes-modal.test.js`: sem as propriedades, a transferência fica igual
- [ ] T015 [P] Criar `OfflineRetryBanner` em `mobile/features/users/components/OfflineRetryBanner/index.jsx`, com o texto recebido da tela e "Tentar novamente" (USR 15.35 e 15.55), e os testes em `mobile/features/users/__tests__/offline-retry-banner.test.js`
- [ ] T016 [P] Expor `grants` e `link` em `useUserPermissionsState` de `mobile/hooks/useUserPermissions.js`, sem mudar `can`, `hasError` nem `reload`, e cobrir em `mobile/hooks/__tests__/use-user-permissions.test.js`
- [ ] T017 [espera #205] Dados mascarados no aplicativo: `getDisplayName` e `getInitials` de `mobile/features/users/user-presentation.js` usam o nome, depois o e-mail e por fim `maskedEmail`, e o mock devolve os campos mascarados ou completos conforme a permissão e a própria pessoa, nos formatos do contrato, em `mobile/services/users/users-service.mock.js`. Testes em `mobile/services/__tests__/users-service.test.js` e `mobile/features/users/__tests__/user-presentation.test.js` (FR-025 e FR-026)

**Ponto de verificação**: as peças de tela existem com testes e as telas atuais continuam iguais; com o ADR-055, nenhuma resposta da lista ou do detalhe leva dado completo a quem não pode ver

---

## Fase 3: História de usuário 1 — Encontrar usuários na lista revisada (P1) MVP

**Objetivo**: lista com "Mostrar mais", ordem, filtros em folha e o filtro "Convite pendente" numa só consulta (FR-001 a FR-006 e FR-025)

**Teste independente**: com usuários de várias situações, abrir, buscar, filtrar e carregar mais, e conferir cada estado com USR 15.01 a 15.16

### Servidor

- [ ] T018 [P] [US1] Testes unitários do filtro de situação em `users-tests/unit/test_UserStatusFilter.py`: cada valor de `UserStatusFilter` vira o conjunto do data-model, e nulo continua sendo "todas menos `inactive`" (cenários 1.3 e 1.5)
- [ ] T019 [P] [US1] Testes de contrato em `users-tests/contract/test_user_queries_contract.py`: `status=pendingInvitation` traz João e Bia com `totalItems` exato, inclusive com `pageSize=1`; `User.status` nunca traz o agregado; `status` repetido, período invertido e valor desconhecido respondem 400; sem `status` aparecem convite cancelado e bloqueado e nenhum inativo; `status=inactive` só inativos (cenários 1.3, 1.4 e 1.5; FR-004 e SC-004)
- [ ] T020 [P] [US1] Testes de escopo em `users-tests/contract/test_user_queries_scope_contract.py` e `users-tests/integration/test_PostgresUserScope.py`: `pendingInvitation`, a busca e cada filtro não devolvem nem contam ninguém fora do escopo, e a página seguinte usa o escopo vigente no momento dela (cenário 1.6, SC-004 e caso de borda do escopo que muda entre páginas)
- [ ] T021 [US1] Criar o filtro e a conversão (`data-model.md` › `UserStatusFilter` e `statuses_of`), trocar `status` pelo conjunto (`data-model.md` › `UserSearch.statuses`) em `users/domain/user_query.py`, e aplicar em `users/application/user_queries.py`, `_conditions` de `users/infrastructure/postgres_user_directory.py` e `UserListQuery` de `users/api/schemas.py` (research D2). Cobrir no banco em `users-tests/integration/test_PostgresUserListFilters.py` (novo), com mais de uma página e o convidado sem envio concluído fora do resultado (depende de T018 a T020)
- [ ] T022 [US1] [espera #205] Testes da busca em `users-tests/contract/test_user_queries_contract.py` e `users-tests/integration/test_PostgresUserListFilters.py`: sem a permissão, um trecho do e-mail não encontra ninguém e o total é 0, inclusive para o e-mail de quem pergunta; com ela, encontra pelo nome e pelo e-mail (cenário 1.8; FR-001 e FR-025)
- [ ] T023 [US1] [espera #205] Criar o campo da busca por e-mail, falso por padrão (`data-model.md` › `UserSearch.search_email`), em `users/domain/user_query.py`, ligá-lo por `users.personalData.read` em `users/application/user_queries.py` e usá-lo em `_conditions` de `users/infrastructure/postgres_user_directory.py`, na página e no total (research D4) (depende de T021 e T022)

### Aplicativo

- [ ] T024 [P] [US1] Testes do modelo da lista em `mobile/features/users/__tests__/user-list-model.test.js` (novo) e ajuste dos casos de `mobile/features/users/__tests__/user-list-and-inactivation.test.js`: "Convite pendente" envia um só `status`, período conta como um filtro, bordas do período, mensagem de período invertido, chips e páginas juntadas sem repetir (cenários 1.2, 1.3, 1.4 e 1.5)
- [ ] T025 [US1] Atualizar `mobile/features/users/user-list-model.js` e `STATUS_FILTER_OPTIONS` de `mobile/features/users/user-presentation.js` (USR 15.06 a 15.09) e criar `mobile/features/users/user-list-pages.js`, com a contagem acumulada e o texto de "Mostrar mais", que reaproveita `mergePropertyPages`, `hasMoreProperties` e `formatLoadMoreLabel` de `mobile/features/properties/property-list-pages.js` (research D8; FR-002) (depende de T024)
- [ ] T026 [US1] Serviço da lista em `mobile/services/users/users-service.api.js`, `mobile/services/users/users-service.js` e `mobile/services/users/users-service.mock.js`: `sortBy`, `sortOrder` e `status=pendingInvitation` numa só chamada, sem a junção de duas consultas (DEC-012); no mock, "Todos" exclui só os inativos. `getUserFilterOptions` mantém a assinatura e devolve a chave ausente quando a listagem responde `FORBIDDEN` (research D7). Testes em `mobile/services/__tests__/users-service.api.test.js` e `mobile/services/__tests__/users-service.test.js` (cenários 1.2, 1.3 e 1.5)
- [ ] T027 [US1] Refazer `mobile/features/users/components/UserFilterPanel/index.jsx` sobre `BottomSheet`, com os testes em `mobile/features/users/__tests__/user-filter-panel.test.js` (novo): chips de situação, propriedade, setor, cargo, período, "Limpar" e "Ver N usuários" com a contagem prévia de `pageSize=1` depois de uma pausa na edição; erro do período nos campos, sem consulta; campo sem chave nas opções não aparece (cenários 1.3 e 1.4; USR 15.06 a 15.08; FR-003 e FR-005) (depende de T012, T025 e T026)
- [ ] T028 [P] [US1] Ajustar `mobile/features/users/components/UserCard/index.jsx` (USR 15.01 a 15.03: sem nome, o e-mail no lugar; inativo só com nome e situação) e `mobile/features/users/components/LoadStates/index.jsx` (USR 15.10 a 15.13, 15.15 e 15.16)
- [ ] T029 [US1] Testes da tela em `mobile/features/users/__tests__/user-list-screen.test.js` (novo) e ajuste de `mobile/features/users/__tests__/users-scope-screens.test.js`:
  - abertura com título, busca, "Filtros", total, "Ordenar", cards e barra fixa, com o convidado identificado pelo e-mail; sem a permissão de convite, sem o botão (cenário 1.1; FR-006 e FR-025);
  - "Mostrar mais" acrescenta 10 e atualiza a contagem; a falha mantém os cards e repete só a página (cenário 1.2);
  - aplicar filtros combinados, chips e retirada de um chip (cenário 1.3); período invertido não filtra (cenário 1.4); "Inativo" (cenário 1.5);
  - cada estado da tabela "Estados da lista", com a ação e sem nome técnico de permissão (cenário 1.7);
  - resposta antiga que chega depois de trocar busca, filtro ou ordem é descartada
- [ ] T030 [US1] Atualizar `mobile/app/users/index.jsx`: páginas de 10 acumuladas, "Ordenar" com critério e seta como em `mobile/app/files/index.jsx`, folha de filtros, chips, alerta do USR 15.14, estados e barra fixa "Convidar colaborador"; ao voltar do detalhe, recarregar as páginas abertas; manter o filtro por `propertyId` da rota (SPEC-005) (depende de T011, T013 e T025 a T029)
- [ ] T031 [US1] [espera DEC B] Texto da busca para quem não tem `users.personalData.read` (q1) e lugar da entrada "Convites pendentes" (q2) em `mobile/app/users/index.jsx`, com o teste em `mobile/features/users/__tests__/user-list-screen.test.js` (cenário 1.8). Até a resposta, ficam "Buscar por nome ou e-mail" e o botão de hoje (depende de T030)
- [ ] T032 [US1] Conferência com o Figma: abrir USR 15.01 a 15.16 pelo MCP e comparar cada um com a tela pronta em 390 px (estado, textos e ações). Registrar uma linha por frame na descrição do PR, com as divergências da seção "Pedidos à UX/UI" do plan.md (SC-001) (depende de T030)

**Ponto de verificação**: a lista funciona sozinha, com os mocks e com o `users-api` local

---

## Fase 4: História de usuário 2 — Enviar o convite com o formulário revisado (P1)

**Objetivo**: formulário de etapa única com travas pelo escopo e uma resposta para cada resultado do envio (FR-007 a FR-012)

**Teste independente**: percorrer o formulário com dados válidos e com cada erro, e conferir com USR 15.17 a 15.35. O servidor não muda nesta história

- [ ] T033 [P] [US2] Testes de `resolveInvitationScope` em `mobile/features/users/__tests__/invitation-scope.test.js` (novo): sem escopo, `property`, `sector`, concessões somadas, sem vínculo próprio e `scope` das opções prevalecendo (cenário 2.2)
- [ ] T034 [US2] Criar `resolveInvitationScope(grants, link)` em `mobile/features/users/invitation-scope.js`, conforme o [research D6](research.md#d6-escopo-do-convite-sem-operação-nova) (depende de T016 e T033)
- [ ] T035 [P] [US2] Testes do modelo em `mobile/features/users/__tests__/invitation-form-model.test.js`: mensagens de USR 15.23 a 15.27 por campo, inclusive o setor e o cargo recusados pelo servidor em `details.field`; os três 409 de USR 15.28 a 15.30; troca de propriedade limpa setor e cargo, sem limpar o travado (cenários 2.4 e 2.6 e caso de borda da troca de propriedade; FR-008 e FR-010)
- [ ] T036 [US2] Atualizar mensagens, avisos de campos travados e resultados do envio em `mobile/features/users/invitation-form-model.js`: nomes na forma da DEC-078 q1, "Sem internet" por `isNetworkFailure` e falha comum separadas (depende de T011 e T035)
- [ ] T037 [P] [US2] Criar `JobTitleSheet` em `mobile/features/users/components/JobTitleSheet/index.jsx` sobre `BottomSheet`, com os testes em `mobile/features/users/__tests__/job-title-sheet.test.js`: só os cargos ativos do setor, "Confirmar" aplica e fechar não muda (cenário 2.3, USR 15.20) (depende de T012)
- [ ] T038 [US2] Testes do formulário em `mobile/features/users/__tests__/invitation-form.test.js`: cinco campos em etapa única, sem "Rascunho salvo" (cenário 2.1; FR-007 conforme a DEC-099); campos travados com aviso (cenário 2.2); escolha do cargo (cenário 2.3); erro junto ao campo (cenário 2.4); no USR 15.30, sem `onReactivateInactive` nenhuma ação de reativar aparece (cenário 2.6, FR-022)
- [ ] T039 [US2] Atualizar `mobile/features/users/components/InvitationForm/index.jsx` e `mobile/features/users/components/LockedField/index.jsx` (USR 15.17 a 15.20 e 15.23 a 15.30), com a propriedade opcional `onReactivateInactive` para a SPEC-016 (research D14) e o campo de data sem ícone (research D9) (depende de T036 a T038)
- [ ] T040 [P] [US2] Atualizar o resumo em `mobile/features/users/components/InvitationSent/index.jsx` (USR 15.33)
- [ ] T041 [US2] Testes da tela em `mobile/features/users/__tests__/invite-screen.test.js` (novo):
  - ano diferente do atual: "Confirmar e enviar" envia uma vez, "Revisar data" não envia (cenário 2.5, FR-009);
  - recusas 409 mantêm os dados, e "Ver convites pendentes" abre a lista (cenário 2.6);
  - "Enviando convite…" com a tela bloqueada e sem segundo envio (cenário 2.7);
  - 503 e sem internet: nada aparece como enviado, os dados ficam e a repetição envia os mesmos dados uma vez, sem pedir a confirmação de novo (cenário 2.8; FR-011, FR-023 e SC-003);
  - o resumo só depois do 201, com as duas saídas (cenário 2.9);
  - sair com alterações pede confirmação, como hoje (cenário 2.10);
  - sem permissão e `FORBIDDEN` do servidor: pop-up do USR 15.22 sem nome técnico (cenário 2.11, FR-024)
- [ ] T042 [US2] Atualizar `mobile/app/users/invite.jsx`: escopo por `resolveInvitationScope` sobre o `scope` de `getInvitationOptions`, cuja assinatura não muda (research D6 e D7); confirmação do ano (USR 15.31), envio (USR 15.32), alerta com "Tentar novamente" (USR 15.34), `OfflineRetryBanner` (USR 15.35) e sem permissão (USR 15.22) (depende de T013, T015, T034, T036, T039 e T041)
- [ ] T043 [US2] [espera DEC A] Sair com alterações: textos do USR 15.21 em `DiscardChangesModal`, ou saída direta, conforme a resposta, em `mobile/app/users/invite.jsx`, com o teste do cenário 2.10 ajustado em `mobile/features/users/__tests__/invite-screen.test.js` (FR-012). Até a resposta, fica a confirmação de hoje (depende de T014 e T042)
- [ ] T044 [US2] Conferência com o Figma: USR 15.17 a 15.35 (o 15.21 depois da T043), tela por tela em 390 px, com o resultado na descrição do PR. Conferir que "Rascunho salvo" e o botão "Reativar usuário" não aparecem. Cronometrar um convite válido: até 2 minutos (SC-001 e SC-002) (depende de T042)

**Ponto de verificação**: o convite funciona sozinho a partir da rota `/users/invite`

---

## Fase 5: História de usuário 3 — Consultar o detalhe do usuário revisado (P2)

**Objetivo**: detalhe em grupos, com os dados conforme a permissão e os estados dos frames (FR-013 a FR-017)

**Teste independente**: abrir usuário ativo, inativo, inexistente e fora do escopo, com e sem dados pessoais, e conferir com USR 15.36 a 15.43. O servidor desta história está na Fase 2 (T008 e T009)

- [ ] T045 [P] [US3] Testes de contrato em `users-tests/contract/test_user_queries_contract.py` e `users-tests/contract/test_user_queries_scope_contract.py`: o inativo sai com o motivo e sem vínculo nem endereço (cenário 3.3), e o inexistente e o fora do escopo respondem de forma igual a quem tem a permissão com escopo (cenário 3.4). Completar só o que os testes atuais não cobrem
- [ ] T046 [US3] Testes da tela em `mobile/features/users/__tests__/user-detail-screen.test.js` (novo):
  - ativo com resumo, "Onde trabalha", "Contato", "Dados pessoais" e o bloco "Inativar usuário" no fim; sem gestor, a linha não aparece (cenário 3.1, FR-013);
  - inativo com o aviso e o motivo, sem vínculo, sem ações e sem botão de reativar quando `onReactivate` não é passado (cenário 3.3; FR-016 e FR-022);
  - 403 e 404 na mesma tela, com "Voltar para usuários" (cenário 3.4);
  - carregando, erro e sem internet, com "Tentar novamente" (cenário 3.5, FR-017);
  - nenhuma ação de editar; "Transferir usuário" conforme a permissão, o escopo e a situação (cenário 3.6, FR-014)
- [ ] T047 [US3] Atualizar `mobile/features/users/components/UserDetails/index.jsx` (USR 15.36, 15.38 e 15.39), com a propriedade opcional `onReactivate` para a SPEC-016 (research D14), e mostrar "Transferir usuário" como linha, sem mudar o destino (SPEC-018) (depende de T046)
- [ ] T048 [US3] Atualizar `mobile/app/users/[id]/index.jsx`: estados USR 15.40 a 15.43, com `isNetworkFailure`, e recarga ao voltar da inativação (depende de T011 e T047)
- [ ] T049 [US3] [espera #205] Dados mascarados no detalhe em `mobile/features/users/components/UserDetails/index.jsx`: sem a permissão, mostrar `maskedCpf`, `maskedEmail` e `maskedPhone` como vieram, sem a linha "Endereço" e com o subtítulo do USR 15.37; a própria pessoa vê tudo. Testes em `mobile/features/users/__tests__/user-detail-screen.test.js` (cenários 3.2 e 3.7; FR-015 e FR-026) (depende de T017 e T047)
- [ ] T050 [US3] Conferência com o Figma: USR 15.36 a 15.43, tela por tela em 390 px, com o resultado na descrição do PR (SC-001). O USR 15.37 depende da T049; no USR 15.38, o botão "Reativar usuário" fica de fora (SPEC-016) (depende de T048)

**Ponto de verificação**: o detalhe funciona sozinho a partir da rota `/users/<id>`

---

## Fase 6: História de usuário 4 — Inativar um usuário com motivo (P2)

**Objetivo**: a inativação com os textos e os estados dos frames, reaproveitando o que a SPEC-013 entregou (FR-018 a FR-022, FR-027 e FR-028)

**Teste independente**: inativar com sucesso e provocar cada recusa, e conferir com USR 15.44 a 15.59 e PROP 13.24 a 13.26

- [ ] T051 [P] [US4] Testes do modelo em `mobile/features/users/__tests__/user-inactivation.test.js` e nos casos de inativação de `mobile/features/users/__tests__/user-list-and-inactivation.test.js`: resultado de cada código do contrato, com os textos de USR 15.50, 15.52 e 15.54 e do FR-028; `FORBIDDEN` com a permissão (trava de cargo) e sem ela (research D10); sem internet separado da indisponibilidade (cenários 4.6, 4.7, 4.8, 4.10 e 4.12)
- [ ] T052 [US4] Atualizar `mobile/features/users/user-inactivation.js` com esses resultados, e o nome da propriedade na forma da DEC-078 q1 em `mobile/features/users/property-manager-blocks.js`, sem mudar os textos da transferência (depende de T011 e T051)
- [ ] T053 [US4] Testes da tela em `mobile/features/users/__tests__/inactivate-screen.test.js` (novo), sem repetir os casos que `user-inactivation.test.js` já cobre:
  - resumo, motivo e barra fixa (cenário 4.1); motivo vazio ou só com espaços indica o campo, sem pop-up e sem envio (cenário 4.2, FR-018);
  - pop-up com "Sim, inativar usuário" e "Manter ativo", e nada enviado antes (cenário 4.3); "Inativando…" com a tela bloqueada (cenário 4.4);
  - o pop-up de concluído só depois do 200, com "Voltar para usuários" (cenário 4.5; FR-019, FR-023 e SC-003);
  - último responsável (cenário 4.6, FR-020); 503 e sem internet, com a repetição que não pede a confirmação de novo (cenário 4.7); já inativo, inclusive quando outra pessoa o inativou com a tela aberta (cenário 4.8);
  - sair com motivo ou com escolha de principal pede para descartar (cenário 4.9, FR-021); sem permissão (cenário 4.10, FR-024);
  - um bloco "Novo principal" por propriedade, só depois do primeiro envio, escolha obrigatória e reenvio com `primaryManagers` (cenário 4.11, FR-027);
  - único administrador e trava de cargo com "Entendi", nada alterado e permissões recarregadas no 403 (cenário 4.12, FR-028)
- [ ] T054 [US4] Atualizar `mobile/app/users/[id]/inactivate.jsx`: resumo, campo e barra fixa (USR 15.44 a 15.46 e 15.48), recusas (USR 15.50, 15.52, 15.54, 15.58 e 15.59), descartar (USR 15.53) e `OfflineRetryBanner` (USR 15.55) (depende de T014, T015, T052 e T053)
- [ ] T055 [US4] Conferir o bloco "Novo principal" com PROP 13.24 a 13.26 e USR 15.56 e 15.57 e ajustar só o que divergir em `mobile/features/users/components/NewPrimaryManagersField/index.jsx` e `mobile/features/users/new-primary-managers.js`. A transferência usa os mesmos arquivos: `mobile/features/users/__tests__/user-transfer-screen.test.js` continua passando sem mudar (research D11) (depende de T054)
- [ ] T056 [US4] [espera DEC C] Textos da confirmação (USR 15.47), do concluído (USR 15.49) e da indisponibilidade (USR 15.51) em `mobile/features/users/user-inactivation.js` e `mobile/app/users/[id]/inactivate.jsx`, com os casos em `mobile/features/users/__tests__/inactivate-screen.test.js` (FR-022). Até a resposta, ficam os textos de hoje; os botões dos frames já entram na T054 (depende de T054)
- [ ] T057 [P] [US4] [espera complemento do ADR-055] Teste de contrato em `users-tests/contract/test_inactivation_contract.py`: sem `users.personalData.read`, a resposta traz `maskedEmail` e não traz `email`; com ela, o contrário (research D5)
- [ ] T058 [US4] [espera complemento do ADR-055] Aplicar a regra em `_present_inactivated` e `inactivate_user` de `users/api/routes.py` e, no aplicativo, no mock de `mobile/services/users/users-service.mock.js`. Se o ADR decidir diferente, ou se o complemento não tiver merge até o PR #196 ficar pronto, voltar `inactivateUser` a `UserEnvelope` e `IMPLEMENTADO` no contrato, no lugar desta tarefa: a mudança é de mão única e não entra na `dev` sem ADR (constituição, princípio IV) (depende de T009 e T057)
- [ ] T059 [US4] Conferência com o Figma: USR 15.44 a 15.59 e PROP 13.24 a 13.26, tela por tela em 390 px, com o resultado na descrição do PR (SC-001). Os USR 15.47, 15.49 e 15.51 fecham depois da T056 (depende de T054 e T055)

**Ponto de verificação**: a inativação funciona sozinha a partir da rota `/users/<id>/inactivate`

---

## Fase 7: Acabamento e pontos transversais

- [ ] T060 [P] Teste transversal em `mobile/features/users/__tests__/permission-messages.test.js` (novo): nenhum texto de falta de permissão dos modelos de lista, convite e inativação contém nome técnico (`users.` ou `structures.`) (SC-005, FR-024)
- [ ] T061 [P] Atualizar a descrição técnica em `apps/mobile/docs/api-contract.md` (lista, opções, convite, detalhe, inativação e `grants`/`link` do hook) e `apps/mobile/docs/mocks.md` ("Todos" passa a mostrar os convites cancelados; o caso "CPF e endereço restritos" ganha o e-mail, o telefone e os campos mascarados), e em `services/users-api/README.md` se ele descrever a lista ou o detalhe
- [ ] T062 [espera #205] Trocar a menção ao ADR-055 "no PR #205" por link ao arquivo do ADR em `docs/04-contratos/openapi/usuarios.openapi.yaml`, `docs/03-modulos/usuarios/matriz-de-permissoes.md`, `docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md`, `docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md`, `docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md` e nos arquivos desta spec
- [ ] T063 Voltar o `x-sura-status` a `IMPLEMENTADO` em `docs/04-contratos/openapi/usuarios.openapi.yaml`: `listUsers` depois de T009, T021 e T023, `getUser` depois de T009 e `inactivateUser` depois de T058. Não mexer no cabeçalho nem em `info.version` (C11). Validar com `npx --yes @redocly/cli@latest lint usuarios autenticacao-e-acessos`
- [ ] T064 [espera DEC A] [espera DEC B] [espera DEC C] Aplicar as respostas na [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md) e tirar os `[NEEDS CLARIFICATION]` do `plan.md` e do `research.md`
- [ ] T065 Rodar as verificações do [quickstart.md](quickstart.md): `python -m ruff check services/users-api/src services/users-api/tests`, `python -m pytest services/users-api`, `npm --prefix apps/mobile test` e `npm --prefix apps/mobile run lint`
- [ ] T066 Percorrer o roteiro manual do [quickstart.md](quickstart.md) com os serviços locais, inclusive o passo 5 (nenhum dado completo no corpo da resposta) e o passo 15 (achar um usuário em até 3 interações, SC-006). Registrar o resultado na descrição do PR
- [ ] T067 Completar a descrição do PR #196: decisões do plan.md em "Decisão / Motivo / Como desfazer", divergências com o Figma tela por tela, pedidos à UX/UI, conflitos com os PRs da tabela do plan.md e os documentos que citam os arquivos alterados

---

## Dependências e ordem de execução

### Entre fases

- **Preparação (Fase 1)**: sem dependências
- **Base (Fase 2)**: o bloco "Aplicativo" (T011 a T016) bloqueia as telas; o bloco "Dados pessoais" (T003 a T010) e a T017 bloqueiam só T049, T058 e T063
- **US1 a US4**: depois da Base, independentes entre si. Na prática, US1 e US2 (P1) vêm antes de US3 e US4 (P2)
- **Acabamento (Fase 7)**: T060 depois das telas; T063 depois do código do servidor; T065 a T067 por último

### Externas

| Espera | Tarefas | Enquanto não chega |
| --- | --- | --- |
| Merge do #205 (ADR-055) | T004 a T010, T017, T022, T023, T049 e T062 | As telas seguem com os dados completos dos mocks. O PR #196 não recebe merge antes do #205 |
| Complemento do ADR-055 | T057 e T058 | `inactivateUser` continua com o e-mail completo no código. O PR #196 não recebe merge com essa mudança no contrato sem o complemento (T058) |
| DEC A | T043 e T064 | Confirmação de hoje ao sair do convite |
| DEC B | T031 e T064 | Texto do frame e botão "Convites pendentes" de hoje |
| DEC C | T056 e T064 | Textos de hoje |

- **SPEC-019 (PR #199)**: nenhuma tarefa espera por ela. Quem entrar depois troca a fonte das opções (research D7)
- **SPEC-016 (PR #195)**: empilha nesta branch e liga `onReactivate` (T047) e `onReactivateInactive` (T039)
- **SPEC-013**: já na `dev`

### Dentro de cada história

- Os testes são escritos antes da implementação e falham antes dela, salvo os de regressão (T003 e os casos que a tela de hoje já cumpre)
- Domínio, consulta e rota no servidor; modelo, componente e tela no aplicativo

### Oportunidades de paralelismo

- Fase 2: T011 a T016 em paralelo entre si e com T003 a T010
- US1: o servidor (T018 a T023) e o aplicativo (T024 a T030) correm em paralelo, pelo contrato
- US2, US3 e US4 tocam arquivos diferentes, menos `users-service.mock.js` (T017, T026 e T058) e `user-presentation.js` (T017 e T025)

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Testes do servidor juntos:
Tarefa: "Testes unitários do filtro de situação em users-tests/unit/test_UserStatusFilter.py"
Tarefa: "Testes de escopo em users-tests/contract/test_user_queries_scope_contract.py"

# No aplicativo, ao mesmo tempo:
Tarefa: "Testes do modelo da lista em mobile/features/users/__tests__/user-list-model.test.js"
Tarefa: "UserCard e LoadStates conforme os frames"
```

---

## Estratégia de implementação

### MVP primeiro (só a história de usuário 1)

1. Fases 1 e 2 (bloco "Aplicativo"; "Dados pessoais" assim que o #205 tiver merge)
2. Fase 3 (US1)
3. **PARAR E VALIDAR**: buscar, filtrar por "Convite pendente" e carregar mais

### Entrega incremental

1. US1 → US2: a porta de entrada e o convite
2. US3 → US4: consulta e inativação
3. Tarefas que esperavam o ADR-055, o complemento dele e as DECs
4. Acabamento

## Observações

- [P] = arquivos diferentes, sem dependências
- Faça commit a cada tarefa ou grupo lógico de tarefas
- Os testes citam o cenário (por exemplo, "cenário 1.8") no nome ou na docstring
- Código, comentários, logs e testes em português do Brasil, citando `RN-USER-…`, `RN-ORG-…`, ADRs e DECs
- O que o frame não desenha não é preenchido por quem implementa: vai à UX/UI (AGENTS.md, "Como agir", item 3)
