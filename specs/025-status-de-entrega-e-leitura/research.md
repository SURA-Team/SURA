# Pesquisa: Status de envio, entrega e leitura

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

As decisões de produto estão na spec e na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): DEC-006 q1, DEC-015 q6, DEC-053 q1 e DEC-054 q1 e q2. As decisões técnicas que vieram do mapa de contrato do Chat (T2 a T5) estão no [plano](plan.md#decisões-do-tech-lead), com motivo e como desfazer. Aqui ficam o desenho e as alternativas.

A spec cresce sobre a [SPEC-024 — Envio e recebimento de mensagens em tempo real](../024-mensagens-em-tempo-real/spec.md), ainda em PR, empilhada nesta branch (ADR-039, item 3): `messages`, `seq`, `last_read_seq`, `markConversationRead`, o registro das conexões na memória da instância e o aviso entre instâncias pelo `NOTIFY` do PostgreSQL ([pesquisa da SPEC-024, R2, R5 e R9](../024-mensagens-em-tempo-real/research.md)).

Fica um ponto em aberto, a **DEC-085** (pendente): `[NEEDS CLARIFICATION: DEC-085 q1/q2]`, tratado em [R10](#r10-dec-085-contagem-no-resumo-e-quem-ainda-não-recebeu).

## R1. Confirmação de entrega pelo WebSocket

- **Decisão (T4):** o aparelho confirma cada mensagem recebida pelo próprio WebSocket, com a mensagem `{ "action": "confirmDelivery", "messageId": "<id>" }`, uma operação `receive` nova no [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml). Ele a envia ao receber um `message.created` de outro autor, em qualquer conversa, com a conversa aberta ou não. O servidor não responde.
- **O que o servidor faz:** lê a mensagem, confere que quem confirma (o usuário da conexão) participa hoje da conversa, que a conversa não é canal, que a mensagem é de outro autor e posterior à entrada dele (DEC-017 q3), e grava a entrega no recibo daquela mensagem ([R4](#r4-recibos-em-tabela-própria)). Confirmação inválida, repetida ou de mensagem que a pessoa não vê é ignorada, sem erro e sem fechar a conexão, com log de depuração sem o identificador completo.
- **Em sequência, na própria conexão:** a confirmação é tratada no mesmo laço que responde o `ping`, uma de cada vez, sem fila. Um aparelho que mande confirmações demais só atrasa a própria conexão, sem pressionar as demais.
- **Por mensagem, e não "até o seq N":** a entrega pela conexão é de no máximo uma vez (ADR-043, item 7). Se um evento se perdeu, "até N" marcaria como entregue a mensagem que não chegou. A confirmação por mensagem só afirma o que chegou.
- **Motivo:** uma chamada REST disparada por um evento que chega renovaria a janela de inatividade da sessão (ADR-005; ADR-043, item 4). A mensagem pelo WebSocket não passa pela Auth API e não renova a sessão, como o `ping`.
- **Alternativas:** rota REST de confirmação, recusada pelo ADR-005 (é o "Como desfazer" da T4); confirmação "até o seq N", recusada acima; confirmação em lote com vários identificadores, adiada: a primeira versão manda uma por mensagem e só ganha lote se a medição do SC-001 mostrar necessidade.

## R2. Entrega implícita ao buscar

- **Decisão (T4):** quando o servidor devolve ao colaborador uma resposta que já traz as mensagens de uma conversa, ou a posição da última, ele grava a entrega dessas mensagens para esse colaborador, sem o aparelho confirmar:
  - `listConversationMessages`: até o maior `seq` devolvido;
  - `listConversations` e `getConversation`: até o `lastSeq` de cada conversa devolvida;
  - `listConversationRequests`, da SPEC-023: até a última mensagem da solicitação devolvida. Essa parte espera o merge do #160.
- **Por que a lista conta:** o teste independente da história 1 é "ele abre o aplicativo, conferir entregue". Ao abrir, o aparelho chama `listConversations` e conecta o WebSocket, mas não recebe `message.created` das mensagens antigas; sem a lista contar, a mensagem só passaria a entregue quando ele abrisse a conversa, que já a marca como lida. Ver a conversa na lista, com a prévia e a marca de não lida, é a mensagem ter chegado ao aparelho.
- **Como:** a gravação usa a marca `delivered_seq` da participação ([R4](#r4-recibos-em-tabela-própria)), para tocar só as mensagens acima dela, numa transação curta, depois da leitura. Falha na gravação não falha a consulta: o log `chat_receipts_failed` registra, e a entrega fica para a próxima busca ou confirmação.
- **Push não conta:** o push da SPEC-028 não traz o texto (DEC-006 q2) e não tem confirmação. Com o aplicativo fechado, a mensagem fica "enviada", como pede o teste independente.
- **Alternativa:** só `listConversationMessages` conta, recusada porque não cumpre o teste independente.

## R3. Leitura pela marca de leitura da SPEC-024

- **Decisão:** a leitura é gravada quando o `last_read_seq` do colaborador avança, de `antigo` para `novo` (FR-006). As mensagens de outros autores com `seq` nesse intervalo, posteriores à entrada dele, recebem `read_at` agora e, se ainda não tinham, `delivered_at` igual ao `read_at`. Isso acontece nos dois caminhos que avançam a marca na SPEC-024:
  - `markConversationRead`, chamado pelo aparelho ao abrir a conversa e quando aparece nela uma mensagem nova, só com interação (pesquisa da SPEC-024, R9; ADR-043, item 4);
  - `sendMessage`, que avança a marca do autor até a própria mensagem: quem responde viu o que estava acima.
- **Todas de uma vez (cenário 1.5):** um avanço grava todas as mensagens do intervalo numa instrução só.
- **"Aparece na tela":** o aparelho manda como `lastReadSeq` o maior `seq` visível na conversa aberta, como a SPEC-024 já faz. Ler a última visível conta como ler as de cima, que a conversa mostra antes.
- **Lida em um aparelho conta para todos:** o recibo é por colaborador, não por aparelho (caso de borda).
- **Canais:** nenhum recibo é gravado (FR-004, DEC-006 q1). O `last_read_seq` continua servindo a `hasUnread`.
- **Alternativa:** uma operação nova "mensagens vistas", com os identificadores exatos que passaram pela tela, recusada: duplicaria `markConversationRead`, mais uma chamada disparada por evento, sem ganho para o autor.

## R4. Recibos em tabela própria

- **Decisão (T5):** tabela `message_receipts`, uma linha por mensagem e destinatário, criada na primeira entrega, com `delivered_at` e `read_at` ([modelo de dados](data-model.md)). Só em conversa 1 pra 1 e grupo. A chave estrangeira para `messages` tem `ON DELETE CASCADE`: o expurgo apaga o recibo com a mensagem, na mesma transação (ADR-059, item 3, no PR #206).
- **Marca `delivered_seq` na participação:** a entrega implícita ([R2](#r2-entrega-implícita-ao-buscar)) e a leitura ([R3](#r3-leitura-pela-marca-de-leitura-da-spec-024)) avançam uma marca `delivered_seq` em `conversation_participants`, ao lado do `last_read_seq` da SPEC-024. Com ela, a lista de conversas só olha as conversas em que `last_seq > delivered_seq` e só as mensagens acima da marca, sem varrer o histórico a cada abertura. A confirmação pelo WebSocket ([R1](#r1-confirmação-de-entrega-pelo-websocket)) grava a linha da mensagem sem mexer na marca, porque não garante que as anteriores chegaram.
- **Linhas criadas na entrega, não no envio:** o envio no grupo não grava uma linha por participante; a linha nasce quando a mensagem chega. "Ainda não recebeu" é a ausência de linha para um participante do envio.
- **Alternativas:** colunas em `messages` (recusada na T5: não cabe a leitura por participante do grupo); só as marcas `delivered_seq` e `last_read_seq`, sem tabela (recusada: não dão o "quando" por mensagem que o CHAT 25.05 mostra); uma linha por participante já no envio (recusada: grava linhas que talvez nunca mudem e pesa no envio do grupo).

## R5. Status resumido e quem conta

- **Participantes do envio:** para a mensagem `m` do autor `a`, os participantes com um período de participação que cobre `m.created_at` (`joined_at <= m.created_at` e `left_at` nulo ou posterior), menos `a`. Quem entrou depois não aparece (cenário 2.5; DEC-017 q3).
- **Quem conta para o resumo (DEC-053 q1):** os participantes do envio cujo período que cobre `m.created_at` continua aberto. Quem saiu deixa de contar e segue em "Informações da mensagem" com a data da saída. Quem saiu e voltou conta como quem saiu: o período novo começa depois da mensagem e não a vê (DEC-017 q3).
- **Cálculo (FR-002, FR-008, cenário 2.4):**
  - `read`, quando todos os que contam têm `read_at`;
  - `delivered`, quando todos os que contam têm `delivered_at`;
  - `sent`, nos demais casos, inclusive quando ninguém mais conta.
- **Quem vê:** o campo `deliveryStatus` de `Message` só vem para o autor, na conversa 1 pra 1 e no grupo. Para os demais e nos canais, fica ausente (FR-004, FR-007). Na resposta de `sendMessage` e no `message.created` às outras conexões do autor, vale `sent`.
- **Onde é calculado:** numa consulta agregada por página de mensagens, só para as mensagens do próprio colaborador, em `listConversationMessages`, e por mensagem em "Informações da mensagem" e no evento de recibo. Não é gravado.
- **Alternativa:** guardar o resumo em `messages`, recusada: teria de ser recalculado a cada saída do grupo (DEC-053 q1), e a T5 deixou `messages` sem coluna nova.

## R6. Leitura escondida em Solicitações

- **Decisão (T5, DEC-015 q6):** na conversa 1 pra 1 em que quem recebe ainda não aceitou (`request_status` diferente de `accepted`, da SPEC-023), a leitura não é gravada: só a entrega. O `last_read_seq` continua avançando, como a SPEC-023 prevê ([pesquisa da SPEC-023, R11](../023-solicitacoes-e-perfil-restrito/research.md#r11-push-e-entregue-enquanto-está-em-solicitações)).
- **No aceite:** um gancho no caso de uso de aceite da SPEC-023, e na transição para `accepted` pelo envio da resposta, grava `read_at` com a hora do aceite nas mensagens do colega com `seq` até o `last_read_seq` de quem aceitou e emite o evento de recibo ao autor. É o cenário 3.3: "inclusive nas mensagens anteriores ao aceite que já estavam na tela".
- **Por que não gravar escondido:** a hora da leitura antes do aceite não seria mostrada nunca, e guardar um dado que não serve contraria a minimização da LGPD. A hora do aceite é quando quem recebe decidiu responder.
- **O que o autor vê (CHAT 25.09):** para o aviso "a leitura aparece depois que <nome> aceitar a conversa", o autor precisa saber que o colega ainda não aceitou, e o `viewer.requestStatus` da SPEC-023 só traz o estado do próprio colaborador. Por isso `ConversationViewer` ganha o campo opcional `awaitingCounterpartAcceptance`, verdadeiro enquanto o `request_status` do colega não é `accepted`. Ele não diz se o colega arquivou ou excluiu (DEC-015 q3: quem enviou não é avisado dessas ações).
- **Até o merge do #160:** a SPEC-023 não está no código. Esta spec define a porta `RequestStatusReader` e um adaptador que responde "aceita" enquanto a coluna não existe; os testes do FR-005 e dos cenários 3.2 e 3.3 usam um adaptador falso com o estado da SPEC-023. A ligação real (o adaptador sobre `request_status` e o gancho no aceite) espera o merge do #160; quem fizer o segundo merge liga as duas, como na pesquisa da SPEC-024, R11.

## R7. Evento de recibo só ao autor

- **Decisão (T2):** evento novo `receipt.updated` no Contrato WebSocket do Chat, enviado só às conexões do autor das mensagens afetadas. Não usa o `message.updated` genérico da SPEC-031, porque o público é outro: os demais participantes não podem saber quem leu (FR-007).
- **Conteúdo:** `conversationId`, `recipientId` (quem recebeu ou leu) e `items`, com até 100 mensagens do mesmo autor, cada uma com `messageId`, `seq`, `deliveryStatus` (o resumo novo) e `deliveredAt` e `readAt` do destinatário. Mais de 100 viram vários eventos.
- **Entre instâncias:** a gravação dos recibos manda, na mesma transação, o aviso `receipts` no canal `chat_realtime` da SPEC-024, só com identificadores: `conversationId`, `recipientId`, `fromSeq`, `toSeq` e a correlação. Cada instância que tem conexões abertas de autores de mensagens nesse intervalo lê os recibos, calcula o resumo e entrega. A instância sem conexão de nenhum autor não consulta nada.
- **Sem aviso quando nada mudou:** a confirmação repetida e a busca que não avança a marca não mandam aviso.
- **Atualização em "Informações da mensagem" (cenário 2.2):** a tela aberta aplica o evento à linha de `recipientId`.
- **Alternativas:** `message.updated` com a `Message` completa, recusado pelo público (T2); um evento por mensagem, recusado: a abertura de uma conversa com 50 não lidas mandaria 50 eventos.

## R8. Informações da mensagem

- **Decisão:** operação nova `getMessageInfo` (`GET /chat/conversations/{conversationId}/messages/{messageId}/info`), na tag Mensagens. Devolve o resumo e a lista dos participantes do envio ([R5](#r5-status-resumido-e-quem-conta)), cada um com `profile` (`ChatProfile`), `deliveredAt`, `readAt` e `leftAt`, este só para quem saiu. O aplicativo monta as seções "Lida por" e "Entregue a" (CHAT 25.05) a partir da lista; a seção de quem ainda não recebeu espera a DEC-085 q2 ([R10](#r10-dec-085-contagem-no-resumo-e-quem-ainda-não-recebeu)).
- **Ordem:** lidos, do mais recente ao mais antigo; depois entregues, do mais recente ao mais antigo; depois os sem entrega, por nome.
- **Recusas:**
  - conversa inexistente ou de que a pessoa não participa hoje: 404 `CONVERSATION_NOT_FOUND`, como as demais (ADR-019);
  - mensagem inexistente, de outra conversa ou anterior à entrada da pessoa: 404 `MESSAGE_NOT_FOUND`, código novo;
  - quem não é o autor (cenário 2.3, FR-007) e mensagem de canal (cenário 3.1, FR-004): 409 `CONVERSATION_ACTION_NOT_ALLOWED`, o mesmo código de "gerenciar um grupo sem ser o dono", porque a pessoa vê a mensagem mas a conversa não admite a ação para ela. Não é falta de permissão do ADR-007, então não é 403.
- **1 pra 1:** o servidor aceita o pedido do autor também na conversa 1 pra 1, que tem uma pessoa só na lista. O aplicativo só oferece "Informações da mensagem" no grupo, como o CHAT 25.07 ("aparece só nas suas mensagens em grupos").
- **Sem paginação:** não há limite de participantes por grupo (spec da SPEC-022), mas a lista é a de quem estava no grupo no envio. Uma consulta pela chave da mensagem e a resolução dos perfis em lote, com o cache da SPEC-022, cumprem o SC-003 (50 participantes em até 2 segundos). Se a medição mostrar grupos maiores fora da meta, a paginação entra como campo opcional.
- **Perfis:** sem o Serviço de Usuários, 503 `SERVICE_UNAVAILABLE`, como `listConversationParticipants`; o aplicativo mostra o erro com "Tentar de novo" (CHAT 25.10, DEC-054 q1).
- **Alternativa:** devolver as três seções prontas, recusada: a lista única serve à DEC-085 q2 com qualquer resposta, sem mudar o contrato.

## R9. Sem conexão e reconexão

- **Na conversa (CHAT 25.03):** o status mostrado é o último conhecido. O aviso "sem conexão" da SPEC-024 ganha, nesta tela, o texto do frame sobre os sinais de entrega e leitura. Ao reconectar e ao voltar ao primeiro plano, além da recuperação por `afterSeq` da SPEC-024, o aplicativo recarrega a última página da conversa aberta (`listConversationMessages` sem `afterSeq`), que traz o `deliveryStatus` atualizado. É uma chamada que a recuperação já faz em interação, sem chamada nova disparada por evento.
- **Em "Informações da mensagem" (DEC-054 q2):** com a lista já carregada, ela fica na tela com o aviso (CHAT 25.11) e é buscada de novo ao reconectar; sem lista carregada, aparece o aviso de sem conexão com "Tentar de novo" (CHAT 25.12). Nada fica guardado no aparelho (DEC-017 q4).
- **Confirmações perdidas:** a confirmação que não sai porque a conexão caiu é coberta pela entrega implícita da próxima busca ([R2](#r2-entrega-implícita-ao-buscar)).

## R10. DEC-085: contagem no resumo e quem ainda não recebeu

- **q1 (escopo), `[NEEDS CLARIFICATION: DEC-085 q1]`:** o resumo "Lida por X de Y · toque para ver" do CHAT 25.04. O dado já existe sem mudança de modelo: Y é a quantidade de participantes do envio que continuam no grupo ([R5](#r5-status-resumido-e-quem-conta), DEC-053 q1), e X, quantos deles têm `read_at`. A consulta do resumo já calcula as duas contagens. Se a resposta for sim, entram no contrato os campos opcionais `readCount` e `recipientsCount` em `Message` e no item de `receipt.updated`, só para o autor e só no grupo, e o toque abre "Informações da mensagem". As tarefas que dependem disso estão marcadas no `tasks.md`.
- **q2 (tela), `[NEEDS CLARIFICATION: DEC-085 q2]`:** a seção "Ainda não recebeu". O contrato de `getMessageInfo` já devolve esses participantes, sem `deliveredAt`, qualquer que seja a resposta. Só a tela espera o frame da UX/UI.
- **O que segue sem a DEC-085:** todo o servidor, o contrato, o status no balão e "Informações da mensagem" com "Lida por" e "Entregue a".

## R11. Expurgo, exclusão e o que é da SPEC-031

- **Expurgo (ADR-059, itens 2 e 3, PR #206):** o `ON DELETE CASCADE` de `message_receipts` apaga os recibos com a mensagem, na transação do expurgo da SPEC-026, sem passo próprio nesta spec. A tarefa que confere isso espera o merge do #206.
- **Exclusão pelo autor ou pela moderação (ADR-059, item 5):** é lógica e da SPEC-031. Os recibos ficam até o expurgo, e a SPEC-031 tira o `deliveryStatus` da mensagem apagada e recusa `getMessageInfo` dela, com o estado que ela definir para `Message` (T1).
- **Quem é dono de `Message` (T1):** a SPEC-031. Esta spec só acrescenta o campo opcional `deliveryStatus`.

## R12. Migração

- **Decisão (T3):** uma migração Alembic, com id `chat_s025_recibos`, sobre a ponta da base (`down_revision = "20261202_chat002"`). Quem fizer o segundo merge entre esta spec, a SPEC-023 (`chat003`) e as irmãs refaz o `down_revision`, sem migração de junção de cabeças.
- **Conteúdo:** a tabela `message_receipts` e a coluna `delivered_seq` em `conversation_participants`, preenchida com o `last_read_seq` de cada período. Nenhum recibo é criado para as mensagens que já existem: a SPEC-024 não está em produção, e as mensagens de teste ficam "enviadas" até a próxima busca de quem recebe.

## R13. Aplicativo

- **Status no balão (CHAT 25.01, 25.02, 25.04, 25.08 e 25.09):** o `MessageBubble` da SPEC-024 ganha o indicador de enviada, entregue e lida, pelo `deliveryStatus`, só nas mensagens do próprio colaborador. Em envio e não enviada continuam os estados da SPEC-024 (cenário 1.4). No canal não há indicador. Na conversa em Solicitações para o colega, o aviso do CHAT 25.09 vem de `viewer.awaitingCounterpartAcceptance` ([R6](#r6-leitura-escondida-em-solicitações)), preenchido depois do merge do #160.
- **Cliente em tempo real:** o `realtime-client` da SPEC-024 manda `confirmDelivery` a cada `message.created` de outro autor e repassa `receipt.updated` às telas. O mock da conexão (ADR-021) emite `receipt.updated` e aceita `confirmDelivery`.
- **Ações da mensagem (CHAT 25.07):** o toque longo na mensagem abre a folha de ações. Esta spec cria a folha com uma ação só, "Informações da mensagem", nas mensagens do próprio colaborador em grupos. Reações, respostas e copiar texto entram pelas specs donas (SPEC-030 e SPEC-031) na mesma folha.
- **Informações da mensagem:** rota nova `apps/mobile/src/app/chat/[id]/messages/[messageId]/info.jsx`, com os estados carregando (CHAT 25.06), preenchida (CHAT 25.05), erro (CHAT 25.10) e sem conexão (CHAT 25.11 e 25.12), e o rodapé do frame sobre quem vê as informações.
- **Regra no servidor (princípio VIII):** o aplicativo não calcula o status nem esconde a leitura por conta própria; mostra o que o servidor devolve.

## R14. Auditoria, histórico e logs

- **Auditoria (ADR-008):** entregar e ler não são eventos de auditoria; o recibo é o próprio registro. A recusa de `getMessageInfo` a quem não é o autor é 409, não 403, e não entra na auditoria do acesso negado.
- **Histórico funcional (ADR-029):** nada entra em `conversation_history`.
- **Logs:** `chat_receipts_recorded` (conversa, origem — `confirm`, `fetch`, `read` ou `accept` —, quantidade de mensagens), `chat_receipts_failed` e `chat_realtime_receipts_fanout` (quantidade de conexões e falhas), com a correlação e sem texto nem identificador completo de conexão (princípio V).
