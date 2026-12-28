---

description: "Lista de tarefas da SPEC-030 — Menções, reações, citações, threads, figurinhas e criar tarefa pelo Chat"
---

# Tarefas: Menções, reações, citações, threads, figurinhas e criar tarefa pelo Chat

**Entrada**: documentos de desenho em `specs/030-mencoes-e-reacoes/`

**Tarefa no Suricato**: SPEC-030. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md) e os três contratos oficiais, já alterados nesta branch.

**Testes**: cada cenário de aceite do `spec.md` tem ao menos uma tarefa de teste automatizado, citada pelo número do cenário (`1.1` é o cenário 1 da história 1). Quando o cenário não pode ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição).

**Organização**: as tarefas são agrupadas por história de usuário. Escreva em português do Brasil e cite os identificadores do acervo.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência)
- **[História]**: US1 a US5, como no `spec.md`
- Citações de campo: `data-model.md` seguido de `Tabela.coluna` apontam a definição canônica do campo.

## Convenções de caminho

- **chat-api**: `services/chat-api/src/chat_api/` e `services/chat-api/tests/`
- **tasks-api**: `services/tasks-api/src/tasks_api/` e `services/tasks-api/tests/`
- **Aplicativo**: `apps/mobile/src/`
- **Contratos**: `docs/04-contratos/`

---

## Fase 1: Preparação

**Objetivo**: mocks e verificação do ponto de partida

- [X] T001 Conferir `alembic heads` do `chat-api` e registrar a ponta em `services/chat-api/alembic/versions/20261218_chat030_mencoes_reacoes.py` como `down_revision` (T3 do mapa de contrato; se a SPEC-029 ou a SPEC-033 entrar antes, refazer)
- [X] T002 [P] Regenerar o mock de contrato do Chat e o do `tasks-api` a partir dos três contratos alterados (ADR-021) em `infra/compose/mocks/`
- [ ] T003 [P] Acrescentar os tipos e o mock do aplicativo no formato do contrato em `apps/mobile/src/services/chat/chat-types.js` e `apps/mobile/src/services/chat/chat-service.mock.js`

---

## Fase 2: Base (bloqueia todas as histórias)

**Objetivo**: banco, montagem de `Message` e fanout, comuns a todas as histórias

**⚠️ CRÍTICO**: nenhuma história começa antes de esta fase terminar

- [X] T004 Criar a migração `20261218_chat030_mencoes_reacoes` com as colunas novas de `messages` (`data-model.md` `messages.mentions`, `messages.reply_to_message_id`, `messages.thread_root_id`, `messages.sticker_id`, `messages.task_id` e `messages.task_title`), as restrições `CHECK` e o índice `ix_messages_thread`, e as tabelas `message_reactions` (`data-model.md` `message_reactions.emoji`) e `task_notices`, com descida, incluindo a chave `(message_id, user_id)` de uma reação por pessoa (`data-model.md` `message_reactions.message_id` e `message_reactions.user_id`), `data-model.md` `message_reactions.created_at`, e `data-model.md` `task_notices.message_id` (com `ON DELETE CASCADE`) e `task_notices.created_at`, em `services/chat-api/alembic/versions/20261218_chat030_mencoes_reacoes.py`
- [X] T005 Teste de migração (subida, descida, restrições `CHECK` e `ON DELETE CASCADE` do expurgo) em `services/chat-api/tests/integration/test_migration_chat030.py`
- [X] T006 [P] Acrescentar os modelos `MessageReactionModel` e `TaskNoticeModel` e as colunas novas de `MessageModel` em `services/chat-api/src/chat_api/infrastructure/database/models.py`
- [X] T007 [P] Acrescentar `sticker` e `taskCreated` a `MessageKind` e os campos novos a `Message` em `services/chat-api/src/chat_api/domain/message.py`
- [ ] T008 Estender a montagem de `Message` (`MessageView`) para devolver `reactions`, `mentions`, `replyTo`, `threadRootId`, `thread`, `sticker` e `task`, em lote por página, e manter a mensagem excluída só com o aviso e `threadRootId` (ADR-059) em `services/chat-api/src/chat_api/application/message_service.py`
- [X] T009 Teste de contrato dos campos novos de `Message` e da mensagem excluída contra `docs/04-contratos/openapi/chat.openapi.yaml` em `services/chat-api/tests/contract/test_message_fields_chat030.py`
- [X] T010 [P] Filtrar `thread_root_id IS NULL` em `listConversationMessages`, na prévia da última mensagem e no `hasUnread` em `services/chat-api/src/chat_api/infrastructure/postgres_message_reader.py` e `services/chat-api/src/chat_api/application/conversation_queries.py` (N7)
- [X] T011 [P] Logs técnicos em JSON das operações novas, sem texto, emoji nem título (R10) em `services/chat-api/src/chat_api/infrastructure/json_logging.py`
- [X] T012 [P] Tratamento dos valores de `kind` desconhecidos e dos campos novos no aplicativo (T1) em `apps/mobile/src/features/chat/message-model.js`

