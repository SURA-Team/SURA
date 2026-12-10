# Plano de implementação: Notificações e silenciar conversa

**Branch da spec**: `feat/SPEC-028-notificacoes` | **Data**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/028-notificacoes/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste. Plano feito no modo direto: as decisões técnicas novas estão aceitas de antemão pelo Tech Lead e listadas em [Decisões técnicas](#decisões-técnicas), para veto.

## Resumo

O colaborador vê quantas mensagens não lidas há em cada conversa e no total, recebe push no celular com o aplicativo fechado, sem o texto da mensagem, e silencia uma conversa por 8 horas, 1 semana ou sempre, com a menção e o @todos furando o silêncio. A spec cresce sobre o `chat-api` da [SPEC-022](../022-conversas/spec.md) (em `dev`) e as mensagens da [SPEC-024](../024-mensagens-em-tempo-real/spec.md) (PR #161, sem merge, ponta trazida para esta branch), e segue o ADR-060 (PR #206, sem merge).

- **Contador no servidor.** `unreadCount = last_seq − last_read_seq` em cada conversa da lista e no detalhe; o total, sem as silenciadas e sem Solicitações, numa rota própria ([pesquisa, R8](research.md#r8-contador-e-total)). Os aparelhos da própria pessoa recebem `notificationState.updated` quando ela lê ou silencia ([R9](research.md#r9-evento-aos-aparelhos-da-própria-pessoa)).
- **Push de mensagem.** Depois do commit do envio, a instância que gravou decide, por destinatário, se há push e qual texto, e o envia pelo FCM e pelo APNs, sem fila e sem nova tentativa ([R1](research.md#r1-onde-e-quando-sai-o-push-de-mensagem) a [R3](research.md#r3-conteúdo-agrupamento-e-som)). O aplicativo em primeiro plano não mostra o push da conversa aberta.
- **Registro do aparelho.** Ligado ao identificador de dispositivo do ADR-005, válido por 7 dias e renovado a cada abertura; apagado na saída, na inativação, na recusa do fornecedor e no vencimento ([R4](research.md#r4-registro-do-aparelho), [R10](research.md#r10-inativação-vencimento-e-limpeza)).
- **Silêncio.** Por período de participação, vencido pela consulta, sem rotina ([R7](research.md#r7-silêncio)).
- **Envio para outros serviços.** A operação interna `sendPushNotification`, com token de serviço e `x-sura-consumidor: [tarefas]`, idempotente por `notificationId`, consumida pela SPEC-037 ([R6](research.md#r6-operação-interna-de-envio)).

Solicitações (SPEC-023, #160) e menções (SPEC-030) entram como entradas da regra do push, testadas com dados de teste e ligadas depois ([R12](research.md#r12-dependências-por-fixture-spec-023-e-spec-030)). O aviso dentro do aplicativo do CHAT 28.02 espera a DEC-087 ([Decisão pendente](#decisão-pendente-dec-087)).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no `chat-api`; JavaScript (React Native com Expo 58) no aplicativo.

**Dependências principais**:

- `chat-api`: as da SPEC-022 e da SPEC-024, mais o extra `http2` do `httpx` (pacote `h2`), porque o APNs só aceita HTTP/2. As assinaturas JWT do APNs (ES256) e da conta de serviço do FCM (RS256) usam o `cryptography`, que já vem pelo `sura-common` ([R5](research.md#r5-emissores-fcm-e-apns)).
- Aplicativo: `expo-notifications` (SDK 58), nova, com o *config plugin*; `expo-device` e `expo-secure-store` já instalados.

**Armazenamento**: PostgreSQL, banco `sura_chat` (ADR-001). Migração `chat_s028_notificacoes` sobre a `20261202_chat002`, com três tabelas novas e nenhuma alteração nas existentes: `push_devices`, `conversation_mutes` e `push_notification_requests`, conforme o [modelo de dados](data-model.md).

**Testes**:

- `tests/unit`: `decide_message_push` (todas as linhas de R2 e R3, com menção, @todos e `request_effect` por dados de teste), duração e vigência do silêncio, conta do contador, validação de `PushNotificationInput` (prefixo de `kind`, `params` só com identificadores), montagem dos pedidos ao FCM e ao APNs e classificação das respostas deles, assinatura dos JWT.
- `tests/contract`: as seis operações novas e os campos novos de `listConversations` e `getConversation` contra o contrato oficial; `notificationState.updated` contra o AsyncAPI; os dados do push contra o JSON Schema de [contracts/README.md](contracts/README.md#formato-do-push-enviado-ao-fcm-e-ao-apns-não-é-contrato-do-sura), sem texto, anexo ou prévia (SC-002); a lista de consumidores de `sendPushNotification` igual ao contrato; segurança da operação interna (sem token de serviço, token de usuário, `aud` de outro serviço, consumidor fora da lista).
- `tests/integration`: registro (substituição por aparelho e por token, vencimento), inativação apagando os registros, envio depois do commit com o emissor simulado, silêncio com relógio controlado (SC-003), idempotência e concorrência da operação interna, total sem as silenciadas, evento entre duas instâncias, limpeza na reconciliação.
- Aplicativo: Jest e React Native Testing Library, com mock de `expo-notifications` e o mock de cliente da SPEC-024 ampliado.

**Plataforma alvo**: `chat-api` em contêineres gerenciados (ADR-002); aplicativo Android e iOS (push só em *development build* e nos builds das lojas); na web, sem push, só contador e silêncio.

**Partes afetadas**:

- `services/chat-api`: migração, domínio do push e do silêncio, `message_service` (agenda o push e avisa o estado na marca de leitura), `conversation_queries` (`unreadCount`, `mute`), `member_sync_service` (inativação apaga registros), `member_reconciliation` (limpeza), rotas e esquemas novos, `internal_auth` (consumidor `tarefas`), emissores e `settings.py`;
- `infra/compose`: o gateway local responde 404 em `/api/v1/chat/push-notifications`; variáveis do emissor simulado;
- `apps/mobile`: `expo-notifications`, registro, permissão, toque, primeiro plano, contador, total e telas de silenciar;
- `.env.example`: variáveis `CHAT_PUSH_*`;
- acervo: o Contrato OpenAPI de Chat e o Contrato WebSocket do Chat ([contracts/README.md](contracts/README.md)).

**Metas de desempenho**:

- SC-001 (push em até 10 segundos em 95% dos casos): o envio começa logo depois do commit, com até 20 envios simultâneos por instância e timeout de 5 segundos por envio; no local, p95 abaixo de 1 segundo entre o commit e o emissor simulado ([guia de validação](quickstart.md)). A entrega no celular depende do fornecedor e é medida na homologação.
- `getChatUnreadSummary` e a lista com o contador: p95 abaixo de 200 ms, uma consulta sobre as participações vigentes.
- `sendPushNotification`: p95 abaixo de 1 segundo com o fornecedor respondendo.

**Restrições**:

- o push nunca leva o texto da mensagem, nome de anexo ou prévia, e os dados só identificadores (FR-003, ADR-060 item 6, SC-002);
- o token de push e o `deviceIdentifier` nunca vão a log; o `deviceIdentifier` é guardado só como resumo;
- credenciais do FCM e do APNs só no gerenciador de segredos, nunca no repositório; `local` e `test` só com o emissor simulado (ADR-060, item 7);
- nada do Chat fica guardado no aparelho (DEC-017 q4);
- a falha do push nunca desfaz o envio da mensagem (ADR-060, item 8).

**Escala e escopo**: o acervo não registra o número de colaboradores. O push do canal geral alcança todos os ativos com aparelho registrado; o envio é limitado pela concorrência configurável e não segura a resposta ao autor. São 6 operações REST novas (uma interna), 2 alteradas na descrição, 1 evento novo e as telas dos CHAT 28.01 a 28.09.

## Verificação da constituição

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. Sem violação; duas dependências novas e o envio em segundo plano justificados em [Acompanhamento de complexidade](#acompanhamento-de-complexidade).*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` da PO na branch; plano e contratos antes do código. Um ponto de escopo pendente, a DEC-087, isolado em [Decisão pendente](#decisão-pendente-dec-087) |
| II. Contrato primeiro | Atende | Contratos OpenAPI e WebSocket do Chat alterados nesta branch, só com acréscimos; lint do Redocly e validação do AsyncAPI sem erro. Segue o ADR-010, o ADR-011, o ADR-012 e o ADR-019 (nenhum código novo). Nenhuma rota, evento ou esquema atribuído a outra spec: `Message`, `SendMessageInput` e `message.updated` não mudam |
| III. Dados por serviço | Atende | Tudo no `sura_chat`. Nome de quem enviou e da propriedade resolvidos na hora, como na lista; nenhum dado de outro serviço copiado. Registro e envio no `chat-api` pelo ADR-060, item 2, sem serviço novo |
| IV. Segurança e LGPD | Atende, com dependência | Decisão de mão única no ADR-060 (PR #206): fornecedor, registro ligado ao aparelho, operação interna, conteúdo mínimo, credenciais. A operação interna exige token de serviço e consumidor da lista (ADR-031), com testes de segurança. O código que depende do ADR-060 **espera o merge do #206** |
| V. Auditoria e logs | Atende | Nada aqui é evento do ADR-008. Logs JSON com correlação (`chat_push_dispatch`, `chat_push_request`), sem token, título, texto nem nomes ([R13](research.md#r13-logs-auditoria-e-lgpd)) |
| VI. Testes em camadas | Atende | Unitários, de contrato e de integração acima; cada cenário de aceite tem teste no `tasks.md`; SC-001 medido pelo [guia de validação](quickstart.md) e na homologação |
| VII. Telas e estados | Atende | Estados dos CHAT 28.01 a 28.09 conferidos no Figma ([Conferência com o Figma](#conferência-com-o-figma)) |
| VIII. Clientes sem regra | Atende | Quem recebe push, o texto, o silêncio e o contador são do servidor. O aplicativo só esconde o push da conversa aberta (T12) e soma o contador entre duas leituras do servidor, que prevalece ([R9](research.md#r9-evento-aos-aparelhos-da-própria-pessoa)) |
| IX. Simplicidade | Atende, com justificativa | Sem fila, sem Redis, sem serviço novo, sem rotina nova (a limpeza entra na reconciliação). Uma dependência nova no servidor (`h2`) e uma no aplicativo (`expo-notifications`), justificadas abaixo |

## Contratos e decisões do acervo

- **Contratos**: o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), com `getChatUnreadSummary`, `muteConversation`, `unmuteConversation`, `registerPushDevice`, `removePushDevice` e a interna `sendPushNotification`, e `unreadCount` e `mute` em `ConversationSummary` e `Conversation`; o [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml), com `notificationState.updated`. O resumo e o formato fechado da operação interna estão em [contracts/README.md](contracts/README.md).
- **ADRs seguidos**: ADR-001, ADR-002, ADR-004, ADR-005, ADR-007, ADR-010, ADR-011, ADR-012, ADR-019, ADR-021, ADR-022, ADR-031, ADR-042, ADR-043, [ADR-050](../../docs/02-arquitetura/adrs/ADR-050-presenca-notificacoes-e-fixadas-no-chat.md) (itens 3 e 4) e **ADR-060 — Push do aplicativo por FCM e APNs**, no PR #206, sem merge. O ADR-059 (#206) não se aplica: nenhuma tabela desta spec aponta para `messages`.
- **ADR novo desta branch**: nenhum.
- **Decisões do Suricato**: DEC-006 q2 e q3, DEC-008 q1, DEC-015 q3 e q6, DEC-017 q4 e q5, DEC-018 q1, DEC-027 q3, DEC-060 q1 e q2 e DEC-087 (pendente), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes).

## Decisões técnicas

### Do mapa de contrato do Chat (seção 9.1) e do mapa de Tarefas

Respostas do Tech Lead às brechas do planejamento que esta spec leva ou usa.

| Id | Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10) | Motivo | Como desfazer | Nesta spec |
| --- | --- | --- | --- | --- |
| T10 + T11 | **ADR-060** (PR #206): FCM e APNs direto, registro do aparelho e envio no `chat-api`, operação interna de envio para os outros serviços, registro ligado ao aparelho do ADR-005 (7 dias) e não à sessão | DEC-006 q2 pedia ADR. Um push só no SURA (DEC-060 q2) | Ver o ADR | Leva. [R4](research.md#r4-registro-do-aparelho) a [R6](research.md#r6-operação-interna-de-envio) |
| T12 | O servidor manda o push sempre que a conversa não está silenciada (ou há @pessoa ou @todos), e o app em primeiro plano decide não mostrar quando a conversa está aberta. Contador por conversa = `last_seq − last_read_seq`, no servidor. Total e silêncio por campos e rotas novas e aditivas, com evento aos aparelhos da pessoa | Desacopla a 028 da presença da 027. O sistema do celular já entrega o push ao app em primeiro plano | Suprimir no servidor, quando a 027 estiver pronta | Leva. [R2](research.md#r2-quem-recebe-o-push-de-mensagem), [R7](research.md#r7-silêncio) a [R9](research.md#r9-evento-aos-aparelhos-da-própria-pessoa) |
| T2 | Um evento `message.updated` genérico, com a `Message` completa, criado pela 031. Eventos próprios só onde o público muda: recibo, só ao autor (025); contadores e silêncio, só aos aparelhos da pessoa (028); presença (027); fixação (034) | Um evento por mudança de mensagem multiplicaria os tratadores no app. O público diferente exige evento próprio | Dividir `message.updated` em eventos específicos, mantendo o genérico por uma versão | Leva o evento dos aparelhos da pessoa: `notificationState.updated` ([R9](research.md#r9-evento-aos-aparelhos-da-própria-pessoa)) |
| T3 | Cada spec cria a migração Alembic sobre a ponta da própria base. Quem faz o segundo merge refaz o `down_revision`, sem migração de junção de cabeças | Evita reservar números para specs que podem mudar de ordem | Nenhuma ação: é só ordem de arquivo | Usa: `chat_s028_notificacoes` sobre a `20261202_chat002` |
| T6 | A 026 é dona de `beforeSeq` e `aroundSeq` em `listConversationMessages`, como parâmetros opcionais | Quatro specs saltam para uma mensagem; um dono evita duas formas de paginar | Parâmetros opcionais saem sem quebrar quem não os usa | Consome: o toque no push abre a conversa com `aroundSeq = viewer.lastReadSeq + 1` (semântica fechada no plano da SPEC-026, D2 e D4) |
| T1 | A 031 é dona de `Message` e `SendMessageInput`; as demais só acrescentam valores de `kind` e campos opcionais | Com um dono só, cinco specs não disputam o mesmo schema | Voltar `body` a obrigatório antes da primeira publicação do app | Usa: esta spec não toca em `Message` nem em `SendMessageInput` |
| T4 (mapa de Tarefas) | **ADR-060** (PR #206): o `tasks-api` pede o push pela operação interna do `chat-api`, com token de serviço, sem título nem descrição da tarefa. A falha do push não desfaz o aviso, e a linha do aviso permite nova tentativa | Um push só no SURA (DEC-060 q2) | Ver o ADR-060 | Cria a operação consumida pela SPEC-037 ([R6](research.md#r6-operação-interna-de-envio)) |

### Novas desta spec (para veto)

Mão dupla pelo teste do `AGENTS.md`: nenhuma altera dado salvo (só tabelas novas), remove rota ou campo, gera custo novo além do já decidido no ADR-060 ou leva mais de 1 dia para desfazer; o que toca em segurança e LGPD (registro, operação interna, conteúdo) só implementa o ADR-060.

| Id | Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10) | Motivo | Como desfazer |
| --- | --- | --- | --- |
| D1 | Push de mensagem agendado em segundo plano pela instância que gravou, depois do commit, sem fila nem nova tentativa ([R1](research.md#r1-onde-e-quando-sai-o-push-de-mensagem)) | Só uma instância manda; a resposta ao autor não espera o fornecedor; o ADR-060 dispensa a nova tentativa | Mover o envio para a escuta `LISTEN` com eleição, ou para uma tabela de saída |
| D2 | Textos dos CHAT 28.03 e 28.04; o push comum substitui o anterior da mesma conversa e só toca som na primeira não lida; menção, @todos e solicitação não são substituídos e tocam som; canal geral com a constante "Rede Andrade — Geral" ([R3](research.md#r3-conteúdo-agrupamento-e-som)) | Agrupamento e sem som a cada mensagem pedidos pela PO (2026-11-26), sem estado novo | Um push por mensagem, todos com som |
| D3 | `registerPushDevice` (`PUT /chat/push-device`) e `removePushDevice` (`POST /chat/push-device/remove`) com o `deviceIdentifier` no corpo, guardado só como SHA-256; um registro por aparelho e por token; 409 para quem não está ativo; remoção sempre 204 ([R4](research.md#r4-registro-do-aparelho)) | O identificador não está no access token e não deve ir ao log de acesso; a substituição atende ao ADR-060, item 5 | Rota por caminho com o identificador; o app registra de novo na abertura seguinte |
| D4 | Silêncio em tabela própria por período de participação, vencido pela consulta, sem rotina; `muteConversation` (`PUT`, 200 com `ConversationMute`) e `unmuteConversation` (`DELETE`, 204); prazo pelo relógio do servidor ([R7](research.md#r7-silêncio)) | Quem volta à conversa começa sem silêncio, sem código na saída; não mexe no modelo que a 023 e a 026 alteram | Migração de descida apaga a tabela; as rotas saem antes da publicação do app |
| D5 | `unreadCount` na lista e no detalhe e `unreadTotal` em `getChatUnreadSummary`, sem as silenciadas e sem Solicitações; o contador de Solicitações é o `pendingCount` da 023 ([R8](research.md#r8-contador-e-total)) | A lista é paginada, e o total precisa de todas as conversas; uma conta só, igual à da 026 | Campos opcionais e rota saem |
| D6 | `notificationState.updated` só na leitura e no silêncio; a mensagem nova é somada pelo aplicativo a partir de `message.created`, e o servidor prevalece ao reconectar ([R9](research.md#r9-evento-aos-aparelhos-da-própria-pessoa)) | Evento por mensagem para cada participante pesaria na distribuição do canal geral | Mandar o estado também a cada mensagem |
| D7 | Formato fechado de `sendPushNotification` ([contracts/README.md](contracts/README.md#sendpushnotification--formato-fechado-para-a-spec-037)): síncrona, idempotente por (`caller`, `notificationId`) por 7 dias, `outcome` `sent`, `noDevice` ou `recipientUnavailable`, prefixo de `kind` por serviço, `target` só com identificadores, 503 com fornecedor sem resposta, envio desligado ou chamada em andamento ([R6](research.md#r6-operação-interna-de-envio)) | Quem chama guarda o aviso e decide a nova tentativa (ADR-060, item 8); nenhum código de erro novo | Campos opcionais e valores de `outcome` podem crescer; mudar o formato exige acordo com a 037 |
| D8 | Emissores FCM HTTP v1 e APNs HTTP/2 com `httpx[http2]` e JWT assinados com `cryptography`, sem SDK do Firebase; emissor simulado em `local` e `test`; fora deles, sem credenciais de uma plataforma, o envio a ela fica desligado com aviso no log; token recusado apaga o registro ([R5](research.md#r5-emissores-fcm-e-apns)) | Uma dependência pequena em vez do SDK; o Chat funciona sem as contas (`PENDENTE`) | Trocar pelo SDK `firebase-admin` atrás da mesma porta |
| D9 | Limpeza de registros vencidos e de pedidos com mais de 7 dias como passo da reconciliação que já existe ([R10](research.md#r10-inativação-vencimento-e-limpeza)) | Sem agendamento novo | Rotina própria |
| D10 | `syncChatMember` com `inactive` apaga os registros na mesma transação, e o envio confere `chat_members.status` | FR-007 e ADR-060, item 5, sem esperar o vencimento | Deixar só a conferência no envio |
| D11 | Aplicativo: `expo-notifications` com token nativo; registro no login, a cada volta ao primeiro plano e na troca de token; canais Android `chat` e `chat-silent`; push da conversa aberta escondido em primeiro plano; toque com navegação pendente até depois do login; aviso do CHAT 28.08 com remoção do registro; `removePushDevice` antes do logout ([R11](research.md#r11-aplicativo)) | Segue o ADR-060 (token nativo, sem o serviço do Expo) e a T12 | Trocar a biblioteca, mantendo as rotas |
| D12 | Menção, @todos e `request_effect` como entradas opcionais de `decide_message_push`, com padrão neutro, testadas com dados de teste; a 030 e a 023 ligam o dado real ([R12](research.md#r12-dependências-por-fixture-spec-023-e-spec-030)) | C5 e C6 do mapa; precedente DEC-027 q3 | Nenhuma ação: as entradas ficam neutras |

### Decisão pendente: DEC-087

[NEEDS CLARIFICATION: DEC-087] O aviso dentro do aplicativo do CHAT 28.02 (remetente e "Nova mensagem · toque para abrir", sem o texto, quando chega mensagem e o colaborador está em outra tela) entra na spec, com as mesmas regras do push? A decisão é de escopo, da PO (Bianca), e está pendente na aba Decisões do Suricato; a recomendação registrada é "sim".

- **O que espera:** só o componente do aviso no aplicativo e a troca do push do sistema por ele em primeiro plano ([R14](research.md#r14-aviso-dentro-do-aplicativo-dec-087)). Nada no servidor nem no contrato.
- **Até a resposta:** em primeiro plano, fora da conversa aberta, o push aparece como push do sistema (R11).

### PENDENTE (fora do time)

- Contas do FCM (projeto do Firebase, conta de serviço, `google-services.json`) e do APNs (chave `.p8`, identificador do app), com o aceite dos termos pela empresa (ADR-060, consequências). Sem elas, o push só existe no emissor simulado; o contador, o silêncio, o registro e a operação interna funcionam e são testados.

## Dependências e o que espera merge

| Dependência | O que espera | Situação |
| --- | --- | --- |
| SPEC-024 (PR #161) | Todo o código: `message_service`, `conversation_queries`, `ConnectionRegistry` e o canal `chat_realtime`. Esta branch está sobre a ponta dela (ADR-039, item 3, um nível), e o PR #165 fica em rascunho até o merge da 024 | Sem merge |
| PR #206 (ADR-060) | O código do registro, do envio, dos emissores e da operação interna **espera o merge do #206**. Contador, total, silêncio e evento não dependem dele | Sem merge |
| SPEC-023 (PR #160) | `request_effect` no push (história 4, FR-006) e a exclusão de Solicitações do total (cenário 1.4) **esperam o merge do #160**; até lá, regra testada com dados de teste | Sem merge |
| SPEC-030 | Menção e @todos reais (cenários 3.3 e 3.4) e o teste de ponta a ponta deles; aqui, a regra com dados de teste | Sem plano |
| SPEC-025 | Nenhuma no código: a leitura que zera o contador é o `markConversationRead` da SPEC-024. O `spec.md` declara a SPEC-025 em "Dependências entre specs" e na coluna "Depende de"; ver o [ajuste 9](#ajustes-sugeridos-ao-specmd) | — |
| SPEC-026 (PR #163) | Abrir na primeira não lida pelo toque no push (`aroundSeq`, `viewer.lastReadSeq`); até lá, o aplicativo abre no fim da conversa, como na SPEC-024 | Sem merge |
| DEC-087 | Só o aviso dentro do aplicativo ([Decisão pendente](#decisão-pendente-dec-087)) | Pendente |
| `tarefas` em `ServiceIdentifier` | Chamada real da SPEC-037 fora de `local` e `test`; entra no PR que cadastra o `tasks-api` (SPEC-035 ou SPEC-037) | Fora desta spec |
| Contas do FCM e do APNs | Push real fora do emissor simulado | `PENDENTE` |

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/028-notificacoes/
├── spec.md
├── plan.md              # Este arquivo
├── research.md          # Fase 0
├── data-model.md        # Fase 1
├── quickstart.md        # Fase 1
├── contracts/README.md  # Fase 1; os oficiais ficam em docs/04-contratos/
├── checklists/requirements.md
└── tasks.md             # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/chat-api/
├── pyproject.toml                          # httpx[http2]
├── alembic/versions/20261210_chat_s028_notificacoes.py   # push_devices, conversation_mutes,
│                                                         # push_notification_requests
├── src/chat_api/
│   ├── settings.py                         # CHAT_PUSH_*: emissor, credenciais, concorrência, timeout
│   ├── domain/
│   │   ├── push.py                         # novo: decide_message_push, textos, MessagePush, PushNotificationRequest
│   │   ├── mute.py                         # novo: MuteDuration, prazo, vigência
│   │   └── conversation_names.py           # novo: GENERAL_CHANNEL_NAME e nome da conversa para o push
│   ├── application/
│   │   ├── message_service.py              # agenda o push depois do commit; pg_notify notificationState na leitura
│   │   ├── message_push_dispatcher.py      # novo: destinatários, decisão, envio, log (R1–R3)
│   │   ├── push_device_service.py          # novo: registrar e remover
│   │   ├── push_notification_service.py    # novo: sendPushNotification, idempotência (R6)
│   │   ├── notification_state_service.py   # novo: mute, unmute, total, estado para o evento
│   │   ├── notification_state_fanout.py    # novo: entrega de notificationState.updated às conexões da pessoa
│   │   ├── conversation_queries.py         # unreadCount e mute
│   │   ├── member_sync_service.py          # inativação apaga os registros
│   │   ├── member_reconciliation.py        # + limpeza (D9)
│   │   └── ports/                          # + PushSender, PushDeviceRepository, MuteRepository,
│   │                                       #   PushRequestRepository
│   ├── api/
│   │   ├── routes/notifications.py         # novo: unread-summary, mute, push-device
│   │   ├── routes/internal.py              # + sendPushNotification
│   │   ├── internal_auth.py                # + "sendPushNotification": {"tarefas"}
│   │   └── schemas/notifications.py        # novo
│   └── infrastructure/
│       ├── postgres_push_repository.py     # novo: aparelhos e pedidos
│       ├── postgres_mute_repository.py     # novo
│       ├── postgres_message_repository.py  # unreadCount na consulta de fatos
│       └── push/
│           ├── fcm_sender.py               # novo: HTTP v1, OAuth por JWT RS256
│           ├── apns_sender.py              # novo: HTTP/2, JWT ES256
│           ├── fake_sender.py              # novo: emissor simulado (local e test)
│           └── routing_sender.py           # novo: escolhe pela plataforma; desligado sem credenciais
└── tests/                                  # unit, contract e integration; support/push_payload.schema.json

infra/compose/
├── docker-compose.yml                      # CHAT_PUSH_PROVIDER=fake no chat-api
└── gateway/nginx.conf                      # 404 em /api/v1/chat/push-notifications, antes da regra geral

apps/mobile/
├── app.json                                # plugin do expo-notifications
└── src/
    ├── services/chat/chat-service*.js      # + mute, unmute, unread summary, push device (API e mock)
    ├── services/notifications/             # novo: permissão, token, registro, canais, handler, toque
    ├── features/chat/
    │   ├── useUnreadCounters.js            # novo: contador, total, soma local, notificationState.updated
    │   ├── useConversationMute.js          # novo
    │   └── components/                     # contador na linha e na aba (28.01), folha de silenciar (28.05),
    │                                       # sucesso (28.06), faixa de silenciada (28.07), aviso 28.08
    └── app/                                # navegação pendente do toque no push
```

**Decisão de estrutura**: a regra de quem recebe e do texto fica no domínio (`push.py`), sem banco nem HTTP, para ser testada sozinha com dados de teste de menção e de Solicitações; o envio ao fornecedor fica atrás da porta `PushSender`, com o emissor simulado nos testes. A operação interna é um caso de uso separado do push de mensagem, para que a SPEC-040 possa movê-la sem mexer no Chat. No aplicativo, o serviço de notificações é separado do cliente do Chat, porque a SPEC-037 e a SPEC-040 vão usá-lo.

### Ordem de implementação sugerida

1. Migração; domínio do silêncio e do contador; `unreadCount`, `mute`, total, mute e unmute; evento `notificationState.updated` (história 1 e história 3 sem push). Mock do aplicativo com as rotas novas, para o aplicativo andar em paralelo.
2. Aplicativo: contador, total, silenciar e estados (CHAT 28.01, 28.05 a 28.07, 28.09).
3. Depois do merge do #206: registro do aparelho, emissores, `decide_message_push` e envio depois do commit (história 2, cenários 3.2 a 3.6), inativação e limpeza; operação interna com os testes de segurança.
4. Aplicativo: `expo-notifications`, registro, permissão (CHAT 28.08), toque e primeiro plano.
5. Depois do merge do #160: `request_effect` e Solicitações no total (história 4, cenário 1.4). Depois da SPEC-030: menção e @todos reais.
6. Depois da DEC-087: aviso dentro do aplicativo (CHAT 28.02), se entrar.
7. Medição do SC-001 no local e, com as contas do fornecedor, na homologação.

## Conferência com o Figma

Frames abertos pelo MCP do Figma em 2026-12-10 (página SPEC 028 — NOTIFICAÇÕES E SILENCIAR):

- **CHAT 28.01:** aba "Conversas 3" com a soma das não lidas das conversas não silenciadas (1 + 2) e "Solicitações 1"; contador cinza e ícone de sino cortado nas silenciadas (12 no canal geral); nota "O número na aba conta só as conversas não silenciadas" (D5).
- **CHAT 28.02:** aviso no topo, "Ana Souza · Nova mensagem · toque para abrir", sobre a tela de Arquivos (DEC-087).
- **CHAT 28.03:** "Ana Souza / Nova mensagem"; "Carlos Pereira em Recepção — Turno da noite / Nova mensagem"; "Hotel Batel / 3 novas mensagens" (agrupado, título da conversa); "Nova solicitação de conversa / Roberto Lima quer conversar com você" (D2).
- **CHAT 28.04:** "Carlos Pereira mencionou você / em Recepção — Turno da noite"; "Comunicação em Rede Andrade — Geral / @todos · Nova mensagem" (D2).
- **CHAT 28.05:** folha "Silenciar conversa" com "Por 8 horas", "Por 1 semana", "Sempre — Até você ativar os avisos de novo", "Silenciar" e "Cancelar", e o texto de que menção e @todos ainda avisam.
- **CHAT 28.07:** faixa "Silenciada até hoje, 18:31. Você ainda é avisado quando alguém mencionar você." com "Ativar avisos" e "Silenciada até …" no subtítulo do cabeçalho (`mute.until`).
- **CHAT 28.08:** "As notificações do S.U.R.A. estão desligadas", com o caminho nos ajustes e "Abrir ajustes do celular", acima da lista.
- Não abertos nesta etapa: CHAT 28.06 (sucesso) e 28.09 (sem conexão); a conferência deles fica nas tarefas de conferência com o Figma do `tasks.md`.

## Ajustes sugeridos ao `spec.md`

Para a PO, sem mudar o plano:

1. **FR-007 e cenário 2.6:** trocar "aparelho cuja sessão terminou" e "sessão encerrada" por "aparelho cujo registro foi apagado ou venceu (saída do aplicativo, inativação, 7 dias sem abrir)", conforme o ADR-060, itens 4 e 5, e a consequência do próprio ADR (P2 do mapa).
2. **Entidade "Aparelho para push":** "ligado à sessão" passa a "ligado ao identificador do aparelho do ADR-005, com validade de 7 dias" (ADR-060, item 4).
3. **Premissas:** a do ADR do push passa a apontar o ADR-060 (PR #206); a do registro do aparelho também.
4. **Referências:** a redação da DEC-015 q6 no Suricato ainda diz "Nova solicitação de conversa de X"; atualizar a decisão, como os Esclarecimentos de 2026-12-09 pedem (P8 do mapa).
5. **CHAT 28.02:** registrar a resposta da DEC-087 (FR novo ou retirada do frame).
6. **História 1, cenário 4:** deixar claro que o número da aba Solicitações é a quantidade de solicitações (`pendingCount` da SPEC-023), e não de mensagens.
7. **Casos de borda:** o agrupamento por conversa substitui o push anterior pelo "N novas mensagens" (CHAT 28.03); registrar que menção e @todos não são substituídos.
8. **SC-002:** "verificado nos testes de contrato" vale para os dados que o servidor manda ao FCM e ao APNs ([contracts/README.md](contracts/README.md#formato-do-push-enviado-ao-fcm-e-ao-apns-não-é-contrato-do-sura)).
9. **Premissa "A leitura que zera o contador é a da SPEC-025":** a marca de leitura que zera o contador é o `markConversationRead` da SPEC-024; a SPEC-025 só mostra o recibo de leitura a quem enviou. Trocar a referência para a SPEC-024 na premissa, na seção "Dependências entre specs" e na coluna "Depende de" das linhas "Lista e avisos no app" e "Permissão e conexão".
10. **Caso de borda "Mensagem apagada antes de o push ser exibido":** depende da exclusão da SPEC-031; esta spec não tem teste para ele. Citar a SPEC-031 no caso de borda.
11. **SC-001:** dizer de onde se conta o tempo (gravação da mensagem no servidor) e que a medida no celular depende das contas do FCM e do APNs (`PENDENTE`).
12. **Seção "Dependências entre specs":** acrescentar a SPEC-024 (PR #161, sem merge: mensagens, `markConversationRead` e eventos em tempo real, base de todo o código desta spec) e a SPEC-026 (PR #163, sem merge: abrir a conversa na primeira não lida pelo toque no push). Na linha "Permissão e conexão" da tabela de telas, a dependência da SPEC-023 não aparece nos frames 28.08 e 28.09; confirmar ou tirar.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| Dependência nova no `chat-api`: o extra `http2` do `httpx` (`h2`) | O APNs só aceita HTTP/2 (ADR-060, item 1) | Sem ela, não há envio ao iPhone; o SDK do Firebase não cobre o APNs direto e é maior |
| Dependência nova no aplicativo: `expo-notifications` | É o módulo de notificações do Expo que o ADR-060, item 1, indica para obter o token nativo, a permissão e o toque | Escrever módulo nativo próprio, fora do Expo |
| Envio em segundo plano na instância que gravou | O autor não espera o fornecedor, e só uma instância manda o push ([R1](research.md#r1-onde-e-quando-sai-o-push-de-mensagem)) | Fila ou tabela de saída: mensageria fora do HLD, seção 5.4, e nova tentativa dispensada pelo ADR-060, item 8 |
