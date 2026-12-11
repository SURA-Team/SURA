# Guia de validação: Edição e exclusão de mensagens

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Roteiro para conferir a entrega de ponta a ponta no ambiente local (ADR-022). Os formatos estão no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) (`editMessage`, `deleteMessage`) e no [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml) (`message.updated`); as tabelas, no [modelo de dados](data-model.md).

## Pré-requisitos

- SPEC-024 nesta branch (ou com merge na `dev`) e o ADR-059 com merge (PR #206).
- Ambiente local no ar, com o `chat-api` e o gateway local (`README.md` da raiz).
- Quatro colaboradores ativos: A e B sem permissão especial; C, dono de um grupo com A e B; D, com `chat.messages.moderate`, participante de um canal manual com A. Uma conversa 1 pra 1 entre A e B.
- Para encurtar a espera dos 15 minutos, `CHAT_MESSAGE_EDIT_WINDOW_SECONDS=60` no `chat-api` nos cenários de prazo.
- O aplicativo em dois aparelhos ou emuladores.

## Verificações automatizadas

```bash
python -m ruff check services/chat-api/src services/chat-api/tests
python -m pytest services/chat-api
npm --prefix apps/mobile run lint
npm --prefix apps/mobile run test
npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml
```

Esperado: tudo verde, inclusive os testes de contrato das operações novas e do `message.updated` contra o AsyncAPI.

## Cenários manuais

| # | Passo | Esperado | Cobre |
| --- | --- | --- | --- |
| 1 | No grupo, A envia "quarto 204" e, em seguida, edita para "quarto 206" | B vê "quarto 206" com "(editada)", sem atualizar a tela, em até 2 segundos | US1.1, FR-002, FR-007, SC-003 |
| 2 | B abre as ações da mensagem editada de A e chama `listConversationMessages` | Nenhuma ação nem resposta mostra "quarto 204" | US1.2 |
| 3 | Com a janela de 60 segundos, A espera passar o prazo | As opções somem do balão (CHAT 31.02); `editMessage` direto na API responde 409 `MESSAGE_WINDOW_EXPIRED` | US1.3, US2.2, SC-001 |
| 4 | B tenta editar a mensagem de A pela API | 409 `CONVERSATION_ACTION_NOT_ALLOWED`; no aplicativo, a opção não aparece (CHAT 31.04) | US1.4 |
| 5 | A apaga todo o texto na edição e tenta salvar | A edição é recusada; pela API, 400 `VALIDATION_ERROR` com o campo `body` | US1.6 |
| 6 | A exclui uma mensagem própria, confirmando | B vê "mensagem apagada", com autor e hora (CHAT 31.08 e 31.10); a lista de conversas não mostra o texto | US2.1, FR-003 |
| 7 | A procura uma forma de apagar várias mensagens | Não existe | US2.5, FR-006 |
| 8 | C (dono) remove uma mensagem de B de ontem | Todos veem "removida pela moderação" (CHAT 31.09 e 31.10) | US3.1, US3.6, FR-004 |
| 9 | D remove uma mensagem de A no canal manual | Todos veem "removida pela moderação" | US3.2 |
| 10 | B tenta remover a mensagem de A no grupo, pela API | 403 `FORBIDDEN` com `requiredPermission: chat.messages.moderate`; no aplicativo, a opção não aparece | US3.3 |
| 11 | Na conversa 1 pra 1, B tenta excluir a mensagem de A pela API | 409 `CONVERSATION_ACTION_NOT_ALLOWED`; no aplicativo, a opção não existe | US3.4 |
| 12 | B desliga a rede e abre as ações da própria mensagem | Editar e excluir indisponíveis (CHAT 31.11); ao religar, A edita outra mensagem e B a vê atualizada | Estado offline, R6 |
| 13 | Conferir os logs do `chat-api` depois dos cenários | Eventos `ChatMessageEdited`, `ChatMessageDeleted` e `ChatMessageRemovedByModeration`, com quem, a mensagem e a hora; nenhum texto de mensagem em nenhum log | US1.5, US2.4, US3.5, FR-005, SC-002 |
| 14 | Conferir no banco `sura_chat` | `message_versions` com "quarto 204"; a mensagem excluída com `body` ainda gravado e `deleted_at` preenchido | US1.5, ADR-059 item 5 |

Para o SC-003, registre na descrição do PR o tempo medido em pelo menos 20 edições e exclusões entre dois aparelhos.