**Ponto de verificação**: migração e montagem prontas; as histórias podem começar

---

## Fase 3: História 1 — Reagir a uma mensagem com emoji (P1) 🎯 MVP

**Objetivo**: reagir, trocar, retirar e ver quem reagiu, em tempo real

**Teste independente**: reagir a um aviso do canal geral com 👍, conferir a contagem; tirar e conferir que some

### Testes da história 1

- [X] T013 [P] [US1] Teste unitário do emoji (aceitos: emoji simples, tom de pele, junção, bandeira, teclado; recusados: letra, número, espaço, mais de 16 pontos) em `services/chat-api/tests/unit/test_reaction_emoji.py`
- [X] T014 [P] [US1] Teste unitário das regras de reação (uma por pessoa, troca, repetição sem mudança, mensagem excluída, conversa só leitura, restrição de perfil, leitor do canal geral) em `services/chat-api/tests/unit/test_reaction_rules.py`
- [X] T015 [P] [US1] Teste de contrato de `setMessageReaction`, `removeMessageReaction` e `listMessageReactions` em `services/chat-api/tests/contract/test_reactions_contract.py`
- [X] T016 [P] [US1] Teste de contrato do evento `message.reactionsUpdated` contra o AsyncAPI em `services/chat-api/tests/contract/test_reactions_event_contract.py`
- [X] T017 [US1] Testes de integração dos cenários 1.1 (contagem para todos), 1.2 (tocar de novo retira), 1.3 (lista de quem reagiu), 1.4 (leitor do canal geral reage) e 1.5 (troca de emoji), mais o 404 de mensagem de antes da entrada, em `services/chat-api/tests/integration/test_reactions_flow.py`
- [X] T018 [US1] Teste de integração do SC-001: tempo entre a resposta do `PUT` e a chegada do evento a três conexões, p95 abaixo de 500 ms, em `services/chat-api/tests/integration/test_reactions_latency.py`
- [X] T019 [P] [US1] Teste de integração: o expurgo da mensagem apaga as reações (N13) em `services/chat-api/tests/integration/test_reactions_purge.py`

### Implementação da história 1

