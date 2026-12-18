# Plano de implementação: Notificações e silenciar conversa

**Branch da spec**: `feat/SPEC-028-notificacoes` | **Data**: 2026-12-18 (substitui o plano de 2026-12-10) | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/028-notificacoes/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4). O plano foi refeito porque a DEC-113 levou o registro do aparelho e a entrega do push para o Serviço de Notificações, da SPEC-040 ([PR #212](https://github.com/SURA-Team/SURA/pull/212)).

## Resumo

O Chat passa a mostrar a quantidade de não lidas por conversa e no total, a silenciar conversas e a avisar quem precisa ser avisado. A implementação tem dois blocos:

- **Bloco A, sobre a `dev`, começa já:** contador, total sem as silenciadas e sem Solicitações, silenciar e tirar o silêncio, o evento `notificationState.updated` e as telas. Não depende da SPEC-040.
- **Bloco B, com a branch empilhada na da SPEC-040:** o `chat-api` decide quem recebe cada aviso e o publica em `publishNotifications`; o `notifications-api` ganha os tipos do Chat; o aplicativo abre a conversa pelo toque e mostra o aviso do CHAT 28.02.

A SPEC-028 não fala com o FCM nem com o APNs, não guarda token de push e não expõe operação para outros serviços.

## Contexto técnico

**Linguagem e versão**: Python 3.12; JavaScript (React Native com Expo 58).

**Dependências principais**: as que o `chat-api` e o aplicativo já têm; no bloco B, `sura_common.notifications`, da SPEC-040. Nenhuma dependência nova nesta spec.

**Armazenamento**: banco `sura_chat` (ADR-001). Duas tabelas novas, `conversation_mutes` (bloco A) e `notification_outbox` (bloco B), sem alterar as existentes ([modelo de dados](data-model.md)).

**Testes**: `pytest` em `services/chat-api` (unit, contract e integration) e em `services/notifications-api` (bloco B); Jest e React Native Testing Library no aplicativo.

**Plataforma alvo**: contêineres gerenciados (ADR-002); Android e iOS. Na web há contador e silêncio, sem push e, por isso, sem o aviso do CHAT 28.02.

**Metas de desempenho**: `getChatUnreadSummary` e a lista com o contador com p95 abaixo de 200 ms; o aviso publicado logo depois do commit (SC-001, medido com a SC-002 da SPEC-040).

**Restrições**: nenhum texto de mensagem, nome de anexo ou prévia sai do `chat-api` num aviso (FR-003); a falha do aviso nunca desfaz o envio da mensagem.

**Escala e escopo**: o canal geral alcança todos os ativos, e um evento leva no máximo 500 destinatários.

## Verificação da constituição

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | Spec atualizada pela DEC-087 e pela DEC-113 antes do código |
| II. Contrato primeiro | Atende | Contratos do Chat alterados nesta branch, só com acréscimos. O contrato de Notificações é alterado na primeira tarefa do bloco B, quando ele chega à branch, antes do código |
| III. Dados por serviço | Atende | Silêncio e pedidos de envio no `sura_chat`; nenhum acesso a banco de outro serviço |
| IV. Segurança e LGPD | Atende | Publicação com token de serviço (ADR-031); o que vai no aviso é o mínimo do ADR-060. O bloco B só recebe merge depois do [PR #216](https://github.com/SURA-Team/SURA/pull/216) |
| V. Auditoria e logs | Atende | Nada é evento do ADR-008; logs JSON com correlação, sem nomes nem texto |
| VI. Testes em camadas | Atende | Cada cenário de aceite que é desta spec tem tarefa de teste no `tasks.md` |
| VII. Telas e estados | Atende | CHAT 28.01, 28.02, 28.05 a 28.07 e 28.09 |
| VIII. Clientes sem regra | Atende | Quem recebe, o texto e o contador são do servidor |
| IX. Simplicidade | Atende | Sem serviço nem dependência novos; reusa o padrão de publicação da SPEC-040 |

## Contratos e decisões do acervo

- **Contratos do Chat, já nesta branch:** `getChatUnreadSummary`, `muteConversation`, `unmuteConversation`, `unreadCount` e `mute` no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) (0.7.0), e `notificationState.updated` no [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml) (0.4.0).
- **Contrato de Notificações, no bloco B:** os acréscimos estão em [contracts/README.md](contracts/README.md).
- **ADRs seguidos:** ADR-001, ADR-005, ADR-007, ADR-010 a ADR-012, ADR-019, ADR-021, ADR-031, ADR-042, ADR-043, ADR-050 e ADR-060 (com a revisão do PR #216).
- **Decisões do Suricato:** DEC-006 q2 e q3, DEC-008 q1, DEC-015 q3 e q6, DEC-017 q4 e q5, DEC-018 q1, DEC-087 q1, DEC-110 q2 e DEC-113 q1 a q3.

## Decisões técnicas

**Decisão (Tech Lead, 2026-12-18).** As do silêncio e do contador vêm do plano de 2026-12-10, sem mudança. Todas são de mão dupla: só tabelas novas e campos opcionais.

| Nº | Decisão | Motivo | Como desfazer |
| --- | --- | --- | --- |
| D1 | Silêncio em tabela própria por período de participação, vencido pela consulta, sem rotina | Quem volta à conversa começa sem silêncio | Descer a migração |
| D2 | `unreadCount` na lista e no detalhe; `unreadTotal` em rota própria, sem silenciadas e sem Solicitações | A lista é paginada | Tirar os campos opcionais e a rota |
| D3 | `notificationState.updated` só na leitura e no silêncio; a mensagem nova é somada pelo aplicativo | Um evento por participante pesaria no canal geral | Mandar também a cada mensagem |
| D4 | O aviso é gravado em `notification_outbox` na transação da mensagem, publicado logo depois do commit e repetido por uma rotina | DEC-113 q2; é o padrão da SPEC-040 (D3) | Publicar direto e apagar a tabela |
| D5 | Quem recebe e qual tipo saem de uma função de domínio; silenciado sem menção não vai na publicação | FR-002 e SPEC-040, D20 | — |
| D6 | Quatro tipos: `chat.message` (fora da central), `chat.mention`, `chat.everyoneMention` e `chat.request` (na central) | DEC-110 q2 | Juntar tipos no catálogo |
| D7 | `itemId` é a conversa; a mensagem comum agrupa por conversa e manda `pendingCount`; menção, @todos e solicitação agrupam por mensagem e não são substituídas | Mantém os textos e o som dos CHAT 28.03 e 28.04 | Mudar o `groupKey` |
| D8 | O nome da conversa vai em `params.conversationName`, lido pelo push; o texto agrupado do catálogo passa a receber esses parâmetros | DEC-017 q5; hoje o `GroupContext` da SPEC-040 não os recebe | Título só com o remetente |
| D9 | O aviso do CHAT 28.02 é o push recebido com o app aberto, mostrado como aviso no topo em vez do aviso do sistema. O nome mostrado é o título do push | A conexão em tempo real só fica aberta nas telas do Chat; o servidor já aplica silêncio e menção | Voltar ao aviso do sistema |

A pesquisa traz o detalhe de cada uma: [R1 a R6](research.md).

## Dependências e o que espera merge

| Dependência | O que espera |
| --- | --- |
| Nenhuma | Bloco A |
| SPEC-040 (PR #212) com o planejamento concluído | Todo o bloco B: a branch é empilhada nela por `git merge` (ADR-039, item 3, um nível). O PR #165 fica em rascunho até o merge da base |
| PR #216 (ADR-060 revisto) | Merge do bloco B |
| PR #189 (SPEC-010) | Nada aqui; trava o merge da SPEC-040 |
| SPEC-030 (PR #167) | Menção e @todos reais (cenários 3.3 e 3.4 de ponta a ponta) |
| Contas do FCM e do APNs | `PENDENTE`: push em aparelho real |

**Consequência:** como é um PR só, o contador e o silêncio só entram na `dev` depois da SPEC-040. Se for preciso entregá-los antes, o bloco B vira spec de continuação, por decisão de escopo da PO.

## Estrutura do projeto

```text
services/chat-api/src/chat_api/
├── domain/mute.py, domain/notification_rules.py
├── application/notification_state_service.py, notification_state_fanout.py
├── application/notification_publisher.py            # bloco B
├── api/routes/notifications.py, api/schemas/notifications.py
├── infrastructure/postgres_mute_repository.py
├── infrastructure/postgres_notification_outbox.py   # bloco B
└── jobs/publish_notifications.py                    # bloco B
services/notifications-api/src/notifications_api/domain/catalog.py, push.py   # bloco B
apps/mobile/src/
├── features/chat/useUnreadCounters.js, useConversationMute.js, components/
└── services/notifications/notification-targets.js, notification-handler.js   # bloco B
```

**Decisão de estrutura**: segue as camadas do `chat-api` e o padrão de publicação que a SPEC-040 pôs no `files-api` e no `users-api`.

## Pontos para a PO e a UX/UI (não travam o bloco A)

- **Nome no aviso do CHAT 28.02:** o frame mostra o remetente. O aplicativo só tem o título do push, que no grupo é "Remetente em Nome da conversa" e, com várias não lidas, só o nome da conversa. Recomendação: mostrar o título do push, sem mudar o frame nem o servidor.
- **Sem push, sem aviso:** na web, com a permissão negada ou sem as contas do FCM e do APNs, o aviso do 28.02 não aparece. Recomendação: aceitar; a alternativa é manter a conexão em tempo real no aplicativo inteiro, o que muda o ADR-043.

## Conferência com o Figma

Os frames CHAT 28.01 a 28.08 foram abertos em 2026-12-10. Cada tela volta a ser conferida antes do código e depois de pronta, inclusive o 28.09.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| Mudança no `notifications-api`, de outra spec | O texto do Chat precisa do nome da conversa no push agrupado (D8) | Sem ela, o grupo apareceria só como o remetente, contra o CHAT 28.03 |
