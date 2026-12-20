# chat-api — Serviço de Chat

Serviço de Chat do SURA, criado pela [SPEC-022 — Conversas: 1 pra 1, grupos e canais](../../specs/022-conversas/spec.md). Guarda as conversas e os períodos de participação de cada colaborador e expõe o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml). As decisões técnicas estão no [plano da SPEC-022](../../specs/022-conversas/plan.md) e na [pesquisa](../../specs/022-conversas/research.md); as de mão única, no [ADR-042 — Canais automáticos e participação nas conversas do Chat](../../docs/02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md).

Este README descreve só como o código funciona e como trabalhar nele.

## Situação

Entregues as histórias 1 a 4 da spec (Fases 1 a 6 do [`tasks.md`](../../specs/022-conversas/tasks.md)): canais automáticos, conversa 1 pra 1, grupos e canais manuais, com as 13 operações do [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), inclusive a interna `syncChatMember`.

A [SPEC-024 — Mensagens em tempo real](../../specs/024-mensagens-em-tempo-real/spec.md) acrescenta o envio e a leitura das mensagens (`sendMessage`, `listConversationMessages` e `markConversationRead`), o ticket de conexão (`createRealtimeTicket`) e a conexão em tempo real do [Contrato WebSocket de Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml). As decisões técnicas estão no [plano da SPEC-024](../../specs/024-mensagens-em-tempo-real/plan.md) e no [ADR-043 — Conexão em tempo real do Chat](../../docs/02-arquitetura/adrs/ADR-043-conexao-em-tempo-real-do-chat.md).

O perfil dos colegas (nome, foto, cargo, propriedade e situação) vem do cache em memória de até 60 segundos (pesquisa R4). A correção da participação usa o momento em que o cadastro foi lido no `users-api` como `effectiveAt`, para que um cadastro guardado no cache nunca desfaça um aviso `syncChatMember` mais novo.

A participação nos canais automáticos acompanha a lotação por três caminhos: o aviso `syncChatMember` do `users-api`, a correção no acesso (antes de `listConversations`) e a rotina `chat-member-reconciliation`:

```bash
python -m chat_api.jobs.reconcile_members
```

## Camadas

```text
src/chat_api/
|-- api/             dependências (autenticação, correlação), erros, validação estrita e rotas internas
|-- application/     casos de uso, portas e o ProfileResolver (perfil exibido, com cache em memória)
|-- domain/          conversa, participação, membro, histórico e permissões, sem banco nem HTTP
|-- infrastructure/  modelos SQLAlchemy, repositórios PostgreSQL, clientes HTTP e auditoria em log
|-- jobs/            registro do catálogo de permissões e rotinas de reconciliação e de expurgo
`-- main.py
```

- O banco é o `sura_chat`, com migrações em `alembic/`. A migração inicial cria as quatro tabelas, os índices únicos parciais e a linha do canal geral, e deixa `conversation_history` só com inclusão e leitura (REVOKE e gatilho).
- O Chat não guarda nome, foto, cargo nem propriedade dos colaboradores: o `ProfileResolver` os busca em Usuários, Estrutura Organizacional e Arquivos, com cache em memória de 60 segundos (perfis e nomes) e de 10 minutos (URL da foto).
- Os clientes HTTP (`infrastructure/clients/`) têm timeout, retentativa só de leitura, circuit breaker por serviço e propagam `X-Correlation-ID`.
- O access token é validado pela Auth API, em `getCurrentUserPermissions`, como no `org-api`. A rota interna `syncChatMember` aceita só o token de serviço do `usuarios`, dispensado em `local` e `test`.
- Com `SERVICE_CLIENT_SECRET`, o Chat envia o próprio token de serviço (ADR-031, T086) às rotas internas de Usuários, Estrutura Organizacional e Arquivos e ao registro do catálogo, um token por destino, pedido à Auth API e guardado em cache pelo `ServiceTokenProvider` do `sura-common`. No `issueFileReadUrl`, o access token de quem consulta vai então em `X-Forwarded-Authorization`. Sem o segredo, as chamadas saem sem o token, o que só `local` e `test` aceitam.

## Mensagens e tempo real

- A mensagem entra por REST (`sendMessage`) e é gravada com o `seq` da conversa numa transação que também emite `pg_notify('chat_realtime', ...)`. Cada instância escuta esse canal (`LISTEN`) e entrega o evento `message.created` às conexões abertas nela, guardadas em memória (`infrastructure/realtime/connection_registry.py`).
- A conexão usa um ticket de uso único, guardado só como hash SHA-256 e válido por 60 segundos, e termina no `exp` do access token usado para pedi-lo. A inativação do colaborador no Chat fecha as conexões dele em todas as instâncias, pelo mesmo canal.
- O endereço do ticket aparece na linha de log do uvicorn; o filtro de `infrastructure/realtime/realtime_log.py` troca o ticket por `***`.
- A rotina `chat-member-reconciliation` também apaga os tickets vencidos.

| Variável | Para |
| --- | --- |
| `CHAT_REALTIME_PUBLIC_URL` | Endereço `wss://` (`ws://` no ambiente local) devolvido no ticket. Sem ele, `createRealtimeTicket` responde 503. |
| `CHAT_REALTIME_FANOUT_CONCURRENCY` | Envios simultâneos na distribuição de cada instância (padrão 50). |
| `CHAT_REALTIME_FANOUT_TIMEOUT_SECONDS` | Tempo máximo de cada envio a uma conexão (padrão 2). |
| `CHAT_REALTIME_EXPIRY_CHECK_SECONDS` | Intervalo da verificação das conexões vencidas (padrão 30). |

