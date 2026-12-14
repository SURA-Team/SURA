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
|-- jobs/            registro do catálogo de permissões e rotina de reconciliação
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

## Como rodar

Com o Compose da raiz, o serviço sobe com o banco, as migrações (`chat-api-init`), o registro do catálogo (`chat-api-catalogo`) e a rotina `chat-member-reconciliation`; o acesso é pelo gateway, em `/api/v1/chat/`. Veja o [README da raiz](../../README.md).

Fora do Docker, copie `.env.example` para `.env`, ajuste as URLs e rode:

```bash
cd services/chat-api
python -m pip install -e "../../packages/python/sura-common[dev]" -e ".[dev]"
alembic upgrade head
uvicorn chat_api.main:app --port 8040
```

No Windows, o driver assíncrono do PostgreSQL usado pela escuta exige o laço de eventos *selector*, e o uvicorn sem `--reload` usa o *proactor*: rode com `--reload` ou pelo Docker para testar o tempo real. No Linux, como no Compose, não há diferença.

O registro do catálogo de permissões (`chat.generalChannel.publish`, `chat.channels.create` e `chat.channels.manage`) roda com:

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

| Variável | Para |
| --- | --- |
| `CHAT_TEST_POSTGRES_URL` | PostgreSQL vazio e descartável, de preferência com o usuário da aplicação, dono do banco e sem ser superusuário (ex.: `postgresql+psycopg://sura_chat:SENHA@127.0.0.1:5432/chat_test`). O esquema `public` é recriado a cada sessão. |
| `CHAT_E2E_GATEWAY_URL`, `CHAT_E2E_ACCESS_TOKEN` e `CHAT_E2E_CONVERSATION_ID` | Teste de ponta a ponta do tempo real pelo gateway local (`tests/integration/test_realtime_end_to_end.py`): endereço do gateway (ex.: `http://localhost:8080`), access token de um colaborador ativo, obtido pelo login, e uma conversa em que ele pode escrever. Com o Compose no ar. |
| `CHAT_TEST_TOXIPROXY_URL` | API de controle do Toxiproxy (`http://127.0.0.1:8474`), com os mocks de Estrutura, Usuários e Arquivos nas portas 8666, 8667 e 8668, como no Compose (`up -d toxiproxy`). |

O CI roda o lint e todos os testes, inclusive os de integração: sobe um PostgreSQL de serviço, com o usuário `sura_chat`, e os mocks Prism com o Toxiproxy, no mesmo layout de portas do Compose.
