# Guia de validação: Prazos e avisos

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Contratos**: [contracts/README.md](contracts/README.md)

Como provar que a funcionalidade funciona de ponta a ponta no ambiente local ([ADR-022](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md)). Este guia não traz código.

## Pré-requisitos

- Docker Compose do ambiente local no ar, com `auth-api`, `users-api`, `tasks-api` e `notifications-api` (comandos no [README da raiz](../../README.md)).
- Migrações do `tasks-api` aplicadas, com a `20261218_tar003a`.
- Dois colaboradores de teste da carga local, com a permissão `tasks.tasks.read` e `tasks.tasks.update`: um que cria e outro que recebe.
- Push de teste: o `notifications-api` com o emissor falso (`fake_sender`), que registra o push sem enviar.

## Validações

1. **Atribuição (cenários 2.1 e 3.1).** Crie uma tarefa para o colega. Confira, em até 10 segundos, um aviso `tasks.taskAssigned` na central dele e um push registrado sem título nem descrição.
2. **Conclusão, devolução, troca e prazo (cenários 2.2 a 2.5).** Com a tarefa criada, conclua, reabra, devolva, troque o responsável e mude o prazo. Confira quem recebe cada aviso, e que a reabertura e a edição do título não geram nenhum.
3. **Aviso de prazo (cenários 1.1 a 1.4).** Crie tarefas com prazo amanhã, com prazo hoje às 15h e vencido. Rode a passagem da rotina `publish_deadline_notices` com o relógio injetado em 9h, 14h e depois do prazo (teste de integração; a rotina em si é `python -m tasks_api.jobs.publish_deadline_notices`). Confira `tasks.dueEve`, `tasks.dueToday` e `tasks.taskOverdue`, uma vez cada, e que uma segunda rodada não repete.
4. **Casos de borda.** Crie uma tarefa depois das 9h com prazo amanhã (sem véspera) e outra com prazo no passado (sem atraso). Conclua uma tarefa antes do horário e confira que nada sai.
5. **Falha do Serviço de Notificações (D3).** Pare o `notifications-api`, conclua uma tarefa e confira que a ação funciona e o pedido fica em `notification_outbox`. Suba o serviço e rode `python -m tasks_api.jobs.publish_notifications`: o aviso chega e o pedido some.
6. **Aplicativo (cenários 3.2 a 3.4).** No aparelho ou no emulador, toque no push de atribuição e confira que abre o detalhe. Confira o contador na entrada de Minhas tarefas, a marca de novo no item e que ambos somem ao abrir o detalhe, também em um segundo aparelho. Troque o responsável e toque no aviso do antigo: abre a tela de tarefa indisponível.
7. **Sem conexão (TAR 37.06).** Desligue a rede e toque no push: o detalhe abre com os últimos dados ou avisa que precisa de internet.

## Verificações automáticas

```bash
python -m ruff check services/tasks-api/src services/tasks-api/tests services/notifications-api/src services/notifications-api/tests
python -m pytest services/tasks-api services/notifications-api
python -m pytest packages/python/sura-common
```

As verificações do aplicativo estão em [`apps/mobile/AGENTS.md`](../../apps/mobile/AGENTS.md). Rode-as antes de pedir a revisão do PR.
