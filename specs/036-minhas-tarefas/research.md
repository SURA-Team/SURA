# Pesquisa: Minhas tarefas

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-08

As decisões D1 a D15 são técnicas, do Tech Lead (ADR-039, item 4). Três delas foram tomadas pelo Tech Lead em 2026-12-08, no planejamento, a partir de uma proposta com recomendação: a permissão `tasks.tasks.update` (D2), o status da tarefa devolvida (D5) e a tarefa devolvida cujo criador é inativado (D13). As duas de mão única estão nas revisões de 2026-12-08 do [ADR-047](../../docs/02-arquitetura/adrs/ADR-047-quem-atribui-e-quem-ve-tarefas.md) e do [ADR-046](../../docs/02-arquitetura/adrs/ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md). A revisão de 2026-12-14 alinhou esta pesquisa ao código da SPEC-035, aos frames de 2026-12-09 e à DEC-051 e à DEC-052; as decisões D16 a D21, tomadas nela, estão no [plano](plan.md), seção "Decisões de 2026-12-14". Aqui, "bloco" é o `box` do contrato; na tela, ele é uma aba (DEC-052 q1).

As decisões D1 a D15 da [pesquisa da SPEC-035](../035-criar-e-atribuir-tarefa/research.md) continuam valendo e são citadas como "SPEC-035, D*n*".

## Situação atual