- [X] T020 [P] [US1] Criar a validação do emoji e as regras de quem reage (`data-model.md` `message_reactions.emoji`) em `services/chat-api/src/chat_api/domain/reaction.py`
- [X] T021 [P] [US1] Criar o repositório de reações (gravar com `ON CONFLICT (message_id, user_id)`, conforme `data-model.md` `message_reactions.message_id` e `message_reactions.user_id`; `data-model.md` `message_reactions.created_at` atualizado na troca; retirar, agregar por mensagem em lote, listar por cursor) em `services/chat-api/src/chat_api/infrastructure/postgres_reaction_repository.py`
- [X] T022 [US1] Implementar os casos de uso `setMessageReaction`, `removeMessageReaction` e `listMessageReactions` em `services/chat-api/src/chat_api/application/reaction_service.py` (depende de T020 e T021)
- [X] T023 [US1] Implementar o fanout de `message.reactionsUpdated` depois do commit, só a quem lê a mensagem (R2) em `services/chat-api/src/chat_api/application/reaction_fanout.py`
- [X] T024 [US1] Implementar as rotas e os esquemas em `services/chat-api/src/chat_api/api/routes/reactions.py` e `services/chat-api/src/chat_api/api/schemas/reactions.py`
- [X] T025 [P] [US1] Aplicativo: modelo e serviço de reações (real e mock) em `apps/mobile/src/features/chat/reaction-model.js` e `apps/mobile/src/services/chat/reactions-service{,.api,.mock}.js`
- [X] T026 [US1] Aplicativo: ações da mensagem (CHAT 30.01), seletor de emojis (30.02), barra de reações (30.05) e lista de quem reagiu (30.04), com o evento em tempo real e o estado sem conexão (30.21), em `apps/mobile/src/features/chat/components/{MessageActions,ReactionBar,ReactionSheet,EmojiPicker}/`
- [X] T027 [US1] Aplicativo: implementar o seletor de emoji com a opção que o Tech Lead aprovar (biblioteca ou lista própria); dependência nova volta ao Tech Lead como ajuste do plano (princípio IX), e a escolha vai na descrição do PR
- [X] T028 [US1] Conferir tela por tela com os frames CHAT 30.01, 30.02, 30.04, 30.05 e 30.21 pelo MCP do Figma e registrar o resultado na descrição do PR (`AGENTS.md`, regra 8); lembrar que "Copiar texto" e "Buscar emoji" dependem da PO

**Ponto de verificação**: a história 1 funciona sozinha

---

## Fase 4: História 2 — Mencionar @pessoa e @todos (P1)

**Objetivo**: mencionar participantes, `@todos` por regra do servidor e a menção furando o silêncio

**Teste independente**: silenciar um grupo, mencionar quem silenciou, conferir a entrada do push; `@todos` num canal sem permissão

### Testes da história 2

- [X] T029 [P] [US2] Teste unitário de `validate_mentions` (trecho começa com `@`, limites, sobreposição, participante vigente, o próprio autor, `@todos` por tipo de conversa e por `canPublish`, máximo de 50) em `services/chat-api/tests/unit/test_mentions.py`
- [X] T030 [P] [US2] Teste de contrato de `SendMessageInput.mentions`, `EditMessageInput.mentions` e dos 400 e 403 em `services/chat-api/tests/contract/test_mentions_contract.py`
- [X] T031 [US2] Testes de integração dos cenários 2.2 (menção destacada e `mentioned_user_ids` no resultado do envio, com a conversa silenciada: SC-002), 2.3 (`@todos` em grupo) e 2.5 (menção de quem não participa recusada com 400, e texto com `@` sem item é texto comum) em `services/chat-api/tests/integration/test_mentions_flow.py`
- [X] T032 [US2] Teste de integração do cenário 2.4 e do SC-003: `@todos` em canal chamado direto na API por quem não publica é recusado e nada é gravado, em `services/chat-api/tests/integration/test_everyone_in_channel.py`
- [X] T033 [US2] Teste de integração da edição com menções (reenvio, ausente remove, sem aviso novo) em `services/chat-api/tests/integration/test_mentions_edit.py`
- [X] T034 [US2] Teste do aplicativo: lista de sugestões ao digitar `@`, só participantes (2.1), sem `@todos` para quem não publica no canal (2.4), pessoa de fora não aparece (2.5), em `apps/mobile/src/features/chat/__tests__/mention-suggestions.test.js`

### Implementação da história 2

