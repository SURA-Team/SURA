# Guia de validação: Notificações e silenciar conversa

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Roteiro para conferir a funcionalidade de ponta a ponta no ambiente local. Os formatos estão no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), no [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml) e no [resumo dos contratos](contracts/README.md).

## Pré-requisitos

- Ambiente local do ADR-022 de pé (`infra/compose`), com o `chat-api` e as migrações até `chat_s028_notificacoes` aplicadas (`alembic upgrade head` em `services/chat-api`).
- `SURA_ENV=local`: o envio usa o emissor simulado, sem FCM nem APNs (ADR-060, item 7), e as rotas internas não exigem token de serviço (ADR-031).
- Três colaboradores ativos (A, B e C) num grupo, com tokens de acesso obtidos pelo login.

## Verificações automatizadas

```bash
python -m ruff check services/chat-api/src services/chat-api/tests
python -m pytest services/chat-api
npm --prefix apps/mobile test
npm --prefix apps/mobile run lint
```

## Cenários manuais no ambiente local

1. **Contador e total (história 1).** B registra um aparelho (`registerPushDevice` com plataforma `android` e um token de teste). A envia três mensagens no grupo. `listConversations` de B traz `unreadCount: 3` no grupo, e `getChatUnreadSummary`, `unreadTotal: 3`. B chama `markConversationRead` com o último `seq`: o contador e o total vão a 0, e as conexões em tempo real de B recebem `notificationState.updated`.
2. **Push simulado (história 2).** No log do `chat-api`, o envio de cada mensagem para B aparece em `chat_push_dispatch`; o emissor simulado registra três pushes para a mesma `tag`, o primeiro com som e os seguintes sem som, com os títulos "A em Grupo" e "Grupo", e nenhum com o texto da mensagem. A não recebe push da própria mensagem.
3. **Silêncio (história 3).** B silencia o grupo com `duration: eightHours`: a resposta traz `until` 8 horas depois, e as outras conexões de B recebem o evento. A envia uma mensagem: nenhum push para B, o `unreadCount` sobe e o total não. Com o relógio do serviço adiantado em 8 horas (configuração de teste), a próxima mensagem volta a gerar push. `unmuteConversation` responde 204, e o push volta na hora.
4. **Inativação (FR-007).** O Serviço de Usuários (ou uma chamada local a `syncChatMember`) inativa B: os registros de B somem de `push_devices`, e a próxima mensagem do grupo não gera push para B.
5. **Operação interna.** `POST /api/v1/chat/push-notifications` direto no `chat-api` (o gateway local responde 404 nela) com `kind: tasks.assigned` para B ativo e registrado: `outcome: sent`. A mesma chamada de novo: o mesmo resultado com `repeated: true`, sem novo push no emissor simulado. Com `kind: chat.x`: 400 em `kind`. Para C sem aparelho: `noDevice`.

## Medições

- **SC-001 (10 segundos em 95% dos casos):** no ambiente local, medir o tempo entre o commit do envio e a chamada ao emissor simulado em 100 envios (meta: p95 abaixo de 1 segundo). A entrega real no celular depende das contas do FCM e do APNs (`PENDENTE`) e é medida na homologação, com o resultado na descrição do PR.
- **SC-002:** coberto pelos testes de contrato do push.
- **SC-003:** coberto pelos testes de integração do silêncio.

## Aplicativo

Requer *development build* (o Expo Go não recebe push) e, para o push real, as contas do fornecedor. Sem elas, conferir com o mock de cliente: contador e total na lista (CHAT 28.01), folha de silenciar (CHAT 28.05), sucesso (CHAT 28.06), faixa de silenciada (CHAT 28.07), aviso de notificações desligadas (CHAT 28.08) e lista sem conexão com o último valor (CHAT 28.09).
