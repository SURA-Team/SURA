# Modelo de dados: Criar e atribuir tarefa

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Pesquisa**: [research.md](research.md)

O banco é o `sura_tarefas`, do `tasks-api` (ADR-001). As decisões citadas (D1 a D15) estão na [pesquisa](research.md). Os identificadores de usuário, propriedade, setor, conversa e mensagem são de outros serviços: ficam como texto opaco de até 64 caracteres, sem chave estrangeira entre bancos.

## Tabela `tasks`

| Coluna | Tipo | Nulo | Regra |
| --- | --- | --- | --- |
| `id` | `uuid` | não | Gerado pelo serviço |
| `title` | `varchar(200)` | não | Uma linha, sem quebra; recusado vazio ou só com espaços (FR-001 e FR-002). Gravado sem os espaços das pontas |
| `description` | `varchar(4000)` | sim | Cabe o texto inteiro de uma mensagem do Chat, que tem até 4.000 caracteres (SPEC-024). Vazio vira nulo |
| `status` | `varchar(16)` | não | `todo`, `inProgress` ou `done`, os mesmos valores do contrato (FR-003). Nasce `todo` |
| `created_by` | `varchar(64)` | não | `sub` de quem criou |
| `assignee_id` | `varchar(64)` | não | Uma pessoa; por padrão, quem cria (FR-004) |
| `assignee_property_id` | `varchar(64)` | sim | Propriedade do responsável; atualizada pela reconciliação (D10). No lembrete, nasce nula e é preenchida na primeira passagem da reconciliação; continua nula se quem criou não tem vínculo |
| `assignee_sector_id` | `varchar(64)` | sim | Setor do responsável; atualizado pela reconciliação (D10) |
| `created_by_property_id` | `varchar(64)` | sim | Propriedade de quem criou, gravada na atribuição a colega e atualizada pela reconciliação enquanto quem criou está ativo; base do gestor de quem criou (D10 e DEC-035). Nula no lembrete |
| `created_by_sector_id` | `varchar(64)` | sim | Setor de quem criou, com a mesma regra de `created_by_property_id` |
| `due_date` | `date` | sim | Prazo, no horário local (D7) |
| `due_time` | `time` | sim | Hora do prazo, sem segundos; só com `due_date` |
| `source_type` | `varchar(16)` | sim | `chatMessage` ou nulo (D9) |
| `source_conversation_id` | `varchar(64)` | sim | Obrigatório com `source_type` |
| `source_message_id` | `varchar(64)` | sim | Obrigatório com `source_type` |
| `idempotency_key` | `varchar(255)` | não | Do cabeçalho `Idempotency-Key` (D8) |
| `created_at` | `timestamptz` | não | |
| `updated_at` | `timestamptz` | não | |
| `completed_at` | `timestamptz` | sim | Preenchida na conclusão (SPEC-036); base da guarda (D14) |
| `deleted_at` | `timestamptz` | sim | Exclusão do lembrete do inativado (D10); base da guarda do excluído |
| `deletion_reason` | `varchar(32)` | sim | `assignee_inactivated` |

Restrições e índices:

- `unique (created_by, idempotency_key)` (D8);
- `check` de `status`, de `source_type` com as duas colunas de origem e de `due_time` só com `due_date`;
- em `task_history`, `check` de `actor_id` obrigatório com `actor_type = user`;
- índice parcial em `assignee_id` com `status <> 'done' and deleted_at is null`, para a reconciliação e as listas da SPEC-036;
- índice em `created_by`;
- índice em `coalesce(completed_at, deleted_at)`, para o expurgo.

Derivados, não gravados:

| Campo da resposta | Regra |
| --- | --- |
| `reminder` | `created_by = assignee_id` (D6) |
| `overdue` | `status <> 'done'` e prazo vencido no fuso `TASKS_TIME_ZONE`: sem hora, a partir do dia seguinte; com hora, a partir do minuto seguinte (D7) |

Visível a: quem criou e o responsável, com `deleted_at` nulo (D4 e ADR-047). O gestor organizacional entra pela SPEC-038.

## Tabela `task_history`

Só inclusão e leitura para o serviço (D12 e ADR-029).

