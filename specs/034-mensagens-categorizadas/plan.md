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

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. Sem violação de princípio. Pontos de regra e de tela em aberto, sem efeito no contrato, em [Pendências](#pendências-de-tela-e-escopo).*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` na branch; plano e contratos antes do código. Um ponto de regra (dono do canal manual) e dois de tela em aberto, marcados, sem efeito no contrato |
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
- **ADRs seguidos**: ADR-001, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-019, ADR-021, ADR-029, ADR-030, ADR-042 (item 6), ADR-050 e, nas branches, ADR-043 (#161) e ADR-059 (#206).
- **ADR novo:** [ADR-063 — Moderação e fixação de mensagens no Chat](../../docs/02-arquitetura/adrs/ADR-063-moderacao-e-fixacao-de-mensagens-no-chat.md) (PR #210, sem merge). Quem fixa em cada tipo de conversa, com o dono do canal manual incluído e `chat.channels.manage` valendo também nos canais automáticos, e as recusas. A retenção das marcações segue o ADR-059.
- **Decisões do Suricato**: DEC-008 q2, DEC-017 q3 e q4, DEC-018 q3 e as decisões da PO de 2026-11-26 citadas na spec.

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
| N7 | Fixar exige participação vigente e conversa não só leitura; recusa 403 (canal sem a permissão) ou 409 (grupo sem ser dono, só leitura, mensagem excluída) | Mesma forma de `send_refusal` (SPEC-024) e do ADR-019 | Permitir fixar em conversa só leitura |
| N8 | Favoritar e categorizar pela leitura da SPEC-026; `unfavoriteMessage` sem conferência, sempre 204 ([R8](research.md#r8-quem-pode-favoritar-e-categorizar)) | Cenário 2.5 e FR-005; desmarcar só toca dado da pessoa | Exigir participação vigente |
| N9 | Nome da categoria de 1 a 40 caracteres; repetido por `casefold` com acentos contando; renomear para o mesmo nome aceito ([R10](research.md#r10-categorias-nome-limite-e-ordem)) | O CHAT 34.13 não diz o critério; maiúsculas são o caso comum; o chip comporta 40 | Trocar a chave do nome por migração |
| N10 | Ordem: categorias da mais antiga para a mais nova; favoritas e mensagens da categoria pela data da mensagem, da mais recente; `totalCount` e `maxCategories` nas respostas | As listas mostram a data da mensagem; "3 favoritas" e "4 de 20" sem regra no aparelho | Ordenar pela hora da marcação; tirar os campos |
| N11 | Códigos novos `PINNED_MESSAGES_LIMIT_REACHED`, `MESSAGE_CATEGORY_NAME_TAKEN`, `MESSAGE_CATEGORY_LIMIT_REACHED` (409) e `MESSAGE_CATEGORY_NOT_FOUND` (404); categoria de outra pessoa responde como inexistente | Regra de crescimento do ADR-019: o aplicativo age diferente em cada caso (CHAT 34.04, 34.13, limite de 20) | Trocar pelos genéricos, tratando pela mensagem |
| N12 | `MessageId`, `ConversationOrMessageNotFound` e `MESSAGE_NOT_FOUND` repetidos da SPEC-031 com o mesmo texto | O contrato precisa valer nesta branch sem trazer a 031 | No merge, fica uma cópia |
| N13 | Sem auditoria e sem item de histórico para fixar ([R12](research.md#r12-auditoria-histórico-e-logs)) | A spec não pede; nada de cadastro ou acesso muda | Ação nova em `HistoryAction` |
| N14 | `ConversationSummary` não muda | Nenhum frame da 034 mostra marcação na lista de conversas; o mapa a listava como possível | Acrescentar campo opcional quando um frame pedir |
| N15 | Menu de ações como lista de seções em `components/MessageActions/`; quem fizer o segundo merge com a 031 junta as entradas ([R14](research.md#r14-aplicativo)) | As duas specs criam o mesmo menu em paralelo | Separar menus por spec |

## Pendências de tela e escopo

O que depende destes pontos está marcado no `tasks.md`; o resto segue.

**D-034-1 — O dono do canal manual também fixa?** Resolvida pelo Tech Lead no ADR-063, item 4 (PR #210): sim. O rascunho fica abaixo como registro.

- Contexto: a DEC-008 q2 diz que, em canais, fixa "quem tem a permissão de gerenciar o canal", e a T21 aplicou isso como `chat.channels.manage`. O dono do canal manual (`role = owner`) já gerencia os participantes dele (`canManageParticipants`, SPEC-022), mas pode não ter a permissão. O estado vazio do canal diz "Quem gerencia o canal pode fixar".
- Pergunta: o dono do canal manual, sem `chat.channels.manage`, fixa e desafixa mensagens no canal dele?
- Recomendação: sim. Motivo: ele já "gerencia o canal" para a SPEC-022, e o texto da tela fala em quem gerencia. A mudança é uma condição a mais em `can_pin_messages`.
- Tipo: regra de negócio da PO e **mão única** pelo teste do `AGENTS.md`, porque muda quem tem uma permissão (constituição, princípio IV): se a resposta for sim, quem decidiu escreve o ADR de 1 página, e o código (T024) só recebe merge depois dele. Até a resposta, vale a regra literal da T21; só a T024 muda.

**D-034-2 — Por onde se chega a "Mensagens salvas"?** (tela) Criada no Suricato como **DEC-102**, pendente, para a Bianca, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes).

- Contexto: os frames CHAT 34.08 a 34.18 desenham "Mensagens salvas", mas nenhum mostra a entrada para ela.
- Pergunta: onde fica o acesso a "Mensagens salvas"?
- Recomendação: um ícone no cabeçalho da lista de conversas do Chat. Motivo: as favoritas e as categorias são de todas as conversas, e a lista é a tela de partida.
- Tipo: tela. A tarefa da entrada espera o frame; as telas em si seguem.

**Pedidos à UX/UI já registrados na spec**: renomear uma categoria (cenário 3.3) e a recusa da 21ª categoria (cenário 3.6) não têm frame. As tarefas do aplicativo desses dois cenários esperam os frames; o servidor e o contrato já atendem.

## Dependências e o que espera merge

| Dependência | O que espera | Situação |
| --- | --- | --- |
| SPEC-024 (PR #161) | Nada além da base: empilhada nesta branch (ADR-039, item 3, um nível). O PR da 034 fica em rascunho até o merge da 024. Antes do código, trazer de novo a `feat/SPEC-024-mensagens-em-tempo-real` e a `dev` | Sem merge |
| SPEC-026 (PR #163) | O salto até a mensagem no aplicativo (cenários 1.4 e 2.3, T6) e a leitura por quem saiu em favoritar e categorizar (FR-005, cenário 2.5, T7) **esperam o merge da 026 (#163)**. O contrato já está definido. Até lá, o servidor usa o período vigente | Sem merge |
| SPEC-031 (PR #168) | A remoção das marcações na exclusão, o filtro `deleted_at` e a recusa de mensagem excluída **esperam o merge da 031 (#168)**, na branch que entrar por último. `viewerMarks` convive com a forma de `Message` da 031 | Sem merge |
| PR #206 (ADR-059) | A conferência das entradas no expurgo **espera o merge do #206** e o da SPEC-026 (dona da rotina) | Sem merge |
| SPEC-023 (PR #160) | Só a ordem da migração (`chat003`) | Sem merge |
| ADR-063 (D-034-1), DEC-102 (D-034-2) e os frames da spec | Ver [Pendências](#pendências-de-tela-e-escopo) | ADR-063 no PR #210; DEC-102 pendente |

## O que a SPEC-033 pode consumir

A busca (FR-007, etapa 10) usa o filtro de categoria desta spec, na forma estável de [pesquisa, R11](research.md#r11-o-que-a-spec-033-consome): `MessageCategory.id`, a tabela `message_category_marks (category_id, message_id, owner_user_id, conversation_id)` com índice `(owner_user_id, category_id, message_id)`, `GET /chat/categories` para o aparelho montar o filtro, o código `MESSAGE_CATEGORY_NOT_FOUND` para categoria alheia e o leitor de marcações para `viewerMarks` nos resultados. A 033 acrescenta o parâmetro de categoria na operação dela; esta spec não cria nada da busca.

## Riscos com as outras specs do Chat

| Spec | Risco | Como se evita |
| --- | --- | --- |
| 023 | `chat003` e `chat034` sobre a `chat002` | T3: quem fizer o segundo merge refaz o `down_revision` |
| 024 | Testes de contrato da 024 com `Message` sem `viewerMarks` | Campo opcional; os testes da 024 continuam valendo |
| 025 | Recibo com evento próprio, só ao autor | Sem campo comum |
| 025 e ADR-019 | A branch da 025 também cria `MessageId`, `ConversationOrMessageNotFound` e `MESSAGE_NOT_FOUND`, com texto um pouco diferente; os quatro códigos novos desta spec entram no catálogo da classe Chat do ADR-019 | No merge, fica a cópia da 031, dona de `Message`, igual à desta branch. `MESSAGE_NOT_FOUND` entra no ADR-019 pelo #208; os quatro códigos desta spec, pelo #210 |
| 026 | `listConversationMessages` reescrita pela 026 (modos e períodos); `viewerMarks` precisa entrar em todos os modos; a regra de leitura é dela | `viewerMarks` montado depois da consulta, sobre a página, sem depender do modo; `readable_message` trocado pela regra da 026 no merge |
| 028 | Nenhum campo comum | — |
| 029, 030, 032 | `Message` com anexos, citação e prévia dentro de `PinnedMessage` e `SavedMessage` | Os dois esquemas usam `Message` inteira; cada spec acrescenta os campos dela em um lugar só |
| 031 | Versões dos dois contratos; `MessageId` e `ConversationOrMessageNotFound` repetidos; `ConversationViewer` e `Message` com campos das duas; `MessageActions` criado pelas duas; a exclusão precisa apagar as marcações | Quem entrar depois sobe as versões, deixa uma cópia dos repetidos e junta as entradas do menu; a tarefa da exclusão fica na branch que entrar por último |
| 033 | Consome o filtro de categoria | Forma estável acima |
| Todas | Arquivos únicos de OpenAPI e AsyncAPI | `git merge` da base |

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
│   │   ├── conversation.py                 # + can_pin_messages, pin_refusal, canPinMessages no viewer
│   │   ├── saved_messages.py               # novo: PinDuration, prazo, limites, nome e chave da categoria
│   │   └── permissions.py                  # descrição de chat.channels.manage
│   ├── application/
│   │   ├── pinned_message_service.py       # novo: pinMessage, unpinMessage, fixadas por pessoa
│   │   ├── saved_message_service.py        # novo: favoritas, categorias, marcações e listas
│   │   ├── message_service.py              # + viewerMarks na página
│   │   ├── conversation_queries.py         # + pinnedMessages e canPinMessages no detalhe
│   │   ├── message_fanout.py               # + aviso pinnedMessages, filtro de entrada
│   │   └── ports/                          # + PinnedMessageRepository, SavedMessageRepository,
│   │                                       #   MarksReader; RealtimeNotifier.notify_pinned_messages
│   ├── api/
│   │   ├── routes/saved_messages.py        # novo: as 11 rotas
│   │   └── schemas/saved_messages.py       # novo: entradas e respostas
│   └── infrastructure/
│       ├── postgres_pinned_message_repository.py   # novo
│       ├── postgres_saved_message_repository.py    # novo
│       ├── database/models.py              # + quatro modelos
│       └── realtime/postgres_notifier.py   # + pinnedMessages
└── tests/
    ├── unit/                               # regras de fixar, prazo, nome, limites, viewerMarks
    ├── contract/                           # 11 operações, evento, isolamento (SC-002)
    └── integration/                        # concorrência, vencimento, CASCADE, aviso, distribuição

apps/mobile/src/
├── services/chat/
│   ├── chat-service*.js                    # + 11 operações (API e mock)
│   └── realtime/realtime-client*.js        # + conversation.pinnedMessagesUpdated
├── features/chat/
│   ├── saved-messages-model.js             # novo: texto do vazio por tipo, rótulo de prazo, marcações
│   ├── usePinnedMessages.js                # novo: fixadas da conversa, evento, vencimento local
│   ├── useSavedMessages.js                 # novo: favoritas e mensagens da categoria, por cursor
│   ├── useMessageCategories.js             # novo: lista, criar, renomear, excluir
│   └── components/
│       ├── MessageActions/                 # novo (ver N15): menu do toque longo (CHAT 34.01, 34.02)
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
4. Tabela de telas: a entrada para "Mensagens salvas" não tem frame (DEC-102).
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

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| O plano segue para as tarefas com a DEC-102 pendente (tela) e o ADR-063 sem merge (constituição, "Fluxo de desenvolvimento", "Decisão que falta") | Nenhum muda o contrato nem o modelo de dados. O ADR-063 já decide a condição de `can_pin_messages`, e o código espera o merge; a DEC-102 muda só a entrada da tela. As tarefas que dependem deles estão marcadas. Modo direto do Tech Lead, 2026-12-10 | Esperar as respostas atrasaria as tarefas que não dependem delas |
