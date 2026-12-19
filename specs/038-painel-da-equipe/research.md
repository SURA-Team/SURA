# Pesquisa: Painel da equipe

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md)

Cada item traz a decisão do [plano](plan.md), o motivo, as alternativas e como desfazer. São propostas do Tech Lead no modo direto (2026-12-18), listadas para veto.

## D1. Equipe derivada a cada pedido, sem tabela nem cache

**Decisão:** o `tasks-api` não guarda a equipe nem uma cópia do vínculo. A cada pedido do painel, da lista de uma pessoa ou da leitura de uma tarefa da equipe, ele consulta Estrutura Organizacional e Usuários (ADR-061, item 2). Nenhuma migração.

**Motivo:** a propriedade e o setor guardados na tarefa podem estar defasados em até 15 minutos (ADR-046, item 5). Usar essa cópia faria o painel e o detalhe discordarem depois de uma transferência e manteria a pessoa transferida visível ao gestor antigo (FR-009, `RN-ORG-117` e `RN-ORG-118`).

**Alternativas:** cache de vida curta ou réplica. O ADR-061 descartou as duas.

**Como desfazer:** um cache de 30 a 60 segundos por gestor, se a medida do SC-001 pedir.

## D2. `getOrganizationalManagerUnits` em Estrutura Organizacional

**Decisão:** operação interna nova, `GET /organizational-managers/managed-units?userId=`, só para `gerenciamento-de-tarefas` (ADR-031). Devolve cada par (propriedade, setor) de que a pessoa é gestor, com os nomes e a fonte (`sector` ou `property`), pela mesma regra de `resolveOrganizationalManager`:

- o setor em que ela é o responsável específico principal (`RN-ORG-114`);
- cada setor ativo de uma propriedade ativa em que ela é o responsável principal e que não tem principal específico (`RN-ORG-115`).

Os responsáveis principais de setor que respondem a ela vêm à parte, em `sectorManagers` (DEC-093): ela é gestora só deles, e não do setor inteiro. Em separado, quem ignorar o campo vê de menos, e não de mais. `resolveOrganizationalManager` ganha `userId` opcional, para a mesma regra valer na inativação (DEC-024 q2).

**Motivo:** o ADR-061 prevê uma rota interna só para os pares. Os nomes vêm de uma vez porque o filtro (TAR 38.09) precisa deles, e o `tasks-api` não deve consultar Estrutura de novo só para isso. Esta spec chamava a operação de `getUserManagedUnits`, o nome que o ADR-061 dava à rota da SPEC-002. A SPEC-002 entrou antes na `dev` com uma `getUserManagedUnits` própria (`GET /managed-units/{userId}`, para o Serviço de Arquivos), que devolve as responsabilidades diretas, inclusive as adicionais, e não o gestor organizacional. Como as regras são outras, a rota desta spec continua separada e passou a `getOrganizationalManagerUnits` no merge da `dev` de 2026-12-19, porque um contrato não pode repetir o `operationId`.

**Estado do código:** a operação está em `organizational_manager_queries.py` do `org-api`, com as duas fontes (`RN-ORG-114` e `RN-ORG-115`) e os responsáveis principais de setor (DEC-093).

**Alternativas:** estender `resolveOrganizationalManager`, que responde "quem é o gestor deste par" e não "de quais pares ele é gestor", o inverso.

**Como desfazer:** trocar por uma operação por propriedade.

## D3. Equipe pela busca de Usuários com `sectorId`

**Decisão:** o `tasks-api` chama `listUserDirectory` uma vez por propriedade, com `propertyId` e `sectorId` repetido, e paginado em 100. O filtro `sectorId` é novo, opcional e só vale com `propertyId`. O gestor sai do resultado.

**Motivo:** `listUserDirectory` já devolve só ativos, com `propertyId`, `sectorId`, `jobTitleId` e `photoFileId`, que é o que a lista mostra. O gestor de uma propriedade com 12 setores faria 12 chamadas por setor; por propriedade, é uma. O contrato de Usuários tem o parâmetro.

**Alternativas:** `lookupUserDirectory` por identificador (não responde "quem está no setor") e uma operação de equipe em Usuários (ADR-061 prefere o par já existente).

**Como desfazer:** operação própria de Usuários, sem mudar o contrato de Tarefas.

## D4. Indicadores numa consulta só

**Decisão:** uma consulta agregada sobre `tasks`, filtrada por `assignee_id` na equipe (até 200 ids), `deleted_at is null` e `created_by <> assignee_id` (nunca lembrete). A devolvida não entra: não tem `assignee_id`. Ela devolve, por pessoa, as abertas e as atrasadas, e a soma para os indicadores:

