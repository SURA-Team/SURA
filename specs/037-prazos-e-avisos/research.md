# Pesquisa: Prazos e avisos

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md)

Cada item traz a decisão do [plano](plan.md), o motivo, as alternativas e como desfazer. São propostas do Tech Lead no modo direto (2026-12-18), listadas para veto.

## D1. O `tasks-api` só publica, não guarda aviso

**Decisão:** o `tasks-api` não tem tabela de avisos, de lido nem de texto. Ele publica eventos em `publishNotifications` (ADR-031, token de serviço), e o Serviço de Notificações guarda o aviso, o lido, o contador e o push.

**Motivo:** a DEC-110 q1 manda os avisos desta spec pelo caminho único da SPEC-040, e a SPEC-040 já devolve o contador por item (`unreadItemCount`) e a lista de itens com novidade (`listUnreadNotificationItems`) para o módulo `tasks`. Guardar outro estado de lido em Tarefas dividiria o "visto" entre dois serviços (SPEC-040, D11).

**Alternativas:** tabela de avisos no `tasks-api`, como o ADR-061 (itens 5 e 6) descrevia antes da SPEC-040. Ela duplicaria a central. O PR #216 ajusta o ADR-061 para o aviso morar no Serviço de Notificações.

**Como desfazer:** criar a tabela em Tarefas e um destino próprio; o contrato teria de ganhar operações.

## D2. Oito tipos, sem `params`

**Decisão:** `tasks.taskAssigned`, `tasks.taskCompleted`, `tasks.taskReturned`, `tasks.taskReassigned`, `tasks.dueDateChanged`, `tasks.dueEve`, `tasks.dueToday` e `tasks.taskOverdue`. Todos entram na central, têm `itemId` igual ao identificador da tarefa e não aceitam `params`.

**Motivo:** o aviso guarda o mínimo (ADR-061, item 5; FR-007). O motivo da devolução aparece ao abrir a tarefa (cenário 2.3), por isso não vai no aviso.

**Alternativas:** `params` com título ou motivo. Foram descartados pelo FR-007 e pelo SC-003.

**Como desfazer:** acrescentar `params` opcionais ao tipo, no catálogo e no contrato (SC-005 da SPEC-040).

## D3. Avisos de mudança pelo outbox

**Decisão:** o caso de uso grava o pedido em `notification_outbox` na mesma transação da alteração e, depois do commit, tenta publicar na hora; a rotina `publish_notifications` repete a cada 30 segundos o que não foi aceito, com espera de 5 segundos a 5 minutos, e apaga o pedido com mais de 30 dias. O cliente é o `sura_common.notifications`.

**Ajuste da revisão de código (2026-12-19):**

- O aviso de prazo é conferido de novo com a tarefa antes de cada tentativa e é apagado sem sair quando ela foi concluída, devolvida, excluída, passada a outra pessoa ou ganhou outro prazo, ou quando o horário passou da tolerância de D7. Sem isso, um pedido à espera do Serviço de Notificações sairia contra o FR-002, o FR-003 e o SC-004. O aviso de mudança conta um fato que já aconteceu e continua sendo repetido.
- Na requisição, a publicação na hora acontece depois da resposta (`BackgroundTasks`, como no `chat-api`), para quem agiu não esperar o Serviço de Notificações. Na reconciliação, os avisos da passagem saem juntos, no fim.

**Motivo:** é o padrão da SPEC-040 (D3). Sem mensageria, a queda entre o commit e a chamada perderia o aviso. A publicação imediata atende o SC-002 (10 segundos).

**Alternativas:** publicar direto, sem tabela. Foi descartada porque a falha do Serviço de Notificações perderia o aviso ou desfaria a ação do usuário.

**Como desfazer:** publicar direto e apagar a tabela.

## D4. Aviso de prazo pelo estado vigente