- [X] T035 [P] [US2] Criar `validate_mentions` (`data-model.md` `messages.mentions`) em `services/chat-api/src/chat_api/domain/mention.py`
- [X] T036 [US2] Aplicar as menções no envio e na edição, gravar `messages.mentions` e devolver `mentioned_user_ids` e `mentions_everyone` no resultado do envio para a SPEC-028 (R12 dela) em `services/chat-api/src/chat_api/application/message_service.py` e `services/chat-api/src/chat_api/application/message_change_service.py`
- [X] T037 [US2] Registrar o erro `MENTION_NOT_ALLOWED` (403) e o motivo `mention_not_participant` (400) em `services/chat-api/src/chat_api/api/errors.py`
- [X] T038 [P] [US2] Aplicativo: modelo das menções (inserir `@Nome`, guardar `offset` e `length`, descartar o item cujo trecho foi alterado) em `apps/mobile/src/features/chat/mention-model.js` e `useMentionSuggestions.js`
- [X] T039 [US2] Aplicativo: lista de sugestões (CHAT 30.06, 30.07 e 30.09), destaque na bolha (30.08) em `apps/mobile/src/features/chat/components/MentionList/` e no balão de mensagem
- [X] T040 [US2] Conferir tela por tela com os frames CHAT 30.06 a 30.09 e registrar o resultado na descrição do PR
- [X] T041 [US2] **Depende do merge da SPEC-028; não bloqueia o PR desta spec.** Quando a SPEC-028 estiver na `dev`, ligar o dado real de menção e de `@todos` e repetir o teste de ponta a ponta (SC-002); enquanto não estiver, o teste usa a regra com dados de teste

**Ponto de verificação**: as histórias 1 e 2 funcionam sozinhas

---

## Fase 5: História 3 — Citar e responder em thread (P2)

**Objetivo**: resposta com citação e thread de um nível, com a plateia do aviso

**Teste independente**: citar uma mensagem antiga e saltar até ela; abrir uma thread com duas respostas e conferir a contagem

### Testes da história 3

- [X] T042 [P] [US3] Teste unitário da montagem de `replyTo` (editada, excluída, de antes da entrada, expurgada) e do excerto de 120 caracteres em `services/chat-api/tests/unit/test_reply_quote.py`
- [X] T043 [P] [US3] Teste unitário da plateia da thread (autor da raiz, quem já respondeu, mencionados, sem o autor da resposta, só vigentes) e das regras de thread (um nível, citar e thread excludentes) em `services/chat-api/tests/unit/test_thread_rules.py`
- [X] T044 [P] [US3] Teste de contrato de `listThreadMessages` e dos campos `replyToMessageId` e `threadRootId` em `services/chat-api/tests/contract/test_thread_contract.py`
- [X] T045 [US3] Testes de integração dos cenários 3.1 e 3.2 (citação e `aroundSeq` até a original) e 3.3 (original apagada mostra o aviso) em `services/chat-api/tests/integration/test_reply_quote_flow.py`
- [X] T046 [US3] Testes de integração dos cenários 3.4 (a resposta fica fora da lista principal e a raiz traz `thread.replyCount` por `message.updated`) e 3.5 (`thread_audience_user_ids` no resultado do envio) em `services/chat-api/tests/integration/test_thread_flow.py`
- [X] T086 [US3] Teste do aplicativo do cenário 3.2: tocar no trecho citado leva a conversa à mensagem original (`aroundSeq`) e, com a original apagada, mostra o aviso, em `apps/mobile/src/features/chat/__tests__/reply-quote-jump.test.js`
- [X] T047 [US3] Teste de integração do cenário 3.6: quem só lê o canal geral não responde em thread, direto na API, em `services/chat-api/tests/integration/test_thread_general_channel.py`
- [X] T048 [US3] Teste de integração: a resposta em thread não entra na prévia, no `hasUnread` nem no contador, e a raiz excluída mantém a thread aberta (N7), em `services/chat-api/tests/integration/test_thread_counters.py`

### Implementação da história 3

