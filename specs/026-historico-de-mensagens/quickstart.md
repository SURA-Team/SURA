# Guia de validação: Histórico persistente e rolagem

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Como conferir, no ambiente local, que a SPEC-026 funciona de ponta a ponta. Os detalhes de regra estão na [pesquisa](research.md) e no [modelo de dados](data-model.md); o contrato, no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml).

## Pré-requisitos

- Ambiente local do ADR-022 de pé (`infra/compose`), com o `chat-api` e as migrações até `chat_s026_historico` aplicadas (`alembic upgrade head` em `services/chat-api`).
- Três colaboradores ativos no Chat (A, B e C) e um grupo de A com B.

## Verificações automatizadas

```bash
python -m ruff check services/chat-api/src services/chat-api/tests
python -m pytest services/chat-api
npm --prefix apps/mobile run lint
npm --prefix apps/mobile test
npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml
```

Esperado: tudo verde. Os testes de contrato conferem `listConversationMessages`, `getConversation` e `listConversationHistory` contra o contrato oficial; os de integração cobrem os períodos, os quatro modos de paginação, o expurgo e o aviso de propriedade inativada.

## Cenários de ponta a ponta

| # | Passos | Resultado esperado | Cenário da spec |
| --- | --- | --- | --- |
| 1 | Gerar 500 mensagens no grupo; B abre a conversa e rola até o topo | Abre nas mais recentes; cada trecho de 50 entra acima sem mover a leitura; no topo, o início da conversa (CHAT 26.04); nenhuma mensagem falta nem sai de ordem | US1, cenários 1, 3 e 4 |
| 2 | B lê até a mensagem 480; A envia mais 3; B abre de novo | Abre na 481, com "3 mensagens não lidas" e a divisão por data (CHAT 26.01) | US1, cenário 2 |
| 3 | B rola para cima; A envia uma mensagem | A posição de B não muda; aparece "1 mensagem nova" e a ida ao fim (CHAT 26.05) | US1, cenário 5 |
| 4 | A adiciona C depois da mensagem 500; C abre | C só vê a partir da entrada, com o aviso do CHAT 26.07 | US2, cenário 1 |
| 5 | A remove B; A envia mais mensagens; B abre a conversa | B vê até a remoção, sem campo de escrever e com o aviso do CHAT 26.09; nenhuma mensagem posterior aparece, em nenhum modo (`beforeSeq`, `afterSeq`, `aroundSeq` com um `seq` posterior) | US2, cenário 2; SC-004 |
| 6 | Colaborador transferido abre o canal da propriedade antiga | Histórico até a transferência, com "Você foi transferido para …" e sem campo de escrever (CHAT 26.10) | US2, cenário 3 |
| 7 | Conversa 1 pra 1 com colega inativado | Todo o histórico, com "(inativo)" (CHAT 27.06) | US2, cenário 4 |
| 8 | Colaborador que nunca participou chama `GET /api/v1/chat/conversations/{id}/messages` | HTTP 404 `CONVERSATION_NOT_FOUND` | US2, cenário 5 |
| 9 | Com `CHAT_MESSAGE_RETENTION_MONTHS=60`, gravar no banco de teste uma mensagem com `created_at` de 61 meses atrás e rodar `python -m chat_api.jobs.purge_expired_messages` | A mensagem some da conversa; a linha JSON da rotina mostra 1 apagada, sem identificadores | US3, cenários 1 e 2 |
| 10 | Inativar uma propriedade sem lotados e rodar a reconciliação | O canal mostra "A propriedade … foi inativada. O histórico continua disponível." a quem participou dele (CHAT 22.19) | DEC-038 q1 |
| 11 | Desligar a rede com a conversa aberta | Só o que já estava na tela, com o aviso de sem conexão (CHAT 26.12) | Caso de borda |

## Medições (SC-001 e SC-002)

Com uma conversa de 10.000 mensagens gerada no banco local, medir no aparelho o tempo até as mensagens aparecerem ao abrir (meta: 2 s) e o de cada trecho antigo depois de chegar ao topo (meta: 1 s), e no `chat-api` o p95 de `listConversationMessages` em cada modo (meta: 300 ms). O resultado vai na descrição do PR.
