# Modelo de dados: Busca e filtros de tarefas

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Pesquisa**: [research.md](research.md)

O banco é o `sura_tarefas`, do `tasks-api`, com as tabelas dos modelos de dados da [SPEC-035](../035-criar-e-atribuir-tarefa/data-model.md) e da [SPEC-036](../036-minhas-tarefas/data-model.md). Este documento traz só o que muda. A entidade "Resultado de busca de tarefa" do `spec.md` não é tabela: é a tarefa encontrada, lida da própria `tasks`.

## Migração nova

Arquivo `20261218_tar004a_task_search.py`, com `revision = "20261218_tar004a"` e `down_revision = "20261218_tar003a"`, a revisão da SPEC-037. Se outra spec entrar antes, quem faz o segundo merge refaz o `down_revision` sobre a ponta atual (`alembic heads`). A migração funciona no PostgreSQL; no SQLite do teste das migrações, o índice de texto é omitido.

## Tabela `tasks`: o que muda

| Coluna | Mudança | Tipo | Nulo | Regra |
| --- | --- | --- | --- | --- |
| `search_text` | Nova | `text` | sim | Título e descrição normalizados por `search_document` (D2). Nulo até a gravação ou o preenchimento. Não soma a `version` |

Índices novos:

- `ix_tasks_search_text`: GIN em `to_tsvector('simple', search_text)`, parcial em `deleted_at is null and search_text is not null` (D1);
- `ix_tasks_assignee_visible`: `assignee_id`, parcial em `deleted_at is null` (D4).

## Domínio: texto buscável

Função pura em `domain/search_text.py`, sem banco nem relógio:

- **`search_document(title, description)`:** junta título e descrição, aplica a decomposição NFD e descarta as marcas de acento, passa para minúsculas, troca tudo que não é letra nem número por espaço e junta os espaços. Descrição ausente conta como vazia.
- **`search_query(q)`:** normaliza `q` pela mesma função e devolve os termos; cada termo é buscado como começo de palavra, e os termos se combinam por "e".

## Consulta de busca

| Parte | Regra |
| --- | --- |
| Alcance | `mine`: `deleted_at is null and (created_by = :eu or assignee_id = :eu)`. `team`: `deleted_at is null and assignee_id = any(:equipe) and created_by <> assignee_id` |
| Texto | `to_tsvector('simple', search_text) @@ to_tsquery('simple', :termos)`, só com `q` |
| Status | `status = 'todo' and returned_at is null` para `todo`, `status in (...)` para `inProgress` e `done`, ou `returned_at is not null` para `returned`, somados por "ou". A devolvida fica com `status = todo`, mas é opção própria do filtro (spec.md), e por isso não entra em `todo` |
| Responsável | `assignee_id = :responsavel` |
| Prazo | `due_date` e `due_time` comparados com o dia e a hora locais passados como parâmetro (fuso `TASKS_TIME_ZONE`), como em `listMyTasks` (SPEC-036, D11) |
| Ordem | `(status = 'done')`, prazo (sem hora, fim do dia; sem prazo, no fim), `completed_at desc`, `id` |
| Página | `limit` e `offset` de `page` e `pageSize`, mais a contagem do mesmo filtro |

A lista de responsáveis do filtro usa o mesmo alcance, com `select distinct assignee_id` limitado a 500, sem o texto nem os outros filtros.

## Rotina de preenchimento

`python -m tasks_api.jobs.backfill_search_text` lê, em lotes, as tarefas com `search_text` nulo, calcula `search_document` e grava, sem tocar em `version` nem em `updated_at`. Termina quando não resta nenhuma. Pode rodar de novo sem efeito.