- [X] T049 [P] [US3] Criar as regras de citação e de thread (`data-model.md` `messages.reply_to_message_id` e `messages.thread_root_id`) em `services/chat-api/src/chat_api/domain/reply.py`
- [X] T050 [US3] Gravar citação e thread no envio, calcular a plateia e devolver `thread_audience_user_ids` ao resultado do envio em `services/chat-api/src/chat_api/application/message_service.py`
- [X] T051 [US3] Montar `replyTo` e `thread.replyCount` em lote na leitura e reenviar a raiz por `message.updated` a cada resposta em `services/chat-api/src/chat_api/application/message_updated_fanout.py` e `message_service.py`
- [X] T052 [US3] Implementar `listThreadMessages` em `services/chat-api/src/chat_api/application/thread_service.py` e a rota em `services/chat-api/src/chat_api/api/routes/threads.py`
- [X] T053 [P] [US3] Aplicativo: modelos e hooks de citação e de thread, com o armazém separado da lista principal, em `apps/mobile/src/features/chat/reply-model.js`, `thread-model.js` e `useThreadMessages.js`
- [X] T054 [US3] Aplicativo: citação (CHAT 30.10 e 30.11), tela da thread (30.12 a 30.14) e contagem de respostas (30.15) em `apps/mobile/src/features/chat/components/{ReplyQuote,ThreadScreen}/`
- [X] T055 [US3] Conferir tela por tela com os frames CHAT 30.10 a 30.15 e registrar o resultado na descrição do PR
- [X] T056 [US3] Ajuste da SPEC-028: propor ao dev dela a entrada `thread_audience_user_ids` e a condição `thread_root_id IS NULL` no contador (plano, pendência 2 do Tech Lead), citando o PR desta spec

**Ponto de verificação**: as histórias 1 a 3 funcionam sozinhas

---

## Fase 6: História 4 — Figurinhas (P3)

**Objetivo**: enviar uma figurinha do pacote fixo do SURA

**Teste independente**: abrir o seletor, enviar e conferir que os participantes a veem

### Testes da história 4

- [X] T057 [P] [US4] Teste unitário da lista fechada de ids e das regras de `kind: sticker` (sem `body`, não editável com `KIND_NOT_EDITABLE`) em `services/chat-api/tests/unit/test_sticker.py`
- [X] T058 [US4] Testes de integração dos cenários 4.2 (a figurinha chega como mensagem aos participantes) e do 400 para id fora da lista, em `services/chat-api/tests/integration/test_sticker_flow.py`
- [X] T059 [US4] Testes do aplicativo dos cenários 4.1 (o seletor mostra só o pacote fixo) e 4.3 (não há opção de figurinha própria) em `apps/mobile/src/features/chat/__tests__/sticker-picker.test.js`

### Implementação da história 4

- [X] T060 [P] [US4] Criar a lista fechada de figurinhas (`data-model.md` `messages.sticker_id`) em `services/chat-api/src/chat_api/domain/sticker.py`
- [X] T061 [US4] Aceitar `kind: sticker` e `stickerId` no envio e recusar `kind: taskCreated` em `sendMessage` em `services/chat-api/src/chat_api/application/message_service.py`
- [X] T062 [US4] Recusar a edição de figurinha e de aviso com `KIND_NOT_EDITABLE` em `services/chat-api/src/chat_api/application/message_change_service.py`
- [X] T063 [P] [US4] Aplicativo: os 8 PNG, o modelo e o seletor de figurinhas (CHAT 30.03) em `apps/mobile/src/features/chat/sticker-model.js`, `components/StickerPicker/` e `apps/mobile/assets/stickers/`; ids e arquivos definitivos dependem da UX/UI (DEC-089 q2)
- [X] T064 [US4] Conferir com o frame CHAT 30.03 e registrar o resultado na descrição do PR

**Ponto de verificação**: as histórias 1 a 4 funcionam sozinhas

---

## Fase 7: História 5 — Criar tarefa a partir do Chat (P3)

**Objetivo**: criar tarefa pela ação na mensagem ou pelo `/tarefa`, avisar a conversa e abrir a origem só para quem participa

**Teste independente**: criar uma tarefa pelas duas formas e conferir texto, aviso e link

### Testes da história 5

