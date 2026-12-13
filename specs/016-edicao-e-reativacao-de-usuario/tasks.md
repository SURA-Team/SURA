---

description: "Lista de tarefas da SPEC-016 — Edição e reativação de usuário"
---

# Tarefas: Edição e reativação de usuário

**Entrada**: documentos de desenho em `specs/016-edicao-e-reativacao-de-usuario/`

**Tarefa no Suricato**: SPEC-016. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md) e [contracts/casos-de-teste-de-reativacao.md](contracts/casos-de-teste-de-reativacao.md). Contratos oficiais: [Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml) (`reactivateUser`) e [Autenticação e Acessos](../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) (`issueTemporaryPassword`, `login`, `forgotPassword` e `resetPassword`).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, citada como "cenário H.N" (história.cenário). A tabela de casos liga cada cenário à camada de teste e define a massa. O que não pode ser automatizado vira verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US3)
- **[espera …]**: a tarefa não começa antes do merge ou da resposta indicada. As demais não dependem dela

| Marca | O que precisa acontecer |
| --- | --- |
| `[espera #205]` | Merge do ADR-056 — Reativação de usuário ([PR #205](https://github.com/SURA-Team/SURA/pull/205)) |
| `[espera DEC-108 q1]` e `[espera DEC-108 q2]` | Resposta da UX/UI ao ponto de mesmo nome do plan.md, "Decisão de tela" |
| `[015: Tnnn]` | Tarefa da SPEC-015 (branch base desta pilha) concluída: o código dela é o ponto de ligação |

## Convenções de caminho

- `users/` = `services/users-api/src/users_api/` e `users-tests/` = `services/users-api/tests/`
- `auth/` = `services/auth-api/src/auth_api/` e `auth-tests/` = `services/auth-api/tests/`
- `mobile/` = `apps/mobile/src/`
- "USR 15.NN" e "USR 16.NN" são os frames da tabela "Telas e frames do Figma" do spec.md. Antes de escrever o código de uma tela, abra o frame pelo MCP do Figma (arquivo `3MlgOKlfzupVt9GX9dqxdw`). Onde o frame diverge do Design System, vale o frame

**Fora desta lista**: edição de outro usuário (ADR-034; só a conferência de que ela não existe, cenário 3.3), lista restritiva (FR-013), tela de histórico do usuário (ajuste 3 do `spec.md`, no plano) e as operações de opções (SPEC-019).

---

## Fase 1: Preparação

**Objetivo**: branch atualizada, linha de base dos testes e massa do mock

- [ ] T001 Trazer para esta branch a `feat/SPEC-015-usuarios-lista-convite-e-detalhe` atualizada (`git merge`, ADR-039, item 3) e rodar a linha de base: `python -m pytest services/users-api`, `python -m pytest services/auth-api`, `npm --prefix apps/mobile test` e `npm --prefix apps/mobile run lint`. Registrar no PR as falhas que já existiam e quais tarefas da SPEC-015 citadas aqui (`[015: …]`) já estão prontas. Conferir se o PR #205 já tem merge
- [ ] T002 [P] Acrescentar ao mock do aplicativo a massa da [tabela de casos](contracts/casos-de-teste-de-reativacao.md#massa) que faltar (Fábio e Gil inativos, Adriana ativa, cargos `camareira` e `sem-perfil`) em `mobile/services/users/users-service.mock.js` e as pessoas `reativador`, `reativador-completo` e `leitor` em `mobile/services/mocks/fixtures/permissions-fixtures.js`

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: permissão, tabela, credencial da Auth API e serviço do aplicativo, usados por mais de uma história

**CRÍTICO**: o bloco "Aplicativo" termina antes das telas das histórias. Os blocos do servidor esperam o ADR-056 e não bloqueiam as telas, que seguem com o mock (ADR-021)

### `users-api` (research D2, D3, D4 e D7)

- [ ] T003 [P] [espera #205] Testes do catálogo em `users-tests/unit/test_RegisterPermissionCatalog.py`: `users.users.reactivate` registrada, com a descrição da Matriz de Permissões de Usuários e sem escopo aceito (`allowedScopes` vazio); concessão com escopo recusada como nas demais permissões sem escopo (cenários 2.3 e 2.5)
- [ ] T004 [espera #205] Acrescentar `USERS_REACTIVATE = "users.users.reactivate"` ao `PERMISSION_CATALOG` de `users/domain/permissions.py`, sem escopo (research D7; depende de T003)
- [ ] T005 [P] [espera #205] Testes unitários do domínio em `users-tests/unit/test_Reactivation.py` (novo): só `inactive` é reativável (`data-model.md` › `REACTIVATABLE_STATUSES`); comparação do vínculo pedido com o da chave já usada; pendente com mais de 24 horas é vencida (research D2)
- [ ] T006 [espera #205] Criar `users/domain/reactivation.py` com `ReactivationRequest`, `PendingReactivation`, `ReactivatedUser` e `REACTIVATABLE_STATUSES`, pelo `data-model.md`, seção 1, sem importar HTTP nem banco (depende de T005)
- [ ] T007 [P] [espera #205] Criar a migração `services/users-api/alembic/versions/20261213_user016a_user_reactivations.py` com a tabela `user_reactivations` (`data-model.md` › `user_reactivations`: `id`, `user_id` com índice e FK, `idempotency_key` única com `user_id`, `property_id`, `sector_id`, `job_title_id`, `requested_by`, `requested_at`, `confirmed_at`, `superseded_at`, `previous_status`, `new_status`) e o `downgrade`
- [ ] T008 [P] [espera #205] Acrescentar `IdempotencyKeyReusedError` e `ReactivationSupersededError` a `users/application/errors.py` e o mapeamento em `users/api/errors.py`: 409 `IDEMPOTENCY_KEY_REUSED` e 503 `SERVICE_UNAVAILABLE` (`data-model.md`, "Erros novos")
- [ ] T009 [P] [espera #205] Acrescentar as ações `UserReactivationRequested` e `UserReactivated` a `users/domain/audit.py`, com os metadados do `data-model.md` › "Auditoria" e nunca CPF, endereço, e-mail ou senha
- [ ] T010 [espera #205] Testes de integração do repositório em `users-tests/integration/test_PostgresReactivation.py` (novo): criar pendente com trava por usuário; outra chave marca a pendente como substituída; achar pela chave; confirmação numa transação (vínculo antigo para `user_official_link_history` com o `ended_at` da última inativação e `ended_by` nulo, vínculo novo, perfis do cargo sem o `admin`, `active`, `confirmed_at`); confirmação recusada quando a pendente foi substituída ou o usuário já não está inativo (research D2 e D3; depende de T007)
- [ ] T011 [espera #205] Criar a porta `users/application/ports/reactivation.py` e `users/infrastructure/postgres_reactivation_repository.py`, reaproveitando a cópia dos perfis do cargo do convite (`_copy_job_title_roles`) e a trava consultiva (`pg_advisory_xact_lock`) (depende de T006 e T010)
- [ ] T012 [P] [espera #205] Acrescentar `purpose` opcional ao emissor `users/infrastructure/clients/auth_api_temporary_password_issuer.py` e à porta dele: sem finalidade, a chamada do convite continua sem corpo; com `reactivation`, envia `{"purpose": "reactivation"}`, com a `Idempotency-Key` e a correlação de hoje. Testes no arquivo de testes do emissor que já existe

### `auth-api` (research D5 e D6)

- [ ] T013 [P] [espera #205] Testes unitários da emissão com finalidade em `auth-tests/unit/test_TemporaryPasswordReactivation.py` (novo): `reactivation` só para `inactive` (senão `USER_INVALID_STATE`); apaga a senha definitiva; invalida a temporária vigente; grava a nova com 24 horas; envia o e-mail da reativação; depois do commit revoga sessões e refresh tokens e invalida o cache de autorização; repetição com a mesma chave devolve a emissão original, sem outro e-mail, e revoga de novo; falha no envio não apaga a senha definitiva nem deixa senha nova válida; auditoria com `purpose` e `previousPasswordInvalidated`, sem a senha (seção "E-mail da reativação" dos casos de teste; cenário 1.4). Acrescentar a `auth-tests/unit/test_TemporaryPasswordRepository.py` os casos do repositório: a emissão `reactivation` apaga a senha definitiva, a `invitation` continua sem apagar, e a falha no envio desfaz as duas
- [ ] T014 [espera #205] Implementar a finalidade em `auth/domain/temporary_password.py`, `auth/application/temporary_password_service.py`, `auth/application/ports/temporary_password_repository.py`, `auth/infrastructure/repositories/postgres_temporary_password_repository.py` e `auth/infrastructure/repositories/in_memory_temporary_password_repository.py` (apagar o hash na mesma transação da emissão) e `auth/domain/audit.py` (depende de T013)
- [ ] T015 [espera #205] Testes de contrato em `auth-tests/contract/test_auth_temporary_password_contract.py`: sem corpo, convite como hoje; `{"purpose": "invitation"}` igual; `{"purpose": "reactivation"}` com usuário inativo, 200 com `TemporaryPasswordIssued`; com usuário convidado, 409 `USER_INVALID_STATE`; `purpose` desconhecido ou campo a mais, 400 `VALIDATION_ERROR`; conferidos contra `TemporaryPasswordIssueInput` do contrato oficial
- [ ] T016 [espera #205] Aceitar o corpo opcional em `auth/api/schemas/` (`extra="forbid"`) e na rota de `issueTemporaryPassword` em `auth/api/routes/auth.py` (depende de T014 e T015)
- [ ] T017 [P] [espera #205] Testes do e-mail da reativação em `auth-tests/unit/test_ReactivationEmailTemplates.py` (novo): assunto, título, textos, rótulos, dados variáveis, link de download, passos e aviso de segurança da seção "E-mail da reativação" do `spec.md`, em HTML e em texto; nenhuma ocorrência de "convite", do vínculo nem de quem reativou; sem o passo do autocadastro
- [ ] T018 [espera #205] Criar `auth/infrastructure/email_senders/reactivation_email_templates.py` sobre `email_layout.py` e `send_reactivation_email(email, temporary_password)` em `auth/infrastructure/email_senders/invitation_email_senders.py` e nos remetentes de teste, com o link de download da configuração (research D6; depende de T017). Acrescentar o caso a `auth-tests/unit/test_InvitationEmailSender.py`
- [ ] T019 [espera #205] Testes do acesso do reativado em `auth-tests/unit/test_AuthServiceReactivatedAccess.py` (novo) e em `auth-tests/contract/test_auth_login_contract.py`, `auth-tests/contract/test_auth_password_forgot_contract.py` e `auth-tests/contract/test_auth_password_reset_contract.py` (cenário 1.4):
  - `active` sem senha definitiva: a senha anterior responde `AUTH_LOGIN_FAILED`; a temporária abre sessão com `passwordChangeRequired: true`; a troca libera a sessão;
  - temporária vencida e correta: `AUTH_TEMPORARY_PASSWORD_EXPIRED`;
  - `forgotPassword`, `verifyPasswordCode` e `resetPassword` funcionam para o `active` sem senha definitiva; continuam recusados, em silêncio, para `invited` e `invitation_expired`;
  - `resetPassword` invalida a temporária vigente: depois dela, a temporária não entra
- [ ] T020 [espera #205] Guardar a situação crua do Serviço de Usuários no usuário montado por `auth/application/directory_user_repository.py` e usá-la em `request_password_reset`, `verify_password_code` e `confirm_password_reset` de `auth/application/auth_service.py`, no lugar de `password_hash is None`; invalidar a temporária vigente em `confirm_password_reset` (research D5; depende de T019)

- [ ] T055 [espera #205] Criar `services/auth-api/tests/integration/test_PostgresTemporaryPasswordReactivation.py`, o primeiro teste de integração do `auth-api`, no padrão de `users-tests/integration/test_PostgresTransfer.py` (roda só com `AUTH_TEST_POSTGRES_URL` apontando para um banco vazio e descartável, criado pelas migrações do Alembic): emissão `reactivation` apaga a senha definitiva e invalida a temporária anterior na mesma transação; falha no envio desfaz tudo; repetição com a mesma chave devolve a emissão original (cenário 1.4; depende de T014)

### Aplicativo (research D10)

- [ ] T021 [P] Acrescentar `USERS_REACTIVATE: "users.users.reactivate"` a `PERMISSIONS` em `mobile/services/permissions/permissions-service.js`, com o teste em `mobile/services/__tests__/permissions-service.test.js`
- [ ] T022 Serviço da reativação [015: T026]: `reactivateUser(id, { officialLink }, idempotencyKey)` em `mobile/services/users/users-service.api.js`, com o cabeçalho `Idempotency-Key`; `reactivateUser` e `getReactivationOptions(context)` na fachada `mobile/services/users/users-service.js`, com a mesma fonte e o mesmo formato de `getTransferOptions` (research D10); mock em `mobile/services/users/users-service.mock.js` com sucesso, `USER_INVALID_STATE`, `VALIDATION_ERROR` por campo, `JOB_TITLE_WITHOUT_ROLES`, `FORBIDDEN`, `IDEMPOTENCY_KEY_REUSED`, `SERVICE_UNAVAILABLE` e a repetição pela chave. Testes em `mobile/services/__tests__/users-service.api.test.js` e `mobile/services/__tests__/users-service.test.js`

**Ponto de verificação**: base pronta; as telas já podem começar com o mock

---

## Fase 3: História de usuário 1 - Reativar um usuário inativo com novo vínculo (Prioridade: P1) MVP

**Objetivo**: quem tem `users.users.reactivate` reativa o inativo com novo vínculo, e ele volta só com a senha temporária nova

**Teste independente**: com Fábio inativo e o `reativador`, reativar no Hotel Batel · Governança · Camareira e conferir situação, vínculo, perfis, registro e acesso

### Testes da história de usuário 1

- [ ] T023 [P] [US1] [espera #205] Testes unitários do caso de uso em `users-tests/unit/test_UserReactivationService.py` (novo), com Estrutura Organizacional, Auth API e Chat falsos:
  - ordem do research D2: permissão, usuário, chave, situação, vínculo, cargo, pendente, Auth API com `purpose: reactivation` e o id da reativação como chave, confirmação, aviso ao Chat depois do commit (cenário 1.1);
  - nenhuma chamada a Estrutura Organizacional para responsabilidades, nem com o vínculo igual ao anterior (cenário 1.2);
  - `UserReactivationRequested` na pendente e `UserReactivated` na confirmação, com situação anterior e nova e os ids do vínculo, e nenhum CPF, endereço, e-mail ou senha nos metadados (cenário 1.3);
  - perfis = cópia dos perfis do novo cargo, sem o `admin` (cenário 1.4)
- [ ] T024 [P] [US1] [espera #205] Testes de contrato em `users-tests/contract/test_reactivation_contract.py` (novo), conferidos contra `ReactivationEnvelope` do contrato oficial: 200 com `status` `active`, vínculo com os nomes e `reactivatedAt`, sem `email`, `cpf`, `phone` e `address`; depois, `getUser` mostra `active` e só o vínculo novo (cenário 1.1)
- [ ] T025 [P] [US1] [espera #205] Testes de integração da reativação inteira em `users-tests/integration/test_PostgresReactivation.py`: Fábio reativado com o mesmo vínculo de antes tem a linha antiga no histórico e uma linha nova, e Gil não volta a responsável (cenário 1.2); `user_reactivations` com `previous_status` `inactive`, `new_status` `active` e `confirmed_at` (cenário 1.3); `user_roles` só com `governanca` (cenário 1.4)
- [ ] T026 [P] [US1] Testes do modelo do formulário em `mobile/features/users/__tests__/user-reactivation.test.js` (novo): campos obrigatórios; trocar a propriedade limpa setor e cargo; chave gerada na confirmação e mantida até uma edição (`data-model.md` › `idempotencyKey`); `isDirty`; resultado de cada resposta pela tabela do research D11 (cenários 1.1, 2.1 a 2.4)
- [ ] T027 [P] [US1] Testes da tela em `mobile/features/users/__tests__/reactivation-screen.test.js` (novo): USR 16.04, 16.05, 16.07, 16.08 e 16.09 nessa ordem; "Enviando…" bloqueia o segundo toque; o sucesso só aparece depois do 200; sair com dados pede o USR 16.14 (cenário 1.1)
- [ ] T028 [P] [US1] Teste do primeiro acesso do reativado em `mobile/services/__tests__/first-access.test.js`: usuário `active` com `passwordChangeRequired: true` vai à troca de senha e, depois dela, à tela inicial, sem o autocadastro (cenário 1.4)

### Implementação da história de usuário 1

- [ ] T029 [US1] [espera #205] Criar `users/application/user_reactivation_service.py` com a ordem completa do research D2 (inclusive retomada, repetição concluída, chave com outro vínculo, substituição, pendente vencida e 503 na confirmação substituída) e o aviso ao Chat do D4, reaproveitando `resolve_link` do convite (depende de T004, T006, T008, T009, T011, T012, T023 e T025)
- [ ] T030 [US1] [espera #205] Criar a rota `POST /users/{id}/reactivate` em `users/api/reactivation.py` (novo), registrada como as demais em `users/api/routes.py`, com `ReactivationInput` (`extra="forbid"`) e a saída `ReactivatedUser` em `users/api/schemas.py`, o cabeçalho `Idempotency-Key` obrigatório (1 a 255 caracteres, senão 400) e a montagem em `users/api/dependencies.py` (depende de T024 e T029)
- [ ] T031 [US1] Criar o modelo `mobile/features/users/user-reactivation.js` (`data-model.md`, seção 3), sem regra de negócio do servidor (depende de T026)
- [ ] T032 [US1] Criar `mobile/features/users/components/ReactivationForm/index.jsx` e a tela `mobile/app/users/[id]/reactivate.jsx`, registrada em `mobile/app/users/_layout.jsx`, com `JobTitleSheet`, `BottomSheet` e `DiscardChangesModal` da SPEC-015 [015: T012, T014, T037]; confirmação antes do envio e `Crypto.randomUUID()` na confirmação (depende de T022, T027 e T031)
- [ ] T033 [US1] [espera DEC-108 q1] Trocar o texto de `AUTH_TEMPORARY_PASSWORD_EXPIRED` em `getLoginErrorMessage` de `mobile/services/http/errors.js` pela resposta da DEC-108 q1, com o teste em `mobile/services/__tests__/first-access.test.js`; até a resposta, fica o texto de hoje (research D12; cenário 1.4)
- [ ] T034 [US1] Conferência com o Figma: abrir os USR 16.04, 16.05, 16.07, 16.08, 16.09 e 16.14 antes de T032 e comparar a tela pronta, a 390 px; o resultado, frame por frame, vai na descrição do PR, e as divergências viram pedido à UX/UI

**Ponto de verificação**: a reativação funciona de ponta a ponta com o mock e, depois do #205, com os serviços

---

## Fase 4: História de usuário 2 - Reativação recusada com segurança (Prioridade: P1)

**Objetivo**: nenhuma recusa altera o usuário, e a repetição é segura

**Teste independente**: tentar cada recusa da tabela de casos e conferir que o usuário continua como estava

### Testes da história de usuário 2

- [ ] T035 [P] [US2] [espera #205] Testes de contrato das recusas em `users-tests/contract/test_reactivation_contract.py`:
  - Adriana: 409 `USER_INVALID_STATE`, nada muda e a Auth API não é chamada (cenário 2.1);
  - sem `officialLink`, com campo desconhecido, sem `Idempotency-Key`, propriedade inativa, setor fora do tipo, cargo de outro setor: 400 com `details.field`; cargo `sem-perfil`: 409 `JOB_TITLE_WITHOUT_ROLES`; Fábio continua inativo (cenário 2.2);
  - `leitor`: 403 `FORBIDDEN` com `requiredPermission` `users.users.reactivate` (ADR-019); usuário inexistente: 404 (cenário 2.3);
  - `reativador` sem vínculo próprio reativa para cargo acima do dele, em outra propriedade: 200, sem consulta à árvore de cargos (cenário 2.5)
- [ ] T036 [P] [US2] [espera #205] Testes da repetição em `users-tests/unit/test_UserReactivationService.py` e `users-tests/integration/test_PostgresReactivation.py` (cenário 2.4): Auth API fora, 503, Fábio inativo com o vínculo e os perfis de antes, `UserReactivated` com `success: false`; repetir com a mesma chave conclui uma vez só, com um `UserReactivated`; Estrutura fora, 503 sem gravar nada; repetir depois de concluída devolve o mesmo 200 sem novo efeito; mesma chave com outro vínculo, 409 `IDEMPOTENCY_KEY_REUSED`; outra chave com pendente, a pendente é substituída; pendente substituída na confirmação, 503; pendente com mais de 24 horas, nova emissão
- [ ] T037 [P] [US2] Testes dos estados em `mobile/features/users/__tests__/reactivation-screen.test.js`: USR 16.12 (cenário 2.1); USR 16.10 e 16.11 junto ao campo de `details.field` (cenário 2.2); USR 16.15 sem o nome técnico da permissão, com recarga das permissões (cenário 2.3); USR 16.13 com "Tentar novamente" usando a mesma chave, e chave nova só depois de `IDEMPOTENCY_KEY_REUSED`; USR 16.16 sem registrar nada (cenário 2.4); propriedade, setor e cargo todos livres, sem campo travado (cenário 2.5); 404 com o estado de usuário indisponível da SPEC-015; `JOB_TITLE_WITHOUT_ROLES` no USR 16.13 até a DEC-108 q2

### Implementação da história de usuário 2

- [ ] T038 [US2] Mostrar os estados na tela de reativação (`mobile/app/users/[id]/reactivate.jsx` e `ReactivationForm`), com `InlineAlert` com ação, `OfflineRetryBanner` e `isNetworkFailure` da SPEC-015 [015: T011, T013, T015] e o `reload()` das permissões [015: T016] (depende de T032 e T037)
- [ ] T039 [US2] [espera #205] Ajustar `users/application/user_reactivation_service.py` e `users/infrastructure/postgres_reactivation_repository.py` até T035 e T036 passarem, sem mudar a ordem do research D2 (depende de T029)
- [ ] T040 [US2] [espera DEC-108 q2] Estado de cargo sem perfil pela resposta da DEC-108 q2, em `mobile/features/users/user-reactivation.js` e `ReactivationForm`, com o teste em `mobile/features/users/__tests__/reactivation-screen.test.js` (research D11)
- [ ] T041 [US2] Conferência com o Figma: abrir os USR 16.10, 16.11, 16.12, 16.13, 16.15 e 16.16 antes de T038 e comparar a tela pronta; o resultado vai na descrição do PR

**Ponto de verificação**: as histórias 1 e 2 funcionam de forma independente

---

## Fase 5: História de usuário 3 - Chegar à reativação a partir do convite e do detalhe (Prioridade: P2)

**Objetivo**: o botão "Reativar usuário" aparece nos dois pontos da SPEC-015 só para quem pode reativar

**Teste independente**: partir do USR 15.30 e do USR 15.38 e chegar ao formulário

### Testes da história de usuário 3

- [ ] T042 [P] [US3] Testes da busca do inativo em `mobile/features/users/__tests__/inactive-user-lookup.test.js` (novo): chama `listUsers` com `status=inactive`, `search` igual ao e-mail e `pageSize=10`; acha só o item com `email` igual, sem diferenciar maiúsculas; item sem `email`, nenhum igual ou falha da busca devolvem nada; sem `users.users.reactivate` ou sem `users.users.read` sem escopo, não chama (research D9; cenário 3.1)
- [ ] T043 [P] [US3] Testes dos pontos de entrada em `mobile/features/users/__tests__/reactivation-entry.test.js` (novo):
  - convite para o e-mail de Fábio: aviso do USR 15.30; `reativador-completo` vê "Reativar usuário" depois da busca, e o toque abre o detalhe de Fábio; durante a busca, sem o botão; `reativador`, `leitor` e falha da busca, sem o botão (cenário 3.1);
  - detalhe de Fábio: `reativador` vê "Reativar usuário" no fim, e o toque abre `/users/<id>/reactivate`; `leitor` não vê; usuário ativo nunca tem o botão (cenário 3.2);
  - detalhe de qualquer usuário sem "Editar", com "Transferir" e "Inativar" como na SPEC-015 (cenário 3.3)
- [ ] T044 [P] [US3] Testes de contrato em `users-tests/contract/test_reactivation_contract.py`: `PATCH` e `PUT` em `/users/{id}` não são aceitos: nenhuma resposta 2xx (a rota só tem `GET`) e o usuário não muda (cenário 3.3; FR-012); e, como regressão, o convite para o e-mail de um inativo continua com 409 `USER_EMAIL_BELONGS_TO_INACTIVE_USER`, sem criar convite (FR-009; SC-005), em `users-tests/contract/test_invitation_contract.py` se o caso ainda não existir

### Implementação da história de usuário 3

- [ ] T045 [US3] Criar `mobile/features/users/inactive-user-lookup.js` (`data-model.md` › "Botão no aviso do convite") (depende de T022 e T042)
- [ ] T046 [US3] Passar `onReactivate` a `UserDetails` em `mobile/app/users/[id]/index.jsx` quando o usuário está `inactive` e quem abre tem `users.users.reactivate` [015: T047, T048] (research D8; depende de T021 e T043)
- [ ] T047 [US3] Passar `onReactivateInactive` ao `InvitationForm` em `mobile/app/users/invite.jsx` depois do 409 `USER_EMAIL_BELONGS_TO_INACTIVE_USER`, com o resultado de T045 [015: T039, T042] (research D9; depende de T045)
- [ ] T048 [US3] Conferência com o Figma: abrir os USR 15.30 e 15.38 antes de T046 e T047 e comparar as telas prontas, com e sem o botão; o resultado vai na descrição do PR

**Ponto de verificação**: as três histórias funcionam de forma independente

---

## Fase 6: Acabamento e assuntos transversais

- [ ] T049 [P] Atualizar `apps/mobile/docs/api-contract.md` (`reactivateUser`, `getReactivationOptions`) e `apps/mobile/docs/mocks.md` (massa e casos da reativação no mock)
- [ ] T050 Atualizar a [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md): na seção 5.3, o caminho "Reativar usuário"; na seção 16, a pendência da DOC-072 resolvida pelo ADR-056 e pela SPEC-016, com os frames conferidos em T034, T041 e T048 (depende delas)
- [ ] T051 Passar `reactivateUser` e `issueTemporaryPassword` a `IMPLEMENTADO` nos dois contratos quando o código estiver na branch e conferido; `login`, `forgotPassword` e `resetPassword` continuam em `AJUSTE_APROVADO` por outras entregas (research D14). Rodar `npx --yes @redocly/cli@latest lint` nos dois arquivos (depende de T016, T020 e T030)
- [ ] T052 Depois do merge do #205: trocar as menções "ADR-056 — Reativação de usuário (PR #205)" por links para `docs/02-arquitetura/adrs/ADR-056-reativacao-de-usuario.md` nos contratos, na FEAT-USER-015, nas Regras de negócio de Estrutura Organizacional, no `plan.md` e no `research.md`. Se este for o último PR do grupo a receber merge, acrescentar o ADR-056 em `x-sura-adrs` e a linha de "Origem da alteração" nos dois contratos (research D14; C11)
- [ ] T053 Rodar as verificações do [quickstart.md](quickstart.md) e o roteiro manual: o passo 2 mede o tempo da reativação a partir do detalhe (SC-001, até 2 minutos), e o passo 4 confere o e-mail recebido; o resultado vai na descrição do PR
- [ ] T054 Preparar a descrição do PR: conferências com o Figma (T034, T041 e T048), decisões aceitas de antemão (plan.md), rascunho da DEC-108, pedidos à UX/UI, ajustes do `spec.md` e as falhas de linha de base de T001

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências
- **Base (Fase 2)**: o bloco "Aplicativo" bloqueia as telas; os blocos do servidor esperam o #205 e bloqueiam só as tarefas de servidor das histórias
- **Histórias (Fases 3 a 5)**: dependem da Base. A US2 usa a tela e o caso de uso da US1; a US3 só depende da Base e da SPEC-015
- **Acabamento (Fase 6)**: depois das histórias

### O que espera o quê

| Espera | Tarefas | Enquanto não chega |
| --- | --- | --- |
| Merge do #205 (ADR-056) | T003 a T020, T023 a T025, T029, T030, T035, T036, T039, T052 e T055 | As telas seguem com o mock (ADR-021). O PR #195 não recebe merge antes do #205 |
| DEC-108 q1 | T033 | Texto de hoje no login |
| DEC-108 q2 | T040 | USR 16.13 para cargo sem perfil |
| SPEC-015 (PR #196, base) | T022 [015: T026]; T032 [015: T012, T014, T037]; T038 [015: T011, T013, T015, T016]; T046 [015: T047, T048]; T047 [015: T039, T042] | O PR #195 não recebe merge antes do #196 (ADR-039, item 3) |

- A busca do inativo por e-mail (T045) só acha o item para quem tem `users.personalData.read` depois das T022 e T023 da SPEC-015 (`[espera #205]` lá, ADR-055). Antes delas, a busca compara o e-mail para todos, e o teste de T042 usa o mock
- **SPEC-019 (PR #199)**: nenhuma tarefa espera por ela; quem entrar depois troca a fonte de `getReactivationOptions` (research D10)

### Dentro de cada história

- Os testes são escritos antes da implementação e falham antes dela
- Domínio, repositório, caso de uso e rota no servidor; modelo, componente e tela no aplicativo

### Oportunidades de paralelismo

- Fase 2: `users-api` (T003 a T012), `auth-api` (T013 a T020 e T055) e aplicativo (T021 e T022) em paralelo
- US1: o servidor (T023 a T025, T029 e T030) e o aplicativo (T026 a T028, T031 e T032) correm em paralelo, pelo contrato
- US3 toca arquivos diferentes da US1 e da US2, menos `users-service.mock.js` (T022)

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Testes do servidor juntos:
Tarefa: "Testes unitários do caso de uso em users-tests/unit/test_UserReactivationService.py"
Tarefa: "Testes de contrato em users-tests/contract/test_reactivation_contract.py"

# No aplicativo, ao mesmo tempo:
Tarefa: "Testes do modelo em mobile/features/users/__tests__/user-reactivation.test.js"
Tarefa: "Testes da tela em mobile/features/users/__tests__/reactivation-screen.test.js"
```

---

## Estratégia de implementação

### MVP primeiro (só a história de usuário 1)

1. Fase 1 e o bloco "Aplicativo" da Fase 2
2. Telas da US1 com o mock
3. Depois do #205: blocos do servidor da Fase 2 e servidor da US1
4. **PARAR E VALIDAR**: reativar Fábio e entrar com a senha temporária

### Entrega incremental

1. US1 → US2: reativar e recusar com segurança
2. US3: pontos de entrada
3. Tarefas que esperavam a DEC-108
4. Acabamento

## Observações

- [P] = arquivos diferentes, sem dependências
- Faça commit a cada tarefa ou grupo lógico de tarefas
- Os testes citam o cenário (por exemplo, "cenário 2.4") no nome ou na docstring
- Código, comentários, logs e testes em português do Brasil, citando `RN-USER-…`, `RN-ORG-…`, ADRs e DECs
- O que o frame não desenha não é preenchido por quem implementa: vai à UX/UI (AGENTS.md, "Como agir", item 3)
