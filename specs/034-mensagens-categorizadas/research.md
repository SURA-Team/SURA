# Pesquisa: Mensagens fixadas, favoritas e categorias

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

As decisões de produto estão na spec e na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): DEC-008 q2 (quem fixa), DEC-018 q3 (24 horas, 7 dias ou sempre; até 3 fixadas), DEC-017 q3 e q4 (quem entra só vê dali em diante; nada guardado no aparelho) e as decisões da PO de 2026-11-26 citadas na spec. Aqui ficam as decisões técnicas do plano, com as alternativas. Não restou nenhum `NEEDS CLARIFICATION` técnico; os pontos de tela e de escopo estão no [plano](plan.md#pendências-de-tela-e-escopo).

A spec cresce sobre o `chat-api` da SPEC-022 (em `dev`) e as mensagens da SPEC-024 (PR #161, empilhada nesta branch). Usa, sem criar, três coisas de specs ainda sem merge: `aroundSeq` e a leitura por período da SPEC-026 (PR #163), a forma final de `Message` e o `message.updated` da SPEC-031 (PR #168) e o expurgo do ADR-059 (PR #206).

## R1. Rotas: subrecursos da mensagem e listas pessoais

- **Decisão:** as marcações ficam como subrecursos da mensagem, todos idempotentes:
  - `PUT` e `DELETE /chat/conversations/{conversationId}/messages/{messageId}/pin` (`pinMessage`, `unpinMessage`);
  - `PUT` e `DELETE .../favorite` (`favoriteMessage`, `unfavoriteMessage`);
  - `PUT .../categories` (`setMessageCategories`), que **substitui** o conjunto de categorias da pessoa na mensagem, como o "Salvar" do CHAT 34.15.
  
  As listas pessoais ficam fora da conversa: `GET /chat/favorites` (`listFavoriteMessages`), `GET` e `POST /chat/categories`, `PATCH` e `DELETE /chat/categories/{categoryId}` e `GET /chat/categories/{categoryId}/messages`. As fixadas da conversa vêm em `getConversation` (`Conversation.pinnedMessages`), sem rota própria de lista: são no máximo 3 e servem ao topo (CHAT 34.05) e à lista (CHAT 34.06).
- **Motivo:** o caminho com `conversationId` deixa a autorização da conversa igual à das outras operações de mensagem (SPEC-024 e SPEC-031, que usa o mesmo `/messages/{messageId}`). `PUT`/`DELETE` idempotentes tornam inofensivo o estado velho num segundo aparelho (R6) e a nova tentativa depois de falha de rede. A substituição do conjunto de categorias evita N chamadas por tela.
- **Alternativas:** `POST /pins` com o `messageId` no corpo, recusado por não ser idempotente; uma rota de marcar e outra de desmarcar por categoria, recusada pelo número de chamadas no "Salvar"; rota própria para a lista de fixadas, recusada porque `getConversation` já é chamada ao abrir a conversa.

## R2. Quem fixa e o que é recusado

- **Decisão (T21):** `can_pin_messages(shape, context)` no domínio da conversa, ao lado de `can_publish`:
  - conversa 1 pra 1: os dois participantes vigentes (decisão da PO de 2026-11-26);
  - grupo: `role = owner` do período vigente (DEC-008 q2);
  - canal manual: o dono vigente (`role = owner`) ou quem tem `chat.channels.manage` (ADR-063, item 4);
  - canal geral e canal da propriedade: quem tem `chat.channels.manage` (DEC-008 q2, T21, ADR-063, item 4);
  - sempre falso na conversa só leitura (`readOnly`: 1 pra 1 com o colega inativo, canal de propriedade inativa).
  
  Vira `ConversationViewer.canPinMessages`. As recusas seguem o padrão da SPEC-022 e do ADR-019: quem não participa hoje, 404 `CONVERSATION_NOT_FOUND`; canal sem a permissão e sem ser o dono, 403 `FORBIDDEN` com `details.requiredPermission: chat.channels.manage` (ADR-063, item 6); grupo sem ser o dono ou conversa só leitura, 409 `CONVERSATION_ACTION_NOT_ALLOWED`.
- **Motivo:** a mesma forma de `canPublish` e `send_refusal` (SPEC-024, R11), com o servidor aplicando a regra também na chamada direta (cenário 1.3, princípio VIII). A permissão é a que a spec manda fixar no plano ("Premissas").
- **Dono do canal manual (D-034-1):** fixa, porque já gerencia o próprio canal (ADR-042, item 4). Decisão do Tech Lead no [ADR-063](../../docs/02-arquitetura/adrs/ADR-063-moderacao-e-fixacao-de-mensagens-no-chat.md), item 4 (PR #210, sem merge); o código espera o merge.
- **Alternativas:** usar `canManageParticipants`, recusado porque, no canal manual, ele inclui o dono e exclui os canais automáticos, o que contraria a T21 nos dois sentidos.

## R3. Prazo da fixada conferido na consulta e limite de 3

- **Decisão (T21):** cada fixação guarda `duration` e `expires_at` (`pinned_at` + 24 horas ou + 7 dias, pelo relógio do banco; nulo em `always`). Toda leitura filtra `expires_at IS NULL OR expires_at > now()`. Não há rotina de limpeza: na próxima fixação da conversa, as linhas vencidas dela são apagadas na mesma transação. O limite de 3 é conferido sob a trava da linha da conversa (`lock_conversation`, a mesma do `sendMessage`): apaga as vencidas, conta as restantes e recusa a quarta com 409 `PINNED_MESSAGES_LIMIT_REACHED`. Fixar de novo a mesma mensagem troca o tempo, contado de agora, sem ocupar outra vaga.
- **Motivo:** uma rotina a menos (princípio IX); a trava da conversa serializa duas fixações ao mesmo tempo, sem deixar passar a quarta. O aparelho recebe `expiresAt` e tira a fixada do topo nesse instante, sem evento, como o `editableUntil` da SPEC-031: o prazo é calculado no servidor e o aparelho só mostra.
- **Alternativas:** rotina periódica que apaga e avisa, recusada pela T21; contar as vencidas no limite, recusado porque a fixada vencida já não aparece para ninguém.

## R4. Quem vê cada fixada

- **Decisão:** a fixada vale para a conversa, mas cada participante só recebe as que pode ler, a partir da própria entrada (DEC-017 q3): hoje pelo filtro da SPEC-024 (`created_at >= joined_at` do período vigente) e, depois do merge da SPEC-026, pelas faixas `joined_seq`/`left_seq` dela (R1 da pesquisa da SPEC-026). O limite de 3 conta todas, inclusive as que algum participante novo não vê; quando quem fixa não vê ao menos uma das 3, a nova fixação substitui a mais antiga que ele não vê (decisão da Tech Lead de 2026-12-14, no [plano](plan.md)), para a conversa não ficar presa. `pinnedMessages` só vem para quem participa hoje; quem saiu (leitura da SPEC-026) recebe o campo ausente.
- **Motivo:** mostrar no topo uma mensagem de antes da entrada revelaria o que a DEC-017 q3 esconde. A conversa de quem saiu é só leitura do passado, e as fixadas são o estado de hoje.
- **Alternativas:** mostrar todas as fixadas a todos, recusado pela DEC-017 q3; contar no limite só as visíveis a quem fixa, recusado porque o limite é da conversa (DEC-018 q3) e mudaria conforme quem olha.

## R5. Evento `conversation.pinnedMessagesUpdated` (T2)

- **Decisão:** evento próprio, aos participantes vigentes, com a lista inteira das fixadas que cada um pode ler, enviado depois de `pinMessage` e `unpinMessage` quando houve mudança e quando uma fixada é excluída (SPEC-031). O caminho é o da SPEC-024: `pg_notify` na transação, com um aviso novo `pinnedMessages` só com identificadores (`conversationId`, `correlationId`), e, em cada instância, a montagem da lista por destinatário e a entrega às conexões dele. Não há evento no vencimento.
- **Motivo:** a T2 manda evento próprio para a fixação (o público e o assunto são da conversa, e não de uma mensagem). A lista inteira (no máximo 3) torna o evento idempotente e dispensa ordem entre eventos; o aparelho troca a lista. O filtro por destinatário é o mesmo de R4.
- **Recuperação:** como os outros eventos, é de no máximo uma vez. Ao reconectar e ao voltar ao primeiro plano, o aparelho já busca `getConversation` da conversa aberta, que traz `pinnedMessages`.
- **Alternativas:** `message.updated` com um campo `pinned`, recusado pela T2; evento só com o id da mensagem fixada, recusado porque obrigaria o aparelho a buscar a conversa a cada evento.

## R6. Favoritas e categorias sem evento entre os aparelhos

- **Decisão (mão dupla, para veto):** as favoritas e as categorias não têm evento. O outro aparelho da mesma pessoa vê a mudança na próxima carga da lista ou da conversa. Todas as operações são idempotentes (R1), então tocar em "Favoritar" com o estado velho não erra nem duplica.
- **Motivo:** nada do Chat fica guardado no aparelho (DEC-017 q4): as listas são buscadas ao abrir. Um evento pessoal exigiria um destinatário novo na distribuição (só os aparelhos da pessoa) sem ganho visível. A T2 deixa a decisão a esta spec.
- **Como desfazer:** acrescentar o evento `viewer.marksUpdated` aos aparelhos da pessoa, como os contadores da SPEC-028.

## R7. Marcações pessoais na mensagem: `Message.viewerMarks`

- **Decisão:** campo opcional `viewerMarks { favorite, categories[] }` em `Message`, preenchido só nas respostas REST feitas à pessoa: `listConversationMessages` (inclusive com `beforeSeq`/`aroundSeq` da SPEC-026), `listFavoriteMessages` e `listCategoryMessages`. Fica ausente nos eventos, nas fixadas e em `sendMessage`; o aparelho mantém a marcação que conhece ao trocar a mensagem pelo `id` (por exemplo, no `message.updated` da SPEC-031). Uma consulta por página busca as marcações dos ids da página.
- **Motivo:** as ações da mensagem (CHAT 34.01) precisam saber se ela é favorita e a tela de categorizar (CHAT 34.15) precisa das categorias marcadas, sem uma chamada a cada toque longo. As listas de favoritas mostram os chips de categoria (CHAT 34.08). A SPEC-031 é dona de `Message` (T1) e manda as outras specs acrescentarem campos opcionais; o campo convive com `kind`, `editedAt`, `deletion` e `editableUntil` dela.
- **Mensagem excluída:** a lista fechada de campos da SPEC-031 não inclui `viewerMarks`, e a excluída já sai das marcações (R9).
- **Alternativas:** rota de marcações por mensagem, recusada pela chamada a cada toque longo e pelo sem conexão; marcações dentro dos eventos, recusada porque o evento vai a todos e a marcação é pessoal.

## R8. Quem pode favoritar e categorizar

- **Decisão (revista pela Tech Lead em 2026-12-14, D-034-3 e D-034-4):** favoritar e categorizar exigem participação vigente, como o ADR-019 manda para as operações fora das três leituras de quem saiu; a mensagem precisa estar no período vigente (`joined_at <= created_at`), pela função `readable_message(conversation_id, message_id, user_id)`. Sem participação vigente, inclusive quem saiu: 404 `CONVERSATION_NOT_FOUND`; inexistente, anterior à entrada, excluída (SPEC-031) ou expurgada: 404 `MESSAGE_NOT_FOUND`. A favorita e a marcação feitas antes da saída continuam nas listas, que não refazem a conferência. `unfavoriteMessage` não confere nada: só apaga a marcação da própria pessoa e responde 204.
- **Motivo:** a favorita de quem saiu continua (cenário 2.5), e quem participou ainda lê aquele período. Os períodos nunca encolhem, então a marcação feita continua legível; as listas não refazem a conferência. Desmarcar sem conferir não revela nada e evita que a pessoa fique sem conseguir tirar uma favorita.
- **Alternativas:** deixar quem saiu favoritar pela leitura por períodos da SPEC-026 (a decisão anterior), recusado pela Tech Lead porque contraria o ADR-019 e o cenário 2.5 só pede que a favorita feita continue; conferir a leitura de novo a cada item das listas, recusado pelo custo sem ganho.

## R9. Mensagem excluída, editada e expurgada

- **Decisão:**
  - **Excluída (SPEC-031, FR-006, caso de borda):** na transação de `deleteMessage` da SPEC-031, as fixações, as favoritas e as marcações de categoria da mensagem são apagadas, e, se ela estava fixada, sai o aviso `pinnedMessages` para o evento de R5. As consultas desta spec também filtram `messages.deleted_at IS NULL`, como defesa. Como as duas specs estão sem merge, a tarefa fica marcada "espera o merge da 031 (#168)" e é feita na branch que entrar por último.
  - **Editada:** nada muda nas marcações; as respostas mostram a `Message` atual, e o aparelho troca a fixada pelo `id` no `message.updated`.
  - **Expurgada (ADR-059, item 3):** as três tabelas têm chave estrangeira para `messages.id` com `ON DELETE CASCADE`, a regra da SPEC-026 (D7) para o expurgo em lotes. A fixada expurgada sai sem evento; o aparelho a perde na próxima carga.
- **Motivo:** apagar libera a vaga da fixada (a fixada escondida e contada travaria o limite) e cumpre o FR-006 para todos. A marcação não é conteúdo da mensagem, então não entra na guarda lógica do ADR-059, item 5. A chave com `CASCADE` não precisa de extensão do expurgo.
- **Alternativas:** só esconder as excluídas nas consultas, como o plano da SPEC-031 sugere ("a 034 esconde"), recusado porque a fixada escondida continuaria contando no limite de 3 e a contagem das categorias mentiria.

## R10. Categorias: nome, limite e ordem

- **Decisão (mão dupla, para veto):**
  - nome de 1 a 40 pontos de código depois de `strip()`, sem caractere de controle, gravado como foi escrito; a comparação de repetido usa `name_key` = NFKC, espaços internos reduzidos a um e `casefold()`, com índice único `(owner_user_id, name_key)`. Acentos contam ("Escalas" e "Escalás" são diferentes);
  - até 20 por pessoa, conferido sob `pg_advisory_xact_lock` da pessoa, para duas criações ao mesmo tempo não passarem da 20ª;
  - renomear para o mesmo nome ou mudar só maiúsculas é aceito;
  - excluir apaga as marcações pela chave estrangeira com `CASCADE`.
  
  Listas: categorias da mais antiga para a mais nova; favoritas e mensagens da categoria da mensagem mais recente para a mais antiga (`messages.created_at`, desempate pelo `id`), por cursor opaco, com `totalCount`. `listMessageCategories` devolve `maxCategories` (20), para o "4 de 20" do CHAT 34.11 sem regra no aparelho.
- **Motivo:** o CHAT 34.13 mostra "Já existe uma categoria com esse nome" sem dizer o critério; maiúsculas são o caso comum. 40 caracteres cabem no chip do CHAT 34.08. A data mostrada nas listas é a da mensagem, então a ordem segue ela.
- **Alternativas:** comparar sem acento (`unaccent`), recusado por exigir extensão do PostgreSQL só para isso (a SPEC-033 pode trazê-la); ordenar as favoritas pela hora em que foram marcadas, recusado porque a lista mostra a data da mensagem.

## R11. O que a SPEC-033 consome

- **Decisão:** a forma estável para o filtro de categoria da busca é:
  - `message_categories.id` (texto opaco, o `MessageCategory.id` do contrato) e `owner_user_id`;
  - `message_category_marks (category_id, message_id, owner_user_id, conversation_id)`, com índice `(owner_user_id, category_id, message_id)`;
  - `GET /chat/categories` para o aparelho montar o filtro;
  - `MESSAGE_CATEGORY_NOT_FOUND` para categoria de outra pessoa;
  - `viewerMarks` montado pelo mesmo `MarksReader` desta spec nos resultados da busca.
  
  A 033 acrescenta o parâmetro de categoria na operação de busca dela e junta `message_category_marks` com `owner_user_id` igual ao de quem busca.
- **Motivo:** FR-007 e a seção 1 do mapa do Chat (033 depende da 034). Com a marcação ligada à pessoa e à categoria, a busca não precisa de outra tabela.

## R12. Auditoria, histórico e logs

- **Decisão:** fixar, desafixar, favoritar e categorizar não são eventos do ADR-008 nem itens do histórico funcional da conversa (ADR-029). Logs JSON com correlação em cada operação, com a ação e os identificadores, nunca o nome da categoria nem o texto da mensagem.
- **Motivo:** a spec não pede registro; nenhuma das ações muda cadastro, acesso ou conteúdo. O nome da categoria é dado pessoal livre e fica fora dos logs (princípio IV).
- **Como desfazer:** acrescentar o item de histórico "fixou uma mensagem" com uma ação nova em `HistoryAction`, se a UX/UI pedir.

## R13. Migração

- **Decisão (T3):** `20261210_chat034_fixadas_favoritas_categorias.py`, revisão `20261210_chat034`, sobre a `20261202_chat002` (ponta desta base), com as quatro tabelas do [modelo de dados](data-model.md). Quem fizer o segundo merge entre 023 (`chat003`), 026 (`chat_s026_historico`), 031 (`chat031`) e esta refaz o `down_revision`.
- **Motivo:** a regra da T3; o nome pelo número da spec segue a SPEC-031 (N11).

## R14. Aplicativo

- **Decisão:**
  - cliente REST e mock com as 11 operações; o cliente em tempo real trata `conversation.pinnedMessagesUpdated`;
  - ações da mensagem num menu de toque longo, com as entradas desta spec (fixar, favoritar, categorizar) dadas por `viewer.canPinMessages` e `viewerMarks`;
  - faixa de fixadas no topo da conversa, lista de fixadas, tela "Mensagens salvas" com as abas Favoritas e Categorias, lista da categoria e as folhas de tempo, limite, categorizar, nova categoria e excluir;
  - o salto até a mensagem abre a conversa com `aroundSeq` (SPEC-026, T6) e espera o merge dela; a mensagem que não vier na janela segue o aviso de "não disponível" da SPEC-026;
  - sem conexão (CHAT 34.18): as listas já carregadas continuam na memória; marcar e desmarcar ficam desabilitados até reconectar, sem fila (DEC-017 q4);
  - o texto do estado vazio das fixadas (cenário 1.9) sai do tipo da conversa.
- **Conflito com a SPEC-031:** ela também cria `components/MessageActions/`. Esta spec cria o menu como lista de seções; quem fizer o segundo merge junta as entradas das duas no mesmo componente.

## R15. Desempenho (SC-003)

- **Decisão:** página padrão de 30 favoritas; a consulta usa o índice `(user_id, message_id)` das favoritas e a chave de `messages`, ordena em memória do banco as até 500 linhas da pessoa e resolve os perfis e os rótulos das conversas em lote, com o cache de perfis da SPEC-022. `totalCount` por `COUNT(*)` no mesmo índice. Meta: p95 de `listFavoriteMessages` abaixo de 500 ms com 500 favoritas, medida pelo [guia de validação](quickstart.md).
- **Motivo:** o SC-003 pede a lista aberta em até 2 segundos com 500 favoritas; a consulta não depende do tamanho das conversas.
