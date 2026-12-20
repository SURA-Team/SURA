# Guia de validação: Mensagens fixadas, favoritas e categorias

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Roteiro para conferir a entrega de ponta a ponta no ambiente local (ADR-022). Os formatos estão no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e no [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml); as tabelas, no [modelo de dados](data-model.md).

## Pré-requisitos

- A base desta branch (SPEC-024 e `dev`) trazida de novo. Para os cenários que saltam até a mensagem (1.4 e 2.3), a SPEC-026 com merge; para os de mensagem excluída, a SPEC-031; para o expurgo, o ADR-059 (#206) e a SPEC-026.
- Ambiente local no ar: `docker compose -f infra/compose/docker-compose.yml up -d`.
- Colaboradores ativos: A (dono de um grupo com B e C), B e C sem permissão especial, D com `chat.channels.manage`, e um canal manual com A, B e D.
- O aplicativo em dois aparelhos ou emuladores.

## Verificações automatizadas

```bash
python -m ruff check services/chat-api/src services/chat-api/tests
python -m pytest services/chat-api
npm --prefix apps/mobile run lint
npm --prefix apps/mobile run test
npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml
```

Esperado: tudo verde, inclusive os testes de contrato das 11 operações e do evento `conversation.pinnedMessagesUpdated` e o teste de que nenhuma marcação de uma pessoa aparece para outra (SC-002).

## Cenários manuais

| # | Passo | Esperado | Cobre |
| --- | --- | --- | --- |
| 1 | A fixa uma mensagem do grupo por 7 dias, com B e C com a conversa aberta | A faixa "Fixada" aparece no topo dos três sem atualizar a tela | US1.1, US1.8 |
| 2 | D fixa uma mensagem do canal | Todos os participantes do canal a veem no topo | US1.2 |
| 3 | B abre as ações de uma mensagem do grupo; depois chama `pinMessage` direto na API | Sem "Fixar no topo" (CHAT 34.02); a API responde 409 `CONVERSATION_ACTION_NOT_ALLOWED`. No canal, B recebe 403 com `requiredPermission: chat.channels.manage` | US1.3 |
| 4 | C toca na faixa e num item da lista de fixadas | A conversa vai até a mensagem, em um toque | US1.4, SC-001 |
| 5 | A desafixa pela lista de fixadas | Some do topo de todos | US1.5 |
| 6 | B fixa uma mensagem na conversa 1 pra 1 com C | Os dois a veem fixada | US1.6 |
| 7 | Com 3 fixadas, A tenta a quarta | Aviso "Já há 3 mensagens fixadas" (CHAT 34.04); nada muda | US1.7 |
| 8 | A fixa por 24 horas; o relógio do banco é avançado 24 horas (ou o prazo de teste é reduzido no teste automatizado) | A fixada sai do topo sozinha, sem ação de ninguém | US1.8 |
| 9 | Abrir a lista de fixadas vazia num grupo, num canal e numa 1 pra 1 | Os três textos do cenário 1.9 | US1.9 |
| 10 | B favorita mensagens em duas conversas e abre "Mensagens salvas" | As duas aparecem em Favoritas, com a conversa de cada uma; C não vê marcação nenhuma | US2.1, US2.2 |
| 11 | B toca numa favorita | A conversa abre na mensagem | US2.3 |
| 12 | B tira a marcação | Sai da lista | US2.4 |
| 13 | B sai do grupo e abre Favoritas | A favorita do grupo continua | US2.5 |
| 14 | B cria "Escalas", marca duas mensagens de conversas diferentes com ela e com "Fornecedores" | Aparecem na lista de cada categoria; outra pessoa não vê as categorias de B | US3.1, US3.2, SC-002 |
| 15 | B renomeia "Escalas" para "Escalas da semana" | As mensagens continuam marcadas, com o nome novo | US3.3 |
| 16 | B exclui "Fornecedores", confirmando | A categoria some; as mensagens continuam nas conversas | US3.4 |
| 17 | B tenta criar "escalas da semana" | "Já existe uma categoria com esse nome" (CHAT 34.13) | US3.5 |
| 18 | B, com 20 categorias, tenta a 21ª | Recusada com o aviso do limite | US3.6 |
| 19 | B desliga a rede com "Mensagens salvas" aberta | As listas carregadas continuam; marcar e desmarcar ficam indisponíveis até reconectar (CHAT 34.18) | Estado offline |
| 20 | Com 500 favoritas de B (carga de teste), abrir Favoritas | A lista abre em até 2 segundos; anotar o p95 de `listFavoriteMessages` no PR | SC-003 |
| 21 | Depois do merge da SPEC-031: o autor exclui uma mensagem fixada, favorita e categorizada | Sai do topo de todos, das favoritas e das categorias | Casos de borda, FR-006 |
