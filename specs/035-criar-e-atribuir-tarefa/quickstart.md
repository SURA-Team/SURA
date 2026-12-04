# Guia de validação: Criar e atribuir tarefa

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Casos de teste**: [contracts/README.md](contracts/README.md)

## Pré-requisitos

- Ambiente local do [ADR-022](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md), com o Docker Compose de `infra/compose/`.
- A SPEC-022 nesta branch (merge da `dev` ou branch empilhada, D13), para o `chat-api` e as operações de diretório.
- Em `infra/compose/.env`, as senhas `TAREFAS_DB_PASSWORD`, `TAREFAS_APP_DB_PASSWORD` e `TAREFAS_EXPURGO_DB_PASSWORD`. Os papéis de banco novos só são criados com o volume vazio: rode `docker compose down -v` uma vez.
- Python 3.12 e o `uv`, como nos demais serviços; Node do `apps/mobile`.

## 1. Testes automatizados

```bash
python -m ruff check services/tasks-api/src services/tasks-api/tests
python -m pytest services/tasks-api
TASKS_TEST_POSTGRES_URL=postgresql+psycopg://sura_tarefas:<senha>@127.0.0.1:5432/sura_tarefas \
  python -m pytest services/tasks-api/tests/integration
python -m pytest services/users-api services/org-api services/files-api
npx @redocly/cli lint
cd apps/mobile && npm test && npm run lint && npx tsc --noEmit
```

Resultado esperado:

- tudo verde;
- os testes de integração do `tasks-api` não aparecem como pulados;
- o lint do Redocly valida os cinco contratos.

## 2. Ponta a ponta no ambiente local

Suba o ambiente com `docker compose up`. O `tasks-api-catalogo` registra as permissões, e a carga do `users-api` as concede aos perfis locais. Entre com dois colaboradores da mesma propriedade (A e B) e um de outra (C). Chame pelo gateway (`http://127.0.0.1:8080/api/v1`), com o access token de cada um.

1. **Lembrete:** A faz `POST /tasks` com `Idempotency-Key: k1` e só `title`.
   - Esperado: 201, `reminder: true`.
   - Repetindo o pedido: 200, mesmo `id`.
   - `GET /tasks/{id}` por B: 404 `TASK_NOT_FOUND`.
2. **Escolha:** A faz `GET /tasks/assignee-options?search=<parte do nome de B>`.
   - Esperado: B aparece, com cargo e foto; A e C não aparecem.
3. **Atribuição:** A cria uma tarefa com `assigneeId` de B e `dueDate` de ontem.
   - Esperado: 201, `overdue: true`.
   - `GET` por B: 200. `GET` por C: 404.
4. **Atribuição recusada:** A cria com `assigneeId` de C.
   - Esperado: 400 `assigneeId`/`assignee_not_eligible`, e nenhuma linha nova em `tasks`.
5. **Histórico e auditoria:** no banco, `select action, actor_id, changes from task_history order by occurred_at;`.
   - Esperado: um `created` por tarefa.
   - Nos logs do `tasks-api`: um `TaskCreated` por tarefa e um `TaskAccessDenied` por cada 404 de tarefa existente.
6. **Histórico imutável:** conectado como `sura_tarefas_app`, `update task_history set reason = 'x';` e `delete from task_history;`.
   - Esperado: os dois falham com `permission denied`.
7. **Inativação:** inative B pelo aplicativo ou pelo `users-api` e rode a reconciliação uma vez:

   ```bash
   docker compose run --rm tasks-assignee-reconciliation python -m tasks_api.jobs.reconcile_assignees --once
   ```

   - Esperado: a tarefa do passo 3 passa ao gestor organizacional de B, ou a A sem gestor.
   - Os lembretes de B saem do `GET`.
   - O histórico ganha `assignee_changed_by_system` ou `deleted_by_system`, com o motivo `assignee_inactivated`.
8. **Transferência:** transfira um responsável para outra propriedade e repita o passo 7.
   - Esperado: as tarefas que outras pessoas atribuíram a ele voltam a quem criou, com o motivo `assignee_transferred`.
   - Os lembretes dele continuam com ele.
9. **Permissões:**
   - tire `tasks.tasks.create` do perfil de A em Vínculos → Perfis. Esperado: `POST /tasks` e `GET /tasks/assignee-options` dão 403 `FORBIDDEN` com `details.requiredPermission: tasks.tasks.create`;
   - devolva a permissão e rode `docker compose run --rm users-api python -m users_api.grant_permissions_to_all_roles` duas vezes. Esperado: todos os perfis com as duas permissões, e a segunda execução não muda nada.
10. **Guarda:** marque uma tarefa como concluída há mais de 5 anos direto no banco, como dono, e rode:

   ```bash
   docker compose run --rm tasks-api python -m tasks_api.jobs.purge_expired
   ```

   - Esperado: a tarefa e o histórico dela são apagados.
   - As abertas ficam.
   - O resumo em JSON traz a quantidade apagada.

## 3. Aplicativo

Com `EXPO_PUBLIC_USE_MOCKS=true` e depois contra o ambiente local:

1. **Lembrete:** criar um lembrete só com título, em menos de 15 segundos (SC-001).
   - Esperado: aviso flutuante e volta para a tela de origem.
2. **Tarefa atribuída:** criar uma tarefa para um colega, com título e prazo, em menos de 45 segundos (SC-002).
   - Esperado: a escolha mostra nome, foto e cargo, e "Eu (lembrete)" no topo.
3. **Estados da escolha:** carregamento, vazio (propriedade sem colegas ativos) e erro com "Tentar de novo".
4. **Estados do formulário:** título vazio, servidor fora do ar (com nova tentativa) e sem conexão. Em todos, o formulário mantém o que foi digitado.
5. **Toque duplo:** tocar duas vezes rápido em salvar.
   - Esperado: uma tarefa só.
6. **A partir do Chat:** abrir a rota do formulário com o texto de uma mensagem longa.
   - Esperado: o título recebe o começo, e a descrição, o texto inteiro.
   - Os cenários 3.2 e 3.4 a 3.7 só são conferidos com a SPEC-030 e a SPEC-031 ([contracts/README.md](contracts/README.md)).

Anote na descrição do PR os tempos do SC-001 a SC-003 e do SC-006 e o resultado das verificações manuais.
