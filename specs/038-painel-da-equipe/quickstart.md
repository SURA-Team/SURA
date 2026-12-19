# Guia de validação: Painel da equipe

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Contratos**: [contracts/README.md](contracts/README.md)

Como provar que a funcionalidade funciona de ponta a ponta no ambiente local ([ADR-022](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md)). Este guia não traz código.

## Pré-requisitos

- Docker Compose do ambiente local no ar, com `auth-api`, `users-api`, `org-api` e `tasks-api` (comandos no [README da raiz](../../README.md)).
- Uma propriedade com dois setores, o gestor como responsável principal dela e quatro colaboradores ativos: três no primeiro setor e um no segundo, com um deles em outra propriedade.
- Um colaborador sem nenhuma responsabilidade, para a recusa.
- Tarefas de teste: abertas, atrasadas e concluídas (com e sem prazo) para cada pessoa da equipe, lembretes delas e uma tarefa devolvida.

## Validações

1. **Indicadores (história 1).** Entre como o gestor e abra o painel. Confira os quatro indicadores contra a contagem manual das tarefas atribuídas às pessoas da equipe, e que os lembretes, a devolvida e as tarefas de quem é de fora não entram. Conclua uma tarefa sem prazo e confira que o percentual não muda.
2. **Sem dado.** Numa equipe sem concluída com prazo, confira "sem dado" no percentual.
3. **Recusa (cenário 1.6).** Entre como o colaborador sem responsabilidade: a entrada não aparece, e a chamada direta a `GET /tasks/team` devolve 403 `TASK_TEAM_NOT_MANAGER`.
4. **Tarefas de uma pessoa (história 2).** Toque numa pessoa e confira as tarefas agrupadas e o detalhe. Tente concluir uma tarefa que o gestor não criou, direto na API, e confira 409 `TASK_ACTION_NOT_ALLOWED`. Abra o detalhe de uma tarefa criada pelo próprio gestor e confira as ações de quem criou.
5. **Mudança na estrutura (FR-009).** Transfira uma pessoa para fora da equipe e recarregue: ela some do painel, e `getTask` de uma tarefa dela devolve 404. Troque o responsável principal da propriedade e confira que o painel muda de gestor.
6. **Atribuir (história 3).** Em "Atribuir tarefa" numa pessoa da mesma propriedade, crie a tarefa e confira os números. Com a pessoa de outra propriedade, confira `canAssign` falso, o aviso do TAR 38.16 e a recusa de `createTask`.
7. **Filtro (história 4).** Com o gestor de dois setores, aplique o filtro e confira os indicadores e a lista; com uma unidade só, o filtro não aparece.
8. **Falha de dependência.** Pare o `users-api` e abra o painel: 503. Pare o `org-api`: 503.
9. **Sem conexão (TAR 38.05).** Desligue a rede com o painel aberto: os dados ficam visíveis com a hora de `generatedAt`, e "Atribuir tarefa" fica indisponível.
10. **Desempenho (SC-001).** Com 50 pessoas e 2.000 tarefas abertas, o painel abre em até 3 segundos.

## Verificações automáticas

```bash
python -m ruff check services/tasks-api/src services/tasks-api/tests services/org-api/src services/org-api/tests services/users-api/src services/users-api/tests
python -m pytest services/tasks-api services/org-api services/users-api
python -m pytest packages/python/sura-common
```

As verificações do aplicativo estão em [`apps/mobile/AGENTS.md`](../../apps/mobile/AGENTS.md). Rode-as antes de pedir a revisão do PR.
