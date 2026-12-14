---

description: "Lista de tarefas da SPEC-031 — Edição e exclusão de mensagens"
---

# Tarefas: Edição e exclusão de mensagens

**Entrada**: documentos de desenho em `specs/031-edicao-e-exclusao-de-mensagens/`

**Tarefa no Suricato**: SPEC-031. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md), o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), o [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml) e o ADR-059 — Retenção e exclusão das mensagens do Chat (PR #206; depois do merge, em [`docs/02-arquitetura/adrs/ADR-059-retencao-e-exclusao-de-mensagens-do-chat.md`](../../docs/02-arquitetura/adrs/ADR-059-retencao-e-exclusao-de-mensagens-do-chat.md)).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada entre parênteses (por exemplo, "cenário 2.3"), e os casos de borda desta spec também. O SC-003 tem verificação manual medida (T078), com o resultado na descrição do PR.

**Organização**: as tarefas são agrupadas por história de usuário. As histórias 1 e 2 são P1; a 3 é P2 e depende da exclusão da história 2.

**Marcas de espera**:

- **Espera o #206**: a tarefa aplica o ADR-059 (versões anteriores, exclusão lógica ou auditoria do fato). Pode ser escrita antes, mas o PR só recebe merge depois do merge do #206 (AGENTS.md, "Como agir", item 2).
- **Espera o merge do #210**: a tarefa aplica o ADR-063 (permissão `chat.messages.moderate` e quem modera). Pode ser escrita antes, mas o PR só recebe merge depois do merge do #210.
- **Ver a D-031-1**: o código de resposta à mensagem já excluída depende da resposta do Tech Lead à divergência com o ADR-019 ([plano, Pendências](plan.md#pendências-de-tela-e-escopo)). Até lá, vale o contrato desta branch.

A DEC-090 q1 e a DEC-100 q1 e q2 foram decididas em 2026-12-11 e estão no `spec.md` (FR-008, FR-009, cenários 1.6 a 1.8 e o caso de borda do tipo desconhecido); as tarefas que as esperavam (T044, T045, T046 e T075) seguem sem espera.

Nos arquivos que a SPEC-032 e a SPEC-034 também mudam, siga a tabela [Arquivos divididos com a SPEC-032 e a SPEC-034](plan.md#arquivos-divididos-com-a-spec-032-e-a-spec-034) do plano: código em arquivo novo e, no arquivo dividido, só o acréscimo que o liga.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US3)

## Convenções de caminho

- **Chat**: código em `services/chat-api/src/chat_api/`; testes em `services/chat-api/tests/{unit,contract,integration}/`. A estrutura é a da SPEC-022 e da SPEC-024.
- **Aplicativo**: `apps/mobile/src/`.
- Rode tudo a partir da raiz do repositório.

## Dependências externas a esta lista

- **SPEC-024** (PR #161): `messages`, `seq`, `sendMessage`, `listConversationMessages`, o aviso `chat_realtime`, a distribuição e o aplicativo da conversa. Empilhada nesta branch (ADR-039, item 3); o PR fica em rascunho até o merge dela.
- **ADR-059** (PR #206): ver as marcas de espera.
- **ADR-063** (PR #210): ver as marcas de espera.
- **SPEC-023** (PR #160): a ordem das migrações (`chat003`); quem fizer o segundo merge refaz o `down_revision` (plano, T3).
- **Frames do Chat no Figma** (UX/UI): CHAT 31.01 a 31.11, ligados na tabela de telas da spec.

---

## Fase 1: Preparação (infraestrutura compartilhada)

**Objetivo**: a branch tem a base atualizada, o contrato alterado e a configuração do prazo.

- [ ] T001 Trazer de novo `origin/feat/SPEC-024-mensagens-em-tempo-real` e `origin/dev` para esta branch, com `git merge`, e conferir que os testes do `chat-api` e do aplicativo passam (`python -m pytest services/chat-api` e `npm --prefix apps/mobile run test`) antes de começar
- [x] T002 Aplicar ao Contrato OpenAPI de Chat, ao Contrato WebSocket do Chat e ao README dos contratos tudo o que [contracts/README.md](contracts/README.md) descreve, com `x-sura-status: APROVADO_NAO_IMPLEMENTADO` nas operações e no evento novos, e validar com `npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml` e `npx --yes @asyncapi/cli@latest validate docs/04-contratos/websocket/chat.asyncapi.yaml` (feito no planejamento, em 2026-12-10), em docs/04-contratos/openapi/chat.openapi.yaml, docs/04-contratos/websocket/chat.asyncapi.yaml e docs/04-contratos/openapi/README.md
- [ ] T003 [P] Acrescentar a `ChatSettings` a variável `CHAT_MESSAGE_EDIT_WINDOW_SECONDS` (padrão 900, mínimo 1) ([pesquisa, R3](research.md#r3-prazo-de-15-minutos-pelo-relógio-do-servidor)), em services/chat-api/src/chat_api/settings.py
- [ ] T004 [P] Documentar a variável nova em .env.example e infra/compose/.env.example

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: `kind`, o formato da mensagem com o aviso, a prévia, o evento `message.updated` e os clientes do aplicativo prontos para as três histórias.

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

### Banco e domínio

- [ ] T005 Criar a migração `20261210_chat031` (`down_revision = "20261202_chat002"`, [pesquisa, R11](research.md#r11-migração)) com `messages.kind` e a mudança de `messages.body` e das restrições dele, conforme data-model.md (`messages.kind`, `messages.body`), em services/chat-api/alembic/versions/20261210_chat031_edicao_e_exclusao.py
- [ ] T006 Acrescentar `messages.kind` e `messages.body` nulo ao modelo SQLAlchemy (data-model.md: `messages.kind`, `messages.body`) em services/chat-api/src/chat_api/infrastructure/database/models.py
- [ ] T007 [P] Acrescentar ao domínio da mensagem `MessageKind` (só `text`), os campos `kind`, `edited_at`, `deleted_at`, `deleted_by_user_id` e `deletion_reason` em `Message` (data-model.md: `messages.kind`, `messages.edited_at`, `messages.deleted_at`, `messages.deleted_by_user_id`, `messages.deletion_reason`), a situação derivada (normal, editada, apagada, removida) e a validação da entrada do envio: `kind` ausente vale `text`, `kind` fora da lista é recusado e `body` é obrigatório em `text`, em services/chat-api/src/chat_api/domain/message.py
- [ ] T008 [P] Testes unitários de T007 (kind padrão, kind desconhecido recusado, `text` sem `body`, situação derivada de cada combinação de colunas) em services/chat-api/tests/unit/test_message.py

### Envio, montagem e prévia

- [ ] T009 Aceitar `kind` em `sendMessage`: `SendMessageInput` com `kind` opcional e `body` fora da lista de obrigatórios do esquema, 400 `VALIDATION_ERROR` com o campo `body` quando `text` vem sem texto, e a comparação de `kind` na repetição do `clientMessageId` (409 `MESSAGE_CLIENT_ID_CONFLICT`), gravando `messages.kind` (data-model.md), em services/chat-api/src/chat_api/api/schemas/messages.py, services/chat-api/src/chat_api/application/message_service.py e services/chat-api/src/chat_api/infrastructure/postgres_message_repository.py
- [ ] T010 Trocar `present_message` pela montagem por lista fechada de campos ([pesquisa, R1](research.md#r1-o-formato-da-mensagem-kind-body-opcional-e-o-aviso-de-excluída)): `kind` sempre; `body` e `editedAt` só na mensagem não excluída; na excluída, só `id`, `conversationId`, `seq`, `author`, `kind`, `createdAt`, `deletion` e, ao autor, `clientMessageId`; `editableUntil` só ao autor e só na não excluída, calculado com `CHAT_MESSAGE_EDIT_WINDOW_SECONDS`. Usar a mesma montagem em `sendMessage`, `listConversationMessages` e `message.created`, em services/chat-api/src/chat_api/api/schemas/message_presenter.py (novo) e, só a ligação em `present_message`, em services/chat-api/src/chat_api/api/schemas/messages.py
- [ ] T011 [P] Teste unitário da montagem: a mensagem excluída com `body`, `edited_at` e um campo de conteúdo extra de teste no objeto de domínio sai só com os campos da lista fechada; `editableUntil` e `clientMessageId` só para o autor (cenário 2.3, pela regra; o anexo real é testado na SPEC-029), em services/chat-api/tests/unit/test_message_presenter.py
- [ ] T012 Montar `MessagePreview` com `kind` e, na última mensagem excluída, `deletion` sem `body`; na editada, o texto atual. A leitura das colunas de exclusão no banco entra em T054; até lá, a montagem é testada com o objeto de domínio, em services/chat-api/src/chat_api/application/conversation_queries.py e services/chat-api/src/chat_api/api/schemas/conversations.py
- [ ] T013 Atualizar os testes e as fixtures da SPEC-024 que montam `Message` e `MessagePreview` sem `kind` e com `body` obrigatório, sem afrouxar nenhuma conferência, em services/chat-api/tests/contract/test_messages_contract.py, services/chat-api/tests/contract/test_realtime_events_contract.py, services/chat-api/tests/contract/test_conversation_unread_contract.py e services/chat-api/tests/support/chat_app.py

### Erros e evento `message.updated`

- [ ] T014 [P] Acrescentar os erros `MessageNotFoundError` (404 `MESSAGE_NOT_FOUND`) e `MessageWindowExpiredError` (409 `MESSAGE_WINDOW_EXPIRED`) e o mapeamento HTTP deles ([pesquisa, R10](research.md#r10-códigos-de-erro)), em services/chat-api/src/chat_api/application/errors.py e services/chat-api/src/chat_api/api/errors.py
- [ ] T015 [P] Acrescentar `notify_message_updated(conversation_id, message_id, correlation_id)` à porta `RealtimeNotifier` e ao adaptador, com o tipo de aviso `messageUpdated` (data-model.md, "Aviso entre instâncias"), em services/chat-api/src/chat_api/application/ports/realtime.py e services/chat-api/src/chat_api/infrastructure/realtime/postgres_notifier.py
- [ ] T016 Tratar o aviso `messageUpdated` na distribuição: ler a mensagem, escolher os participantes vigentes conectados com `joined_at <= created_at` da mensagem ([pesquisa, R6](research.md#r6-evento-messageupdated-e-a-entrega)), montar `message.updated` com a montagem de T010 (com e sem os campos do autor) e registrar no log `chat_realtime_fanout` com o tipo do aviso, em services/chat-api/src/chat_api/application/message_updated_fanout.py (novo), com só uma entrada no despacho de services/chat-api/src/chat_api/application/message_fanout.py, em services/chat-api/src/chat_api/infrastructure/postgres_realtime_repository.py e services/chat-api/src/chat_api/api/schemas/messages.py (`message_updated_event`)
- [ ] T017 [P] Teste de contrato do evento `message.updated` (editada e excluída) contra `MessageUpdatedEvent` do AsyncAPI, em services/chat-api/tests/contract/test_message_updated_event_contract.py
- [ ] T018 [P] Teste de integração da distribuição do `messageUpdated`: o aviso só chega depois do commit; quem entrou na conversa depois do envio não recebe; as outras conexões de quem mudou recebem; o autor recebe `editableUntil` e os demais não, em services/chat-api/tests/integration/test_message_updated_fanout.py

### Aplicativo

- [ ] T019 [P] Acrescentar `editMessage` e `deleteMessage` ao cliente do Chat, na API e no mock (o mock aplica o prazo por `editableUntil`, a moderação por `viewer.canModerateMessages` e responde com os códigos do contrato), e `canModerateMessages` às conversas do mock, em apps/mobile/src/services/chat/chat-service.api.js, apps/mobile/src/services/chat/chat-service.mock.js, apps/mobile/src/services/chat/chat-service.js e apps/mobile/src/services/chat/chat-types.js, com testes em apps/mobile/src/services/__tests__/chat.test.js
- [ ] T020 [P] Acrescentar ao modelo da mensagem `kind`, editada (`editedAt`), excluída (`deletion.by`), o prazo (`editableUntil`) e as ações permitidas: editar e excluir a própria até o prazo, remover a de outra pessoa com `viewer.canModerateMessages`, nenhuma sem conexão, em apps/mobile/src/features/chat/message-model.js, com testes em apps/mobile/src/features/chat/__tests__/message-model.test.js
- [ ] T021 Tratar `message.updated` no cliente em tempo real e no mock da conexão (uma entrada no despacho), trocar a mensagem pelo `id` na conversa aberta por uma função pura nova em `message-model.js` (ou pelo `patchMessage` da SPEC-034, se ela já tiver entrado), atualizar a prévia da lista quando for a última e, ao reconectar e ao voltar ao primeiro plano, buscar de novo a página mais recente da conversa aberta ([pesquisa, R6](research.md#r6-evento-messageupdated-e-a-entrega)), em apps/mobile/src/services/chat/realtime/realtime-client.js, apps/mobile/src/services/chat/realtime/realtime-client.mock.js e apps/mobile/src/features/chat/useConversationMessages.js, com testes em apps/mobile/src/features/chat/__tests__/conversation-messages.test.js e apps/mobile/src/features/chat/__tests__/conversation-list-realtime.test.js
- [ ] T022 Criar o componente de ações da mensagem como lista de seções (o formato N15 da SPEC-034; se ela já tiver entrado, usar o componente dela), aberto pelo toque longo no balão, com a seção desta spec vazia por enquanto e indisponível sem conexão (CHAT 31.11), em apps/mobile/src/features/chat/components/MessageActions/index.jsx, apps/mobile/src/features/chat/components/MessageActions/change-sections.jsx (novo) e apps/mobile/src/app/chat/[id]/index.jsx

**Ponto de verificação**: base pronta; as histórias de usuário já podem começar

---

## Fase 3: História de usuário 1 - Editar a própria mensagem em até 15 minutos (Prioridade: P1) 🎯 MVP

**Objetivo**: o autor edita o texto até 15 minutos depois do envio; os participantes veem o texto novo com "(editada)"; a versão anterior fica guardada e invisível.

**Teste independente**: enviar, editar dentro do prazo e conferir "(editada)" no outro aparelho; tentar editar depois do prazo e conferir a recusa.

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

- [ ] T023 [P] [US1] Testes unitários das regras de edição: só o autor (cenário 1.4), só a não excluída, só até `created_at` mais a janela, com o instante igual ao limite aceito e um microssegundo depois recusado (cenário 1.3 e caso de borda do minuto 14 salvo no 16), o prazo contado do envio em toda edição (caso de borda das várias edições), `canPublish` exigido e `kind` diferente de `text` não editável por padrão (caso de borda da figurinha e do anexo), em services/chat-api/tests/unit/test_message_change_rules.py
- [ ] T024 [P] [US1] Teste de contrato de `editMessage`: 200 com `body` novo, `editedAt` e `editableUntil` ao autor (cenário 1.1); 409 `MESSAGE_WINDOW_EXPIRED` depois do prazo (cenário 1.3); 409 `CONVERSATION_ACTION_NOT_ALLOWED` na mensagem de outra pessoa (cenário 1.4); 400 `VALIDATION_ERROR` com `body` vazio e só com espaços (cenário 1.6); 404 `MESSAGE_NOT_FOUND` e `CONVERSATION_NOT_FOUND`; 403 no canal geral sem `chat.generalChannel.publish`; 200 sem mudança com o mesmo texto, em services/chat-api/tests/contract/test_edit_message_contract.py
- [ ] T025 [P] [US1] Teste de contrato de que nenhuma operação do contrato devolve versão anterior e de que `listConversationMessages` e o detalhe da conversa, depois de uma edição, trazem só o texto novo (cenário 1.2), em services/chat-api/tests/contract/test_message_versions_not_exposed_contract.py
- [ ] T026 [P] [US1] Teste unitário de que a porta `MessageVersionRepository` só tem o método de inclusão e de que nenhum caso de uso a lê (cenário 1.2, ADR-059 item 6), em services/chat-api/tests/unit/test_message_versions_write_only.py
- [ ] T027 [P] [US1] Teste de integração das versões: cada edição grava uma linha em `message_versions` com o texto substituído, em ordem de `version`, e as várias edições ficam todas guardadas (cenário 1.5, caso de borda das várias edições); a repetição com o mesmo texto não grava versão. **Espera o #206.** Em services/chat-api/tests/integration/test_message_edit_versions.py
- [ ] T028 [P] [US1] Teste de integração do prazo pelo relógio do banco: com `created_at` gravado no passado, a edição recebida depois do limite é recusada mesmo com o relógio da instância atrasado (FR-001, SC-001), em services/chat-api/tests/integration/test_message_edit_window.py
- [ ] T029 [P] [US1] Teste de integração de duas edições simultâneas da mesma mensagem: as duas ficam como versões, em ordem, e o texto final é o da última gravada. **Espera o #206.** Em services/chat-api/tests/integration/test_message_edit_concurrency.py
- [ ] T030 [P] [US1] Teste unitário da auditoria da edição: `ChatMessageEdited` com quem editou, a mensagem, `conversationId` e a hora, sem o texto antigo nem o novo, procurando o texto nos campos do evento (cenário 1.5, FR-005, SC-002). **Espera o #206.** Em services/chat-api/tests/unit/test_message_audit.py
- [ ] T031 [P] [US1] Teste de integração de ponta a ponta: A edita no grupo e a conexão de B recebe `message.updated` com o texto novo e `editedAt`, sem nova busca (cenário 1.1, FR-007), em services/chat-api/tests/integration/test_realtime_end_to_end.py

### Implementação da história de usuário 1

- [ ] T032 [US1] Implementar as regras puras da edição (autor, não excluída, prazo com o instante recebido, `canPublish` e `kind` editável) em services/chat-api/src/chat_api/domain/message.py
- [ ] T033 [US1] Acrescentar à migração `20261210_chat031` a coluna `messages.edited_at` e a tabela `message_versions`, com a chave estrangeira `ON DELETE CASCADE` e o índice único (data-model.md: `messages.edited_at`, `message_versions.id`, `message_versions.message_id`, `message_versions.version`, `message_versions.body`, `message_versions.replaced_at`, `message_versions.edited_by_user_id`), e os modelos SQLAlchemy. **Espera o #206.** Em services/chat-api/alembic/versions/20261210_chat031_edicao_e_exclusao.py e services/chat-api/src/chat_api/infrastructure/database/models.py
- [ ] T034 [US1] Criar a porta `MessageVersionRepository` (só inclusão) e o adaptador PostgreSQL (data-model.md: `message_versions.version`, numerada a partir de 1). **Espera o #206.** Em services/chat-api/src/chat_api/application/ports/repositories.py e services/chat-api/src/chat_api/infrastructure/postgres_message_version_repository.py
- [ ] T035 [US1] Acrescentar ao repositório de mensagens a leitura da mensagem com trava (`SELECT ... FOR UPDATE`), o instante do pedido por `clock_timestamp()` na primeira instrução da transação ([pesquisa, R3](research.md#r3-prazo-de-15-minutos-pelo-relógio-do-servidor)), o filtro pelo `joined_at` do período vigente e a gravação da edição (`messages.body`, `messages.edited_at`, data-model.md), em services/chat-api/src/chat_api/infrastructure/postgres_message_repository.py
- [ ] T036 [US1] Acrescentar `ChatMessageEdited` às ações de auditoria, na categoria `REGISTRATION_CHANGES` (data-model.md, "Auditoria"). **Espera o #206.** Em services/chat-api/src/chat_api/domain/audit.py
- [ ] T037 [US1] Implementar `edit_message` no caso de uso novo: participação vigente (404), mensagem do período (404 `MESSAGE_NOT_FOUND`), `canPublish` pela mesma função do envio, com a situação do colega 1 pra 1 consultada sem cache como em `sendMessage`, regras de T032, validação do texto da SPEC-024, repetição sem mudança, gravação da versão e da edição, `notify_message_updated` na transação, auditoria depois do commit e log sem texto ([pesquisa, R4 e R7](research.md#r4-quem-edita-e-quem-exclui)), com a gravação, o aviso e a auditoria em passos separados e nomeados, onde a SPEC-032 (T075 dela) acrescenta a prévia da edição. **Espera o #206** para a gravação da versão e a auditoria. Em services/chat-api/src/chat_api/application/message_change_service.py
- [ ] T038 [US1] Criar a rota `PATCH /chat/conversations/{conversationId}/messages/{messageId}` (`editMessage`) com `EditMessageInput` estrito (ADR-011) e as respostas do contrato, em services/chat-api/src/chat_api/api/routes/messages.py e services/chat-api/src/chat_api/api/schemas/messages.py
- [ ] T039 [US1] Acrescentar `editMessage` à conferência de cobertura do contrato, em services/chat-api/tests/contract/test_contract_coverage.py

### Aplicativo da história de usuário 1

- [ ] T040 [P] [US1] Testes da edição no aplicativo: "Editar" aparece na própria mensagem antes de `editableUntil` (CHAT 31.01) e some depois (CHAT 31.02, cenário 1.3); não aparece na mensagem de outra pessoa (CHAT 31.04, cenário 1.4); o campo abre com o texto atual (CHAT 31.05); salvar mostra o texto novo com "(editada)" (CHAT 31.06, cenário 1.1); a recusa `MESSAGE_WINDOW_EXPIRED` mostra o erro do CHAT 31.07 (caso de borda); sem conexão, "Editar" fica indisponível (CHAT 31.11), em apps/mobile/src/features/chat/__tests__/message-edit.test.js
- [ ] T041 [US1] Acrescentar "Editar" às ações da mensagem (CHAT 31.01 a 31.04 e 31.11), em apps/mobile/src/features/chat/components/MessageActions/change-sections.jsx
- [ ] T042 [US1] Acrescentar o modo de edição ao campo de escrever: texto atual, salvar com `editMessage`, cancelar, e o erro de prazo vencido (CHAT 31.05 e 31.07), com o estado em apps/mobile/src/features/chat/useMessageEditDraft.js (novo) e só as propriedades do modo de edição em apps/mobile/src/features/chat/components/Composer/index.jsx, ligados em apps/mobile/src/app/chat/[id]/index.jsx
- [ ] T043 [US1] Mostrar "(editada)" no balão com `editedAt`, ao lado da hora (CHAT 31.06), em apps/mobile/src/features/chat/components/MessageBubble/index.jsx
- [ ] T044 [US1] Desabilitar o salvar com o texto vazio ou só com espaços, sem mensagem de erro, como o envio da SPEC-024 (cenário 1.6, DEC-100 q1), com teste em apps/mobile/src/features/chat/__tests__/message-edit.test.js, em apps/mobile/src/features/chat/useMessageEditDraft.js e apps/mobile/src/features/chat/components/Composer/index.jsx
- [ ] T045 [US1] Mostrar o tempo restante para editar e excluir nas ações da própria mensagem, calculado por `editableUntil` (CHAT 31.01, cenário 1.7, FR-008, DEC-090 q1; plano, decisão de 2026-12-14), com teste em apps/mobile/src/features/chat/__tests__/message-edit.test.js, em apps/mobile/src/features/chat/components/MessageActions/change-sections.jsx
- [ ] T046 [US1] Oferecer "Enviar como nova mensagem" no erro de prazo vencido, chamando `sendMessage` com um `clientMessageId` novo e o texto da edição recusada, sem mudar a original (CHAT 31.07, cenário 1.8, FR-009, DEC-090 q1), com teste em apps/mobile/src/features/chat/__tests__/message-edit.test.js, em apps/mobile/src/features/chat/useMessageEditDraft.js e apps/mobile/src/features/chat/components/Composer/index.jsx
- [ ] T047 [US1] Conferir as telas da história de usuário 1 com os frames do spec.md (CHAT 31.01, 31.02, 31.04, 31.05, 31.06, 31.07 e 31.11) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: a edição funciona e pode ser testada sozinha

---

## Fase 4: História de usuário 2 - Excluir a própria mensagem em até 15 minutos (Prioridade: P1)

**Objetivo**: o autor exclui a mensagem até 15 minutos depois do envio; no lugar fica "mensagem apagada", com autor e hora; o texto fica guardado até o expurgo.

**Teste independente**: enviar e excluir dentro do prazo e conferir o aviso no outro aparelho.

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

- [ ] T048 [P] [US2] Testes unitários das regras de exclusão do autor: só até o prazo (cenário 2.2), sem exigir `canPublish` (decisão N3 do plano), e a própria mensagem do dono ou de quem tem `chat.messages.moderate` segue a regra do autor (decisão N4), em services/chat-api/tests/unit/test_message_change_rules.py
- [ ] T049 [P] [US2] Teste de contrato de `deleteMessage` pelo autor: 200 com `deletion.by: author` e `deletedAt`, sem `body` nem `editedAt` (cenário 2.1); 409 `MESSAGE_WINDOW_EXPIRED` depois do prazo (cenário 2.2); 200 igual na repetição (ver a D-031-1); 404 `MESSAGE_NOT_FOUND`; e a lista de conversas com a prévia sem `body`, em services/chat-api/tests/contract/test_delete_message_contract.py
- [ ] T050 [P] [US2] Teste de contrato de que o contrato não tem exclusão em massa: a única operação `DELETE` sobre mensagens é a do `messageId`, sem corpo nem lista de identificadores (cenário 2.5, FR-006), em services/chat-api/tests/contract/test_no_bulk_message_deletion_contract.py
- [ ] T051 [P] [US2] Teste de integração da exclusão lógica: depois de excluir, `messages.body` e as versões continuam no banco, `listConversationMessages` devolve o aviso no mesmo `seq`, a prévia da lista vem sem o texto, `lastActivityAt` e a ordem da lista de conversas não mudam ([pesquisa, R5](research.md#r5-versões-anteriores-e-exclusão-lógica)), e editar a excluída é recusada com o código do contrato, hoje 409, ou o que a D-031-1 indicar (cenário 2.1, ADR-059 itens 5 e 6). **Espera o #206. Ver a D-031-1.** Em services/chat-api/tests/integration/test_message_logical_deletion.py
- [ ] T052 [P] [US2] Teste de integração de edição e exclusão simultâneas: a mensagem nunca fica excluída com texto novo visível, e a edição que chega depois da exclusão é recusada, com o código da D-031-1. **Espera o #206. Ver a D-031-1.** Em services/chat-api/tests/integration/test_message_edit_delete_race.py
- [ ] T053 [P] [US2] Teste unitário da auditoria da exclusão: `ChatMessageDeleted` com quem excluiu, a mensagem, `conversationId` e a hora, sem o texto (cenário 2.4, SC-002). **Espera o #206.** Em services/chat-api/tests/unit/test_message_audit.py

### Implementação da história de usuário 2

- [ ] T054 [US2] Acrescentar à migração `20261210_chat031` as colunas e restrições da exclusão (data-model.md: `messages.deleted_at`, `messages.deleted_by_user_id`, `messages.deletion_reason`) , os campos do modelo SQLAlchemy e a leitura dessas colunas no repositório de mensagens (conversão para o domínio de T007) e na consulta da última mensagem da prévia (T012), que até aqui recebem a exclusão sempre vazia. **Espera o #206.** Em services/chat-api/alembic/versions/20261210_chat031_edicao_e_exclusao.py, services/chat-api/src/chat_api/infrastructure/database/models.py, services/chat-api/src/chat_api/infrastructure/postgres_message_repository.py e services/chat-api/src/chat_api/application/conversation_queries.py
- [ ] T055 [US2] Implementar as regras puras da exclusão pelo autor e acrescentar ao repositório a gravação da exclusão lógica, sem apagar `messages.body` (data-model.md: `messages.deleted_at`, `messages.deletion_reason`). **Espera o #206** para a gravação. Em services/chat-api/src/chat_api/domain/message.py e services/chat-api/src/chat_api/infrastructure/postgres_message_repository.py
- [ ] T056 [US2] Acrescentar `ChatMessageDeleted` às ações de auditoria. **Espera o #206.** Em services/chat-api/src/chat_api/domain/audit.py
- [ ] T057 [US2] Implementar `delete_message` pelo autor no caso de uso: participação vigente, mensagem do período, prazo, repetição, gravação, `notify_message_updated`, auditoria depois do commit e log sem texto, com a gravação num passo nomeado dentro da transação, onde a SPEC-034 (T068 dela) acrescenta a remoção das marcações. **Espera o #206** para a gravação e a auditoria. Em services/chat-api/src/chat_api/application/message_change_service.py
- [ ] T058 [US2] Criar a rota `DELETE /chat/conversations/{conversationId}/messages/{messageId}` (`deleteMessage`) e acrescentá-la à conferência de cobertura do contrato, em services/chat-api/src/chat_api/api/routes/messages.py e services/chat-api/tests/contract/test_contract_coverage.py

### Aplicativo da história de usuário 2

- [ ] T059 [P] [US2] Testes da exclusão no aplicativo: "Excluir" aparece na própria mensagem antes do prazo e some depois (CHAT 31.01 e 31.02, cenário 2.2); a confirmação do CHAT 31.08 vem antes de chamar `deleteMessage` (cenário 2.1); o balão excluído mostra "mensagem apagada", com autor e hora, sem o texto (CHAT 31.10, cenário 2.1); não há opção de apagar várias mensagens (cenário 2.5), em apps/mobile/src/features/chat/__tests__/message-delete.test.js
- [ ] T060 [US2] Acrescentar "Excluir" às ações da mensagem e a confirmação do CHAT 31.08, em apps/mobile/src/features/chat/components/MessageActions/change-sections.jsx e apps/mobile/src/app/chat/[id]/index.jsx
- [ ] T061 [US2] Mostrar no balão com `deletion.by: author` o aviso "mensagem apagada", com autor e hora, sem ações (CHAT 31.10), em apps/mobile/src/features/chat/components/MessageBubble/MessageNotice.jsx (novo), com só a troca do conteúdo pelo aviso em apps/mobile/src/features/chat/components/MessageBubble/index.jsx
- [ ] T062 [US2] Conferir as telas da história de usuário 2 com os frames do spec.md (CHAT 31.01, 31.02, 31.08 e 31.10) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: as histórias 1 e 2 funcionam de forma independente

---

## Fase 5: História de usuário 3 - Moderação em grupos e canais (Prioridade: P2)

**Objetivo**: em grupos e canais, o dono e quem tem `chat.messages.moderate` removem mensagens de outras pessoas a qualquer tempo, com "removida pela moderação"; na conversa 1 pra 1, ninguém.

**Teste independente**: o dono de um grupo remove a mensagem de um participante e todos veem o aviso; um participante comum é recusado.

### Testes da história de usuário 3 (ao menos um por cenário de aceite) ⚠️

- [ ] T063 [P] [US3] Testes unitários de quem modera e de `canModerateMessages`: dono do grupo (cenário 3.1) e do canal manual; quem tem `chat.messages.moderate` em grupo, canal manual, canal geral e canal da propriedade (cenário 3.2); participante comum recusado com a permissão exigida (cenário 3.3); conversa 1 pra 1 sem moderação (cenário 3.4); mensagem antiga aceita (cenário 3.6), em services/chat-api/tests/unit/test_message_change_rules.py e services/chat-api/tests/unit/test_conversation.py
- [ ] T064 [P] [US3] Teste de contrato de `deleteMessage` pela moderação e de `canModerateMessages`: 200 com `deletion.by: moderation` pelo dono e por quem tem a permissão (cenários 3.1 e 3.2); 403 `FORBIDDEN` com `requiredPermission: chat.messages.moderate` (cenário 3.3); 409 `CONVERSATION_ACTION_NOT_ALLOWED` na 1 pra 1 (cenário 3.4); 200 numa mensagem de dias antes (cenário 3.6); 404 `MESSAGE_NOT_FOUND` em mensagem anterior à entrada de quem modera; `viewer.canModerateMessages` em `getConversation` e `listConversations`, em services/chat-api/tests/contract/test_moderate_message_contract.py
- [ ] T065 [P] [US3] Teste unitário da auditoria da remoção: `ChatMessageRemovedByModeration` com quem removeu, `messageAuthorId`, a mensagem, `conversationId` e a hora, sem o texto (cenário 3.5, SC-002). **Espera o #206.** Em services/chat-api/tests/unit/test_message_audit.py
- [ ] T066 [P] [US3] Teste de que o catálogo registrado tem `chat.messages.moderate`, sem escopo, com a descrição do data-model.md ("Permissão registrada"), em services/chat-api/tests/unit/test_register_permission_catalog.py

### Implementação da história de usuário 3

- [ ] T067 [US3] Acrescentar `chat.messages.moderate` ao catálogo, às descrições e aos escopos (nenhum) ([pesquisa, R9](research.md#r9-permissão-de-moderação), ADR-063). **Espera o merge do #210.** em services/chat-api/src/chat_api/domain/permissions.py
- [ ] T068 [US3] **Espera o merge do #210.** Calcular `can_moderate_messages` no viewer da conversa (ADR-063, item 2) e devolvê-lo como `canModerateMessages` na lista e no detalhe, em services/chat-api/src/chat_api/domain/conversation.py, services/chat-api/src/chat_api/application/conversation_queries.py e services/chat-api/src/chat_api/api/schemas/conversations.py
- [ ] T069 [US3] Implementar no caso de uso a remoção pela moderação, com `ChatMessageRemovedByModeration` (metadata `messageAuthorId`) nas ações de auditoria: 403 com `chat.messages.moderate` em grupo e canal sem dono nem permissão, 409 na 1 pra 1, a qualquer tempo, `deletion_reason = moderation` e `deleted_by_user_id` de quem removeu (data-model.md: `messages.deletion_reason`, `messages.deleted_by_user_id`). **Espera o #206** para a gravação e a auditoria, e **o merge do #210** para a regra de quem modera. Em services/chat-api/src/chat_api/application/message_change_service.py e services/chat-api/src/chat_api/domain/audit.py

### Aplicativo da história de usuário 3

- [ ] T070 [P] [US3] Testes da moderação no aplicativo: "Remover" aparece na mensagem de outra pessoa com `canModerateMessages` (CHAT 31.03, cenários 3.1 e 3.2), não aparece sem ela (CHAT 31.04, cenário 3.3) nem na conversa 1 pra 1 (cenário 3.4); a confirmação do CHAT 31.09 vem antes de `deleteMessage`; o balão mostra "removida pela moderação" (CHAT 31.10), em apps/mobile/src/features/chat/__tests__/message-moderation.test.js
- [ ] T071 [US3] Acrescentar "Remover" às ações da mensagem e a confirmação do CHAT 31.09, em apps/mobile/src/features/chat/components/MessageActions/change-sections.jsx e apps/mobile/src/app/chat/[id]/index.jsx
- [ ] T072 [US3] Mostrar no balão com `deletion.by: moderation` o aviso "removida pela moderação" (CHAT 31.10), em apps/mobile/src/features/chat/components/MessageBubble/MessageNotice.jsx
- [ ] T073 [US3] Conferir as telas da história de usuário 3 com os frames do spec.md (CHAT 31.03, 31.04, 31.09 e 31.10) pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: as três histórias funcionam de forma independente

---

## Fase 6: Acabamento e assuntos transversais

**Objetivo**: logs, documentação técnica, situação do contrato e medição.

- [ ] T074 Estender a busca de dados sensíveis nos logs (criada pelo T067 da SPEC-024; se ainda não existir, criá-la aqui) aos fluxos de edição, exclusão e remoção: nenhum texto de mensagem, antigo ou novo, nos logs capturados nem nos eventos de auditoria (FR-005, SC-002, princípio IV), em services/chat-api/tests/integration/test_no_sensitive_data_in_logs.py
- [ ] T075 [P] Mostrar a mensagem de `kind` desconhecido no balão da mensagem apagada (CHAT 31.10), com "Mensagem não suportada nesta versão" e sem ações (caso de borda do spec.md, DEC-100 q2, T1), com teste em apps/mobile/src/features/chat/__tests__/message-model.test.js, em apps/mobile/src/features/chat/components/MessageBubble/MessageNotice.jsx
- [ ] T076 [P] Documentar `CHAT_MESSAGE_EDIT_WINDOW_SECONDS`, a permissão `chat.messages.moderate` e as operações novas na documentação técnica, em services/chat-api/README.md e apps/mobile/docs/api-contract.md
- [ ] T077 Trocar `x-sura-status` de `editMessage`, `deleteMessage` e da operação `enviarMensagemAlterada` para `IMPLEMENTADO` quando os testes de contrato passarem, em docs/04-contratos/openapi/chat.openapi.yaml e docs/04-contratos/websocket/chat.asyncapi.yaml
- [ ] T078 Rodar o [quickstart.md](quickstart.md) no ambiente local e medir o SC-003 (tempo da edição e da exclusão até o outro aparelho, em pelo menos 20 mudanças), com o resultado e a conferência dos cenários manuais na descrição do PR
- [ ] T079 Rodar as verificações da área alterada (`python -m ruff check services/chat-api/src services/chat-api/tests`, `python -m pytest services/chat-api`, `npm --prefix apps/mobile run lint`, `npm --prefix apps/mobile run test`) antes de pedir a revisão

Os casos de borda que dependem de outras specs não têm tarefa aqui: a citação e o tópico de mensagem apagada são testados na SPEC-030, a busca na SPEC-033, as fixadas e favoritas na SPEC-034, e a legenda do anexo na SPEC-029, todas lendo `deletion` e o `kind` desta spec.

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências.
- **Base (Fase 2)**: depende da Preparação; bloqueia as histórias.
- **História 1 (Fase 3)** e **História 2 (Fase 4)**: dependem da Base; podem seguir em paralelo, exceto as tarefas que editam o mesmo arquivo (`message_change_service.py`, `message.py`, a migração, `MessageActions`, `MessageBubble`), que seguem a ordem dos números.
- **História 3 (Fase 5)**: depende da exclusão da História 2 (T055, T057 e T058).
- **Acabamento (Fase 6)**: depende das histórias.

### Dependências externas por tarefa

- **Espera o #206**: T027, T029, T030, T033, T034, T036, T037 (gravação da versão e auditoria), T051, T052, T053, T054, T055 (gravação), T056, T057 (gravação e auditoria), T065 e T069 (gravação e auditoria).
- **Espera o merge do #210**: T067, T068 e T069 (regra de quem modera). O PR inteiro só recebe merge depois do #210, que também põe `MESSAGE_WINDOW_EXPIRED` no catálogo do ADR-019.
- **Ver a D-031-1**: T049 (repetição), T051 e T052.

### Dentro de cada história

- Os testes são escritos antes e falham antes da implementação.
- Domínio antes do repositório, repositório antes do caso de uso, caso de uso antes da rota.
- O aplicativo usa o mock (T019) e não espera o `chat-api`.

### Oportunidades de paralelismo

- T003 e T004; T007 e T008; T014, T015, T017 e T018; T019 e T020.
- Os testes marcados [P] de cada história.
- O aplicativo de cada história em paralelo com o `chat-api` da mesma história.

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Testes da história 1, juntos:
Tarefa: "T023 Testes unitários das regras de edição em services/chat-api/tests/unit/test_message_change_rules.py"
Tarefa: "T024 Teste de contrato de editMessage em services/chat-api/tests/contract/test_edit_message_contract.py"
Tarefa: "T028 Teste de integração do prazo em services/chat-api/tests/integration/test_message_edit_window.py"
Tarefa: "T040 Testes da edição no aplicativo em apps/mobile/src/features/chat/__tests__/message-edit.test.js"
```

---

## Estratégia de implementação

### MVP primeiro

1. Fases 1 e 2 (Base: `kind`, montagem, prévia, evento e clientes).
2. Fase 3: edição. Validar sozinha.
3. Fase 4: exclusão pelo autor. As duas histórias P1 vão juntas para homologação.

### Entrega incremental

1. Base → edição → exclusão → moderação → acabamento.
2. O PR fica em rascunho até o merge do #161 (SPEC-024), do #206 (ADR-059) e do #210 (ADR-063); passa a pronto para revisão quando a implementação termina.

## Observações

- Cenários de aceite e onde são testados: 1.1 (T024, T031, T040), 1.2 (T025, T026), 1.3 (T023, T024, T028, T040), 1.4 (T023, T024, T040), 1.5 (T027, T030), 1.6 (T024; T044 no aplicativo), 1.7 (T045), 1.8 (T046), 2.1 (T049, T051, T059), 2.2 (T048, T049, T059), 2.3 (T011; o anexo real na SPEC-029), 2.4 (T053), 2.5 (T050, T059), 3.1 (T063, T064, T070), 3.2 (T063, T064, T070), 3.3 (T063, T064, T070), 3.4 (T063, T064, T070), 3.5 (T065), 3.6 (T063, T064).
- Casos de borda desta spec: minuto 14 salvo no 16 (T023, T028, T040); várias edições (T023, T027); figurinha e anexo, só a legenda (T023, pela regra; o comportamento real nas SPEC-029 e SPEC-030); tipo desconhecido (T075).
- FR-008 (T045), FR-009 (T046).
- SC-001 (T024, T028, T049), SC-002 (T030, T053, T065, T074), SC-003 (T018, T031 e a medição manual em T078).
