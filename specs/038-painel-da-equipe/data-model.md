# Modelo de dados: Painel da equipe

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Pesquisa**: [research.md](research.md)

**Nenhuma tabela, coluna ou migração muda.** A equipe e os indicadores são derivados a cada pedido (D1 e D4). Este documento descreve o que é derivado e como.

## Equipe do gestor (derivada)

| Dado | Origem | Regra |
| --- | --- | --- |
| Unidades do gestor | `getOrganizationalManagerUnits` (Estrutura Organizacional) | Pares (propriedade, setor) em que a pessoa é gestor organizacional, com os nomes e a fonte (`RN-ORG-113` a `RN-ORG-116`) |
| Pessoas da equipe | `listUserDirectory` (Usuários), por propriedade e `sectorId` | Só ativos, pelo vínculo oficial vigente, sem o próprio gestor |
| Cargo | Estrutura Organizacional, pelo `jobTitleId` | Ausente sem cargo ou com o serviço fora do ar |
| Propriedade (`propertyName`) | `getOrganizationalManagerUnits`, pela unidade da pessoa | Nome da propriedade do vínculo oficial vigente, para a linha da pessoa e o aviso do TAR 38.16 |
| Foto | Serviço de Arquivos, pelo `photoFileId` | URL assinada de curta validade; ausente sem foto ou com o serviço fora do ar |
| `canAssign` | `propertyId` da pessoa e o do vínculo oficial do gestor | Verdadeiro quando iguais |

Nada disso é gravado no `tasks-api`.

## Consulta agregada da equipe

Entrada: os identificadores da equipe (até 200), o instante e o fuso `TASKS_TIME_ZONE`. Tabela: `tasks`, sem alteração.

Filtro comum: `assignee_id` na equipe, `deleted_at is null` e `created_by <> assignee_id`. A devolvida (sem `assignee_id`) e o lembrete ficam de fora por construção.

| Resultado | Condição | Índice |
| --- | --- | --- |
| `openCount` por pessoa e `open` | `status <> 'done'` | `ix_tasks_open_assignee` |
| `overdueCount` por pessoa e `overdue` | aberta com prazo vencido (regra de `overdue` da SPEC-035, D7) | `ix_tasks_open_assignee` |
| `completedLast30Days` | `status = 'done'` e `completed_at >= agora - 30 dias` | `ix_tasks_done_assignee` |
| `onTimePercent` | entre as concluídas do período com `due_date`: as concluídas até o prazo sobre o total, arredondado; nulo sem nenhuma | `ix_tasks_done_assignee` |

A lista de uma pessoa usa o mesmo filtro com `assignee_id = :userId`, a ordem e os grupos de `listMyTasks` (SPEC-036, D3 e D11).

## Domínio: indicadores

Função pura em `domain/team_indicators.py`, sem banco nem relógio:

- **`concluded_on_time(due_date, due_time, completed_at, time_zone)`:** com hora, concluída até o minuto do prazo; sem hora, concluída até o fim do dia do prazo, no fuso de referência.
- **`on_time_percent(on_time, with_due)`:** inteiro de 0 a 100 arredondado ao mais próximo (metade para cima); nulo quando `with_due` é 0.

## Leitura pelo gestor em `getTask`

Terceira via de `read_visible_task`, depois de quem criou e do responsável: só se a tarefa não é lembrete, tem responsável e quem pede é gestor da unidade do responsável agora.

| Passo | Fonte |
| --- | --- |
| Unidades do gestor | `getOrganizationalManagerUnits` |
| Propriedade e setor atuais do responsável | `lookupUserDirectory` |
| Decisão | o par do responsável está nas unidades do gestor |

Qualquer falha de Estrutura ou de Usuários devolve 503 (*fail closed*). A recusa registra `TaskAccessDenied`, como hoje (ADR-008).
