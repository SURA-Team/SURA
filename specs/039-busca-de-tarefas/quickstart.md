# Guia de validação: Busca e filtros de tarefas

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Contratos**: [contracts/README.md](contracts/README.md)

Como provar que a funcionalidade funciona de ponta a ponta no ambiente local ([ADR-022](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md)). Este guia não traz código.

## Pré-requisitos

- Docker Compose do ambiente local no ar, com `auth-api`, `users-api`, `org-api` e `tasks-api` (comandos no [README da raiz](../../README.md)).
- Migração `20261218_tar004a` aplicada e a rotina `python -m tasks_api.jobs.backfill_search_text` executada.
- Três colaboradores e um gestor da propriedade deles; tarefas em vários status e prazos, lembretes de cada um e uma concluída há mais de 30 dias ("Trocar lâmpada do 204").

## Validações

1. **Texto (história 1).** Busque "lampada", "LÂMPADA" e "lâmpada": o mesmo resultado, com a tarefa concluída antiga. Busque "ampada": nenhum resultado. Busque uma letra só: a orientação do TAR 39.06, sem chamada.
2. **Ordem e páginas.** Com mais de uma página, confira as abertas pelo prazo, as sem prazo no fim, depois as concluídas da mais recente para a mais antiga, e que rolar carrega a página seguinte sem repetir.
3. **Quem vê (história 2).** Como o terceiro colaborador, busque uma palavra de uma tarefa entre os outros dois: nada. Como o gestor, busque uma palavra de um lembrete da equipe: nada; de uma tarefa atribuída à equipe, com "Equipe": aparece, só para leitura. Chame `GET /tasks/search?scope=team` como não gestor: 403 `TASK_TEAM_NOT_MANAGER`.
4. **Mudança de visão.** Troque o responsável de uma tarefa e confira que ela some da busca de quem deixou de vê-la; devolva uma e confira que só quem a criou a encontra.
5. **Filtros (história 3).** Combine status, responsável e cada opção de prazo e confira os resultados; use só filtros, sem texto; use um período de datas; misture `due` com período e confira o 400.
6. **Falha de dependência.** Pare o `org-api` e busque com `scope=team`: 503; com `scope=mine`, funciona.
7. **Sem conexão (TAR 39.12).** Desligue a rede: o aviso aparece.
8. **Desempenho (SC-001).** Com 10 mil tarefas visíveis, a primeira página volta em até 2 segundos.

## Verificações automáticas

```bash
python -m ruff check services/tasks-api/src services/tasks-api/tests
python -m pytest services/tasks-api
```

As verificações do aplicativo estão em [`apps/mobile/AGENTS.md`](../../apps/mobile/AGENTS.md). Rode-as antes de pedir a revisão do PR.
