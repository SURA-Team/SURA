# Pesquisa: Edição e exclusão de mensagens

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

As decisões de produto estão na spec e na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): DEC-004 q1 a q4 e DEC-007 q1 e q3. As de mão única estão no ADR-059 — Retenção e exclusão das mensagens do Chat, no PR #206, sem merge; depois do merge, ele fica em [`docs/02-arquitetura/adrs/ADR-059-retencao-e-exclusao-de-mensagens-do-chat.md`](../../docs/02-arquitetura/adrs/ADR-059-retencao-e-exclusao-de-mensagens-do-chat.md). As respostas do Tech Lead às brechas do Chat (T1, T2, T3, T8 e T17) estão registradas no [plano](plan.md#decisões-do-tech-lead). Aqui ficam as decisões técnicas, com as alternativas.

A spec cresce sobre a [SPEC-024 — Envio e recebimento de mensagens em tempo real](../024-mensagens-em-tempo-real/plan.md), ainda em PR (#161), empilhada nesta branch: `messages`, `seq`, `sendMessage`, `listConversationMessages`, o aviso `pg_notify('chat_realtime', ...)` e a distribuição por instância. Os nomes usados aqui são os daquela branch.

Não resta `NEEDS CLARIFICATION`: a DEC-090 e a DEC-100 foram decididas em 2026-12-11 ([R12](#r12-aplicativo)). A divergência D-031-1 com o ADR-019 foi decidida pela Tech Lead em 2026-12-14 ([plano](plan.md#pendências-de-tela-e-escopo)).

## R1. O formato da mensagem: `kind`, `body` opcional e o aviso de excluída

- **Decisão:** `Message` ganha:
  - `kind` (obrigatório), com o valor `text` (`MessageKind`). As specs que trazem outros tipos acrescentam valores à lista;
  - `body` opcional: sempre presente em `kind: text` não excluída; ausente na excluída;
  - `editedAt`, presente só na mensagem editada e não excluída ("(editada)");
  - `deletion` (`MessageDeletion`: `by` = `author` ou `moderation`, e `deletedAt`), presente só na excluída;
  - `editableUntil`, só para o autor, na mensagem não excluída ([R3](#r3-prazo-de-15-minutos-pelo-relógio-do-servidor)).

  Na mensagem excluída, o servidor monta a resposta por uma lista fechada de campos (`id`, `conversationId`, `seq`, `author`, `kind`, `createdAt`, `deletion` e, para o autor, `clientMessageId`), e não removendo campos de conteúdo um a um. Assim, o campo de conteúdo que outra spec acrescentar (anexos, prévia, reações) fica fora do aviso sem mudança aqui (ADR-059, itens 5 e 6; cenário 2.3).

  `SendMessageInput` ganha `kind` opcional (ausente vale `text`), e `body` deixa a lista de obrigatórios do esquema, mas continua obrigatório em `kind: text`, conferido no servidor (HTTP 400 `VALIDATION_ERROR`, campo `body`).

- **Extensão do esquema:** `Message` e `SendMessageInput` mantêm `additionalProperties: false`. A spec que acrescenta um campo o acrescenta ao contrato na branch dela, antes do código (princípio II), então o `false` não impede ninguém. Os motivos de manter:
  - na entrada, o ADR-011 exige recusar campo desconhecido;
  - na resposta, os testes de contrato do `chat-api` validam contra o esquema com `additionalProperties: false`, o que pega na hora um campo que vaze, como o texto de uma mensagem excluída.

  O aplicativo não valida o esquema: ignora campo que não conhece e mostra o `kind` desconhecido como "mensagem não suportada nesta versão" (mapa do Chat, T1). A regra para as outras specs, escrita no contrato: acrescentar valores a `kind` e campos opcionais, sem tornar obrigatório o que hoje é opcional.

- **`MessagePreview`** (última mensagem na lista de conversas) acompanha: ganha `kind` (obrigatório) e `deletion`, e `body` passa a opcional, ausente na excluída. Sem isso, a lista mostraria o texto da mensagem apagada.

- **Alternativas:**
  - `oneOf` com um esquema por `kind` e o `discriminator` do OpenAPI: deixaria cada spec editar a lista do `oneOf` e o mapeamento, e o OpenAPI 3.0.3 do contrato não expressa bem "obrigatório só se". A regra fica na descrição e no servidor;
  - `status` (`normal`, `edited`, `deleted`, `removed`) em vez de `editedAt` e `deletion`: perde a hora da edição e da exclusão, que o aviso mostra (DEC-004 q2);
  - tirar `additionalProperties: false` da resposta: o contrato deixaria de pegar o vazamento do texto apagado.

## R2. Rotas de editar e excluir

- **Decisão:** um recurso novo, `/chat/conversations/{conversationId}/messages/{messageId}`, com:
  - `PATCH` — `editMessage`: troca só o `body` (`EditMessageInput`), responde 200 com a mensagem como ficou;
  - `DELETE` — `deleteMessage`: exclui (autor) ou remove (moderação), responde 200 com o aviso.

  A mesma operação de exclusão serve ao autor e à moderação: o servidor decide pelo autor da mensagem ([R4](#r4-quem-edita-e-quem-exclui)). As duas respondem com a mensagem, para o aparelho atualizar a tela sem esperar o evento.
- **Repetição do pedido:**
  - editar para o texto que a mensagem já tem: 200 com a mensagem como está, sem nova versão, sem evento e sem auditoria;
  - excluir a mensagem já excluída: 200 com o aviso como está, sem gravar, sem evento e sem auditoria.

  Assim a nova tentativa depois de uma falha de rede não grava duas vezes, sem precisar de identificador de pedido.
- **Sem exclusão em massa (DEC-007 q3, FR-006):** não há rota que exclua mais de uma mensagem. O teste de contrato confere que o contrato só tem o `DELETE` por `messageId`.
- **Alternativas:** uma rota `POST .../moderation-removal` separada para a moderação, recusada porque o servidor já sabe quem é o autor, e duas rotas abririam a chance de o autor usar a da moderação; `POST .../edit` e `POST .../delete`, recusados porque `PATCH` e `DELETE` dizem o mesmo com o verbo HTTP.

## R3. Prazo de 15 minutos pelo relógio do servidor

- **Decisão:** o prazo é `created_at + janela`, com a janela em configuração (`CHAT_MESSAGE_EDIT_WINDOW_SECONDS`, padrão 900). O instante do pedido é lido do PostgreSQL (`clock_timestamp()`) na primeira instrução da transação, antes da trava da mensagem: é o mesmo relógio que gravou `created_at` (SPEC-024, modelo de dados) e é "a hora em que o servidor recebe a edição" (caso de borda, CHAT 31.07). Passou do prazo: HTTP 409 `MESSAGE_WINDOW_EXPIRED`. Toda edição conta do envio, e não da edição anterior (caso de borda).
- **`editableUntil`:** a mensagem devolvida ao autor traz o prazo calculado pelo servidor. O aplicativo esconde as ações quando ele passa (CHAT 31.02) e mostra o tempo restante (CHAT 31.01, DEC-090 q1). O servidor continua conferindo o prazo; a diferença de relógio do aparelho só antecipa ou atrasa a hora de esconder a opção. Sem ele, o aplicativo teria de copiar a regra dos 15 minutos (princípio VIII) e mudaria junto com a configuração.
- **Alternativas:** conferir no relógio da instância do `chat-api` (`datetime.now`), recusado porque `created_at` vem do banco e as instâncias podem ter relógios diferentes; mandar só `createdAt` e deixar o aplicativo somar 15 minutos, recusado pelo princípio VIII.

## R4. Quem edita e quem exclui

Toda operação começa pela conversa: sem participação vigente, HTTP 404 `CONVERSATION_NOT_FOUND`, como na SPEC-024. Depois, a mensagem: inexistente, de outra conversa ou anterior à entrada do colaborador no período vigente (DEC-017 q3), HTTP 404 `MESSAGE_NOT_FOUND`.

- **Editar:** só o autor, só em mensagem não excluída, só até o prazo e só se ele ainda pode escrever na conversa, pela mesma função de `viewer.canPublish` que o `sendMessage` usa (SPEC-024, pesquisa R11). Assim a edição herda, sem regra nova, o canal geral (403 com `chat.generalChannel.publish`), a conversa só leitura, o canal manual sem liberação e, quando a SPEC-023 entrar, o perfil restrito. Na conversa 1 pra 1, a situação do colega é conferida como no envio. Mensagem já excluída: HTTP 404 `MESSAGE_NOT_FOUND`, como o ADR-019 (decisão da Tech Lead, D-031-1). Mensagem de outra pessoa ou sem poder escrever: HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED`.
- **Excluir a própria mensagem:** o autor, até o prazo, sem exigir `canPublish`: tirar o próprio conteúdo não é publicar, e o autor que perdeu a liberação no canal manual, ou cujo colega foi inativado, ainda pode apagar uma mensagem enviada por engano. Fica `deletion.by = author`. Vale também quando o autor é o dono ou tem `chat.messages.moderate`: a própria mensagem segue sempre a regra do autor, com prazo.
- **Remover a mensagem de outra pessoa (moderação):**
  - grupo: o dono vigente (`role = owner`) ou quem tem `chat.messages.moderate`;
  - canal manual: o dono vigente ou quem tem `chat.messages.moderate`;
  - canal geral e canal da propriedade (sem dono): quem tem `chat.messages.moderate`;
  - conversa 1 pra 1: ninguém (HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED`, cenário 3.4);
  - sem ser dono e sem a permissão, em grupo ou canal: HTTP 403 `FORBIDDEN` com `details.requiredPermission: chat.messages.moderate`, porque a permissão liberaria (o mesmo padrão de `removeConversationParticipant` com `chat.channels.manage`);
  - a qualquer tempo (cenário 3.6). Fica `deletion.by = moderation`.

  Quem modera precisa participar da conversa hoje e só alcança as mensagens do próprio período (404 nas anteriores à entrada). A permissão `chat.messages.moderate` não dá acesso a conversa de que a pessoa não participa.
- **`viewer.canModerateMessages`:** o servidor calcula, em `ConversationViewer`, se o colaborador remove mensagens de outros na conversa, como já faz com `canPublish` e `canManageParticipants`. O aplicativo não recalcula a regra (princípio VIII).
- **Alternativas:** exigir `canPublish` também para excluir, recusado pelo caso do autor que perdeu a liberação; `chat.channels.manage` valer como moderação, recusado porque o nome e a descrição dela são de gerenciar participantes, e a T17 pede uma permissão própria; moderação só nos canais (lendo "grupos e canais" como só canais), recusado porque a DEC-004 q4 e o cenário 3.1 citam o dono do grupo.

## R5. Versões anteriores e exclusão lógica

- **Decisão:** tabela `message_versions`, uma linha por edição, com o texto que foi substituído e a hora da troca. A exclusão grava `deleted_at`, `deleted_by_user_id` e `deletion_reason` na própria `messages` e mantém `body` e as versões (ADR-059, item 5). Detalhes no [modelo de dados](data-model.md).
  - Nenhum repositório usado por rota pública lê `message_versions`: o repositório só tem o método de inclusão, e um teste de unidade confere que nenhum caso de uso o lê (ADR-059, item 6; cenário 1.2).
  - `message_versions.message_id` tem chave estrangeira com `ON DELETE CASCADE`: o expurgo da SPEC-026 apaga a mensagem e leva as versões na mesma transação (ADR-059, itens 1 e 3), sem que a 026 precise conhecer a tabela.
  - A edição e a exclusão travam a linha da mensagem (`SELECT ... FOR UPDATE`): duas edições ao mesmo tempo, de dois aparelhos, gravam as duas versões em ordem, e a exclusão e a edição simultâneas não deixam uma mensagem excluída com texto novo.
  - `seq`, `last_seq`, `last_message_at` e `last_activity_at` não mudam com a edição nem com a exclusão: a lista de conversas não reordena por uma edição.
- **Alternativas:** guardar as versões num JSON na própria linha da mensagem, recusado porque o expurgo e a leitura proibida ficam mais fáceis de conferir numa tabela à parte; apagar `body` na exclusão, recusado pelo ADR-059, item 5.

## R6. Evento `message.updated` e a entrega

- **Decisão:** um evento genérico, `message.updated`, com a `Message` completa (mapa do Chat, T2), no [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml).
  - **Aviso entre instâncias:** a edição e a exclusão chamam `pg_notify('chat_realtime', ...)` na mesma transação, com um tipo novo, `messageUpdated`, e os mesmos campos do aviso `message` (`conversationId`, `messageId`, `correlationId`). O PostgreSQL só entrega o aviso depois do commit e na ordem dos commits, então as mudanças da mesma mensagem chegam em ordem.
  - **Quem recebe:** os participantes com período vigente e conectados, como no `message.created`, mais o filtro `joined_at <= created_at` da mensagem, porque quem entrou depois não vê a mensagem (DEC-017 q3). Inclui as outras conexões de quem fez a mudança (FR-007).
  - **O que vai:** o evento é montado por destinatário como no `message.created`: o autor recebe `clientMessageId` e `editableUntil`; os demais, não. A mensagem excluída vai só com os campos do aviso ([R1](#r1-o-formato-da-mensagem-kind-body-opcional-e-o-aviso-de-excluída)).
  - **Recuperação:** a edição e a exclusão não mudam o `seq`, então a lacuna de `seq` da SPEC-024 não as recupera. Ao reabrir a conexão e ao voltar ao primeiro plano, o aparelho busca de novo a página mais recente da conversa aberta (`listConversationMessages` sem `afterSeq`) e troca as mensagens que já mostra. Como a edição só existe nos primeiros 15 minutos, ela quase sempre está nessa página. A remoção pela moderação de mensagem mais antiga aparece quando a conversa é aberta de novo, já que nada fica guardado no aparelho (DEC-017 q4).
  - **Meta do SC-003 (2 segundos):** o caminho é o mesmo do SC-001 da SPEC-024, sem chamada a outro serviço além do perfil do autor, que já está no cache. Medição manual no [guia de validação](quickstart.md).
- **Alternativas:** eventos `message.edited` e `message.deleted` separados, recusados pela T2 (o aplicativo teria um tratador por tipo de mudança e cada spec criaria o seu); evento só com o `messageId`, para o aparelho buscar a mensagem, recusado porque cada evento viraria uma chamada REST, que renovaria a sessão (ADR-043, item 4); um contador de mudanças por conversa para recuperar tudo o que mudou, recusado por agora: a edição tem janela curta, e a 026 é dona da navegação no histórico.

## R7. Auditoria só do fato

- **Decisão:** três ações novas em `AuditAction`, na categoria "Alterações de cadastro" do ADR-008 (`AuditCategory.REGISTRATION_CHANGES`), como manda o ADR-059, item 7:
  - `ChatMessageEdited`;
  - `ChatMessageDeleted` (o autor excluiu);
  - `ChatMessageRemovedByModeration`.

  O evento leva `user_id` (quem fez), `resource_type = chatMessage`, `resource_id` (a mensagem), a hora, a correlação e, em `metadata`, `conversationId` e `messageAuthorId` (de quem era a mensagem, cenário 3.5). Nunca o texto, nem o antigo nem o novo (FR-005, SC-002). É emitido depois do commit, como as ações de grupos e canais da SPEC-022 (pesquisa da SPEC-022, R11), pelo `AuditTrail` que o serviço já tem.
- As tentativas recusadas (prazo vencido, sem permissão) não são auditadas como alteração. O 403 já gera o `AccessForbidden` da categoria de segurança, pelo mecanismo da SPEC-022.
- A repetição sem mudança ([R2](#r2-rotas-de-editar-e-excluir)) não gera evento.
- O histórico funcional da conversa (`conversation_history`, ADR-029) não muda: o aviso no lugar da mensagem e o "(editada)" já são o que o participante vê.
- **Alternativa:** registrar o tamanho do texto ou um resumo criptográfico dele, recusado porque a DEC-004 q3 pede só o fato.

## R8. Logs

O log estruturado de `editMessage` e `deleteMessage` segue o da SPEC-024: correlação, conversa, mensagem e resultado, nunca o texto. A distribuição do `message.updated` usa o mesmo log `chat_realtime_fanout`, com o tipo do aviso.

## R9. Permissão de moderação

- **Decisão:** `chat.messages.moderate`, sem escopo, com a descrição "Remover mensagens de outras pessoas em grupos e canais do Chat". Entra no catálogo do serviço (`PERMISSION_CATALOG` em `domain/permissions.py`), registrado na implantação pelo `registerPermissionCatalog` (ADR-007 e ADR-030), na lista de permissões do [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e na tabela de permissões do [README dos contratos](../../docs/04-contratos/openapi/README.md). O Chat não tem matriz de permissões própria em `docs/03-modulos/`; o catálogo do Chat está nesses dois lugares.
- O padrão `<serviço>.<recurso>.<ação>` segue o das outras permissões do Chat. Quais perfis recebem a permissão é configuração dos perfis no Serviço de Usuários (ADR-030), fora desta spec.
- **Alternativas:** `chat.messages.remove` (descreve o efeito, mas sugere que vale para as próprias mensagens, que não precisam de permissão); `chat.moderation.manage` (amplo demais para a única ação).

## R10. Códigos de erro

Seguindo a regra de crescimento do ADR-019 (código novo só quando o cliente age de outro jeito):

| Situação | Resposta | Motivo |
| --- | --- | --- |
| Prazo de 15 minutos vencido (autor) | 409 `MESSAGE_WINDOW_EXPIRED` | Novo. O aplicativo mostra o erro do CHAT 31.07 e oferece "Enviar como nova mensagem" (DEC-090 q1) |
| Mensagem inexistente, de outra conversa, expurgada ou anterior à entrada | 404 `MESSAGE_NOT_FOUND` | Novo. O aplicativo tira a mensagem da tela, o que não faz com a conversa inexistente |
| Mensagem já excluída (editar) | 404 `MESSAGE_NOT_FOUND` | ADR-019 (D-031-1). Na edição, o aplicativo fecha o modo de edição e recarrega a página mais recente, que mostra o aviso |
| Mensagem de outra pessoa (editar), sem poder escrever (editar), moderação na 1 pra 1 | 409 `CONVERSATION_ACTION_NOT_ALLOWED` | Reaproveitado: o aplicativo já esconde a ação, e o código cobre a chamada direta |
| Moderação sem ser dono e sem `chat.messages.moderate` | 403 `FORBIDDEN`, `requiredPermission` | ADR-019 |
| Texto vazio, só espaços, longo demais | 400 `VALIDATION_ERROR`, campo `body` | ADR-011 |

`MESSAGE_NOT_FOUND` está no catálogo do ADR-019 desde o merge do #208; `MESSAGE_WINDOW_EXPIRED` entra pelo #210. A mensagem já excluída segue o ADR-019 (D-031-1, decidida pela Tech Lead em 2026-12-14): 404 na edição; na repetição de `deleteMessage`, 200 com o aviso, exceção registrada na revisão do ADR-019 do #210.

## R11. Migração

- **Decisão:** uma migração Alembic nova, `20261210_chat031_edicao_e_exclusao.py`, com `revision = "20261210_chat031"` e `down_revision = "20261202_chat002"`, a ponta da base (mapa do Chat, T3). O identificador leva o número da spec, e não um número de sequência, para que duas specs planejadas em paralelo não escolham o mesmo `chat004`. Quem fizer o segundo merge refaz o `down_revision` (a SPEC-023 tem o `chat003`), sem migração de junção.
- A migração é aditiva e roda sem parar o serviço: colunas novas nulas ou com padrão, `body` passa a aceitar nulo e a tabela nova. As mensagens que já existem ficam com `kind = 'text'`.
- **Alternativa:** reservar `chat004`, recusada pela T3.

## R12. Aplicativo

- **Ações da mensagem (CHAT 31.01 a 31.04):** o toque longo no balão abre as ações. Para a própria mensagem não excluída, "Editar" e "Excluir" aparecem enquanto o relógio do aparelho está antes de `editableUntil` (CHAT 31.01) e somem depois (CHAT 31.02). Para a mensagem de outra pessoa, "Remover" aparece só com `viewer.canModerateMessages` (CHAT 31.03); sem ela, nenhuma ação de edição ou exclusão (CHAT 31.04).
- **Edição (CHAT 31.05 a 31.07):** o campo de escrever da SPEC-024 entra no modo de edição com o texto atual; salvar chama `editMessage`. A recusa `MESSAGE_WINDOW_EXPIRED` mostra o CHAT 31.07. Com o texto vazio ou só com espaços, o salvar fica desabilitado, sem mensagem de erro (cenário 1.6, DEC-100 q1).
- **Exclusão e moderação (CHAT 31.08 a 31.10):** confirmação antes de chamar `deleteMessage` (31.08 para o autor, 31.09 para a moderação). O balão com `deletion` mostra "mensagem apagada" ou "removida pela moderação", com autor e hora (31.10). O balão com `editedAt` mostra "(editada)" (31.06).
- **Sem conexão (CHAT 31.11):** com o estado de conexão da SPEC-024 (`useRealtimeStatus`) fora do ar, as ações de editar e excluir ficam indisponíveis. Não há fila de edição nem de exclusão no aparelho.
- **Eventos:** `message.updated` troca a mensagem pelo `id` no estado da conversa aberta e, se for a última da conversa, a prévia na lista. A volta da conexão recarrega a página mais recente ([R6](#r6-evento-messageupdated-e-a-entrega)).
- **`kind` desconhecido:** o balão da mensagem apagada (CHAT 31.10), com "Mensagem não suportada nesta versão" e sem ações (T1, DEC-100 q2).
- **Tempo restante e "Enviar como nova mensagem" (DEC-090 q1):** o tempo restante do CHAT 31.01 é calculado por `editableUntil`, e o prazo continua conferido no servidor; "Enviar como nova mensagem" (CHAT 31.07) chama `sendMessage` com um `clientMessageId` novo e o texto da edição recusada (cenários 1.7 e 1.8).

## R13. Dependências e ordem do trabalho

- **SPEC-024 (#161, sem merge):** a 031 está empilhada nela (ADR-039, item 3), sobre o planejamento concluído da 024. O PR da 031 fica em rascunho até o merge do #161. Antes do código, trazer de novo a `feat/SPEC-024-mensagens-em-tempo-real` e a `dev` por `git merge`.
- **ADR-059 (#206, sem merge):** as tarefas de exclusão lógica, versões anteriores e auditoria esperam o merge do #206. As de contrato, `kind`, prazo, permissão e aplicativo não dependem dele.
- **SPEC-023 (#160):** a edição herda a regra do perfil restrito pela função de `canPublish`, sem mudança aqui. O `chat003` dela muda o `down_revision` de quem entrar depois ([R11](#r11-migração)).
- **SPEC-026:** o expurgo apaga as versões pelo `ON DELETE CASCADE`. Ela é dona de `beforeSeq`; a recuperação daqui não o usa.
- **Consumidores do formato:** 025, 029, 030, 032 e 034 acrescentam valores a `kind` e campos a `Message` e `SendMessageInput` e usam `message.updated`; 030 e 033 leem `deletion`. Ver os riscos no [plano](plan.md#riscos-com-as-outras-specs-do-chat).