**Decisão:** a rotina `publish_deadline_notices` roda a cada 60 segundos. Ela reserva as tarefas candidatas (abertas, com responsável e prazo, que ainda têm etapa a avisar), calcula a etapa devida de cada uma (D6 e D7), grava o evento no outbox e avança a etapa, tudo na mesma transação. Depois publica pelo mesmo caminho de D3.

**Motivo:** o prazo, o responsável e o status mudam o tempo todo. Avisos agendados por tarefa precisariam ser cancelados em cada mudança; ler o estado a cada passagem cumpre sozinho o FR-002 (concluída, devolvida e sem prazo não avisam) e o FR-003 (o prazo vigente vale). O SC-001 (5 minutos) tem folga com 60 segundos.

**Alternativas:** fila de mensagens agendadas ou um agendador externo. Seriam peças novas, contra o princípio IX.

**Como desfazer:** trocar a rotina por agendamento por tarefa, mantendo o domínio de D6.

## D5. Âncora dos avisos

**Decisão:** `tasks.notice_anchor_at` recebe o instante atual quando a tarefa nasce, quando o prazo muda, quando ela é reaberta e quando muda o responsável (atribuição, troca e transferência da reconciliação). Só saem avisos de prazo com horário depois da âncora.

**Motivo:** cobre os casos de borda do `spec.md` sem consulta extra: a tarefa criada às 10h com prazo para amanhã perde a véspera das 9h; a criada com prazo no passado não tem aviso de atraso; a reaberta com prazo futuro volta a avisar (cenário 1.9). Para as tarefas que já existem, a migração usa o instante dela, para não gerar aviso retroativo.

**Alternativas:** usar `created_at` e `updated_at`. `updated_at` muda com a edição do título, o que apagaria avisos sem motivo.

**Como desfazer:** voltar a calcular a partir de `created_at`.

## D6. Etapas, horários e fuso

**Decisão:** três etapas, calculadas no fuso `TASKS_TIME_ZONE` (padrão `America/Sao_Paulo`), com o prazo gravado como data e hora local (SPEC-035, D7):

| Etapa | Tipo | Horário previsto |
| --- | --- | --- |
| 1 | `tasks.dueEve` | 9h do dia anterior ao prazo |
| 2 | `tasks.dueToday` | 9h do dia do prazo, se não há hora; a hora do prazo menos 1 hora, se há |
| 3 | `tasks.taskOverdue` | A hora do prazo, se há; 9h do dia seguinte ao prazo, se não há |

**Motivo:** os horários são os da decisão da PO de 2026-12-02. O fuso por propriedade pedido no `spec.md` não existe em Estrutura Organizacional: a SPEC-035 (D7) deixou a origem do fuso para esta spec. Acrescentar o campo mudaria o contrato e a tela de propriedades, que são da UX/UI e da PO; por isso o padrão provisório é o fuso único, e a pendência P1 vai à PO. A hora do atraso sem hora também é pendência (P2): a leitura literal ("quando o prazo vence") cai à meia-noite, e a recomendação é 9h.

**Alternativas:** guardar o fuso em `properties` do `org-api`. Fica para uma spec de continuação.

**Como desfazer:** as horas e o fuso são constantes e variável de ambiente em `domain/deadline_notices.py`; mudar a regra é mudar a função.

## D7. Etapa gravada e tolerância

**Decisão:** `tasks.deadline_notice_stage` (0 a 3) guarda a última etapa tratada para a âncora atual e volta a 0 quando a âncora muda. A cada passagem, as etapas maiores que a gravada cujo horário já chegou são candidatas; a rotina envia só a mais avançada que tenha horário depois da âncora e no máximo 2 horas atrás, e grava a mais avançada das candidatas, enviada ou não.

**Motivo:** uma queda da rotina não manda "véspera" depois do "atraso". O horário que passou há mais de 2 horas não sai atrasado, como o `spec.md` pede, e a tarefa deixa a busca. O push de um evento processado mais de 15 minutos depois do `occurredAt` não sai (SPEC-040), e o aviso fica só na central.

