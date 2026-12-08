# Modelo de dados: Minhas tarefas

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Pesquisa**: [research.md](research.md)

O banco é o `sura_tarefas`, do `tasks-api`, com as tabelas do [modelo de dados da SPEC-035](../035-criar-e-atribuir-tarefa/data-model.md). Este documento traz só o que muda. As decisões citadas (D1 a D15) estão na [pesquisa](research.md).

## Migração nova

Uma revisão do Alembic depois da `20261204_tar001a_create_tasks` da SPEC-035, como `20261208_tar002a_my_tasks`. As tabelas ainda não existem em nenhum ambiente, por isso a migração não copia dados: só altera colunas e restrições.

## Tabela `tasks`: o que muda

| Coluna | Mudança | Tipo | Nulo | Regra |
| --- | --- | --- | --- | --- |
| `assignee_id` | Passa a aceitar nulo | `varchar(64)` | sim | Nulo só na tarefa devolvida (D5) |
| `version` | Nova | `integer` | não | Nasce 1; soma 1 a cada alteração, da pessoa ou do sistema (D4) |
| `returned_by` | Nova | `varchar(64)` | sim | `sub` de quem devolveu |
| `returned_at` | Nova | `timestamptz` | sim | Momento da devolução |
| `return_reason` | Nova | `varchar(500)` | sim | Motivo, aparado nas pontas, nunca vazio |
| `deletion_reason` | Novo valor | `varchar(32)` | sim | `assignee_inactivated` (SPEC-035) ou `deleted_by_creator` (D9) |

Restrições novas:

- `check ((returned_by is null) = (returned_at is null) and (returned_at is null) = (return_reason is null))`: os três dados da devolução andam juntos;
- `check ((assignee_id is null) = (returned_at is not null))`: só a tarefa devolvida fica sem responsável;
- `check (deletion_reason in ('assignee_inactivated', 'deleted_by_creator'))`, substituindo o da SPEC-035, se houver;
- `check (version >= 1)`.

Índices novos, para `listMyTasks` (D3):

- parcial em `(assignee_id, completed_at desc)` com `status = 'done' and deleted_at is null`, para as concluídas de Recebidas e Lembretes;
- parcial em `(created_by, completed_at desc)` com `status = 'done' and deleted_at is null`, para as concluídas de Enviadas e Lembretes.

As abertas usam o índice parcial em `assignee_id` (`status <> 'done' and deleted_at is null`) e o índice em `created_by`, ambos da SPEC-035. Com até 200 itens abertos por pessoa (SC-001), a ordenação pelo grupo é feita sobre o resultado filtrado, sem índice próprio.

Derivados, não gravados, além dos da SPEC-035 (`reminder` e `overdue`):

| Campo da resposta | Regra |
| --- | --- |
| `returned` | `assignee_id is null` |
| `returnInfo` | `returned_by`, `returned_at` e `return_reason`, quando `returned` |
| `dueGroup` | Só nas abertas: `overdue`, `today`, `upcoming` ou `noDueDate`, no fuso `TASKS_TIME_ZONE` (D11) |
| Bloco | `reminders`: `created_by = eu` e `assignee_id = eu`; `received`: `assignee_id = eu` e `created_by <> eu`; `sent`: `created_by = eu` e `assignee_id` diferente de mim ou nulo (D3) |

Visível a: quem criou e o responsável, com `deleted_at` nulo. A devolvida, só a quem criou (contrato, "Quem vê").

## Tabela `task_history`: o que muda

| Coluna | Mudança | Regra |
| --- | --- | --- |
| `action` | Valores novos | `updated`, `status_changed`, `returned` e `deleted`, além dos da SPEC-035 (D12) |
| `reason` | Valor novo | `creator_inactivated`, na troca do sistema da tarefa devolvida (D13) |
| `changes` | Campos novos | `assigneeId` com `to` nulo na devolução; `completedAt`; `returnedById` e `returnReason` na devolução; `deletedAt`, de nulo para o momento da exclusão, no lembrete excluído (SC-004) |

Nenhuma permissão de banco muda: o serviço continua só incluindo e lendo o histórico, e só a rotina de guarda apaga (SPEC-035, D12).

## Transições

As da SPEC-035 continuam valendo, agora com `version + 1` em cada troca automática.

| Evento | Quem | O que muda em `tasks` | Histórico | Auditoria |
| --- | --- | --- | --- | --- |
| Editar título, descrição ou prazo | Quem criou | Os campos enviados | `updated`, com cada campo alterado | `TaskUpdated` |
| Trocar o responsável por um colega | Quem criou | `assignee_id`, propriedade e setor do responsável e de quem criou; dados da devolução limpos | `updated`, com `assigneeId` | `TaskUpdated` |
| Escolher a si mesmo como responsável | Quem criou | `assignee_id = created_by` (vira lembrete); propriedade e setor do responsável nulos; dados da devolução limpos | `updated`, com `assigneeId` | `TaskUpdated` |
| `todo` ↔ `inProgress` | Responsável | `status` | `status_changed` | `TaskStatusChanged` |
| Concluir | Responsável ou quem criou | `status = done`, `completed_at` = agora | `status_changed`, com `status` e `completedAt` | `TaskStatusChanged` |
| Reabrir | Responsável ou quem criou | `status = todo`, `completed_at` nulo | `status_changed`, com `status` e `completedAt` | `TaskStatusChanged` |
| Devolver | Responsável, tarefa de outra pessoa, não concluída | `assignee_id`, propriedade e setor do responsável nulos; dados da devolução; `status = todo` | `returned`, com `assigneeId`, `status`, `returnedById` e `returnReason` | `TaskReturned` |
| Excluir o lembrete | Quem criou | `deleted_at`, `deletion_reason = deleted_by_creator` | `deleted`, com `deletedAt` | `ReminderDeleted` |
| Quem criou inativado, tarefa devolvida aberta | Sistema | `assignee_id` = gestor ativo de quem criou; dados da devolução limpos. Sem gestor, nada muda, e o caso vai para o log | `assignee_changed_by_system`, motivo `creator_inactivated` | `TaskAssigneeChangedBySystem` |
| Pedido sem mudança, ou mesmo status | Qualquer um que possa | Nada, nem `version` | Nada | Nada |

Toda transição da tabela, exceto a última, soma 1 a `version` e é gravada com `where version = :esperada` (D4).

## Dados de outros serviços usados

Além dos da SPEC-035:

| Dado | Onde fica | Uso | Guardado aqui? |
| --- | --- | --- | --- |
| Nome e foto de quem criou, do responsável e de quem devolveu | Usuários: `lookupUserDirectory`; Arquivos: `issueFileReadUrl` | Lista e detalhe (D10) | Não |