- [X] T065 [P] [US5] Teste de contrato de `getTaskSummary` contra `docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml`, com 401 e 403 de serviço, em `services/tasks-api/tests/contract/test_task_summary_contract.py`
- [X] T066 [P] [US5] Teste de contrato de `publishTaskNotice` e `getMessageReference` em `services/chat-api/tests/contract/test_task_notice_contract.py`
- [X] T067 [P] [US5] Teste unitário das regras do aviso (criada pelo próprio, até 10 minutos, origem desta conversa, idempotência) em `services/chat-api/tests/unit/test_task_notice_rules.py`
- [X] T068 [US5] Testes de integração dos cenários 5.1 e 5.2 (aviso "Fulano criou a tarefa X" para todos, também sem `source`) e do N9 (tarefa alheia, antiga ou de outra conversa: 404; repetição: 200 sem duplicar), com o `tasks-api` simulado pelo contrato, em `services/chat-api/tests/integration/test_task_notice_flow.py`
- [X] T069 [US5] Testes de integração do cenário 5.3 (`getMessageReference` 404 para quem não participa e para mensagem de antes da entrada; 200 para quem participa e para quem saiu, só do que viu) e do 5.6 (`deleted` e `removed`) em `services/chat-api/tests/integration/test_message_reference.py`
- [X] T087 [P] [US5] Teste do aplicativo do cenário 5.1: a ação "Criar tarefa" abre `/tasks/new` com o texto e a origem da mensagem e, ao salvar, chama `publishTaskNotice`, em `apps/mobile/src/features/chat/__tests__/create-task-action.test.js`
- [X] T070 [P] [US5] Teste do aplicativo do cenário 5.4: sem `tasks.tasks.create` a ação não aparece, e o 403 mostra o aviso (CHAT 30.19), em `apps/mobile/src/features/chat/__tests__/create-task-permission.test.js`
- [X] T071 [P] [US5] Teste do aplicativo do `/tarefa` (abre o formulário com o texto e não envia nada) e do cenário 5.5 (`/tarefas` mostra o aviso, não envia e mantém o texto) em `apps/mobile/src/features/chat/__tests__/command-model.test.js`
- [X] T072 [US5] Teste do aplicativo do cenário 5.6: a tarefa continua e o link mostra o aviso da SPEC-031 quando a origem foi apagada ou removida (TAR 35.18 e 35.19), em `apps/mobile/src/features/tasks/__tests__/task-source-deleted.test.js`
- [X] T088 [P] [US5] Testes do cenário 5.7: o lembrete responde 404 em `getTaskSummary` (`services/tasks-api/tests/contract/test_task_summary_contract.py`), e o aplicativo não pede o aviso dele (`apps/mobile/src/features/chat/__tests__/create-task-action.test.js`)

### Implementação da história 5

- [X] T073 [P] [US5] Implementar `getTaskSummary` (token de serviço, só `id`, `title`, `createdById`, `createdAt` e `source`) em `services/tasks-api/src/tasks_api/api/routes/task_summary.py` e `services/tasks-api/src/tasks_api/application/task_summary.py`
- [X] T074 [P] [US5] Criar o cliente do `tasks-api` com o token de serviço (ADR-031) em `services/chat-api/src/chat_api/infrastructure/clients/tasks_client.py` e a porta `services/chat-api/src/chat_api/application/ports/tasks_client.py`
- [X] T075 [P] [US5] Criar o repositório de avisos (`data-model.md` `task_notices.conversation_id`, `task_notices.task_id`, `task_notices.message_id` e `task_notices.created_at`; `data-model.md` `messages.task_id` e `messages.task_title`) em `services/chat-api/src/chat_api/infrastructure/postgres_task_notice_repository.py`
- [X] T076 [US5] Implementar `publishTaskNotice` e `getMessageReference` em `services/chat-api/src/chat_api/application/task_notice_service.py` e as rotas em `services/chat-api/src/chat_api/api/routes/task_notices.py` (depende de T074 e T075)
- [X] T077 [US5] Registrar o erro `TASK_NOT_FOUND` do Chat e o 503 sem resposta do `tasks-api` em `services/chat-api/src/chat_api/api/errors.py`
- [X] T078 [P] [US5] Aplicativo: modelo do comando (`/tarefa` e reconhecimento de comando desconhecido, sem tela) em `apps/mobile/src/features/chat/command-model.js`; **o aviso visual de comando inexistente fica bloqueado até a UX/UI desenhá-lo (AGENTS.md, regra 8)**
- [X] T079 [US5] Aplicativo: ação "Criar tarefa" na mensagem, abertura do formulário `/tasks/new` com o texto e a origem, chamada de `publishTaskNotice` ao salvar em `apps/mobile/src/features/chat/components/MessageActions/` e `useTaskNotice.js`; **a bolha do aviso (`TaskNoticeBubble`) fica bloqueada até a UX/UI desenhar o aviso "Fulano criou a tarefa X"**; o restante da tarefa segue
- [X] T080 [US5] Aplicativo: `TaskSourceLink` passa a consultar `getMessageReference` e mostra "Mensagem do Chat" sem link quando a resposta é 404, em `apps/mobile/src/features/tasks/components/TaskSourceLink/index.jsx`
- [X] T081 [US5] Conferir tela por tela com os frames CHAT 30.16 a 30.20 e TAR 35.17 a 35.19 e registrar o resultado na descrição do PR; o aviso "criou a tarefa" e o de comando inexistente não têm frame e seguem como pedido à UX/UI