A escuta usa o `DATABASE_URL` numa conexão própria e longa: ela precisa ser direta ao PostgreSQL, sem *pooler* em modo de transação, que não repassa o `LISTEN`.

## Situação das propriedades e expurgo

A [SPEC-026 — Histórico persistente e rolagem](../../specs/026-historico-de-mensagens/spec.md) acrescenta duas rotinas de fundo. As decisões técnicas estão no [plano da SPEC-026](../../specs/026-historico-de-mensagens/plan.md) e na [pesquisa](../../specs/026-historico-de-mensagens/research.md), R4 e R7; as de mão única, no [ADR-059 — Retenção e exclusão das mensagens do Chat](../../docs/02-arquitetura/adrs/ADR-059-retencao-e-exclusao-de-mensagens-do-chat.md).

- **Passo da propriedade na reconciliação (R4).** Antes dos colaboradores, cada passagem da `chat-member-reconciliation` consulta `lookupPropertiesByIds` em Estrutura Organizacional para os canais de propriedade, em lotes de até 100. Na primeira vez que vê a propriedade `inactive`, grava `property_inactivated_at` no canal e o item `propertyInactivated` no histórico, numa transação por canal; vendo-a `active` de novo, só limpa a coluna. Sem resposta de Estrutura, nada é gravado e a passagem sai com código 1.
- **Expurgo (R7).** A rotina `chat-message-purge` apaga as mensagens enviadas há mais de `CHAT_MESSAGE_RETENTION_MONTHS` meses (`messages.created_at`), em lotes de `CHAT_MESSAGE_PURGE_BATCH_SIZE`, cada lote numa transação: escolhe as mais antigas antes do corte com `FOR UPDATE SKIP LOCKED`, chama as extensões registradas (`MessagePurgeExtension.before_delete`) e apaga com `DELETE`, até não sobrar nenhuma. Duas execuções ao mesmo tempo não disputam as mesmas linhas. Conversas, períodos e histórico funcional ficam, e o `last_seq` não volta.

```bash
python -m chat_api.jobs.purge_expired_messages
```

