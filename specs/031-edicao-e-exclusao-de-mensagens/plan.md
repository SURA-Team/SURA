# Plano de implementação: Edição e exclusão de mensagens

**Branch da spec**: `feat/SPEC-031-edicao-e-exclusao-de-mensagens` | **Data**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/031-edicao-e-exclusao-de-mensagens/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste. Planejado no modo direto do Tech Lead, com as respostas às brechas do Chat aceitas de antemão em 2026-12-10.

## Resumo

O autor edita e exclui a própria mensagem em até 15 minutos depois do envio, e, em grupos e canais, o dono e quem tem a permissão de moderação removem mensagens de outras pessoas a qualquer tempo (DEC-004). Os participantes conectados veem "(editada)", "mensagem apagada" ou "removida pela moderação" sem atualizar a tela.

- **Duas operações REST novas** no recurso da mensagem: `editMessage` (`PATCH`) e `deleteMessage` (`DELETE`). O servidor confere o prazo pelo relógio dele e decide se a exclusão é do autor ou da moderação.
- **O formato da mensagem muda uma vez, para todas as specs do Chat.** Esta spec é dona de `Message` e `SendMessageInput` (T1): cria o discriminador `kind`, torna `body` opcional fora de `kind: text` e põe a mensagem excluída no próprio esquema (`deletion`), sem o texto.
- **Um evento genérico `message.updated`** (T2), com a mensagem completa, entregue pelo mesmo caminho do `message.created` da SPEC-024: `pg_notify` na transação e distribuição em cada instância.
- **Exclusão lógica com versões guardadas** (ADR-059): o texto e as versões anteriores ficam no banco do Chat até o expurgo da SPEC-026, e nenhuma rota os devolve. A auditoria registra só o fato.
- **Aplicativo:** ações da mensagem, modo de edição no campo de escrever, confirmações, avisos no balão e o estado sem conexão, pelos frames CHAT 31.01 a 31.11.

As decisões técnicas, com as alternativas, estão na [pesquisa](research.md).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no backend; JavaScript (React Native com Expo) no aplicativo.

**Dependências principais**: as da SPEC-024, sem dependência nova no `chat-api` nem no aplicativo.

**Armazenamento**: PostgreSQL, banco `sura_chat` (ADR-001). Migração nova `20261210_chat031` sobre a `chat002` da SPEC-024: colunas novas em `messages` e a tabela `message_versions`, conforme o [modelo de dados](data-model.md).

**Testes**:

- `chat-api`, em `tests/unit`: prazo, quem edita, quem exclui, quem modera, montagem do aviso por lista fechada de campos, `canModerateMessages`, auditoria sem texto e o repositório de versões sem leitura.
- `chat-api`, em `tests/contract`: `editMessage`, `deleteMessage`, `Message` e `MessagePreview` com `kind` e `deletion`, `sendMessage` com `kind`, o `message.updated` contra o AsyncAPI e a ausência de rota de exclusão em massa.
- `chat-api`, em `tests/integration`: versões gravadas, exclusão lógica com o texto guardado, edições e exclusão simultâneas, o prazo pelo relógio do banco, o aviso `messageUpdated` só depois do commit e a distribuição com o filtro de entrada.
- Aplicativo: Jest e React Native Testing Library, com o mock de cliente e o mock da conexão em tempo real da SPEC-024.

**Plataforma alvo**: `chat-api` em contêineres gerenciados (ADR-002); aplicativo Android, iOS e web.

**Partes afetadas**:

- `services/chat-api`: domínio da mensagem, caso de uso de edição e exclusão, permissões, repositório, aviso entre instâncias, distribuição, auditoria, rotas e migração;
- `apps/mobile`: cliente REST e mock, modelo da mensagem, conversa aberta e componentes do balão, das ações e do campo de escrever;
- no acervo: o Contrato OpenAPI de Chat, o Contrato WebSocket do Chat e o README dos contratos OpenAPI, já alterados nesta branch ([contracts/README.md](contracts/README.md));
- o `README.md` do `chat-api`, com a variável `CHAT_MESSAGE_EDIT_WINDOW_SECONDS`, e o `.env.example`.

**Metas de desempenho**:

- SC-003: em 95% das edições e exclusões, entrega aos conectados em até 2 segundos, pelo mesmo caminho do SC-001 da SPEC-024.
- `editMessage` e `deleteMessage` com p95 abaixo de 300 ms com as dependências respondendo, a mesma meta do `sendMessage`.

