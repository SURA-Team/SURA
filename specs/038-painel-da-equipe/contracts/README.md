# Contratos da SPEC-038

Esta pasta não substitui os contratos oficiais de [`docs/04-contratos/`](../../../docs/04-contratos/openapi/) (constituição, II). Ela resume o que muda em cada um e lista os casos de teste por cenário de aceite.

## Contrato de Gerenciamento de Tarefas, versão 0.4.0, nesta branch

Alterado em 2026-12-18, antes do código, sobre a versão 0.2.0 da SPEC-036; a 0.3.0 ficou com a SPEC-030, que entrou antes na `dev`. Com a implementação nesta branch, as operações novas estão `IMPLEMENTADO`.

| Operação | Rota | Permissão | Para quê |
| --- | --- | --- | --- |
| `getTeamAccess` (nova) | `GET /tasks/team/access` | `tasks.tasks.read` | A entrada do painel: `isManager` (D7) |
| `getTeamPanel` (nova) | `GET /tasks/team?propertyId=&sectorId=` | `tasks.tasks.read` | Histórias 1 e 4: indicadores, unidades, pessoas e `generatedAt` (D4, D8 e D9) |
| `listTeamMemberTasks` (nova) | `GET /tasks/team/members/{userId}/tasks?section=` | `tasks.tasks.read` | História 2: as tarefas de uma pessoa, no formato de `listMyTasks` (D5) |
| `getTask` (alterada) | `GET /tasks/{taskId}` | `tasks.tasks.read` | História 2: o gestor da equipe lê a tarefa atribuída, só leitura (D5) |

Também mudam: o código `TASK_TEAM_NOT_MANAGER` (403, `details` vazio), a resposta `TeamForbidden`, a tag `Equipe` e o texto de "Quem vê". Nenhum campo de operação existente muda.

Acrescentado durante a implementação: `propertyName`, obrigatório em `TeamMember`. Os TAR 38.08 e 38.16 mostram a propriedade de cada pessoa, e o painel não a trazia.

As rotas `/tasks/team/*` são registradas antes de `/tasks/{taskId}`, como `assignee-options`.

## Contrato de Estrutura Organizacional, nesta branch

`getOrganizationalManagerUnits` (nova): `GET /organizational-managers/managed-units?userId=`, interna, `x-sura-consumidor: [gerenciamento-de-tarefas]`. Devolve `units` com `propertyId`, `propertyName`, `sectorId`, `sectorName` e `source`, e `sectorManagers`, os principais de setor que respondem à pessoa, com `userId` no lugar de `source` (D2 e DEC-093).

`resolveOrganizationalManager` (alterada): parâmetro opcional `userId`, para o principal do setor não ser gestor de si mesmo (DEC-093). Sem ele, a operação responde como antes. A versão 1.0.0 fica.

## Contrato de Usuários, nesta branch

`listUserDirectory`: parâmetro opcional `sectorId`, repetido (até 50), que só vale com `propertyId` (D3). Sem ele, a operação responde como antes.

## Casos de teste por cenário

Os testes automatizados ficam em `tests/unit`, `tests/contract` e `tests/integration` de cada serviço, e `__tests__` no aplicativo. Os testes de contrato conferem as respostas contra os contratos acima.

### História 1: ver a situação da equipe

| Cenário | Caso | Camada |
| --- | --- | --- |
| 1.1 | Gestor com três pessoas: os quatro indicadores contam só as tarefas delas | `tasks-api` integração e contrato |
| 1.2 | Abertas, atrasadas, concluídas em 30 dias e percentual no prazo, com tarefas sem prazo fora da conta | unitário (domínio) e integração |
| 1.3 | Sem concluída com prazo: `onTimePercent` nulo, e o app mostra "sem dado" | integração e aplicativo |
| 1.4 | Cada pessoa com nome, foto, cargo, abertas e atrasadas, em ordem de nome, sem posição | contrato e aplicativo |
| 1.5 | Lembretes das pessoas fora dos indicadores e das contagens (SC-002) | integração |
| 1.6 | Não gestor: `getTeamAccess` devolve `isManager` falso; o painel devolve 403 `TASK_TEAM_NOT_MANAGER`; o app não mostra a entrada | integração, contrato e aplicativo |
| 1.7 | Pessoa sem tarefas aparece com 0 e 0 | integração |
| Borda | O próprio gestor, a devolvida, a tarefa passada ao gestor, a atribuída por alguém de fora e a que a equipe deu a alguém de fora | integração |
| SC-001 | Painel em até 3 s com 50 pessoas e 2.000 abertas | integração (carga) |
| SC-003 | Indicadores iguais à contagem manual | unitário e integração |

### História 2: ver as tarefas de uma pessoa

| Cenário | Caso | Camada |
| --- | --- | --- |
| 2.1 | `listTeamMemberTasks` devolve as tarefas da pessoa agrupadas, sem lembretes; sem abertas, a lista vazia | integração e contrato |
| 2.2 | `getTask` abre a tarefa da equipe ao gestor, com quem criou, prazo, status e origem | integração |
| 2.3 | Gestor sem papel na tarefa: o app não mostra ação, e `updateTask`, `changeTaskStatus` e `returnTask` devolvem 409 `TASK_ACTION_NOT_ALLOWED` | integração e aplicativo |
| 2.4 | Tarefa criada pelo gestor: ele tem as ações de quem criou | integração e aplicativo |
| 2.5 | Pessoa que saiu da equipe: some do painel; `listTeamMemberTasks` e `getTask` devolvem 404 `TASK_NOT_FOUND` | integração |
| FR-006 | Tarefa de fora da equipe e lembrete: `getTask` devolve 404 e registra `TaskAccessDenied` | integração |
| ADR-061 | Estrutura ou Usuários fora do ar: 503 (*fail closed*) | integração |

### História 3: atribuir tarefa a alguém da equipe

| Cenário | Caso | Camada |
| --- | --- | --- |
| 3.1 | "Atribuir tarefa" abre o formulário com a pessoa escolhida | aplicativo |
| 3.2 | A tarefa criada entra nos números da pessoa e nos indicadores | integração |
| 3.3 | Pessoa de outra propriedade: `canAssign` falso, o app mostra o TAR 38.16 e `createTask` recusa | integração, contrato e aplicativo |

### História 4: filtrar por propriedade e setor

| Cenário | Caso | Camada |
| --- | --- | --- |
| 4.1 | Gestor de duas unidades: o painel traz as duas em `units` e todas as pessoas | integração e aplicativo |
| 4.2 | `propertyId` e `sectorId` mudam indicadores e pessoas; unidade que não é dele devolve 400 | integração e contrato |
| 4.3 | Gestor de uma unidade só: o app não mostra o filtro | aplicativo |

### Outros serviços

| Caso | Camada |
| --- | --- |
| DEC-093: o principal do setor entra sozinho na equipe do principal da propriedade, e a tarefa dele passa a este na inativação | `org-api` unitário e contrato; `tasks-api` unitário e integração |
| `getOrganizationalManagerUnits`: principal da propriedade, principal do setor, adicionais fora, propriedade e setor inativos fora, não gestor com lista vazia, serviço não autorizado com 403 | `org-api` unitário e contrato |
| `listUserDirectory` com `propertyId` e `sectorId`: só os setores informados, `sectorId` sem `propertyId` devolve 400 | `users-api` contrato |
