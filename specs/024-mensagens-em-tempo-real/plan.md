# Plano de implementação: Envio e recebimento de mensagens em tempo real

**Branch da spec**: `feat/SPEC-024-mensagens-em-tempo-real` | **Data**: 2026-12-02 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/024-mensagens-em-tempo-real/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

O colaborador envia uma mensagem de texto e os participantes da conversa a recebem na hora. A spec cresce sobre o `chat-api` e as conversas da [SPEC-022](../022-conversas/spec.md), ainda em PR (#159).

- **Envio pelo REST.** A operação nova `sendMessage` grava a mensagem uma vez só, pelo `clientMessageId` gerado no aparelho. A gravação recebe a data e hora e a posição `seq` do servidor, e o envio aplica a mesma regra de quem escreve da SPEC-022.
- **Recebimento pelo WebSocket.** O `chat-api` aceita a conexão WebSocket, que o gateway de API só repassa, e cada instância mantém na memória as conexões que aceitou. A gravação da mensagem avisa todas as instâncias pelo `NOTIFY` do PostgreSQL do Chat, e cada uma entrega o evento `message.created` às conexões dos participantes que mantém.
- **Autenticação da conexão.** A conexão abre com um ticket de uso único e vale até o `exp` do access token, sem estender a sessão do ADR-005.
- **Recuperação.** A entrega é de no máximo uma vez. O aparelho recupera pelo REST o que perdeu, pela lacuna no `seq`, ao reconectar e ao voltar ao primeiro plano.
- **Não lida.** A lista de conversas ganha a última mensagem e a indicação de não lida, por `last_read_seq` no período de participação.

As decisões de mão única estão no ADR-043, e as técnicas, com as alternativas, na [pesquisa](research.md).

Revisto em 2026-12-04, por decisão de Eduardo Kipper: a conexão passa a terminar no `chat-api`, e não numa API WebSocket gerenciada do provedor de nuvem, para não depender do provedor, que ainda está em avaliação ([ADR-044 — Provedor de nuvem em avaliação](../../docs/02-arquitetura/adrs/ADR-044-provedor-de-nuvem-em-avaliacao.md)). Saem o `boto3`, o emulador local, as rotas de integração, o segredo do gateway e a tabela de conexões. O desenho anterior ficou nas alternativas da [pesquisa, R2](research.md#r2-websocket-no-chat-api-com-aviso-entre-instâncias-pelo-postgresql).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no backend; JavaScript (React Native com Expo 58) no aplicativo.

**Dependências principais**:

- `chat-api`: as da SPEC-022, sem dependência nova. O WebSocket vem do FastAPI e do `uvicorn[standard]`, e o `LISTEN` e o `NOTIFY`, do `psycopg` 3, que o serviço já usa.
- Aplicativo: nenhuma dependência nova. Usa o `WebSocket` do React Native, o `expo-network` e o `expo-crypto`, já instalados.

**Armazenamento**: PostgreSQL, banco `sura_chat` da SPEC-022 (ADR-001). Migração nova com `messages`, `realtime_tickets`, `conversations.last_seq` e `conversation_participants.last_read_seq`, conforme o [modelo de dados](data-model.md). As conexões abertas ficam na memória de cada instância, sem tabela e sem Redis ([pesquisa, R12](research.md#r12-registro-das-conexões-na-memória-da-instância)).

**Testes**:

- `chat-api`, em `tests/unit`: texto, quem envia, `seq`, prazo da conexão, ticket e registro das conexões.
- `chat-api`, em `tests/contract`: cada operação REST nova contra o Contrato OpenAPI de Chat, e cada evento enviado contra o [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml), validado com JSON Schema.
- `chat-api`, em `tests/integration`: banco, índices únicos, envios concorrentes na mesma conversa, idempotência, ticket de uso único, aviso entre instâncias só depois do commit, distribuição com duas instâncias do `chat-api` sobre o mesmo banco e conexão de ponta a ponta pelo gateway local.
- Aplicativo: Jest e React Native Testing Library, com o mock de cliente e o mock da conexão em tempo real.

**Plataforma alvo**: `chat-api` em contêineres gerenciados (ADR-002), atrás do gateway de API, que repassa a API REST e a conexão WebSocket; aplicativo Android, iOS e web.

**Partes afetadas**:

- `services/chat-api`: mensagens, ticket, conexão WebSocket, registro das conexões, aviso entre instâncias, distribuição, limpeza dos tickets na rotina de reconciliação e fechamento das conexões em `syncChatMember`;
- `infra/compose`: o encaminhamento de `/api/v1/chat/realtime` com *upgrade* de WebSocket no gateway local e a variável do endereço público da conexão;
- `apps/mobile`: cliente REST e em tempo real, mock, estado de conexão e telas da conversa e da lista;
- `.env.example`;
- no acervo: o Contrato WebSocket do Chat (novo), o Contrato OpenAPI de Chat (acréscimos, aplicados em 2026-12-04 sobre a SPEC-022 empilhada), o README dos contratos e o ADR-043. O ADR-031 não muda.

A infraestrutura na nuvem fica fora: o repositório ainda não tem Terraform. O ADR-043 lista o que ela precisa: o gateway de API ou o balanceador repassando o WebSocket até o `chat-api`, com conexão de pelo menos 15 minutos, e a conexão do `LISTEN` direta ao PostgreSQL.

**Metas de desempenho**:

- SC-001: em 95% dos envios, entrega aos conectados em até 2 segundos. `sendMessage` com p95 abaixo de 300 ms com as dependências respondendo. A entrega em cada instância é em paralelo, até 50 envios simultâneos, cada um com timeout de 2 segundos ([pesquisa, R5](research.md#r5-entrega-em-tempo-real-sem-perder-mensagem-confirmada)).
- SC-004: recuperação depois de 10 minutos sem conexão em até 5 segundos. São uma chamada a `listConversations` e uma a `listConversationMessages` na conversa aberta, cada uma com p95 abaixo de 500 ms.

**Restrições**:

- o servidor aplica a regra de quem escreve também na chamada direta à API (FR-003, princípio VIII). Na conversa 1 pra 1, a situação do colega é conferida no Serviço de Usuários na hora do envio, sem o cache de perfis da SPEC-022 ([pesquisa, R11](research.md#r11-quem-envia-a-mesma-regra-de-viewercanpublish));
- o access token nunca vai na URL da conexão, e o texto das mensagens e o ticket nunca vão a log (princípio IV);
- a conexão em tempo real não estende a sessão (ADR-005 e ADR-043);
- nada do Chat fica guardado no aparelho (DEC-017 q4).

**Escala e escopo**: o acervo não registra o número de colaboradores nem o de conexões simultâneas.

- O desenho cresce com as conexões abertas, e não com os participantes: a distribuição só alcança quem está conectado.
- O paralelismo da distribuição é configurável (`CHAT_REALTIME_FANOUT_CONCURRENCY`).
- As conexões se dividem entre as instâncias do `chat-api`: mais conexões pedem mais instâncias, e cada instância mantém uma conexão a mais com o banco, a do `LISTEN`.
- O canal geral, a maior conversa, só recebe de quem tem `chat.generalChannel.publish`.

São 4 operações REST públicas no contrato de Chat, 2 eventos e o `ping` no contrato WebSocket, e as telas dos frames CHAT 24.01 a 24.11.

## Verificação da constituição

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. Sem violação; dois itens justificados em [Acompanhamento de complexidade](#acompanhamento-de-complexidade).*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` esclarecido; o plano, o contrato WebSocket e o ADR-043 entram na branch antes do código. O contrato REST foi aplicado em 2026-12-04, sobre a SPEC-022 empilhada nesta branch, antes do código ([pesquisa, R14](research.md#r14-dependência-da-spec-022-e-ordem-do-trabalho)) |
| II. Contrato primeiro | Atende, com ordem registrada | O Contrato WebSocket do Chat nasce em `docs/04-contratos/websocket/`, com o prefixo `/api/v1` do ADR-012. As alterações do Contrato OpenAPI de Chat, todas acréscimos, estão descritas em [contracts/README.md](contracts/README.md) e entram no arquivo oficial na primeira tarefa, porque ele só existe na branch da SPEC-022. Seguem o ADR-010, o ADR-011, o ADR-012 e o ADR-019. Mock de cliente pelo ADR-021 |
| III. Dados por serviço | Atende | Tudo no banco `sura_chat`. Nenhum dado novo copiado de outro serviço; autor e perfil vêm do `ChatProfile` da SPEC-022. Serviço previsto no HLD, seção 5.3 |
| IV. Segurança e LGPD | Atende | ADR-043 para a autenticação da conexão e o vínculo com a sessão. JWT e Auth API em *fail closed* no REST; ticket de uso único guardado só como hash e conferido pelo próprio `chat-api` na abertura; nenhum token na URL; texto das mensagens fora dos logs. Sem rota de integração, o ADR-031 vale sem exceção. Não participante recebe 404, sem revelar a conversa (ADR-019) |
| V. Auditoria e logs | Atende | Enviar mensagem não é evento de auditoria do ADR-008; a mensagem é o próprio registro, com autor e data e hora do servidor. Logs JSON com correlação em `sendMessage`, na abertura e no fechamento da conexão e na distribuição, com a correlação do envio levada no aviso entre instâncias (`chat_realtime_fanout`, com quantidade de conexões e falhas, sem texto nem identificador de conexão completo) |
| VI. Testes em camadas | Atende | Unitários, de contrato (REST e eventos) e de integração, inclusive com duas instâncias do `chat-api` e de ponta a ponta pelo gateway local. Cada cenário de aceite ganha teste no `tasks.md`; o SC-001 e o SC-004 têm verificação manual medida, com o resultado no PR |
| VII. Telas e estados | Atende | A spec liga cada estado ao frame CHAT 24.01 a 24.11 e cita os componentes pelo nome |
| VIII. Clientes sem regra | Atende | O aplicativo esconde o campo de escrever por `viewer.canPublish` e `readOnly` e avisa o limite de 4.000 caracteres, mas as regras ficam no `chat-api` |
| IX. Simplicidade | Atende, com justificativa | Sem Redis, sem fila, sem serviço novo, sem dependência nova e sem emulador. O aviso entre instâncias usa o banco que o Chat já tem. Uma peça nova, justificada abaixo: a escuta e a distribuição em segundo plano em cada instância |

## Contratos e decisões do acervo

- **Contratos**:
  - novo: o [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml), em AsyncAPI 3.0, com `message.created`, `connection.closing` e o `ping`, e as regras de autenticação, confirmação, reconexão e recuperação da seção 5.5 do HLD;
  - acréscimos: o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), com `sendMessage`, `listConversationMessages`, `markConversationRead`, `createRealtimeTicket`, mais `lastMessage`, `lastSeq` e `hasUnread` nas conversas. O resumo está em [contracts/README.md](contracts/README.md);
  - o [README dos contratos](../../docs/04-contratos/openapi/README.md) passa a apontar o contrato WebSocket.
  - O contrato WebSocket referencia o esquema `Message` do contrato OpenAPI, para que o formato da mensagem tenha uma fonte só. A referência resolve desde a aplicação do contrato REST, em 2026-12-04.
- **ADRs desta branch**: [ADR-043 — Conexão em tempo real do Chat](../../docs/02-arquitetura/adrs/ADR-043-conexao-em-tempo-real-do-chat.md), novo. É o próximo número livre: o ADR-040, o ADR-041 e o ADR-042 estão reservados por PRs abertos (SPEC-013, SPEC-003 e SPEC-022).
- **ADRs seguidos**: ADR-001, ADR-002, ADR-005, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-019 (com a revisão de 2026-12-01 da SPEC-022), ADR-021, ADR-022, ADR-031, ADR-042 e ADR-044, este ainda em PR (#183).
- **Dependências de outras specs**:
  - [SPEC-022 — Conversas](../022-conversas/spec.md): o `chat-api`, o banco, os períodos de participação, `viewer.canPublish`, o `ChatProfile` e o contrato REST. Ela está empilhada nesta branch desde 2026-12-04 (ADR-039, item 3), e o contrato REST já foi aplicado: o `/speckit-implement` não espera o merge dela, e o PR fica em rascunho até esse merge ([pesquisa, R14](research.md#r14-dependência-da-spec-022-e-ordem-do-trabalho)).
  - [SPEC-023 — Solicitações e perfil restrito](../023-solicitacoes-e-perfil-restrito/spec.md): a regra da DEC-015 q1 entra em `canPublish`, e o envio a herda. A que receber merge depois liga as duas ([pesquisa, R11](research.md#r11-quem-envia-a-mesma-regra-de-viewercanpublish)).
  - [SPEC-004 — Token de serviço](../004-token-de-servico/spec.md): não muda nada aqui: a conexão é autenticada pelo ticket do ADR-043, e não há rota de integração.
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
├── pyproject.toml                          # sem dependência nova
├── alembic/versions/                       # chat002: messages, realtime_tickets,
│                                           # conversations.last_seq, conversation_participants.last_read_seq
├── src/chat_api/
│   ├── settings.py                         # CHAT_REALTIME_*: URL pública, concorrência e timeout da
│   │                                       # distribuição, intervalo da verificação de prazo
│   ├── domain/
│   │   ├── message.py                      # novo: validação do texto (R10) e o formato da mensagem
│   │   ├── realtime.py                     # novo: ticket, prazo da conexão, motivo do fechamento
│   │   └── conversation.py                 # canPublish reaproveitado no envio (R11), sem regra nova
│   ├── application/
│   │   ├── message_service.py              # novo: sendMessage, listConversationMessages, markConversationRead
│   │   ├── realtime_connection_service.py  # novo: ticket, abrir e fechar a conexão, fechar conexões do usuário
│   │   ├── message_fanout.py               # novo: entrega às conexões da instância a cada aviso (R5)
│   │   ├── conversation_queries.py         # lastMessage, lastSeq e hasUnread na lista e no detalhe
│   │   ├── member_sync_service.py          # inativação fecha as conexões (FR-008)
│   │   ├── member_reconciliation.py        # + limpeza dos tickets vencidos (R12)
│   │   └── ports/                          # + MessageRepository, RealtimeRepository, RealtimeNotifier, ConnectionRegistry
│   ├── api/
│   │   ├── routes/messages.py              # novo
│   │   ├── routes/realtime.py              # novo: ticket e WebSocket /chat/realtime (R2)
│   │   └── schemas/messages.py             # novo
│   └── infrastructure/
│       ├── postgres_message_repository.py  # novo: trava da conversa, seq e idempotência
│       ├── postgres_realtime_repository.py # novo: tickets
│       └── realtime/
│           ├── connection_registry.py      # novo: conexões abertas na memória da instância (R12)
│           └── postgres_notifier.py        # novo: pg_notify na transação e LISTEN numa conexão própria (R2)
└── tests/
    ├── unit/                               # texto, canPublish no envio, ticket, prazo
    ├── contract/                           # operações novas e eventos contra o AsyncAPI
    └── integration/                        # concorrência de seq, idempotência, ticket, duas instâncias, ponta a ponta

infra/compose/
├── docker-compose.yml                      # CHAT_REALTIME_PUBLIC_URL no chat-api
└── gateway/nginx.conf                      # /api/v1/chat/realtime com upgrade para o chat-api,
                                            # antes da regra geral de /api/v1/chat/ (R13)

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

**Decisão de estrutura**: o envio, a leitura e a marca de lida ficam num caso de uso só (`message_service`), e a conexão em tempo real noutro, para que o REST funcione sem o WebSocket. O domínio novo (`message.py`, `realtime.py`) não conhece banco nem HTTP. O aviso entre instâncias fica atrás da porta `RealtimeNotifier`, com o adaptador do PostgreSQL, e a entrega, no `ConnectionRegistry` da instância. Nada do código depende de um provedor de nuvem. No aplicativo, o cliente em tempo real é separado do cliente REST, e as telas só leem o estado e os eventos dele.

### Ordem de implementação sugerida

1. Contrato REST já aplicado em 2026-12-04 ([contracts/README.md](contracts/README.md)). Antes do código, trazer de novo a branch da SPEC-022, se ela tiver mudado, e conferir os testes do `chat-api` (T001). O mock de cliente e o mock da conexão vêm em seguida, para o aplicativo andar em paralelo.
2. `chat-api`: migração, domínio e `sendMessage` com `seq` e idempotência, mais `listConversationMessages` e o envio sem tempo real (histórias 1 e 2).
3. Ticket, WebSocket no `chat-api`, registro das conexões, aviso entre instâncias e distribuição (história 1, FR-001, FR-008 e FR-009).
4. `markConversationRead`, `lastMessage` e `hasUnread` na lista (cenário 1.2).
5. Aplicativo: cliente em tempo real, conversa aberta, lista, sem conexão e não enviada (história 3), pelos frames da tabela de estados da spec.
6. Medição do SC-001 e do SC-004 no ambiente local, com o resultado no PR.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| Escuta (`LISTEN`) e distribuição em segundo plano em cada instância do `chat-api`, com uma conexão própria ao banco | O autor recebe a confirmação sem esperar a entrega a todos, o SC-001 não depende do tamanho da conversa, e a instância que mantém o socket é a única que escreve nele. A perda numa instância que cai é recuperada pelo `seq` ([pesquisa, R2 e R5](research.md#r2-websocket-no-chat-api-com-aviso-entre-instâncias-pelo-postgresql)) | Distribuir antes de responder: o envio no canal geral esperaria todas as conexões. Fila ou Redis: mensageria exige ADR próprio (HLD, seção 5.4), e um Redis para o Chat seria infraestrutura nova |