**Restrições**:

- o prazo é conferido no servidor, pelo relógio do banco (FR-001, SC-001);
- nenhuma rota, evento, log ou auditoria leva o texto de uma mensagem excluída nem uma versão anterior (FR-002, FR-005, SC-002, ADR-059, item 6);
- a exclusão é lógica e o expurgo é da SPEC-026 (ADR-059, itens 2 e 5);
- nada do Chat fica guardado no aparelho (DEC-017 q4): sem fila de edição ou exclusão sem conexão.

**Escala e escopo**: as mesmas da SPEC-024. Uma edição ou exclusão custa o mesmo que um envio: uma gravação, um aviso e uma escrita por conexão aberta. São 2 operações REST, 1 evento, 1 permissão e os frames CHAT 31.01 a 31.11.

## Verificação da constituição

*Conferida antes da Fase 0, de novo depois do desenho da Fase 1 e depois do `/speckit-analyze`. Sem violação de princípio; uma exceção de fluxo justificada em [Acompanhamento de complexidade](#acompanhamento-de-complexidade) (a DEC-090 em aberto).*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` na branch; plano e contratos antes do código. Um ponto de tela e escopo em aberto, a DEC-090, marcado e sem efeito no contrato ([Pendências](#pendências-de-tela-e-escopo)) |
| II. Contrato primeiro | Atende | OpenAPI e AsyncAPI alterados nesta branch, antes do código, com ADR-010 (`camelCase`), ADR-011 (400 estrito; `additionalProperties: false` mantido), ADR-012 (`/api/v1`) e ADR-019 (403 com `requiredPermission`, 404 sem revelar). `kind` obrigatório e `body` opcional não quebram o app publicado, porque o aplicativo do Chat ainda não está nas lojas (T1). Mocks pelo ADR-021 |
| III. Dados por serviço | Atende | Tudo no `sura_chat`; nenhum dado copiado de outro serviço. A permissão vem da Auth API, como as demais do Chat |
| IV. Segurança e LGPD | Atende, depende do ADR-059 | Retenção e exclusão de mão única no ADR-059 (#206); as tarefas que dependem dele esperam o merge. Moderação conferida no servidor; a permissão nova entra no catálogo (ADR-007, ADR-030). Quem moderou não aparece na API. Texto fora de logs e auditoria |
| V. Auditoria e logs | Atende | "Alterações de cadastro", sem texto (ADR-008, ADR-059, item 7). Histórico funcional sem mudança (ADR-029). Logs JSON com correlação, levada no aviso entre instâncias |
| VI. Testes em camadas | Atende | Unitários, de contrato (REST e evento) e de integração; cada cenário de aceite com teste no `tasks.md`; SC-003 com medição manual no PR |
| VII. Telas e estados | Atende, com pedidos à UX/UI | A spec liga os estados aos frames CHAT 31.01 a 31.11. Dois estados sem frame viram pedido à UX/UI ([Pendências](#pendências-de-tela-e-escopo)) |
| VIII. Clientes sem regra | Atende | O aplicativo usa `editableUntil` e `viewer.canModerateMessages`, calculados no servidor, para mostrar as ações; o servidor confere tudo de novo |
| IX. Simplicidade | Atende | Sem serviço, dependência, fila nem infraestrutura nova. Uma tabela, duas rotas, um evento genérico no lugar de um por mudança |

## Contratos e decisões do acervo

- **Contratos** (alterados nesta branch; resumo em [contracts/README.md](contracts/README.md)):
  - [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), 0.3.0: `editMessage`, `deleteMessage`, `MessageKind`, `MessageDeletion`, `EditMessageInput`, `Message`, `MessagePreview`, `SendMessageInput`, `ConversationViewer.canModerateMessages`, `ConversationOrMessageNotFound`, `MESSAGE_WINDOW_EXPIRED` e a permissão `chat.messages.moderate`;
  - [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml), 0.2.0: `message.updated`;
  - [README dos contratos OpenAPI](../../docs/04-contratos/openapi/README.md): a permissão nova na tabela do Chat.
- **ADRs seguidos**: ADR-001, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-019, ADR-021, ADR-029, ADR-030, ADR-042 e, nas branches, ADR-043 (#161) e ADR-059 (#206). O ADR-059 fica, depois do merge, em [`docs/02-arquitetura/adrs/ADR-059-retencao-e-exclusao-de-mensagens-do-chat.md`](../../docs/02-arquitetura/adrs/ADR-059-retencao-e-exclusao-de-mensagens-do-chat.md). O ADR-062 (#209) mantém editar e apagar pelo REST, como aqui.
- **Sem ADR novo**: as decisões de mão única desta spec (prazo de guarda, exclusão lógica, auditoria sem texto) estão no ADR-059.
- **Decisões do Suricato**: DEC-004 q1 a q4, DEC-007 q1 e q3, DEC-017 q3 e q4, e a decisão da PO de 2026-11-26 (moderação a qualquer tempo). Pendente: DEC-090.

## Decisões do Tech Lead

As respostas às brechas do Chat que esta spec leva (mapa do Chat, seção 9).

**T1 — dono de `Message` e `SendMessageInput`.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): a SPEC-031 é dona de `Message` e `SendMessageInput`. Ela cria o discriminador `kind` (valor inicial `text`) e torna `body` opcional, obrigatório só em `kind: text` não apagada. As demais specs só acrescentam valores de `kind` e campos opcionais. O app trata `kind` desconhecido como "mensagem não suportada nesta versão". Forma aplicada: [pesquisa, R1](research.md#r1-o-formato-da-mensagem-kind-body-opcional-e-o-aviso-de-excluída).
Motivo: o app do Chat ainda não está nas lojas, então tornar `body` opcional é mão dupla. Com um dono só, cinco specs não disputam o mesmo schema.
Como desfazer: voltar `body` a obrigatório antes da primeira publicação do app, com mensagens sem corpo recebendo um texto padrão.

**T2 — evento genérico.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): um evento `message.updated` genérico, com a `Message` completa, criado pela 031. Eventos próprios só onde o público muda: recibo, só ao autor (025); contadores e silêncio, só aos aparelhos da pessoa (028); presença (027); fixação (034). Nenhum deles é criado aqui. Forma aplicada: [pesquisa, R6](research.md#r6-evento-messageupdated-e-a-entrega).
Motivo: um evento por mudança de mensagem multiplicaria os tratadores no app. O público diferente exige evento próprio.
Como desfazer: dividir `message.updated` em eventos específicos, mantendo o genérico por uma versão.

**T3 — migração.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): cada spec cria a migração Alembic sobre a ponta da própria base. Quem faz o segundo merge refaz o `down_revision`, sem migração de junção de cabeças. Aqui: `20261210_chat031`, sobre a `20261202_chat002` ([pesquisa, R11](research.md#r11-migração)).
Motivo: evita reservar números para specs que podem mudar de ordem.
Como desfazer: nenhuma ação: é só ordem de arquivo.

**T8 — retenção e exclusão.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): ADR-059 (PR #206): 5 anos do envio, expurgo físico diário e configurável, exclusão lógica pelo autor guardando o texto até o prazo, `unlinkFile` só no expurgo, auditoria sem texto. Aqui: exclusão lógica e versões guardadas; o expurgo físico é da SPEC-026 ([pesquisa, R5](research.md#r5-versões-anteriores-e-exclusão-lógica)).
Motivo: a DEC-007 q1 pedia ADR.
Como desfazer: ver o ADR-059.

**T17 — prazo, moderação, versões, mídia e auditoria.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): janela de 15 minutos medida pelo relógio do servidor. A permissão de moderação tem nome no `plan.md` da 031 e entra no catálogo do Chat: **`chat.messages.moderate`**, sem escopo ([pesquisa, R9](research.md#r9-permissão-de-moderação)). Na conferência da etapa 9, o Tech Lead reclassificou a permissão nova e a regra de quem modera como de mão única, por tocar em permissões (princípio IV): estão no [ADR-063 — Moderação e fixação de mensagens no Chat](../../docs/02-arquitetura/adrs/ADR-063-moderacao-e-fixacao-de-mensagens-no-chat.md) (PR #210, sem merge), itens 1 a 3 e 5 a 7, e o código que autoriza a remoção pela moderação espera o merge dele. As versões anteriores ficam numa tabela própria, `message_versions` (ADR-059). Na mídia, só a legenda é editável: `editMessage` só troca `body`, e a spec dona de cada `kind` diz se a legenda é editável. A auditoria vai em "Alterações de cadastro", sem texto (ADR-059, item 7).
Motivo: DEC-004; relógio do app não é confiável.
Como desfazer: ajustar a janela por configuração (`CHAT_MESSAGE_EDIT_WINDOW_SECONDS`).

## Decisões técnicas novas (mão dupla, para veto do Tech Lead)

Aplicadas neste plano pela recomendação; o Tech Lead pode vetar no relatório da etapa.

| Id | Decisão | Motivo | Como desfazer |
| --- | --- | --- | --- |
| N1 | `Message` e `SendMessageInput` mantêm `additionalProperties: false`; a extensibilidade vem de cada spec acrescentar o campo ao contrato na branch dela. O app ignora campos desconhecidos ([R1](research.md#r1-o-formato-da-mensagem-kind-body-opcional-e-o-aviso-de-excluída)) | ADR-011 na entrada; na resposta, o teste de contrato pega o vazamento do texto apagado | Tirar o `false` da resposta, com um teste próprio de vazamento |
| N2 | `editableUntil` na mensagem, só para o autor ([R3](research.md#r3-prazo-de-15-minutos-pelo-relógio-do-servidor)) | O app esconde as ações sem copiar a regra dos 15 minutos (princípio VIII), com ou sem a DEC-090 | Tirar o campo opcional; o app passa a somar 15 minutos a `createdAt` |
| N3 | Excluir a própria mensagem não exige `canPublish`; editar exige ([R4](research.md#r4-quem-edita-e-quem-exclui)) | Editar é publicar texto novo; apagar o próprio envio por engano não deve depender da liberação | Exigir `canPublish` também na exclusão, mudando uma condição no domínio |
| N4 | A própria mensagem segue sempre a regra do autor, com prazo, mesmo para o dono ou quem tem a permissão | A moderação é sobre mensagens de outros (DEC-004 q4); evita dois avisos para o mesmo caso | Permitir à moderação remover a própria mensagem depois do prazo |
| N5 | Uma operação `deleteMessage` para autor e moderação; o servidor decide pelo autor ([R2](research.md#r2-rotas-de-editar-e-excluir)) | Uma rota a menos; o autor não escolhe o tipo de aviso | Separar a rota da moderação, mantendo a atual por uma versão |
| N6 | `viewer.canModerateMessages` em `ConversationViewer` | O app não recalcula quem modera (princípio VIII) | Tirar o campo opcional |
| N7 | Códigos novos `MESSAGE_WINDOW_EXPIRED` (409) e `MESSAGE_NOT_FOUND` (404); o restante reaproveita `CONVERSATION_ACTION_NOT_ALLOWED` e `FORBIDDEN` ([R10](research.md#r10-códigos-de-erro)) | Regra de crescimento do ADR-019: o app age diferente nos dois casos novos | Trocar pelos códigos genéricos, com o app tratando pela mensagem |
| N8 | Repetição sem mudança responde 200, sem gravar, sem evento e sem auditoria | Nova tentativa depois de falha de rede não duplica versão nem auditoria | Responder 409 na repetição |
| N9 | Recuperação das mudanças ao reconectar: a página mais recente da conversa aberta; a remoção antiga aparece ao reabrir a conversa ([R6](research.md#r6-evento-messageupdated-e-a-entrega)) | A edição tem janela de 15 minutos; sem contador de mudanças nem rota nova | Acrescentar um contador de mudanças por conversa e um parâmetro de busca |
| N10 | `message.updated` só a quem entrou na conversa até o envio da mensagem | DEC-017 q3: quem entrou depois não vê a mensagem | Não se aplica: é regra já decidida, só aplicada ao evento novo |
| N11 | Migração com identificador pelo número da spec (`chat031`), e não por sequência | Duas specs em paralelo não escolhem o mesmo `chat004` | Renomear no merge |
| N12 | `kind` sem `CHECK` da lista no banco; validado no domínio | Cinco specs não disputam a mesma restrição | Acrescentar o `CHECK` numa migração |

## Pendências de tela e escopo

- **`[NEEDS CLARIFICATION: DEC-090]`** (pendente no Suricato, para a PO e UX/UI): o contador de tempo restante do CHAT 31.01 ("disponíveis por mais 12 min") e o "Enviar como nova mensagem" do CHAT 31.07 entram na spec? Recomendação registrada: sim para os dois, com o tempo calculado por `editableUntil` e o prazo conferido no servidor. O contrato já atende aos dois caminhos; só as tarefas de tela marcadas "espera a DEC-090" dependem dela.
- **DEC-100 q1** (pendente no Suricato, para a Bianca) — **recusa da edição com o texto vazio** (cenário 1.6, sem frame; a spec já registra "A UX/UI desenha"). Recomendação: o botão de salvar fica desabilitado com o texto vazio ou só com espaços, como o envio da SPEC-024, sem mensagem de erro. A tarefa do aplicativo espera o frame; o servidor já recusa com 400.
- **DEC-100 q2** (pendente no Suricato, para a Bianca) — **balão de `kind` desconhecido** ("mensagem não suportada nesta versão", T1), sem frame. Recomendação: o mesmo balão da mensagem apagada, com esse texto, sem ações. Só aparece quando outra spec acrescentar um `kind`; a tarefa do aplicativo espera o frame.

## Dependências e o que espera merge

- **Empilhada na SPEC-024** (PR #161, sem merge), conforme o ADR-039, item 3: o planejamento da 024 está concluído, a base foi trazida por `git merge` e é o único nível sem merge. O PR da 031 fica em rascunho até o merge do #161. Antes do código, trazer de novo a `feat/SPEC-024-mensagens-em-tempo-real` e a `dev`.
- **ADR-059** (PR #206, sem merge): as tarefas de exclusão lógica, versões anteriores e auditoria ficam marcadas "espera o merge do #206".
- **DEC-090**: as tarefas do contador e do "Enviar como nova mensagem" ficam marcadas "espera a DEC-090".
- **SPEC-023** (#160): a edição herda a regra do perfil restrito por `canPublish`; o `chat003` dela muda o `down_revision` de quem entrar depois.
- **SPEC-022** (já em `dev`): o dono do grupo e do canal manual (`role = owner`).

## Riscos com as outras specs do Chat

| Spec | Risco | Como se evita |
| --- | --- | --- |
| 023 | `chat003` e `chat031` sobre a `chat002`: duas cabeças | T3: quem fizer o segundo merge refaz o `down_revision` |
| 024 | Testes de contrato e mocks da 024 esperam `body` obrigatório e sem `kind`; o exemplo do `message.created` mudou | Tarefa de fundação atualiza `present_message`, o evento, os mocks e os testes da 024 nesta branch |
| 025 | Recibo é evento próprio, só ao autor; não deve usar `message.updated` | T2; a 025 acrescenta só a operação `receive` |
| 026 | O expurgo precisa apagar as versões; o `beforeSeq` deve devolver os avisos de excluída | `ON DELETE CASCADE` em `message_versions`; a 026 usa o mesmo montador de `Message` |
| 028 | A prévia do push e a contagem de não lidas não devem usar o texto da excluída | `MessagePreview` sem `body` na excluída; a 028 lê `deletion` |
| 029 | Legenda e anexos na mensagem excluída; edição da legenda | Lista fechada de campos no aviso; a 029 diz no plano dela se a legenda é editável e acrescenta `kind` |
| 030 | Citação, resposta e tópico de mensagem excluída; reações em excluída | A 030 lê `deletion` e mostra "mensagem apagada" (caso de borda da spec); reações ficam fora do aviso pela lista fechada |
| 032 | Prévia de link na edição (link novo ou removido) | Fica no plano da 032; `linkPreview` fica fora do aviso |
| 033 | Busca não pode achar texto excluído nem versão anterior | A 033 indexa só `body` atual de mensagem sem `deleted_at` (ADR-059) |
| 034 | Fixada ou favorita excluída | A 034 esconde a mensagem com `deletion` (caso de borda da spec) |
| 025, 034 | `MessageId`, `ConversationOrMessageNotFound` e `MESSAGE_NOT_FOUND` também criados na branch da 025 (texto um pouco diferente) e na da 034 (texto igual ao desta) | No merge, fica uma cópia só, com o texto desta spec, dona de `Message`. `MESSAGE_NOT_FOUND` entra no ADR-019 pelo #208, e `MESSAGE_WINDOW_EXPIRED`, pelo #210 |
| Todas | Arquivos únicos de OpenAPI e AsyncAPI e as versões 0.3.0 e 0.2.0 | Merge com `git merge` da base; quem entrar depois sobe a versão de novo |

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/031-edicao-e-exclusao-de-mensagens/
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

Caminhos sobre a estrutura do `chat-api` da SPEC-022 e da SPEC-024.

```text
services/chat-api/
├── alembic/versions/20261210_chat031_edicao_e_exclusao.py   # novo: colunas em messages, message_versions
├── src/chat_api/
│   ├── settings.py                         # + CHAT_MESSAGE_EDIT_WINDOW_SECONDS
│   ├── domain/
│   │   ├── message.py                      # + kind, situação, prazo, regras de editar, excluir e moderar
│   │   ├── permissions.py                  # + chat.messages.moderate
│   │   ├── conversation.py                 # + can_moderate_messages no viewer
│   │   └── audit.py                        # + ChatMessageEdited, ChatMessageDeleted, ChatMessageRemovedByModeration
│   ├── application/
│   │   ├── message_service.py              # + kind no envio; montagem da mensagem com aviso
│   │   ├── message_change_service.py       # novo: editMessage e deleteMessage
│   │   ├── message_fanout.py               # + aviso messageUpdated, filtro de entrada
│   │   ├── conversation_queries.py         # + prévia com deletion, canModerateMessages
│   │   └── ports/                          # + MessageVersionRepository; RealtimeNotifier.notify_message_updated
│   ├── api/
│   │   ├── routes/messages.py              # + PATCH e DELETE /messages/{messageId}
│   │   └── schemas/messages.py             # + EditMessageInput, present_message por lista fechada, message_updated_event
│   └── infrastructure/
│       ├── postgres_message_repository.py  # + trava, edição, exclusão, kind
│       ├── postgres_message_version_repository.py  # novo: só inclusão
│       └── realtime/postgres_notifier.py   # + messageUpdated
└── tests/
    ├── unit/                               # prazo, regras, aviso, auditoria sem texto
    ├── contract/                           # editMessage, deleteMessage, message.updated, kind
    └── integration/                        # versões, exclusão lógica, concorrência, aviso, distribuição

apps/mobile/src/
├── services/chat/
│   ├── chat-service*.js                    # + editMessage, deleteMessage (API e mock)
│   └── realtime/realtime-client*.js        # + message.updated
├── features/chat/
│   ├── message-model.js                    # + kind, editada, excluída, prazo, ações permitidas
│   ├── useConversationMessages.js          # + troca pelo id, recarga da página mais recente ao reconectar
│   └── components/
│       ├── MessageBubble/                  # + "(editada)", avisos de apagada e removida, kind desconhecido
│       ├── MessageActions/                 # novo: ações da mensagem (CHAT 31.01 a 31.04, 31.11)
│       └── Composer/                       # + modo de edição (CHAT 31.05 a 31.07)
└── app/chat/[id]/index.jsx                 # liga as ações e as confirmações (CHAT 31.08 e 31.09)
```

**Decisão de estrutura**: a edição e a exclusão ficam num caso de uso próprio (`message_change_service`), separado do envio, porque têm prazo, auditoria e versões que o envio não tem. As regras puras (prazo, quem edita, quem exclui, quem modera) ficam em `domain/message.py`, sem banco nem HTTP. A montagem da mensagem para a API e para os eventos é uma só (`present_message`), por lista fechada de campos quando excluída, e é usada por `sendMessage`, `listConversationMessages`, `editMessage`, `deleteMessage`, `message.created` e `message.updated`.

### Ordem de implementação sugerida

1. Trazer de novo a base (024 e `dev`) e conferir os testes do `chat-api` e do aplicativo.
2. Fundação: migração (`kind`, colunas e `message_versions`), domínio, `kind` no envio, `present_message` por lista fechada, `MessagePreview` com `deletion`, ajustes dos testes, mocks e cliente da 024. O mock de cliente das operações novas sai aqui, para o aplicativo andar em paralelo.
3. História 1: `editMessage`, versões, auditoria, `message.updated` (as versões e a auditoria esperam o #206).
4. História 2: `deleteMessage` do autor (espera o #206).
5. História 3: moderação, permissão e `canModerateMessages` (a gravação e a auditoria esperam o #206).
6. Aplicativo por história, pelos frames da spec.
7. Medição do SC-003 no ambiente local, com o resultado no PR.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| O plano segue para as tarefas com um `[NEEDS CLARIFICATION: DEC-090]` aberto (constituição, "Fluxo de desenvolvimento", "Decisão que falta") | A pendência é só de tela e escopo (contador do CHAT 31.01 e "Enviar como nova mensagem" do CHAT 31.07) e não muda o contrato, o modelo de dados nem as decisões técnicas: o contrato já atende aos dois caminhos. As duas tarefas que dependem dela (T045 e T046) estão marcadas "Espera a DEC-090" e saem da lista se a resposta for não. Modo direto do Tech Lead, 2026-12-10 | Esperar a DEC-090 para gerar as tarefas atrasaria as 77 tarefas que não dependem dela |