| Parte | O que existe | Lacuna |
| --- | --- | --- |
| Serviço de Tarefas | Implementado pela SPEC-035 (#177), já na `dev` e nesta branch: `tasks-api`, tabelas `tasks` e `task_history`, três operações, reconciliação e guarda | Nenhuma lista, edição, mudança de status, devolução nem exclusão pela pessoa |
| Modelo da tarefa | `assignee_id` obrigatório; `status` com `todo`, `inProgress` e `done`; `completed_at` e `deleted_at` previstos; lembrete derivado de `created_by = assignee_id` (SPEC-035, D6) | Sem versão para concorrência, sem os dados da devolução, e `assignee_id` não aceita nulo |
| Controle otimista | `ETag` no formato `"v<versão>"` e `If-Match`, com 412 `PRECONDITION_FAILED` e 428 `PRECONDITION_REQUIRED`, em Estrutura Organizacional (ADR-017, `org_api/api/etag.py`). No aplicativo, `app/links/properties/[type].jsx` guarda o `ETag` e trata o 412 | Nenhum no contrato de Tarefas |
| Ação recusada pela regra | `CONVERSATION_ACTION_NOT_ALLOWED` (409), do Chat, para quem vê a conversa mas não pode fazer a ação (ADR-019) | Nenhum código em Tarefas |
| Nome e foto das pessoas | `lookupUserDirectory` devolve nome, situação e `photoFileId` de qualquer usuário, ativo ou não, com o consumidor `gerenciamento-de-tarefas`; `issueFileReadUrl` também já o aceita (SPEC-035) | — |
| Rede no aplicativo | `services/network` (`isOnline`) e os estados de offline do Chat (`ChatLoadStates`) | — |
| Frames | Página SPEC 036 do Figma, frames 36.01 a 36.26 (spec, "Telas e frames do Figma"). Em 2026-12-14, o plano foi conferido com os frames 36.01, 36.03, 36.04, 36.07, 36.10 a 36.15, 36.20 e 36.24 | A conferência da tela pronta fica no `tasks.md` (D14) |

## D1. A spec amplia o `tasks-api` e o contrato da SPEC-035

**Decisão** (Tech Lead, 2026-12-08):

- Tudo entra no `tasks-api` da SPEC-035, sem serviço novo, com uma segunda migração depois da dela.
- O [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml) passa a 0.2.0, com cinco operações novas: `listMyTasks`, `updateTask`, `changeTaskStatus`, `returnTask` e `deleteTask`.
- `assigneeId` deixa de ser obrigatório em `Task`, porque a tarefa devolvida fica sem responsável. Não precisa de ADR: a constituição (II) exige ADR para mudar um campo que outro serviço ou o app publicado usa. `createTask` e `getTask` já estão na `dev`, mas nenhum outro serviço as consome, e o `tasks-api` e as telas de tarefa ainda não chegaram à `main` (conferido em 2026-12-14). Os campos novos da resposta são opcionais ou de presença garantida pelo servidor.

**Motivo:** o módulo é um serviço só (HLD, seção 5.3), e a SPEC-035 já deixou as colunas e índices de que esta spec precisa (`completed_at`, `deleted_at` e o índice parcial de `assignee_id`).

**Alternativas descartadas:** manter `assigneeId` obrigatório e guardar quem criou como responsável na devolução, porque a tarefa viraria lembrete pela regra da SPEC-035 (D6) e sairia de Enviadas, contra o cenário 1 da história 4.

## D2. Permissão `tasks.tasks.update`

**Decisão** (Tech Lead, 2026-12-08; revisão do ADR-047):

- O catálogo `tasks` ganha a terceira permissão, sem escopo: `tasks.tasks.update`, para alterar as próprias tarefas. Ela vale em `updateTask`, `changeTaskStatus`, `returnTask` e `deleteTask`. `listMyTasks` exige `tasks.tasks.read`.
- A permissão não decide quem faz cada alteração. Isso é do papel na tarefa (quem criou ou responsável) e fica no domínio (D6 a D9); a ação que não cabe a quem pede dá 409 `TASK_ACTION_NOT_ALLOWED` (D8).
- O comando `python -m users_api.grant_permissions_to_all_roles`, da SPEC-035, passa a conceder as três permissões. Como é idempotente, rodá-lo de novo num ambiente que já tem as duas primeiras só acrescenta a terceira. A carga local (`seed_local.py`) concede as três.
- O registro do catálogo (`register_permission_catalog.py`) envia as três.

**Motivo:** o princípio IV da constituição exige permissão do ADR-007 em toda operação. Com a permissão própria, um perfil só de consulta é configuração, sem código. O ADR-047 é revisto, e não substituído, porque a DEC-023 não muda: só cresce a lista de permissões concedidas a todos.

**Alternativas descartadas:** reaproveitar `tasks.tasks.read`, porque muda o sentido de "consultar"; um ADR novo, porque espalharia a mesma decisão por dois ADRs.

## D3. Lista por bloco: `listMyTasks`

**Decisão** (Tech Lead, 2026-12-08):

- **Operação:** `GET /tasks?box=&section=&page=&pageSize=`, uma chamada por bloco. A tela mostra uma aba por vez (DEC-052 q1) e pede o bloco da aba ao abri-la (D16).
- **Blocos**, todos sem os excluídos (`deleted_at` nulo):
  - `reminders`: `created_by = eu` e `assignee_id = eu`;
  - `received`: `assignee_id = eu` e `created_by <> eu`. Inclui a tarefa que chegou ao gestor pela inativação (SPEC-035, D10);
  - `sent`: `created_by = eu` e (`assignee_id <> eu` ou `assignee_id` nulo). A devolvida fica aqui.
- **Seções:**
  - `open` (padrão): não concluídas, ordenadas pelo grupo e, dentro dele, pelo prazo (D11). Cada item traz `dueGroup`;
  - `completed`: `status = done` e `completed_at >= agora − 30 dias`, contados como instante e não como dia do calendário, da mais recente para a mais antiga. O aplicativo só a pede quando a pessoa abre o grupo Concluídas.
- **Contagens:** cada resposta traz `counts` do bloco inteiro (`overdue`, `today`, `upcoming`, `noDueDate` e `completed`), numa consulta de agregação. Elas servem aos títulos dos grupos, ao grupo Concluídas recolhido e ao estado vazio, sem carregar todas as páginas.
- **Paginação:** a de Usuários e da SPEC-035, padrão 50 e máximo 100. Acima da última página, havendo resultados, devolve a última (contrato, `Page`). A página segue a ordem de grupos, e o aplicativo desenha o título de cada grupo quando o primeiro item dele chega.

**Motivo:**

- O SC-001 pede a tela em até 2 segundos com até 200 itens abertos. Uma chamada, de uma página, com uma consulta, uma agregação e uma consulta a Usuários, fica dentro disso.
- Agrupar, ordenar e marcar o atraso no servidor segue o princípio VIII: o grupo depende do fuso de referência (D11), que é do servidor.
- O caso "muitos itens" pede carregar aos poucos dentro de cada bloco, e uma chamada por bloco é o que pagina de forma independente.

**Alternativas descartadas:**

- Uma chamada com os três blocos: não pagina cada bloco sozinho.
- Uma chamada por grupo (`overdue`, `today`…): 12 chamadas para abrir a tela.
- Devolver tudo sem paginar: viola o caso de borda "muitos itens".
- Agrupar no aplicativo: o "Hoje" e o atraso ficariam no relógio e no fuso do aparelho.

## D4. Concorrência: versão, `ETag` e `If-Match`

**Decisão** (Tech Lead, 2026-12-08):

- **Versão:** coluna `version`, inteira, que nasce 1. Toda alteração, da pessoa ou do sistema (troca do responsável e exclusão do lembrete na reconciliação), soma 1. Atualizar só a propriedade e o setor guardados não soma (D19).
- **No contrato:** `getTask`, `updateTask` e `changeTaskStatus` devolvem o `ETag` `"v<version>"`, o mesmo padrão do ADR-017 e do `org-api` (`api/etag.py`). `Task` e os itens de `listMyTasks` trazem `version`, para o círculo da lista concluir sem consultar o detalhe.
- **Nas alterações:** `updateTask`, `changeTaskStatus`, `returnTask` e `deleteTask` exigem `If-Match`. A ausência dá 428 `PRECONDITION_REQUIRED`, e a divergência, 412 `PRECONDITION_FAILED` (FR-012).
- **Gravação:** `UPDATE ... WHERE id = :id AND version = :esperada`. Zero linhas atualizadas com a tarefa existente é 412.
- **Toque duplo** (caso de borda): `changeTaskStatus` com o status que a tarefa já tem devolve 200, sem nova versão nem histórico, antes de conferir o `If-Match`. Concluir duas vezes conclui uma vez só. Nos pedidos simultâneos, a gravação do segundo falha pela versão; o caso de uso lê a tarefa de novo, noutra unidade de trabalho, e, se o status já é o pedido, devolve 200 em vez de 412 (análise de 2026-12-08).
- **Quem deixou de ver a tarefa** recebe 404, e não 412, porque a regra de quem vê (ADR-047) é conferida antes da versão. É o caso do antigo responsável que conclui depois da troca. O 412 fica para quem continua vendo: por exemplo, quem criou salva a edição depois de o responsável concluir. Se a gravação falhar pela versão, a nova leitura confere de novo quem vê (análise de 2026-12-14).
- **Pedido que não muda nada** (`updateTask` com os mesmos valores): 200, sem nova versão nem histórico, mesmo com `If-Match` desatualizado, porque não há o que gravar. Sem `If-Match`, continua 428.
- **Aplicativo:** no 412, consulta a tarefa de novo e mostra o detalhe atualizado, com o aviso do frame 36.15. Na edição, o frame sai do formulário e volta ao detalhe ("Sua mudança não foi salva"); o texto digitado só é mantido sem conexão (spec, casos de borda). No 404, avisa que a tarefa não está mais disponível e volta para a lista.

**Motivo:** o FR-012 pede recusar a alteração sobre uma versão que já mudou, e o padrão já existe no acervo (códigos transversais do ADR-019). A versão incrementada pela reconciliação cobre o caso de borda das duas pessoas que mudam a mesma tarefa ao mesmo tempo, e também a troca automática.

**Alternativas descartadas:** `version` no corpo com 409 próprio, porque cria um segundo padrão para o mesmo problema; comparar `updatedAt`, porque dois pedidos no mesmo milissegundo passariam; aceitar a última gravação, porque contraria o FR-012.

## D5. Devolução: `returnTask`

**Decisão** (Tech Lead, 2026-12-08; o status, decidido no planejamento, entrou no FR-009):

- **Operação:** `POST /tasks/{taskId}/return`, com `reason` de 1 a 500 caracteres, aparado nas pontas. Vazio dá 400 `reason`/`required`.
- **Quem e quando:** só o responsável, só na tarefa não concluída que outra pessoa criou. Lembrete, tarefa concluída e pedido de quem criou dão 409 `TASK_ACTION_NOT_ALLOWED` (D8).
- **Efeito**, numa transação:
  - `assignee_id`, `assignee_property_id` e `assignee_sector_id` ficam nulos;
  - `returned_by`, `returned_at` e `return_reason` são preenchidos;
  - `status` volta para `todo`;
  - `version` soma 1;
  - item `returned` no histórico, com o motivo (D12), e evento `TaskReturned` na auditoria, sem o motivo.
- **Resposta:** 204, porque quem devolveu deixa de ver a tarefa. Um `getTask` dele depois dá 404.
- **Marca "Devolvida":** `returned` na resposta é `assignee_id` nulo; `returnInfo` traz quem devolveu, quando e o motivo. A marca sai quando quem criou escolhe um responsável (D6). Quando quem criou conclui a devolvida, ela continua sem responsável e com a marca, agora na seção de concluídas (DEC-051 q1): o item mostra "Devolvida por <pessoa>", e o detalhe, o selo Concluída e a ação Reabrir (DEC-052 q3).
- **Quem vê:** só quem criou, em Enviadas (contrato, "Quem vê").
- **Reconciliação e guarda:** a reconciliação da SPEC-035 ignora as tarefas sem responsável no passo do responsável (D13). A guarda continua contando da conclusão; a devolvida aberta nunca é apagada.

**Motivo:** sem responsável, ninguém poderia mudar a tarefa entre A fazer e Em andamento (FR-006), e o novo responsável receberia uma tarefa "Em andamento" que não começou. Guardar a devolução em colunas da tarefa, e não só no histórico, deixa a lista e o detalhe mostrarem o motivo sem ler o histórico, que no MVP não tem rota (SPEC-035, D2).

**Alternativas descartadas:** manter o status (opção apresentada ao Tech Lead e não escolhida); um status `returned`, porque mistura a marca com o andamento e mudaria o enum do contrato e as regras de FR-005 e FR-006; tabela própria de devoluções, porque só a devolução vigente é mostrada.

## D6. Edição e troca de responsável: `updateTask`

**Decisão** (Tech Lead, 2026-12-08):

- **Operação:** `PATCH /tasks/{taskId}`, só com os campos enviados: `title`, `description`, `dueDate`, `dueTime` e `assigneeId`. `null` limpa a descrição, o prazo ou a hora; limpar o prazo limpa a hora. `status` não é aceito (ADR-011). Corpo vazio dá 400 `empty_update`.
- **Quem:** só quem criou (FR-007). O responsável recebe 409 `TASK_ACTION_NOT_ALLOWED`; quem não vê, 404.
- **Validação:** a mesma da criação (SPEC-035, D2 e D7): título de uma linha, aparado, até 200 caracteres; descrição até 4.000; `dueTime` só com prazo, enviado ou já gravado; prazo no passado aceito.
- **Responsável** (FR-008):
  - igual ao atual: nada a conferir, sem chamada a Usuários;
  - igual a quem criou: a tarefa vira lembrete (SPEC-035, D6). Propriedade e setor guardados do responsável ficam nulos, como na criação do lembrete, e a reconciliação os preenche;
  - um colega: a mesma conferência de `createTask`, com `lookupUserDirectory` de quem criou e do colega, ativo e da mesma propriedade, e 400 `assignee_not_eligible` fora disso. Grava a propriedade e o setor do novo responsável e os de quem criou, como na criação (SPEC-035, D10);
  - nos dois últimos casos, os dados da devolução são limpos;
  - o responsável anterior deixa de ver a tarefa, pela regra de quem vê, sem nada a fazer.
- **Tarefa concluída:** o servidor aceita a edição, porque a spec não restringe, e o histórico guarda tudo. O aplicativo só mostra Reabrir na concluída, como nos frames 36.12 e 36.15.
- **Histórico:** um item `updated` por pedido, com cada campo alterado em `changes` (valor anterior e novo; SC-004). Auditoria `TaskUpdated`, sem título nem descrição.

**Motivo:** um `PATCH` com só os campos enviados permite que o formulário mande o que mudou e que a troca do responsável ande junto com as outras edições, numa versão só.

**Alternativas descartadas:** uma operação só para a troca de responsável, porque a tela de edição tem os quatro campos juntos (frames 36.17 a 36.20) e salvaria em duas versões; `PUT` com a tarefa inteira, porque obrigaria o cliente a reenviar o que não mudou.

## D7. Status, conclusão e reabertura: `changeTaskStatus`

**Decisão** (Tech Lead, 2026-12-08):

- **Operação:** `PUT /tasks/{taskId}/status` com `{ "status" }`.
- **Transições:**

  | De | Para | Quem | Efeito |
  | --- | --- | --- | --- |
  | `todo` | `inProgress` | Responsável | — |
  | `inProgress` | `todo` | Responsável | — |
  | `todo` ou `inProgress` | `done` | Responsável ou quem criou | `completed_at` = agora |
  | `done` | `todo` | Responsável ou quem criou | `completed_at` limpo |
  | Qualquer outra | — | — | 409 `TASK_ACTION_NOT_ALLOWED` |

  Na tarefa devolvida, quem criou conclui e reabre; ninguém muda entre `todo` e `inProgress` até haver responsável. No lembrete, a mesma pessoa é as duas.
- **Mesmo status:** 200 sem mudança (D4).
- **Histórico:** item `status_changed`, com `status` e `completedAt` em `changes`. A reabertura é o item com `from = done` (cenário 4 da história 2). Auditoria `TaskStatusChanged`.

**Motivo:** um `PUT` idempotente do status cobre concluir, reabrir e o andamento com uma regra só, e o toque duplo sai de graça. O `completed_at` sempre preenchido na conclusão atende o SC-005 e a guarda (SPEC-035, D14).

**Alternativas descartadas:** operações separadas para concluir e reabrir, porque repetem a mesma regra; mudar o status por `updateTask`, porque mistura dois papéis (quem criou edita, o responsável muda o status) numa operação.

## D8. Código `TASK_ACTION_NOT_ALLOWED` (409)

**Decisão** (Tech Lead, 2026-12-08; revisão do ADR-019): quem vê a tarefa e tem `tasks.tasks.update`, mas não pode fazer a ação pelo papel dele ou pelo estado da tarefa, recebe 409 `TASK_ACTION_NOT_ALLOWED`. Os casos estão no contrato (`TaskActionNotAllowed`).

**Motivo:** segue o `CONVERSATION_ACTION_NOT_ALLOWED` do Chat. O 403 do ADR-019 é para permissão ausente e exige `requiredPermission`, e o 404 é para quem não vê. O aplicativo já esconde as ações; o código cobre a chamada direta (cenários 2.5, 3.3 e 5.3, SC-003).

**Alternativas descartadas:** 403 `FORBIDDEN` sem `requiredPermission`, porque contraria o ADR-019; 404 para o responsável que tenta editar, porque ele vê a tarefa.

## D9. Exclusão do lembrete: `deleteTask`

**Decisão** (Tech Lead, 2026-12-08; o prazo de guarda contado da exclusão entrou na revisão do ADR-046):

- **Operação:** `DELETE /tasks/{taskId}`, com `If-Match`, 204.
- **Quem e o quê:** só o lembrete, por quem o criou. A tarefa atribuída e a devolvida dão 409 `TASK_ACTION_NOT_ALLOWED` (FR-010).
- **Efeito:** exclusão lógica, como a da inativação (SPEC-035, D10): `deleted_at` e `deletion_reason = deleted_by_creator`. A linha e o histórico ficam até o fim da guarda, contada de `deleted_at` (SPEC-035, D14). Item `deleted` no histórico e evento `ReminderDeleted`.
- **Leitura:** o lembrete excluído sai de toda leitura; `getTask` dá 404.

**Motivo:** o cenário 1 da história 5 manda guardar o histórico até o fim da guarda. A exclusão lógica reaproveita a coluna e a regra de expurgo que já existem.

**Alternativas descartadas:** apagar a linha e guardar só o histórico, porque o histórico tem chave estrangeira para a tarefa e porque a guarda apaga os dois juntos.

## D10. Nome e foto das pessoas na lista e no detalhe

**Decisão** (Tech Lead, 2026-12-08):

- **Dados:** `TaskPerson` (`id`, `name` e `photoUrl` opcional) em `createdBy` e `assignee`, e em `returnInfo.returnedBy`.
- **Na lista:** só o nome da pessoa que o bloco mostra (cenário 4 da história 1): `createdBy` em `received` e `assignee` em `sent`. Em `reminders`, nenhuma. Sem foto, porque o item não a mostra (D17). Na devolvida, quem devolveu depende de um campo novo no contrato (plan.md, P1).
- **No detalhe:** quem criou, o responsável e quem devolveu, quando houver.
- **Como:** uma chamada a `lookupUserDirectory` por página ou por detalhe, com até 100 identificadores, que devolve também quem já foi inativado. No detalhe, a foto vem de `issueFileReadUrl`, uma por pessoa distinta, como em `listAssigneeOptions` (SPEC-035, D5).
- **Nas alterações:** `updateTask` e `changeTaskStatus` respondem sem as pessoas (D18).
- **Falha:** sem Usuários, a pessoa fica ausente; sem Arquivos, só a foto. Nos dois casos, a lista e o detalhe são devolvidos (ADR-015, "Resiliência"). Nenhuma das duas leituras dá 503 por isso.
- **Contratos dos outros serviços:** nada muda. Os dois consumidores já estão na SPEC-035; a descrição de `lookupUserDirectory` passou a citar este uso.

**Motivo:** o item mostra quem criou em Recebidas e o responsável em Enviadas, e o cliente não pode chamar o diretório, que é interno (ADR-031). Degradar em vez de falhar mantém a pessoa vendo as próprias tarefas quando Usuários ou Arquivos caem.

**Relação com a [DEC-025](https://suricatotask.lovable.app/decisoes)** (foto nas listas de pessoas, decidida em 2026-12-02, confirmada em 2026-12-04 e registrada no [ADR-049](../../docs/02-arquitetura/adrs/ADR-049-foto-nas-listas-de-pessoas.md)):

- **q1, seguida:** a pessoa aparece com o Avatar, com as iniciais quando não há foto, no padrão definido pela UX/UI;
- **q3, seguida:** só vê a foto quem já vê a pessoa na tarefa, com URL de validade curta;
- **q2, não se aplica:** ela trata do `UserLink` e do `LinkedUser` de Usuários e de Estrutura, com o aplicativo pedindo as URLs em lote. A lista desta spec é de tarefas e não mostra foto (D17); o detalhe mostra até três pessoas, e o servidor emite as URLs, como em `listAssigneeOptions` da SPEC-035 e no Chat.

**Alternativas descartadas:** guardar o nome na tarefa, porque cria uma cópia de dado pessoal que muda (constituição, III); dar 503 sem Usuários, porque a lista não depende do nome para ser útil; devolver `photoFileId` para o aplicativo pedir as URLs em lote, como na DEC-025 q2, porque a rota em lote de Arquivos ainda não existe, e o aplicativo teria de pedir uma URL por pessoa.

**Conferido em 2026-12-14:** o item da lista (frames 36.01, 36.03 e 36.04) não mostra a foto. A lista deixa de emitir as URLs, sem mudar o contrato, porque `photoUrl` é opcional (D17).

## D11. Fuso, "Hoje" e ordem

**Decisão** (Tech Lead, 2026-12-08):

- **Fuso:** o mesmo `TASKS_TIME_ZONE` da SPEC-035 (D7), padrão `America/Sao_Paulo`. A SPEC-037 troca a origem para o fuso da propriedade do responsável, sem migração (premissa da spec, "O fuso de referência fica no `plan.md`").
- **Grupos** da tarefa aberta, calculados na leitura, com "agora" no fuso de referência:
  - `overdue`: `overdue = true` (sem hora, a partir do dia seguinte ao prazo; com hora, a partir do minuto seguinte; SPEC-035, D7);
  - `today`: prazo hoje e ainda não vencido. A tarefa de hoje com a hora já passada é `overdue` (FR-003);
  - `upcoming`: prazo depois de hoje;
  - `noDueDate`: sem prazo.
- **Ordem dentro do grupo:** do prazo mais cedo ao mais tarde, com a hora; o prazo sem hora conta como o fim do dia (FR-003); empate pela criação, da mais antiga para a mais nova. Em Atrasadas, a que venceu há mais tempo vem primeiro.
- **Na consulta:** o grupo e a ordem saem de uma expressão SQL com a data e a hora locais passadas como parâmetro, para a paginação seguir a mesma ordem das contagens.

**Motivo:** "do prazo mais próximo ao mais distante" (cenário 2 da história 1) é lido como a ordem cronológica dos prazos, a mesma da SPEC-039 (FR-007 dela). Em Atrasadas, a mais antiga primeiro é a mais urgente. A PO confirmou em 2026-12-09 (DEC-051 q2).

**Alternativas descartadas:** em Atrasadas, a que venceu há menos tempo primeiro (leitura literal de "mais próximo de agora"), porque inverte a ordem só nesse grupo.

## D12. Histórico e auditoria

**Decisão** (Tech Lead, 2026-12-08):

- **Ações novas em `task_history.action`:** `updated`, `status_changed`, `returned` e `deleted`, todas com `actor_type = user`. Na reconciliação, `assignee_changed_by_system` ganha o motivo `creator_inactivated` (D13).
- **`changes`:** a lista `{ field, from, to }` da SPEC-035 com os campos que mudaram: `title`, `description`, `dueDate`, `dueTime`, `assigneeId`, `status`, `completedAt`, `returnedById`, `returnReason` e `deletedAt` (na exclusão do lembrete, de nulo para o momento da exclusão). O motivo da devolução entra em `changes`, porque é texto de quem devolveu e precisa ser mostrado; a coluna `reason`, de 32 caracteres, continua só para os motivos do sistema.
- **Auditoria:** `TaskUpdated`, `TaskStatusChanged`, `TaskReturned` e `ReminderDeleted`, na categoria `registration_changes`, só com identificadores, sem título, descrição nem motivo (SPEC-035, D12). A recusa de leitura continua `TaskAccessDenied`; a ação recusada (409) e o 412 não geram evento, porque quem pede vê a tarefa.
- **Mesma transação:** o item do histórico é gravado com a alteração; a auditoria sai depois do commit, como na SPEC-035.

**Motivo:** o FR-011 e o SC-004 pedem o item com o valor anterior e o novo em toda alteração. O desenho é o mesmo da SPEC-035, só com as ações novas.

## D13. Reconciliação: tarefa devolvida e versão

**Decisão** (Tech Lead, 2026-12-08; revisão do ADR-046):

- **Passo do responsável:** ignora as tarefas sem responsável.
- **Passo de quem criou**, novo, para as tarefas abertas devolvidas: com quem criou `inactive`, a tarefa passa ao gestor organizacional ativo dele, resolvido por `resolveOrganizationalManager` com `created_by_property_id` e `created_by_sector_id` (SPEC-035, D11), e deixa de estar devolvida. Histórico `assignee_changed_by_system`, motivo `creator_inactivated`; auditoria `TaskAssigneeChangedBySystem`. Sem gestor ativo, nada muda, e o caso vai para o log como `task_without_active_owner`, como na DEC-035.
- **Transferência de quem criou:** a devolvida continua com ele. Só a propriedade e o setor guardados de quem criou são atualizados, como nas outras tarefas, para o gestor certo ser resolvido se ele for inativado depois (D19).
- **Versão:** toda troca automática soma 1 a `version` (D4).
- **No código da SPEC-035:** `_people_of`, `_resolve_managers`, `_decide` e `_history_entry`, em `reconcile_assignees.py`, supõem responsável preenchido; com `assignee_id` nulo, a passagem inteira falharia. Por isso o passo novo entra na mesma entrega de `returnTask`.

**Motivo:** a tarefa devolvida é conduzida por quem a criou. Sem esse passo, ela ficaria sem ninguém quando quem criou sai, contra a dor que o módulo resolve. A propriedade e o setor de quem criou já são guardados na atribuição (SPEC-035, D10).

**Alternativas descartadas:** só registrar no log (opção apresentada ao Tech Lead e não escolhida).

## D14. Aplicativo

**Decisão** (Tech Lead, 2026-12-08):

- **Rotas** (Expo Router, ao lado de `app/tasks/new.jsx` da SPEC-035): `app/tasks/index.jsx` (Minhas tarefas), `app/tasks/[id]/index.jsx` (detalhe) e `app/tasks/[id]/edit.jsx` (editar), registradas em `app/tasks/_layout.jsx`. A devolução e as confirmações são folhas e diálogos do detalhe.
- **Fachada:** `services/tasks` ganha `listMyTasks`, `updateTask`, `changeTaskStatus`, `returnTask` e `deleteTask`, com o mock em memória seguindo o contrato (versão, 412, 409 e devolução) e documentado em `apps/mobile/docs/mocks.md`.
- **Regras no cliente:** nenhuma de negócio (princípio VIII). O cliente:
  - mostra as três abas, uma por vez (DEC-052 q1), sem o campo "Buscar tarefas", que entra com a SPEC-039 (DEC-052 q2);
  - mostra os grupos na ordem e com o `dueGroup` do servidor;
  - mostra as ações pelo papel de quem vê: `createdById` e `assigneeId` comparados ao próprio `id`, e `reminder`, `returned` e `status` da resposta. O servidor continua decidindo (409);
  - guarda `version` e envia `If-Match` `"v<version>"`.
- **Estados:** os da tabela "Telas e frames do Figma" da spec, com os frames 36.01 a 36.26.
  - **Offline:** `useConnection` de `features/tasks` (SPEC-035): itens já carregados visíveis, ações indisponíveis com aviso, formulário de edição mantido.
  - **412:** consulta a tarefa de novo e mostra o detalhe com o aviso do frame 36.15 (D4).
  - **Toque duplo no círculo:** o botão fica indisponível até a resposta, e o servidor garante o resto (D4).
- **Entrada do módulo:** continua pendente com a UX/UI (pedido da SPEC-035). Até lá, Minhas tarefas abre pela rota `/tasks`, e o estado vazio leva a `/tasks/new`.
- **"Desfazer" no aviso de conclusão:** está na spec e no frame 36.10. Usa `changeTaskStatus` para `todo`, com a `version` devolvida pela conclusão, e tem o mesmo efeito da reabertura: a tarefa que estava Em andamento volta para A fazer.
- **Componentes:** os do aplicativo (`SegmentedControl` nas abas e no status, `StateCard`, `InlineNotice`, `Button`, `TextField`, `StatusBadge`, `AppModal`, `Avatar`), os do Chat (`ActionBar`, `SectionLabel`, `ListCard`, `SkeletonRows`, `OfflineBanner`, `InfoNote` e `FloatingNotice`, em `ChatParts`) e os da SPEC-035 (`AssigneePicker`, `TaskSourceLink`, `TaskNoticeHost` e `task-notice`). Os do módulo que não tiverem equivalente (`Tarefas / Item de tarefa`, `Tarefas / Selo de status`) nascem em `features/tasks/components/`.
- **Figma:** pela regra 8 do Spec-Driven Development, cada história com tela tem no `tasks.md` uma tarefa de conferência com os frames dela, e o resultado vai na descrição do PR.

## D15. Empilhamento e ordem de merge

**Encerrada em 2026-12-14:** a SPEC-035 e a SPEC-013 receberam merge na `dev`, e a `dev` foi trazida para esta branch (`48adae43`). Esta spec não espera mais nenhuma outra. O texto abaixo fica como registro.

**Decisão** (Tech Lead, 2026-12-08):

- Esta spec está empilhada na branch da SPEC-035 (merge de 2026-12-08, `6055386c`), que tem o planejamento concluído (ADR-039, item 3). É um nível só: a SPEC-022, base da SPEC-035, já está na `dev` (#159).
- O PR desta spec fica em rascunho até o merge da SPEC-035. Quando a branch dela mudar, ela entra aqui por `git merge`, nunca por rebase.
- A implementação começa pelo que a SPEC-035 entrega (serviço, migração, permissões e fachada do aplicativo). O `/speckit-implement` desta spec só começa depois da Fase 2 da SPEC-035 (fundação do `tasks-api`) estar nesta branch.
- O contrato, o ADR-047, o ADR-046 e o ADR-019 alterados aqui chegam à `dev` só com o merge desta spec, depois da SPEC-035.

**Motivo:** o contrato e as tabelas desta spec são acréscimos ao que a SPEC-035 cria. Esperar o merge dela atrasaria o planejamento sem necessidade.
