# Guia de validação: Status de envio, entrega e leitura

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Roteiro para conferir a entrega de ponta a ponta no ambiente local (ADR-022). Os formatos estão no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e no [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml); as tabelas, no [modelo de dados](data-model.md).

## Pré-requisitos

- A SPEC-024 nesta branch (empilhamento) ou na `dev`, com a migração `chat_s025_recibos` aplicada.
- Ambiente local no ar: `docker compose -f infra/compose/docker-compose.yml up -d` (o `README.md` da raiz traz os comandos completos).
- Quatro colaboradores ativos, A, B, C e D, na mesma propriedade; um grupo com os quatro, criado por A; e um canal manual com A e B.
- O aplicativo em dois aparelhos ou emuladores, e um cliente WebSocket de linha de comando (por exemplo, `npx wscat`).
- Para os cenários 9 e 10: a SPEC-023 com merge (#160). Antes dele, valem só os testes automatizados com o estado de Solicitações simulado.

## Verificações automatizadas

```bash
python -m ruff check services/chat-api/src services/chat-api/tests
python -m pytest services/chat-api
npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml
npm --prefix apps/mobile run lint
npm --prefix apps/mobile run test
```

Esperado: tudo verde, inclusive os testes de contrato de `getMessageInfo`, de `confirmDelivery` e de `receipt.updated`, e o teste de integração com duas instâncias do `chat-api`.

## Cenários manuais

| # | Passo | Esperado | Cobre |
| --- | --- | --- | --- |
| 1 | B com o aplicativo fechado; A envia a B na conversa 1 pra 1 | A vê "enviada" | US1.1 |
| 2 | B abre o aplicativo e fica na lista de conversas | A vê "entregue", sem atualizar a tela | US1.2, R2 |
| 3 | B abre a conversa | A vê "lida" em até 3 segundos | US1.3, SC-001 |
| 4 | B fecha a conversa; A envia três mensagens; B abre a conversa | As três passam a "lida" de uma vez | US1.5 |
| 5 | A desliga a rede e envia | "Em envio" e depois "Não enviada", como na SPEC-024 (CHAT 25.02) | US1.4 |
| 6 | A sem rede, B lê; A volta à rede | O status fica o último conhecido com o aviso (CHAT 25.03) e muda para "lida" ao reconectar | Estado offline, R9 |
| 7 | No grupo, A envia; C e D leem; A abre "Informações da mensagem" | C e D em "Lida por", B em "Entregue a" ou sem entrega; o status resumido é "entregue" ou "enviada" | US2.1, US2.4 |
| 8 | Com "Informações da mensagem" aberta em A, B lê | A linha de B passa a "Lida por" sem atualizar; o resumo vira "lida" | US2.2 |
| 9 | Toque longo em mensagem de B no grupo, no aparelho de A | Sem "Informações da mensagem" (CHAT 25.07). Pela API, `getMessageInfo` de A sobre a mensagem de B responde 409 | US2.3 |
| 10 | D sai do grupo antes de ler | D aparece com a indicação de que saiu e deixa de contar; com B e C lidos, o resumo vira "lida" na próxima busca | DEC-053 q1 |
| 11 | E entra no grupo depois da mensagem | E não aparece nas informações daquela mensagem | US2.5 |
| 12 | A publica no canal manual | Sem indicador; `getMessageInfo` responde 409 | US3.1, SC-002 |
| 13 | Depois do #160: A abre conversa nova com B; B abre a solicitação sem aceitar | A vê só "entregue" (CHAT 25.09) | US3.2 |
| 14 | Depois do #160: B aceita | As mensagens que B já viu passam a "lida" no aparelho de A | US3.3 |
| 15 | Grupo com 50 participantes; A abre "Informações da mensagem" | A lista abre em até 2 segundos; anotar o tempo no PR | SC-003 |
| 16 | "Informações da mensagem" com o `chat-api` parado; depois sem rede | Erro com "Tentar de novo" (CHAT 25.10); sem conexão, com e sem lista carregada (CHAT 25.11 e 25.12) | DEC-054 q1 e q2 |

O resultado da medição do SC-001 e do SC-003 vai na descrição do PR.