- `open`: `status <> 'done'`;
- `overdue`: aberta com o prazo vencido, pela regra de `overdue` da SPEC-035 (D7) no fuso `TASKS_TIME_ZONE`;
- `completedLast30Days`: `status = 'done'` e `completed_at` nos últimos 30 dias;
- `onTimePercent`: entre as concluídas nesse período com `due_date`, as concluídas até o prazo sobre o total.

**Motivo:** SC-001 e SC-003. Os índices parciais `ix_tasks_open_assignee` e `ix_tasks_done_assignee` da SPEC-036 já cobrem as duas pontas; 2.000 abertas e 50 pessoas cabem numa passagem.

**"Até o prazo":** com `due_time`, concluída no mesmo minuto do prazo ou antes; sem `due_time`, concluída no dia do prazo ou antes (data no fuso de referência).

**Como desfazer:** uma tabela de resumo mantida pelos casos de uso, se a consulta não bastar.

## D5. Três operações no contrato de Tarefas e `getTask` aberto

**Decisão:** versão 0.3.0 com `getTeamAccess`, `getTeamPanel` e `listTeamMemberTasks`. A lista da pessoa devolve o mesmo formato de `listMyTasks` (`TaskListPage`, grupos e contagens). `getTask` ganha uma terceira via de leitura: o gestor da equipe do responsável, para tarefa atribuída e nunca para lembrete.

**Motivo:** o detalhe, o `ETag` e o cálculo do atraso já existem. As ações aparecem pelo papel na tarefa (SPEC-036, D14): o gestor que não criou nem recebeu a tarefa não tem nenhuma, e o servidor recusa a chamada direta (409). Quando ele mesmo criou a tarefa, tem as ações de quem criou (TAR 38.14), sem regra nova.

**Alternativas:** um detalhe próprio da equipe (`getTeamTask`). Duplicaria a resposta e o ETag sem ganho.

**Como desfazer:** trocar a via de leitura por uma operação de leitura própria.

## D6. Códigos de recusa

**Decisão:** quem não é gestor e pede o painel ou as tarefas de uma pessoa recebe 403 `TASK_TEAM_NOT_MANAGER`, com `details` vazio (ADR-061, item 4; ADR-019 revisto). A pessoa fora da equipe, ou inexistente, e a tarefa fora da equipe recebem 404 `TASK_NOT_FOUND`. A alteração de tarefa que o gestor lê e não criou recebe 409 `TASK_ACTION_NOT_ALLOWED`.

**Como desfazer:** 403 `FORBIDDEN` com permissão própria exigiria criar a permissão, conceder aos perfis e mudar o contrato (ADR-061).

## D7. `getTeamAccess` não é erro

**Decisão:** `GET /tasks/team/access` devolve 200 com `isManager`. O aplicativo o chama ao abrir o menu para mostrar a entrada (TAR 38.07).

**Motivo:** a entrada não pode depender de tratar um 403 como resposta normal. Custa uma consulta a Estrutura, sem Usuários.

**Como desfazer:** usar o 403 do painel.

## D8. Percentual inteiro

**Decisão:** `onTimePercent` é inteiro de 0 a 100, arredondado ao mais próximo (metade para cima); nulo quando nenhuma concluída do período tem prazo, e o aplicativo mostra "sem dado" (TAR 38.03). Pendência P2 da PO.

**Como desfazer:** devolver uma casa decimal; o campo vira `number`.

## D9. `canAssign` e a lista sem paginação

**Decisão:** o servidor marca `canAssign` quando a pessoa é da mesma propriedade do gestor; `createTask` aplica a mesma regra e recusa o resto (FR-007, SPEC-035, D5). O painel devolve até 200 pessoas numa resposta só, ordenadas pelo nome.

**Motivo:** o SC-001 fala em 50 pessoas, e o app não calcula regra. O limite de 200 é folga para a equipe de uma propriedade grande.

**Como desfazer:** paginar `members`, com o campo opcional `pagination`.

## D10 e D11. Telas e entrada

**Decisão:** o painel fica em `app/tasks/team/index.jsx`, as tarefas da pessoa em `app/tasks/team/[userId].jsx`; o detalhe e o formulário são os de `app/tasks`. "Atribuir tarefa" abre `app/tasks/new.jsx` com o responsável já escolhido. A entrada do menu usa `getTeamAccess` e fica abaixo de Minhas tarefas; enquanto a SPEC-037 não define essa entrada, o painel abre pela rota, como Minhas tarefas fez na SPEC-036.

**Motivo:** TAR 38.07 é acrescentado sobre o TAR 37.07; empilhar nas duas specs passaria de um nível sem merge (regra 4 do `AGENTS.md`).

## D12. Logs

**Decisão:** uma linha JSON por pedido do painel, com o número de unidades, o de pessoas, a latência de cada dependência e a correlação. Nunca nomes nem títulos.
