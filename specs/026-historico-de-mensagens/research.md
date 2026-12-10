# Pesquisa: Histórico persistente e rolagem

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Fase 0 do plano. Cada item traz a decisão, o motivo e as alternativas. As decisões novas do plano estão marcadas "Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10)" no [plano](plan.md#decisões-técnicas); as que vêm do mapa de contrato do Chat (T3, T6, T7 e T8) estão listadas lá com o motivo e o como desfazer.

Fontes: o `spec.md`, o [plano](../024-mensagens-em-tempo-real/plan.md), o [modelo de dados](../024-mensagens-em-tempo-real/data-model.md) e a [pesquisa](../024-mensagens-em-tempo-real/research.md) da SPEC-024, o código do `chat-api` na ponta da `feat/SPEC-024-mensagens-em-tempo-real` (migração `20261202_chat002`), o [ADR-042](../../docs/02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md), o [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), o [ADR-029](../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md), o [ADR-008](../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md), o ADR-059 (PR #206, sem merge) e os frames CHAT 26.01 a 26.13, 22.19 e 27.06 do Figma, conferidos pelo MCP do Figma em 2026-12-10.

## R1. Limites do período de participação por `seq`

- **Decisão:** cada período de participação (`conversation_participants`, da SPEC-022) ganha `joined_seq`, o `last_seq` da conversa na entrada, e `left_seq`, o `last_seq` na saída. Uma mensagem é visível no período quando `seq > joined_seq` e (`left_seq` é nulo ou `seq <= left_seq`). Os dois valores são gravados na mesma instrução que abre ou fecha o período, dentro da trava da conversa (`lock_conversation`), a mesma que o `sendMessage` usa antes de gravar.
- **Motivo:**
  - hoje a SPEC-024 filtra por `created_at >= joined_at`. O `joined_at` e o `left_at` vêm do relógio da instância (`utc_now`), e o `created_at` vem do `clock_timestamp()` do banco. Uma diferença de relógio entre a instância e o banco faria a pessoa removida ver uma mensagem enviada logo depois da remoção, ou a pessoa que entrou perder a primeira mensagem depois da entrada. É regra de acesso (SC-004), e o limite precisa ser exato;
  - com a trava, o `last_seq` lido na entrada e na saída é exatamente o da última mensagem anterior a elas;
  - o filtro por `seq` usa o índice único `(conversation_id, seq)` que já existe, e a paginação de R2 é toda por `seq`.
- **Migração:** os períodos que já existem recebem `joined_seq` = maior `seq` com `created_at < joined_at` (ou 0) e `left_seq` = maior `seq` com `created_at <= left_at` (ou o `joined_seq`), que é a regra que vale hoje.
- **Alternativas:** manter o filtro por data, recusado pelo risco de borda acima; usar o `clock_timestamp()` do banco no `joined_at` e no `left_at`, recusado porque muda o código de todas as operações de participação da SPEC-022 e continua comparando datas em vez da posição.

## R2. `beforeSeq` e `aroundSeq` em `listConversationMessages` (T6)

- **Decisão:** a SPEC-026 é dona dos dois parâmetros, opcionais, ao lado do `afterSeq` da SPEC-024. A semântica fechada, que as SPEC-028, 030, 033 e 034 consomem, é:
  - **no máximo um** entre `afterSeq`, `beforeSeq` e `aroundSeq`. Dois ou mais: HTTP 400 `VALIDATION_ERROR`, com `details.field` igual ao segundo parâmetro na ordem `afterSeq`, `beforeSeq`, `aroundSeq`;
  - **sem parâmetro**: as `limit` mensagens visíveis mais recentes (como na SPEC-024);
  - **`afterSeq`** (inteiro, mínimo 0, **exclusivo**): as primeiras `limit` mensagens visíveis com `seq > afterSeq` (como na SPEC-024);
  - **`beforeSeq`** (inteiro, mínimo 1, **exclusivo**): as `limit` mensagens visíveis com `seq < beforeSeq` mais próximas dele. É a carga das mais antigas ao rolar: o aparelho manda o `seq` da primeira mensagem que já tem;
  - **`aroundSeq`** (inteiro, mínimo 1, **inclusivo**): uma janela de até `limit` mensagens visíveis, com até `floor(limit / 2)` mensagens de `seq < aroundSeq` e até `limit - floor(limit / 2)` de `seq >= aroundSeq`, a começar pela do próprio `aroundSeq`. Um lado com menos mensagens não é completado pelo outro. É o salto até uma mensagem (busca, menção, resposta, fixada, push) e a abertura na primeira não lida;
  - **ordem**: sempre crescente de `seq`, em todos os modos;
  - **cursores de volta**: não há cursor opaco. Para continuar, o aparelho usa o `seq` da primeira mensagem devolvida como `beforeSeq` e o da última como `afterSeq`;
  - **`hasMoreBefore`** e **`hasMoreAfter`** (novos, enviados em todos os modos): se existe mensagem visível com `seq` menor que a primeira devolvida e maior que a última. Com `items` vazio, dizem se há mensagem visível antes e depois do ponto pedido. `hasMore` continua, com o significado da SPEC-024: igual a `hasMoreBefore` sem parâmetro e com `beforeSeq`, igual a `hasMoreAfter` com `afterSeq`, e `hasMoreBefore || hasMoreAfter` com `aroundSeq`;
  - **`seq` fora do que a pessoa vê** (de antes da entrada, de depois da saída, expurgada ou maior que o último): não é erro. O ponto vale como posição, e a resposta traz só mensagens visíveis. O aparelho percebe que a mensagem pedida em `aroundSeq` não veio (nenhum item com aquele `seq`) e mostra que ela não está disponível. Assim a resposta não revela nada fora dos períodos da pessoa;
  - **`limit`**: o da SPEC-024, padrão 50 e máximo 100.
- **Motivo:** quatro specs saltam para uma mensagem; uma forma só de paginar evita cursores diferentes por spec. A posição por `seq` é estável (sem lacunas, R3 da SPEC-024) e o expurgo só apaga do começo da conversa. Sem 404 para `seq` invisível, não há código de erro novo no ADR-019 nem vazamento de existência.
- **Alternativas:** cursor opaco como em `listConversations`, recusado porque o salto precisa partir de um `seq` conhecido por outra tela; 404 `MESSAGE_NOT_FOUND` quando o `aroundSeq` não é visível, recusado por exigir código novo e por diferenciar "não existe" de "existe fora do seu período"; completar a janela com o outro lado, recusado por deixar o tamanho de cada lado depender dos dados, o que complica o teste e o aparelho sem ganho visível.

## R3. Leitura por quem saiu ou foi removido (T7)

- **Decisão:** as três operações de leitura da conversa (`getConversation`, `listConversationMessages` e `listConversationHistory`) passam a aceitar quem **participa ou participou** da conversa, limitadas aos períodos dela (ADR-042, item 6; DEC-017 q2). Quem nunca participou continua recebendo 404 `CONVERSATION_NOT_FOUND`. As demais operações (`sendMessage`, `markConversationRead`, `listConversationParticipants`, adicionar, remover, sair, mudar participante) continuam exigindo participação vigente, com o mesmo 404.
- **Na resposta de `getConversation` a quem não participa mais:**
  - `viewer.canPublish`, `canManageParticipants` e `canLeave` são falsos; `viewer.role` é o do último período;
  - `viewer.leftAt` e `viewer.leftReason` (`left`, `removed` ou `transferred`) trazem o fim do último período, para as faixas dos CHAT 26.08, 26.09 e 26.10;
  - `lastSeq`, `lastMessage` e `hasUnread` são recortados pelos períodos: `lastSeq` é o `left_seq` do último período, `lastMessage` é a última mensagem visível e `hasUnread` é falso, porque a pessoa não marca mais leitura;
  - nome, tipo, dono, `readOnly`, `property` e `participantsCount` são os de hoje: são dados da conversa, e não mensagens nem histórico. A lista de participantes continua só para quem participa.
- **Em `getConversation` e na lista, para quem participa:** `viewer.joinedAt` (entrada no período vigente, para o aviso do CHAT 26.07) e `viewer.lastReadSeq` (último `seq` visto, para abrir na primeira não lida, R6).
- **Conferência no servidor:** os períodos da pessoa são lidos antes da consulta, e a consulta de mensagens filtra por faixas de `seq` (R1). O histórico funcional já é filtrado pelos períodos (SPEC-022). O teste de segurança cobre: nunca participou (404), um período encerrado, dois períodos com intervalo entre eles, entrada depois de mensagens antigas, mensagem enviada no mesmo instante da remoção e os quatro modos de R2 em cada caso.
- **Conflito de texto com o ADR-019:** a seção dos códigos do Chat do ADR-019 diz que `CONVERSATION_NOT_FOUND` responde à conversa "de que o colaborador não participa hoje". O ADR-042, item 6, já decidiu que quem saiu continua lendo até a saída. A revisão do ADR-019 que alinha o texto está no [plano](plan.md#dependências-e-o-que-espera-merge), e o código desta parte espera o merge dela.
- **Alternativas:** operações novas só para ex-participantes, recusadas porque o aplicativo teria duas telas de conversa; devolver a contagem e o dono do momento da saída, recusado porque o Chat não guarda esse retrato e eles não são mensagem nem histórico.

## R4. Aviso de propriedade inativada (CHAT 22.19, DEC-036 q2 e DEC-038 q1)

- **Decisão:** ação nova `propertyInactivated` em `HistoryAction`, sem `actor`, sem `subject` e sem `reason`.
  - **Quando é gravada:** o Serviço de Estrutura Organizacional não avisa o Chat (pesquisa da SPEC-022, R4). A rotina de reconciliação que já roda a cada `CHAT_RECONCILIATION_INTERVAL_SECONDS` ganha um passo: consulta `lookupPropertiesByIds` dos canais de propriedade, em lotes de até 100, e, na primeira vez que vê a propriedade `inactive`, grava `conversations.property_inactivated_at` e o item do histórico na mesma transação (`UPDATE ... WHERE property_inactivated_at IS NULL RETURNING`, que torna o passo idempotente). Vendo a propriedade `active` de novo, limpa a coluna, sem item; uma nova inativação gera um item novo. `occurredAt` é a hora em que o Chat percebeu, até um intervalo depois da inativação; o frame não mostra data.
  - **Quem vê:** quem participa ou participou do canal, sem o recorte por período. A propriedade só é inativada sem colaboradores lotados (`PROPERTY_HAS_LINKED_USERS`), então o canal não tem participantes vigentes nessa hora, e o recorte esconderia o aviso de todos. O item não revela nada além do `property.status` que a conversa já devolve.
  - **Reativação:** sem item próprio. A DEC-038 trata só da inativação, e a reativação não tem frame.
- **Alternativas:** gravar ao abrir a conversa, recusado por pôr escrita numa leitura e por deixar `occurredAt` depender de quando alguém abriu; operação interna nova em que Estrutura avisa o Chat, recusada por criar contrato entre serviços para um aviso visual; ação `propertyReactivated`, recusada por ser escopo sem decisão.

## R5. Propriedade de destino no aviso de transferência (CHAT 26.10)

- **Decisão:** o item `participantDeparted` com `reason: transfer` passa a guardar a propriedade de destino (`conversation_history.target_property_id`), que o `syncChatMember` já conhece quando fecha o período no canal antigo. A resposta traz `toProperty` (`PropertyRef`, resolvida em `lookupPropertiesByIds`) só quando quem consulta é o próprio transferido.
- **Motivo:** o CHAT 26.10 mostra "Você foi transferido para o Hotel Centro em 28/11/2026" e "O canal do Hotel Centro já está nas suas conversas". A propriedade atual do colaborador não serve: depois de uma segunda transferência, ela não é mais a de destino daquele item.
- **Restrição:** só para o próprio afetado, porque o aviso dos colegas no canal antigo (CHAT 22.x) não mostra o destino. Os itens gravados antes da migração ficam sem `toProperty`, e o aplicativo mostra o aviso sem o nome.
- **Alternativa:** usar a propriedade atual do perfil, recusada pelo caso das duas transferências.

## R6. Abrir na primeira não lida e manter a posição (US1, cenários 2, 3 e 5; FR-007)

- **Decisão (aplicativo):**
  - sem mensagem não lida, a conversa abre com `listConversationMessages` sem parâmetro (as 50 mais recentes) e rola até o fim;
  - com `hasUnread`, abre com `aroundSeq = viewer.lastReadSeq + 1`: até 25 mensagens antes e até 25 a partir da primeira não lida, com a divisão "N mensagens não lidas" antes dela (CHAT 26.01). N é `lastSeq - viewer.lastReadSeq`, a mesma conta do contador da SPEC-028 (T12 do mapa);
  - ao chegar ao topo do que está carregado, com `hasMoreBefore`, carrega `beforeSeq` = primeiro `seq` carregado (CHAT 26.03; na falha, CHAT 26.13 com "Tentar novamente"); sem `hasMoreBefore`, mostra o início da conversa (CHAT 26.04) ou, quando a entrada da pessoa é posterior à criação da conversa, o aviso do CHAT 26.07;
  - ao chegar ao fim do que está carregado, com `hasMoreAfter`, carrega `afterSeq` = último `seq` carregado;
  - a lista passa do `ScrollView` da SPEC-024 para `FlatList`, com `maintainVisibleContentPosition`, para que as mensagens antigas entrem acima sem mover a leitura (FR-007);
  - mensagem nova por `message.created` com a janela no fim (`hasMoreAfter` falso) entra como na SPEC-024. Com a janela longe do fim, ou com a pessoa rolada para cima, a posição não muda e aparece "N mensagens novas" com a ida ao fim (CHAT 26.05); a ida ao fim recarrega as mais recentes e descarta a janela;
  - a recuperação de lacuna da SPEC-024 (`afterSeq` ao ver um `seq` pulado) só roda com a janela no fim;
  - nada fica guardado no aparelho (DEC-017 q4); sem conexão, só o que já está na tela (CHAT 26.12).
- **Motivo:** a abertura carrega só o trecho visível e o próximo (caso de borda de milhares de mensagens), e o `seq` dá a mesma posição ao servidor e ao aparelho.
- **Alternativas:** abrir sempre no fim e rolar até a não lida, recusado porque exigiria carregar todas as não lidas; `FlatList` invertida, recusada porque inverte também a lógica de topo e fim já escrita na SPEC-024 e o `maintainVisibleContentPosition` resolve a entrada acima.

## R7. Expurgo diário dos 5 anos (T8, ADR-059)

- **Decisão:** rotina `chat-message-purge` (`python -m chat_api.jobs.purge_expired_messages`), uma passagem por execução, agendada uma vez por dia por quem executa, como a reconciliação.
  - **Prazo:** `CHAT_MESSAGE_RETENTION_MONTHS`, padrão 60 (5 anos, ADR-059, item 1), inteiro maior ou igual a 1; valor ausente usa o padrão, e valor inválido impede a rotina de começar, sem apagar nada. O corte é `now() - make_interval(months => N)`, sobre `messages.created_at`.
  - **Lotes:** `DELETE` em lotes de `CHAT_MESSAGE_PURGE_BATCH_SIZE` (padrão 500), cada lote na sua transação, escolhidos por `created_at < corte ORDER BY created_at LIMIT n FOR UPDATE SKIP LOCKED`, até não sobrar nenhuma. Duas execuções ao mesmo tempo não disputam as mesmas linhas. Índice novo `ix_messages_created_at`.
  - **O que sai junto (ADR-059, item 3):** toda tabela de outra spec ligada a uma mensagem tem chave estrangeira para `messages.id` com `ON DELETE CASCADE`, ou `ON DELETE SET NULL` quando o dado fica sem a citação (a resposta da SPEC-030). O que precisa de ação fora do banco do Chat usa o **ponto de extensão** `MessagePurgeExtension`: um protocolo com `before_delete(repos, message_ids)`, chamado na transação do lote, antes do `DELETE`. A SPEC-026 cria o protocolo e a lista de extensões registradas na montagem da rotina, vazia. A SPEC-029 registra a dela, que copia os `fileId` dos anexos do lote para a lista de desvínculos pendentes do ADR-059, item 4, e chama `unlinkFile` depois do commit. A tabela de anexos e a lista de desvínculos são da SPEC-029.
  - **Registro (ADR-059, item 7):** uma linha JSON por execução, na categoria "Log técnico" do ADR-008, com o corte, o prazo em meses, a quantidade apagada, a de lotes e a duração, sem identificar mensagens nem conversas. Código de saída 1 se um lote falhar; o que sobrou sai na execução seguinte.
  - **Nada mais muda:** conversas, períodos de participação e histórico funcional ficam; `last_seq` não volta; a lista e o detalhe passam a mostrar a última mensagem que restou.
- **Prazo do SC-003:** uma execução por dia apaga a mensagem até 1 dia depois dos 5 anos, dentro dos 30 dias do SC-003, mesmo com falhas em dias seguidos.
- **Alternativas:** `DELETE` único, recusado pela trava longa numa tabela grande; partição por mês com `DROP PARTITION`, recusada por complexidade sem volume que a justifique (princípio IX); expurgo no Serviço de Arquivos, recusado pelo ADR-059.

## R8. Sem exclusão em massa (FR-005)

- **Decisão:** nada a construir. O contrato não tem operação de exclusão de várias mensagens; o teste de contrato confere que nenhuma operação `DELETE` do Chat recebe uma lista de mensagens nem apaga as mensagens de um autor. A exclusão de uma mensagem é da SPEC-031.

## R9. Contrato WebSocket

- **Decisão:** sem mudança. O expurgo apaga mensagens antigas, que não estão abertas em tempo real, e o aviso de propriedade inativada chega pelo histórico. A pessoa removida deixa de receber eventos pela regra da SPEC-024 (só participantes vigentes).

## R10. Desempenho (SC-001 e SC-002)

- **Decisão:** p95 de `listConversationMessages` abaixo de 300 ms em qualquer modo, com 10.000 mensagens na conversa, medido no teste de integração com dados gerados. A consulta lê primeiro os períodos da pessoa (poucas linhas, índice `(conversation_id, user_id)`), recorta as faixas de `seq` e pede ao banco, pelo índice `(conversation_id, seq)`, `limit + 1` linhas em cada direção. Aberta pela lista, a conversa já tem `viewer.lastReadSeq` e `hasUnread` do item, e as chamadas a `getConversation` e a `listConversationMessages` saem em paralelo; aberta por outro caminho (push, busca, link), `getConversation` vem antes.
