# Plano de implementação: Envio e recebimento de mensagens em tempo real

**Branch da spec**: `feat/SPEC-024-mensagens-em-tempo-real` | **Data**: 2026-12-02 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/024-mensagens-em-tempo-real/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

O colaborador envia uma mensagem de texto e os participantes da conversa a recebem na hora. A spec cresce sobre o `chat-api` e as conversas da [SPEC-022](../022-conversas/spec.md), ainda em PR (#159).

- **Envio pelo REST.** A operação nova `sendMessage` grava a mensagem uma vez só, pelo `clientMessageId` gerado no aparelho. A gravação recebe a data e hora e a posição `seq` do servidor, e o envio aplica a mesma regra de quem escreve da SPEC-022.
- **Recebimento pelo WebSocket.** A conexão é a API WebSocket do API Gateway. Depois do commit, o `chat-api` distribui o evento `message.created` às conexões abertas dos participantes pela API de gerenciamento de conexões, sem guardar socket.
- **Autenticação da conexão.** A conexão abre com um ticket de uso único e vale até o `exp` do access token, sem estender a sessão do ADR-005.
- **Recuperação.** A entrega é de no máximo uma vez. O aparelho recupera pelo REST o que perdeu, pela lacuna no `seq`, ao reconectar e ao voltar ao primeiro plano.
- **Não lida.** A lista de conversas ganha a última mensagem e a indicação de não lida, por `last_read_seq` no período de participação.

As decisões de mão única estão no ADR-043, e as técnicas, com as alternativas, na [pesquisa](research.md).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no backend; JavaScript (React Native com Expo 58) no aplicativo.

**Dependências principais**:

- `chat-api`: as da SPEC-022, mais o `boto3` para a API de gerenciamento de conexões do API Gateway. O `boto3` já é usado pelo `files-api` e pelo `auth-api`.
- Emulador local `realtime-gateway`: Starlette, `httpx` e `uvicorn`, só no Docker Compose.
- Aplicativo: nenhuma dependência nova. Usa o `WebSocket` do React Native, o `expo-network` e o `expo-crypto`, já instalados.

**Armazenamento**: PostgreSQL, banco `sura_chat` da SPEC-022 (ADR-001). Migração nova com `messages`, `realtime_tickets`, `realtime_connections`, `conversations.last_seq` e `conversation_participants.last_read_seq`, conforme o [modelo de dados](data-model.md). Sem Redis ([pesquisa, R12](research.md#r12-registro-das-conexões-no-banco-do-chat)).

**Testes**:

- `chat-api`, em `tests/unit`: texto, quem envia, `seq`, prazo da conexão e ticket.
- `chat-api`, em `tests/contract`: cada operação REST nova contra o Contrato OpenAPI de Chat, e cada evento enviado contra o [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml), validado com JSON Schema.
- `chat-api`, em `tests/integration`: banco, índices únicos, envios concorrentes na mesma conversa, idempotência, ticket de uso único e distribuição de ponta a ponta pelo emulador `realtime-gateway` no Compose.
- Aplicativo: Jest e React Native Testing Library, com o mock de cliente e o mock da conexão em tempo real.

**Plataforma alvo**: `chat-api` no ECS com Fargate (ADR-002), atrás da API REST e da API WebSocket do API Gateway; aplicativo Android, iOS e web.

**Partes afetadas**:

- `services/chat-api`: mensagens, ticket, conexões, distribuição, limpeza na rotina de reconciliação e fechamento das conexões em `syncChatMember`;
- `infra/compose`: o emulador `realtime-gateway`, o encaminhamento `/api/v1/chat/realtime` no gateway local e a variável do endereço de gerenciamento;
- `infra/docker`: o arquivo de contêiner do emulador;
- `apps/mobile`: cliente REST e em tempo real, mock, estado de conexão e telas da conversa e da lista;
- `.env.example`;
- no acervo: o Contrato WebSocket do Chat (novo), o Contrato OpenAPI de Chat (acréscimos, depois do merge da SPEC-022), o README dos contratos e o ADR-043.

A infraestrutura da AWS (API WebSocket, integração privada, segredo e permissão de gerenciar conexões) fica fora: o repositório ainda não tem Terraform. O ADR-043 lista o que ela precisa.

**Metas de desempenho**:

- SC-001: em 95% dos envios, entrega aos conectados em até 2 segundos. `sendMessage` com p95 abaixo de 300 ms com as dependências respondendo. A distribuição em paralelo, até 50 chamadas simultâneas, cada uma com timeout de 2 segundos ([pesquisa, R5](research.md#r5-entrega-em-tempo-real-sem-perder-mensagem-confirmada)).
- SC-004: recuperação depois de 10 minutos sem conexão em até 5 segundos. São uma chamada a `listConversations` e uma a `listConversationMessages` na conversa aberta, cada uma com p95 abaixo de 500 ms.

**Restrições**:

- o servidor aplica a regra de quem escreve também na chamada direta à API (FR-003, princípio VIII). Na conversa 1 pra 1, a situação do colega é conferida no Serviço de Usuários na hora do envio, sem o cache de perfis da SPEC-022 ([pesquisa, R11](research.md#r11-quem-envia-a-mesma-regra-de-viewercanpublish));
- o access token nunca vai na URL da conexão, e o texto das mensagens, o ticket e o segredo do API Gateway nunca vão a log (princípio IV);
- a conexão em tempo real não estende a sessão (ADR-005 e ADR-043);
- nada do Chat fica guardado no aparelho (DEC-017 q4).

**Escala e escopo**: o acervo não registra o número de colaboradores nem o de conexões simultâneas.

- O desenho cresce com as conexões abertas, e não com os participantes: a distribuição só alcança quem está conectado.
- O paralelismo da distribuição é configurável (`CHAT_REALTIME_FANOUT_CONCURRENCY`).
- O canal geral, a maior conversa, só recebe de quem tem `chat.generalChannel.publish`.

São 4 operações REST públicas e 2 de integração no contrato de Chat, 2 eventos e o `ping` no contrato WebSocket, e as telas dos frames CHAT 24.01 a 24.11.

## Verificação da constituição

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. Sem violação; dois itens justificados em [Acompanhamento de complexidade](#acompanhamento-de-complexidade).*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` esclarecido; o plano, o contrato WebSocket e o ADR-043 entram na branch antes do código. O contrato REST entra antes do código, logo depois do merge da SPEC-022 ([pesquisa, R14](research.md#r14-dependência-da-spec-022-e-ordem-do-trabalho)) |
| II. Contrato primeiro | Atende, com ordem registrada | O Contrato WebSocket do Chat nasce em `docs/04-contratos/websocket/`, com o prefixo `/api/v1` do ADR-012. As alterações do Contrato OpenAPI de Chat, todas acréscimos, estão descritas em [contracts/README.md](contracts/README.md) e entram no arquivo oficial na primeira tarefa, porque ele só existe na branch da SPEC-022. Seguem o ADR-010, o ADR-011, o ADR-012 e o ADR-019. Mock de cliente pelo ADR-021 |
| III. Dados por serviço | Atende | Tudo no banco `sura_chat`. Nenhum dado novo copiado de outro serviço; autor e perfil vêm do `ChatProfile` da SPEC-022. Serviço previsto no HLD, seção 5.3 |
| IV. Segurança e LGPD | Atende | ADR-043 para a autenticação da conexão, o vínculo com a sessão e as rotas de integração. JWT e Auth API em *fail closed* no REST; ticket de uso único guardado só como hash; nenhum token na URL; texto das mensagens fora dos logs; rotas de integração fora do API Gateway público e com segredo fora de `local` e `test`. Não participante recebe 404, sem revelar a conversa (ADR-019) |
| V. Auditoria e logs | Atende | Enviar mensagem não é evento de auditoria do ADR-008; a mensagem é o próprio registro, com autor e data e hora do servidor. Logs JSON com correlação em `sendMessage`, no `$connect`, no `$disconnect` e na distribuição (`chat_realtime_fanout`, com quantidade de conexões e falhas, sem texto nem identificador de conexão completo) |
| VI. Testes em camadas | Atende | Unitários, de contrato (REST e eventos) e de integração, inclusive de ponta a ponta pelo emulador. Cada cenário de aceite ganha teste no `tasks.md`; o SC-001 e o SC-004 têm verificação manual medida, com o resultado no PR |
| VII. Telas e estados | Atende | A spec liga cada estado ao frame CHAT 24.01 a 24.11 e cita os componentes pelo nome |
| VIII. Clientes sem regra | Atende | O aplicativo esconde o campo de escrever por `viewer.canPublish` e `readOnly` e avisa o limite de 4.000 caracteres, mas as regras ficam no `chat-api` |
| IX. Simplicidade | Atende, com justificativa | Sem Redis, sem fila e sem serviço novo. Duas peças novas, justificadas abaixo: o emulador local do API Gateway e a tarefa de distribuição em segundo plano |

## Contratos e decisões do acervo

- **Contratos**:
  - novo: o [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml), em AsyncAPI 3.0, com `message.created`, `connection.closing` e o `ping`, e as regras de autenticação, confirmação, reconexão e recuperação da seção 5.5 do HLD;
  - acréscimos: o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), com `sendMessage`, `listConversationMessages`, `markConversationRead`, `createRealtimeTicket` e as rotas de integração `openRealtimeConnection` e `closeRealtimeConnection`, mais `lastMessage`, `lastSeq` e `hasUnread` nas conversas. O resumo está em [contracts/README.md](contracts/README.md);
  - o [README dos contratos](../../docs/04-contratos/openapi/README.md) passa a apontar o contrato WebSocket.
  - O contrato WebSocket referencia o esquema `Message` do contrato OpenAPI, para que o formato da mensagem tenha uma fonte só. A referência fica quebrada até o contrato REST receber a SPEC-024.
- **ADRs desta branch**: [ADR-043 — Conexão em tempo real do Chat](../../docs/02-arquitetura/adrs/ADR-043-conexao-em-tempo-real-do-chat.md), novo. É o próximo número livre: o ADR-040, o ADR-041 e o ADR-042 estão reservados por PRs abertos (SPEC-013, SPEC-003 e SPEC-022).
- **ADRs seguidos**: ADR-001, ADR-002, ADR-005, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-019 (com a revisão de 2026-12-01 da SPEC-022), ADR-021, ADR-022, ADR-031 (com a exceção do ADR-043, item 6) e ADR-042.
- **Dependências de outras specs**:
  - [SPEC-022 — Conversas](../022-conversas/spec.md): o `chat-api`, o banco, os períodos de participação, `viewer.canPublish`, o `ChatProfile` e o contrato REST. **O `/speckit-implement` só começa depois do merge dela** e da aplicação do contrato REST nesta branch ([pesquisa, R14](research.md#r14-dependência-da-spec-022-e-ordem-do-trabalho)).
  - [SPEC-023 — Solicitações e perfil restrito](../023-solicitacoes-e-perfil-restrito/spec.md): a regra da DEC-015 q1 entra em `canPublish`, e o envio a herda. A que receber merge depois liga as duas ([pesquisa, R11](research.md#r11-quem-envia-a-mesma-regra-de-viewercanpublish)).
  - [SPEC-004 — Token de serviço](../004-token-de-servico/spec.md): não muda nada aqui; as rotas de integração usam o segredo do ADR-043.
  - SPEC-025, SPEC-026 e SPEC-028 crescem sobre `seq`, `last_read_seq` e `listConversationMessages`, nesta ordem: recibos, `beforeSeq` e retenção, contador e push ([pesquisa, R9](research.md#r9-indicação-de-não-lida-na-lista)).

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/024-mensagens-em-tempo-real/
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

Caminhos sobre a estrutura do `chat-api` da SPEC-022.

```text
services/chat-api/
├── pyproject.toml                          # + boto3
├── alembic/versions/                       # chat002: messages, realtime_tickets, realtime_connections,
│                                           # conversations.last_seq, conversation_participants.last_read_seq
├── src/chat_api/
│   ├── settings.py                         # CHAT_REALTIME_*: URL pública, endpoint de gerenciamento,
│   │                                       # segredo do gateway, concorrência e timeout da distribuição
│   ├── domain/
│   │   ├── message.py                      # novo: validação do texto (R10) e o formato da mensagem
│   │   ├── realtime.py                     # novo: ticket, prazo da conexão, motivo do fechamento
│   │   └── conversation.py                 # canPublish reaproveitado no envio (R11), sem regra nova
│   ├── application/
│   │   ├── message_service.py              # novo: sendMessage, listConversationMessages, markConversationRead
│   │   ├── realtime_connection_service.py  # novo: ticket, $connect, $disconnect, fechar conexões do usuário
│   │   ├── message_fanout.py               # novo: distribuição depois do commit (R5)
│   │   ├── conversation_queries.py         # lastMessage, lastSeq e hasUnread na lista e no detalhe
│   │   ├── member_sync_service.py          # inativação fecha as conexões (FR-008)
│   │   ├── member_reconciliation.py        # + limpeza de tickets e conexões vencidos (R12)
│   │   └── ports/                          # + MessageRepository, RealtimeRepository, ConnectionGateway
│   ├── api/
│   │   ├── routes/messages.py              # novo
│   │   ├── routes/realtime.py              # novo: ticket e rotas de integração
│   │   ├── gateway_auth.py                 # novo: cabeçalho X-Sura-Realtime-Gateway-Secret (ADR-043, item 6)
│   │   └── schemas/messages.py             # novo
│   └── infrastructure/
│       ├── postgres_message_repository.py  # novo: trava da conversa, seq e idempotência
│       ├── postgres_realtime_repository.py # novo
│       └── clients/api_gateway_connections.py  # novo: PostToConnection e DeleteConnection com boto3
└── tests/
    ├── unit/                               # texto, canPublish no envio, ticket, prazo
    ├── contract/                           # operações novas e eventos contra o AsyncAPI
    └── integration/                        # concorrência de seq, idempotência, ticket, ponta a ponta pelo emulador

infra/compose/
├── docker-compose.yml                      # + realtime-gateway; CHAT_REALTIME_MANAGEMENT_ENDPOINT no chat-api
├── gateway/nginx.conf                      # /api/v1/chat/realtime com upgrade para o realtime-gateway,
│                                           # antes da regra geral de /api/v1/chat/; sem /chat/realtime/connections
└── realtime-gateway/                       # novo: emulador do API Gateway WebSocket (R13)
    ├── app.py
    └── README.md
infra/docker/realtime-gateway.Dockerfile    # novo

apps/mobile/src/
├── services/chat/
│   ├── chat-service*.js                    # + sendMessage, listConversationMessages, markConversationRead,
│   │                                       # createRealtimeTicket (API e mock)
│   └── realtime/                           # novo: conexão, ticket, ping, reconexão no exp e depois de queda (R15)
│       ├── realtime-client.js
│       ├── realtime-client.mock.js
│       └── user-activity.js                # interação do colaborador, para a regra do ADR-043, item 4
├── features/chat/
│   ├── useConversationMessages.js          # novo: mensagens da conversa, pendentes em memória, recuperação por seq
│   ├── useRealtimeStatus.js                # novo: estado de conexão e aviso de sem conexão
│   └── components/                         # Composer, MessageArea e ConversationRow da SPEC-022, mais o
│                                           # balão de mensagem e o aviso de sem conexão (CHAT 24.01 a 24.11)
└── app/chat/                               # sem rota nova
```

**Decisão de estrutura**: o envio, a leitura e a marca de lida ficam num caso de uso só (`message_service`), e a conexão em tempo real noutro, para que o REST funcione sem o WebSocket. O domínio novo (`message.py`, `realtime.py`) não conhece banco nem HTTP. A API de gerenciamento de conexões fica atrás da porta `ConnectionGateway`, com um adaptador `boto3` só, que aponta para a AWS ou para o emulador local por configuração. No aplicativo, o cliente em tempo real é separado do cliente REST, e as telas só leem o estado e os eventos dele.

### Ordem de implementação sugerida

1. Depois do merge da SPEC-022: merge da `dev` nesta branch e aplicação do contrato REST ([contracts/README.md](contracts/README.md)). O mock de cliente e o mock da conexão vêm em seguida, para o aplicativo andar em paralelo.
2. `chat-api`: migração, domínio e `sendMessage` com `seq` e idempotência, mais `listConversationMessages` e o envio sem tempo real (histórias 1 e 2).
3. Ticket, rotas de integração, emulador `realtime-gateway` e distribuição (história 1, FR-001, FR-008 e FR-009).
4. `markConversationRead`, `lastMessage` e `hasUnread` na lista (cenário 1.2).
5. Aplicativo: cliente em tempo real, conversa aberta, lista, sem conexão e não enviada (história 3), pelos frames da tabela de estados da spec.
6. Medição do SC-001 e do SC-004 no ambiente local, com o resultado no PR.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| Contêiner novo `realtime-gateway` no ambiente local, só no Docker Compose | Não há emulador gratuito da API WebSocket do API Gateway. Sem ele, as rotas de integração, o ticket e a distribuição só seriam testados na AWS, contra o ADR-022 ([pesquisa, R13](research.md#r13-ambiente-local-emulador-do-api-gateway-websocket)) | LocalStack: a API WebSocket é da versão paga. `serverless-offline`: traz o Serverless Framework. Socket direto no `chat-api` só no local: o caminho local seria diferente do da AWS |
| Distribuição em segundo plano no processo do `chat-api`, depois da resposta ao autor | O autor recebe a confirmação sem esperar a entrega a todos, e o SC-001 não depende do tamanho da conversa. A perda num processo que cai é recuperada pelo `seq` ([pesquisa, R5](research.md#r5-entrega-em-tempo-real-sem-perder-mensagem-confirmada)) | Distribuir antes de responder: o envio no canal geral esperaria todas as conexões. Fila (SQS): mensageria exige ADR próprio (HLD, seção 5.4) |