**Alternativas:** um livro de avisos enviados por tarefa e etapa. Seria mais uma tabela para o mesmo efeito.

**Como desfazer:** trocar a coluna por uma tabela de avisos enviados.

## D8. Chave do evento e hora do fato

**Decisão:** o aviso de prazo usa a chave `{tarefa}:{tipo}:{âncora em segundos}`; o de mudança, `{tarefa}:{tipo}:{versão da tarefa}`. `occurredAt` é o horário previsto no aviso de prazo e o instante da alteração no de mudança.

**Motivo:** a repetição do mesmo pedido volta `duplicate` e não gera outro aviso nem outro push (contrato de Notificações). A versão da tarefa (SPEC-036, D4) soma 1 a cada alteração e distingue duas mudanças seguidas.

**Como desfazer:** trocar o formato da chave; o contrato só exige unicidade no módulo.

## D9. Quem recebe

**Decisão:** o aviso de prazo vai ao responsável no instante da passagem. O de mudança segue a tabela do `spec.md` (história 2). O que a pessoa fez ela mesma não vira aviso: o `tasks-api` não enfileira quando o destinatário é o próprio autor, e o Serviço de Notificações também descarta (FR-005 e FR-006 da SPEC-040).

**Motivo:** o lembrete tem o criador como responsável, e a tarefa transferida volta ao criador (SPEC-035, DEC-024); nos dois casos, `assignee_id` é a resposta. A devolvida tem `assignee_id` nulo, e os avisos de prazo param (caso de borda do `spec.md`).

**Como desfazer:** trocar a regra em `domain/task_notices.py`.

## D10. Agrupamento

**Decisão:** o aviso de prazo leva `groupKey = {tipo}:{horário previsto em UTC}`. Todas as tarefas do mesmo tipo e horário do mesmo destinatário saem no mesmo push (TAR 37.03). Os avisos de mudança usam o grupo padrão (tipo com item).

**Motivo:** o agrupamento é do Serviço de Notificações (SPEC-040, D7); basta a chave igual. A rotina publica os eventos de uma passagem no mesmo lote.

**Como desfazer:** tirar a chave.

## D11. Textos dos avisos

**Decisão:** o catálogo traz os textos do TAR 37.10, conferidos na T035. Onde o frame pede um dado que o aviso não leva (a hora do prazo, D2) ou não desenha o caso, o texto fica como abaixo, com o pedido à UX/UI na descrição do PR:

| Tipo | Título do push | Texto do push | Resumo na central |
| --- | --- | --- | --- |
| `tasks.taskAssigned` | "{autor} te enviou uma tarefa"; sem autor, "Nova tarefa" | "Toque para ver os detalhes." | "{autor} te enviou uma tarefa."; sem autor, "Uma tarefa foi passada para você." |
| `tasks.taskCompleted` | "{autor} concluiu uma tarefa"; sem autor, "Tarefa concluída" | "Uma tarefa que você enviou foi concluída." | "{autor} concluiu uma tarefa que você enviou."; sem autor, o texto do push |
| `tasks.taskReturned` | "{autor} devolveu uma tarefa"; sem autor, "Tarefa devolvida" | "Toque para ver o motivo." | "{autor} devolveu uma tarefa que você enviou."; sem autor, "Uma tarefa que você enviou foi devolvida." |
| `tasks.taskReassigned` | "{autor} passou uma tarefa para outra pessoa"; sem autor, "Tarefa passada a outra pessoa" | "Essa tarefa não está mais com você." | "{autor} passou uma tarefa sua para outra pessoa."; sem autor, "Uma tarefa sua foi passada para outra pessoa." |
| `tasks.dueDateChanged` | "{autor} mudou o prazo de uma tarefa"; sem autor, "Prazo alterado" | "Toque para ver o novo prazo." | "{autor} mudou o prazo de uma tarefa sua."; sem autor, "O prazo de uma tarefa sua mudou." |
| `tasks.dueEve` | "Prazo amanhã"; agrupado, "{n} tarefas com prazo amanhã" | "Você tem uma tarefa com prazo para amanhã."; agrupado, "Toque para ver em Minhas tarefas." | O texto do push de um aviso |
| `tasks.dueToday` | "Prazo hoje"; agrupado, "{n} tarefas com prazo hoje" | "Uma tarefa sua vence hoje."; agrupado, como o anterior | O texto do push de um aviso |
| `tasks.taskOverdue` | "Tarefa atrasada"; agrupado, "{n} tarefas atrasadas" | "O prazo de uma tarefa sua venceu."; agrupado, como o anterior | O texto do push de um aviso |