**Ponto de verificação**: as cinco histórias funcionam sozinhas

---

## Fase 8: Acabamento e assuntos transversais

- [ ] T082 [P] Documentar o que mudou no `services/chat-api/README.md` e no `apps/mobile/README.md` (como rodar os testes novos e o mock)
- [ ] T083 Passar o `x-sura-status` das operações novas para `IMPLEMENTADO` e conferir a versão dos três contratos contra a `dev`; resolver os conflitos de cabeçalho e de `MessageKind` com as SPEC-029 e SPEC-033 no segundo merge
- [ ] T084 [P] Rodar `ruff` e `pytest` do `chat-api` e do `tasks-api` e as verificações do aplicativo (`apps/mobile/AGENTS.md`)
- [ ] T085 Validar o [quickstart.md](quickstart.md) de ponta a ponta e anotar o resultado do SC-004 (tarefa a partir de uma mensagem em menos de 30 segundos) na descrição do PR

---

## Dependências e ordem de execução

- **Preparação → Base**: a Base bloqueia as histórias.
- **US1 e US2 (P1)**: seguem a Base, sem depender uma da outra. A US2 só liga a menção real ao push depois do merge da SPEC-028 (T041).
- **US3 (P2)**: depende da Base (filtro da thread, T010); o ajuste da SPEC-028 (T056) não bloqueia o código, porque os testes usam dados de teste.
- **US4 (P3)**: depende da Base; os PNG definitivos dependem da UX/UI.
- **US5 (P3)**: depende da Base; `getTaskSummary` (T073) antes do `publishTaskNotice` (T076); a SPEC-035 já está na `dev`.
- **Acabamento**: depois das histórias desejadas.
- Dentro de cada história: testes primeiro (devem falhar), domínio, repositório, casos de uso, rotas, aplicativo, e por fim a conferência com o Figma.

## Paralelismo

- Preparação: T002 e T003.
- Base: T006, T007, T010, T011 e T012 depois de T004.
- US1: T013 a T016, T019 e T020, T021 e T025 em paralelo.
- US5: `tasks-api` (T065, T073) e `chat-api` (T066, T067, T074, T075) em paralelo.

## Estratégia de implementação

**MVP**: Preparação, Base e a história 1 (reação), que é P1 e a que mais o canal geral usa; depois a história 2 (P1). As histórias 3 a 5 entram em incrementos, na ordem do plano: citação e thread, figurinhas, e por fim o aviso de tarefa e o `/tarefa`.

## Observações

- O Figma é conferido pelo MCP antes de escrever cada tela (T028, T040, T055, T064, T081); o que o frame não desenha não é preenchido por escolha de quem implementa.
- Faça commit a cada tarefa ou grupo lógico.
- Dúvida durante a implementação vai ao Tech Lead como proposta de ajuste do `plan.md`.
