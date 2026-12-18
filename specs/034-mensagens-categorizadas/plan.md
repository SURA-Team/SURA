# Plano de implementação: Mensagens fixadas, favoritas e categorias

**Branch da spec**: `feat/SPEC-034-mensagens-categorizadas` | **Data**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/034-mensagens-categorizadas/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste. Planejado no modo direto do Tech Lead, com as respostas às brechas do Chat aceitas de antemão em 2026-12-10.

## Resumo

Quem responde pela conversa fixa até 3 mensagens no topo, por 24 horas, 7 dias ou sempre, e todos os participantes as veem (DEC-008 q2, DEC-018 q3). Cada colaborador marca mensagens como favoritas e as organiza em até 20 categorias pessoais, que ninguém mais vê. A spec cresce sobre o `chat-api` da SPEC-022 (em `dev`) e as mensagens da SPEC-024 (PR #161, empilhada nesta branch).

- **Onze operações REST novas**, todas idempotentes nas marcações: fixar e desafixar, favoritar e desfavoritar, definir as categorias de uma mensagem, a lista de favoritas e o cadastro e a lista das categorias ([pesquisa, R1](research.md#r1-rotas-subrecursos-da-mensagem-e-listas-pessoais)).
- **Fixadas na conversa.** `getConversation` traz `pinnedMessages` e `viewer.canPinMessages`. O prazo é conferido na consulta, sem rotina, e o limite de 3, sob a trava da conversa ([R2](research.md#r2-quem-fixa-e-o-que-é-recusado) e [R3](research.md#r3-prazo-da-fixada-conferido-na-consulta-e-limite-de-3)).
- **Um evento próprio**, `conversation.pinnedMessagesUpdated`, aos participantes, pelo caminho do `message.created` da SPEC-024 (T2). Favoritas e categorias não têm evento ([R5](research.md#r5-evento-conversationpinnedmessagesupdated-t2) e [R6](research.md#r6-favoritas-e-categorias-sem-evento-entre-os-aparelhos)).
- **Marcações na mensagem.** `Message.viewerMarks`, opcional, só nas respostas REST feitas à pessoa ([R7](research.md#r7-marcações-pessoais-na-mensagem-messageviewermarks)).
- **Aplicativo:** ações da mensagem, faixa e lista de fixadas, "Mensagens salvas" com Favoritas e Categorias, e as folhas de tempo, limite, categorizar, nova categoria e excluir, pelos frames CHAT 34.01 a 34.18.

As decisões técnicas, com as alternativas, estão na [pesquisa](research.md).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no backend; JavaScript (React Native com Expo) no aplicativo.

**Dependências principais**: as da SPEC-024, sem dependência nova no `chat-api` nem no aplicativo.

**Armazenamento**: PostgreSQL, banco `sura_chat` (ADR-001). Migração nova `20261210_chat034` sobre a `20261202_chat002`, com `pinned_messages`, `favorite_messages`, `message_categories` e `message_category_marks`, conforme o [modelo de dados](data-model.md).

**Testes**:

- `chat-api`, em `tests/unit`: `can_pin_messages` por tipo de conversa e situação, prazo da fixada, nome e chave da categoria, limites, montagem de `viewerMarks` e da lista de fixadas por pessoa.
- `chat-api`, em `tests/contract`: as 11 operações contra o Contrato OpenAPI de Chat, `getConversation` com `pinnedMessages` e `canPinMessages`, `listConversationMessages` com `viewerMarks`, o evento contra o AsyncAPI, e o teste de isolamento (SC-002): nenhuma resposta a B traz marcação ou categoria de A.
- `chat-api`, em `tests/integration`: limite de 3 com fixações concorrentes, vencimento pelo relógio do banco, limite de 20 com criações concorrentes, nome repetido, `CASCADE` na exclusão da categoria e no `DELETE` da mensagem, aviso `pinnedMessages` só depois do commit e distribuição filtrada pela entrada.
- Aplicativo: Jest e React Native Testing Library, com o mock de cliente e o mock da conexão em tempo real da SPEC-024.

**Plataforma alvo**: `chat-api` em contêineres gerenciados (ADR-002); aplicativo Android, iOS e web.

**Partes afetadas**:

- `services/chat-api`: domínio da conversa e das marcações, casos de uso novos, repositórios, aviso entre instâncias, distribuição, rotas, permissão (descrição) e migração;
- `apps/mobile`: cliente REST e mock, cliente em tempo real, telas da conversa e telas novas de mensagens salvas;
- no acervo: o Contrato OpenAPI de Chat, o Contrato WebSocket do Chat e o README dos contratos OpenAPI, já alterados nesta branch ([contracts/README.md](contracts/README.md)).

**Metas de desempenho**:

- SC-003: `listFavoriteMessages` com p95 abaixo de 500 ms com 500 favoritas, para a lista abrir em até 2 segundos ([R15](research.md#r15-desempenho-sc-003)).
- Fixar, desafixar e marcar com p95 abaixo de 300 ms, a meta do `sendMessage`; o evento de fixação chega aos conectados no prazo do SC-001 da SPEC-024.
- SC-001: um toque da faixa ou da lista até a mensagem, pelo `aroundSeq` da SPEC-026.

**Restrições**:

- quem fixa é conferido no servidor, também na chamada direta (cenário 1.3, princípio VIII);
- nenhuma resposta ou evento a uma pessoa traz favorita, categoria ou marcação de outra (FR-003, FR-004, SC-002);
- nada do Chat fica guardado no aparelho (DEC-017 q4): sem fila de marcações sem conexão;
- o nome das categorias e o texto das mensagens não vão a log.

**Escala e escopo**: a fixada custa o mesmo que um envio (uma gravação, um aviso e uma escrita por conexão aberta). As marcações pessoais não geram distribuição. São 11 operações REST, 3 campos opcionais em esquemas existentes, 1 evento e os frames CHAT 34.01 a 34.18.

## Verificação da constituição

*Conferida antes da Fase 0, de novo depois do desenho da Fase 1 e na análise de 2026-12-14. Sem violação de princípio. Os pontos em aberto estão em [Pendências](#pendências-de-tela-e-escopo): dois de tela (UX/UI) e duas divergências com o ADR-019 revisto no #208, para o Tech Lead (D-034-3 e D-034-4).*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` na branch; plano e contratos antes do código. O dono do canal manual está decidido no ADR-063 (#210, sem merge); a entrada de "Mensagens salvas", na DEC-102 q1 (decidida em 2026-12-11). Ficam dois pontos de tela (renomear e 21ª categoria) e as divergências D-034-3 e D-034-4 com o ADR-019, marcados nas tarefas |
| II. Contrato primeiro | Atende | OpenAPI e AsyncAPI alterados nesta branch, antes do código, só com acréscimos, com ADR-010 (`camelCase`), ADR-011 (400 estrito, `additionalProperties: false`), ADR-012 (`/api/v1`) e ADR-019 (403 com `requiredPermission`, 404 sem revelar, códigos novos na tabela). Campos novos em `Message` são opcionais, como a T1 manda. Lint do Redocly sem erro. Mocks pelo ADR-021 |
| III. Dados por serviço | Atende | Tudo no `sura_chat`; nada copiado de outro serviço. A permissão vem da Auth API |
| IV. Segurança e LGPD | Atende | Quem fixa conferido no servidor, pela permissão do catálogo (ADR-007) e pela regra da DEC-008 q2; favoritas e categorias isoladas por pessoa, com a categoria alheia respondendo como inexistente (404). Fixadas filtradas pela entrada (DEC-017 q3). Expurgo pelo `CASCADE` (ADR-059, item 3). Quem fixa e o alcance de `chat.channels.manage` estão no [ADR-063 — Moderação e fixação de mensagens no Chat](../../docs/02-arquitetura/adrs/ADR-063-moderacao-e-fixacao-de-mensagens-no-chat.md) (PR #210, sem merge): o Tech Lead reclassificou a T21 como de mão única na conferência da etapa 9, por tocar em permissões. O código que autoriza a fixação espera o merge do #210 |
| V. Auditoria e logs | Atende | Sem evento do ADR-008 e sem item de histórico (ADR-029), justificado em [R12](research.md#r12-auditoria-histórico-e-logs). Logs JSON com correlação, sem nome de categoria nem texto |
| VI. Testes em camadas | Atende | Unitários, de contrato (REST e evento) e de integração; cada cenário de aceite com teste no `tasks.md`; SC-003 com medição no PR |
| VII. Telas e estados | Atende, com pedidos à UX/UI | Os estados da spec ligados aos frames CHAT 34.01 a 34.18, conferidos no Figma em 2026-12-10. Pontos sem frame viram pedido |
| VIII. Clientes sem regra | Atende | O aplicativo usa `canPinMessages`, `expiresAt`, `viewerMarks` e `maxCategories`, calculados no servidor; o servidor confere tudo de novo |
| IX. Simplicidade | Atende | Sem serviço, dependência, fila, rotina nem infraestrutura nova. Quatro tabelas, um evento |

## Contratos e decisões do acervo

- **Contratos** (alterados nesta branch; resumo em [contracts/README.md](contracts/README.md)):
  - [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), 0.3.0: as 11 operações, os esquemas novos, `Conversation.pinnedMessages`, `ConversationViewer.canPinMessages`, `Message.viewerMarks` e os códigos novos;
  - [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml), 0.2.0: `conversation.pinnedMessagesUpdated`;
  - [README dos contratos OpenAPI](../../docs/04-contratos/openapi/README.md): os códigos novos e o uso de `chat.channels.manage` para fixar.
- **ADRs seguidos**: ADR-001, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-019 (com a revisão de 2026-12-10, que entrou na `dev` pelo #208: `MESSAGE_NOT_FOUND` na classe Chat e a leitura de quem saiu só em `getConversation`, `listConversationMessages` e `listConversationHistory`), ADR-021, ADR-029, ADR-030, ADR-042 (item 6), ADR-050 e, nas branches, ADR-043 (#161) e ADR-059 (#206).
- **ADR novo:** [ADR-063 — Moderação e fixação de mensagens no Chat](../../docs/02-arquitetura/adrs/ADR-063-moderacao-e-fixacao-de-mensagens-no-chat.md) (PR #210, sem merge). Quem fixa em cada tipo de conversa, com o dono do canal manual incluído e `chat.channels.manage` valendo também nos canais automáticos, e as recusas. A retenção das marcações segue o ADR-059.
- **Decisões do Suricato**: DEC-008 q2, DEC-017 q3 e q4, DEC-018 q3, DEC-102 q1 (entrada de "Mensagens salvas") e as decisões da PO de 2026-11-26 citadas na spec.

## Decisões do Tech Lead

As respostas às brechas do Chat que esta spec leva ou usa (mapa do Chat, seção 9).

**T21 — fixar, favoritar e categorias.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): quem fixa é o dono do grupo, quem tem `chat.channels.manage` no canal e qualquer participante na conversa 1 pra 1 (DEC-008 q2). O prazo da fixada é conferido na consulta, sem rotina. Limite de 3 fixadas e até 20 categorias. O expurgo remove as entradas (ADR-059). Favoritas e categorias são pessoais. A permissão e o dono do canal manual ficaram no ADR-063 (PR #210), que reclassificou essa parte como de mão única. Forma aplicada: [pesquisa, R2](research.md#r2-quem-fixa-e-o-que-é-recusado), [R3](research.md#r3-prazo-da-fixada-conferido-na-consulta-e-limite-de-3) e [R10](research.md#r10-categorias-nome-limite-e-ordem).
Motivo: DEC-008 q2 e DEC-018 q3; menos uma rotina.
Como desfazer: rotina de limpeza, se a consulta ficar lenta.

**T2 — evento de fixação.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): um evento `message.updated` genérico, com a `Message` completa, é da SPEC-031; eventos próprios só onde o público muda, e a fixação é um deles. Aqui: `conversation.pinnedMessagesUpdated`, aos participantes vigentes, com a lista das fixadas que cada um pode ler. Favoritas e categorias não têm evento entre os aparelhos da pessoa (N4). Forma aplicada: [pesquisa, R5](research.md#r5-evento-conversationpinnedmessagesupdated-t2).
Motivo: um evento por mudança de mensagem multiplicaria os tratadores no app. O público diferente exige evento próprio.
Como desfazer: dividir `message.updated` em eventos específicos, mantendo o genérico por uma versão.

**T3 — migração.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): cada spec cria a migração Alembic sobre a ponta da própria base. Quem faz o segundo merge refaz o `down_revision`, sem migração de junção de cabeças. Aqui: `20261210_chat034`, sobre a `20261202_chat002` ([pesquisa, R13](research.md#r13-migração)).
Motivo: evita reservar números para specs que podem mudar de ordem.
Como desfazer: nenhuma ação: é só ordem de arquivo.

**T8 — expurgo (ADR-059).** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): ADR-059 (PR #206): 5 anos do envio, expurgo físico diário e configurável, exclusão lógica pelo autor guardando o texto até o prazo, `unlinkFile` só no expurgo, auditoria sem texto. Aqui: as fixações, as favoritas e as marcações de categoria saem com a mensagem pela chave estrangeira com `ON DELETE CASCADE`, a regra D7 da SPEC-026 ([pesquisa, R9](research.md#r9-mensagem-excluída-editada-e-expurgada)). A tarefa que confere isso no expurgo espera o merge do #206 (e o da SPEC-026, dona da rotina).
Motivo: a DEC-007 q1 pedia ADR.
Como desfazer: ver o ADR-059.

**T6 e T7 — salto e leitura por período (SPEC-026, usadas).** O "tocar vai até a mensagem" (cenários 1.4 e 2.3) usa o `aroundSeq` de `listConversationMessages`, da SPEC-026, sem criar parâmetro. Favoritar e categorizar seguem a regra de quem pode ler da SPEC-026 (FR-005), por referência ([pesquisa, R8](research.md#r8-quem-pode-favoritar-e-categorizar)). As tarefas do salto e da leitura por quem saiu ficam marcadas "espera o merge da 026 (#163)".

**T1 — `Message` (SPEC-031, usada).** A 034 só acrescenta o campo opcional `viewerMarks`, compatível com a forma da 031 (`kind`, `body` opcional, `editedAt`, `deletion`, e, só ao autor, `clientMessageId` e `editableUntil`). Os dois convivem no merge ([contracts/README.md](contracts/README.md#convivência-no-merge)).

## Decisões técnicas novas (mão dupla, para veto do Tech Lead)

Aplicadas neste plano pela recomendação; o Tech Lead pode vetar no relatório da etapa.

| Id | Decisão | Motivo | Como desfazer |
| --- | --- | --- | --- |
| N1 | Subrecursos idempotentes da mensagem (`PUT`/`DELETE .../pin`, `.../favorite`, `PUT .../categories` que substitui o conjunto) e listas pessoais em `/chat/favorites` e `/chat/categories` ([R1](research.md#r1-rotas-subrecursos-da-mensagem-e-listas-pessoais)) | Mesma autorização das operações de mensagem; repetição e estado velho inofensivos; um "Salvar" por chamada (CHAT 34.15) | Trocar por `POST` e `DELETE` por item, mantendo as rotas atuais por uma versão |
| N2 | Fixar de novo a mesma mensagem troca o tempo, contado de agora, sem ocupar vaga; desafixar o que não está fixado responde 204 | O CHAT 34.03 pode ser aberto de novo numa fixada; repetição não erra | Responder 409 na repetição |
| N3 | Fixadas vistas por cada um só a partir da própria entrada (DEC-017 q3); o limite de 3 conta todas; quem não participa mais recebe `pinnedMessages` ausente ([R4](research.md#r4-quem-vê-cada-fixada)) | Não revelar mensagem anterior à entrada; o limite é da conversa | O campo para quem saiu pode passar a vir; o filtro pela entrada é a DEC-017 q3 e não se desfaz aqui |
| N4 | Favoritas e categorias sem evento entre os aparelhos da pessoa ([R6](research.md#r6-favoritas-e-categorias-sem-evento-entre-os-aparelhos)) | Nada guardado no aparelho; operações idempotentes; sem destinatário novo na distribuição | Acrescentar `viewer.marksUpdated` aos aparelhos da pessoa |
| N5 | `Message.viewerMarks` opcional, só nas respostas REST feitas à pessoa; ausente nos eventos e nas fixadas ([R7](research.md#r7-marcações-pessoais-na-mensagem-messageviewermarks)) | Ações e categorizar sem chamada extra; chips do CHAT 34.08 | Tirar o campo; rota de marcações por mensagem |
| N6 | Mensagem excluída (SPEC-031): as três marcações são apagadas na transação da exclusão, com o evento de fixação; consultas filtram `deleted_at IS NULL` ([R9](research.md#r9-mensagem-excluída-editada-e-expurgada)) | FR-006; a fixada escondida travaria o limite de 3 | Só esconder nas consultas, liberando a vaga na contagem |
| N7 | Fixar exige participação vigente e conversa não só leitura; recusa 403 (canal sem a permissão), 409 (grupo sem ser dono, só leitura) ou 404 `MESSAGE_NOT_FOUND` (mensagem excluída, D-034-4) | Mesma forma de `send_refusal` (SPEC-024) e do ADR-019 | Permitir fixar em conversa só leitura |
| N8 | Favoritar e categorizar exigem participação vigente (D-034-3); a favorita feita antes da saída continua nas listas; `unfavoriteMessage` sem conferência, sempre 204 ([R8](research.md#r8-quem-pode-favoritar-e-categorizar)) | ADR-019; cenário 2.5 só pede que a favorita continue; desmarcar só toca dado da pessoa | Ler por períodos da SPEC-026 |
| N9 | Nome da categoria de 1 a 40 caracteres; repetido por `casefold` com acentos contando; renomear para o mesmo nome aceito ([R10](research.md#r10-categorias-nome-limite-e-ordem)) | O CHAT 34.13 não diz o critério; maiúsculas são o caso comum; o chip comporta 40 | Trocar a chave do nome por migração |
| N10 | Ordem: categorias da mais antiga para a mais nova; favoritas e mensagens da categoria pela data da mensagem, da mais recente; `totalCount` e `maxCategories` nas respostas | As listas mostram a data da mensagem; "3 favoritas" e "4 de 20" sem regra no aparelho | Ordenar pela hora da marcação; tirar os campos |
| N11 | Códigos novos `PINNED_MESSAGES_LIMIT_REACHED`, `MESSAGE_CATEGORY_NAME_TAKEN`, `MESSAGE_CATEGORY_LIMIT_REACHED` (409) e `MESSAGE_CATEGORY_NOT_FOUND` (404); categoria de outra pessoa responde como inexistente | Regra de crescimento do ADR-019: o aplicativo age diferente em cada caso (CHAT 34.04, 34.13, limite de 20) | Trocar pelos genéricos, tratando pela mensagem |
| N12 | `MessageId`, `ConversationOrMessageNotFound` e `MESSAGE_NOT_FOUND` repetidos da SPEC-031 com o mesmo texto. `MESSAGE_NOT_FOUND` já está no catálogo do ADR-019 na `dev` (#208) | O contrato precisa valer nesta branch sem trazer a 031 | No merge, fica uma cópia |
| N13 | Sem auditoria e sem item de histórico para fixar ([R12](research.md#r12-auditoria-histórico-e-logs)) | A spec não pede; nada de cadastro ou acesso muda | Ação nova em `HistoryAction` |
| N14 | `ConversationSummary` não muda | Nenhum frame da 034 mostra marcação na lista de conversas; o mapa a listava como possível | Acrescentar campo opcional quando um frame pedir |
| N15 | Menu de ações como lista de seções em `components/MessageActions/`; quem fizer o segundo merge com a 031 junta as entradas ([R14](research.md#r14-aplicativo)) | As duas specs criam o mesmo menu em paralelo | Separar menus por spec |

**Decisões da Fase 2 (Tech Lead, aceitas de antemão no modo direto, 2026-12-14).** Cada uma com Motivo e Como desfazer:
- **Porta `MessageReader` (`repos.message_reader`)**, fora da lista da T008. Motivo: sem ela, a `readable_message` da T009 não chega aos casos de uso. Desfazer: passar o leitor por injeção direta em cada caso de uso.
- **Índice em `message_id` em `favorite_messages` e `message_category_marks`** (entra na próxima fase do backend, na migração `20261210_chat034` e no data-model). Motivo: sem ele, o `ON DELETE CASCADE` do expurgo varre as duas tabelas a cada mensagem apagada. Desfazer: tirar os dois índices.
- **Mock do app:** os testes chamam `resetSavedMessagesMock` junto com `resetChatMock`, para não mexer em mais uma linha do `chat-service.mock.js` (dividido com a 031). No canal só leitura, sem `chat.channels.manage`, fixar responde primeiro 403, como o `sendMessage`; o backend confere essa ordem na T023. Desfazer: chamar o reset novo de dentro do `resetChatMock`, ou inverter a ordem nos dois lados.
- **T015 (menu de ações) espera o Figma** (CHAT 34.01 e 34.02) e o formato das seções combinado com a 031 (N15).

**Decisões da Fase 3 (Tech Lead, aceitas de antemão no modo direto, 2026-12-14).** Cada uma com Motivo e Como desfazer:
- **T023 segue o ADR-063 do #210 sem a parte do dono do canal manual** (T024). Hoje, nos três tipos de canal, só `chat.channels.manage` fixa; o mock do app já aceita o dono, então app e servidor divergem nesse caso até a T024. Motivo: o #210 é da Tech Lead e está pronto para aprovação. Desfazer: reverter `can_pin_messages`/`pin_refusal` se o ADR-063 mudar.
- **Ordem das recusas ao fixar:** 400, 404, 403, 409 da regra, 404 `MESSAGE_NOT_FOUND`, 409 do limite sob a trava da conversa; o papel é relido sob a trava. Motivo: a R2 não fixava a ordem; segue o `sendMessage`. Desfazer: reordenar em `pinned_message_service.py` e no mock.
- **`api/realtime_runtime.py` e `api/schemas/conversations.py` também são arquivos divididos** (a 031 liga o `message.updated` no mesmo ponto). Mudança mínima em cada um.
- **App:** `usePinnedMessages` aceita `{ conversation }` da tela para não buscar de novo; recomendação para a T034: passar a conversa. As partes de tela de T031, T032, T034 e T035 esperam o Figma.

**Decisões da Fase 4 (Tech Lead, aceitas de antemão no modo direto, 2026-12-14).** Cada uma com Motivo e Como desfazer:
- **`viewerMarks` entra por `present_listed_message` (`schemas/saved_messages.py`) e uma linha em `api/routes/messages.py`**, não em `schemas/messages.py` como a T045 dizia, porque esse arquivo só tem funções de montagem. `message_service.py` chama `attach_viewer_marks` numa transação curta só de leitura, com import local (o do topo seria circular). Motivo: menor mudança em arquivo dividido. Atenção no merge com a SPEC-026, que reescreve `listConversationMessages`. Desfazer: mover a montagem para `schemas/messages.py`.
- **App: favoritar muda a marcação na hora** e volta atrás se o servidor recusar (a T050 dizia "na resposta"). Motivo: resposta imediata ao toque; o estado final é o mesmo. Desfazer: aplicar só depois da resposta em `useFavoriteMessage.js`.
- **Telas da história 2 (T049, T053, ligação no menu da T015) esperam o Figma.**

**Decisões da Fase 5 (Tech Lead, aceitas de antemão no modo direto, 2026-12-14).** Cada uma com Motivo e Como desfazer:
- **Ordem das recusas ao criar categoria:** com 20 categorias e nome repetido ao mesmo tempo, sai primeiro o 409 `MESSAGE_CATEGORY_LIMIT_REACHED`. Motivo: a 21ª é recusada de qualquer jeito. Desfazer: inverter em `saved_message_service.py`.
- **Ordem em `setMessageCategories`:** 404 da conversa, 404 da mensagem, 404 da categoria, como em favoritar. Desfazer: reordenar no serviço.
- **Criar, renomear, excluir e categorizar tomam a mesma trava da pessoa**, para a exclusão de uma categoria não correr junto com uma marcação; o índice único segue como última barreira. Desfazer: trava só na criação.
- **App: a categoria que some com 404 (excluída em outro aparelho) sai da lista local, e a lista é buscada de novo** quando categorizar recebe 404 de categoria; a lista só muda depois da resposta do servidor. Desfazer: tirar `dropIfGone` e a recarga em `useMessageCategories.js`.
- **Telas da história 3 (folha de nome, T063, T064) esperam o Figma; T065 e T066 esperam a UX/UI.**
- **Tarefas do app com só a lógica pronta, sem marcar no tasks.md** (faltam as partes de tela, que esperam o Figma): T047 (testes de comportamento prontos; faltam os textos dos frames), T048 (`useSavedMessages` pronto; falta `SavedMessageRow`), T050 (`useFavoriteMessage` pronto; falta ligar no menu da T015), T061 (testes de comportamento prontos) e T062 (`useMessageCategories` e a validação do nome prontos; falta a folha de nome).

**Decisões da revisão de código (Tech Lead, aceitas de antemão no modo direto, 2026-12-14).** Cada uma com Motivo e Como desfazer:
- **Conversa 1 pra 1 sem o colega vigente conta como colega inativo** em `conversation_queries.py` (`_views`): `readOnly` passa a `true` e `canPinMessages` a `false`, como as recusas de `sendMessage` e `pinMessage`. Mexe numa linha de código da SPEC-024 nesta branch; a branch da 024 continua com o defeito (avisar o dono da 024). Desfazer: reverter a linha em `_views`.
- **Nome de categoria:** só saem das pontas os brancos que não são caractere de controle; tabulação ou quebra de linha numa ponta é recusada com 400 (achado pelo CI). Desfazer: voltar ao `strip()` em `normalize_category_name` e ao `trim()` no app.
- **Decisão (Tech Lead, 2026-12-14): a nova fixação substitui a mais antiga que quem fixa não vê.** Com 3 fixadas vigentes, se quem fixa não vê ao menos uma (entrou depois dela, DEC-017 q3), a nova fixação tira a mais antiga, pela hora da fixação, entre as que ele não vê, sob a mesma trava da conversa e no mesmo commit; o aviso `pinnedMessages` sai uma vez. Se ele vê as 3, continua o 409 `PINNED_MESSAGES_LIMIT_REACHED`.
  - **Motivo:** sem isso a conversa ficava presa (quem entrou depois não vê, não tem os ids e recebia 409); o limite de 3 vale para todos e nada de antes da entrada é revelado.
  - **Como desfazer:** voltar ao 409 em `pin_message` (`pinned_message_service.py`), no mock e no contrato.
- **Decisão (Tech Lead, 2026-12-14): a correção da conversa 1 pra 1 sem colega fica nesta branch**, e o dono da 024 é avisado do defeito na branch dele.

**Respostas da UX/UI (tarefa do Suricato ef322258, concluída em 2026-12-15).** Registradas em 2026-12-15. Substituem as decisões provisórias de tela deste plano (D-034-2 sem frame, T065 e T066 "espera a UX/UI", os avisos genéricos e o carregamento sem frame), item a item:
- **034-6 (T053):** [CHAT 22.01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2890-4788): botão de ícone de 44 à direita do título "Chat", com o `ic/bookmark`, rótulo de acessibilidade "Mensagens salvas"; abre "Mensagens salvas" na aba Favoritas (DEC-102 q1).
- **034-11 (T065):** [CHAT 34.19](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=6003-2268): a folha de "Nova categoria" renomeia, com "Renomear categoria", o nome atual e "Salvar"; nome repetido com o erro do CHAT 34.13. O lápis do CHAT 34.11 abre a folha.
- **034-13 (T066):** [CHAT 34.20](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=6003-2354): com 20 categorias, "+ Nova categoria" e o botão da barra indisponíveis, com "Você chegou a 20 categorias. Exclua uma para criar outra."; a recusa do servidor mostra o mesmo texto como erro no campo. Vale também em "Categorizar".
- **034-2 e 034-7:** [CHAT 34.21](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=6003-2468): "Desafixar" ("Sai do topo para todos") e "Desfavoritar" com a estrela cheia ("Sai das suas favoritas").
- **034-12 e 034-18:** o `TextField` do Design System, com `maxLength` 40 e o contador "N/40" à direita da linha do erro, sem aviso de tamanho.
- **034-15:** [CHAT 34.22](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=6003-2592): o carregamento das categorias é o esqueleto do CHAT 34.09 com a aba Categorias ativa.
- **034-16:** frases de excluir com 1 mensagem ("A mensagem marcada só perde esta categoria. Ela continua na conversa.") e com nenhuma ("Nenhuma mensagem está nesta categoria.").
- **034-17:** a categoria criada dentro de "Categorizar" entra marcada.
- **034-1, 034-10 e 034-14:** avisos de falha "Não deu para fixar.", "Não deu para desafixar.", "Não deu para criar a categoria.", "Não deu para renomear a categoria.", "Não deu para excluir a categoria." e "Não deu para salvar as categorias da mensagem.", sempre seguidos de "Confira a internet e tente de novo."; "Carregar mais" e avisos no padrão do CHAT 22; o prazo das fixadas como no CHAT 34.06, com "Até hoje, HH:MM".
- **031-4 (vale aqui):** item indisponível sem conexão em cinza com "Indisponível sem internet", como o [CHAT 31.11](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2902-5656), no lugar da opacidade 0,45; o menu ganha as propriedades opcionais `labelColor` e `dimmed`, as mesmas da SPEC-031.
- **031-11 (vale aqui):** pela DEC-078 q7, o pop-up do [CHAT 34.04](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2905-5207) mostra o círculo de fundo atrás do ícone, pela propriedade opcional `iconBackgroundColor` do `AppModal`, igual à da SPEC-031; as outras telas não mudam.
- **034-3, 034-4, 034-5, 034-8 e 034-9:** confirmados como estão (nota só no grupo e no canal, faixa abre a lista, "7 dias" marcado, estrela desfavorita, total escondido sem conexão).
Motivo: são as respostas de quem decide tela, fluxo e layout (AGENTS.md, "Como agir", item 3). Como desfazer: voltar os textos e estados em `saved-sections.jsx`, `CategoryNameSheet`, `CategorizeSheet`, `CategoryRow`, `app/chat/saved/index.jsx` e `app/chat/index.jsx`, e as propriedades opcionais em `TextField`, `ScreenHeader`, `ActionBar`, `AppModal` e `MessageActions`.

## Pendências de tela e escopo

O que depende destes pontos está marcado no `tasks.md`; o resto segue.

**D-034-1 — O dono do canal manual também fixa?** Resolvida pelo Tech Lead no ADR-063, item 4 (PR #210): sim. O rascunho fica abaixo como registro.

- Contexto: a DEC-008 q2 diz que, em canais, fixa "quem tem a permissão de gerenciar o canal", e a T21 aplicou isso como `chat.channels.manage`. O dono do canal manual (`role = owner`) já gerencia os participantes dele (`canManageParticipants`, SPEC-022), mas pode não ter a permissão. O estado vazio do canal diz "Quem gerencia o canal pode fixar".
- Pergunta: o dono do canal manual, sem `chat.channels.manage`, fixa e desafixa mensagens no canal dele?
- Recomendação: sim. Motivo: ele já "gerencia o canal" para a SPEC-022, e o texto da tela fala em quem gerencia. A mudança é uma condição a mais em `can_pin_messages`.
- Tipo: regra de negócio da PO e **mão única** pelo teste do `AGENTS.md`, porque muda quem tem uma permissão (constituição, princípio IV): se a resposta for sim, quem decidiu escreve o ADR de 1 página, e o código (T024) só recebe merge depois dele. Até a resposta, vale a regra literal da T21; só a T024 muda.

**D-034-2 — Por onde se chega a "Mensagens salvas"?** (tela) Resolvida na **DEC-102 q1**, decidida pela Bee (UX/UI) em 2026-12-11, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): "o acesso a 'Mensagens salvas' fica num ícone no cabeçalho da lista de conversas do Chat". A T053 segue essa resposta. Não há frame do ícone: a conferência da T054 registra no PR, como pedido à UX/UI, o que o frame não desenhar.

**Pedidos à UX/UI já registrados na spec**: renomear uma categoria (cenário 3.3) e a recusa da 21ª categoria (cenário 3.6) não têm frame. As tarefas do aplicativo desses dois cenários esperam os frames; o servidor e o contrato já atendem. Respondidos em 2026-12-15 (CHAT 34.19 e 34.20; tarefa do Suricato ef322258), no bloco "Respostas da UX/UI" acima.

**D-034-3 — Quem saiu pode favoritar e categorizar?** Decisão (Tech Lead, 2026-12-14), aceitando a recomendação: favoritar, categorizar e fixar exigem participação vigente, como o ADR-019 manda; quem saiu recebe 404 `CONVERSATION_NOT_FOUND`. A favorita e a marcação feitas antes da saída continuam nas listas, que não refazem a conferência; `unfavoriteMessage` continua sem conferência.
- **Motivo:** o cenário 2.5 e o FR-005 só pedem que a favorita feita continue na lista.
- **Como desfazer:** rever o ADR-019 para incluir `favoriteMessage` e `setMessageCategories` entre as leituras de quem saiu, voltar o contrato, o N8 e a R8, e fazer a T052 pela leitura por períodos da SPEC-026.
- Ajustados: contrato (`favoriteMessage`, `setMessageCategories`, `listFavoriteMessages`), N8, R8 e T052.

**D-034-4 — Que código recebe quem fixa, favorita ou categoriza uma mensagem excluída?** Decisão (Tech Lead, 2026-12-14), aceitando a recomendação: 404 `MESSAGE_NOT_FOUND`, como o ADR-019 e a SPEC-031 (D-031-1).
- **Motivo:** uma só regra para a excluída nas specs do Chat; o aplicativo tira a mensagem da tela.
- **Como desfazer:** voltar a 409 `CONVERSATION_ACTION_NOT_ALLOWED` no contrato (`pinMessage`, `favoriteMessage`, `setMessageCategories`, `PinConflict`), no N7, na R8 e na T068.
- Ajustados: contrato, N7, R8 e T068. Sem a 409, `favoriteMessage` e `setMessageCategories` deixam de declarar a resposta `ConversationConflict`.

## Dependências e o que espera merge

| Dependência | O que espera | Situação |
| --- | --- | --- |
| SPEC-024 (PR #161) | Nada além da base: empilhada nesta branch (ADR-039, item 3, um nível). O PR da 034 fica em rascunho até o merge da 024. Antes do código, trazer de novo a `feat/SPEC-024-mensagens-em-tempo-real` e a `dev` | Sem merge |
| SPEC-026 (PR #163) | O salto até a mensagem no aplicativo (cenários 1.4 e 2.3, T6) e a leitura por quem saiu em favoritar e categorizar (FR-005, cenário 2.5, T7) **esperam o merge da 026 (#163)**. O contrato já está definido. Até lá, o servidor usa o período vigente | Sem merge |
| SPEC-031 (PR #168) | A remoção das marcações na exclusão, o filtro `deleted_at` e a recusa de mensagem excluída **esperam o merge da 031 (#168)**, na branch que entrar por último. `viewerMarks` convive com a forma de `Message` da 031 | Sem merge |
| PR #206 (ADR-059) | A conferência das entradas no expurgo **espera o merge do #206** e o da SPEC-026 (dona da rotina) | Sem merge |
| SPEC-023 (PR #160) | Só a ordem da migração (`chat003`) | Sem merge |
| ADR-063 (PR #210) | O código da autorização da fixação (T023 e T024). Pela regra de mão única do `AGENTS.md` ("Como agir", item 2), o PR desta spec só recebe merge depois do merge do #210, que também põe os quatro códigos novos no catálogo do ADR-019 | Sem merge |
| ADR-019 revisto (PR #208) | Nada: `MESSAGE_NOT_FOUND` já está no catálogo. A revisão abriu as divergências D-034-3 e D-034-4 | Com merge na `dev` |
| DEC-102 (D-034-2) | Nada: a T053 segue a resposta | Decidida em 2026-12-11 |
| Frames de renomear e da 21ª categoria | T065 e T066 | Pedido à UX/UI |

## O que a SPEC-033 pode consumir

A busca (FR-007, etapa 10) usa o filtro de categoria desta spec, na forma estável de [pesquisa, R11](research.md#r11-o-que-a-spec-033-consome): `MessageCategory.id`, a tabela `message_category_marks (category_id, message_id, owner_user_id, conversation_id)` com índice `(owner_user_id, category_id, message_id)`, `GET /chat/categories` para o aparelho montar o filtro, o código `MESSAGE_CATEGORY_NOT_FOUND` para categoria alheia e o leitor de marcações para `viewerMarks` nos resultados. A 033 acrescenta o parâmetro de categoria na operação dela; esta spec não cria nada da busca.

## Riscos com as outras specs do Chat

| Spec | Risco | Como se evita |
| --- | --- | --- |
| 023 | `chat003` e `chat034` sobre a `chat002` | T3: quem fizer o segundo merge refaz o `down_revision` |
| 024 | Testes de contrato da 024 com `Message` sem `viewerMarks` | Campo opcional; os testes da 024 continuam valendo |
| 025 | Recibo com evento próprio, só ao autor | Sem campo comum |
| 025 e ADR-019 | A branch da 025 também cria `MessageId`, `ConversationOrMessageNotFound` e `MESSAGE_NOT_FOUND`, com texto um pouco diferente; os quatro códigos novos desta spec entram no catálogo da classe Chat do ADR-019 | No merge, fica a cópia da 031, dona de `Message`, igual à desta branch. `MESSAGE_NOT_FOUND` já está no ADR-019 (#208, com merge); os quatro códigos desta spec entram pelo #210 |
| 026 | `listConversationMessages` reescrita pela 026 (modos e períodos); `viewerMarks` precisa entrar em todos os modos; a regra de leitura é dela | `viewerMarks` montado depois da consulta, sobre a página, sem depender do modo; `readable_message` trocado pela regra da 026 no merge |
| 028 | Nenhum campo comum | — |
| 029, 030, 032 | `Message` com anexos, citação e prévia dentro de `PinnedMessage` e `SavedMessage` | Os dois esquemas usam `Message` inteira; cada spec acrescenta os campos dela em um lugar só |
| 031 | Versões dos dois contratos; `MessageId` e `ConversationOrMessageNotFound` repetidos; `ConversationViewer` e `Message` com campos das duas; `MessageActions` criado pelas duas; a exclusão precisa apagar as marcações | Quem entrar depois sobe as versões, deixa uma cópia dos repetidos e junta as entradas do menu; a tarefa da exclusão fica na branch que entrar por último. Código em arquivos novos, com mudança mínima nos divididos ([Arquivos divididos com a SPEC-031](#arquivos-divididos-com-a-spec-031)) |
| 033 | Consome o filtro de categoria | Forma estável acima |
| Todas | Arquivos únicos de OpenAPI e AsyncAPI | `git merge` da base |

### Arquivos divididos com a SPEC-031

A SPEC-031 (PR #168) muda boa parte dos mesmos arquivos. Para o segundo merge ser só de juntar linhas, esta spec põe o código dela em arquivos novos e, nos arquivos divididos, faz só a menor mudança que liga o arquivo novo.

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** código desta spec em arquivos novos; nos arquivos que a SPEC-031 também muda, só o acréscimo que liga o arquivo novo, ao fim do bloco correspondente, sem mexer em linha existente. Cada linha da tabela abaixo é a forma aplicada.
Motivo: as duas specs estão sem merge e mexem nos mesmos pontos (`present_message`, distribuição, cliente REST e em tempo real, menu de ações); com o código à parte, o conflito no segundo merge fica em poucas linhas e é resolvido sem reescrever lógica.
Como desfazer: mover o conteúdo dos arquivos novos para os arquivos de origem num PR de reorganização, sem regra nova (princípio IX).

| Arquivo dividido | O que a 031 muda | O que esta spec faz nele |
| --- | --- | --- |
| `application/message_service.py` | `kind` no envio (T009 dela) | Uma chamada, depois da consulta da página de `listConversationMessages`, a `attach_viewer_marks(page, user_id, marks_reader)`, função nova em `application/viewer_marks.py` (T045). Não altera `present_message`, que a 031 troca por lista fechada de campos: `viewerMarks` entra no dicionário já montado |
| `api/schemas/messages.py` | `EditMessageInput` e o `Message` da 031 | Só o campo opcional `viewerMarks` em `Message`; `MessageViewerMarks` fica em `api/schemas/saved_messages.py` (T011, T045) |
| `application/message_fanout.py` | Tratador do aviso `messageUpdated` | Uma entrada no despacho do tipo `pinnedMessages`, que chama `application/pinned_fanout.py`, novo, com a escolha dos destinatários e a montagem do evento (T028) |
| `infrastructure/realtime/postgres_notifier.py` e `application/ports/realtime.py` | `notify_message_updated` | Só o método `notify_pinned_messages`, acrescentado depois dos existentes (T008, T026) |
| `infrastructure/postgres_message_repository.py` | Leitura com trava e colunas de exclusão | Nada: `readable_message` fica em `infrastructure/postgres_message_reader.py`, novo, que a SPEC-026 troca no merge dela (T009, T052) |
| `application/errors.py` e `api/errors.py` | `MessageNotFoundError` e `MessageWindowExpiredError` | `MessageNotFoundError` com o mesmo nome e o texto do ADR-019, para o merge deixar uma cópia; os erros desta spec num bloco próprio ao fim (T010) |
| `domain/conversation.py` e `application/conversation_queries.py` | `can_moderate_messages` no viewer | `can_pin_messages` e `pin_refusal` em `domain/saved_messages.py`; em `conversation.py`, só o campo no `ConversationViewer` e a chamada em `build_viewer`; em `conversation_queries.py`, só a chamada que preenche `pinnedMessages` (T023, T029) |
| `infrastructure/database/models.py` | Colunas de `messages` | Os quatro modelos ao fim do arquivo, sem tocar em `Message` (T005) |
| `apps/mobile/src/services/chat/chat-service.*` | `editMessage` e `deleteMessage` | As 11 operações numa fachada nova, `saved-messages-service.js`, com `.api.js` e `.mock.js` e o mesmo `selectServiceImplementation`; no `chat-service.mock.js`, só o preenchimento de `canPinMessages` e `pinnedMessages` na conversa, por função do mock novo (T013) |
| `apps/mobile/src/services/chat/realtime/realtime-client.*` | `message.updated` | Uma entrada no despacho para `conversation.pinnedMessagesUpdated`, que entrega a lista a quem assinou; o tratamento fica em `usePinnedMessages.js` (T014, T033) |
| `apps/mobile/src/features/chat/useConversationMessages.js` | Troca da mensagem pelo `id` no `message.updated` | T050: atualiza `viewerMarks` por uma função pura nova em `saved-messages-model.js`, aplicada pela troca por `id` da 031 se ela já tiver entrado, ou por um `patchMessage(id, patch)` mínimo, que a 031 reaproveita. T036 espera a 026 e só passa o `aroundSeq` |
| `components/MessageActions/`, `components/MessageBubble/` e `app/chat/[id]/index.jsx` | O mesmo menu, "Editar", "Excluir", "Remover" e os avisos no balão | N15: o menu recebe a lista de seções; as seções desta spec ficam em `components/MessageActions/saved-sections.jsx`, novo. No balão e na tela da conversa, só a ligação do toque longo e da faixa (T015, T034) |
| `main.py` e `tests/contract/test_contract_coverage.py` | Rotas novas | Uma linha para registrar o roteador; as 11 operações num bloco próprio do `EXPECTED` (T011, T012) |

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/034-mensagens-categorizadas/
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
├── alembic/versions/20261210_chat034_fixadas_favoritas_categorias.py   # novo: as quatro tabelas
├── src/chat_api/
│   ├── domain/
│   │   ├── conversation.py                 # + campo can_pin_messages no viewer (só a ligação)
│   │   ├── saved_messages.py               # novo: can_pin_messages, pin_refusal, PinDuration, prazo, limites, nome e chave da categoria
│   │   └── permissions.py                  # descrição de chat.channels.manage
│   ├── application/
│   │   ├── pinned_message_service.py       # novo: pinMessage, unpinMessage, fixadas por pessoa
│   │   ├── saved_message_service.py        # novo: favoritas, categorias, marcações e listas
│   │   ├── viewer_marks.py                 # novo: attach_viewer_marks sobre a página
│   │   ├── message_service.py              # + uma chamada a attach_viewer_marks
│   │   ├── conversation_queries.py         # + pinnedMessages e canPinMessages no detalhe
│   │   ├── pinned_fanout.py                # novo: destinatários e evento das fixadas, filtro de entrada
│   │   ├── message_fanout.py               # + uma entrada no despacho do aviso pinnedMessages
│   │   └── ports/                          # + PinnedMessageRepository, SavedMessageRepository,
│   │                                       #   MarksReader; RealtimeNotifier.notify_pinned_messages
│   ├── api/
│   │   ├── routes/saved_messages.py        # novo: as 11 rotas
│   │   └── schemas/saved_messages.py       # novo: entradas e respostas
│   └── infrastructure/
│       ├── postgres_pinned_message_repository.py   # novo
│       ├── postgres_saved_message_repository.py    # novo
│       ├── postgres_message_reader.py      # novo: readable_message
│       ├── database/models.py              # + quatro modelos
│       └── realtime/postgres_notifier.py   # + pinnedMessages
└── tests/
    ├── unit/                               # regras de fixar, prazo, nome, limites, viewerMarks
    ├── contract/                           # 11 operações, evento, isolamento (SC-002)
    └── integration/                        # concorrência, vencimento, CASCADE, aviso, distribuição

apps/mobile/src/
├── services/chat/
│   ├── saved-messages-service*.js          # novo: 11 operações (fachada, API e mock)
│   ├── chat-service.mock.js                # + canPinMessages e pinnedMessages na conversa do mock
│   └── realtime/realtime-client*.js        # + conversation.pinnedMessagesUpdated
├── features/chat/
│   ├── saved-messages-model.js             # novo: texto do vazio por tipo, rótulo de prazo, marcações
│   ├── usePinnedMessages.js                # novo: fixadas da conversa, evento, vencimento local
│   ├── useSavedMessages.js                 # novo: favoritas e mensagens da categoria, por cursor
│   ├── useMessageCategories.js             # novo: lista, criar, renomear, excluir
│   └── components/
│       ├── MessageActions/                 # novo (ver N15): menu do toque longo (CHAT 34.01, 34.02); seções desta spec em saved-sections.jsx
│       ├── PinnedBanner/                   # novo: faixa no topo (CHAT 34.05)
│       ├── PinDurationSheet/               # novo (CHAT 34.03) e aviso de limite (CHAT 34.04)
│       ├── CategorizeSheet/                # novo (CHAT 34.15)
│       ├── CategoryNameSheet/              # novo: nova categoria e renomear (CHAT 34.13)
│       └── SavedMessageRow/                # novo: item das listas (CHAT 34.08, 34.16)
└── app/chat/
    ├── [id]/pinned.jsx                     # novo: lista de fixadas (CHAT 34.06, 34.07)
    ├── saved/index.jsx                     # novo: Mensagens salvas, abas (CHAT 34.08 a 34.12, 34.18)
    └── saved/categories/[categoryId].jsx   # novo: lista da categoria (CHAT 34.16, 34.17)
```

**Decisão de estrutura**: as fixadas e as marcações pessoais ficam em dois casos de uso separados, porque só as fixadas têm autorização da conversa, limite sob trava e evento. As regras puras (quem fixa, prazo, nome, limites) ficam no domínio, sem banco nem HTTP. `viewerMarks` é montado por um leitor só (`MarksReader`), usado pela página de mensagens, pelas listas salvas e, depois, pela busca da SPEC-033.

### Ordem de implementação sugerida

1. Trazer de novo a base (024 e `dev`) e conferir os testes do `chat-api` e do aplicativo.
2. Fundação: migração, domínio, modelos, portas, o teste de cobertura do contrato com as rotas novas e o mock de cliente das 11 operações, para o aplicativo andar em paralelo.
3. História 1 (P1): fixar, desafixar, `pinnedMessages`, `canPinMessages`, evento e telas.
4. História 2 (P2): favoritas, `viewerMarks` e "Mensagens salvas".
5. História 3 (P3): categorias, marcações e listas.
6. Depois dos merges: salto por `aroundSeq` e leitura por período (026), exclusão (031), expurgo (#206 e 026).
7. Medição do SC-003 no ambiente local, com o resultado no PR.

## Conferência com o Figma

Frames da página SPEC 034 abertos pelo MCP do Figma em 2026-12-10:

- CHAT 34.01 e 34.02: ações "Fixar no topo — Todos os participantes veem", "Favoritar — Só você vê", "Categorizar — Organize nas suas categorias"; sem permissão, a nota "Só o dono do grupo fixa mensagens. Nos canais, quem gerencia o canal." (`canPinMessages`).
- CHAT 34.03 e 34.04: "Fixar por quanto tempo?" com 24 horas, 7 dias e "Sempre — Até alguém desafixar" (`PinDuration`); "Já há 3 mensagens fixadas" com "Ver mensagens fixadas" (`PINNED_MESSAGES_LIMIT_REACHED`).
- CHAT 34.05 a 34.07: faixa "Fixada · 1 de 3"; lista com autor, prazo ("Até 07/12", "Sempre", "Até amanhã, 09:20" — `expiresAt`), texto, "Desafixar" e "Toque em uma mensagem para ir até ela na conversa."
- CHAT 34.08 a 34.10: "Mensagens salvas — Só você vê suas favoritas e categorias.", abas, "3 favoritas · de todas as conversas" (`totalCount`), itens com autor, conversa, data da mensagem, estrela e chips de categoria (`viewerMarks.categories`).
- CHAT 34.11 a 34.17: "4 de 20 categorias" (`maxCategories`), "8 mensagens" (`messagesCount`), lápis e lixeira, "Já existe uma categoria com esse nome", "As 3 mensagens marcadas só perdem esta categoria", lista de seleção com "Salvar" (`setMessageCategories`).
- CHAT 34.18: "Sem internet. Você vê o que já foi carregado. Marcar e desmarcar voltam quando a internet voltar."
- Nenhum frame mostra a entrada para "Mensagens salvas" (D-034-2), renomear e a 21ª categoria (pedidos da spec), nem marcação na lista de conversas (N14).

## Ajustes sugeridos ao `spec.md`

Para a PO, sem mudar o plano:

1. "Dependências entre specs": acrescentar a SPEC-031 (a mensagem apagada sai das listas, casos de borda e FR-006) e trocar "confirmar na trilha" da SPEC-026 por "confirmado": o salto usa o `aroundSeq` dela (cenários 1.4 e 2.3), e a leitura por período sustenta o cenário 2.5.
2. Cenário 1.1 e FR-002: registrar que o participante só vê as fixadas a partir da entrada dele (DEC-017 q3), mesmo que a fixada seja de antes.
3. FR-001: no canal, fixa "quem gerencia o canal": o dono do canal manual e quem tem a permissão de gerenciar canais, que vale também no canal geral e no da propriedade (ADR-063, item 4).
4. Tabela de telas: a entrada para "Mensagens salvas" não tem frame; a DEC-102 q1 (2026-12-11) a pôs num ícone no cabeçalho da lista de conversas.
5. O link da SPEC-033 nas Referências só resolve depois do merge dela.
6. História 3, "Teste independente": o "filtro na busca" só é testável na SPEC-033 (FR-007); sugerir "conferir a lista da categoria; o filtro na busca é conferido na SPEC-033".

## Análise de consistência (2026-12-10)

Resultado do `/speckit-analyze` sobre `spec.md`, `plan.md` e `tasks.md`, com as brechas do plano e das tarefas já resolvidas nesta branch:

- **Resolvido no `tasks.md`:** faltava a tarefa que, depois do merge da SPEC-026, garante `pinnedMessages` ausente e `canPinMessages` falso para quem não participa mais (N3) — criada a T072. A T024 passou a esperar o ADR da D-034-1 (ADR-063, PR #210). A T027 passou a citar a resolução do autor pelo cache de perfis.
- **Resolvido no plano:** a D-034-1 passou a mão única (toca permissões, princípio IV) e foi decidida no ADR-063.
- **Resolvido pelo Tech Lead (2026-12-10), no ADR-063 (PR #210):** a T21 usa `chat.channels.manage` para fixar em qualquer canal, inclusive no geral e no da propriedade, o que amplia o que a permissão permite. O mapa classificou a T21 como mão dupla. Pelo princípio IV e pelo teste de mão única do `AGENTS.md`, mudança em permissões é mão única e pede ADR. Recomendação: registrar a ampliação num ADR de 1 página (ou como revisão do ADR-042, que trata das conversas do Chat) antes do merge do código da história 1; a DEC-008 q2 já é a decisão de produto, e o ADR só registra a forma. O Tech Lead aceitou a recomendação: o ADR-063 registra a ampliação, e o código da história 1 que autoriza a fixação espera o merge do #210.
- **Cenários que só têm teste depois de um merge:** 1.4 (T036) e 2.3 (T051) dependem do `aroundSeq` da SPEC-026. Os testes estão nas tarefas e entram com elas.
- **FR-007:** sem tarefa nesta spec, por desenho: o filtro é da SPEC-033, que consome a forma de [O que a SPEC-033 pode consumir](#o-que-a-spec-033-pode-consumir).
- **Brechas do `spec.md`** (para a PO, sem mudança aqui): estão em [Ajustes sugeridos ao `spec.md`](#ajustes-sugeridos-ao-specmd), com o item 6 acrescentado pela análise.

## Análise de consistência (2026-12-14)

Nova rodada do `/speckit-analyze`, depois do merge na `dev` dos PRs #204, #205, #207, #208 e #209 e da resposta da DEC-102. Só o #208 (revisão do ADR-019) toca esta spec; os outros trazem ADRs de outros módulos (ADR-055 a ADR-058, ADR-061) e o ADR-062, que não muda a fixação nem as marcações.

- **Esperas retiradas:** a DEC-102 (T053) e a de `MESSAGE_NOT_FOUND` no ADR-019 (#208). Continuam: o #210 (T023 e T024, e o merge do PR), a SPEC-026 (T036, T051, T052, T071 e T072), a SPEC-031 (T068 a T070), o #206 (T071), o #161 (base empilhada), o #160 (ordem da migração) e a UX/UI (T065 e T066). Não havia `[NEEDS CLARIFICATION]` no plano nem nas tarefas.
- **Resolvido no plano:** a [divisão de arquivos com a SPEC-031](#arquivos-divididos-com-a-spec-031), decisão de mão dupla do Tech Lead; o portão de merge do #210 na tabela de dependências.
- **Resolvido no `tasks.md`:** caminhos das tarefas T005, T008 a T016, T023, T024, T028, T029, T034, T040, T045, T050, T052, T064 e T070 alinhados à divisão de arquivos; a T042 deixou de pedir "abre a conversa daquele período", que depende da leitura de quem saiu da SPEC-026 e já está na T051 e na T072; a T053 segue a DEC-102 q1.
- **Decididas pela Tech Lead em 2026-12-14:** D-034-3 (quem saiu não favorita nem categoriza) e D-034-4 (404 `MESSAGE_NOT_FOUND` à mensagem excluída), em [Pendências](#pendências-de-tela-e-escopo).
- **Cobertura:** os 20 cenários de aceite, os casos de borda e o SC-001 a SC-003 têm tarefa; FR-007 continua, por desenho, na SPEC-033. Sem violação de MUST da constituição.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| O plano segue para as tarefas com o ADR-063 sem merge e com as divergências D-034-3 e D-034-4 com o ADR-019 em aberto até 2026-12-14, quando a Tech Lead as decidiu (constituição, "Fluxo de desenvolvimento", "Decisão que falta") | Nenhum muda o modelo de dados. O ADR-063 já decide a condição de `can_pin_messages`, e o merge do PR espera o do #210. D-034-3 e D-034-4 mudam só o texto de duas recusas no contrato e as tarefas T052 e T068, que já esperam outras specs. A DEC-102 foi decidida em 2026-12-11. Modo direto do Tech Lead, 2026-12-10, revisto em 2026-12-14 | Esperar as respostas atrasaria as tarefas que não dependem delas |

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-15): cores do círculo sem token próprio.** O círculo do CHAT 34.04 usa `yellow[50]` (#FFF7E6; o frame usa #FFF3D6) e o da exclusão de categoria (CHAT 34.14) usa `red[50]`, como a SPEC-031, para não criar cor nova no tema. Como desfazer: trocar o `iconBackgroundColor` passado ao `AppModal`.
- **No merge com a SPEC-031 (T070):** o ícone do item indisponível aqui usa `grey[400]`, como o frame 31.11; a 031 usa `grey[500]`. Ficar com o do frame.
- **Decisão (Tech Lead, Bianca, 2026-12-15): marcas no balão.** Sem frame. Como o alfinete da fixada (CHAT 34.05), o balão mostra antes da hora a estrela cheia na mensagem favorita e o marcador (`bookmark`, o ícone de "Mensagens salvas" do CHAT 22.01) na categorizada, nessa ordem: alfinete, estrela, marcador. Favorita e categoria são de quem vê (`viewerMarks`), então só essa pessoa vê as duas marcas. Motivo: a pessoa sabe, na conversa, o que já salvou. Pedido à UX/UI: desenhar as marcas no balão para confirmar. Como desfazer: tirar os dois ícones em `MessageBubble`.
- **Marcas no balão confirmadas pela UX/UI (CHAT 34.23, tarefa do Suricato b3be19e5, concluída em 2026-12-15).** Ordem e cor confirmadas; as três marcas com 14 pontos e preenchidas (`pin-fill`, `star-fill` e `bookmark-fill`, novos no `Icon`, tirados do Figma). O alfinete da faixa de fixadas e o marcador da entrada de "Mensagens salvas" continuam com contorno.
