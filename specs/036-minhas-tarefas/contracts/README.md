# Contratos da SPEC-036

Esta pasta não substitui os contratos oficiais de [`docs/04-contratos/`](../../../docs/04-contratos/openapi/) (constituição, II). Ela resume o que muda em cada um e lista os casos de teste por cenário de aceite.

## Contrato de Gerenciamento de Tarefas, versão 0.2.0, nesta branch

Alterado em 2026-12-08, antes do código, sobre a versão 0.1.0 da SPEC-035 (D1). As cinco operações novas estão `APROVADO_NAO_IMPLEMENTADO`; `createTask`, `getTask` e `listAssigneeOptions` já estão `IMPLEMENTADO`, e as respostas de `createTask` e `getTask` ganham os campos da 0.2.0 na T021.

| Operação | Rota | Permissão | Para quê |
| --- | --- | --- | --- |
| `listMyTasks` (nova) | `GET /tasks?box=&section=` | `tasks.tasks.read` | História 1: um bloco de Minhas tarefas, com `dueGroup`, `counts` e paginação (D3) |
| `getTask` (alterada) | `GET /tasks/{taskId}` | `tasks.tasks.read` | História 3: passa a devolver `ETag`, `version`, `returned`, `returnInfo`, `createdBy` e `assignee` (D4 e D10) |
| `updateTask` (nova) | `PATCH /tasks/{taskId}` | `tasks.tasks.update` | História 3: edição e troca de responsável, por quem criou (D6) |
| `deleteTask` (nova) | `DELETE /tasks/{taskId}` | `tasks.tasks.update` | História 5: exclusão do lembrete (D9) |
| `changeTaskStatus` (nova) | `PUT /tasks/{taskId}/status` | `tasks.tasks.update` | História 2: andamento, conclusão e reabertura (D7) |
| `returnTask` (nova) | `POST /tasks/{taskId}/return` | `tasks.tasks.update` | História 4: devolução (D5) |

Também mudam:

