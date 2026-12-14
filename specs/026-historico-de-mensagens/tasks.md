---

description: "Lista de tarefas da SPEC-026 — Histórico persistente e rolagem"
---

# Tarefas: Histórico persistente e rolagem

**Entrada**: documentos de desenho em `specs/026-historico-de-mensagens/`

**Tarefa no Suricato**: SPEC-026. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md), o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e o [ADR-042](../../docs/02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md), item 6.

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada entre parênteses (por exemplo, "cenário 2.3"). O aviso de propriedade inativada (CHAT 22.19, DEC-036 q2 e DEC-038 q1), que entra pelo plano, é tratado como cenário "2.6", e a conversa de que a pessoa saiu na lista de conversas (DEC-086 q1, também pelo plano), como cenário "2.7". A posição de leitura no aparelho (FR-007), o SC-001 e o SC-002 têm verificação manual medida, com o resultado na descrição do PR.

**Organização**: as tarefas são agrupadas por história de usuário. As histórias 1 e 2 são P1; a 3 é P2.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US3)

## Convenções de caminho

- **Chat**: código em `services/chat-api/src/chat_api/`; testes em `services/chat-api/tests/{unit,contract,integration}/`.
- **Aplicativo**: `apps/mobile/src/`.
- Rode tudo a partir da raiz do repositório.

## Marcas de espera

| Marca | O que espera | Tarefas |
| --- | --- | --- |
| **Espera o merge do #206 (ADR-059)** | Todo o código do expurgo (D7 do plano) | T052 a T056 |
| **Espera o frame da UX/UI (DEC-086)** | A linha da conversa só para leitura na lista: a DEC-086 q1 diz que a UX/UI a desenha, e nenhum frame a mostra ainda | T063 |