| Coluna | Tipo | Nulo | Regra |
| --- | --- | --- | --- |
| `id` | `uuid` | não | |
| `task_id` | `uuid` | não | Chave estrangeira para `tasks.id`, sem cascata |
| `action` | `varchar(32)` | não | `created`, `assignee_changed_by_system` ou `deleted_by_system`. As specs seguintes acrescentam as suas, como `status_changed` |
| `actor_type` | `varchar(8)` | não | `user` ou `system` |
| `actor_id` | `varchar(64)` | sim | Obrigatório com `actor_type = user` |
| `occurred_at` | `timestamptz` | não | Mesmo instante da alteração |
| `changes` | `jsonb` | não | Lista de `{ "field", "from", "to" }`. Na criação, `from` é nulo, e os campos são título, descrição, responsável, prazo (data e hora), status e origem (cenário 1 da história 4) |
| `reason` | `varchar(32)` | sim | `assignee_inactivated` ou `assignee_transferred`, nas trocas do sistema |
| `correlation_id` | `varchar(128)` | sim | Do `X-Correlation-ID`, ou o da passagem da reconciliação |

A origem entra em `changes` só com `type`, `conversationId` e `messageId`, nunca com texto da conversa (cenário 4 da história 4).

## Transições

| Evento | O que muda em `tasks` | Histórico | Auditoria |
| --- | --- | --- | --- |
| Criação (`createTask`) | Linha nova, `status = todo` | `created`, autor usuário | `TaskCreated` |
| Repetição com a mesma `Idempotency-Key` | Nada | Nada | Nada |
| Responsável inativado, tarefa de outra pessoa | `assignee_id` passa ao gestor ou a quem criou; propriedade e setor guardados passam aos do novo responsável | `assignee_changed_by_system`, motivo `assignee_inactivated` | `TaskAssigneeChangedBySystem` |
| Responsável inativado sem gestor ativo, quem criou também inativo | `assignee_id` passa ao gestor ativo de quem criou, resolvido com `created_by_property_id` e `created_by_sector_id`; sem ele, nada muda, e o caso vai para o log (`task_without_active_owner`) (DEC-035) | `assignee_changed_by_system`, motivo `assignee_inactivated`, quando passa | `TaskAssigneeChangedBySystem`, quando passa |
| Responsável inativado, lembrete dele | `deleted_at` e `deletion_reason` | `deleted_by_system`, motivo `assignee_inactivated` | `ReminderDeletedBySystem` |
| Responsável transferido, tarefa de outra pessoa | `assignee_id` passa a quem criou | `assignee_changed_by_system`, motivo `assignee_transferred` | `TaskAssigneeChangedBySystem` |
| Responsável transferido, lembrete dele | Só a propriedade e o setor guardados | Nada | Nada |
| Expurgo (D14) | Linha apagada, com o histórico dela | Apagado junto | `TasksPurged`, com a quantidade do lote |

As transições de status, prazo e responsável feitas por pessoas são das specs seguintes (cenário 3 da história 4) e entram nas mesmas tabelas.

## Papéis de banco

| Papel | Uso | `tasks` | `task_history` |
| --- | --- | --- | --- |
| `sura_tarefas` | Dono do banco; só as migrações (`tasks-api-init`) | Dono | Dono |
| `sura_tarefas_app` | `tasks-api` e reconciliação | `SELECT`, `INSERT`, `UPDATE` | `SELECT`, `INSERT` |
| `sura_tarefas_expurgo` | Rotina de guarda (D14) | `SELECT`, `DELETE` | `SELECT`, `DELETE` |

## Dados de outros serviços usados

| Dado | Onde fica | Uso | Guardado aqui? |
| --- | --- | --- | --- |
| Situação, propriedade e setor do colaborador | Usuários: `lookupUserDirectory` | Validar a atribuição (D5) e reconciliar (D10) | Só a propriedade e o setor do responsável e de quem criou, como referência para a reconciliação |
| Colegas ativos da propriedade | Usuários: `listUserDirectory` | Escolha do responsável (D5) | Não |
| Nome do cargo | Estrutura Organizacional: `lookupJobTitlesByIds` | Escolha do responsável | Não |
| Foto | Arquivos: `issueFileReadUrl` | Escolha do responsável | Não |
| Gestor organizacional | Estrutura Organizacional: `resolveOrganizationalManager` | Reconciliação na inativação (D11) | Não |
| Conversa e mensagem | Chat | Origem (D9) | Só os identificadores |
