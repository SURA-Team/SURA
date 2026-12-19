# Contratos da SPEC-037

Esta pasta não substitui os contratos oficiais de [`docs/04-contratos/`](../../../docs/04-contratos/openapi/) (constituição, II). Ela resume o que muda e lista os casos de teste por cenário de aceite.

## Contrato de Notificações, alterado nesta branch

Arquivo: [`notificacoes.openapi.yaml`](../../../docs/04-contratos/openapi/notificacoes.openapi.yaml). Alterado em 2026-12-18, antes do código, sobre o contrato da SPEC-040. Só acrescenta valores e texto: nenhuma rota, campo ou código muda, e a versão `0.1.0` fica.

| Onde | O que muda |
| --- | --- |
| `NotificationType` | Oito valores: `tasks.taskAssigned`, `tasks.taskCompleted`, `tasks.taskReturned`, `tasks.taskReassigned`, `tasks.dueDateChanged`, `tasks.dueEve`, `tasks.dueToday` e `tasks.taskOverdue`, com as linhas da tabela e a tabela de quem recebe |
| `NotificationScreen` | Valor `taskDetail` |
| `NotificationTarget.params` | `taskId` em `taskDetail` |

`publishNotifications` já aceita o consumidor `gerenciamento-de-tarefas` e o módulo `tasks`. `getNotificationUnreadSummary` e `listUnreadNotificationItems` já devolvem o contador e os itens por módulo.

## Contrato de Gerenciamento de Tarefas: sem mudança

Nenhuma rota, campo ou código novo. O toque no aviso usa `getTask`, que já devolve 404 a quem não vê a tarefa (SPEC-035).

## Casos de teste por cenário

Os testes automatizados ficam em `tests/unit`, `tests/contract` e `tests/integration` de cada serviço, e `__tests__` no aplicativo. O relógio é injetado nos testes de prazo.

### História 1: avisos de prazo

| Cenário | Caso | Camada |
| --- | --- | --- |
| 1.1 | Prazo amanhã, 9h de hoje: a rotina grava `tasks.dueEve` para o responsável | `tasks-api` integração |
| 1.2 | Prazo hoje sem hora, 9h: grava `tasks.dueToday` | unitário (domínio) |
| 1.3 | Prazo hoje às 15h, 14h: grava `tasks.dueToday` | unitário (domínio) |
| 1.4 | Prazo vencido sem concluir: grava `tasks.taskOverdue` uma vez; a segunda passagem não repete | integração |
| 1.5 | Lembrete com prazo: os três avisos vão a quem criou, que é o responsável | integração |
| 1.6 | Concluída antes do horário: nenhum evento | integração |
| 1.7 | Prazo mudado: a âncora e a etapa reiniciam; só o prazo novo avisa | unitário e integração |
| 1.8 | Sem prazo: nenhum evento | integração |
| 1.9 | Reaberta com prazo futuro: a âncora reinicia e os avisos futuros saem | integração |
| Borda | Horário já passado na criação, prazo no passado, devolvida e tolerância de 2 horas | unitário (domínio) |
| SC-001 | Aviso de prazo publicado na passagem seguinte ao horário (relógio injetado) | integração |

### História 2: avisos do que muda

| Cenário | Caso | Camada |
| --- | --- | --- |
| 2.1 | Atribuição, inclusive a passada ao gestor pela reconciliação (sem `actorId`) | integração |
| 2.2 | Conclusão avisa quem criou | integração |
| 2.3 | Devolução avisa quem criou, sem o motivo no evento | integração e contrato |
| 2.4 | Troca de responsável avisa o antigo; o `getTask` dele devolve 404 | integração |
| 2.5 | Mudança de prazo avisa o responsável | integração |
| 2.6 | Autor igual ao destinatário: nenhum pedido no outbox | unitário |
| 2.7 | Reabertura e edição de título ou descrição: nenhum pedido | unitário |
| SC-002 | Publicação logo depois do commit; o pedido sai do outbox | integração |
| D3 | Serviço de Notificações fora do ar: a ação conclui, o pedido fica e é repetido | integração |

### História 3: onde aparecem

| Cenário | Caso | Camada |
| --- | --- | --- |
| 3.1 | O push dos oito tipos não traz título nem descrição (SC-003) | `notifications-api` contrato |
| 3.2 | Toque abre o detalhe; sem acesso, abre o indisponível; sem internet, os últimos dados | aplicativo |
| 3.3 | Entrada de Minhas tarefas com o contador e itens com a marca de novo | aplicativo |
| 3.4 | Abrir o detalhe marca os avisos da tarefa como lidos | aplicativo |
| 3.5 | O silêncio de conversa não existe para tarefas | `notifications-api` unitário |
| 3.6 | Inativado ou sessão encerrada: sem push (SPEC-040) | `notifications-api` integração |
| FR-009 | Nenhum tipo `tasks.*` aceita `params` | `notifications-api` contrato |
