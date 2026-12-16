# Plano de implementação: Status de envio, entrega e leitura

**Branch da spec**: `feat/SPEC-025-status-de-entrega-e-leitura` | **Data**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/025-status-de-entrega-e-leitura/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste. Plano escrito no modo direto do planejamento do Chat, a partir do mapa de contrato do G4 (seção 9, respostas do Tech Lead de 2026-12-10).

## Resumo

O autor vê, em cada mensagem que enviou numa conversa 1 pra 1 ou num grupo, se ela foi enviada, entregue ou lida, e, no grupo, quem recebeu e quem leu em "Informações da mensagem". Nos canais não há indicador, e na conversa em Solicitações a leitura só aparece depois do aceite. A spec cresce sobre o `chat-api` e as mensagens da [SPEC-024](../024-mensagens-em-tempo-real/plan.md), empilhada nesta branch.

- **Entrega.** O aparelho confirma cada `message.created` recebido pelo próprio WebSocket (`confirmDelivery`, tratado em sequência na conexão), sem chamada REST, para não renovar a sessão (ADR-005). As buscas que já trazem a conversa (`listConversations`, `getConversation`, `listConversationMessages`) também contam como entrega ([pesquisa, R1 e R2](research.md#r1-confirmação-de-entrega-pelo-websocket)).
- **Leitura.** É gravada quando o `last_read_seq` da SPEC-024 avança, por `markConversationRead` ou pelo envio de quem responde, para todas as mensagens do intervalo de uma vez ([R3](research.md#r3-leitura-pela-marca-de-leitura-da-spec-024)).
- **Recibos.** Tabela própria por mensagem e destinatário, apagada com a mensagem, e a marca `delivered_seq` na participação ([R4](research.md#r4-recibos-em-tabela-própria)). O status resumido é calculado na consulta, contando só os participantes do envio que continuam (DEC-053 q1, [R5](research.md#r5-status-resumido-e-quem-conta)).
- **Tempo real.** O evento `receipt.updated` vai só às conexões do autor, pelo mesmo aviso entre instâncias da SPEC-024 ([R7](research.md#r7-evento-de-recibo-só-ao-autor)).
- **Informações da mensagem.** Operação nova `getMessageInfo`, só para o autor ([R8](research.md#r8-informações-da-mensagem)).
- **Solicitações.** A leitura não é gravada até o aceite, e o aceite grava e emite a leitura do que já estava na tela ([R6](research.md#r6-leitura-escondida-em-solicitações)). A ligação com a SPEC-023 espera o merge do #160.

Ponto em aberto: **DEC-085** (pendente, para a Bianca). `[NEEDS CLARIFICATION: DEC-085 q1/q2]` — q1 (escopo), o resumo "Lida por X de Y · toque para ver" do CHAT 25.04; q2 (tela), a seção "Ainda não recebeu" em "Informações da mensagem". O modelo já calcula a contagem e o contrato já devolve quem não recebeu ([R10](research.md#r10-dec-085-contagem-no-resumo-e-quem-ainda-não-recebeu)). Só as tarefas marcadas com DEC-085 no `tasks.md` esperam a resposta.

Ponto em aberto: **DEC-098** (pendente, para a Bianca). `[NEEDS CLARIFICATION: DEC-098]` — tela: se a legenda "Enviada · Entregue · Lida" no topo do CHAT 25.01 aparece no aplicativo. Recomendação: não, é anotação do wireframe. Só a conferência da T034 depende dela; nenhuma tarefa de código muda.

## Contexto técnico

**Linguagem e versão**: Python 3.12 no `chat-api`; JavaScript (React Native com Expo) no aplicativo.

**Dependências principais**: as da SPEC-024, sem dependência nova. O evento entre instâncias usa o `LISTEN`/`NOTIFY` do PostgreSQL que a SPEC-024 já usa.

**Armazenamento**: PostgreSQL, banco `sura_chat` (ADR-001). Migração nova `chat_s025_recibos`: tabela `message_receipts` e coluna `conversation_participants.delivered_seq` ([modelo de dados](data-model.md)).

**Testes**:

- `tests/unit`: status resumido (quem conta, saída, entrada depois), regras de gravação (canal, próprio autor, antes da entrada, Solicitações), montagem de `receipt.updated` em lotes de 100, recusas de `getMessageInfo`.
- `tests/contract`: `getMessageInfo` e o `deliveryStatus` de `Message` contra o Contrato OpenAPI de Chat; `confirmDelivery` e `receipt.updated` contra o Contrato WebSocket do Chat, validados com JSON Schema.
- `tests/integration`: gravação idempotente dos recibos, avanço de `delivered_seq`, cascata no `DELETE` da mensagem, aviso `receipts` depois do commit, entrega do evento só ao autor com duas instâncias, e `getMessageInfo` com 50 participantes.
- Aplicativo: Jest e React Native Testing Library, com o mock de cliente e o mock da conexão em tempo real (ADR-021).

**Plataforma alvo**: `chat-api` em contêineres gerenciados (ADR-002), atrás do gateway de API; aplicativo Android, iOS e web.

**Partes afetadas**:

- `services/chat-api`: migração, recibos, confirmação pelo WebSocket, entrega implícita nas consultas, leitura no avanço da marca, `getMessageInfo`, aviso `receipts` e distribuição de `receipt.updated`;
- `apps/mobile`: status no balão, folha de ações da mensagem, "Informações da mensagem", confirmação e recibo no cliente em tempo real, e o mock;
- no acervo: o Contrato OpenAPI de Chat e o Contrato WebSocket do Chat ([contracts/README.md](contracts/README.md)).

**Metas de desempenho**:

- SC-001: "lida" no aparelho do autor em até 3 segundos em 95% dos casos. O caminho é `markConversationRead` (p95 abaixo de 300 ms com a gravação dos recibos), o commit, o aviso entre instâncias e uma escrita no socket do autor, como o `message.created` da SPEC-024.
- SC-003: `getMessageInfo` de um grupo de 50 participantes em até 2 segundos: uma consulta pela chave da mensagem e a resolução dos perfis em lote, com o cache da SPEC-022. Meta interna: p95 abaixo de 500 ms.
- `confirmDelivery`: uma escrita por mensagem e destinatário conectado, fora do caminho do envio.

**Restrições**:

- nenhuma chamada REST disparada por evento recebido (ADR-005; ADR-043, item 4): a confirmação vai pelo WebSocket;
- a leitura por participante só chega ao autor (FR-007), no REST e no WebSocket;
- nada de recibo em canal (FR-004) nem leitura em Solicitações antes do aceite (FR-005);
- nada fica guardado no aparelho (DEC-017 q4);
- texto de mensagem e identificador completo de conexão fora dos logs (princípio IV).

**Escala e escopo**: não há limite de participantes por grupo (spec da SPEC-022). A tabela cresce com mensagens × destinatários que receberam, só em conversa 1 pra 1 e grupo, e é apagada pelo expurgo (ADR-059). Uma operação REST nova, uma mensagem `receive` e um evento novo no WebSocket; telas CHAT 25.01 a 25.12.

## Verificação da constituição

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. Sem violação.*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` esclarecido (DEC-053 e DEC-054 já respondidas); plano e contratos entram na branch antes do código. A DEC-085 fica marcada como `[NEEDS CLARIFICATION]` só nos dois pontos dela, e as tarefas dependentes ficam marcadas |
| II. Contrato primeiro | Atende | Contrato OpenAPI e Contrato WebSocket alterados nesta branch, só com acréscimos ([contracts/README.md](contracts/README.md)); camelCase (ADR-010), validação 400 (ADR-011), `/api/v1` (ADR-012) e respostas de autorização (ADR-019). Nenhuma rota, evento ou esquema que o mapa atribui a outra spec: `Message` é da SPEC-031 (T1), e aqui entra só o campo opcional `deliveryStatus`. O lint do Redocly e a validação do AsyncAPI passam |
| III. Dados por serviço | Atende | Tudo no banco `sura_chat`. O `request_status` lido é do próprio Chat (SPEC-023). Perfis resolvidos na consulta (SPEC-022) |
| IV. Segurança e LGPD | Atende | `getMessageInfo` exige JWT, participação vigente e autoria; os demais recebem 409, sem a lista. `receipt.updated` só às conexões do autor. A confirmação vale só para o usuário do ticket da conexão. A leitura em Solicitações não é gravada antes do aceite (minimização). Recibos apagados com a mensagem (ADR-059, item 3) |
| V. Auditoria e logs | Atende | Entrega e leitura não são eventos do ADR-008 nem do histórico do ADR-029. Logs JSON com correlação, sem texto ([pesquisa, R14](research.md#r14-auditoria-histórico-e-logs)) |
| VI. Testes em camadas | Atende | Unitários, de contrato (REST e eventos) e de integração, inclusive com duas instâncias. Cada cenário de aceite tem teste no `tasks.md`; os da SPEC-023 usam o estado simulado até o #160; SC-001 e SC-003 com medição manual no PR |
| VII. Telas e estados | Atende | A spec liga cada estado aos frames CHAT 25.01 a 25.12, conferidos pelo MCP do Figma em 2026-12-10. Os frames de quem ainda não recebeu e de quem saiu faltam (spec, "Telas a desenhar"; DEC-085 q2) |
| VIII. Clientes sem regra | Atende | O aplicativo mostra o `deliveryStatus` e a lista que o servidor calcula; não esconde leitura nem calcula status sozinho |
| IX. Simplicidade | Atende | Sem serviço, dependência ou infraestrutura nova. Reusa o aviso entre instâncias e o registro de conexões da SPEC-024. Uma tabela e uma coluna |

## Decisões do Tech Lead

### Do mapa de contrato do Chat (seção 9.1)

**T2 — Eventos.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): um evento `message.updated` genérico, com a `Message` completa, criado pela SPEC-031; eventos próprios só onde o público muda. Esta spec leva o recibo, só ao autor (`receipt.updated`), e acrescenta a operação `receive` (`confirmDelivery`) no AsyncAPI. Motivo: um evento por mudança de mensagem multiplicaria os tratadores no app, e o público diferente exige evento próprio. Como desfazer: dividir `message.updated` em eventos específicos, mantendo o genérico por uma versão.

**T3 — Migrações.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): cada spec cria a migração Alembic sobre a ponta da própria base. Esta usa o id `chat_s025_recibos` e `down_revision = "20261202_chat002"`. Quem faz o segundo merge refaz o `down_revision`, sem migração de junção de cabeças. Motivo: evita reservar números para specs que podem mudar de ordem. Como desfazer: nenhuma ação; é só ordem de arquivo.

**T4 — Confirmação de entrega.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): confirmação de entrega pelo WebSocket (operação `receive`), mais entrega implícita ao buscar mensagens. Registrada no ADR-062, item 1 (PR #209), que revisa o item 1 do ADR-043. Motivo: uma chamada REST disparada por evento renovaria a janela de inatividade da sessão (ADR-005). Como desfazer: trocar por uma rota REST de confirmação.

**T5 — Recibos.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): tabela própria de recibos por mensagem e destinatário, só em conversa direta e grupo (canal sem indicador, DEC-006 q1), apagada com a mensagem (ADR-059, item 3). Na conversa em Solicitações, a leitura fica escondida e é emitida no aceite, por gancho no caso de uso da SPEC-023. Motivo: atende a DEC-006 q1 e a DEC-015 q6 sem coluna nova em `messages`. Como desfazer: migração que apaga a tabela; o resumo volta a "enviada".

**Usadas, de outras specs:** T1 (a SPEC-031 é dona de `Message`; aqui só o campo opcional `deliveryStatus`) e T8 (ADR-059, PR #206: expurgo físico, com os recibos apagados na mesma transação).

### Novas deste plano (mão dupla, para veto)

| Id | Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10) | Motivo | Como desfazer |
| --- | --- | --- | --- |
| D1 | Confirmação por mensagem: `{ action: "confirmDelivery", messageId }`, sem resposta; inválida é ignorada sem fechar a conexão ([R1](research.md#r1-confirmação-de-entrega-pelo-websocket)) | A entrega pela conexão é de no máximo uma vez; "até o seq N" marcaria como entregue o que se perdeu | Aceitar também lote ou "até o seq", como campo opcional |
| D2 | Entrega implícita também em `listConversations` e `getConversation`, até o `lastSeq`, e em `listConversationRequests` depois do #160 ([R2](research.md#r2-entrega-implícita-ao-buscar)) | Sem isso, abrir o aplicativo não faz a mensagem passar a entregue (teste independente da história 1) | Tirar a gravação dessas consultas; a entrega passa a depender da confirmação e de `listConversationMessages` |
| D3 | Coluna `delivered_seq` em `conversation_participants` como marca da entrega implícita ([R4](research.md#r4-recibos-em-tabela-própria)) | A lista de conversas não varre o histórico a cada abertura | Migração que remove a coluna; a consulta passa a usar anti-junção em `message_receipts` |
| D4 | Em Solicitações, a leitura não é gravada; no aceite, `read_at` recebe a hora do aceite nas mensagens até o `last_read_seq` ([R6](research.md#r6-leitura-escondida-em-solicitações)) | Não guardar uma hora de leitura que nunca será mostrada (minimização da LGPD) e cumprir o cenário 3.3 | Gravar a leitura escondida com a hora real e filtrar na consulta |
| D5 | `getMessageInfo` em `GET .../messages/{messageId}/info`: 409 `CONVERSATION_ACTION_NOT_ALLOWED` para outro autor e para canal, 404 `MESSAGE_NOT_FOUND` para mensagem que a pessoa não vê, lista única de participantes sem paginação, aceita também na conversa 1 pra 1 ([R8](research.md#r8-informações-da-mensagem)) | O 409 já é o código de "a conversa não admite a ação para quem pediu"; a lista única serve à DEC-085 q2 com qualquer resposta | Trocar o 409 por 403 com revisão do ADR-019; acrescentar paginação opcional |
| D6 | Evento `receipt.updated` com um destinatário e até 100 mensagens por evento, sem evento na saída de participante ([R7](research.md#r7-evento-de-recibo-só-ao-autor)) | Abrir uma conversa com muitas não lidas não manda um evento por mensagem | Um evento por mensagem; evento na saída de participante |
| D7 | Participante do envio = período que cobre o `created_at` da mensagem; quem saiu e voltou conta como quem saiu ([R5](research.md#r5-status-resumido-e-quem-conta)) | O período novo não vê a mensagem (DEC-017 q3) | Contar pelo usuário, e não pelo período |
| D8 | Ao reconectar e ao voltar ao primeiro plano, o aplicativo recarrega a última página da conversa aberta para atualizar os status ([R9](research.md#r9-sem-conexão-e-reconexão)) | Os status mudam sem mensagem nova, e a recuperação por `afterSeq` não os traz; é uma chamada já feita em interação | Operação própria de status por intervalo de `seq` |
| D10 | Campo opcional `ConversationViewer.awaitingCounterpartAcceptance`, verdadeiro na conversa 1 pra 1 enquanto o colega não aceitou, sem dizer se ele arquivou ou excluiu ([R6](research.md#r6-leitura-escondida-em-solicitações)); acrescentado na análise de 2026-12-10 | Sem ele, o aplicativo de quem enviou não tem como mostrar o aviso do CHAT 25.09: `viewer.requestStatus` só traz o estado do próprio colaborador | Tirar o campo; o aviso do CHAT 25.09 sai da tela |
| D9 | Esta spec cria a folha de ações da mensagem (toque longo) com "Informações da mensagem" nas mensagens próprias em grupo; a SPEC-030 e a SPEC-031 acrescentam as ações delas na mesma folha ([R13](research.md#r13-aplicativo)) | O CHAT 25.07 é desta spec, e a folha ainda não existe no aplicativo | Mover "Informações da mensagem" para outro ponto de entrada, com frame da UX/UI |

### Da implementação (Fase 2, depois do merge da `dev` com a SPEC-031 e a SPEC-032)

| Id | Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-16) | Motivo | Como desfazer |
| --- | --- | --- | --- |
| D11 | A migração tem a revisão `20261210_chat_s025_recibos` e `down_revision = "20261210_chat032"`, a cabeça da `dev`, no lugar da `chat002` (T3) | A `dev` trouxe a `chat031` e a `chat032`; sem o encadeamento, o Alembic teria duas cabeças | Refazer o `down_revision` quando outra migração entrar antes desta, como manda a T3 |
| D12 | A porta `RequestStatusReader` recebe os repositórios da transação de quem chama (`request_status(repositories, conversation_id, user_id)`) | O adaptador real da T059 lê `conversation_participants.request_status` na mesma transação que grava a leitura, sem abrir outra | Trocar a assinatura por uma sem os repositórios e abrir uma leitura própria no adaptador |
| D13 | O `ReceiptService` não falha quem chama: a confirmação inválida devolve falso e a entrega implícita, com erro, só registra `chat_receipts_failed`. A leitura (`record_read`) roda na transação de quem chama, e o erro dela sobe, como o do `advance_read` | A entrega é secundária à resposta (R2); a leitura é parte do avanço da marca, que já desfaz tudo junto | Engolir também o erro da leitura, com savepoint próprio |
| D14 | O teste do expurgo (T063) entra já com a base, porque o #206 recebeu merge e o `ON DELETE CASCADE` nasce na migração da T005 | Confere a cascata junto com a tabela que a cria | Mover o teste para a Fase 6, sem mudar o conteúdo |

### Da implementação (Fase 3, história 1)

| Id | Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-16) | Motivo | Como desfazer |
| --- | --- | --- | --- |
| D15 | O aviso `receipts` entra na fila por conversa da escuta, como o `message` (`notice_queue_key`), em vez de ser tratado na hora, como o `messageUpdated` | Tratados ao mesmo tempo, o recibo de entrega lido antes do de leitura poderia chegar depois dele e voltar o status do autor de "lida" para "entregue"; na fila, o recibo também chega depois do `message.created` da mesma conversa | Tirar `receipts` de `notice_queue_key`; o recibo volta a ser tratado na hora, e o aplicativo passa a ignorar o status que regride |
| D16 | O `message.created` enviado às outras conexões do autor leva `deliveryStatus: sent` na conversa 1 pra 1 e no grupo, como a resposta de `sendMessage` (modelo de dados, "Status resumido"); a repetição de `sendMessage` com o mesmo `clientMessageId` devolve o status de agora, e não `sent` | O outro aparelho do autor mostra o status sem nova busca, e a repetição não faz o status voltar | Tirar o campo do evento e devolver `sent` também na repetição |
| D17 | `Participation` ganha `delivered_seq`, lido com o período, para a lista de conversas só gravar a entrega implícita onde `lastSeq > delivered_seq`, sem abrir transação nas demais (D2, D3) | Sem o filtro, cada `listConversations` abriria uma transação com trava por conversa da página | Tirar o campo e deixar o filtro só no repositório (`record_delivery_up_to`), que já devolve `None` sem mudança |

### Da implementação (Fase 4, história 2, com a DEC-085 decidida)

A DEC-085 foi decidida pela Bianca: q1 entra ("Lida por X de Y", com Y contando só os participantes do envio que continuam no grupo, DEC-053 q1, só no grupo e só para o autor); q2 fica no aplicativo, e `getMessageInfo` já devolve quem não tem `deliveredAt`.

| Id | Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-16) | Motivo | Como desfazer |
| --- | --- | --- | --- |
| D18 | `readCount` e `recipientsCount` vêm em `listConversationMessages`, na resposta de `sendMessage` (nova, com `readCount: 0`, e repetida) e nos itens de `receipt.updated`; o `message.created` às outras conexões do autor leva só `deliveryStatus: sent`, sem as contagens, que chegam no primeiro `receipt.updated` ou na próxima busca | A resposta do envio já tem a consulta do resumo na transação; pôr as contagens no `message.created` exigiria outra consulta na distribuição de toda mensagem do grupo, para um aparelho do autor que não é o que enviou | Acrescentar as contagens no `_load` de `message_fanout.py` e no montador do `message.created` |
| D19 | `getMessageInfo` de mensagem excluída responde 404 `MESSAGE_NOT_FOUND`, como a mensagem que a pessoa não vê, antes da conferência de autoria; o perfil do participante sem cadastro em Usuários sai como inativo e sem nome, como o autor em `listConversationMessages` | A excluída não tem status (SPEC-031, pesquisa R11) e o mock do aplicativo já responde assim; o perfil ausente não pode derrubar a lista | Responder 409 para a excluída; tirar o participante sem cadastro da lista |

Nenhuma decisão nova é de mão única pelo teste do `AGENTS.md`: nada altera dado já salvo em produção (a SPEC-024 ainda não está em produção), o contrato só recebe acréscimos, a regra de quem vê a leitura já está decidida (DEC-006 q1, DEC-015 q6, FR-007) e não há custo nem fornecedor.

## Contratos e decisões do acervo

- **Contratos** (resumo em [contracts/README.md](contracts/README.md)):
  - [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml): operação nova `getMessageInfo`; `Message.deliveryStatus` e `ConversationViewer.awaitingCounterpartAcceptance` opcionais; `MessageDeliveryStatus`, `MessageRecipient`, `MessageInfo`, `MessageInfoEnvelope`; parâmetro `MessageId`; resposta `ConversationOrMessageNotFound` (`MESSAGE_NOT_FOUND`); textos de `listConversations`, `getConversation`, `listConversationMessages`, `markConversationRead`, `sendMessage` e `ConversationConflict`;
  - [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml): `confirmDelivery` (`receive`) e `receipt.updated` (`send`).
- **ADRs seguidos**: ADR-001, ADR-005, ADR-007, ADR-010, ADR-011, ADR-012, ADR-019, ADR-021, ADR-029, ADR-042, ADR-043 (da SPEC-024, nesta branch pelo empilhamento), ADR-045 (item 7, a leitura em Solicitações) e ADR-050. O ADR-059 (retenção, item 3) está no PR #206, sem merge. O [ADR-062](../../docs/02-arquitetura/adrs/ADR-062-mensagens-do-aparelho-na-conexao-e-permissao-da-presenca.md) (PR #209, sem merge) revisa o item 1 do ADR-043 para a conexão aceitar o `confirmDelivery`; o código que trata a mensagem do aparelho espera o merge dele. O código `MESSAGE_NOT_FOUND` (D5) entra no catálogo do ADR-019 pelo PR #208, sem merge.
- **ADR novo**: nenhum.
- **Dependências de outras specs**:
  - [SPEC-024](../024-mensagens-em-tempo-real/plan.md) (PR #161, sem merge): empilhada nesta branch. O `/speckit-implement` não espera o merge dela; o PR fica em rascunho até esse merge (ADR-039, item 3).
  - [SPEC-023](../023-solicitacoes-e-perfil-restrito/plan.md) (PR #160, sem merge): o FR-005 e os cenários 3.2 e 3.3 são testados com o estado de Solicitações simulado; o adaptador real e o gancho no aceite esperam o merge do #160. Esta branch já recebeu o planejamento da SPEC-023 em 2026-12-08 (merge `a651b99b`), sem código dela.
  - **Por tela** (conferência da coluna "Depende de" e da seção "Dependências entre specs" do `spec.md`, 2026-12-10):

    | Tela (frames) | Depende de | Como o plano trata |
    | --- | --- | --- |
    | Conversa 1 pra 1 (CHAT 25.01 a 25.03) | SPEC-024: confirmação do servidor, "em envio" e "não enviada" do CHAT 25.02, aviso de sem conexão | Confirmado. A SPEC-024 está empilhada; o balão e o aviso dela recebem só o indicador e o texto do CHAT 25.03 (T033). A confirmação pelo aparelho também espera o ADR-062 (#209: T029, T032) |
    | Grupo e "Informações da mensagem" (CHAT 25.04 a 25.07, 25.10 a 25.12) | SPEC-024 | Confirmado; nenhuma dependência da SPEC-023. O resumo "Lida por X de Y" do CHAT 25.04 espera a DEC-085 q1 (T051 a T053) |
    | Canal (CHAT 25.08) | SPEC-024 | Confirmado; a linha "Canais e Solicitações" do `spec.md` junta as duas telas, mas o canal não depende da SPEC-023 |
    | Solicitações (CHAT 25.09) | SPEC-024 e SPEC-023 | Confirmado. Regra testada com o estado simulado (T055 a T057); a ligação real, a entrega implícita em `listConversationRequests` e o aviso da tela esperam o merge do #160 (T059 a T061) |

  - SPEC-031: dona de `Message`, de `message.updated` e da mensagem apagada, que deixa de mostrar o status (caso de borda).
  - SPEC-026: expurgo que apaga os recibos pela cascata (ADR-059).
  - SPEC-028: contador de não lidas, que não muda aqui.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/025-status-de-entrega-e-leitura/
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

```text
services/chat-api/
├── alembic/versions/20261210_chat_s025_recibos.py   # message_receipts e delivered_seq
├── src/chat_api/
│   ├── domain/
│   │   └── receipts.py                     # novo: status resumido, quem conta (DEC-053 q1), regras de gravação
│   ├── application/
│   │   ├── receipt_service.py              # novo: confirmar, entrega implícita, leitura, aceite, getMessageInfo
│   │   ├── receipt_fanout.py               # novo: aviso `receipts` → receipt.updated só ao autor
│   │   ├── message_service.py              # leitura no avanço da marca; deliveryStatus; entrega implícita
│   │   ├── conversation_queries.py         # entrega implícita em listConversations e getConversation
│   │   ├── message_fanout.py               # despacha o aviso `receipts` ao receipt_fanout
│   │   └── ports/                          # + ReceiptRepository, RequestStatusReader; RealtimeNotifier.notify_receipts
│   ├── api/
│   │   ├── routes/messages.py              # getMessageInfo
│   │   ├── routes/realtime.py              # trata `confirmDelivery` ao lado do `ping`
│   │   └── schemas/messages.py             # deliveryStatus, MessageInfo, receipt.updated
│   └── infrastructure/
│       ├── postgres_receipt_repository.py  # novo
│       ├── postgres_message_repository.py  # advance_read devolve a marca anterior
│       ├── postgres_conversation_repository.py # open_participation grava delivered_seq
│       └── realtime/postgres_notifier.py   # notify_receipts
└── tests/
    ├── unit/
    ├── contract/                           # test_contract_coverage, test_message_info_contract, test_realtime_events_contract
    └── integration/

apps/mobile/src/
├── services/chat/
│   ├── chat-service*.js                    # + getMessageInfo (API e mock); deliveryStatus nos tipos
│   └── realtime/realtime-client*.js        # confirmDelivery e receipt.updated (real e mock)
├── features/chat/
│   ├── useConversationMessages.js          # aplica receipt.updated; recarrega a última página ao reconectar
│   ├── useMessageInfo.js                   # novo: carregar, erro, sem conexão, atualização em tempo real
│   └── components/
│       ├── MessageBubble/                  # indicador de enviada, entregue e lida
│       ├── MessageActions/                 # novo: folha de ações do toque longo (CHAT 25.07)
│       └── MessageInfo/                    # novo: seções da tela (CHAT 25.05, 25.06, 25.10 a 25.12)
└── app/chat/[id]/messages/[messageId]/info.jsx   # nova rota
```

**Decisão de estrutura**: os recibos ficam num caso de uso próprio (`receipt_service`), chamado pelo `message_service`, pelas consultas de conversa e pela conexão em tempo real, para que a regra de gravação more num lugar só. O domínio (`receipts.py`) não conhece banco nem HTTP. O estado de Solicitações entra pela porta `RequestStatusReader`, com o adaptador provisório até o #160. A distribuição do recibo reaproveita a escuta e o registro de conexões da SPEC-024.

### Ordem de implementação sugerida

1. Contratos já aplicados nesta branch. Mock de cliente e mock da conexão em seguida, para o aplicativo andar em paralelo.
2. Migração, domínio do status e repositório dos recibos.
3. Leitura no avanço da marca e entrega implícita; `deliveryStatus` em `listConversationMessages` e `sendMessage` (história 1).
4. `confirmDelivery` e `receipt.updated` com o aviso entre instâncias (história 1 em tempo real).
5. `getMessageInfo` e a regra do grupo (história 2).
6. Canais e Solicitações com o estado simulado (história 3); a ligação real depois do #160.
7. Aplicativo pelos frames CHAT 25.01 a 25.12; DEC-085 quando respondida.
8. Medição do SC-001 e do SC-003, com o resultado no PR.

## Acompanhamento de complexidade

Sem violação a justificar.

## Análise (`/speckit-analyze`, 2026-12-10)

Resolvido no plano e nas tarefas:

- o aviso do CHAT 25.09 não tinha dado para quem enviou: entrou `ConversationViewer.awaitingCounterpartAcceptance` (decisão D10) no contrato, na pesquisa (R6) e nas tarefas T003, T057, T059 e T061;
- a entrega implícita só tinha teste em `listConversations`: T019 passou a cobrir também `getConversation`, `listConversationMessages` e a falha na gravação sem mudar a resposta;
- a confirmação em excesso por uma conexão: tratada em sequência no laço da própria conexão (R1), coberta em T019.

Cobertura: os 8 FR, os 3 SC e os 13 cenários de aceite têm tarefa, e os 5 casos de borda também (T023, T039, T064 e T066). Nenhuma violação da constituição. Os ajustes de texto do `spec.md` ficam com a Bianca, fora deste plano.

Segunda passada (2026-12-10, depois do `f15b746d` da Bianca, "Dependências entre specs" e coluna "Depende de"): as dependências por tela do `spec.md` conferem com o plano; entrou a tabela "Por tela" em [Contratos e decisões do acervo](#contratos-e-decisões-do-acervo) e a nota correspondente no `tasks.md`, com o ADR-062 (#209) nas dependências externas. Nenhuma tarefa nova.
