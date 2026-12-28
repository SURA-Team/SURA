# Guia de validação: Envio e recebimento de mensagens em tempo real

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-02

Roteiro para conferir a entrega de ponta a ponta no ambiente local (ADR-022). Os formatos estão no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e no [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml); as tabelas, no [modelo de dados](data-model.md).

## Pré-requisitos

- SPEC-022 com merge na `dev`, e a `dev` nesta branch.
- Ambiente local no ar, com o `chat-api` e o gateway local: `docker compose -f infra/compose/docker-compose.yml up -d` (o `README.md` da raiz traz os comandos completos).
- Três colaboradores ativos, lotados na mesma propriedade: A e B sem permissão especial, e C com `chat.generalChannel.publish`. Um grupo com A e B.
- Um cliente WebSocket de linha de comando (por exemplo, `npx wscat`) e o aplicativo em dois aparelhos ou emuladores.

## Verificações automatizadas

```bash
python -m ruff check services/chat-api/src services/chat-api/tests
python -m pytest services/chat-api
npm --prefix apps/mobile run lint
npm --prefix apps/mobile run test
```

Esperado: tudo verde, inclusive os testes de contrato dos eventos contra o AsyncAPI, o teste de integração com duas instâncias do `chat-api` e o de ponta a ponta pelo gateway local.

## Cenários manuais

| # | Passo | Esperado | Cobre |
| --- | --- | --- | --- |
| 1 | A e B com o grupo aberto no aplicativo; A envia "teste" | B vê a mensagem sem atualizar a tela, com nome de A, data e hora, em até 2 segundos | US1.1, FR-001, FR-002, SC-001 |
| 2 | B fica na lista de conversas; A envia outra | A conversa sobe para o topo da lista de B, marcada como não lida | US1.2 |
| 3 | A abre a mesma conta em dois aparelhos e envia de um | A mensagem aparece no outro, uma vez só | US1.4, FR-009 |
| 4 | A e B enviam ao mesmo tempo | Os dois aparelhos mostram as duas na mesma ordem | FR-005, casos de borda |
| 5 | A tenta enviar só espaços, e depois 4.001 caracteres | O botão não envia os espaços; o texto longo é recusado com o aviso do limite | US1.5, US1.6, FR-006 |
| 6 | A chama `sendMessage` direto na API, no canal geral | HTTP 403 `FORBIDDEN` com `requiredPermission: chat.generalChannel.publish`; com C, HTTP 201 | US2.2 |
| 7 | Um colaborador fora do grupo chama `sendMessage` no grupo | HTTP 404 `CONVERSATION_NOT_FOUND`, e ninguém recebe evento | US2.1 |
| 8 | B é removido do grupo e tenta enviar | HTTP 404, com aviso no aplicativo | US2.3 |
| 9 | B é inativado com a conversa aberta | A conexão de B fecha na hora com `connection.closing` `userInactivated`; o envio dele recebe HTTP 401, porque a inativação revoga a sessão (o 409 `CONVERSATION_ACTION_NOT_ALLOWED`, para o token ainda aceito, é coberto pelo teste T048) | US2.4, FR-008 |
| 10 | B desliga a rede e abre o Chat | Aviso de sem conexão | US3.1 |
| 11 | Sem rede, B envia duas mensagens; a rede volta | As mensagens ficam como "Esperando a internet"; ao voltar, são enviadas sozinhas, na ordem, uma vez só, com "Internet de volta. 2 mensagens enviadas." | US3.2, US3.3, FR-004, FR-010, SC-003 |
| 12 | B fica 10 minutos sem rede enquanto A envia 20 mensagens; a rede volta | As 20 aparecem na ordem, em até 5 segundos, sem atualizar a tela | US3.4, FR-007, SC-004 |
| 13 | Com o Toxiproxy, derrubar o banco do Chat e enviar; religar o banco e tocar em "Tentar novamente" duas vezes | A mensagem fica como "Não enviada", com "Tentar novamente"; depois é gravada uma vez só | US3.5, FR-004 |
| 14 | Pedir um ticket, conectar com `wscat` e conectar de novo com o mesmo ticket | A primeira conexão abre; a segunda é recusada | ADR-043, item 2 |
| 15 | Deixar o aplicativo aberto sem tocar por 30 minutos, com A enviando mensagens | A conexão vence sem reconectar, e as mensagens recebidas não geram chamadas REST; ao tocar, o fluxo de sessão do ADR-005 volta e as mensagens do intervalo aparecem | ADR-043, itens 3 e 4 |
| 15a | Com interação, esperar o `connectionExpiresAt` | `connection.closing` `expired`; o aparelho recebe 401 no ticket, renova o token, reconecta e recupera o intervalo, sem renovar o token antes do `exp` | ADR-043, item 3 |
| 16 | Conferir os logs do `chat-api` e do gateway local depois dos cenários | Nenhum texto de mensagem, ticket, access token ou segredo nos logs | Princípio IV |

Para o SC-001 e o SC-004, registre na descrição do PR o tempo medido em pelo menos 20 envios e numa recuperação depois de 10 minutos.