- O que outra spec guardar no banco do Chat ligado a uma mensagem sai pela chave estrangeira para `messages.id` (`ON DELETE CASCADE`, ou `SET NULL` quando o dado fica sem a citação). O que precisa de ação fora do banco, como o desvínculo dos anexos, registra uma `MessagePurgeExtension` em `EXTENSIONS`, em `jobs/purge_expired_messages.py`; a SPEC-029 registra a dos anexos (veja [Anexos](#anexos)). A falha de uma extensão desfaz o lote.
- Cada execução escreve uma linha JSON de log técnico (`chat_message_purge_finished`) com o corte, o prazo, a quantidade apagada, os lotes e a duração, sem identificar mensagens nem conversas. O código de saída é 1 quando a configuração é inválida, sem apagar nada, ou quando um lote falha; o que sobrou sai na execução seguinte.
- **Agendamento.** A rotina faz uma passagem e termina: precisa rodar uma vez por dia. No Compose, o serviço `chat-message-purge` a repete a cada `CHAT_MESSAGE_PURGE_INTERVAL_SECONDS`. Na nuvem, o agendamento diário fica fora do repositório até haver Terraform (ADR-024) e precisa ser criado à mão em cada ambiente: com uma execução por dia, nenhuma mensagem passa de 5 anos e 30 dias (SC-003), mesmo com falhas em dias seguidos.

| Variável | Para |
| --- | --- |
| `CHAT_MESSAGE_RETENTION_MONTHS` | Prazo de guarda, em meses contados do envio (padrão 60, mínimo 1). Zero, negativo ou texto impedem a carga da configuração. Diminuir o prazo apaga de vez, na execução seguinte, o que já passou do novo prazo (ADR-059). |
| `CHAT_MESSAGE_PURGE_BATCH_SIZE` | Mensagens apagadas por lote (padrão 500). |
| `CHAT_MESSAGE_PURGE_INTERVAL_SECONDS` | Só no Compose: intervalo do laço do `chat-message-purge` (padrão 86400, 1 dia). |
## Solicitações e perfil restrito

A [SPEC-023 — Solicitações de conversa e perfil restrito](../../specs/023-solicitacoes-e-perfil-restrito/spec.md) guarda o estado da conversa 1 pra 1 de cada participante em `conversation_participants` (migração `chat003`). As regras ficam em `domain/conversation_request.py` e `domain/restricted_profile.py`, conforme o [modelo de dados da SPEC-023](../../specs/023-solicitacoes-e-perfil-restrito/data-model.md); as decisões, no [plano](../../specs/023-solicitacoes-e-perfil-restrito/plan.md) e no [ADR-045 — Perfil restrito e Solicitações no Chat](../../docs/02-arquitetura/adrs/ADR-045-perfil-restrito-e-solicitacoes-no-chat.md).

- As permissões `chat.*` dos colegas vêm de `chatPermissions` do diretório do `users-api`: do cache de perfis nas telas, sem cache nas ações que recusam.
- As ações de Solicitações geram logs JSON (`chat_request_accepted`, `chat_request_archived`, `chat_request_deleted`, `chat_request_opened` e `chat_continuation_authorized`, em `infrastructure/request_log.py`), com a correlação e sem o texto das mensagens.

Pontos de integração para as specs seguintes, sem gravar nada a mais:

- **Push (SPEC-028):** `MessageService.send_message` devolve `SendResult.request_effect` (`requestOpened`, `requestQuiet` ou `none`), calculado por `domain/conversation_request.on_message_sent`. O significado de cada valor está no [modelo de dados da SPEC-023, efeito do envio para o push](../../specs/023-solicitacoes-e-perfil-restrito/data-model.md#efeito-do-envio-para-o-push-request_effect).
- **Entrega e leitura (SPEC-025):** o estado de quem recebe é `conversation_participants.request_status`, lido pelo repositório em `Participation.request_status`. O `last_read_seq` continua avançando enquanto a conversa está em Solicitações; o que mostrar antes do aceite é regra da SPEC-025.

## Mensagens fixadas, favoritas e categorias

A [SPEC-034 — Mensagens fixadas, favoritas e categorias](../../specs/034-mensagens-categorizadas/spec.md) acrescenta as 11 operações da tag "Mensagens fixadas e salvas" do [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e o evento `conversation.pinnedMessagesUpdated` do [Contrato WebSocket de Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml). As decisões técnicas estão no [plano da SPEC-034](../../specs/034-mensagens-categorizadas/plan.md) e na [pesquisa](../../specs/034-mensagens-categorizadas/research.md); quem fixa, no [ADR-063 — Moderação e fixação de mensagens no Chat](../../docs/02-arquitetura/adrs/ADR-063-moderacao-e-fixacao-de-mensagens-no-chat.md).

| Operação | Rota | Caso de uso |
| --- | --- | --- |
| `pinMessage` e `unpinMessage` | `PUT` e `DELETE /chat/conversations/{conversationId}/messages/{messageId}/pin` | `application/pinned_message_service.py` |
| `favoriteMessage` e `unfavoriteMessage` | `PUT` e `DELETE /chat/conversations/{conversationId}/messages/{messageId}/favorite` | `application/saved_message_service.py` |
| `setMessageCategories` | `PUT /chat/conversations/{conversationId}/messages/{messageId}/categories` | `application/saved_message_service.py` |
| `listFavoriteMessages` | `GET /chat/favorites`, com `cursor` e `limit` (padrão 30, até 100) | `application/saved_message_service.py` |
| `listMessageCategories` e `createMessageCategory` | `GET` e `POST /chat/categories` | `application/saved_message_service.py` |
| `renameMessageCategory` e `deleteMessageCategory` | `PATCH` e `DELETE /chat/categories/{categoryId}` | `application/saved_message_service.py` |
| `listCategoryMessages` | `GET /chat/categories/{categoryId}/messages`, com `cursor` e `limit` | `application/saved_message_service.py` |

As rotas ficam em `api/routes/saved_messages.py`, e os esquemas, em `api/schemas/saved_messages.py`. `getConversation` passa a trazer `pinnedMessages` e `viewer.canPinMessages`, e as mensagens lidas pela própria pessoa trazem `viewerMarks` (`application/viewer_marks.py`).

- **Tabelas.** A migração `20261210_chat034` cria `pinned_messages`, `favorite_messages`, `message_categories` e `message_category_marks`. Tudo sai pelo `CASCADE` quando a mensagem, a conversa ou a categoria sai; excluir a categoria não apaga mensagens.
- **Fixadas.** A gravação trava a conversa (a mesma trava do `sendMessage`), apaga as vencidas, confere o limite de 3 (com 3, substitui a fixada há mais tempo entre as que quem fixa não vê, ou recusa se ele vê as 3) e grava; fixar de novo a mesma mensagem troca só o prazo. O prazo é conferido na consulta, sem rotina: a fixada vencida deixa de ser devolvida e é apagada na próxima gravação. Cada pessoa só vê as fixadas gravadas desde a entrada do período vigente dela.
- **Evento.** Quando as fixadas mudam, a mesma transação emite `pg_notify('chat_realtime', ...)` com o aviso `pinnedMessages` (`infrastructure/realtime/postgres_notifier.py`). Cada instância monta a lista de cada destinatário conectado, filtrada pela entrada dele, e envia `conversation.pinnedMessagesUpdated` (`application/pinned_fanout.py`). A recusa desfaz a transação e não envia nada; desafixar o que não está fixado também não. Favoritas e categorias não têm evento.
- **Categorias.** Até 20 por pessoa, sob a trava da pessoa (`pg_advisory_xact_lock`), com nome de 1 a 40 caracteres. O nome repetido é conferido pela `name_key` (NFKC, espaços internos reduzidos e `casefold`; acentos contam), em `domain/saved_messages.py`. A categoria de outra pessoa responde como inexistente (404 `MESSAGE_CATEGORY_NOT_FOUND`).
- **Logs.** `infrastructure/saved_messages_log.py` registra em JSON, com a correlação, a ação e os identificadores (`chat_pinned_messages`, `chat_saved_message` e `chat_message_category`); a distribuição do evento usa o `chat_realtime_fanout` do tempo real. O nome da categoria e o texto da mensagem nunca vão a log, conferido em `tests/integration/test_no_sensitive_data_in_logs.py`.
- **Auditoria.** Fixar, favoritar e categorizar não geram evento de auditoria nem item do histórico da conversa ([pesquisa, R12](../../specs/034-mensagens-categorizadas/research.md#r12-auditoria-histórico-e-logs)).

## Prévia de links

A [SPEC-032 — Formatação e prévia de links](../../specs/032-formatacao-e-previa-de-links/spec.md) acrescenta `createLinkPreview` e `getLinkPreviewImage`; as regras estão no [plano da SPEC-032](../../specs/032-formatacao-e-previa-de-links/plan.md) e no [ADR-051 — Prévia de links no Chat](../../docs/02-arquitetura/adrs/ADR-051-previa-de-links-no-chat.md). A busca fica em `infrastructure/link_preview/`, com um cliente HTTP próprio, separado dos clientes internos, e o log `chat_link_preview_fetch` e `chat_link_preview_image` em `link_preview_log.py`.

O serviço passa a precisar de saída para a internet nas portas 80 e 443. Os metadados da nuvem e os endereços internos ficam bloqueados pelo próprio código; os domínios públicos do SURA entram em `CHAT_LINK_PREVIEW_BLOCKED_HOSTS` em cada ambiente.

| Variável | Para |
| --- | --- |
| `CHAT_LINK_PREVIEW_ENABLED` | `false` desliga a busca e a imagem da prévia (padrão `true`). |
| `CHAT_LINK_PREVIEW_TTL_SECONDS` | Validade da prévia ainda não usada num envio (padrão 3600). |
| `CHAT_LINK_PREVIEW_MAX_PER_MINUTE` | Pedidos de prévia por colaborador por minuto (padrão 20). |
| `CHAT_LINK_PREVIEW_PAGE_TIMEOUT_SECONDS` e `CHAT_LINK_PREVIEW_PAGE_MAX_BYTES` | Tempo total e bytes lidos da página (padrões 2,5 e 524288). |
| `CHAT_LINK_PREVIEW_IMAGE_TIMEOUT_SECONDS` e `CHAT_LINK_PREVIEW_IMAGE_MAX_BYTES` | Tempo total e bytes da imagem na origem (padrões 3 e 5242880). |
| `CHAT_LINK_PREVIEW_MAX_REDIRECTS` | Redirecionamentos seguidos por busca (padrão 3). |
| `CHAT_LINK_PREVIEW_BLOCKED_HOSTS` | Domínios que a busca nunca acessa, separados por vírgula, com os subdomínios. Os servidores das URLs-base da configuração já ficam bloqueados. |
| `CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS` | Nomes liberados para a busca nos testes, separados por vírgula, inclusive em porta alta. Só em `SURA_ENV` `local` e `test`; em outro ambiente, o serviço não sobe com ela preenchida. |

## Edição e exclusão de mensagens

A [SPEC-031 — Edição e exclusão de mensagens](../../specs/031-edicao-e-exclusao-de-mensagens/spec.md) acrescenta `editMessage` (`PATCH /chat/conversations/{conversationId}/messages/{messageId}`, com `body`) e `deleteMessage` (`DELETE` no mesmo caminho) do [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e o evento `message.updated` (operação `enviarMensagemAlterada`) do [Contrato WebSocket de Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml). As decisões técnicas estão no [plano da SPEC-031](../../specs/031-edicao-e-exclusao-de-mensagens/plan.md); a retenção e a exclusão, no ADR-059.

- O caso de uso fica em `application/message_change_service.py`; as regras puras (prazo, autor, recusas), em `domain/message.py`. A transação trava a linha da mensagem, o que serializa a edição e a exclusão da mesma mensagem.
- O prazo é contado do envio pelo relógio do banco e vale para editar e excluir; depois dele, 409 `MESSAGE_WINDOW_EXPIRED`. Cada resposta traz `editableUntil` ao autor.
- A edição guarda o texto anterior em `message_versions` e marca `editedAt`. O mesmo texto que a mensagem já tem responde 200 sem gravar nada, sem aviso e sem auditoria.
- A exclusão é lógica: `body` e as versões ficam no banco, e as leituras devolvem só o aviso (`deletion`), no mesmo `seq`, sem mudar `lastActivityAt` nem a ordem da lista. Excluir de novo responde 200 com o mesmo aviso; editar a excluída responde 404 `MESSAGE_NOT_FOUND`.
- Cada mudança gravada emite `message.updated` pelo mesmo `pg_notify('chat_realtime', ...)` do envio, entregue depois do commit, e a auditoria (`ChatMessageEdited` ou `ChatMessageDeleted`, em "Alterações de cadastro") sai depois do commit. Nem o log nem a auditoria levam o texto antigo ou o novo; `tests/integration/test_no_sensitive_data_in_logs.py` confere isso.
- A mensagem de outra pessoa é a remoção pela moderação ([ADR-063](../../docs/02-arquitetura/adrs/ADR-063-moderacao-e-fixacao-de-mensagens-no-chat.md)), a qualquer tempo: em grupos e canais manuais, pelo dono ou por quem tem `chat.messages.moderate`; nos canais geral e da propriedade, só com a permissão. Sem ela, em grupo ou canal, responde 403 com `requiredPermission: chat.messages.moderate`; na conversa 1 pra 1, 409 `CONVERSATION_ACTION_NOT_ALLOWED`. A regra é a mesma de `viewer.canModerateMessages` (`domain/conversation.py`), e a auditoria é `ChatMessageRemovedByModeration`, com `messageAuthorId`. A própria mensagem segue a regra do autor, com prazo, também para quem modera.

| Variável | Para |
| --- | --- |
| `CHAT_MESSAGE_EDIT_WINDOW_SECONDS` | Prazo, em segundos, para o autor editar e excluir a própria mensagem, contado do envio (pesquisa R3; DEC-004 q1). Padrão 900 (15 minutos); mínimo 1. |

## Status de entrega e leitura

A [SPEC-025 — Status de envio, entrega e leitura](../../specs/025-status-de-entrega-e-leitura/spec.md) acrescenta `deliveryStatus` (e, no grupo, `readCount` e `recipientsCount`) nas mensagens do próprio colaborador, a operação `getMessageInfo` do [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), a confirmação `confirmDelivery` e o evento `receipt.updated` do [Contrato WebSocket de Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml). As decisões técnicas estão no [plano da SPEC-025](../../specs/025-status-de-entrega-e-leitura/plan.md).

- **Tabela `message_receipts`** (migração `20261210_chat_s025_recibos`): uma linha por mensagem e destinatário, criada na primeira entrega, com `delivered_at` e `read_at`, que nunca mudam depois de gravados (`INSERT ... ON CONFLICT` que só preenche o que está nulo). A chave estrangeira para `messages` tem `ON DELETE CASCADE`. A coluna `conversation_participants.delivered_seq` marca até onde a entrega implícita já gravou, para a lista de conversas não varrer o histórico.
- **Onde se grava:** a regra fica em `application/receipt_service.py`, e as regras puras (quem conta, status resumido, contagens), em `domain/receipts.py`. A entrega vem da confirmação pela conexão e das buscas (`listConversations`, `getConversation` e `listConversationMessages`), numa transação curta própria cuja falha só vai ao log. A leitura vem do avanço do `last_read_seq` (`markConversationRead` e `sendMessage`), na mesma transação. O canal nunca tem recibo.
- **Solicitações:** a situação vem da porta `RequestStatusReader`. O adaptador `infrastructure/request_status_reader.py` responde `accepted` até o código da SPEC-023 entrar; a leitura no aceite (`record_read_on_accept`) ainda não tem quem a chame.
- **Confirmação pelo WebSocket:** `{"action": "confirmDelivery", "messageId": ...}` é tratada no mesmo laço do `ping`, uma de cada vez, sem resposta; a inválida é ignorada sem fechar a conexão.
- **Aviso `receipts`:** cada gravação que muda algum recibo manda, na mesma transação, `pg_notify('chat_realtime', ...)` com o tipo `receipts` e só identificadores (conversa, destinatário e intervalo de `seq`). A escuta o põe na fila da conversa, depois do `message` que o precedeu, e `application/receipt_fanout.py` entrega `receipt.updated` só às conexões do autor, em lotes de até 100 mensagens.
- **Logs:** `chat_receipts_recorded`, `chat_receipts_failed` e `chat_realtime_receipts_fanout`, só com identificadores e quantidades.

## Presença

A [SPEC-027 — Indicadores de presença](../../specs/027-indicadores-de-presenca/spec.md) acrescenta a assinatura `presence.subscribe` e o evento `presence.updated` do [Contrato WebSocket de Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml). As decisões técnicas estão no [plano da SPEC-027](../../specs/027-indicadores-de-presenca/plan.md) e na [pesquisa](../../specs/027-indicadores-de-presenca/research.md).

- **Tabela `chat_presence_connections`** (migração `20261218_chat_s027_presenca`): uma linha por conexão aberta, com o colaborador, a instância e `expires_at`. É `UNLOGGED`: não vai ao WAL nem às réplicas e é esvaziada se o PostgreSQL cair sem parar direito; o batimento seguinte de cada instância a refaz. A mesma migração acrescenta `realtime_tickets.can_contact_restricted`, a permissão de quem recebe, resolvida no pedido do ticket.
- **Ciclo:** a abertura grava a linha; o fechamento põe a linha em carência (`is_open = false`); cada instância renova as próprias linhas a cada batimento; a varredura apaga as vencidas com `FOR UPDATE SKIP LOCKED` e avisa quem ficou sem linha válida. Todas as horas vêm do `now()` do banco. No desligamento, as linhas da instância vão para a carência.
- **Onde fica:** a regra do estado visível e a validação da assinatura ficam em `domain/presence.py`; a orquestração, em `application/presence_service.py`; o banco, em `infrastructure/postgres_presence_repository.py`. O roteador `application/realtime_notice_router.py` separa os avisos `presence` dos demais do canal `chat_realtime`.
- **Aviso `presence`:** leva só o `userId`. Cada instância relê o estado e entrega `presence.updated` só às conexões que assinam o colega e só quando o estado mudou para aquela conexão.
- **Perfil restrito:** a marcação do colega vem do cache de perfis (`ProfileResolver.chat_permissions`), pelo adaptador `infrastructure/clients/restricted_profile_lookup.py`; se não puder ser conferida, o colega fica `hidden`.
- **Logs:** `chat_presence_subscribed`, `chat_presence_delivered`, `chat_presence_swept` e `chat_presence_failure`, só com quantidades: nunca o colaborador nem a hora de entrada ou saída.

| Variável | Uso |
| --- | --- |
| `CHAT_PRESENCE_HEARTBEAT_SECONDS` | Intervalo do batimento de cada instância (padrão 10). |
| `CHAT_PRESENCE_TTL_SECONDS` | Validade da linha renovada pelo batimento (padrão 30); precisa ser maior que o batimento. |
| `CHAT_PRESENCE_GRACE_SECONDS` | Carência depois do fechamento, para a reconexão rápida não virar ausente (padrão 15). |
| `CHAT_PRESENCE_SWEEP_SECONDS` | Intervalo da varredura das linhas vencidas (padrão 5). |

O aviso `presence` chega pela mesma escuta `LISTEN` do tempo real, que precisa de conexão direta ao PostgreSQL, sem *pooler* em modo de transação.

## Busca no histórico

A [SPEC-033 — Busca no histórico](../../specs/033-busca-no-historico/spec.md) acrescenta `searchMessages` (`GET /chat/search/messages`) e `listSearchPeople` (`GET /chat/search/people`) do [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml). As decisões técnicas estão no [plano da SPEC-033](../../specs/033-busca-no-historico/plan.md).

- **Coluna e índice** (migração `20261217_chat033`): `messages.search_text`, o `body` sem formatação, sem acento, sem caixa e com os símbolos trocados por espaço (`search_document`, em `domain/message_search.py`), e o índice GIN parcial `ix_messages_search_text` sobre `to_tsvector('simple'::regconfig, search_text)`, sem a mensagem excluída. Sem extensão do PostgreSQL. A coluna é gravada no envio e na edição, na mesma instrução; a exclusão lógica e o expurgo não precisam de passo próprio.
- **Consulta** (`infrastructure/postgres_message_search_repository.py`): junta as mensagens aos períodos de quem busca, com a mesma regra da leitura da conversa; a conversa excluída de Solicitações fica de fora, e a pendente e a arquivada vêm com `requestStatus`. As palavras são achadas pelo começo, em frase: o índice escolhe as mensagens com todas as palavras, e a ordem é conferida depois, só até encher a página.
- **Pessoas do filtro:** quem esteve na conversa enquanto a pessoa podia lê-la, mais ela mesma, com os nomes do cache de perfis (`lookupUserDirectory`).
- **Log:** uma linha `chat_search` por chamada, com a operação, se houve texto, os filtros como verdadeiro ou falso, a quantidade e o tempo; nunca o texto buscado, o trecho, o nome da categoria nem a pessoa filtrada.
- **Preenchimento das mensagens antigas.** As mensagens gravadas antes da migração ficam com `search_text` nulo e não são achadas até a rotina `chat-search-backfill` rodar. Ela roda uma vez, depois do deploy, em lotes de `CHAT_SEARCH_BACKFILL_BATCH_SIZE` (padrão 500, de 1 a 10.000), com `FOR UPDATE SKIP LOCKED`, e termina; é idempotente. Sem agendador na nuvem, roda à mão na implantação; no Compose, o serviço `chat-search-backfill` a roda uma vez a cada `up`. A linha de log `chat_search_backfill_finished` traz a quantidade, os lotes e a duração, sem texto nem identificador; o código de saída é 1 na configuração inválida (nada é gravado) ou quando um lote falha.

```bash
python -m chat_api.jobs.backfill_search_text
```

| Variável | Para |
| --- | --- |
| `CHAT_SEARCH_BACKFILL_BATCH_SIZE` | Mensagens por lote do `chat-search-backfill` (padrão 500, de 1 a 10.000). |

## Não lidas e silêncio

A [SPEC-028 — Notificações e silenciar conversa](../../specs/028-notificacoes/spec.md) acrescenta, no bloco A do [plano](../../specs/028-notificacoes/plan.md), `unreadCount` e `mute` em `listConversations` e `getConversation`, as operações `getChatUnreadSummary` (`GET /chat/unread-summary`), `muteConversation` e `unmuteConversation` (`PUT` e `DELETE /chat/conversations/{conversationId}/mute`) do [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e o evento `notificationState.updated` do [Contrato WebSocket de Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml). Os avisos por push, do bloco B, estão em [Avisos por push](#avisos-por-push).

- **Tabela `conversation_mutes`** (migração `20261218_chat_s028_silencio`): um silêncio por período de participação (`participant_id`, com `ON DELETE CASCADE`), com `duration`, `muted_until` (nulo só em `always`) e `muted_at`. O silêncio vencido não é apagado por rotina: a consulta só considera o vigente (`duration = 'always'` ou `muted_until > now()`), e silenciar de novo substitui a linha. Quem sai e volta à conversa começa sem silêncio, porque o período é outro.
- **Onde fica a regra:** o prazo, em `domain/mute.py`; a gravação e as consultas, em `infrastructure/postgres_mute_repository.py`; os casos de uso e o total, em `application/notification_state_service.py`; as rotas, em `api/routes/notifications.py`.
- **Contador e total:** `unreadCount` é `last_seq - last_read_seq` do período vigente, menos as respostas em thread desse intervalo, que ficam fora da lista principal (SPEC-030, N7; índice parcial `ix_messages_thread_seq`, migração `chat_s028_thread`); zero para quem saiu. O total soma os períodos vigentes sem as conversas silenciadas e só com `request_status` nulo ou `accepted`: Solicitações, Arquivadas e excluídas ficam de fora.
- **Aviso `notificationState`:** `markConversationRead` (só quando a marca avança), `muteConversation` e `unmuteConversation` (só quando havia silêncio vigente) mandam, na mesma transação, `pg_notify('chat_realtime', ...)` com o tipo `notificationState` e só identificadores. Os avisos da mesma pessoa entram numa fila própria (`notice_queue_key`), e `application/notification_state_fanout.py` lê o estado na hora e entrega `notificationState.updated` só às conexões dela, em qualquer instância. A mensagem nova não gera o evento: o aplicativo soma sozinho.

## Avisos por push

No bloco B da SPEC-028, cada mensagem nova vira avisos publicados no Serviço de Notificações da [SPEC-040](../../specs/040-notificacoes-do-sura/spec.md), com os tipos `chat.message`, `chat.mention`, `chat.everyoneMention` e `chat.request` do [Contrato OpenAPI de Notificações](../../docs/04-contratos/openapi/notificacoes.openapi.yaml). Os textos do push ficam no catálogo do `notifications-api`; o Chat manda só identificadores, o tipo e o nome da conversa, nunca o texto da mensagem nem o nome de um anexo.

- **Quem recebe e com que tipo:** `domain/notification_rules.py` decide, para cada participante vigente menos o autor, pela ordem da pesquisa R5 do plano: a solicitação já aberta ou arquivada não avisa; a solicitação nova dá `chat.request`; menção e @todos avisam mesmo com a conversa silenciada; a conversa silenciada não avisa; o resto recebe `chat.message`, com `pendingCount`. A resposta em thread só avisa a plateia que a SPEC-030 devolve em `thread_audience_user_ids` (autor da raiz, quem já respondeu e os mencionados); o @todos na thread chama todos. Acima de 500 destinatários, o evento é dividido, com `eventKey` `<messageId>:<tipo>:<parte>`.
- **Gravação e publicação:** `application/notification_publisher.py` grava os eventos em `notification_outbox` (migração `20261219_chat_s028_avisos`) na mesma transação de `sendMessage`; depois da resposta ao autor, a rota os publica pelo cliente `infrastructure/clients/notifications_api_publisher.py`, com o token de serviço (ADR-031). Uma falha na publicação nunca desfaz a mensagem: o pedido fica gravado, e a rotina `jobs/publish_notifications.py` repete.
- **Rotina:** no Compose, o serviço `chat-notifications` roda a rotina a cada `CHAT_NOTIFICATIONS_INTERVAL_SECONDS` (padrão 30).

| Variável | Uso |
| --- | --- |
| `CHAT_NOTIFICATIONS_API_URL` | Endereço do Serviço de Notificações, com `/api/v1` (padrão `http://localhost:8060/api/v1`). |
| `CHAT_NOTIFICATIONS_INTERVAL_SECONDS` | Só no Compose: intervalo do laço do `chat-notifications` (padrão 30). |

## Anexos

A [SPEC-029 — Envio de arquivos](../../specs/029-envio-de-arquivos/spec.md) acrescenta os tipos `image`, `document` e `audio`, o campo `attachments` em `sendMessage` e na `Message`, e a operação `getMessageAttachmentUrl` (`GET /chat/conversations/{conversationId}/messages/{messageId}/attachments/{attachmentId}/url`) do [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml). As decisões técnicas estão no [plano da SPEC-029](../../specs/029-envio-de-arquivos/plan.md) e na [pesquisa](../../specs/029-envio-de-arquivos/research.md). O arquivo é enviado pelo aplicativo direto ao Serviço de Arquivos; o Chat guarda só a referência.

- **Tabelas** (migração `20261217_chat029`): `message_attachments`, um anexo por linha, com a posição no álbum, o tipo, o `contentType`, o tamanho, o nome (só no documento), a duração (só no áudio) e o estado (`verifying`, `available` ou `rejected`), e `pending_file_unlinks`, os vínculos ainda por desfazer no Serviço de Arquivos, sem chave para `messages`.
- **Envio** (`application/attachment_service.py`, `AttachmentLinker`): a forma do pedido é conferida antes de qualquer chamada; depois, fora da transação da conversa e em paralelo, o resumo de cada arquivo (`getFileSummary`) e o vínculo à mensagem (`linkFile`, com o `messageId` gerado antes). A gravação falha ou outro envio com o mesmo `clientMessageId` grava primeiro: os vínculos são desfeitos (`unlinkFile`), e o que o Serviço de Arquivos não desfizer na hora entra em `pending_file_unlinks`. Sem o Serviço de Arquivos, o envio responde 503 sem gravar nada.
- **Chamadas ao Serviço de Arquivos** (`infrastructure/clients/files_api_summary.py` e `files_api_link.py`): com o token de serviço do ADR-031 e, quando há, o access token de quem pediu em `X-Forwarded-Authorization`, que o `files-api` exige nas rotas internas de `local` e `test`. A rotina chama sem ele.
- **Leitura:** o anexo vem na `Message`, sem URL e sem `fileId`. O `rejected` só aparece para o autor; sem nenhum anexo visível, o campo fica ausente. A mensagem excluída não traz anexos. A URL de 15 minutos sai em `getMessageAttachmentUrl`, para quem lê a mensagem: 404 para quem nunca participou (conversa) e para mensagem fora dos períodos, excluída, anexo de outra mensagem ou reprovado (mensagem); 409 `FILE_IN_QUARANTINE` em verificação.
- **Verificação** (rotina `chat-attachments`, `jobs/verify_attachments.py`): lê os anexos `verifying` em lotes com `FOR UPDATE SKIP LOCKED` e pergunta ao Serviço de Arquivos (`issueFileReadUrl`): 200 vira `available` (com o tipo e o tamanho do resumo novo, porque a HEIC vira JPEG), 404 vira `rejected`, 409 continua, e o que passou do prazo sem resposta vira `rejected`, com alerta no log. Cada mudança avisa `message.updated`. A leitura de um anexo em verificação também confere o estado, no máximo uma vez a cada 5 segundos por anexo e instância.
- **Expurgo e desvínculos pendentes:** a `chat-message-purge` registra `AttachmentPurgeExtension`: os anexos do lote entram em `pending_file_unlinks` na transação do lote e saem pela chave estrangeira. Depois do expurgo, a mesma rotina desfaz os vínculos pendentes, fora de transação; o que falhar fica, com `attempts` somado, para o dia seguinte, e a linha `chat_attachment_unlink` registra as quantidades. O arquivo sem vínculo sai em 24 horas no Serviço de Arquivos (ADR-015).
- **Antivírus por ambiente:** a verificação é do Serviço de Arquivos (ADR-023). Onde o antivírus está desligado, o `files-api` não aceita o upload de documento; o envio com esse `fileId` recebe 400 em `attachments`, sem configuração própria no Chat.
- **Log:** `chat_attachment_send`, `chat_attachment_status`, `chat_attachment_url` e `chat_attachment_unlink`, com tipo, quantidade e resultado; nunca o nome do arquivo, o `fileId`, a legenda nem a URL.
- **Edição:** mensagem com anexo não é editável (409 `KIND_NOT_EDITABLE`); a legenda da imagem entra na busca, o nome do arquivo não.

```bash
python -m chat_api.jobs.verify_attachments
```

| Variável | Para |
| --- | --- |
| `CHAT_ATTACHMENT_VERIFY_TIMEOUT_SECONDS` | Prazo sem resposta da verificação até reprovar o anexo (padrão 1800, 30 minutos). |
| `CHAT_ATTACHMENT_VERIFY_BATCH_SIZE` | Anexos por lote da verificação (padrão 50). |
| `CHAT_ATTACHMENT_VERIFY_INTERVAL_SECONDS` | Só no Compose: intervalo do laço do `chat-attachments` (padrão 5). |

## Como rodar

Com o Compose da raiz, o serviço sobe com o banco, as migrações (`chat-api-init`), o registro do catálogo (`chat-api-catalogo`) e as rotinas `chat-member-reconciliation`, `chat-message-purge`, `chat-search-backfill` e `chat-notifications`; o acesso é pelo gateway, em `/api/v1/chat/`. Veja o [README da raiz](../../README.md).

Fora do Docker, copie `.env.example` para `.env`, ajuste as URLs e rode:

```bash
cd services/chat-api
python -m pip install -e "../../packages/python/sura-common[dev]" -e ".[dev]"
alembic upgrade head
uvicorn chat_api.main:app --port 8040
```

No Windows, o driver assíncrono do PostgreSQL usado pela escuta exige o laço de eventos *selector*, e o uvicorn sem `--reload` usa o *proactor*: rode com `--reload` ou pelo Docker para testar o tempo real. No Linux, como no Compose, não há diferença.

O registro do catálogo de permissões (`chat.generalChannel.publish`, `chat.channels.create`, `chat.channels.manage` e `chat.messages.moderate`) roda com:

```bash
python -m chat_api.jobs.register_permission_catalog
```

## Testes

```bash
python -m ruff check services/chat-api/src services/chat-api/tests services/chat-api/alembic
python -m pytest services/chat-api
```

- `tests/unit`: domínio, `ProfileResolver` e registro do catálogo.
- `tests/contract`: respostas conferidas contra o contrato de Chat.
- `tests/integration`: banco e clientes HTTP. Rodam só com as variáveis abaixo; sem elas, ficam pulados.
- Os testes da busca da prévia (`tests/integration/test_link_preview_fetch.py`, `test_link_preview_rebinding.py` e a parte sem banco de `test_link_preview_no_sensitive_data_in_logs.py`) rodam sem variável: sobem um servidor HTTP em `127.0.0.1`, numa porta alta, alcançado pelo nome `pagina-de-teste`, liberado por `CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS` e levado ao `127.0.0.1` por um resolvedor de teste. Nada sai para a internet.

| Variável | Para |
| --- | --- |
| `CHAT_TEST_POSTGRES_URL` | PostgreSQL vazio e descartável, de preferência com o usuário da aplicação, dono do banco e sem ser superusuário (ex.: `postgresql+psycopg://sura_chat:SENHA@127.0.0.1:5432/chat_test`). O esquema `public` é recriado a cada sessão. |
| `CHAT_E2E_GATEWAY_URL`, `CHAT_E2E_ACCESS_TOKEN` e `CHAT_E2E_CONVERSATION_ID` | Teste de ponta a ponta do tempo real pelo gateway local (`tests/integration/test_realtime_end_to_end.py`): endereço do gateway (ex.: `http://localhost:8080`), access token de um colaborador ativo, obtido pelo login, e uma conversa em que ele pode escrever. Com o Compose no ar. |
| `CHAT_PERF_SEARCH` | Com `1`, roda a medida do SC-001 da busca (`tests/integration/test_search_performance.py`, 200 mil mensagens, cerca de 30 segundos), fora da suíte padrão. |
| `CHAT_TEST_TOXIPROXY_URL` | API de controle do Toxiproxy (`http://127.0.0.1:8474`), com os mocks de Estrutura, Usuários e Arquivos nas portas 8666, 8667 e 8668, como no Compose (`up -d toxiproxy`). |

O CI roda o lint e todos os testes, inclusive os de integração: sobe um PostgreSQL de serviço, com o usuário `sura_chat`, e os mocks Prism com o Toxiproxy, no mesmo layout de portas do Compose.
