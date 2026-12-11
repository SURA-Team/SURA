---

description: "Lista de tarefas da SPEC-027 — Indicadores de presença"
---

# Tarefas: Indicadores de presença

**Entrada**: documentos de desenho em `specs/027-indicadores-de-presenca/`

**Tarefa no Suricato**: SPEC-027. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md), o [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml) e o [ADR-050 — Presença, notificações e mensagens fixadas no Chat](../../docs/02-arquitetura/adrs/ADR-050-presenca-notificacoes-e-fixadas-no-chat.md).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada entre parênteses (por exemplo, "cenário 1.3"), e os casos de borda também; o mapa está em [Cobertura dos cenários](#cobertura-dos-cenários). Os tempos do SC-001 têm verificação manual medida (T045), com o resultado na descrição do PR.

**Organização**: as tarefas são agrupadas por história de usuário. A história 1 (P1) é o MVP; a história 2 (P3) reaproveita a assinatura da história 1.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 ou US2)
- **Marcas de espera**: "espera o merge do #209" depende do ADR-062, que decidiu o [R6 da pesquisa](research.md#r6-quando-a-permissão-de-quem-recebe-é-conferida); "espera merge da 023" depende do merge da SPEC-023 (#160); "espera DEC" (DEC-097) depende da decisão de tela e escopo do [plano](plan.md#decisões-pendentes-de-tela-e-escopo).

## Convenções de caminho

- **Chat**: código em `services/chat-api/src/chat_api/`; testes em `services/chat-api/tests/{unit,contract,integration}/`. A estrutura é a da SPEC-022 e da SPEC-024.
- **Aplicativo**: `apps/mobile/src/`.
- Rode tudo a partir da raiz do repositório.

## Dependências externas a esta lista

- **SPEC-024** (sem merge): conexão, registro em memória, canal `chat_realtime`, ticket e cliente em tempo real. Empilhada nesta branch; o PR fica em rascunho até o merge dela. É a dependência que a seção "Dependências entre specs" do `spec.md` declara para as três telas.
- **SPEC-023** (#160, sem merge): `chatPermissions` no cache de perfis e `contactRestricted` na busca. Até o merge, o filtro é testado com fixture, e o adaptador provisório falha fechado (todo colega conferido como "não foi possível conferir", portanto `hidden`).
- **ADR-062** (PR #209, Tech Lead): a permissão de quem recebe é resolvida no ticket. Até o merge, `can_contact_restricted` é sempre falso, o lado seguro. O PR não recebe merge antes do #209.
- **Frames do Chat no Figma** (UX/UI): CHAT 27.01 a 27.07, da tabela de telas da spec.

---

## Fase 1: Preparação (infraestrutura compartilhada)

**Objetivo**: a branch tem a ponta da SPEC-024 e da `dev`, o contrato conferido e as configurações da presença.

- [ ] T001 Trazer de novo a `feat/SPEC-024-mensagens-em-tempo-real` e a `dev` para esta branch, com `git merge`, e conferir que os testes do `chat-api` e do aplicativo passam (`python -m pytest services/chat-api`, `npm --prefix apps/mobile run test`)
- [ ] T002 Conferir o Contrato WebSocket do Chat já alterado ([contracts/README.md](contracts/README.md)): `npx --yes @asyncapi/cli@latest validate docs/04-contratos/websocket/chat.asyncapi.yaml` sem erro e `npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml` sem erro, em docs/04-contratos/websocket/chat.asyncapi.yaml
- [ ] T003 [P] Acrescentar a `ChatSettings` `CHAT_PRESENCE_HEARTBEAT_SECONDS` (padrão 10), `CHAT_PRESENCE_TTL_SECONDS` (30), `CHAT_PRESENCE_GRACE_SECONDS` (15) e `CHAT_PRESENCE_SWEEP_SECONDS` (5), com a regra de que a validade seja maior que o batimento ([pesquisa, R2 e R3](research.md#r2-batimento-por-instância-e-autocorreção)), em services/chat-api/src/chat_api/settings.py
- [ ] T004 [P] Documentar as variáveis novas em .env.example e infra/compose/.env.example

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: tabela, domínio, repositório, aviso, registro das assinaturas, evento e o lado do aplicativo prontos para as duas histórias.

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

### Banco

- [ ] T005 Criar a migração `chat_s027_presenca` (`revision = "20261210_chat_s027_presenca"`, `down_revision = "20261202_chat002"`; o `down_revision` é refeito no merge, T3 do mapa do G4) com a tabela `UNLOGGED` `chat_presence_connections` conforme data-model.md (`chat_presence_connections.connection_id`, `chat_presence_connections.user_id`, `chat_presence_connections.instance_id`, `chat_presence_connections.is_open`, `chat_presence_connections.expires_at`) e os dois índices, e o modelo correspondente, em services/chat-api/alembic/versions/20261210_chat_s027_presenca.py e services/chat-api/src/chat_api/infrastructure/database/models.py

### Domínio

- [ ] T006 [P] Criar `PresenceStatus` (`online`, `away`, `hidden`), a função do estado visível a quem recebe (colaborador ativo em `chat_members`, com linha válida, marcação de restrito do colega como verdadeiro, falso ou desconhecido, e `can_contact_restricted` de quem recebe, conforme a tabela "Presença de um colaborador" do data-model.md) e a validação da assinatura (`PresenceSubscribeMessage` do contrato: até 100, sem repetição, de 1 a 64 caracteres), em services/chat-api/src/chat_api/domain/presence.py
- [ ] T007 [P] Testes unitários do domínio: matriz completa do estado visível, inclusive restrito × sem permissão = `hidden`, restrito × com permissão = estado real, marcação desconhecida = `hidden` (falha fechada), inativo e desconhecido = `hidden`; assinatura com 101 itens, repetidos, vazio e tipos errados, em services/chat-api/tests/unit/test_presence.py

### Repositório e aviso

- [ ] T008 Criar as portas `PresenceRepository` (gravar aberta e dizer se o colaborador já tinha outra linha válida; regravar as conexões abertas da instância com `INSERT ... ON CONFLICT`; pôr uma linha ou todas as da instância em carência; apagar as linhas de um colaborador; varrer as vencidas devolvendo quem ficou sem linha válida; ler quem está online entre uma lista), `PresenceNotifier` e `RestrictedProfileLookup`, em services/chat-api/src/chat_api/application/ports/presence.py
- [ ] T009 Implementar o `PresenceRepository` no PostgreSQL, com a varredura por `DELETE ... WHERE connection_id IN (SELECT ... FOR UPDATE SKIP LOCKED LIMIT 1000) RETURNING user_id` ([pesquisa, R4](research.md#r4-varredura-e-aviso-da-mudança)) e o aviso na mesma transação, em services/chat-api/src/chat_api/infrastructure/postgres_presence_repository.py
- [ ] T010 Acrescentar `notify_presence(user_id, correlation_id)` (tipo `presence`, só identificadores) ao `PostgresRealtimeNotifier` e à porta `RealtimeNotifier`, em services/chat-api/src/chat_api/infrastructure/realtime/postgres_notifier.py e services/chat-api/src/chat_api/application/ports/realtime.py
- [ ] T011 Testes de integração do repositório: gravação e transição, regravação que refaz a tabela depois de `TRUNCATE` (autocorreção, D5), carência sem renovação pelo batimento, varredura concorrente de duas sessões sem apagar duas vezes (`SKIP LOCKED`), aviso só depois do commit, em services/chat-api/tests/integration/test_presence_repository.py

### Distribuição

- [ ] T012 Criar o roteador do aviso: `message` e `closeUser` seguem para a `MessageFanout` da SPEC-024 sem mudança de lógica, e `presence` vai para o `PresenceService`; teste unitário do roteamento e do tipo desconhecido ignorado, em services/chat-api/src/chat_api/application/realtime_notice_router.py e services/chat-api/tests/unit/test_realtime_notice_router.py
- [ ] T013 Acrescentar ao `RealtimeConnection` os campos conforme data-model.md, seção "Assinatura de presença" (`RealtimeConnection.can_contact_restricted`, padrão `False`, e `RealtimeConnection.presence_sent`), e ao registro o índice inverso do colaborador para as conexões que o assinam, a troca da assinatura e a limpeza ao tirar a conexão do registro; testes unitários, em services/chat-api/src/chat_api/application/ports/realtime.py, services/chat-api/src/chat_api/infrastructure/realtime/connection_registry.py e services/chat-api/tests/unit/test_realtime.py
- [ ] T014 [P] Criar o evento `presence.updated` (`eventId`, `occurredAt` = hora do envio, `data.presences`), em services/chat-api/src/chat_api/api/schemas/presence.py
- [ ] T015 [P] Teste de contrato: `presence.updated` montado pelo servidor e exemplos de `presence.subscribe` validados com JSON Schema contra `PresenceUpdatedEvent` e `PresenceSubscribeMessage` do contrato WebSocket, sem campo de data além de `occurredAt`, em services/chat-api/tests/contract/test_presence_events_contract.py
- [ ] T016 [P] Logs de presença só com quantidades e correlação, sem o colaborador nem horas de entrada ou saída ([pesquisa, R9](research.md#r9-logs-e-o-visto-por-último)): assinatura, entrega, varredura, falha do batimento, em services/chat-api/src/chat_api/infrastructure/realtime/realtime_log.py

### Aplicativo

- [ ] T017 [P] Responder a `presence.subscribe` no mock da conexão com estados fixos dos usuários do mock e permitir trocar o estado nos testes (ADR-021), em apps/mobile/src/services/chat/realtime/realtime-client.mock.js
- [ ] T018 Acrescentar ao cliente em tempo real `subscribePresence(userIds)`, que guarda a assinatura atual, envia `presence.subscribe` quando a conexão está aberta e reenvia a cada abertura, e entregar `presence.updated` aos ouvintes; testes, em apps/mobile/src/services/chat/realtime/realtime-client.js e apps/mobile/src/services/chat/realtime/__tests__/realtime-client.test.js
- [ ] T019 Criar o armazenamento em memória da presença (limpo quando a conexão sai de `open`, sem guardar hora) e o gancho `usePresence(userIds)`, que assina só na tela em foco (`useFocusEffect`), no máximo 100, e devolve "sem indicador" fora de `open` ([pesquisa, R8](research.md#r8-aplicativo)); testes, em apps/mobile/src/features/chat/presence-store.js, apps/mobile/src/features/chat/usePresence.js e apps/mobile/src/features/chat/__tests__/presence.test.js

**Ponto de verificação**: base pronta; as histórias podem começar.

---

## Fase 3: História de usuário 1 - Ver se o colega está online (Prioridade: P1) 🎯 MVP

**Objetivo**: online e ausente na conversa 1 pra 1 e na busca, atualizados sem atualizar a tela, sem "visto por último", sem indicador para inativado nem, sem a permissão, para quem tem perfil restrito.

**Teste independente**: o colega abre o aplicativo e aparece online; fecha ou manda para o segundo plano e passa a ausente em até 1 minuto.

### Testes da história 1

- [ ] T020 [P] [US1] Teste de integração do ciclo de vida: estado inicial `online` com o colega conectado (cenário 1.1); `away` sem conexão (cenário 1.2); fechamento leva a `presence.updated` com `away` depois da carência e da varredura, sem nova assinatura (cenário 1.3, tempos curtos); reconexão dentro da carência sem nenhum evento (FR-006, caso de borda de queda rápida); dois aparelhos, fechar um não muda (caso de borda); assinatura de 5 colegas devolve o estado de cada um, em services/chat-api/tests/integration/test_presence_lifecycle.py
- [ ] T021 [P] [US1] Teste de integração com **duas instâncias** do `chat-api` sobre o mesmo banco (suporte em services/chat-api/tests/support/chat_realtime.py): colega conectado na instância A, quem assina na B, recebe `online` e `away`; instância A para sem desligamento ordenado (sem batimento) e o colega passa a `away` depois da validade; desligamento ordenado de A com reconexão em B dentro da carência sem evento, em services/chat-api/tests/integration/test_presence_two_instances.py
- [ ] T022 [P] [US1] Teste de integração da inativação: `syncChatMember` com `inactive` apaga as linhas na mesma transação e quem assina recebe `hidden`; colaborador fora de `chat_members` é `hidden`; reativação leva a `away` (cenário 1.5, FR-005); um batimento logo depois da inativação, antes de a conexão fechar, não faz o colaborador reaparecer (continua `hidden` pelo `chat_members.status`); quem assina e é inativado deixa de receber presença, porque a SPEC-024 fecha a conexão dele (FR-004), em services/chat-api/tests/integration/test_presence_inactivation.py
- [ ] T023 [P] [US1] Teste do "visto por último" (cenário 1.4, FR-002, SC-002): a tabela não tem coluna de data além de `chat_presence_connections.expires_at`; a linha vencida é apagada; nenhum esquema dos contratos de Chat (OpenAPI e AsyncAPI) tem campo de última vez online; os logs de presença (capturados) não têm o identificador do colaborador, em services/chat-api/tests/integration/test_presence_no_last_seen.py
- [ ] T024 [P] [US1] **Teste de segurança do filtro** (FR-005a, caso de borda do perfil restrito, ADR-050 item 2), com fixture de `RestrictedProfileLookup`: quem assina sem `can_contact_restricted` recebe `hidden` para o colega restrito no estado inicial e **nenhum** evento quando ele conecta ou sai; com a permissão, recebe `online` e `away`; marcação que não pôde ser conferida dá `hidden`; colega não restrito aparece para os dois, em services/chat-api/tests/integration/test_presence_restricted_filter.py
- [ ] T025 [P] [US1] Teste do aplicativo para o cenário 1.4: nenhuma tela do Chat mostra hora de presença, e o armazenamento não guarda hora, em apps/mobile/src/features/chat/__tests__/presence.test.js

### Implementação da história 1

- [ ] T026 [US1] Criar o `PresenceService`: abertura (grava e avisa a transição), fechamento comum (carência), assinatura (valida, troca, estado inicial em uma leitura de `chat_members` e da tabela, marcação de restrito pelo `RestrictedProfileLookup`) e tratamento do aviso `presence` (relê o estado só se alguma conexão local assina, entrega só o que mudou para cada conexão), em services/chat-api/src/chat_api/application/presence_service.py
- [ ] T027 [US1] Ligar a presença à conexão: gravar na abertura, depois de registrar; pôr em carência sempre no `finally` do laço de recepção, inclusive quando o registro já fechou o socket (prazo, falha no envio, inativação), de forma idempotente e sem depender de `is_registered`; tratar `presence.subscribe` no laço de recepção, ignorando a inválida sem resposta, em services/chat-api/src/chat_api/api/routes/realtime.py
- [ ] T028 [US1] Montar no `RealtimeRuntime` o identificador da instância, as tarefas de batimento e de varredura, o roteador do aviso como tratador da escuta e o desligamento ordenado (linhas da instância em carência antes de fechar as conexões), em services/chat-api/src/chat_api/api/realtime_runtime.py
- [ ] T029 [US1] Na inativação, apagar as linhas e avisar a presença na mesma transação do `syncChatMember`; na reativação, só avisar, em services/chat-api/src/chat_api/application/member_sync_service.py
- [ ] T030 [US1] Criar o adaptador provisório de `RestrictedProfileLookup`, que falha fechado (marcação desconhecida para todos) até o merge da SPEC-023 (T042), e ligá-lo em services/chat-api/src/chat_api/infrastructure/clients/restricted_profile_lookup.py e services/chat-api/src/chat_api/api/dependencies.py
- [ ] T031 [US1] Fechar a conexão quando o aplicativo vai para o segundo plano (`background`, não `inactive`), sem agendar reconexão nem armar o aviso de sem conexão, e reconectar ao voltar (D4, [pesquisa, R7](research.md#r7-segundo-plano-o-aparelho-fecha-a-conexão)); testes do cliente para o cenário 1.3 (segundo plano conta como ausente), em apps/mobile/src/services/chat/realtime/realtime-client.js e apps/mobile/src/services/chat/realtime/__tests__/realtime-client.test.js
- [ ] T032 [US1] Mostrar a presença no cabeçalho da conversa 1 pra 1: "Online" e "Ausente" (CHAT 27.01 e 27.02), "Colaborador inativado" sem indicador (CHAT 27.06), "Sem internet" sem indicador com o aviso do frame (CHAT 27.07); testes dos cenários 1.1, 1.2, 1.3 (troca sem atualizar a tela), 1.5 e do estado sem conexão, em apps/mobile/src/features/chat/components/ConversationHeader/index.jsx, apps/mobile/src/app/chat/[id]/index.jsx e apps/mobile/src/features/chat/__tests__/conversation-screen.test.js
- [ ] T033 [US1] Mostrar a presença em cada resultado da busca de colegas, assinando a página exibida, e nenhum indicador para quem vem `hidden` (CHAT 27.03); testes, em apps/mobile/src/features/chat/components/ColleagueRow/index.jsx, apps/mobile/src/app/chat/new.jsx e apps/mobile/src/features/chat/__tests__/new-conversation.test.js
- [ ] T034 [US1] Conferir com o Figma, pelo MCP, as telas da história 1 contra os frames CHAT 27.01, 27.02, 27.03, 27.06 e 27.07 antes de pedir a revisão, e registrar o resultado tela por tela na descrição do PR (AGENTS.md, Spec-Driven Development, regra 8)

**Ponto de verificação**: história 1 funcional e testada, com o filtro em falha fechada até a SPEC-023 e o merge do #209.

---

## Fase 4: História de usuário 2 - Presença nos participantes de um grupo (Prioridade: P3)

**Objetivo**: presença por participante no detalhe do grupo; nenhuma no detalhe do canal.

**Teste independente**: num grupo com cinco pessoas, duas com o aplicativo aberto, o detalhe mostra essas duas como online.

### Testes da história 2

- [ ] T035 [P] [US2] Teste do aplicativo: no detalhe do grupo, cada participante mostra online ou ausente, inclusive "Você" (cenário 2.1, CHAT 27.04); no detalhe do canal, nenhum indicador, o texto do frame e nenhum `presence.subscribe` enviado (cenário 2.2, FR-005b, CHAT 27.05), em apps/mobile/src/features/chat/__tests__/group.test.js e apps/mobile/src/features/chat/__tests__/channel.test.js

### Implementação da história 2

- [ ] T036 [US2] Mostrar a presença por participante no detalhe do grupo, assinando a página de participantes exibida (CHAT 27.04), em apps/mobile/src/features/chat/components/ParticipantRow/index.jsx e apps/mobile/src/app/chat/[id]/details.jsx
- [ ] T037 [US2] No detalhe do canal, não assinar nem mostrar presença e exibir o texto do frame CHAT 27.05, em apps/mobile/src/app/chat/[id]/details.jsx
- [ ] T038 [US2] **Espera a DEC-097** (contagem "· N online" no resumo do grupo, [plano](plan.md#decisões-pendentes-de-tela-e-escopo)): aplicar a resposta no resumo do detalhe do grupo e no teste, em apps/mobile/src/app/chat/[id]/details.jsx e apps/mobile/src/features/chat/__tests__/group.test.js
- [ ] T039 [US2] Conferir com o Figma, pelo MCP, as telas da história 2 contra os frames CHAT 27.04 e 27.05 antes de pedir a revisão, e registrar o resultado tela por tela na descrição do PR

**Ponto de verificação**: histórias 1 e 2 funcionando.

---

## Fase 5: Dependências que esperam ADR ou merge

**Objetivo**: ligar o filtro do perfil restrito ao dado real.

- [ ] T040 Espera o merge do #209 (ADR-062): criar a migração `chat_s027_permissao_no_ticket` (`revision = "20261210_chat_s027_permissao_no_ticket"`, `down_revision = "20261210_chat_s027_presenca"`) com `realtime_tickets.can_contact_restricted` conforme data-model.md, e o modelo, em services/chat-api/alembic/versions/20261210_chat_s027_permissao_no_ticket.py e services/chat-api/src/chat_api/infrastructure/database/models.py
- [ ] T041 Espera o merge do #209 (ADR-062): em `createRealtimeTicket`, gravar no ticket se o `Principal` resolvido pela Auth API tem `chat.restrictedProfiles.contact` sem escopo; na abertura, passar o valor ao `RealtimeConnection`; teste de integração: ticket com e sem a permissão muda o que a conexão recebe de um colega restrito, a permissão retirada vale na conexão seguinte; e falha fecha (ADR-062, item 3): sem a Auth API, `createRealtimeTicket` responde 503 e não há conexão, e com o `Principal` sem a permissão o ticket nasce com `realtime_tickets.can_contact_restricted` falso (data-model.md), em services/chat-api/src/chat_api/application/realtime_connection_service.py, services/chat-api/src/chat_api/infrastructure/postgres_realtime_repository.py e services/chat-api/tests/integration/test_presence_viewer_permission.py
- [ ] T042 Espera merge da 023: trocar o adaptador provisório por um que lê `chatPermissions` (`chat.restrictedProfile.apply`) do cache de perfis de 60 s da SPEC-023 (ADR-045, item 6), com falha do Serviço de Usuários dando marcação desconhecida; rodar o T024 também com o adaptador real e com o mock do Serviço de Usuários, em services/chat-api/src/chat_api/infrastructure/clients/restricted_profile_lookup.py e services/chat-api/tests/integration/test_clients_against_mocks.py
- [ ] T043 Espera merge da 023: mostrar na busca o aviso do frame CHAT 27.03 ("Só quem pode conversar com estas pessoas vê se elas estão online.") quando a página tem colega com `contactRestricted`; teste, em apps/mobile/src/app/chat/new.jsx e apps/mobile/src/features/chat/__tests__/new-conversation.test.js

---

## Fase 6: Polimento e pontos transversais

- [ ] T044 [P] Documentar no README do `chat-api` a tabela `UNLOGGED`, as variáveis `CHAT_PRESENCE_*` e a exigência de conexão direta ao PostgreSQL para o `LISTEN`, sem copiar decisões, em services/chat-api/README.md
- [ ] T045 Seguir o [quickstart](quickstart.md) no ambiente local e registrar o roteiro manual na descrição do PR; para o SC-001, repetir 20 vezes os passos 2 e 4 e informar a porcentagem de trocas em até 1 minuto (meta: 95%) e os tempos do passo 14; medir o p95 do estado inicial da assinatura de 100 colegas (meta do plano: 500 ms)
- [ ] T046 Passar `x-sura-status` de `receberAssinaturaDePresenca` e `enviarPresenca` a `IMPLEMENTADO` quando o código estiver pronto, em docs/04-contratos/websocket/chat.asyncapi.yaml
- [ ] T047 Rodar `python -m ruff check services/chat-api/src services/chat-api/tests`, `python -m pytest services/chat-api`, `npm --prefix apps/mobile run lint` e `npm --prefix apps/mobile run test`, e registrar na descrição do PR as decisões D1 a D6 (Decisão / Motivo / Como desfazer), o estado do #209 (ADR-062) e da DEC da contagem e a conferência com o Figma

---

## Cobertura dos cenários

| Cenário ou requisito | Teste |
| --- | --- |
| US1 cenário 1.1 | T020, T032 |
| US1 cenário 1.2 | T020, T032 |
| US1 cenário 1.3 (inclui segundo plano) | T020, T021, T031, T032; tempos em T045 (manual) |
| US1 cenário 1.4 | T023, T025 |
| US1 cenário 1.5 | T022, T032 |
| US2 cenário 2.1 | T020 (vários colegas), T035 |
| US2 cenário 2.2 | T035 |
| FR-005a e caso de borda do perfil restrito | T007, T024, T041, T042 |
| FR-004 (só autenticados e ativos) | T022 (inativado deixa de receber); a conexão só abre com ticket de colaborador ativo (SPEC-024) |
| FR-006 e caso de borda da queda rápida | T020, T021 |
| Caso de borda dos dois aparelhos | T020 |
| CHAT 27.07 (sem conexão) | T019, T032 |
| SC-001 | T020, T021 (automatizados, tempos curtos); T045 (manual, tempos reais) |
| SC-002 | T023 |

Sem opção de ficar invisível nem "ocupado" (caso de borda): nada a implementar; o enum do contrato só tem `online`, `away` e `hidden` (T015).

## Dependências e ordem de execução

- **Fase 1** → **Fase 2** → **Fase 3 (US1)** → **Fase 4 (US2)** → **Fase 5** (quando o ADR e o merge chegarem) → **Fase 6**.
- A US2 só usa a assinatura e o gancho da Fase 2 e pode começar junto com a US1 no aplicativo (T035 a T037), mas a conferência de ponta a ponta precisa do servidor da US1.
- Dentro da Fase 2: T005 antes de T009 e T011; T006 antes de T026; T008 antes de T009 e T026; T010 e T012 antes de T028; T013 antes de T026 e T027; T018 antes de T019.
- Dentro da US1: T026 antes de T027 a T030; T020 a T024 podem ser escritos antes da implementação e falham até ela.
- T040 antes de T041; T030 antes de T042.

## Exemplos de paralelismo

```text
Fase 2: T006, T007, T014, T015, T016 e T017 juntos (arquivos diferentes).
US1, testes: T020, T021, T022, T023, T024 e T025 juntos.
US1, aplicativo: T031 junto com T026 a T029 (servidor).
```

## Estratégia de implementação

1. **MVP (US1):** Fases 1 e 2 e a Fase 3. Com o adaptador provisório, ninguém de perfil restrito tem presença; os demais funcionam de ponta a ponta.
2. **US2:** Fase 4, menos o T038 até a DEC.
3. **Merge:** só depois do merge da SPEC-024 (base), do #209 (ADR-062) e do merge da SPEC-023, com a Fase 5 feita. O PR fica em rascunho até lá.
