# Contratos da SPEC-039

Esta pasta não substitui os contratos oficiais de [`docs/04-contratos/`](../../../docs/04-contratos/openapi/) (constituição, II). Ela resume o que muda e lista os casos de teste por cenário de aceite.

## Contrato de Gerenciamento de Tarefas, versão 0.5.0, nesta branch

Alterado em 2026-12-18, antes do código, sobre a versão 0.2.0 da SPEC-036. As duas operações novas estão `APROVADO_NAO_IMPLEMENTADO`. Nenhum campo de operação existente muda.

| Operação | Rota | Permissão | Para quê |
| --- | --- | --- | --- |
| `searchTasks` (nova) | `GET /tasks/search?q=&scope=&status=&assigneeId=&due=&dueFrom=&dueTo=` | `tasks.tasks.read` | Histórias 1 a 3: busca por texto e filtros, no que a pessoa vê (D1 a D6) |
| `listSearchAssignees` (nova) | `GET /tasks/search/assignees?scope=&search=` | `tasks.tasks.read` | História 3: as pessoas do filtro de responsável (D7) |

Também mudam: os schemas `TaskSearchItem`, `TaskSearchPage`, `TaskSearchStatus`, `TaskSearchDue` e `TaskSearchBox`, a tag `Busca` e a resposta `TeamForbidden` (403 `TASK_TEAM_NOT_MANAGER`, repetida igual à da SPEC-038). O README dos contratos registra a SPEC-039.

As rotas `/tasks/search*` são registradas antes de `/tasks/{taskId}`, como `assignee-options`.

**Junção com a `dev` (2026-12-19):** a SPEC-030 ficou com a 0.3.0 e a SPEC-038, com a 0.4.0; esta spec passou à 0.5.0. A tag, a resposta `TeamForbidden` e o código `TASK_TEAM_NOT_MANAGER` têm uma definição só, a da SPEC-038.

## Casos de teste por cenário

Os testes automatizados ficam em `tests/unit`, `tests/contract` e `tests/integration` do `tasks-api`, e `__tests__` no aplicativo. Os testes de contrato conferem as respostas contra o contrato acima.

### História 1: buscar uma tarefa pelo texto

| Cenário | Caso | Camada |
| --- | --- | --- |
| 1.1 | Resultado com título, prazo, status, quem criou, responsável e bloco | integração e contrato |
| 1.2 | "lampada", "LÂMPADA" e "Lâmpada" encontram as mesmas tarefas; só o começo das palavras casa | unitário (domínio) e integração |
| 1.3 | `q` de uma letra sem filtro: 400 `VALIDATION_ERROR` no campo `q`; o app mostra a orientação do TAR 39.06 sem chamar | contrato e aplicativo |
| 1.4 | Abertas pelo prazo, sem prazo no fim, depois concluídas da mais recente para a mais antiga | integração |
| 1.5 | Concluída há mais de 30 dias aparece na busca e não em Minhas tarefas | integração |
| 1.6 | O resultado abre o detalhe, com as ações do papel | aplicativo |
| 1.7 | Nenhum resultado: estado vazio com "limpar filtros" | aplicativo |
| 1.8 | Rolar carrega a página seguinte, sem repetir item | integração e aplicativo |
| SC-001 | Primeira página em até 2 s com 10 mil tarefas visíveis | integração (carga) |
| D2 | O texto da tarefa criada ou editada é gravado na mesma transação; a rotina preenche as antigas | unitário e integração |

### História 2: só o que a pessoa pode ver

| Cenário | Caso | Camada |
| --- | --- | --- |
| 2.1 | Terceiro que não é gestor não encontra tarefa alheia | integração e contrato |
| 2.2 | Lembrete de outra pessoa, nem do gestor dela, aparece | integração |
| 2.3 | Gestor com `scope=team` encontra as tarefas da equipe, só leitura, e nunca os lembretes dela | integração |
| 2.4 | `scope=mine` do gestor traz só os lembretes dele e o que criou ou recebeu; `scope=team`, só o atribuído à equipe | integração |
| 2.5 | Não gestor: o filtro "Minhas / Equipe" não aparece; `scope=team` direto na API devolve 403 `TASK_TEAM_NOT_MANAGER` | aplicativo e contrato |
| 2.6 | Tarefa que a pessoa deixou de ver (troca, devolução, transferência) some da busca | integração |
| 2.7 | Lembrete excluído e tarefa expurgada pela guarda não aparecem | integração |
| 2.8 | Busca direta na API devolve só o que `getTask` abriria; nenhum parâmetro amplia o alcance (SC-002) | contrato e integração |
| ADR-061 | Em `scope=team`, Estrutura ou Usuários fora do ar: 503 | integração |

### História 3: filtrar por status, responsável e prazo

| Cenário | Caso | Camada |
| --- | --- | --- |
| 3.1 | `status` soma os valores; "Devolvida" é `returned_at` preenchido | integração |
| 3.2 | `listSearchAssignees` traz só quem é responsável de tarefa visível, e `assigneeId` filtra | integração e contrato |
| 3.3 | `due=overdue` traz só as abertas com prazo vencido | integração |
| 3.4 | `today`, `next7Days` e `noDueDate` | unitário e integração |
| 3.5 | `dueFrom` e `dueTo`, inclusivos; `due` junto com o período devolve 400; `dueTo` antes de `dueFrom` devolve 400 | contrato e integração |
| 3.6 | Só filtros, sem texto: a busca acontece (TAR 39.09); sem texto e sem filtro, 400 | contrato e aplicativo |
| 3.7 | Filtros combinados sem resultado: estado vazio com "limpar filtros" | aplicativo |

### Casos de borda

| Caso | Camada |
| --- | --- |
| A devolvida aparece para quem criou, com "Devolvida", e não para quem devolveu | integração |
| A busca não procura no texto da conversa de origem | integração |
| Sem conexão: aviso do TAR 39.12; falha do servidor: aviso do TAR 39.11 com "tentar de novo" | aplicativo |
