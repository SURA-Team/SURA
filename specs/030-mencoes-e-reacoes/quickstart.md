# Guia de validação: Menções, reações, citações, threads, figurinhas e criar tarefa pelo Chat

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md)

Roteiro para provar de ponta a ponta o que a spec promete. Não repete código nem testes: os contratos e o modelo de dados estão em [contracts/README.md](contracts/README.md) e [data-model.md](data-model.md).

## Preparação

1. Subir o ambiente local conforme o [ADR-022](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md): Docker Compose com Postgres e Redis, e o `chat-api`, o `tasks-api`, o `users-api` e o `auth-api` na máquina.
2. Aplicar as migrações do `chat-api` (`alembic upgrade head`) e conferir `alembic heads` com uma ponta só.
3. Três colaboradores de teste na mesma propriedade: **Ana** (publica), **Bruno** (publica) e **Carla** (só lê o canal geral). Um grupo com os três, o canal geral e uma conversa 1 pra 1 entre Ana e Bruno.
4. Ana com `tasks.tasks.create`; Carla sem ela.

## Cenários

| Cenário da spec | Como validar | Resultado esperado |
| --- | --- | --- |
| História 1, cenários 1 a 3 | Ana reage com 👍 a uma mensagem do grupo; Bruno abre "quem reagiu" | Bruno vê a contagem 1 e o nome da Ana; ao tocar de novo, a reação some |
| História 1, cenário 4 | Carla reage a um aviso do canal geral | `PUT` devolve 200; Carla não consegue enviar mensagem no canal |
| História 1, cenário 5 | Ana troca 👍 por ❤️ | Só ❤️ fica; o evento chega com o emoji novo |
| SC-001 | Três conexões abertas; medir do retorno do `PUT` à chegada do evento | p95 abaixo de 500 ms e nenhum acima de 2 s |
| História 2, cenário 2 e SC-002 | Bruno silencia o grupo; Ana o menciona | `mentioned_user_ids` traz o Bruno ao `decide_message_push`; o push sai (com a SPEC-028 ligada, no aparelho de teste) |
| História 2, cenário 3 | Ana usa `@todos` no grupo | Aceito; `mentions_everyone` verdadeiro |
| História 2, cenário 4 e SC-003 | Chamar `sendMessage` direto na API com `@todos` num canal, com um colaborador que só lê | HTTP 403 (sem permissão de publicar) ou `MENTION_NOT_ALLOWED`, e nada gravado |
| História 2, cenário 5 | Mencionar uma pessoa de fora da conversa, direto na API | HTTP 400 `VALIDATION_ERROR`; no aparelho a pessoa nem aparece na lista |
| História 3, cenários 1 a 3 | Bruno responde citando uma mensagem da Ana; Ana apaga a original | Bruno e Ana veem o trecho; depois da exclusão a citação mostra "mensagem apagada" |
| História 3, cenários 4 e 5 | Bruno responde em tópico a uma mensagem da Ana | A resposta não aparece na lista principal; a original mostra `thread.replyCount` 1; Ana recebe o aviso; Carla (que não participou) não |
| História 3, cenário 6 | Carla tenta responder em tópico no canal geral, direto na API | HTTP 403 `FORBIDDEN` |
| História 4 | Enviar `sura-03` | Os participantes recebem `kind: sticker`; `sura-99` dá HTTP 400 |
| História 5, cenários 1 e 2 | Ana usa "Criar tarefa" numa mensagem, e depois `/tarefa Conferir o estoque`, e nas duas escolhe um colega como responsável | O formulário abre preenchido; ao salvar, o aviso "Ana criou a tarefa X" aparece para todos |
| História 5, cenário 3 | Carlos (de outra conversa) abre a tarefa de origem | Vê só "Mensagem do Chat", sem link (`getMessageReference` 404) |
| História 5, cenário 4 | Carla tenta criar tarefa | Aviso de sem permissão (HTTP 403 do `tasks-api`) |
| História 5, cenário 5 | Digitar `/tarefas` e enviar | Aviso de comando inexistente; nada enviado; texto mantido |
| História 5, cenário 6 | Apagar a mensagem de origem e abrir a tarefa | O aviso "mensagem apagada" (ou "removida pela moderação"); a tarefa continua |
| História 5, cenário 7 | Ana usa `/tarefa Comprar o presente` e salva sem trocar o responsável | O lembrete é criado, e nada aparece na conversa |
| N9 | `publishTaskNotice` com tarefa de outra pessoa, com tarefa de 20 minutos atrás, com origem em outra conversa e com um lembrete | HTTP 404 `TASK_NOT_FOUND` nos quatro; repetição da tarefa válida devolve 200 sem duplicar |

## Verificações automáticas

```bash
python -m ruff check services/chat-api/src services/chat-api/tests services/tasks-api/src services/tasks-api/tests
python -m pytest services/chat-api services/tasks-api
```

As verificações do aplicativo estão em [`apps/mobile/AGENTS.md`](../../apps/mobile/AGENTS.md). O contrato é conferido com o Redocly nos três arquivos alterados e com o teste de contrato contra o `x-sura-status` de cada operação.

## Antes de passar para revisão

- Conferir tela por tela com os frames do Figma e registrar o resultado na descrição do PR (`AGENTS.md`, regra 8); os dois avisos sem frame ficam como pedido à UX/UI.
- Passar o `x-sura-status` das operações novas para `IMPLEMENTADO` e conferir a versão dos contratos contra a `dev`.
