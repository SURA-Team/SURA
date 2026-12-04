# Contratos da SPEC-035

Esta pasta não substitui os contratos oficiais de [`docs/04-contratos/`](../../../docs/04-contratos/openapi/) (constituição, II). Ela resume o que muda em cada um e lista os casos de teste por cenário de aceite.

## Contrato novo, já nesta branch

[Contrato OpenAPI de Gerenciamento de Tarefas](../../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml), versão 0.1.0, registrado no `redocly.yaml`:

| Operação | Rota | Para quê |
| --- | --- | --- |
| `createTask` | `POST /tasks` | Histórias 1, 2 e 3: cria tarefa ou lembrete, com `Idempotency-Key` (D8) |
| `getTask` | `GET /tasks/{taskId}` | Quem vê (D4): 404 `TASK_NOT_FOUND` para os demais |
| `listAssigneeOptions` | `GET /tasks/assignee-options` | Escolha do responsável (D5) |

Permissões do catálogo `tasks`, sem escopo e concedidas a todos os perfis (D3 e ADR-045): `tasks.tasks.create`, em `createTask` e `listAssigneeOptions`, e `tasks.tasks.read`, em `getTask`.

Junto vão o código `TASK_NOT_FOUND` no catálogo do [ADR-019](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e no [README dos contratos](../../../docs/04-contratos/openapi/README.md).

## Acréscimos nos outros contratos

Feitos nesta branch em 2026-12-04, sobre a SPEC-022 empilhada (D13), antes do `/speckit-tasks` e de qualquer código, por decisão do Tech Lead. Todos são acréscimos, sem remover rota ou campo, e não precisam de ADR (constituição, II). Só o de Autenticação e Acessos ainda não entrou.

`listUserDirectory` e `lookupUserDirectory` passam a `AJUSTE_APROVADO`, e `resolveOrganizationalManager` nasce `APROVADO_NAO_IMPLEMENTADO`. `lookupJobTitlesByIds` e `issueFileReadUrl` continuam `IMPLEMENTADO`: mudam só a lista de consumidores, como na SPEC-022.

| Contrato | Operação | Acréscimo | Motivo |
| --- | --- | --- | --- |
| [Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) | `listUserDirectory` | `gerenciamento-de-tarefas` em `x-sura-consumidor`; parâmetro opcional `propertyId`, que devolve só os ativos dessa propriedade | Escolha do responsável sem varrer todo o diretório (D5; SC-006) |
| Usuários | `lookupUserDirectory` | `gerenciamento-de-tarefas` em `x-sura-consumidor` | Validação da atribuição (D5) e reconciliação (D10) |
| Usuários | `UserDirectoryEntry` | Campo opcional `sectorId`, do vínculo oficial | Gestor organizacional pelo setor na inativação (D10 e D11) |
| [Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) | `lookupJobTitlesByIds` | `gerenciamento-de-tarefas` em `x-sura-consumidor` | Nome do cargo na escolha (D5) |
| Estrutura Organizacional | `resolveOrganizationalManager` (nova, `Interno`) | `GET /organizational-managers/resolve?propertyId=&sectorId=`, com o consumidor `gerenciamento-de-tarefas`. `sectorId` opcional. Devolve `managerId` (ou nulo) e `source` (`sector`, `property` ou nulo), pelo `RN-ORG-113` a `RN-ORG-116`. Propriedade inexistente ou inativa devolve `managerId` nulo, sem erro. Até o `org-api` guardar os responsáveis do setor, só a fonte `property` | Troca automática na inativação (D11) |
| [Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml) | `issueFileReadUrl` | `gerenciamento-de-tarefas` em `x-sura-consumidor` | Foto na escolha (D5) |
| [Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) | `ServiceIdentifier` (SPEC-004) | Valor `gerenciamento-de-tarefas` | Token de serviço (ADR-031). Entra pela spec que receber merge depois, entre esta e a SPEC-004 |

No código, cada operação interna acrescenta o consumidor à lista do serviço de destino (`INTERNAL_OPERATION_CONSUMERS` ou equivalente), como a SPEC-022 fez para o `chat`.

## Casos de teste por cenário

Camadas: **U** unitário, **C** contrato (`TestClient` contra o contrato oficial), **I** integração (PostgreSQL do Compose), **A** aplicativo (Jest e React Native Testing Library), **M** verificação manual, com o resultado na descrição do PR.

### História 1 — Lembrete

| Cenário | Caso | Camadas |
| --- | --- | --- |
| 1.1 | `createTask` só com `title`: 201, `status = todo`, `reminder = true`, `assigneeId = createdById`, sem `dueDate` | U, C |
| 1.2 | Com `description`, `dueDate` e com e sem `dueTime`: 201 com os mesmos valores | C, I |
| 1.3 | `title` ausente, vazio ou só com espaços: 400 `title`/`required`; o formulário mantém os outros campos | U, C, A |
| 1.4 | `getTask` de um lembrete por outra pessoa, inclusive o gestor organizacional de quem criou: 404 `TASK_NOT_FOUND`, com o evento `TaskAccessDenied` | C, I |
| 1.5 | Sucesso: aviso flutuante e volta para a tela de origem | A |

### História 2 — Atribuir

| Cenário | Caso | Camadas |
| --- | --- | --- |
| 2.1 | `listAssigneeOptions`: só os ativos da propriedade de quem pede, sem ele mesmo, com `name`, `jobTitleName` e `photoUrl`; `search` por nome sem acento; Arquivos ou Estrutura indisponível tira só o campo | C (Usuários, Estrutura e Arquivos dublados) |
| 2.2 | `createTask` com colega da mesma propriedade: 201, `reminder = false`, `createdById` gravado | C, I |
| 2.3 | `getTask` por quem criou e pelo responsável: 200; por um terceiro: 404 | C, I |
| 2.4 | `assigneeId` de outra propriedade, inativo ou inexistente: 400 `assigneeId`/`assignee_not_eligible`, mesma resposta nos três, nenhuma linha gravada | U, C, I |
| 2.5 | `assigneeId` igual a quem cria: lembrete | U, C |
| 2.6 | Sem `assigneeId`: lembrete | U, C |
| 2.7 | Lista vazia: estado vazio, com a opção do lembrete | C, A |
| 2.8 | `dueDate` anterior a hoje, ou hoje com `dueTime` passada no fuso `TASKS_TIME_ZONE`: 201 com `overdue = true`; hoje sem hora: `overdue = false` | U, C |

### História 3 — A partir do Chat

| Cenário | Caso | Camadas |
| --- | --- | --- |
| 3.1 | Rota do formulário com o texto e a origem: título e descrição preenchidos, origem visível e editável antes de salvar | A |
| 3.2 | /tarefa com texto abre o formulário com a conversa como origem | A, no plano da SPEC-030 |
| 3.3 | Texto maior que 200 caracteres: o título recebe o começo, até 200 caracteres, sem quebra de linha, e a descrição recebe o texto inteiro | U (modelo do formulário), A |
| 3.4 | Sucesso com origem: aviso flutuante, volta para a conversa e aviso "Fulano criou a tarefa X" | A, mais o plano da SPEC-030 (D9) |
| 3.5 | Participante abre o link: a conversa abre na mensagem | A, M; depende da SPEC-030 |
| 3.6 | Quem não participa: "Mensagem do Chat" sem link e sem conteúdo | A, M; depende da SPEC-030 |
| 3.7 | Mensagem apagada ou removida: aviso da SPEC-031; a tarefa continua | A, M; depende da SPEC-031 |
| 3.8 | Cancelar: nenhuma chamada a `createTask` e nada na conversa | A |

### História 4 — Histórico

| Cenário | Caso | Camadas |
| --- | --- | --- |
| 4.1 | Criação grava um item `created`, com autor, `occurred_at` e os valores iniciais em `changes`, na mesma transação; o evento `TaskCreated` sai na auditoria | U, I |
| 4.2 | Nenhuma rota de histórico no contrato nem na aplicação (varredura de `app.openapi()`); `UPDATE` e `DELETE` em `task_history` com `sura_tarefas_app` falham com erro de permissão | C, I |
| 4.3 | Troca automática pela reconciliação grava `assignee_changed_by_system` com o motivo, o anterior e o novo | U, I |
| 4.4 | Criação com `source` grava em `changes` só `type`, `conversationId` e `messageId` | U, I |

### Casos de borda e requisitos sem cenário próprio

| Origem | Caso | Camadas |
| --- | --- | --- |
| Permissões (D3) | Sem `tasks.tasks.create`, `createTask` e `listAssigneeOptions` dão 403 `FORBIDDEN` com `details.requiredPermission`, e nada é criado; sem `tasks.tasks.read`, `getTask` dá 403; a Auth API indisponível dá 503 | U, C |
| Permissões (D3) | O registro do catálogo envia as duas permissões, sem escopo; o comando de concessão acrescenta as duas a todos os perfis, não retira nada, gera um evento por perfil alterado e não muda nada na segunda execução | U, I (`users-api`) |
| Permissões (D3) | O aplicativo esconde a criação sem `tasks.tasks.create` e mostra o aviso de acesso negado no 403 | A |
| FR-014, toque duplo | Dois `createTask` com a mesma `Idempotency-Key`: 201 e depois 200 com a mesma tarefa; uma linha, um item de histórico e um evento. Também em pedidos simultâneos | C, I |
| Sem conexão e erro do servidor | O formulário mantém o que foi digitado; a nova tentativa usa a mesma chave | A |
| Colega inativado com o formulário aberto | 400 `assignee_not_eligible`; o formulário mantém o resto e reabre a escolha | C, A |
| FR-017, inativação | Tarefa vai ao gestor ativo; sem gestor, ou com o gestor sendo o inativado, vai a quem criou; com quem criou também inativo, vai ao gestor ativo de quem criou e, sem ele, fica como está, com o aviso no log (DEC-035); lembrete excluído e fora do `getTask`, com o histórico mantido | U, I |
| FR-018, transferência | Tarefa volta a quem criou; lembrete fica com ele | U, I |
| Reconciliação com Usuários ou Estrutura indisponível | Nada muda; a passagem termina com código de saída 1 | U |
| FR-016, guarda | O expurgo apaga a tarefa concluída há mais de 5 anos e o histórico dela, mantém a aberta e a concluída há menos, e usa `deleted_at` para o lembrete excluído | I |
| SC-004 | Nenhum campo de `Task` traz conteúdo de conversa | C |
| SC-006 | `listAssigneeOptions` com 300 ativos dublados responde em até 2 s no ambiente local | M |
