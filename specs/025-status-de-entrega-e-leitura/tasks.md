---

description: "Lista de tarefas da SPEC-025 — Status de envio, entrega e leitura"
---

# Tarefas: Status de envio, entrega e leitura

**Entrada**: documentos de desenho em `specs/025-status-de-entrega-e-leitura/`

**Tarefa no Suricato**: SPEC-025. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md), o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e o [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada entre parênteses (por exemplo, "cenário 2.3"), e os casos de borda também. O SC-001 e o SC-003 têm verificação manual medida (T070), com o resultado na descrição do PR. Cada história com tela tem uma tarefa de conferência com os frames do Figma (T034, T050 e T062).

**Organização**: as tarefas são agrupadas por história de usuário. A história 1 é o MVP; as histórias 2 e 3 dependem da base e da história 1 no servidor, mas podem andar em paralelo entre si.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US3)

## Marcas de espera

- **(espera o merge do #160)**: depende do código da SPEC-023 (Solicitações). Antes do merge, o teste usa o adaptador falso de `RequestStatusReader` ([pesquisa, R6](research.md#r6-leitura-escondida-em-solicitações)); a tarefa marcada é a ligação real.
- **(espera o merge do #206)**: depende do ADR-059 (retenção e expurgo do Chat).
- **#208** (revisão do ADR-019): acrescenta `MESSAGE_NOT_FOUND` (404) ao catálogo da classe Chat; as respostas 404 de `getMessageInfo` só vão para produção depois do merge.
- **(espera o merge do #209)**: depende do ADR-062 (a conexão em tempo real aceita o `confirmDelivery`, revisão do item 1 do ADR-043).
- **(DEC-085 q1)** e **(DEC-085 q2)**: dependem da resposta da DEC-085, pendente ([pesquisa, R10](research.md#r10-dec-085-contagem-no-resumo-e-quem-ainda-não-recebeu)). Se a resposta for "não", a tarefa sai da lista.

## Convenções de caminho

- **Chat**: código em `services/chat-api/src/chat_api/`; testes em `services/chat-api/tests/{unit,contract,integration}/`. A estrutura é a da SPEC-022 e da SPEC-024.
- **Aplicativo**: `apps/mobile/src/`.
- Rode tudo a partir da raiz do repositório.

## Dependências externas a esta lista

- **SPEC-024** (PR #161): mensagens, `seq`, `last_read_seq`, `markConversationRead`, conexão em tempo real, aviso entre instâncias e o `MessageBubble`. Está empilhada nesta branch (ADR-039, item 3); o PR fica em rascunho até o merge dela.
- **SPEC-023** (PR #160): `request_status` e o caso de uso de aceite. Só as tarefas marcadas esperam o merge.
- **ADR-059** (PR #206): o expurgo apaga os recibos com a mensagem. Só a tarefa marcada espera o merge.
- **ADR-062** (PR #209): a conexão em tempo real aceita o `confirmDelivery`. T029 e T032 esperam o merge; os testes de T018, T019 e T025 que exercitam a confirmação só passam depois delas.
- **DEC-085** (pendente): resumo "Lida por X de Y" e seção "Ainda não recebeu".
- **DEC-098** (pendente): legenda "Enviada · Entregue · Lida" no topo do CHAT 25.01. Recomendação: não aparece no aplicativo. Só a T034 a considera.
- **Por tela** (coluna "Depende de" do `spec.md`, conferida no [plano](plan.md#contratos-e-decisões-do-acervo)): CHAT 25.01 a 25.08 e 25.10 a 25.12 dependem só da SPEC-024; o CHAT 25.09 depende também da SPEC-023 (T059 a T061, #160).
- **Frames do Chat no Figma** (UX/UI): CHAT 25.01 a 25.12. Faltam os frames de quem ainda não recebeu e de quem saiu do grupo (spec, "Telas a desenhar").

---

## Fase 1: Preparação (infraestrutura compartilhada)

**Objetivo**: a branch tem a ponta da SPEC-024, os contratos validados e os mocks para o aplicativo andar em paralelo.

- [ ] T001 Trazer de novo a branch da SPEC-024 (`git merge origin/feat/SPEC-024-mensagens-em-tempo-real`) e a `dev`, se tiverem mudado, e conferir que existem services/chat-api/alembic/versions/20261202_chat002_mensagens.py, services/chat-api/src/chat_api/application/message_service.py e services/chat-api/src/chat_api/application/message_fanout.py e que `python -m pytest services/chat-api` passa antes de qualquer mudança
- [X] T002 Aplicar as alterações de [contracts/README.md](contracts/README.md) em docs/04-contratos/openapi/chat.openapi.yaml e docs/04-contratos/websocket/chat.asyncapi.yaml, e validar com `npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml` e `npx --yes @asyncapi/cli@latest validate docs/04-contratos/websocket/chat.asyncapi.yaml` (feito em 2026-12-10, no planejamento)
- [ ] T003 [P] Acrescentar ao mock de cliente do Chat a operação `getMessageInfo` (com os casos 200, 404 `MESSAGE_NOT_FOUND`, 409, 503 e demora para o estado de carregamento) e `deliveryStatus` nas mensagens do próprio usuário e `viewer.awaitingCounterpartAcceptance` numa conversa 1 pra 1, em apps/mobile/src/services/chat/chat-service.mock.js e apps/mobile/src/services/chat/chat-types.js
- [ ] T004 [P] Acrescentar ao mock da conexão em tempo real o recebimento de `confirmDelivery` e a emissão de `receipt.updated` (em lotes, como no contrato), em apps/mobile/src/services/chat/realtime/realtime-client.mock.js

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: tabela, domínio, repositório e aviso entre instâncias dos recibos, que as três histórias usam.

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

- [ ] T005 Criar a migração `chat_s025_recibos` (`down_revision = "20261202_chat002"`, T3 do plano) com a tabela `message_receipts` ([data-model.md](data-model.md), `message_receipts.message_id`, `message_receipts.recipient_user_id`, `message_receipts.conversation_id`, `message_receipts.delivered_at` e `message_receipts.read_at`, com a chave, o índice, o `CHECK` e o `ON DELETE CASCADE` de lá) e a coluna `conversation_participants.delivered_seq` (data-model.md, `conversation_participants.delivered_seq`, preenchida com o `last_read_seq`), em services/chat-api/alembic/versions/20261210_chat_s025_recibos.py
- [ ] T006 [P] Teste de integração da migração: sobe e desce sem erro sobre a `chat002`, preenche `delivered_seq` com o `last_read_seq` e recusa `read_at` anterior a `delivered_at`, em services/chat-api/tests/integration/test_receipts_migration.py
- [ ] T007 [P] Criar o domínio dos recibos: participantes do envio, quem conta (DEC-053 q1) e o cálculo de `sent`, `delivered` e `read` ([data-model.md](data-model.md), "Status resumido"), mais as regras de quem grava (nunca o autor, nunca canal, só depois do `joined_at`), sem banco nem HTTP, em services/chat-api/src/chat_api/domain/receipts.py
- [ ] T008 [P] Testes unitários do domínio: participante que entrou depois não aparece (cenário 2.5), quem saiu deixa de contar e quem saiu e voltou conta como quem saiu (DEC-053 q1, decisão D7), `read` só quando todos os que contam leram e `delivered` quando todos receberam (cenário 2.4, FR-008), lista vazia dá `sent`, em services/chat-api/tests/unit/test_receipts_domain.py
- [ ] T009 Acrescentar às portas `ReceiptRepository` (gravar entrega de uma mensagem, entrega até N pela marca, leitura de um intervalo, leitura no aceite, resumo por página de mensagens do autor, recibos de uma mensagem com os participantes do envio) e `RequestStatusReader`, e `notify_receipts` em `RealtimeNotifier`, em services/chat-api/src/chat_api/application/ports/repositories.py e services/chat-api/src/chat_api/application/ports/realtime.py
- [ ] T010 Implementar o repositório com `INSERT ... ON CONFLICT DO UPDATE` que só preenche o que está nulo e avança `conversation_participants.delivered_seq` ([data-model.md](data-model.md), "Gravação dos recibos"), em services/chat-api/src/chat_api/infrastructure/postgres_receipt_repository.py e services/chat-api/src/chat_api/infrastructure/postgres_unit_of_work.py
- [ ] T011 [P] Mudar `advance_read` para devolver a marca anterior e a nova (trava da linha da participação), sem mudar o comportamento da SPEC-024, em services/chat-api/src/chat_api/infrastructure/postgres_message_repository.py
- [ ] T012 [P] Gravar o `last_seq` da conversa também em `delivered_seq` ao abrir um período de participação, em services/chat-api/src/chat_api/infrastructure/postgres_conversation_repository.py
- [ ] T013 [P] Implementar `notify_receipts` com o aviso `receipts` (data-model.md, "Aviso entre instâncias") na mesma transação, em services/chat-api/src/chat_api/infrastructure/realtime/postgres_notifier.py
- [ ] T014 Implementar o adaptador provisório de `RequestStatusReader`, que responde `accepted` enquanto a coluna da SPEC-023 não existe, e o adaptador falso para os testes, em services/chat-api/src/chat_api/infrastructure/request_status_reader.py e services/chat-api/tests/conftest.py
- [ ] T015 Criar o caso de uso `ReceiptService` com a regra de gravação num lugar só: confirmar uma mensagem, entrega implícita até N por conversa, leitura de um intervalo (com `RequestStatusReader`) e aviso `receipts` quando algo mudou, com os logs `chat_receipts_recorded` e `chat_receipts_failed` ([pesquisa, R14](research.md#r14-auditoria-histórico-e-logs)), em services/chat-api/src/chat_api/application/receipt_service.py
- [ ] T016 Testes de integração do repositório e do caso de uso: idempotência (confirmação repetida não muda `delivered_at`), leitura grava `delivered_at` quando faltava, `delivered_seq` só avança, canal não grava nada (FR-004), próprio autor não grava, mensagem anterior ao `joined_at` não grava, aviso `receipts` só sai depois do commit e só quando algo mudou, em services/chat-api/tests/integration/test_receipt_repository.py

**Ponto de verificação**: base pronta; as histórias de usuário já podem começar

---

## Fase 3: História de usuário 1 - Status da mensagem na conversa 1 pra 1 (Prioridade: P1) 🎯 MVP

**Objetivo**: o autor vê enviada, entregue e lida em cada mensagem dele, atualizada sem atualizar a tela.

**Teste independente**: enviar a um colega com o aplicativo fechado e ver "enviada"; ele abre o aplicativo e passa a "entregue"; ele abre a conversa e passa a "lida".

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

- [ ] T017 [P] [US1] Teste de contrato de `deliveryStatus` em `sendMessage` (`sent`) e em `listConversationMessages` (presente só nas mensagens do próprio colaborador na conversa 1 pra 1), contra o Contrato OpenAPI de Chat, em services/chat-api/tests/contract/test_messages_contract.py (cenário 1.1)
- [ ] T018 [P] [US1] Teste de contrato de `confirmDelivery` e de `receipt.updated` contra o Contrato WebSocket do Chat, validados com JSON Schema, incluindo o limite de 100 itens, em services/chat-api/tests/contract/test_realtime_events_contract.py
- [ ] T019 [P] [US1] Teste de integração da entrega: `confirmDelivery` pela conexão de B grava a entrega e A recebe `receipt.updated` com `delivered`; `listConversations`, `getConversation` e `listConversationMessages` de B sem conexão fazem o mesmo (entrega implícita, decisão D2), e uma falha na gravação não muda a resposta; a confirmação de mensagem que B não vê é ignorada sem fechar a conexão, e as confirmações de uma conexão são tratadas em sequência, em services/chat-api/tests/integration/test_delivery_receipts.py (cenário 1.2)
- [ ] T020 [P] [US1] Teste de integração da leitura: `markConversationRead` de B passa a mensagem a `read` e A recebe o evento em tempo real; o envio de B também lê o que estava acima; o evento não vai a B nem às conexões de outros participantes, em services/chat-api/tests/integration/test_read_receipts.py (cenário 1.3, FR-006, FR-007)
- [ ] T021 [P] [US1] Teste de integração com várias não lidas: um `markConversationRead` passa todas de uma vez, num só evento por autor com até 100 itens e em vários acima disso, em services/chat-api/tests/integration/test_read_receipts.py (cenário 1.5)
- [ ] T022 [P] [US1] Teste de integração com duas instâncias do `chat-api` sobre o mesmo banco: B confirma numa instância e A, conectado na outra, recebe `receipt.updated`, em services/chat-api/tests/integration/test_receipts_two_instances.py (cenário 1.3)
- [ ] T023 [P] [US1] Teste de integração dos casos de borda: leitura num aparelho conta como lida para o colaborador mesmo com outro aparelho sem a mensagem; mensagens antigas de quem foi inativado mantêm o último status, em services/chat-api/tests/integration/test_read_receipts.py (casos de borda)
- [ ] T024 [P] [US1] Teste do aplicativo: o balão mostra o indicador de enviada, entregue e lida pelo `deliveryStatus` só nas mensagens próprias, e continua com "em envio" e "não enviada" da SPEC-024 antes da confirmação do servidor, em apps/mobile/src/features/chat/components/MessageBubble/__tests__/MessageBubble.test.jsx (cenários 1.1, 1.2, 1.3 e 1.4)
- [ ] T025 [P] [US1] Teste do aplicativo: o cliente em tempo real manda `confirmDelivery` a cada `message.created` de outro autor, mesmo sem interação, e nunca para a própria mensagem; `receipt.updated` troca o status sem recarregar; ao reconectar, a última página é recarregada (decisão D8) e o aviso de sem conexão do CHAT 25.03 aparece, em apps/mobile/src/features/chat/__tests__/useConversationMessages.receipts.test.js (cenários 1.2 e 1.3, estado offline)

### Implementação da história de usuário 1

- [ ] T026 [US1] Ligar a leitura ao avanço da marca em `mark_conversation_read` e em `send_message` (na transação da SPEC-024, depois de `advance_read`), pelo `ReceiptService`, em services/chat-api/src/chat_api/application/message_service.py
- [ ] T027 [US1] Calcular `deliveryStatus` nas mensagens do próprio colaborador em `list_conversation_messages` (uma consulta por página, data-model.md, "Status resumido") e devolver `sent` em `send_message`; gravar a entrega implícita até o maior `seq` devolvido, sem falhar a resposta, em services/chat-api/src/chat_api/application/message_service.py
- [ ] T028 [P] [US1] Gravar a entrega implícita até o `lastSeq` em `listConversations` e `getConversation`, só nas conversas 1 pra 1 e grupos com `last_seq > delivered_seq`, sem falhar a resposta (decisão D2), em services/chat-api/src/chat_api/application/conversation_queries.py
- [ ] T029 [US1] (espera o merge do #209) Tratar `{ "action": "confirmDelivery", "messageId" }` ao lado do `ping`, chamando o `ReceiptService` em segundo plano com o usuário da conexão, sem resposta e ignorando o inválido (decisão D1), em services/chat-api/src/chat_api/api/routes/realtime.py e services/chat-api/src/chat_api/application/realtime_connection_service.py
- [ ] T030 [US1] Criar a distribuição do aviso `receipts`: ler as mensagens do intervalo cujos autores têm conexão nesta instância, calcular o resumo e entregar `receipt.updated` só às conexões de cada autor, em lotes de 100, com o log `chat_realtime_receipts_fanout`; despachar o tipo novo em `on_notice`, em services/chat-api/src/chat_api/application/receipt_fanout.py e services/chat-api/src/chat_api/application/message_fanout.py
- [ ] T031 [US1] Montar `deliveryStatus` em `Message` e o evento `receipt.updated`, e ligar o `ReceiptService` e a distribuição nas dependências e no runtime em tempo real, em services/chat-api/src/chat_api/api/schemas/messages.py, services/chat-api/src/chat_api/api/dependencies.py e services/chat-api/src/chat_api/api/realtime_runtime.py
- [ ] T032 [P] [US1] (espera o merge do #209) Mandar `confirmDelivery` a cada `message.created` de outro autor e repassar `receipt.updated` às telas, em apps/mobile/src/services/chat/realtime/realtime-client.js
- [ ] T033 [US1] Mostrar o indicador de enviada, entregue e lida no balão das mensagens próprias pelo `deliveryStatus`, aplicar `receipt.updated` na lista de mensagens, recarregar a última página ao reconectar e ao voltar ao primeiro plano (decisão D8) e mostrar o texto do aviso de sem conexão do CHAT 25.03, em apps/mobile/src/features/chat/components/MessageBubble/index.jsx, apps/mobile/src/features/chat/useConversationMessages.js e apps/mobile/src/features/chat/useRealtimeStatus.js
- [ ] T034 [US1] (DEC-098: sem a legenda do topo do CHAT 25.01 até a resposta) Conferir pelo MCP do Figma, antes do código da tela e com ela pronta, os frames CHAT 25.01, 25.02 e 25.03 contra o balão e o aviso de sem conexão, e registrar o resultado, tela por tela, na descrição do PR

**Ponto de verificação**: a história 1 funciona sozinha na conversa 1 pra 1

---

## Fase 4: História de usuário 2 - Leitura por participante nos grupos (Prioridade: P2)

**Objetivo**: no grupo, o autor abre "Informações da mensagem" e vê quem recebeu e quem leu; o resumo segue a regra do grupo.

**Teste independente**: num grupo de quatro, duas pessoas leem; o autor abre as informações e vê duas como lidas e as outras como entregues ou sem entrega.

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

- [ ] T035 [P] [US2] Teste de contrato de `getMessageInfo` (200, 404 `CONVERSATION_NOT_FOUND` e `MESSAGE_NOT_FOUND`, 409, 503) contra o Contrato OpenAPI de Chat, e a entrada nova em `EXPECTED`, em services/chat-api/tests/contract/test_message_info_contract.py e services/chat-api/tests/contract/test_contract_coverage.py
- [ ] T036 [P] [US2] Teste de integração: o autor vê cada participante com entrega, leitura e hora, na ordem de [pesquisa, R8](research.md#r8-informações-da-mensagem), e quem ainda não recebeu aparece sem `deliveredAt`, em services/chat-api/tests/integration/test_message_info.py (cenário 2.1)
- [ ] T037 [P] [US2] Teste de integração: um participante lê e o autor, com conexão aberta, recebe `receipt.updated` com `recipientId` dele; `getMessageInfo` em seguida mostra a leitura, em services/chat-api/tests/integration/test_message_info.py (cenário 2.2)
- [ ] T038 [P] [US2] Teste de integração: quem não é o autor recebe 409 `CONVERSATION_ACTION_NOT_ALLOWED` ao pedir `getMessageInfo`, sem a lista, e nunca recebe `receipt.updated` de mensagem de outro, em services/chat-api/tests/integration/test_message_info.py (cenário 2.3, FR-007)
- [ ] T039 [P] [US2] Teste de integração: no grupo, o resumo é `read` só com todos os participantes do envio que continuam lidos e `delivered` quando todos receberam; com um participante que saiu antes de ler, ele aparece com `leftAt` e deixa de contar (DEC-053 q1), em services/chat-api/tests/integration/test_group_status.py (cenário 2.4, FR-008, caso de borda de quem saiu)
- [ ] T040 [P] [US2] Teste de integração: quem entrou no grupo depois da mensagem não aparece em `getMessageInfo` dela, em services/chat-api/tests/integration/test_message_info.py (cenário 2.5)
- [ ] T041 [P] [US2] Teste de desempenho de integração: `getMessageInfo` num grupo de 50 participantes com os perfis do mock de Usuários responde com p95 abaixo de 500 ms, em services/chat-api/tests/integration/test_message_info.py (SC-003)
- [ ] T042 [P] [US2] Teste do aplicativo: "Informações da mensagem" mostra o carregamento (CHAT 25.06), "Lida por" e "Entregue a" com as horas (CHAT 25.05), o erro com "Tentar de novo" (CHAT 25.10, DEC-054 q1), a lista mantida com o aviso sem conexão e o aviso sem lista (CHAT 25.11 e 25.12, DEC-054 q2), e atualiza a linha ao receber `receipt.updated`, em apps/mobile/src/features/chat/components/MessageInfo/__tests__/MessageInfo.test.jsx (cenários 2.1 e 2.2)
- [ ] T043 [P] [US2] Teste do aplicativo: a folha de ações do toque longo oferece "Informações da mensagem" só nas mensagens próprias em grupo, e não na de outra pessoa (CHAT 25.07) nem na conversa 1 pra 1, em apps/mobile/src/features/chat/components/MessageActions/__tests__/MessageActions.test.jsx (cenário 2.3)

### Implementação da história de usuário 2

- [ ] T044 [US2] Implementar `get_message_info` no `ReceiptService`: participação vigente (404), mensagem visível ao colaborador (404 `MESSAGE_NOT_FOUND`), autoria e tipo de conversa (409), recibos com os participantes do envio e perfis em lote com o cache da SPEC-022 (503 sem o Serviço de Usuários), em services/chat-api/src/chat_api/application/receipt_service.py e services/chat-api/src/chat_api/application/errors.py
- [ ] T045 [US2] Criar a rota `getMessageInfo` e o código `MESSAGE_NOT_FOUND`, com a validação de parâmetros do ADR-011, em services/chat-api/src/chat_api/api/routes/messages.py, services/chat-api/src/chat_api/api/schemas/messages.py e services/chat-api/src/chat_api/api/errors.py
- [ ] T046 [P] [US2] Acrescentar `getMessageInfo` ao cliente do Chat, em apps/mobile/src/services/chat/chat-service.api.js e apps/mobile/src/services/chat/chat-service.js
- [ ] T047 [P] [US2] Criar a folha de ações do toque longo na mensagem, com "Informações da mensagem" só nas mensagens próprias em grupo, pronta para receber as ações da SPEC-030 e da SPEC-031 (decisão D9), em apps/mobile/src/features/chat/components/MessageActions/index.jsx e apps/mobile/src/features/chat/components/MessageArea/index.jsx
- [ ] T048 [US2] Criar a tela "Informações da mensagem", com o carregamento, a lista em "Lida por" e "Entregue a", a indicação de quem saiu (`leftAt`), o erro com "Tentar de novo", os dois casos sem conexão, a atualização por `receipt.updated` e o rodapé do frame, em apps/mobile/src/app/chat/[id]/messages/[messageId]/info.jsx, apps/mobile/src/features/chat/useMessageInfo.js e apps/mobile/src/features/chat/components/MessageInfo/index.jsx
- [ ] T049 [US2] (DEC-085 q2) Acrescentar a seção "Ainda não recebeu" com os participantes sem `deliveredAt`, pelo frame que a UX/UI desenhar, com o teste no mesmo arquivo de T042, em apps/mobile/src/features/chat/components/MessageInfo/index.jsx
- [ ] T050 [US2] Conferir pelo MCP do Figma, antes do código das telas e com elas prontas, os frames CHAT 25.04, 25.05, 25.06, 25.07, 25.10, 25.11 e 25.12 contra o balão no grupo, a folha de ações e "Informações da mensagem", e registrar o resultado, tela por tela, na descrição do PR, com os frames que faltam (quem saiu e quem ainda não recebeu) como pedido à UX/UI
- [ ] T051 [US2] (DEC-085 q1) Acrescentar `readCount` e `recipientsCount` opcionais em `Message` e nos itens de `receipt.updated` (só para o autor, só no grupo) no Contrato OpenAPI de Chat e no Contrato WebSocket do Chat, com o lint, e preenchê-los a partir do resumo de T027 e T030, em docs/04-contratos/openapi/chat.openapi.yaml, docs/04-contratos/websocket/chat.asyncapi.yaml, services/chat-api/src/chat_api/application/message_service.py e services/chat-api/src/chat_api/application/receipt_fanout.py
- [ ] T052 [US2] (DEC-085 q1) Teste de integração e de contrato das contagens: Y conta só os participantes do envio que continuam (DEC-053 q1), X os que leram, ausentes na conversa 1 pra 1 e para quem não é o autor, em services/chat-api/tests/integration/test_group_status.py
- [ ] T053 [US2] (DEC-085 q1) Mostrar "Lida por X de Y · toque para ver" abaixo da mensagem própria no grupo, com o toque abrindo "Informações da mensagem" (CHAT 25.04), e o teste do aplicativo, em apps/mobile/src/features/chat/components/MessageBubble/index.jsx e apps/mobile/src/features/chat/components/MessageBubble/__tests__/MessageBubble.test.jsx

**Ponto de verificação**: as histórias 1 e 2 funcionam; no grupo, o autor vê quem leu

---

## Fase 5: História de usuário 3 - Sem leitura nos canais e em Solicitações (Prioridade: P2)

**Objetivo**: nos canais não há indicador nem recibo; em Solicitações, o autor vê só "entregue" até o aceite.

**Teste independente**: publicar num canal e não ver status; enviar uma solicitação, quem recebe a abre sem aceitar, e o autor continua com "entregue".

### Testes da história de usuário 3 (ao menos um por cenário de aceite) ⚠️

- [ ] T054 [P] [US3] Teste de integração do canal: mensagem em canal não tem `deliveryStatus` para ninguém, `confirmDelivery`, entrega implícita e leitura não gravam recibo nem mandam evento, e `getMessageInfo` responde 409, em services/chat-api/tests/integration/test_channel_without_receipts.py (cenário 3.1, FR-004, SC-002)
- [ ] T055 [P] [US3] Teste unitário e de integração com o adaptador falso de `RequestStatusReader` em `pending`: a leitura de quem recebe grava só a entrega, o autor vê `delivered` e `getMessageInfo` não traz `readAt`, em services/chat-api/tests/integration/test_request_receipts.py (cenário 3.2, FR-005)
- [ ] T056 [P] [US3] Teste de integração com o adaptador falso: ao passar a `accepted`, o gancho de aceite grava `read_at` com a hora do aceite nas mensagens até o `last_read_seq`, inclusive as anteriores ao aceite que já estavam na tela, e o autor recebe `receipt.updated` com `read` (decisão D4), em services/chat-api/tests/integration/test_request_receipts.py (cenário 3.3)
- [ ] T057 [P] [US3] Teste do aplicativo, com o mock: no canal não há indicador no balão (CHAT 25.08), e com `viewer.awaitingCounterpartAcceptance` verdadeiro o balão para em "entregue" com o aviso do CHAT 25.09, em apps/mobile/src/features/chat/components/MessageBubble/__tests__/MessageBubble.test.jsx (cenários 3.1 e 3.2)

### Implementação da história de usuário 3

- [ ] T058 [US3] Implementar `record_read_on_accept` no `ReceiptService` (leitura no aceite, data-model.md, "Gravação dos recibos") e garantir que o canal sai de todas as gravações e do `deliveryStatus`, em services/chat-api/src/chat_api/application/receipt_service.py e services/chat-api/src/chat_api/domain/receipts.py
- [ ] T059 [US3] (espera o merge do #160) Trocar o adaptador provisório pelo que lê `conversation_participants.request_status` da SPEC-023 e chamar `record_read_on_accept` no caso de uso de aceite e na transição para `accepted` pelo envio da resposta; preencher `viewer.awaitingCounterpartAcceptance` de quem enviou pelo `request_status` do colega (decisão D10), com o teste de contrato e de integração em services/chat-api/tests/integration/test_request_receipts.py; em services/chat-api/src/chat_api/application/conversation_queries.py, services/chat-api/src/chat_api/infrastructure/request_status_reader.py, services/chat-api/src/chat_api/application/conversation_request_service.py e services/chat-api/src/chat_api/application/message_service.py
- [ ] T060 [US3] (espera o merge do #160) Gravar a entrega implícita em `listConversationRequests` até a última mensagem de cada solicitação devolvida (decisão D2) e repetir T055 e T056 com o `request_status` real, de ponta a ponta, em services/chat-api/src/chat_api/application/conversation_request_queries.py e services/chat-api/tests/integration/test_request_receipts.py
- [ ] T061 [US3] (espera o merge do #160) Mostrar o aviso do CHAT 25.09 ("a leitura aparece depois que <nome> aceitar a conversa") quando `viewer.awaitingCounterpartAcceptance` é verdadeiro (decisão D10), e esconder o indicador no canal, em apps/mobile/src/features/chat/components/MessageArea/index.jsx e apps/mobile/src/features/chat/components/MessageBubble/index.jsx
- [ ] T062 [US3] Conferir pelo MCP do Figma, antes do código da tela e com ela pronta, os frames CHAT 25.08 e 25.09, e registrar o resultado, tela por tela, na descrição do PR

**Ponto de verificação**: as três histórias funcionam; a parte de Solicitações fica completa com o merge do #160

---

## Fase 6: Acabamento e itens transversais

- [ ] T063 [P] (espera o merge do #206) Teste de integração do expurgo: o `DELETE` da mensagem apaga os recibos dela na mesma transação (ADR-059, item 3), em services/chat-api/tests/integration/test_receipts_purge.py
- [ ] T064 [P] Teste de integração: mensagem apagada ou removida pela moderação não tem `deliveryStatus` nem `getMessageInfo`, quando a SPEC-031 trouxer o estado de apagada para `Message`; até lá, registrar no PR que o caso de borda é da SPEC-031, em services/chat-api/tests/integration/test_read_receipts.py (caso de borda)
- [ ] T065 [P] Teste unitário dos logs: `chat_receipts_recorded`, `chat_receipts_failed` e `chat_realtime_receipts_fanout` saem em JSON com a correlação, sem texto de mensagem nem identificador completo de conexão, em services/chat-api/tests/unit/test_receipts_logs.py
- [ ] T066 [P] Conferir que não há opção de desligar a confirmação de leitura em nenhuma tela nem no contrato (caso de borda), com a verificação manual registrada no PR
- [ ] T067 [P] Atualizar a documentação técnica do serviço com a tabela de recibos, o aviso `receipts` e a confirmação pelo WebSocket, citando a SPEC-025 sem copiar o plano, em services/chat-api/README.md
- [ ] T068 Rodar `python -m ruff check services/chat-api/src services/chat-api/tests`, `python -m pytest services/chat-api`, `npm --prefix apps/mobile run lint` e `npm --prefix apps/mobile run test`, e conferir o contrato contra o código (Definição de Pronto)
- [ ] T069 Passar `getMessageInfo`, `receberConfirmacaoDeEntrega` e `enviarRecibo` para `IMPLEMENTADO` e `sendMessage`, `listConversationMessages` e `markConversationRead` de volta para `IMPLEMENTADO`, em docs/04-contratos/openapi/chat.openapi.yaml e docs/04-contratos/websocket/chat.asyncapi.yaml
- [ ] T070 Medir no ambiente local o SC-001 (tempo até "lida" no aparelho do autor, 95% em até 3 segundos) e o SC-003 (grupo de 50, até 2 segundos), seguir o [guia de validação](quickstart.md) e registrar o resultado na descrição do PR

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: começa já. T003 e T004 destravam o aplicativo.
- **Base (Fase 2)**: depende de T001. Bloqueia todas as histórias.
- **História 1 (Fase 3)**: depende da base. É o MVP.
- **História 2 (Fase 4)**: depende da base e, no servidor, de T027 e T030 (resumo e evento). T049, T051, T052 e T053 esperam a DEC-085.
- **História 3 (Fase 5)**: depende da base e de T026. T059, T060 e T061 esperam o merge do #160.
- **Acabamento (Fase 6)**: depois das histórias. T063 espera o merge do #206.

### Dentro de cada história

- Os testes são escritos primeiro e falham antes da implementação.
- Servidor antes da tela; o aplicativo anda em paralelo com os mocks de T003 e T004.
- A conferência com o Figma (T034, T050, T062) abre os frames antes do código da tela e confere a tela pronta antes de pedir a revisão.

### Oportunidades de paralelismo

- Fase 2: T006, T007 e T008 em paralelo com T011, T012 e T013.
- História 1: T017 a T025 em paralelo; T028 e T032 em paralelo com T026 e T027.
- História 2: T035 a T043 em paralelo; T046 e T047 em paralelo com T044 e T045.
- Histórias 2 e 3 podem andar em paralelo depois da história 1 no servidor.

## Exemplo de paralelismo: história de usuário 1

```bash
# Testes juntos:
Tarefa: "T019 Teste de integração da entrega em tests/integration/test_delivery_receipts.py"
Tarefa: "T020 Teste de integração da leitura em tests/integration/test_read_receipts.py"
Tarefa: "T024 Teste do balão em MessageBubble/__tests__/MessageBubble.test.jsx"

# Servidor e aplicativo juntos:
Tarefa: "T028 Entrega implícita em conversation_queries.py"
Tarefa: "T032 confirmDelivery e receipt.updated em realtime-client.js"
```

## Estratégia de implementação

### MVP primeiro (só a história 1)

1. Fase 1 e Fase 2.
2. Fase 3: status na conversa 1 pra 1, com confirmação, entrega implícita, leitura e evento.
3. **Parar e validar**: cenários 1 a 6 do [guia de validação](quickstart.md).

### Entrega incremental

1. História 1 → validar → seguir.
2. História 2 → "Informações da mensagem" e regra do grupo; a parte da DEC-085 quando a resposta chegar.
3. História 3 → canais e Solicitações com o estado simulado; ligação real depois do #160.
4. Acabamento e medição; o PR passa a pronto para revisão só com a SPEC-024 já em `dev` ou com o rascunho mantido até o merge dela.