- `Task.assigneeId` deixa de ser obrigatório (tarefa devolvida); `returned` e `version` passam a obrigatórios na resposta;
- a permissão `tasks.tasks.update`, na revisão de 2026-12-08 do [ADR-047](../../../docs/02-arquitetura/adrs/ADR-047-quem-atribui-e-quem-ve-tarefas.md) (D2);
- o código `TASK_ACTION_NOT_ALLOWED` (409), na revisão de 2026-12-08 do [ADR-019](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e no [README dos contratos](../../../docs/04-contratos/openapi/README.md) (D8);
- os transversais `PRECONDITION_FAILED` (412) e `PRECONDITION_REQUIRED` (428), já no catálogo, com o `ETag` `"v<version>"` do ADR-017 (D4);
- a razão `empty_update` em `VALIDATION_ERROR`.

Nenhuma mudança é de mão única pela constituição (II): nenhuma operação tem consumidor publicado (D1). Dois campos opcionais entram pelas D22 e D23 do plan.md: `returnedBy` no item da lista e (cargo em `TaskPerson`). As decisões de mão única desta spec estão nas revisões do ADR-047 (permissão) e do ADR-046 (tarefa devolvida com quem criou inativado).

## Outros contratos

| Contrato | Operação | Mudança |
| --- | --- | --- |
| [Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) | `lookupUserDirectory` | Só a descrição, que passa a citar o nome e a foto em Minhas tarefas (D10). O consumidor `gerenciamento-de-tarefas` já entrou na SPEC-035 |
| [Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml) | `issueFileReadUrl` | Nenhuma. O consumidor já entrou na SPEC-035 |

## Casos de teste por cenário

Camadas: **U** unitário, **C** contrato (`TestClient` contra o contrato oficial), **I** integração (PostgreSQL do Compose), **A** aplicativo (Jest e React Native Testing Library), **M** verificação manual, com o resultado na descrição do PR.

### História 1 — Ver o que é meu

| Cenário | Caso | Camadas |
| --- | --- | --- |
| 1.1 | Com lembretes, recebidas e enviadas de três pessoas: cada `box` devolve só os seus itens, sem repetir entre blocos; a tela mostra uma aba por vez e pede o bloco ao abrir a aba (D16) | C, I, A |
| 1.2 | Itens com prazo ontem, hoje sem hora, hoje com hora futura, amanhã e sem prazo: ordem `overdue`, `today`, `upcoming`, `noDueDate`, e dentro de cada grupo do prazo mais cedo ao mais tarde, com o sem hora no fim do dia, inclusive em `overdue` (DEC-051 q2); a paginação segue a mesma ordem das contagens | U (grupo e ordem), I (consulta), A (títulos dos grupos) |
| 1.3 | Prazo vencido não concluído: `dueGroup = overdue` e `overdue = true`; hoje com hora passada também; o item mostra o sinal de atrasada | U, C, A |
| 1.4 | Em `received`, o item traz `createdBy`; em `sent`, `assignee`; em `reminders`, nenhum. Usuários indisponível: a pessoa fica ausente e a lista volta 200 | C, A |
| 1.5 | Concluídas há 1 e há 29 dias: `section = completed` as devolve, da mais recente para a mais antiga; `counts.completed` as conta; o grupo começa recolhido e abre ao toque, só então pedindo a seção | C, I, A |
| 1.6 | Concluída há 31 dias: fora de `section = completed` e de `counts`; `getTask` ainda a devolve | C, I |
| 1.7 | Bloco sem itens (`counts` zerados): estado vazio com a opção de criar, que abre `/tasks/new` | A |
| 1.8 | Tarefa entre duas outras pessoas: não aparece em nenhum bloco de um terceiro | C, I |

### História 2 — Concluir e mudar o status

| Cenário | Caso | Camadas |
| --- | --- | --- |
| 2.1 | Responsável conclui pelo círculo: `changeTaskStatus` `done` com `If-Match` dá 200, `completedAt` preenchido, `version + 1`; o item vai para Concluídas e aparece o aviso flutuante; "Desfazer" chama `changeTaskStatus` `todo` com a `version` nova | U, C, I, A |
| 2.2 | Quem criou conclui a tarefa enviada: 200 | U, C |
| 2.3 | Responsável muda para `inProgress` e volta para `todo`: 200; quem criou tenta `inProgress`: 409 `TASK_ACTION_NOT_ALLOWED` | U, C |
| 2.4 | Reabrir (`done` → `todo`) pelo responsável e por quem criou: `completedAt` limpo e item `status_changed` com `from = done`; `done` → `inProgress`: 409 | U, C, I |
| 2.5 | Terceiro chama `changeTaskStatus`: 404 `TASK_NOT_FOUND`, nada muda. Sem `tasks.tasks.update`: 403 com `requiredPermission` | C |

### História 3 — Ver o detalhe e editar

| Cenário | Caso | Camadas |
| --- | --- | --- |
| 3.1 | `getTask` traz `ETag`, `version`, `createdBy`, `assignee` e a origem no Chat; o detalhe mostra os dados e o link da origem (`TaskSourceLink`, SPEC-035) | C, A |
| 3.2 | Quem criou edita título, descrição e prazo: 200, `version + 1`, um item `updated` com o anterior e o novo de cada campo | U, C, I, A |
| 3.3 | O responsável chama `updateTask`: 409 `TASK_ACTION_NOT_ALLOWED`; o detalhe dele não mostra Editar (frame 36.11) | C, A |
| 3.4 | Quem criou troca o responsável por um colega da propriedade: o novo vê em `received`, o anterior recebe 404 no `getTask` e não a vê mais; histórico com `assigneeId`. Colega de outra propriedade ou inativo: 400 `assignee_not_eligible` | U, C, I |
| 3.5 | Lembrete com um colega como responsável: sai de `reminders`, entra em `sent` de quem criou e em `received` do colega; o formulário mostra o aviso do frame 36.20 | C, I, A |
| 3.6 | Tarefa enviada com quem criou como responsável: vira lembrete (`reminder = true`), entra em `reminders`; o antigo responsável recebe 404 | U, C, I |
| 3.7 | Título vazio ou só com espaços: 400 `title`/`required`; o formulário mantém o resto | U, C, A |
| 3.8 | Prazo editado para ontem: 200 com `overdue = true` e `dueGroup = overdue` | U, C |

### História 4 — Devolver

| Cenário | Caso | Camadas |
| --- | --- | --- |
| 4.1 | Responsável devolve com motivo: 204; a tarefa fica sem responsável, `returned = true`, `status = todo`, em `sent` de quem criou com `returnInfo`; quem devolveu recebe 404 e não a vê em `received` | U, C, I, A |
| 4.2 | Motivo vazio ou só com espaços: 400 `reason`/`required`; o campo mostra o aviso (frame 36.22) | U, C, A |
| 4.3 | Quem criou escolhe outro colega na devolvida: `returned = false`, `returnInfo` ausente, segue como tarefa atribuída | U, C, I |
| 4.4 | Quem criou escolhe a si mesmo na devolvida: vira lembrete | U, C |
| 4.5 | Quem criou conclui a devolvida: 200 `done`, ainda com `returned = true` e `returnInfo` (DEC-051 q1); na tela, o item em Concluídas e o detalhe com o selo Concluída e só Reabrir (DEC-052 q3) | U, C, A |
| 4.6 | Item `returned` no histórico, com quem devolveu, o motivo em `changes`, `occurred_at` e `assigneeId` com `to` nulo; `TaskReturned` na auditoria sem o motivo | U, I |
| 4.7 | Lembrete: o detalhe não mostra Devolver; `returnTask` no lembrete dá 409. Também 409 na concluída e para quem criou | C, A |

### História 5 — Excluir um lembrete

| Cenário | Caso | Camadas |
| --- | --- | --- |
| 5.1 | Quem criou exclui o lembrete com `If-Match`: 204; sai de `reminders`; `getTask` dá 404; a linha fica com `deleted_at` e `deletion_reason = deleted_by_creator`, e o histórico tem `deleted`; `ReminderDeleted` na auditoria | U, C, I, A |
| 5.2 | Cancelar a confirmação (frame 36.25): nenhuma chamada a `deleteTask` | A |
| 5.3 | `deleteTask` na tarefa atribuída, por quem criou ou pelo responsável, e na devolvida: 409; o detalhe delas não mostra Excluir | C, A |

### Casos de borda e requisitos sem cenário próprio

| Origem | Caso | Camadas |
| --- | --- | --- |
| Prazo só com data | Hoje sem hora: `today` o dia todo; amanhã ele vira `overdue` | U |
| Concorrência (FR-012) | `If-Match` desatualizado em `updateTask`, `changeTaskStatus`, `returnTask` e `deleteTask`: 412, nada muda; sem `If-Match`: 428. O responsável conclui e quem criou salva a edição com a versão antiga: 412. Quem criou troca o responsável e o antigo conclui com a versão antiga: 404, porque deixou de ver a tarefa (D4). A troca da reconciliação soma 1 à versão. O aplicativo, no 412, mostra o detalhe atualizado com o aviso (frame 36.15), também a partir da edição; no 404, avisa e volta para a lista | U, C, I, A |
| Toque duplo no círculo | Dois `changeTaskStatus` `done` com a mesma versão: os dois 200, uma conclusão, um item de histórico, um evento. Também em pedidos simultâneos | C, I |
| Pedido sem mudança | `updateTask` com os valores atuais: 200 sem nova versão nem histórico; corpo vazio: 400 `empty_update`; `status` no corpo: 400 | C |
| Sem conexão | Itens carregados visíveis; concluir, mudar o status, editar, devolver e excluir indisponíveis com aviso (frames 36.09 e 36.16); o formulário de edição mantém o texto | A |
| Muitos itens | 120 itens abertos num bloco: três páginas de 50, sem repetir nem pular, na ordem dos grupos; a lista pede a página seguinte ao rolar | I, A |
| Tarefa passada ao gestor pela inativação | Aparece em `received` do gestor e em `sent` de quem criou | I |
| Devolvida com quem criou inativado (ADR-046) | A reconciliação passa ao gestor ativo de quem criou, limpa a devolução, grava `creator_inactivated`; com quem criou só transferido, atualiza a propriedade e o setor guardados dele, sem histórico nem versão nova (D19); sem gestor, nada muda e o log registra `task_without_active_owner`; a devolvida fica fora do passo do responsável | U, I |
| Permissões (D2) | Sem `tasks.tasks.update`, as quatro operações de alteração dão 403 com `requiredPermission = tasks.tasks.update`; sem `tasks.tasks.read`, `listMyTasks` dá 403; o catálogo registrado tem três permissões; o comando de concessão acrescenta só a terceira a quem já tem as duas. O aplicativo não esconde ações pela permissão, porque todos os perfis a recebem (D2): no 403, mostra o aviso de erro que já tem | U, C, I (`users-api`) |
| Restrições do banco | Devolução incompleta (só `returned_at`), `assignee_id` nulo sem devolução, `deletion_reason` fora da lista e `version` 0 são recusados | I |
| Pessoas (D10) | Na lista, nenhuma chamada a Arquivos (D17). No detalhe, Arquivos indisponível: pessoa sem `photoUrl`, 200; Usuários indisponível: sem `createdBy` e `assignee`, 200; quem criou inativado ainda aparece com o nome | C |
| Contrato | Toda operação do contrato tem rota com o mesmo `operationId`, e `GET /tasks/assignee-options` não é capturada por `/tasks/{taskId}` | C |
| SC-001 | `listMyTasks` com 200 itens abertos na aba, Usuários dublado com latência de 100 ms: a tela abre em até 2 s no ambiente local | M |
| SC-002 | Concluir a partir da lista é um toque, sem abrir o detalhe | A |
| SC-005 | Toda conclusão grava `completed_at` (unitário da transição e integração) | U, I |
| Conferência com o Figma (regra 8) | Cada tela das histórias 1 a 5 conferida com os frames 36.01 a 36.26 | M |
