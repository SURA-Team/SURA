---

description: "Lista de tarefas da SPEC-017 — Autocadastro no primeiro acesso"
---

# Tarefas: Autocadastro no primeiro acesso

**Entrada**: documentos de desenho em `specs/017-autocadastro/`

**Tarefa no Suricato**: SPEC-017. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/README.md)

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado. Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US6)
- **⏳ ADR-057**: a tarefa espera o merge do PR #205 (ADR-057 — CPF já em uso no autocadastro e limite de tentativas). O código pode ser escrito na branch, mas o PR desta spec só recebe merge depois do merge do #205 (AGENTS.md, "Como agir", item 2).
- **UX-1** e **UX-2**: respondidos pela DEC-084 q1 e q2 (aba Decisões do Suricato), com os frames USR 17.23 e 17.24; ver o [plan.md](plan.md#pontos-que-dependem-da-uxui). T014 e T072 seguem a resposta.

## Convenções de caminho

- Serviço: `services/users-api/src/users_api/` e `services/users-api/tests/`
- Aplicativo: `apps/mobile/src/`
- Testes de tela do app: `apps/mobile/src/features/first-access/__tests__/`, com o mock de cliente (`EXPO_PUBLIC_USE_MOCKS=true`, `EXPO_PUBLIC_MOCK_LATENCY_MS=0`), no padrão de `apps/mobile/src/features/properties/__tests__/property-create-screen.test.js`
- Contratos: já alterados nesta branch (`docs/04-contratos/openapi/usuarios.openapi.yaml` e `arquivos.openapi.yaml`); o código segue o contrato

---

## Fase 1: Preparação

**Objetivo**: ambiente e leitura dos frames

- [X] T001 Ler a documentação versionada do Expo SDK 58 (https://docs.expo.dev/versions/v58.0.0/) para `expo-image-picker`, `expo-file-system` e `AppState`, conforme `apps/mobile/AGENTS.md`, e registrar no PR qualquer divergência com o uso atual em `apps/mobile/src/app/first-access/registration.jsx`
- [X] T002 [P] Abrir pelo MCP do Figma os frames USR 17.01 a 17.24 da página SPEC 017 — AUTOCADASTRO (links no `spec.md`) e anotar, no rascunho da descrição do PR, os textos, a ordem dos campos e as ações de cada frame que diferem do código atual de `apps/mobile/src/features/first-access/components/`

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: a camada de serviço do app e o mock de cliente falam o contrato novo

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

- [X] T003 Garantir que o erro devolvido por `apiRequest` preserve `details.field`, `details.fields`, `details.reason` e o cabeçalho `Retry-After` em `apps/mobile/src/services/http/` (ajustar só se faltar), com teste em `apps/mobile/src/services/__tests__/users-self-registration.api.test.js` (o do `Retry-After` ficou em `apps/mobile/src/services/__tests__/http-client-file.test.js`)
- [X] T004 Acrescentar ao mock de cliente de `completeMyRegistration` em `apps/mobile/src/services/users/users-service.mock.js`: `details.fields` com todos os campos recusados; contador de recusas por CPF em uso, com `USER_CPF_ATTEMPTS_EXCEEDED` (429) a partir da 6ª chamada na janela de 24 h ([data-model.md](data-model.md), seção 1, "Regras da janela"); recusa de `photoFileId` marcado como reprovado (`VALIDATION_ERROR`, `details.field: photoFileId`); e `photoStatus` ([data-model.md](data-model.md), seção 2) nas respostas do próprio perfil, com um gatilho de fixture para simular a foto reprovada em `apps/mobile/src/services/mocks/fixtures/users-fixtures.js`
- [X] T005 [P] Atualizar `MESSAGES` em `apps/mobile/src/features/first-access/registration-form-model.js`: `POSTAL_CODE_INVALID` = "Confira o CEP: são 8 números." (`DEC-062` q1); acrescentar `CPF_ATTEMPTS_TITLE` = "Muitas tentativas com CPF já cadastrado" e `CPF_ATTEMPTS_DESCRIPTION` = "Tente de novo amanhã ou fale com o RH." (FR-015, USR 17.22); acrescentar o texto de consulta indisponível do USR 17.10 ("Não foi possível buscar o endereço agora. Preencha abaixo."); conferir os demais com os frames anotados em T002

**Ponto de verificação**: `npm --prefix apps/mobile test` verde; as histórias podem começar

---

## Fase 3: História de usuário 1 - Quatro etapas no desenho revisado (Prioridade: P1) 🎯 MVP

**Objetivo**: "Crie sua conta" em quatro etapas, igual aos frames USR 17.01, 17.08, 17.12, 17.17 e 17.20

**Teste independente**: com um usuário em cadastro pendente no mock, percorrer as quatro etapas com dados válidos e sem foto até a conclusão

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

- [X] T006 [P] [US1] Teste de tela do cenário 1 (etapa Dados com "Etapa 1 de 4", "cerca de 3 min" e os campos nome, sobrenome, CPF e telefone, sem "E-mail de acesso" — `DEC-074` q2) em `apps/mobile/src/features/first-access/__tests__/registration-screen.test.js`
- [X] T007 [P] [US1] Teste de tela do cenário 2 (dados válidos + "Continuar" → Endereço, etapa Dados marcada como concluída no indicador) em `apps/mobile/src/features/first-access/__tests__/registration-screen.test.js`
- [X] T008 [P] [US1] Teste de tela do cenário 3 ("Editar" de cada bloco da Revisão volta à etapa com os dados mantidos) e do caso de borda "voltar a uma etapa anterior mantém os dados" em `apps/mobile/src/features/first-access/__tests__/registration-screen.test.js`
- [X] T009 [P] [US1] Teste de tela do cenário 4 ("Criar conta" com sucesso → USR 17.20 com "Ir para o início"; antes da resposta, a home não é aberta) e do caso de borda "o app fecha antes da conclusão e volta ao formulário" (o `accessStage` continua de cadastro pendente) em `apps/mobile/src/features/first-access/__tests__/registration-screen.test.js`
- [ ] T010 [US1] Teste do cenário 5 (barra de ação fixa no rodapé): automatizar que os botões de ação ficam fora do conteúdo rolável em `apps/mobile/src/features/first-access/__tests__/registration-screen.test.js`; verificação manual num aparelho Android e num iOS, rolando cada etapa, com o resultado na descrição do PR

### Implementação da história de usuário 1

- [X] T011 [US1] Ajustar cabeçalho, indicador de etapas ("Etapa X de 4" e "cerca de 3 min") e textos de cada etapa aos frames em `apps/mobile/src/app/first-access/registration.jsx` e `apps/mobile/src/components/ui/Stepper/` (sem mudar o componente para as outras telas que o usam; feito no componente novo `apps/mobile/src/features/first-access/components/RegistrationProgress/`)
- [X] T012 [US1] Pôr os campos da etapa Dados na ordem do USR 17.01 (nome e sobrenome lado a lado, CPF, telefone) em `apps/mobile/src/features/first-access/components/RegistrationDataStep/index.jsx`
- [X] T013 [US1] Mover as ações de cada etapa para a barra fixa do rodapé do frame (FR-013), com o par de botões de cada etapa, em `apps/mobile/src/features/first-access/components/FirstAccessLayout/index.jsx` e `apps/mobile/src/app/first-access/registration.jsx`
- [X] T014 [US1] Ligar o botão "Cancelar" da etapa Dados (USR 17.01 a 17.06 e 17.22) ao encerramento da sessão e à volta ao login, sem guardar o que foi preenchido, como o "Voltar" atual (`leaveToLogin`) (FR-017, DEC-084 q2), e trocar o comentário `PENDENTE` de `apps/mobile/src/app/first-access/registration.jsx` pela referência à DEC-084 q2
- [X] T079 [P] [US1] Teste de tela do cenário 6 ("Cancelar" na etapa Dados encerra a sessão e abre o login; num novo acesso, o formulário volta vazio, sem rascunho — FR-017, DEC-084 q2 e DEC-074 q4) em `apps/mobile/src/features/first-access/__tests__/registration-screen.test.js`
- [X] T015 [US1] Ajustar a tela de conclusão ao USR 17.20 em `apps/mobile/src/features/first-access/components/RegistrationDone/index.jsx`
- [X] T016 [US1] Conferência com o Figma: comparar Dados, Endereço, Perfil, Revisão e Conclusão com USR 17.01, 17.08, 17.12, 17.17 e 17.20 pelo MCP do Figma e registrar o resultado, tela por tela, na descrição do PR; divergência com regra ou contrato vai como pedido à UX/UI

**Ponto de verificação**: a história 1 funciona sozinha no mock

---

## Fase 4: História de usuário 2 - Validação dos dados pessoais (Prioridade: P1)

**Objetivo**: mensagem do frame junto a cada campo recusado, CPF em uso e limite de tentativas

**Teste independente**: na etapa Dados, enviar campos vazios, telefone sem DDD, CPF inválido, CPF já usado e a 6ª recusa, conferindo com USR 17.03 a 17.06 e 17.22

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

- [X] T017 [P] [US2] Teste de tela dos cenários 1 a 3 (nome vazio com "Informe seu nome." e sobrenome vazio com "Informe seu sobrenome.", como no USR 17.04; telefone fora da regra com "Informe um telefone com DDD."; CPF com dígito inválido e com todos os números iguais com "Informe um CPF válido."; a etapa não avança) em `apps/mobile/src/features/first-access/__tests__/registration-screen.test.js`
- [X] T018 [P] [US2] Teste de tela do cenário 4 (409 `USER_CPF_ALREADY_IN_USE` → etapa Dados com "Este CPF já tem uma conta na rede." e sem "Já tenho conta — Entrar", `DEC-074` q1) em `apps/mobile/src/features/first-access/__tests__/registration-screen.test.js`
- [X] T019 [P] [US2] Teste do modelo e da tela do cenário 5 (400 com `details.fields` em Dados e Endereço → todos os campos marcados, etapa Dados aberta e aviso "A conta não foi criada" no topo; sem `fields`, só `field`) em `apps/mobile/src/features/first-access/__tests__/first-access-models.test.js` e `registration-screen.test.js`
- [X] T020 [P] [US2] ⏳ ADR-057 — Teste de tela do cenário 6 (429 `USER_CPF_ATTEMPTS_EXCEEDED` → etapa Dados com o aviso do USR 17.22; outro 429 sem esse código → falha genérica do USR 17.19) em `apps/mobile/src/features/first-access/__tests__/registration-screen.test.js`
- [X] T021 [P] [US2] Teste de contrato de `completeMyRegistration` com vários campos inválidos: 400 com `details.field` (primeiro) e `details.fields` (todos, sem repetição, na ordem do corpo), sem ecoar valores, em `services/users-api/tests/contract/test_self_registration_contract.py`, junto da fixture do autocadastro
- [X] T022 [P] [US2] ⏳ ADR-057 — Testes unitários da janela do limite ([data-model.md](data-model.md), `users.cpf_refusals_count` e `users.cpf_refusals_window_started_at`): 5ª recusa ainda é 409, 6ª chamada é bloqueada, `Retry-After` arredondado para cima, janela vencida abre outra, em `services/users-api/tests/unit/test_CpfRefusalWindow.py`
- [X] T023 [P] [US2] ⏳ ADR-057 — Testes unitários do caso de uso: ordem corpo → situação → limite → CPF → foto; bloqueado não consulta o CPF nem chama `linkFile`; falha do contador vira `SERVICE_UNAVAILABLE`; auditoria `UserRegistrationCpfRefused` e `UserRegistrationAttemptsExceeded` sem CPF nos metadados, em `services/users-api/tests/unit/test_SelfRegistrationAttemptsLimit.py`
- [X] T024 [P] [US2] ⏳ ADR-057 — Teste de contrato: 6ª chamada responde 429 `USER_CPF_ATTEMPTS_EXCEEDED` com `Retry-After` inteiro positivo, mesmo com CPF livre; 409 e 429 conferidos contra o `usuarios.openapi.yaml`, em `services/users-api/tests/contract/test_registration_attempts_limit_contract.py`
- [X] T025 [P] [US2] ⏳ ADR-057 — Teste de integração no Postgres: a recusa é gravada mesmo com o autocadastro recusado (transação própria), a corrida de `IntegrityError` conta, e a janela é lida com o `FOR UPDATE` do usuário, em `services/users-api/tests/integration/test_PostgresCpfRefusals.py`

### Implementação da história de usuário 2

- [X] T026 [US2] Devolver todos os campos recusados em `_validate_registration` (`details.fields`, sem repetição, na ordem do corpo; `details.field` = primeiro; `details.reason` dele) em `services/users-api/src/users_api/api/self_registration.py` e em `InvalidFieldError`/tratador de `services/users-api/src/users_api/application/errors.py` e `api/` (sem mudar as outras operações), mantendo verdes os testes do `details.reason` da SPEC-021 em `services/users-api/tests/unit/test_ValidationErrorReason.py`
- [X] T027 [US2] ⏳ ADR-057 — Migração Alembic aditiva com as colunas `users.cpf_refusals_count` ([data-model.md](data-model.md), `users.cpf_refusals_count`) e `users.cpf_refusals_window_started_at` ([data-model.md](data-model.md), `users.cpf_refusals_window_started_at`), com `downgrade`, em `services/users-api/alembic/versions/20261210_spec017a_cpf_refusals.py`, e as colunas no modelo SQLAlchemy de `services/users-api/src/users_api/infrastructure/database/models/`
- [X] T028 [P] [US2] ⏳ ADR-057 — Regra pura da janela (`is_blocked`, `register_refusal`, `retry_after_seconds`) em `services/users-api/src/users_api/domain/cpf_refusal_window.py`, citando o ADR-057
- [X] T029 [US2] ⏳ ADR-057 — `CpfAttemptsExceededError(retry_after_seconds)` em `services/users-api/src/users_api/application/errors.py`; ações `USER_REGISTRATION_CPF_REFUSED` e `USER_REGISTRATION_ATTEMPTS_EXCEEDED` em `services/users-api/src/users_api/domain/audit.py`
- [X] T030 [US2] ⏳ ADR-057 — No repositório, conferir o limite antes da consulta do CPF e gravar a recusa numa transação que confirma antes de lançar `CpfAlreadyInUseError` (inclusive na corrida de `IntegrityError`), em `services/users-api/src/users_api/infrastructure/postgres_self_profile_repository.py` e no port de `services/users-api/src/users_api/application/ports/self_registration.py`
- [X] T031 [US2] ⏳ ADR-057 — Auditar cada recusa (CPF em uso e limite) sem CPF em `services/users-api/src/users_api/application/self_registration_service.py`
- [X] T032 [US2] ⏳ ADR-057 — Tratador HTTP 429 com `USER_CPF_ATTEMPTS_EXCEEDED` e `Retry-After` em `register_self_registration_error_handlers` de `services/users-api/src/users_api/api/self_registration.py`
- [X] T033 [US2] Em `getRegistrationErrorFeedback` de `apps/mobile/src/features/first-access/registration-form-model.js`: aceitar `details.fields` (lista de campos e etapa do primeiro; sinal de "mais de uma etapa"), tirar `showSignInLink` e acrescentar o retorno de limite para `USER_CPF_ATTEMPTS_EXCEEDED` (⏳ ADR-057 só para este último)
- [X] T034 [US2] Retirar o link "Já tenho conta — Entrar" e a prop `onSignIn` (`DEC-074` q1) de `apps/mobile/src/features/first-access/components/RegistrationDataStep/index.jsx` e de `apps/mobile/src/app/first-access/registration.jsx`
- [X] T035 [US2] Mostrar todos os campos recusados e o aviso "A conta não foi criada" no topo (USR 17.06) e, com `USER_CPF_ATTEMPTS_EXCEEDED`, o aviso do USR 17.22 na etapa Dados (componente `InlineAlert`), em `apps/mobile/src/app/first-access/registration.jsx` (⏳ ADR-057 só para o aviso do limite)
- [X] T036 [US2] Conferência com o Figma: comparar a etapa Dados com USR 17.03, 17.04, 17.05, 17.06 e 17.22 pelo MCP do Figma e registrar o resultado na descrição do PR

**Ponto de verificação**: a história 2 funciona sozinha; sem o merge do #205, só T020, T022 a T025, T027 a T032 e os trechos marcados de T033 e T035 ficam esperando

---

## Fase 5: História de usuário 3 - Endereço pelo CEP (Prioridade: P1)

**Objetivo**: estados do CEP do USR 17.07 a 17.11, com preenchimento manual

**Teste independente**: na etapa Endereço, CEP existente, inexistente, inválido e consulta indisponível

### Testes da história de usuário 3 (ao menos um por cenário de aceite) ⚠️

- [X] T037 [P] [US3] Teste de tela do cenário 1 (consulta em andamento: "Buscando o endereço…", campos esmaecidos e "Continuar" desabilitado) em `apps/mobile/src/features/first-access/__tests__/registration-address.test.js`
- [X] T038 [P] [US3] Teste de tela do cenário 2 (CEP encontrado: Estado, Cidade, Logradouro e Bairro, separados, preenchidos e bloqueados; Número e Complemento editáveis) e do caso de borda "CEP alterado refaz a consulta e substitui o preenchido" em `apps/mobile/src/features/first-access/__tests__/registration-address.test.js`
- [X] T039 [P] [US3] Teste de tela do cenário 3 (`ADDRESS_NOT_FOUND` → texto do USR 17.09; falha de rede, 5xx ou tempo esgotado do Serviço de Usuários → texto do USR 17.10, D7 do plano; nos dois, campos editáveis e "Continuar" habilitado) em `apps/mobile/src/features/first-access/__tests__/registration-address.test.js`
- [X] T040 [P] [US3] Teste de tela do cenário 4 (CEP com formato inválido → "Confira o CEP: são 8 números.", sem chamar `lookupAddressByPostalCode`, "Continuar" desabilitado) em `apps/mobile/src/features/first-access/__tests__/registration-address.test.js`

### Implementação da história de usuário 3

- [X] T041 [US3] Separar o estado "não encontrado" (`ADDRESS_NOT_FOUND`, inclusive o ViaCEP sem resposta) do "indisponível" (Serviço de Usuários sem resposta: rede, 5xx, tempo esgotado), conforme a D7 do plano, em `LOOKUP_STATE` e em `lookUpPostalCode` de `apps/mobile/src/features/first-access/components/RegistrationAddressStep/index.jsx` e `apps/mobile/src/app/first-access/registration.jsx`
- [X] T042 [US3] Mostrar "Confira o CEP: são 8 números." enquanto o CEP digitado tem formato inválido e desabilitar "Continuar" (USR 17.11), sem consulta, em `apps/mobile/src/features/first-access/components/RegistrationAddressStep/index.jsx`
- [X] T080 [US3] Separar o campo "Cidade / UF" em Estado e Cidade, na ordem do USR 17.08 (Estado, Cidade, Logradouro, Número, Complemento, Bairro), enviando `address.state` e `address.city` do contrato sem a separação no app, e tirar a mensagem `CITY_STATE` de `apps/mobile/src/features/first-access/registration-form-model.js`, em `apps/mobile/src/features/first-access/components/RegistrationAddressStep/index.jsx` e na Revisão (`RegistrationReview`)
- [X] T043 [US3] Conferência com o Figma: comparar a etapa Endereço com USR 17.07 a 17.11 pelo MCP do Figma e registrar o resultado na descrição do PR

**Ponto de verificação**: a história 3 funciona sozinha

---

## Fase 6: História de usuário 5 - Revisão, envio e falha (Prioridade: P1)

**Objetivo**: revisão, "Criando conta…", falha com dados mantidos e conclusão só depois do sucesso

**Teste independente**: na Revisão, criar a conta com sucesso, com o servidor indisponível e sem conexão

### Testes da história de usuário 5 (ao menos um por cenário de aceite) ⚠️

- [X] T044 [P] [US5] Teste de tela do cenário 1 (blocos Dados pessoais, Endereço e Foto de perfil, cada um com "Editar", e o e-mail do convite) em `apps/mobile/src/features/first-access/__tests__/registration-review.test.js`
- [X] T045 [P] [US5] Teste de tela do cenário 2 (durante o envio: "Criando conta…", botão bloqueado, "Voltar" e "Editar" esmaecidos; segundo toque não envia de novo) em `apps/mobile/src/features/first-access/__tests__/registration-review.test.js`
- [X] T046 [P] [US5] Teste de tela do cenário 3 (503, falha de rede e 429 sem o código do limite → alerta "Não foi possível criar sua conta", dados mantidos, "Tentar novamente", conta não mostrada como criada) e do caso de borda "nova tentativa não duplica" (a repetição depois de um sucesso perdido recebe `USER_INVALID_STATE` e segue para o início) em `apps/mobile/src/features/first-access/__tests__/registration-review.test.js`
- [X] T047 [P] [US5] Teste de tela do cenário 4 (a conclusão só aparece com a resposta de sucesso) em `apps/mobile/src/features/first-access/__tests__/registration-review.test.js`
- [X] T048 [P] [US5] Teste de contrato: `completeMyRegistration` com o Serviço de Arquivos indisponível responde 503 `SERVICE_UNAVAILABLE`, conforme o contrato; e o 409 `USER_CPF_ALREADY_IN_USE` não traz `details` nem dado do dono do CPF (FR-003, ADR-057, item 1), em `services/users-api/tests/contract/test_self_registration_contract.py`

### Implementação da história de usuário 5

- [X] T049 [US5] Ajustar a Revisão aos frames USR 17.17 a 17.19 (blocos, "Editar", esmaecimento durante o envio, alerta de falha) em `apps/mobile/src/features/first-access/components/RegistrationReview/index.jsx` e `apps/mobile/src/app/first-access/registration.jsx`
- [X] T050 [US5] Conferência com o Figma: comparar a Revisão com USR 17.17 a 17.20 pelo MCP do Figma e registrar o resultado na descrição do PR

**Ponto de verificação**: as histórias P1 funcionam juntas; o MVP está pronto

---

## Fase 7: História de usuário 4 - Foto de perfil opcional (Prioridade: P2)

**Objetivo**: escolher, trocar, remover e pular a foto, com os estados do USR 17.12 a 17.16

**Teste independente**: na etapa Perfil, foto válida, acima de 10 MB e reprovada na verificação

### Testes da história de usuário 4 (ao menos um por cenário de aceite) ⚠️

- [X] T051 [P] [US4] Teste de tela do cenário 1 (sem foto: "Escolher foto", "Continuar" e "Pular por agora", e a lista "JPEG, PNG, WebP ou HEIC, até 10 MB." do FR-011) em `apps/mobile/src/features/first-access/__tests__/registration-photo.test.js`
- [X] T052 [P] [US4] Teste de tela do cenário 2 (miniatura com "Trocar foto", "Remover foto" e "Continuar") em `apps/mobile/src/features/first-access/__tests__/registration-photo.test.js`
- [X] T053 [P] [US4] Teste de tela do cenário 3 (foto acima de 10 MB → "O arquivo tem mais de 10 MB. Escolha outra foto.", "Continuar" desabilitado, "Pular por agora" disponível) em `apps/mobile/src/features/first-access/__tests__/registration-photo.test.js`
- [X] T054 [P] [US4] Teste de tela do cenário 4 (depois do envio: "Foto em verificação. Você já pode continuar." e "Continuar" habilitado) em `apps/mobile/src/features/first-access/__tests__/registration-photo.test.js`
- [X] T055 [P] [US4] Teste de tela do cenário 5 (envio recusado com `details.field: photoFileId` → etapa Perfil com "Escolher outra foto" e "Continuar sem foto"; "Continuar sem foto" e "Criar conta" concluem sem `photoFileId`) em `apps/mobile/src/features/first-access/__tests__/registration-photo.test.js`
- [X] T056 [P] [US4] Teste de contrato: `completeMyRegistration` com `photoFileId` removido no Arquivos responde 400 `VALIDATION_ERROR` com `details.field` `photoFileId` e nada é gravado, em `services/users-api/tests/contract/test_self_registration_contract.py`

### Implementação da história de usuário 4

- [X] T057 [US4] Mapear `photoFileId` para a etapa Perfil e o estado `PHOTO_STATE.REJECTED` em `FIELD_STEPS`/`getRegistrationErrorFeedback` de `apps/mobile/src/features/first-access/registration-form-model.js` e em `submit` de `apps/mobile/src/app/first-access/registration.jsx` (D2 do plano)
- [X] T058 [US4] Ajustar textos, ações ("Remover foto") e a lista de formatos do FR-011 aos frames USR 17.12 a 17.16, e recusar na escolha só o que o ADR-015 não aceita (tipo e 10 MB, pelas regras de `apps/mobile/src/services/files/file-rules.js`), sem regra além da resposta rápida, em `apps/mobile/src/features/first-access/components/RegistrationPhotoStep/index.jsx`
- [X] T059 [US4] Conferência com o Figma: comparar a etapa Perfil com USR 17.12 a 17.16 pelo MCP do Figma e registrar o resultado na descrição do PR

**Ponto de verificação**: a história 4 funciona sozinha

---

## Fase 8: História de usuário 6 - Aviso de foto recusada depois da conclusão (Prioridade: P3)

**Objetivo**: pop-up do USR 17.21, uma vez por foto recusada, ao abrir o app ou voltar a ele

**Teste independente**: com o mock devolvendo `photoStatus: rejected`, abrir o app, tocar em "Agora não" e abrir de novo

### Testes da história de usuário 6 (ao menos um por cenário de aceite) ⚠️

- [X] T060 [P] [US6] Testes unitários do cliente de situação da foto: 200 → `approved`, 409 → `verifying`, 404 → `rejected`, 5xx/rede/circuito aberto/400 → sem situação, com timeout, retentativa e circuit breaker ([data-model.md](data-model.md), seção 2) em `services/users-api/tests/unit/test_FilesApiProfilePhotoStatus.py`
- [X] T061 [P] [US6] Teste de contrato: `getMyProfile` com foto traz `photoStatus` válido pelo `ProfilePhotoStatus`; sem foto ou com Arquivos indisponível, o campo é omitido e a resposta é 200, em `services/users-api/tests/contract/test_my_profile_photo_status_contract.py` (feito em `services/users-api/tests/contract/test_self_registration_contract.py`)
- [X] T062 [P] [US6] Teste de contrato e unitário de `updateMyProfile` com `photoFileId` novo: chama `linkFile` antes de confirmar; arquivo removido → 400 em `photoFileId`; Arquivos indisponível → 503, sem alterar nada, em `services/users-api/tests/contract/test_update_my_profile_contract.py`
- [X] T063 [P] [US6] Teste do cenário 1 (pop-up "Sua foto foi recusada" com "Enviar nova foto", que abre a escolha de foto, e "Agora não", que fecha) em `apps/mobile/src/features/first-access/__tests__/rejected-photo-notice.test.js`
- [X] T064 [P] [US6] Teste do cenário 2 (abrir o app e voltar ao primeiro plano com `photoStatus: rejected` mostra o pop-up uma vez por `photoFileId`; depois de "Agora não", não volta para a mesma foto; outro `photoFileId` recusado mostra de novo; a marca é apagada na saída da conta) em `apps/mobile/src/features/first-access/__tests__/rejected-photo-notice.test.js`

### Implementação da história de usuário 6

- [X] T065 [P] [US6] Cliente `issueFileReadUrl` com o token de serviço do `users-api` em `Authorization` e o do usuário em `X-Forwarded-Authorization` (ADR-031, como `services/chat-api/src/chat_api/infrastructure/clients/files_api_read_url.py`, reaproveitando `services/users-api/src/users_api/infrastructure/clients/service_token.py`), timeout, retentativa e circuit breaker, que devolve a situação da foto ([data-model.md](data-model.md), `User.photoStatus`), em `services/users-api/src/users_api/infrastructure/clients/files_api_profile_photo_status.py`, e o port em `services/users-api/src/users_api/application/ports/self_registration.py`
- [X] T081 [P] [US6] Acrescentar `usuarios` aos consumidores de `issueFileReadUrl` em `INTERNAL_OPERATION_CONSUMERS` de `services/files-api/src/files_api/api/internal_auth.py` e em `test_ListaDeConsumidoresEAMesmaDoContratoDeArquivos` de `services/files-api/tests/contract/test_internal_operations_environment.py`, conforme o `x-sura-consumidor` do contrato de Arquivos; sem isso, fora de `local` e `test`, o `users-api` recebe 403 e o `photoStatus` é omitido
- [X] T066 [US6] Calcular `photoStatus` ([data-model.md](data-model.md), `User.photoStatus`, valores de `ProfilePhotoStatus`) nas respostas do próprio perfil (`getMyProfile`, `completeMyRegistration` e `updateMyProfile`) em `services/users-api/src/users_api/application/self_registration_service.py` e incluí-lo em `_present_self` de `services/users-api/src/users_api/api/self_registration.py`
- [X] T067 [US6] `updateMyProfile` vincula o `photoFileId` novo por `linkFile` antes de confirmar (D5 do plano) em `services/users-api/src/users_api/application/self_registration_service.py` e `services/users-api/src/users_api/api/self_registration.py`
- [X] T068 [P] [US6] Regra "uma vez por foto" e a marca de aviso visto por usuário e `photoFileId` ([data-model.md](data-model.md), seção 3, "Marca de aviso visto"), com `expo-file-system` e, no web, `localStorage`, em `apps/mobile/src/features/first-access/rejected-photo-notice.js`
- [X] T069 [P] [US6] Pop-up do USR 17.21 com `AppModal` em `apps/mobile/src/features/first-access/components/RejectedPhotoNotice/index.jsx`
- [X] T070 [US6] Verificar `photoStatus` depois do `getMyProfile` da abertura e quando o app volta ao primeiro plano (`AppState` → `active`), só com o acesso liberado, e apagar a marca na saída da conta, em `apps/mobile/src/providers/AuthProvider.jsx` e `apps/mobile/src/services/auth/access-stage.js`
- [X] T071 [US6] "Enviar nova foto": abrir a escolha de foto com as regras do FR-011, enviar por `uploadProfilePhoto` e gravar por `updateMyProfile` em `apps/mobile/src/features/first-access/components/RejectedPhotoNotice/index.jsx` e `apps/mobile/src/services/users/users-service.{api,mock}.js`
- [X] T072 [US6] Estados depois de "Enviar nova foto" (FR-016, DEC-084 q1): "Enviando foto…" durante o envio (USR 17.23), pop-up fechado no sucesso e, na falha, o alerta "Não foi possível enviar a foto" com "Tentar novamente" (USR 17.24), em `apps/mobile/src/features/first-access/components/RejectedPhotoNotice/index.jsx`, com o teste em `apps/mobile/src/features/first-access/__tests__/rejected-photo-notice.test.js`
- [X] T073 [US6] Conferência com o Figma: comparar o pop-up e os estados de T072 com os USR 17.21, 17.23 e 17.24 pelo MCP do Figma e registrar o resultado na descrição do PR

**Ponto de verificação**: todas as histórias funcionam

---

## Fase 9: Acabamento e assuntos transversais

- [X] T074 [P] Teste do FR-009 e do SC-005: nenhuma mensagem de erro do autocadastro mostra código técnico nem nome de permissão (varrer os textos de `MESSAGES` e os retornos de `getRegistrationErrorFeedback`) em `apps/mobile/src/features/first-access/__tests__/first-access-models.test.js`
- [ ] T075 [P] Verificação manual do SC-002 (autocadastro com dados válidos e sem foto em até 3 minutos, cronometrado num aparelho) e do SC-001 (24 frames USR 17.01 a 17.24 com tela correspondente); resultado na descrição do PR
- [X] T076 [P] Atualizar `apps/mobile/docs/api-contract.md`, `apps/mobile/docs/product-status.md` e `apps/mobile/docs/mocks.md` com o que mudou (sem copiar regra do acervo)
- [X] T077 Voltar `x-sura-status` de `getMyProfile`, `updateMyProfile` e `completeMyRegistration` a `IMPLEMENTADO` em `docs/04-contratos/openapi/usuarios.openapi.yaml` quando o código desta branch cumprir o contrato (sem mexer no cabeçalho do arquivo, C11) e rodar `npx --yes @redocly/cli@latest lint` nele
- [ ] T078 Rodar as verificações do [quickstart.md](quickstart.md) (`ruff`, `pytest` do `users-api`, `npm test`, `npm run lint` e `npx tsc --noEmit` em `apps/mobile`) e os cenários manuais 1 a 8; resultado na descrição do PR

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências
- **Base (Fase 2)**: depende da Preparação; bloqueia as histórias
- **Histórias (Fases 3 a 8)**: dependem da Base; as P1 (US1, US2, US3 e US5) antes da P2 (US4) e da P3 (US6), se for uma pessoa só
- **Acabamento (Fase 9)**: depois das histórias

### Dependências entre histórias de usuário

- **US1**: só da Base. T013 (barra fixa) mexe nos mesmos arquivos de US2, US3 e US5: fazer antes delas.
- **US2**: da Base; a parte de servidor do limite espera o merge do PR #205 (⏳ ADR-057).
- **US3**: da Base; independe das outras.
- **US5**: da Base; usa a barra fixa de T013.
- **US4**: da Base; T057 usa o tratamento de erro de T033.
- **US6**: da Base; o servidor (T060 a T062, T065 a T067 e T081) independe do app.

### Dentro de cada história

- Testes escritos antes e falhando; domínio antes do caso de uso; caso de uso antes da rota; modelo do formulário antes da tela.

### Oportunidades de paralelismo

- Servidor (T021 a T032, T048, T056, T060 a T067 e T081) e app podem seguir em paralelo por pessoas diferentes.
- Os testes marcados [P] de cada história rodam em paralelo.

---

## Exemplo de paralelismo: história de usuário 2

```bash
Tarefa: "T021 Teste de contrato de details.fields em services/users-api/tests/contract/test_registration_validation_fields_contract.py"
Tarefa: "T022 Testes unitários da janela em services/users-api/tests/unit/test_CpfRefusalWindow.py"
Tarefa: "T017 Teste de tela dos cenários 1 a 3 em apps/mobile/src/features/first-access/__tests__/registration-screen.test.js"
```

---

## Estratégia de implementação

### MVP primeiro

1. Fases 1 e 2.
2. US1, US2 (sem o limite, se o #205 ainda não tiver merge), US3 e US5.
3. **Parar e validar** no mock e no ambiente local.

### Entrega incremental

1. Limite de tentativas (US2, ⏳ ADR-057) assim que o #205 tiver merge.
2. US4 (foto) e US6 (aviso), com T072.
3. O PR desta spec só passa a pronto para revisão com o #205 mesclado e as tarefas ⏳ resolvidas ou registradas como pendência aceita pela PO.

## Observações

- Commit a cada tarefa ou grupo lógico, pelo gancho `sura-commit`.
- O spec.md não é editado por esta lista; os ajustes de texto vão à PO.