Já resolvidas: a revisão do ADR-019 (PR #208, com merge na `dev` em 2026-12-13, trazida para esta branch) libera T043 a T045, e a DEC-086 q1 foi decidida "sim" em 2026-12-11 ([plano](plan.md#dec-086-conversa-de-que-a-pessoa-saiu-na-lista)), o que libera T047, T062 e T064.

Os testes dessas tarefas podem ser escritos antes, com a marca da tarefa que eles cobrem.

## Dependências externas a esta lista

- **SPEC-024** (PR #161, sem merge): esta branch está empilhada na ponta dela (ADR-039, item 3). Nada além da base depende do merge: as tarefas reescrevem código da 024 (`list_page`, `facts_for`, `useConversationMessages`, `MessageArea`), e T001 traz a ponta de novo sempre que ela mudar. O PR #163 fica em rascunho até o merge do #161.
- **SPEC-023** (PR #160): a migração `chat003` também altera `conversation_participants`; quem fizer o segundo merge refaz o `down_revision` de T003 (T3 do mapa).
- **SPEC-027** (PR #164): dependência de tela declarada no spec.md. O cabeçalho da conversa e o CHAT 27.06 vêm da página da SPEC 027; a 026 não implementa presença, e T032 e T048 registram no PR o que do frame depende dela.
- **SPEC-031** (PR #168): dependência declarada no spec.md. "Mensagem apagada" e a exclusão uma a uma são dela; a janela devolve a `Message` como a 031 a definir, e o expurgo remove as versões dela pela chave estrangeira (D7 do plano). Quem fizer o segundo merge roda de novo T014 e T015 com mensagens apagadas.
- **Frames do Figma** (UX/UI): CHAT 26.01 a 26.13, 27.06 e 22.19, ligados no spec.md e conferidos no plano.

---

## Fase 1: Preparação

**Objetivo**: a branch tem a ponta da SPEC-024 e da `dev`, e o contrato já está alterado, inclusive o texto de `listConversations` (T062).

- [ ] T001 Trazer de novo, com `git merge`, a ponta de `origin/feat/SPEC-024-mensagens-em-tempo-real` e de `origin/dev`, sempre que mudarem e depois do merge do #161, e conferir que `python -m pytest services/chat-api` e `npm --prefix apps/mobile test` passam antes de começar
- [X] T002 Aplicar ao Contrato OpenAPI de Chat o que [contracts/README.md](contracts/README.md) descreve e validar com `npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml` (feito no plano, commit `d8289cf4`), em docs/04-contratos/openapi/chat.openapi.yaml
- [x] T062 Antes do código de T047 e T063, mudar o texto de `listConversations` no Contrato OpenAPI de Chat pela DEC-086 q1: as conversas cujo último período está encerrado aparecem, ordenadas e com `lastActivityAt` pela regra de D9 do plano, com o `viewer` de D3, `lastSeq` e `lastMessage` recortados e `hasUnread` falso; tirar a frase "As conversas de que ele saiu ou foi retirado não aparecem"; `x-sura-status` `AJUSTE_APROVADO`, sem campo novo; atualizar [contracts/README.md](contracts/README.md) e validar com `npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml`, em docs/04-contratos/openapi/chat.openapi.yaml

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: banco, domínio dos períodos e da janela, repositórios e mock do aplicativo prontos para as três histórias.

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

- [x] T003 Criar a migração `chat_s026_historico` (`revision = "chat_s026_historico"`, `down_revision = "20261202_chat002"`) conforme data-model.md: `conversation_participants.joined_seq` e `conversation_participants.left_seq`, com os dois `CHECK` e o preenchimento dos períodos existentes; `conversations.property_inactivated_at`, com o `CHECK` do canal de propriedade; `conversation_history.target_property_id`, com o `CHECK`, e o valor `propertyInactivated` em `ck_history_action` (recriar a restrição); o índice `ix_messages_created_at` de `messages.created_at`; e o `downgrade` que desfaz tudo, em services/chat-api/alembic/versions/20261210_chat_s026_historico.py
- [x] T004 [P] Acrescentar as colunas novas de T003 aos modelos (`ConversationParticipantModel`, `ConversationModel`, `ConversationHistoryModel`) em services/chat-api/src/chat_api/infrastructure/database/models.py
- [x] T005 [P] Teste de integração da migração: subir até `20261202_chat002`, gravar períodos e mensagens (entrada depois de mensagens, período encerrado), subir até `chat_s026_historico` e conferir `conversation_participants.joined_seq` e `conversation_participants.left_seq` preenchidos pela regra de data-model.md; descer e subir de novo, em services/chat-api/tests/integration/test_migration_s026.py
- [x] T006 [P] Acrescentar `joined_seq` e `left_seq` a `Participation` e a função pura `visible_ranges(periods)`, que devolve as faixas de `seq` visíveis de uma pessoa (data-model.md, "Mensagem visível num período"), com testes unitários (sem período, vigente, encerrado, dois períodos com intervalo, período sem mensagens), em services/chat-api/src/chat_api/domain/participation.py e services/chat-api/tests/unit/test_participation.py
- [x] T007 [P] Criar o domínio da janela ([pesquisa, R2](research.md#r2-beforeseq-e-aroundseq-em-listconversationmessages-t6)): modo (`latest`, `after`, `before`, `around`), recusa de mais de um modo com o campo da ordem `afterSeq`, `beforeSeq`, `aroundSeq`, tamanhos dos lados (`floor(limit/2)` antes e o resto a partir do `aroundSeq`) e o cálculo de `hasMore`, `hasMoreBefore` e `hasMoreAfter`, inclusive com `items` vazio, em services/chat-api/src/chat_api/domain/message_window.py
- [x] T008 [P] Testes unitários de T007: cada modo, `limit` par e ímpar, lado curto não completado, `seq` além do último e antes do primeiro, as três combinações de dois modos e a de três, em services/chat-api/tests/unit/test_message_window.py
- [x] T009 Gravar `conversation_participants.joined_seq` em `open_participation` e `conversation_participants.left_seq` em `close_participation`, lidos do `last_seq` da conversa na mesma instrução (data-model.md), e conferir que toda abertura e todo fechamento de período (`group_and_channel_service`, `member_sync_service`, `direct_conversation_service`, `member_reconciliation`) acontece depois de `lock_conversation`, acrescentando a trava onde faltar, em services/chat-api/src/chat_api/infrastructure/postgres_conversation_repository.py e services/chat-api/src/chat_api/application/
- [x] T010 Teste de integração da trava: envio de mensagem em concorrência com a remoção e com a entrada de um participante, conferindo que a mensagem fica dentro ou fora do período pelo `seq`, nunca nos dois, em services/chat-api/tests/integration/test_period_seq_bounds.py
- [x] T011 Trocar `list_page` por `list_window(conversation_id, ranges, mode, point, limit)`, que consulta pelo índice `(conversation_id, seq)` com as faixas de `visible_ranges`, pede `limit + 1` linhas em cada direção e devolve os itens em ordem crescente e se há mais antes e depois; trocar o filtro por data de `facts_for` pelas faixas, em services/chat-api/src/chat_api/infrastructure/postgres_message_repository.py e services/chat-api/src/chat_api/application/ports/repositories.py
- [x] T012 [P] Teste de integração de T011: os quatro modos sobre uma conversa com dois períodos da pessoa e mensagens fora deles, em services/chat-api/tests/integration/test_message_window_repository.py
- [x] T013 [P] Acrescentar `beforeSeq` e `aroundSeq` a `listConversationMessages` no cliente e no mock do aplicativo; o mock aplica a semântica de R2, os períodos de uma pessoa fixa de teste e devolve `hasMoreBefore` e `hasMoreAfter`; `viewer.joinedAt`, `lastReadSeq`, `leftAt` e `leftReason` nas conversas do mock, com uma conversa de que a pessoa saiu, uma de que foi removida, um canal de propriedade antiga após transferência e um canal de propriedade inativada, em apps/mobile/src/services/chat/chat-service.api.js e apps/mobile/src/services/chat/chat-service.mock.js

**Ponto de verificação**: base pronta; as histórias podem começar.

---

## Fase 3: História de usuário 1 - Abrir a conversa e rolar o histórico (Prioridade: P1) 🎯 MVP

**Objetivo**: a conversa abre nas mais recentes ou na primeira não lida e carrega as antigas em trechos, sem mover a leitura.

**Teste independente**: numa conversa com 500 mensagens, abrir e rolar até a primeira, conferindo que nenhuma falta e que a ordem se mantém (T014).

### Testes da história de usuário 1

- [x] T014 [P] [US1] Teste de integração da rolagem: 500 mensagens, abrir sem parâmetro e seguir com `beforeSeq` até `hasMoreBefore` falso, conferindo as 500, sem repetição e em ordem; `aroundSeq = lastReadSeq + 1` devolve a primeira não lida e as anteriores (cenários 1.1 a 1.4), em services/chat-api/tests/integration/test_history_scroll.py
- [x] T015 [P] [US1] Teste de contrato de `listConversationMessages`: respostas dos quatro modos, `hasMoreBefore` e `hasMoreAfter`, 400 `VALIDATION_ERROR` com `details.field` para dois modos e para `beforeSeq` ou `aroundSeq` menores que 1, contra o contrato oficial (cenários 1.1, 1.3 e 1.4), em services/chat-api/tests/contract/test_messages_window_contract.py
- [x] T016 [P] [US1] Teste de contrato de `viewer.joinedAt` e `viewer.lastReadSeq` em `getConversation` e `listConversations` (cenário 1.2), em services/chat-api/tests/contract/test_conversation_viewer_contract.py
- [x] T017 [P] [US1] Teste de integração de desempenho: conversa com 10.000 mensagens, p95 de `listConversationMessages` abaixo de 300 ms em cada modo (caso de borda "milhares de mensagens", SC-001 e SC-002 no servidor), em services/chat-api/tests/integration/test_history_performance.py
- [x] T018 [P] [US1] Teste do aplicativo: sem não lidas, abre nas mais recentes com a última no fim, depois do carregamento (CHAT 26.02); sem mensagens, estado vazio (CHAT 26.06); falha, CHAT 26.11 com "Tentar novamente" (cenário 1.1), em apps/mobile/src/features/chat/__tests__/conversation-history.test.js
- [x] T019 [P] [US1] Teste do aplicativo: com `hasUnread`, chama `aroundSeq = lastReadSeq + 1`, posiciona na primeira não lida e mostra "N mensagens não lidas" com N = `lastSeq - lastReadSeq` e as divisões por data (CHAT 26.01) (cenário 1.2), em apps/mobile/src/features/chat/__tests__/conversation-history.test.js
- [x] T020 [P] [US1] Teste do aplicativo: no topo do carregado, chama `beforeSeq` com o primeiro `seq`, acrescenta acima sem trocar os itens já mostrados e mantém `maintainVisibleContentPosition`; na falha, CHAT 26.13 com "Tentar novamente" (cenário 1.3), em apps/mobile/src/features/chat/__tests__/conversation-history.test.js
- [x] T021 [P] [US1] Teste do aplicativo: com `hasMoreBefore` falso, mostra o início da conversa (CHAT 26.04) e não chama mais nada (cenário 1.4), em apps/mobile/src/features/chat/__tests__/conversation-history.test.js
- [x] T022 [P] [US1] Teste do aplicativo: `message.created` com a pessoa lendo as antigas ou com a janela longe do fim não muda a posição, mostra "1 mensagem nova" e a ida ao fim, que recarrega as mais recentes; a recuperação de lacuna da SPEC-024 só roda com a janela no fim (cenário 1.5, CHAT 26.05), em apps/mobile/src/features/chat/__tests__/conversation-history.test.js
- [x] T023 [P] [US1] Teste do aplicativo: sem conexão, só o que já está na tela, com o aviso do CHAT 26.12, sem pedir trechos (caso de borda, DEC-017 q4), em apps/mobile/src/features/chat/__tests__/offline-and-retry.test.js

### Implementação da história de usuário 1

- [x] T024 [US1] Aceitar `beforeSeq` e `aroundSeq` em `MessagesQuery` (inteiros, mínimo 1) e recusar dois modos com `VALIDATION_ERROR` e `details.field` (ADR-011), em services/chat-api/src/chat_api/api/schemas/messages.py
- [x] T025 [US1] Usar o domínio da janela (T007) e `list_window` (T011) em `list_conversation_messages`, para quem participa hoje, e devolver `hasMore`, `hasMoreBefore` e `hasMoreAfter`, em services/chat-api/src/chat_api/application/message_service.py e services/chat-api/src/chat_api/api/routes/messages.py
- [x] T026 [US1] Acrescentar `viewer.joinedAt` e `viewer.lastReadSeq` (data-model.md, `ConversationViewer`) à lista e ao detalhe, em services/chat-api/src/chat_api/application/conversation_queries.py e services/chat-api/src/chat_api/api/schemas/conversations.py
- [x] T027 [US1] Trocar a carga única por uma janela (`items`, `hasMoreBefore`, `hasMoreAfter`): abrir pelas mais recentes ou por `aroundSeq`, carregar antes e depois, ir ao fim, contar mensagens novas fora do fim e limitar a recuperação de lacuna à janela no fim ([pesquisa, R6](research.md#r6-abrir-na-primeira-não-lida-e-manter-a-posição-us1-cenários-2-3-e-5-fr-007)), em apps/mobile/src/features/chat/useConversationMessages.js
- [x] T028 [P] [US1] Divisões por data e a posição e a contagem da divisão de não lidas, como funções puras, em apps/mobile/src/features/chat/message-model.js
- [x] T029 [US1] Trocar o `ScrollView` por `FlatList` com `maintainVisibleContentPosition`, com os estados dos CHAT 26.02, 26.03, 26.04, 26.06, 26.11 e 26.13 e o botão "N mensagens novas" do CHAT 26.05, com os componentes do Design System citados no spec.md, em apps/mobile/src/features/chat/components/MessageArea/index.jsx
- [x] T030 [US1] Abrir a conversa pelo modo certo (`hasUnread` e `viewer.lastReadSeq` do item da lista; `getConversation` antes quando a conversa é aberta por outro caminho), em apps/mobile/src/app/chat/[id]/
- [ ] T031 [US1] Verificação manual no Android e no iOS: com 500 mensagens, carregar três trechos antigos e conferir que a mensagem que estava no topo da tela continua no mesmo lugar (FR-007, cenário 1.3); resultado na descrição do PR
- [ ] T032 [US1] Conferência com o Figma pelo MCP: abrir os frames CHAT 26.01 a 26.06 e 26.11 a 26.13 antes do código de T029 e conferir a tela pronta contra eles, frame a frame; o que do cabeçalho depende da SPEC-027 (presença) fica anotado como dependência, sem implementar; resultado na descrição do PR, e divergência com regra ou contrato como pedido à UX/UI

**Ponto de verificação**: a história 1 funciona sozinha para quem participa da conversa.

---

## Fase 4: História de usuário 2 - Quem vê qual parte do histórico (Prioridade: P1)

**Objetivo**: cada pessoa vê só os próprios períodos; quem saiu, foi removido ou foi transferido lê até a saída; o aviso de propriedade inativada aparece no canal.

**Teste independente**: remover um participante de um grupo, enviar novas mensagens e conferir que ele vê o grupo só até a remoção (T033).

### Testes da história de usuário 2

- [x] T033 [P] [US2] **Teste de segurança por período (T7)**: para cada uma das três leituras e cada modo de paginação, conferir: quem nunca participou recebe 404 (cenário 2.5); período encerrado mostra até o `left_seq` e nada depois, inclusive com `afterSeq` e `aroundSeq` apontando depois da saída (cenário 2.2); dois períodos com intervalo não mostram o intervalo; quem entrou depois de mensagens antigas não as vê, inclusive no canal da propriedade na ativação e na transferência por `syncChatMember` (cenário 2.1, DEC-017 q3); `lastSeq` e `lastMessage` recortados e `hasUnread` falso para quem saiu; `sendMessage`, `markConversationRead` e `listConversationParticipants` continuam 404 para quem saiu (SC-004), em services/chat-api/tests/integration/test_history_access_by_period.py
- [x] T034 [P] [US2] Teste de contrato: `getConversation` de quem saiu (`viewer.leftAt`, `viewer.leftReason`, permissões falsas), `listConversationHistory` de quem saiu e o 404 de quem nunca participou nas três leituras (cenários 2.2 e 2.5), em services/chat-api/tests/contract/test_former_participant_contract.py
- [x] T035 [P] [US2] Teste de integração da transferência: `syncChatMember` com propriedade nova grava `conversation_history.target_property_id` no `participantDeparted` do canal antigo; `toProperty` só aparece para o próprio transferido; ele lê o canal antigo até a transferência, sem escrever (cenário 2.3), em services/chat-api/tests/integration/test_transfer_history.py
- [x] T036 [P] [US2] Teste de integração: na conversa 1 pra 1 com o colega inativado, o colaborador lê todo o histórico, com `counterpart.status` `inactive` e `readOnly` (cenário 2.4, DEC-007 q2), em services/chat-api/tests/integration/test_inactive_colleague_history.py
- [x] T037 [P] [US2] Testes unitários do histórico: `propertyInactivated` sem autor, afetado nem motivo; destino só em `participantDeparted` com `transfer` (data-model.md, `conversation_history.target_property_id`), em services/chat-api/tests/unit/test_history.py
- [x] T038 [P] [US2] **Teste do aviso CHAT 22.19** (cenário 2.6): o passo da reconciliação grava um `propertyInactivated` e `conversations.property_inactivated_at` na primeira vez que vê a propriedade inativa; a segunda passagem não grava de novo; a propriedade ativa limpa a coluna sem item; nova inativação gera item novo; o item aparece a quem participou do canal em qualquer período e não a quem nunca participou; o canal continua com o histórico legível (caso de borda de conversa só leitura); Estrutura sem resposta não grava nada e a passagem termina com código 1, em services/chat-api/tests/integration/test_property_inactivated_notice.py
- [x] T064 [P] [US2] Teste de contrato de `listConversations` com uma conversa de que a pessoa saiu e uma de que foi removida: item com `viewer.leftAt`, `viewer.leftReason`, permissões falsas e `hasUnread` falso, contra o texto de T062 (cenário 2.7), em services/chat-api/tests/contract/test_former_participant_contract.py
- [x] T039 [P] [US2] Teste do aplicativo: aviso do CHAT 26.07 quando a entrada é posterior ao começo; faixa no lugar do campo de escrever e avisos do sistema dos CHAT 26.08 (saiu) e 26.09 (removido); CHAT 26.10 com e sem `toProperty`; aviso do CHAT 22.19; nome "(inativo)" do CHAT 27.06; quem não participa mais não chama `markConversationRead` (cenários 2.1 a 2.4 e 2.6), em apps/mobile/src/features/chat/__tests__/history-access.test.js

### Implementação da história de usuário 2

- [x] T040 [US2] Acrescentar `HistoryAction.PROPERTY_INACTIVATED` e o destino da transferência a `HistoryEntry` e às regras de `validate_entry` (data-model.md, `conversation_history.target_property_id`), em services/chat-api/src/chat_api/domain/history.py
- [x] T041 [US2] Gravar o destino no `participantDeparted` com `transfer` quando `syncChatMember` muda a propriedade, em services/chat-api/src/chat_api/application/member_sync_service.py e services/chat-api/src/chat_api/infrastructure/postgres_history_repository.py
- [x] T042 [US2] Passo novo da reconciliação ([pesquisa, R4](research.md#r4-aviso-de-propriedade-inativada-chat-2219-dec-036-q2-e-dec-038-q1)): consultar `lookupPropertiesByIds` dos canais de propriedade em lotes de até 100 e, numa transação por canal, `UPDATE conversations SET property_inactivated_at = now() WHERE ... IS NULL RETURNING` (data-model.md, `conversations.property_inactivated_at`) seguido do item `propertyInactivated`; limpar a coluna quando a propriedade voltar a `active`; acrescentar as quantidades ao resumo JSON da passagem, em services/chat-api/src/chat_api/application/member_reconciliation.py e services/chat-api/src/chat_api/jobs/reconcile_members.py
- [x] T043 [US2] Ler os períodos da pessoa (vigente e encerrados) e aceitar quem participou em `list_conversation_messages`, com as faixas de todos os períodos; quem nunca participou continua com 404, em services/chat-api/src/chat_api/application/message_service.py e services/chat-api/src/chat_api/infrastructure/postgres_conversation_repository.py
- [x] T044 [US2] `getConversation` para quem não participa mais ([pesquisa, R3](research.md#r3-leitura-por-quem-saiu-ou-foi-removido-t7)): `viewer.leftAt` e `viewer.leftReason` do último período (data-model.md, `ConversationViewer.leftAt` e `ConversationViewer.leftReason`), permissões falsas, `lastSeq` igual ao `left_seq`, `lastMessage` a última visível e `hasUnread` falso, em services/chat-api/src/chat_api/application/conversation_queries.py e services/chat-api/src/chat_api/api/schemas/conversations.py
- [x] T045 [US2] `listConversationHistory` para quem participou, com os itens dos períodos dele mais os `propertyInactivated` do canal, e `toProperty` resolvido em `lookupPropertiesByIds` só quando o `subject` é quem consulta, em services/chat-api/src/chat_api/infrastructure/postgres_history_repository.py, services/chat-api/src/chat_api/application/conversation_queries.py e services/chat-api/src/chat_api/api/schemas/conversations.py
- [x] T046 [US2] Avisos do sistema (`propertyInactivated`, transferência com e sem destino), aviso do CHAT 26.07 e faixa no lugar do campo de escrever para `viewer.leftAt` (CHAT 26.08 a 26.10) e para o canal de propriedade inativa (CHAT 22.19), em apps/mobile/src/features/chat/components/ChatParts/index.jsx e apps/mobile/src/features/chat/components/Composer/
- [x] T047 [US2] Lista de conversas pela DEC-086 q1 (depois de T044 e de T062): `listConversations` traz as conversas cujo último período está encerrado, ordenadas pela data da última mensagem visível ou, sem ela, pelo `left_at` do último período (D9 do plano), com esse valor em `lastActivityAt` e no cursor, o `viewer` de T044 e `hasUnread` falso; teste de integração de que a ordem, o `lastActivityAt` e o cursor não revelam atividade posterior à saída e de que a conversa volta à regra de quem participa quando a pessoa entra de novo (cenário 2.7), em services/chat-api/src/chat_api/infrastructure/postgres_conversation_repository.py, services/chat-api/src/chat_api/application/conversation_queries.py e services/chat-api/tests/integration/test_former_conversations_in_list.py
- [ ] T063 [US2] **Espera o frame da UX/UI (DEC-086).** Linha da conversa com a marca de só leitura quando o item traz `viewer.leftAt`, aberta pelo mesmo caminho de T030, com o teste do aplicativo (linha marcada, abre a conversa com a faixa do CHAT 26.08, 26.09 ou 26.10) e o mock de T013 trazendo as conversas de que a pessoa saiu na lista (cenário 2.7), em apps/mobile/src/features/chat/components/ConversationRow/ e apps/mobile/src/features/chat/__tests__/conversation-list.test.js
- [ ] T048 [US2] Conferência com o Figma pelo MCP: abrir os frames CHAT 26.07 a 26.10, 27.06 (da página da SPEC 027) e 22.19 antes do código de T046, e o frame da linha da lista (DEC-086) antes do código de T063, e conferir a tela pronta contra eles; o que do 27.06 depende da SPEC-027 (presença) fica anotado como dependência; resultado na descrição do PR

**Ponto de verificação**: as histórias 1 e 2 funcionam; nenhuma leitura passa dos períodos da pessoa.

---

## Fase 5: História de usuário 3 - Guarda por 5 anos e exclusão automática (Prioridade: P2)

**Objetivo**: mensagens com mais de 5 anos somem por uma rotina diária; não há exclusão em massa.

**Teste independente**: com uma mensagem de mais de 5 anos no banco de teste, rodar a rotina e conferir que ela deixou de existir (T050). O anexo é da SPEC-029: aqui, uma extensão de teste faz o papel dele.

### Testes da história de usuário 3

- [x] T049 [P] [US3] Testes unitários: leitura de `CHAT_MESSAGE_RETENTION_MONTHS` (ausente usa 60; 0, negativo e texto impedem a rotina) e de `CHAT_MESSAGE_PURGE_BATCH_SIZE`; caso de uso do expurgo com repositório falso (resumo, código de saída na falha de um lote), em services/chat-api/tests/unit/test_message_purge.py
- [x] T050 [P] [US3] Teste de integração: mensagem com `created_at` de 61 meses some e a de 59 fica (cenário 3.1); depois, `listConversationMessages` e a prévia da lista não a devolvem (cenário 3.2); vários lotes; duas execuções ao mesmo tempo sem erro nem duplicidade; a extensão de teste recebe os ids na mesma transação, e a falha dela desfaz o lote; a linha JSON não traz identificador de mensagem nem de conversa, em services/chat-api/tests/integration/test_message_purge_postgres.py
- [x] T051 [P] [US3] Teste de contrato: nenhuma operação do Contrato OpenAPI de Chat nem rota do `chat-api` apaga várias mensagens ou as mensagens de um autor (cenário 3.3, FR-005), em services/chat-api/tests/contract/test_no_bulk_message_delete_contract.py

### Implementação da história de usuário 3

- [x] T052 [US3] **Espera o merge do #206 (ADR-059).** `CHAT_MESSAGE_RETENTION_MONTHS` (padrão 60, mínimo 1) e `CHAT_MESSAGE_PURGE_BATCH_SIZE` (padrão 500) em `ChatSettings`, documentadas em .env.example e infra/compose/.env.example, em services/chat-api/src/chat_api/settings.py
- [x] T053 [US3] **Espera o merge do #206 (ADR-059).** Porta `MessagePurgeExtension` (`before_delete(repos, message_ids)`) e a seleção e exclusão de um lote (`created_at < corte ORDER BY created_at LIMIT n FOR UPDATE SKIP LOCKED`, depois `DELETE`), em services/chat-api/src/chat_api/application/ports/message_purge.py e services/chat-api/src/chat_api/infrastructure/postgres_message_repository.py
- [x] T054 [US3] **Espera o merge do #206 (ADR-059).** Caso de uso do expurgo ([pesquisa, R7](research.md#r7-expurgo-diário-dos-5-anos-t8-adr-059)): um lote por transação, extensões antes do `DELETE`, até não sobrar nenhuma; resumo com corte, prazo, quantidade, lotes e duração, em services/chat-api/src/chat_api/application/message_purge.py
- [x] T055 [US3] **Espera o merge do #206 (ADR-059).** Rotina `python -m chat_api.jobs.purge_expired_messages`, com a lista de extensões vazia, uma linha JSON de log técnico por execução (ADR-008, ADR-059 item 7) e código de saída 1 na falha, em services/chat-api/src/chat_api/jobs/purge_expired_messages.py
- [x] T056 [US3] **Espera o merge do #206 (ADR-059).** Serviço `chat-message-purge` no Compose, num laço como o `chat-member-reconciliation`, com `CHAT_MESSAGE_PURGE_INTERVAL_SECONDS` (padrão 86400, só no Compose) e as variáveis do `chat-api`, em infra/compose/docker-compose.yml

**Ponto de verificação**: as três histórias funcionam.

---

## Fase 6: Acabamento e assuntos transversais

- [x] T057 [P] Documentar a rotina de expurgo, o agendamento diário que ela precisa na nuvem (SC-003; fora do repositório até haver Terraform), o passo da propriedade na reconciliação e as variáveis novas, citando o ADR-059, em services/chat-api/README.md
- [x] T058 Voltar `x-sura-status` de `getConversation`, `listConversationMessages`, `listConversationHistory` e `listConversations` a `IMPLEMENTADO` quando o código delas estiver na branch, tirar dos textos a nota "A SPEC-026 ainda não está implementada", validar com o Redocly e conferir services/chat-api/tests/contract/test_contract_coverage.py, em docs/04-contratos/openapi/chat.openapi.yaml
- [ ] T059 Rodar `python -m ruff check services/chat-api/src services/chat-api/tests`, `python -m pytest services/chat-api`, `npm --prefix apps/mobile run lint`, `npm --prefix apps/mobile test` e `npx tsc --noEmit` em apps/mobile, com tudo verde
- [ ] T060 Medir o SC-001 e o SC-002 no aparelho, conforme o [guia de validação](quickstart.md), e registrar os números na descrição do PR
- [ ] T061 Percorrer os cenários de ponta a ponta do [guia de validação](quickstart.md) e registrar o resultado na descrição do PR, com as decisões D1 a D9 do plano no formato Decisão / Motivo / Como desfazer e a lista das dependências (#206 e o frame da linha da lista)

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências.
- **Base (Fase 2)**: depende da Preparação; bloqueia as histórias.
- **US1 (Fase 3)**: depende da Base; não depende de marca de espera.
- **US2 (Fase 4)**: depende da Base. Tudo segue já, exceto T063, que espera o frame da UX/UI; T047 vem depois de T044 e de T062.
- **US3 (Fase 5)**: depende da Base (índice de T003); T052 a T056 esperam o merge do #206.
- **Acabamento (Fase 6)**: depois das histórias desejadas.

### Dentro de cada história

- Testes antes da implementação, falhando.
- Domínio (T006, T007, T040) antes dos casos de uso; casos de uso antes das rotas e das telas.
- O mock do aplicativo (T013) libera as telas antes do servidor.

### Oportunidades de paralelismo

- Na Base: T004, T005, T006, T007, T008, T012 e T013.
- Na US1: os testes T014 a T023 e, depois, o servidor (T024 a T026) em paralelo com o aplicativo (T027 a T030).
- Na US2: os testes T033 a T039 e T064; o servidor e o aplicativo (T046) em paralelo.
- A US3 é independente da US1 e da US2 depois da Base.

---

## Exemplo de paralelismo: história de usuário 1

```bash
Tarefa: "T014 Teste de integração da rolagem em services/chat-api/tests/integration/test_history_scroll.py"
Tarefa: "T015 Teste de contrato dos modos em services/chat-api/tests/contract/test_messages_window_contract.py"
Tarefa: "T018 a T022 Testes do aplicativo em apps/mobile/src/features/chat/__tests__/conversation-history.test.js"
```

## Exemplo de paralelismo: história de usuário 2

```bash
Tarefa: "T033 Teste de segurança por período em services/chat-api/tests/integration/test_history_access_by_period.py"
Tarefa: "T038 Teste do aviso CHAT 22.19 em services/chat-api/tests/integration/test_property_inactivated_notice.py"
Tarefa: "T039 Testes do aplicativo em apps/mobile/src/features/chat/__tests__/history-access.test.js"
```

---

## Estratégia de implementação

### MVP primeiro (história 1)

1. Fases 1 e 2.
2. Fase 3: quem participa abre e rola o histórico.
3. Parar e validar T014 e T031.

### Entrega incremental

1. Base → US1 (MVP).
2. US2 completa (transferência, aviso 22.19, leitura por quem participou, T033 completo e a lista da DEC-086); a linha da lista (T063) quando a UX/UI entregar o frame.
3. US3 depois do merge do #206.

## Cobertura dos cenários de aceite

| Cenário | Testes |
| --- | --- |
| 1.1 | T014, T015, T018 |
| 1.2 | T014, T016, T019 |
| 1.3 | T014, T015, T020, T031 (manual) |
| 1.4 | T014, T015, T021 |
| 1.5 | T022 |
| 2.1 | T033, T039 |
| 2.2 | T033, T034, T039 |
| 2.3 | T035, T039 |
| 2.4 | T036, T039 |
| 2.5 | T033, T034 |
| 2.6 (CHAT 22.19, pelo plano) | T037, T038, T039 |
| 2.7 (conversa de que a pessoa saiu na lista, DEC-086, pelo plano) | T047, T064, T063 |
| 3.1 | T050 |
| 3.2 | T050 |
| 3.3 | T051 |
| Casos de borda: milhares de mensagens; sem conexão; conversa só leitura | T017; T023; T036 e T038 |

Os casos de borda "mensagem apagada pelo autor", "solicitação excluída" e "conversa só leitura por perfil restrito" são testados nas specs donas (SPEC-031 e SPEC-023): esta spec não muda o que elas entregam. Depois do merge da 031, T014 e T015 rodam de novo com mensagens apagadas na janela.

## Observações

- Tarefas [P] = arquivos diferentes, sem dependências.
- Commit a cada tarefa ou grupo lógico, pela skill `sura-commit`.
- Nada do Chat fica guardado no aparelho (DEC-017 q4).