**Motivo:** o `spec.md` dá só o exemplo "Fulano te enviou uma tarefa" e manda os textos para o TAR 37.10. Os textos provisórios deste plano foram trocados pelos do frame na conferência. Nenhum texto leva título nem descrição (FR-007).

**Como desfazer:** editar as entradas do catálogo; nenhuma outra peça depende do texto.

## D12. Toque no push e tarefa indisponível

**Decisão:** o destino é `taskDetail` com `taskId`. O aplicativo confere com `getTask` e abre a tela de item indisponível quando recebe 403 ou 404; sem conexão, abre o detalhe, que mostra os últimos dados ou pede internet (TAR 37.06).

**Motivo:** é o mesmo caminho dos arquivos (SPEC-040, D12) e mantém a regra de quem vê no servidor (FR-008). O antigo responsável de uma tarefa trocada recebe 404 e vê a tela de indisponível (cenário 2.4).

**Alternativa:** uma tela própria para o TAR 37.05. Depende da UX/UI (pendência).

**Como desfazer:** trocar a rota de destino.

## D13. Contador, marca de novo e lido

**Decisão:** o contador da entrada de Minhas tarefas é o `unreadItemCount` do módulo `tasks` do resumo de Notificações. A marca de novo vem de `listUnreadNotificationItems(module=tasks)`. O detalhe da tarefa usa `useOpenNotificationItem("tasks", [id])`, que marca os avisos da tarefa como lidos em todos os aparelhos (cenário 3.4). A tela de indisponível faz o mesmo com a tarefa que a pessoa não vê mais, para o contador não ficar com um item que a lista não mostra.

**Motivo:** a SPEC-040 já entrega os três. O limite de 500 itens de `listUnreadNotificationItems` cobre a meta de 200 tarefas abertas por pessoa (SC-001 da SPEC-036).

**Como desfazer:** guardar a marca em Tarefas, o que duplicaria o lido.

## D14. Contador por bloco fora do MVP

**Decisão:** o contador de novidades em cada bloco (Recebidas e Enviadas) dos TAR 37.09 e 37.10 não entra. Pendência P3 da PO, com a recomendação de deixar fora.

**Motivo:** nenhum requisito o pede (nota do `spec.md`).

**Como desfazer:** somar `listUnreadNotificationItems` por bloco no aplicativo, sem mudar o servidor.

## D15 e D16. Sem permissão nova e sem silêncio

**Decisão:** nenhuma permissão nova: cada colaborador vê só os avisos dele (SPEC-040, D2). O silêncio do Chat não vale: o `notifications-api` não conhece conversa, e o Serviço de Chat é quem decide silenciar o que publica (FR-009).

**Como desfazer:** não se aplica.

## D17. Logs

**Decisão:** a rotina escreve uma linha JSON por passagem, com as contagens por tipo (enviados, adiados, descartados por tolerância), a duração e a correlação. Nada de título, descrição nem nome.

**Motivo:** princípios IV e V. O erro de publicação traz só o código, como no `sura_common.notifications`.
