# Modelo de dados: Prazos e avisos

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Pesquisa**: [research.md](research.md)

O banco é o `sura_tarefas`, do `tasks-api`, com as tabelas dos modelos de dados da [SPEC-035](../035-criar-e-atribuir-tarefa/data-model.md) e da [SPEC-036](../036-minhas-tarefas/data-model.md). Este documento traz só o que muda. O aviso em si (entidade "Aviso de tarefa" do `spec.md`) mora no `notifications-api`, conforme a [SPEC-040](../040-notificacoes-do-sura/data-model.md); esta spec não cria tabela de avisos (D1).

## Migração nova

Arquivo `20261218_tar003a_deadline_notices.py`, com `revision = "20261218_tar003a"` e `down_revision = "20261208_tar002a"`, a revisão da SPEC-036. A migração funciona no PostgreSQL e no SQLite do teste das migrações.

## Tabela `tasks`: o que muda

| Coluna | Mudança | Tipo | Nulo | Regra |
| --- | --- | --- | --- | --- |
| `notice_anchor_at` | Nova | `timestamptz` | não | Instante em que os avisos de prazo foram armados (D5). Nas tarefas existentes, o instante da migração |
| `deadline_notice_stage` | Nova | `smallint` | não | Última etapa de aviso de prazo tratada para a âncora atual: 0 nenhuma, 1 véspera, 2 dia, 3 atraso (D7). Padrão 0 |

Restrição nova:

- `ck_tasks_deadline_notice_stage`: `check (deadline_notice_stage between 0 and 3)`.

Índice novo, para a rotina de prazo (D4):

- `ix_tasks_deadline_notice` em `due_date`, parcial: `status <> 'done' and deleted_at is null and assignee_id is not null and due_date is not null and deadline_notice_stage < 3`.

As duas colunas **não** somam a `version` da tarefa: não mudam o que a pessoa vê nem o `ETag` (mesma regra da SPEC-036, D19).

### Quando a âncora e a etapa mudam

| Fato | `notice_anchor_at` | `deadline_notice_stage` |
| --- | --- | --- |
| Tarefa criada | Instante da criação | 0 |
| Prazo (data ou hora) alterado | Instante da alteração | 0 |
| Tarefa reaberta (de `done` para outro status) | Instante da reabertura | 0 |
| Responsável trocado, atribuído de novo ou transferido pela reconciliação | Instante da troca | 0 |
| Passagem da rotina de prazo | Não muda | A etapa tratada (D7) |

Mudança de título, descrição ou status entre `todo` e `inProgress` não mexe em nenhuma das duas.

## Tabela `notification_outbox`: nova

Pedido de envio de aviso ao Serviço de Notificações, gravado na transação do fato (D3). Mesmo desenho da tabela do `files-api` (`20261214_spec040a_notification_outbox`), sem o conteúdo da tarefa.

| Coluna | Tipo | Nulo | Regra |
| --- | --- | --- | --- |
| `event_key` | `varchar(128)` | não | Chave do evento (D8). Chave primária |
| `event_type` | `varchar(64)` | não | Um dos oito tipos `tasks.*` |
| `event` | `jsonb` | não | O evento em camelCase, sem `params` (D2) |
| `attempts` | `integer` | não | Tentativas com falha. Padrão 0 |
| `next_attempt_at` | `timestamptz` | não | Quando tentar de novo. Também é a reserva de 60 segundos de quem está publicando |
| `last_error` | `varchar(64)` | sim | Só o código do erro, nunca conteúdo |
| `created_at` | `timestamptz` | não | Base da guarda de 30 dias |

Índice: `ix_notification_outbox_next_attempt` em `next_attempt_at`.

O pedido aceito (`accepted` ou `duplicate`) é apagado. O de mais de 30 dias também, sem publicar, e o de aviso de prazo que deixou de valer enquanto esperava (D3).

## Catálogo do `notifications-api` (em código)

Uma entrada por tipo, como na [SPEC-040](../040-notificacoes-do-sura/data-model.md), seção "Catálogo". Os textos são os do TAR 37.10, listados em [D11](research.md).

| Tipo | Módulo | Central | `params` | Destino do toque | Som |
| --- | --- | --- | --- | --- | --- |
| `tasks.taskAssigned` | `tasks` | Sim | Nenhum | `taskDetail` com `taskId` = `itemId` | Primeiro do grupo |
| `tasks.taskCompleted` | `tasks` | Sim | Nenhum | `taskDetail` | Primeiro do grupo |
| `tasks.taskReturned` | `tasks` | Sim | Nenhum | `taskDetail` | Primeiro do grupo |
| `tasks.taskReassigned` | `tasks` | Sim | Nenhum | `taskDetail` | Primeiro do grupo |
| `tasks.dueDateChanged` | `tasks` | Sim | Nenhum | `taskDetail` | Primeiro do grupo |
| `tasks.dueEve` | `tasks` | Sim | Nenhum | `taskDetail`; no push agrupado, a central com o `groupId` | Primeiro do grupo |
| `tasks.dueToday` | `tasks` | Sim | Nenhum | igual ao anterior | Primeiro do grupo |
| `tasks.taskOverdue` | `tasks` | Sim | Nenhum | igual ao anterior | Primeiro do grupo |

`push_params` é vazio nos oito tipos: o texto do push lê só o nome de quem agiu e a quantidade do grupo (FR-007).

## Domínio: etapas de prazo

Função pura em `domain/deadline_notices.py`, sem relógio nem banco:

- **Entrada:** `due_date`, `due_time` (opcional), `notice_anchor_at`, `deadline_notice_stage`, o instante atual e o fuso.
- **Saída:** a etapa a enviar (ou nenhuma) e a etapa a gravar.
- **Regras (D6 e D7):**
  - horários previstos das etapas 1 a 3, como na tabela de [D6](research.md);
  - candidatas: as etapas maiores que a gravada com horário previsto até agora;
  - enviada: a mais avançada das candidatas com horário depois da âncora e há no máximo 2 horas;
  - gravada: a mais avançada das candidatas, enviada ou não.

## Transições dos avisos de mudança

| Caso de uso | Tipo | Destinatário | `actorId` |
| --- | --- | --- | --- |
| Criar tarefa com responsável diferente de quem criou | `tasks.taskAssigned` | Responsável | Quem criou |
| Trocar o responsável por um colega (`updateTask`) | `tasks.taskAssigned` | Novo responsável | Quem trocou |
| Trocar o responsável por um colega (`updateTask`) | `tasks.taskReassigned` | Antigo responsável | Quem trocou |
| Transferir ao gestor na inativação (reconciliação) | `tasks.taskAssigned` | Gestor ou quem criou | Ausente |
| Concluir (`changeTaskStatus` para `done`) | `tasks.taskCompleted` | Quem criou | Quem concluiu |
| Devolver (`returnTask`) | `tasks.taskReturned` | Quem criou | Quem devolveu |
| Mudar o prazo (`updateTask`) | `tasks.dueDateChanged` | Responsável | Quem mudou |
| Reabrir, editar título ou descrição | Nenhum | — | — |

Quando o destinatário é o próprio autor, nenhum pedido é gravado (D9).
