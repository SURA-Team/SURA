# Pesquisa: Notificações e silenciar conversa

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Fase 0 do plano. Cada item traz a decisão, o motivo e as alternativas. As decisões novas estão marcadas "Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10)" no [plano](plan.md#decisões-técnicas), com o motivo e o como desfazer; as que vêm do mapa de contrato do Chat (T2, T3, T10+T11, T12) estão listadas lá.

Fontes: [ADR-060 — Push do aplicativo por FCM e APNs](../../docs/02-arquitetura/adrs/ADR-060-push-do-aplicativo-por-fcm-e-apns.md) (PR #206, sem merge; o link resolve depois do merge), [ADR-050 — Presença, notificações e mensagens fixadas no Chat](../../docs/02-arquitetura/adrs/ADR-050-presenca-notificacoes-e-fixadas-no-chat.md), [ADR-005](../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), [ADR-031](../../docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md), o [plano da SPEC-024](../024-mensagens-em-tempo-real/plan.md), o plano da SPEC-026 (PR #163) e o modelo de dados da SPEC-023 (PR #160).

## R1. Onde e quando sai o push de mensagem

- **Decisão (D1):** depois do commit de `sendMessage`, a instância do `chat-api` que gravou a mensagem agenda o envio do push numa tarefa em segundo plano, fora da resposta ao autor. A tarefa calcula os destinatários (R2), monta o conteúdo (R3) e chama o emissor (R5). Não há fila, nem tabela de saída, nem nova tentativa: o push que falha fica perdido, e a mensagem continua no contador e no histórico (ADR-060, item 8).
- **Motivo:** o aviso `pg_notify` da SPEC-024 chega a todas as instâncias, e só uma deve mandar o push; a instância que gravou já tem a mensagem, o autor e o resultado do envio (o `request_effect` da SPEC-023 e as menções da SPEC-030). A resposta ao autor não espera o FCM nem o APNs (SC-001 da SPEC-024).
- **Alternativas:** mandar o push a partir da escuta `LISTEN` (exigiria eleger uma instância por aviso); fila ou tabela de saída (mensageria fora do HLD, seção 5.4, e o ADR-060 dispensa a nova tentativa); enviar antes de responder (o canal geral seguraria a resposta).
- **Risco aceito:** a instância que cai entre o commit e o envio perde o push daquela mensagem. O contador e o `message.created` cobrem quem abre o aplicativo.

## R2. Quem recebe o push de mensagem

- **Decisão (T12, D12):** uma função de domínio sem banco (`decide_message_push`) recebe, para cada participante vigente da conversa menos o autor: se está silenciado no `created_at` da mensagem (R7), se foi mencionado, se a mensagem usa @todos, o efeito da SPEC-023 para ele (`none`, `requestOpened` ou `requestQuiet`) e a quantidade de não lidas depois da mensagem. Ela devolve o push ou nada:

  | Situação de quem recebe | Push |
  | --- | --- |
  | `requestQuiet` (solicitação já aberta ou arquivada) | Nenhum (DEC-015 q3 e q6) |
  | `requestOpened` | Solicitação (R3), mesmo silenciada |
  | Mencionado (@pessoa) | Menção, mesmo silenciada (DEC-006 q3) |
  | @todos | @todos, mesmo silenciada (DEC-018 q1) |
  | Silenciada, sem menção nem @todos | Nenhum |
  | Demais | Mensagem comum |

  Só recebe quem está ativo no Chat (`chat_members`) e tem registro de aparelho não vencido (R4). O autor nunca recebe (caso de borda "mensagem do próprio colaborador de outro aparelho").
- **Conversa aberta:** o servidor manda o push mesmo que a conversa esteja aberta no aparelho; o aplicativo em primeiro plano não o mostra para a conversa aberta (T12; R11). O sistema do celular já entrega o push ao aplicativo em primeiro plano.
- **Menção e @todos (C6):** a SPEC-030 é dona da menção e do @todos (DEC-008 q1). Esta spec define as entradas da função (`mentioned_user_ids`, `mentions_everyone`), com padrão vazio, e testa a regra com dados de teste; a SPEC-030 preenche os dois a partir da mensagem e faz o teste de ponta a ponta (precedente DEC-027 q3).
- **Solicitações (FR-006, história 4):** o `request_effect` é calculado pela SPEC-023 no envio, por destinatário, e devolvido pelo caso de uso ([modelo de dados da SPEC-023](../023-solicitacoes-e-perfil-restrito/data-model.md#efeito-do-envio-para-o-push-request_effect), PR #160). Esta spec lê o efeito com padrão `none`, testa a regra com dados de teste e liga o efeito real depois do merge do #160.
- **Alternativa:** suprimir no servidor quando a conversa está aberta, o que dependeria da presença por conversa da SPEC-027 (T12 do mapa).

## R3. Conteúdo, agrupamento e som

- **Decisão (D2):** os textos são os dos frames CHAT 28.03 e 28.04, conferidos no Figma em 2026-12-10. `n` é a quantidade de não lidas da conversa para quem recebe, depois da mensagem.

  | Caso | Título | Texto |
  | --- | --- | --- |
  | Comum, 1 pra 1, `n = 1` | Nome de quem enviou | Nova mensagem |
  | Comum, grupo ou canal, `n = 1` | "Remetente em Nome da conversa" (DEC-017 q5) | Nova mensagem |
  | Comum, `n > 1` | 1 pra 1: nome de quem enviou; grupo ou canal: nome da conversa | "`n` novas mensagens" |
  | Menção | "Remetente mencionou você" | "em Nome da conversa" (1 pra 1: "Nova mensagem") |
  | @todos | "Remetente em Nome da conversa" | "@todos · Nova mensagem" |
  | Solicitação (`requestOpened`) | Nova solicitação de conversa | "Remetente quer conversar com você" (Esclarecimentos de 2026-12-09) |

- **Nome da conversa:** do grupo e do canal manual, o nome gravado; do canal da propriedade, o nome da propriedade por `lookupPropertiesByIds` (o Chat já é consumidor); do canal geral, "Rede Andrade — Geral", a mesma constante do aplicativo (`GENERAL_CHANNEL_NAME`), que passa a existir também no domínio do `chat-api`. Sem resposta de Estrutura Organizacional, o push do canal da propriedade sai com o título de 1 pra 1 (só o remetente), sem atrasar o envio.
- **Nada do conteúdo:** o push nunca leva o texto da mensagem, o nome de anexo nem prévia de link (FR-003, ADR-060 item 6). Os dados do push levam só `type: chat.message`, `conversationId` e `seq`.
- **Agrupamento e som (caso de borda, decisão da PO de 2026-11-26):** o push comum de uma conversa substitui o anterior no celular (Android `tag` e iOS `apns-collapse-id` iguais a `chat:<conversationId>`) e fica no mesmo grupo (iOS `thread-id` e grupo do Android iguais ao `conversationId`). Só toca som quando `n = 1`, isto é, na primeira não lida; com `n > 1`, o push substitui o anterior em silêncio (canal Android `chat-silent`, sem `sound` no APNs). Menção, @todos e solicitação usam uma `tag` própria (`chat:<conversationId>:<seq>`), não são substituídos pelo push comum seguinte e tocam som.
- **Alternativas:** um push por mensagem com som (contraria a decisão da PO); guardar o horário do último push por pessoa e conversa (estado novo, sem ganho sobre `n`, que já está no banco).

## R4. Registro do aparelho

- **Decisão (D3; ADR-060, itens 4 e 5):** tabela `push_devices` no `sura_chat`, com operações `registerPushDevice` (`PUT /chat/push-device`) e `removePushDevice` (`POST /chat/push-device/remove`).
  - O aplicativo envia o mesmo `deviceIdentifier` do login (ADR-005), a plataforma e o token nativo de push. O serviço guarda o SHA-256 do `deviceIdentifier` (`device_key`), não o valor.
  - Um registro por `device_key` e um por token de push (pela unicidade do SHA-256 do token, `push_token_hash`, porque o token pode passar do limite do índice do PostgreSQL): o novo registro do mesmo aparelho substitui o anterior, inclusive de outra pessoa (ADR-060, item 5), e o mesmo token vindo de outro aparelho apaga o registro antigo.
  - `expires_at` = última chamada + 7 dias. O aplicativo chama depois do login, a cada abertura e na troca do token; o envio ignora registro vencido.
  - O registro exige colaborador ativo no Chat (409 `CONVERSATION_ACTION_NOT_ALLOWED`, como `createRealtimeTicket`).
  - A remoção só apaga o registro do próprio colaborador e responde 204 sempre, sem revelar se existe.
  - O identificador vai no corpo, nunca no caminho, para não ficar em log de acesso.
- **Motivo:** o access token só traz `sub`, `sessionId` e `roles`; o `deviceIdentifier` não está nele, e o ADR-060 liga o registro ao aparelho, não à sessão (a sessão de 30 minutos acabaria com o push com o aplicativo fechado).
- **Risco aceito:** quem conhece o `deviceIdentifier` de outra pessoa pode registrar o próprio token no lugar do dela, que deixa de receber push até a próxima abertura do aplicativo, quando o registro volta. O identificador é aleatório e fica no armazenamento seguro do aparelho. A revogação de dispositivo e a troca de senha no ADR-005 não avisam o Chat (risco residual do ADR-060).
- **Alternativas:** ligar à sessão (contraria o ADR-060); exigir o `deviceIdentifier` no token (muda a Auth API sem necessidade); `PUT /chat/push-devices/{deviceIdentifier}` (o identificador iria para o log de acesso).

## R5. Emissores FCM e APNs

- **Decisão (D8; ADR-060, itens 1 e 7):** porta `PushSender` com três adaptadores:
  - **FCM** (API HTTP v1, `POST https://fcm.googleapis.com/v1/projects/<projeto>/messages:send`, um pedido por token), com o token de acesso OAuth obtido pela asserção JWT da conta de serviço, assinada em RS256 com `cryptography` e trocada em `https://oauth2.googleapis.com/token`, guardado até 5 minutos antes de vencer;
  - **APNs** (HTTP/2, `https://api.push.apple.com` ou `api.sandbox.push.apple.com` por configuração), com o token do provedor assinado em ES256 com a chave `.p8`, renovado a cada 50 minutos;
  - **Simulado**, que guarda os pushes em memória e escreve no log só o tipo, a conversa e o resumo do token. É o único em `local` e `test`, por configuração (ADR-060, item 7).
- **Dependências:** `httpx[http2]` (acrescenta o `h2`), porque o APNs só aceita HTTP/2. A assinatura usa o `cryptography`, que já vem pelo `sura-common`. Sem SDK do Firebase.
- **Credenciais:** `CHAT_PUSH_FCM_PROJECT_ID`, `CHAT_PUSH_FCM_CREDENTIALS` (JSON da conta de serviço), `CHAT_PUSH_APNS_KEY`, `CHAT_PUSH_APNS_KEY_ID`, `CHAT_PUSH_APNS_TEAM_ID`, `CHAT_PUSH_APNS_TOPIC` (identificador do app iOS) e `CHAT_PUSH_APNS_ENVIRONMENT` (`production` ou `sandbox`), vindas do gerenciador de segredos de cada ambiente, separadas entre produção e não produção (ADR-004). Fora de `local` e `test`, sem as credenciais de uma plataforma, o envio a ela fica desligado, com um aviso no log na subida; o resto do Chat funciona (ADR-060, consequências). As contas do fornecedor estão `PENDENTE`.
- **Token recusado:** FCM `UNREGISTERED` (404) ou `INVALID_ARGUMENT` no token; APNs 410, `BadDeviceToken` ou `DeviceTokenNotForTopic` (400): o registro é apagado (ADR-060, item 5). Falha temporária (5xx, 429, rede): não repete no push de mensagem (R1); na operação interna, responde 503 (R6).
- **Limites:** até `CHAT_PUSH_CONCURRENCY` (padrão 20) envios simultâneos por instância, com timeout de `CHAT_PUSH_TIMEOUT_SECONDS` (padrão 5) por envio.
- **Alternativas:** SDK `firebase-admin` (dependência grande para um pedido HTTP); serviço de push do Expo (rejeitado no ADR-060).

## R6. Operação interna de envio

- **Decisão (D7; ADR-060, itens 3 e 8; T4 do mapa-G5):** `sendPushNotification`, `POST /api/v1/chat/push-notifications`, com tag `Interno`, `security: serviceToken` e `x-sura-consumidor: [tarefas]`. O formato fechado está no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e resumido em [contracts/README.md](contracts/README.md):
  - **entrada** (`PushNotificationInput`): `notificationId` (UUID de quem chama), `recipientUserId`, `kind` (com o prefixo do serviço: `tasks.` para `tarefas`), `title` (até 100), `body` opcional (até 200), `target` (`screen` e `params` só com identificadores, até 5) e, opcionais, `threadKey` e `silent`;
  - **resposta 200** (`PushNotificationResult`): `outcome` `sent`, `noDevice` ou `recipientUnavailable`, `devicesCount` e `repeated`;
  - **erros:** 400 `VALIDATION_ERROR` (inclusive prefixo de `kind` de outro serviço), 401 `AUTH_ACCESS_TOKEN_FAILED`, 403 `FORBIDDEN` e 503 `SERVICE_UNAVAILABLE` (fornecedor sem resposta ou envio desligado no ambiente), sem código novo no ADR-019.
- **Idempotência:** tabela `push_notification_requests` com chave (`caller`, `notification_id`). A linha nasce como `pending` antes do envio (`INSERT … ON CONFLICT DO NOTHING`); a segunda chamada com a mesma chave devolve o resultado gravado com `repeated: true`, sem enviar de novo; uma chamada concorrente que encontra `pending` responde 503, sem mexer na linha, e a nova tentativa recebe o resultado gravado. No 503 da própria chamada (fornecedor sem resposta), a linha é apagada, para a nova tentativa enviar. As linhas saem depois de 7 dias (R10). Título e texto não são guardados.
- **Síncrona:** a resposta sai depois do envio ao fornecedor, porque quem chama guarda o aviso e decide a nova tentativa (ADR-060, item 8). Com poucos aparelhos por pessoa e timeout de 5 segundos, cabe no SC-002 da SPEC-037 (10 s).
- **Sem regra do Chat:** o silêncio das conversas não vale (FR-009 da SPEC-037). Vale a situação do destinatário: inativo ou desconhecido no Chat é `recipientUnavailable` (ADR-060, item 5).
- **Por que o prefixo de `kind`:** impede que outro serviço mande um push que o aplicativo trate como do Chat (`chat.`), sem tabela de tipos a manter aqui; cada consumidora define os próprios tipos.
- **Exposição:** a rota nunca passa pelo gateway (ADR-031); o gateway local responde 404 para ela, como para `syncChatMember`.
- **Consumidor:** o identificador `tarefas` ainda não está em `ServiceIdentifier` do contrato de Autenticação e Acessos; entra no PR que cadastra o `tasks-api` como chamador (SPEC-035 ou SPEC-037), conforme o ADR-031. A SPEC-040 entra em `x-sura-consumidor` quando for planejada.
- **Alternativas:** 202 com envio em segundo plano (quem chama não saberia da falha para repetir); tabela de tipos de aviso no Chat (acopla o Chat a Tarefas).

## R7. Silêncio

- **Decisão (D4):** tabela `conversation_mutes`, uma linha por período de participação (`participant_id`, chave estrangeira para `conversation_participants.id` com `ON DELETE CASCADE`), com `duration` (`eightHours`, `oneWeek`, `always`), `muted_until` (nulo em `always`) e `muted_at`. Operações `muteConversation` (`PUT …/mute`, 200 com `ConversationMute`) e `unmuteConversation` (`DELETE …/mute`, 204). O prazo é contado pelo relógio do servidor no pedido. A linha vencida não é apagada por rotina: a consulta só considera `duration = 'always' OR muted_until > now()`, e o próximo silêncio a substitui (`INSERT … ON CONFLICT (participant_id) DO UPDATE`).
- **Motivo:** o silêncio pertence à participação: quem sai e volta à conversa começa sem silêncio, sem código de limpeza na saída (que já é alterada pela SPEC-026 e pela SPEC-023). Tabela própria evita mexer no modelo `ConversationParticipantModel`, também alterado pelas SPEC-023 e 026.
- **Alternativas:** colunas em `conversation_participants` (três specs alterando as mesmas linhas); valor `infinity` no `timestamptz` (o `psycopg` não converte para `datetime`); rotina de expiração (desnecessária).

## R8. Contador e total

- **Decisão (T12, D5):**
  - `unreadCount` = `conversations.last_seq − conversation_participants.last_read_seq` do período vigente, em `ConversationSummary` e `Conversation`, calculado na mesma consulta que já monta `hasUnread`. A própria mensagem enviada já avança o `last_read_seq` do autor (SPEC-024, `sendMessage`). Para quem não participa mais (SPEC-026), 0, com `hasUnread` falso.
  - `unreadTotal` em `getChatUnreadSummary` (`GET /chat/unread-summary`) = soma de `unreadCount` das participações vigentes, sem as silenciadas (R7) e sem as conversas em Solicitações (`request_status` diferente de `accepted`, coluna da SPEC-023). Até o merge do #160, a condição de Solicitações não existe, e todas as conversas 1 pra 1 contam.
  - O contador de Solicitações (CHAT 28.01, aba "Solicitações") é o `pendingCount` de `getConversationRequestsSummary`, da SPEC-023; esta spec não o duplica.
- **Motivo:** uma conta só no servidor, igual à divisão "N mensagens não lidas" da SPEC-026 (D4 dela). O total precisa de todas as conversas, e a lista é paginada: por isso a rota própria, aditiva.
- **Alternativas:** `unreadTotal` dentro da resposta de `listConversations` (vem só na primeira página e mistura paginação com resumo); somar no aplicativo (só veria as conversas carregadas).

## R9. Evento aos aparelhos da própria pessoa

- **Decisão (T2, D6):** evento `notificationState.updated` no Contrato WebSocket do Chat, com `conversationId`, `unreadCount`, `lastReadSeq`, `mute` e `unreadTotal`. Sai quando `markConversationRead` avança a marca e em `muteConversation` e `unmuteConversation`: a mesma transação manda `pg_notify('chat_realtime', {type: 'notificationState', userId, conversationId, correlationId})`, e cada instância que tem conexões do usuário calcula o estado e o entrega só a elas, pelo `ConnectionRegistry` da SPEC-024.
- **A mensagem nova não gera o evento:** o aparelho soma ao contador e ao total ao receber `message.created` de outro autor fora da conversa aberta, sabendo pelo `mute` da lista se a conversa conta no total. Ao reconectar e ao voltar ao primeiro plano, o aparelho busca `listConversations` e `getChatUnreadSummary`, que valem sobre o que ele somou (CHAT 28.09: sem conexão, fica o último valor conhecido).
- **Motivo:** o evento por mensagem para cada participante multiplicaria as consultas da distribuição (o canal geral alcança todos); a soma local é só exibição, e o valor do servidor prevalece (princípio VIII).
- **Alternativas:** mandar o estado em todo `message.created` (o `Message` é da SPEC-031, T1, e o contador é por pessoa, não por mensagem); evento só no silêncio (o outro aparelho não zeraria o contador ao ler).

## R10. Inativação, vencimento e limpeza

- **Decisão (D9 e D10; FR-007):**
  - `syncChatMember` com `status: inactive` apaga, na mesma transação, todos os `push_devices` do colaborador; o envio também confere `chat_members.status = 'active'` (ADR-060, item 5).
  - A rotina de reconciliação que já existe (`chat-member-reconciliation`, que também limpa os tickets da SPEC-024) ganha um passo que apaga os registros com `expires_at` vencido e as linhas de `push_notification_requests` com mais de 7 dias.
  - "Sessão encerrada" (FR-007, cenário 2.6) vale como registro apagado ou vencido (ADR-060, consequências): saída do aplicativo (`removePushDevice` antes do logout), inativação, token recusado pelo fornecedor e 7 dias sem abrir. O fim da sessão por inatividade (30 minutos) não interrompe o push.
- **Alternativa:** rotina nova só para isso (mais um agendamento, sem ganho).

## R11. Aplicativo

- **Decisão (D11):**
  - Dependência nova `expo-notifications` (SDK 58, conferir a documentação versionada antes de instalar, como pede o `apps/mobile/AGENTS.md`), com o *config plugin* no `app.json`. O push só funciona em *development build* e nos builds das lojas, não no Expo Go. O Android precisa do `google-services.json` do projeto do Firebase (`PENDENTE`, contas do fornecedor).
  - Token nativo por `getDevicePushTokenAsync` e troca por `addPushTokenListener`. Registro depois do login e a cada volta ao primeiro plano com sessão aberta, só com a permissão concedida; na web, nada.
  - Canais Android `chat` (com som) e `chat-silent` (sem som), criados na abertura (R3).
  - Primeiro plano: `setNotificationHandler` não mostra o push cujo `conversationId` é o da conversa aberta (cenário 2.4); os demais aparecem como push do sistema, até a DEC-087 (R14).
  - Toque: o `conversationId` do push vai para uma navegação pendente, aplicada depois do login ou do desbloqueio (cenário 2.3); a conversa abre na primeira não lida, com `aroundSeq = lastReadSeq + 1` (SPEC-026). Para `target.screen` de outros serviços, a tela correspondente (SPEC-037); desconhecida, o início.
  - Permissão negada: a lista do Chat mostra o aviso do CHAT 28.08, com "Abrir ajustes do celular" (`Linking.openSettings`), e o aparelho chama `removePushDevice` se estava registrado (cenário 2.5).
  - Saída: `removePushDevice` antes do logout, sem bloquear o logout se falhar.
  - Contador e total: `unreadCount` e `mute` da lista, total de `getChatUnreadSummary`, soma local no `message.created` e substituição pelo `notificationState.updated` (R9). Nada fica guardado no aparelho (DEC-017 q4).
  - Silenciar: folha de opções do CHAT 28.05, sucesso do CHAT 28.06, faixa "Silenciada até …" com "Ativar avisos" do CHAT 28.07, ícone de silenciada na linha (CHAT 28.01).
- **Alternativa:** `getExpoPushTokenAsync` (token do serviço do Expo, rejeitado pelo ADR-060).

## R12. Dependências por fixture: SPEC-023 e SPEC-030

- **Decisão:** a função de R2 e a consulta do total recebem o efeito de Solicitações e as menções como entradas opcionais, com padrão neutro, e cada regra tem teste unitário com dados de teste. A ligação ao dado real é tarefa marcada:
  - SPEC-023 (#160): `request_effect` por destinatário no resultado de `send_message`, e a condição `request_status = 'accepted'` no total (história 4, FR-006, cenário 1.4);
  - SPEC-030: `mentioned_user_ids` e `mentions_everyone` no resultado de `send_message` (cenários 3.3 e 3.4).
- **Motivo:** precedente da DEC-027 q3 (cenário testado pela regra com dados de teste e de ponta a ponta na spec dona) e C5 e C6 do mapa de contrato do Chat.

## R13. Logs, auditoria e LGPD

- **Logs (princípio V):** `chat_push_dispatch` por mensagem (quantidade de destinatários, enviados, recusados e apagados, sem nomes nem tokens) e `chat_push_request` por chamada da operação interna (`caller`, `kind`, `outcome`, `devicesCount`, `repeated`), com a correlação. O token de push aparece só como os 8 primeiros caracteres do SHA-256. Título, texto e nomes nunca vão a log.
- **Auditoria:** registrar o aparelho, silenciar e mandar push não são eventos do ADR-008.
- **LGPD:** o token de push é dado pessoal e só existe no registro, sem histórico (ADR-060, consequências); o `deviceIdentifier` é guardado só como resumo. Nenhum dado de outro serviço é copiado: o nome de quem enviou e o da propriedade são resolvidos na hora do envio, como na lista.

## R14. Aviso dentro do aplicativo (DEC-087)

- [NEEDS CLARIFICATION: DEC-087] O CHAT 28.02 propõe um aviso dentro do aplicativo (remetente e "Nova mensagem · toque para abrir", sem o texto) quando chega mensagem e o colaborador está em outra tela. A decisão de escopo está pendente na aba Decisões do Suricato, com a recomendação "sim, com as mesmas regras do push".
- **Se "sim":** o aviso usa o mesmo push recebido em primeiro plano: o `setNotificationHandler` deixa de mostrar o push do sistema e passa o conteúdo ao componente do aviso no topo, que abre a conversa ao toque. Nenhuma mudança no servidor nem no contrato.
- **Se "não":** em primeiro plano, fora da conversa aberta, continua o push do sistema (R11), e o frame sai da spec.
