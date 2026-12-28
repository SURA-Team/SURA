# Guia de validação: Minhas tarefas

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Casos de teste**: [contracts/README.md](contracts/README.md)

## Pré-requisitos

- O [guia de validação da SPEC-035](../035-criar-e-atribuir-tarefa/quickstart.md) passando nesta branch: o `tasks-api`, os papéis de banco, o catálogo e a carga local com as permissões.
- A carga local do `users-api` concedendo `tasks.tasks.create`, `tasks.tasks.read` e `tasks.tasks.update` aos perfis locais (D2). Se o banco local já tinha a carga da SPEC-035, rode o comando de concessão uma vez: `python -m users_api.grant_permissions_to_all_roles`.
- A migração desta spec aplicada pelo `tasks-api-init` (`alembic upgrade head`).

## 1. Testes automatizados

```bash
python -m ruff check services/tasks-api/src services/tasks-api/tests
python -m pytest services/tasks-api
TASKS_TEST_POSTGRES_URL=postgresql+psycopg://sura_tarefas:<senha>@127.0.0.1:5432/sura_tarefas \
  python -m pytest services/tasks-api/tests/integration
python -m pytest services/users-api
npx @redocly/cli lint gerenciamento-de-tarefas
cd apps/mobile && npm test && npm run lint
```

Resultado esperado: tudo verde, sem testes de integração do `tasks-api` pulados, e o teste de cobertura do contrato com as oito operações implementadas, sem `xfail`.

## 2. Ponta a ponta no ambiente local

Suba o ambiente com `docker compose up`. Use três colaboradores da mesma propriedade (A, B e C) e chame pelo gateway (`http://127.0.0.1:8080/api/v1`), com o access token de cada um. Guarde o `ETag` de cada `GET /tasks/{id}` para o `If-Match` seguinte.

1. **Blocos:** A cria um lembrete sem prazo, uma tarefa para B com prazo ontem e outra para B com prazo amanhã; B cria uma tarefa para A com prazo hoje, sem hora.
   - `GET /tasks?box=reminders` por A: o lembrete, em `noDueDate`.
   - `GET /tasks?box=sent` por A: as duas tarefas de B, em `overdue` e depois `upcoming`, com `assignee` e `counts` `{ overdue: 1, upcoming: 1 }`.
   - `GET /tasks?box=received` por A: a tarefa de B, em `today`, com `createdBy`.
   - `GET /tasks?box=sent` por C: vazio.
2. **Concluir e reabrir:** B faz `PUT /tasks/{id}/status` `{ "status": "done" }` na tarefa atrasada, com `If-Match`.
   - Esperado: 200, `completedAt` preenchido, novo `ETag`.
   - Repetindo com o `ETag` antigo: 200, sem nova versão.
   - `GET /tasks?box=sent&section=completed` por A: a tarefa aparece.
   - A reabre (`todo`): `completedAt` some.
3. **Andamento:** A tenta `inProgress` na tarefa enviada a B: 409 `TASK_ACTION_NOT_ALLOWED`. B consegue: 200.
4. **Concorrência:** A lê a tarefa de amanhã; B muda o status dela; A faz `PATCH` com o `ETag` que tinha.
   - Esperado: 412 `PRECONDITION_FAILED`, nada muda. Sem `If-Match`: 428.
5. **Edição e troca:** A faz `PATCH` com novo título e `assigneeId` de C.
   - Esperado: 200; B recebe 404 no `GET`; C vê a tarefa em `received`.
   - B tentando `PATCH` numa tarefa que recebe: 409.
6. **Lembrete vira tarefa e volta:** A faz `PATCH` no lembrete com `assigneeId` de B: sai de `reminders`, entra em `sent`. Depois, `assigneeId` de A: volta a `reminders`, e B recebe 404.
7. **Devolução:** C faz `POST /tasks/{id}/return` com `{ "reason": "Estou de folga" }`.
   - Esperado: 204; C recebe 404 no `GET`; em `sent` de A, a tarefa aparece com `returned: true`, `status: todo` e sem `assignee`; o `GET` de A traz `returnInfo` com o motivo.
   - Sem motivo: 400 `reason`/`required`. No lembrete: 409.
8. **Exclusão:** A faz `DELETE` no lembrete, com `If-Match`: 204, e o lembrete some de `reminders`. `DELETE` na tarefa devolvida: 409.
9. **Histórico e auditoria:** no banco, `select action, actor_id, changes from task_history order by occurred_at;`.
   - Esperado: `updated`, `status_changed`, `returned` e `deleted` nos passos certos, com o valor anterior e o novo; o motivo da devolução em `changes`.
   - Nos logs do `tasks-api`: `TaskUpdated`, `TaskStatusChanged`, `TaskReturned` e `ReminderDeleted`, sem título, descrição nem motivo.
10. **Devolvida com quem criou inativado:** C devolve outra tarefa de A; inative A e rode a reconciliação uma vez:

    ```bash
    docker compose run --rm tasks-assignee-reconciliation python -m tasks_api.jobs.reconcile_assignees
    ```

    - Esperado: a tarefa passa ao gestor organizacional de A, sem a marca de devolvida, com `assignee_changed_by_system` e o motivo `creator_inactivated`. Sem gestor, nada muda, e o log mostra `task_without_active_owner`.

## 3. Aplicativo

Com o aplicativo apontando para o ambiente local, ou com o mock de Tarefas (`apps/mobile/docs/mocks.md`):

1. Abra `/tasks`: as três abas, os grupos na ordem, o grupo Concluídas recolhido e o estado vazio na aba sem itens (frames 36.01 a 36.07). Toque em "Nova tarefa", crie um lembrete e confira a volta para Minhas tarefas com o item novo (DEC-034 q2).
2. Conclua pelo círculo: o aviso flutuante (frame 36.10) e o item em Concluídas. Conclua outro e toque em "Desfazer": ele volta para A fazer.
3. Abra o detalhe de uma recebida: sem Editar (frame 36.11). Abra uma enviada: edite o prazo e salve (frames 36.17 a 36.19).
4. Devolva uma recebida com motivo (frames 36.21 a 36.23) e confira a enviada devolvida na conta de quem criou (frame 36.24). Conclua a devolvida: ela fica em Concluídas, ainda marcada, e o detalhe só mostra Reabrir (DEC-052 q3).
5. Exclua um lembrete (frames 36.25 e 36.26).
6. Desligue a rede: itens visíveis e ações indisponíveis com aviso (frames 36.09 e 36.16).
7. Provoque o 412 alterando a tarefa em outro aparelho durante a edição: o detalhe atualizado, com o aviso (frame 36.15).

Registre na descrição do PR o resultado de cada tela contra o frame (AGENTS.md, regra 8 de Spec-Driven Development).
