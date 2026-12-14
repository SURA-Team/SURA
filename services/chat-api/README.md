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

- O que outra spec guardar no banco do Chat ligado a uma mensagem sai pela chave estrangeira para `messages.id` (`ON DELETE CASCADE`, ou `SET NULL` quando o dado fica sem a citação). O que precisa de ação fora do banco, como o desvínculo dos anexos, registra uma `MessagePurgeExtension` em `EXTENSIONS`, em `jobs/purge_expired_messages.py`; na SPEC-026 a lista é vazia. A falha de uma extensão desfaz o lote.
- Cada execução escreve uma linha JSON de log técnico (`chat_message_purge_finished`) com o corte, o prazo, a quantidade apagada, os lotes e a duração, sem identificar mensagens nem conversas. O código de saída é 1 quando a configuração é inválida, sem apagar nada, ou quando um lote falha; o que sobrou sai na execução seguinte.
- **Agendamento.** A rotina faz uma passagem e termina: precisa rodar uma vez por dia. No Compose, o serviço `chat-message-purge` a repete a cada `CHAT_MESSAGE_PURGE_INTERVAL_SECONDS`. Na nuvem, o agendamento diário fica fora do repositório até haver Terraform (ADR-024) e precisa ser criado à mão em cada ambiente: com uma execução por dia, nenhuma mensagem passa de 5 anos e 30 dias (SC-003), mesmo com falhas em dias seguidos.

| Variável | Para |
| --- | --- |
| `CHAT_MESSAGE_RETENTION_MONTHS` | Prazo de guarda, em meses contados do envio (padrão 60, mínimo 1). Zero, negativo ou texto impedem a carga da configuração. Diminuir o prazo apaga de vez, na execução seguinte, o que já passou do novo prazo (ADR-059). |
| `CHAT_MESSAGE_PURGE_BATCH_SIZE` | Mensagens apagadas por lote (padrão 500). |
| `CHAT_MESSAGE_PURGE_INTERVAL_SECONDS` | Só no Compose: intervalo do laço do `chat-message-purge` (padrão 86400, 1 dia). |

## Como rodar

Com o Compose da raiz, o serviço sobe com o banco, as migrações (`chat-api-init`), o registro do catálogo (`chat-api-catalogo`) e as rotinas `chat-member-reconciliation` e `chat-message-purge`; o acesso é pelo gateway, em `/api/v1/chat/`. Veja o [README da raiz](../../README.md).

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
