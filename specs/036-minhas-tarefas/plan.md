# Plano de implementação: Minhas tarefas

**Branch da spec**: `feat/SPEC-036-minhas-tarefas` | **Data**: 2026-12-08, revisto em 2026-12-14 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/036-minhas-tarefas/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

**Dev dono**: o responsável pela tarefa SPEC-036 no Suricato. O `tasks.md` segue o detalhamento da SPEC-035: tarefas pequenas, cada uma com os arquivos que altera e os testes que escreve.

## Resumo

O colaborador vê, numa tela só, em três abas (DEC-052 q1), os lembretes, as tarefas recebidas e as enviadas, agrupadas por prazo, com as concluídas dos últimos 30 dias recolhidas. A partir dela, conclui pelo círculo, abre o detalhe, muda o status, edita, troca o responsável, devolve com motivo e exclui o lembrete. Toda alteração entra no histórico e na auditoria, como na SPEC-035.

A abordagem técnica, detalhada na [pesquisa](research.md):

- **Serviço e contrato:** tudo no `tasks-api` da SPEC-035, com uma migração nova. O contrato de Tarefas passa a 0.2.0, com cinco operações: `listMyTasks`, `updateTask`, `changeTaskStatus`, `returnTask` e `deleteTask` (D1).
- **Permissão:** `tasks.tasks.update`, nova, concedida a todos os perfis pelo mesmo comando da SPEC-035, na revisão de 2026-12-08 do ADR-047 (D2). Quem faz cada alteração é decidido pelo papel na tarefa, com 409 `TASK_ACTION_NOT_ALLOWED` fora dele, na revisão do ADR-019 (D8).
- **Lista:** uma chamada por aba, com grupo, ordem e contagens calculados no servidor, no fuso de referência (D3 e D11).
- **Concorrência:** versão por tarefa, com `ETag` e `If-Match` do ADR-017; o toque duplo não conclui duas vezes (D4).
- **Devolução:** a tarefa fica sem responsável, com o motivo, e volta para A fazer (D5). Se quem criou for inativado, ela passa ao gestor dele, na revisão de 2026-12-08 do ADR-046 (D13).
- **Edição, status e exclusão:** `PATCH` só com os campos enviados (D6), `PUT` idempotente do status (D7) e exclusão lógica do lembrete (D9).
- **Pessoas:** nome e foto de quem criou e do responsável vêm de Usuários e Arquivos, sem falhar quando eles caem (D10); a lista mostra só o nome (D17).
- **Aplicativo:** três rotas novas ao lado do formulário da SPEC-035, sem regra de negócio no cliente (D14).

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`tasks-api` e `users-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: as do `tasks-api` da SPEC-035 (FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, psycopg 3, httpx, uvicorn e `sura-common`). Nenhuma dependência nova no backend nem no aplicativo.

**Armazenamento**: PostgreSQL do `tasks-api` (ADR-001), banco `sura_tarefas`. Uma migração acrescenta `version` e os dados da devolução à tabela `tasks`, deixa `assignee_id` aceitar nulo e cria dois índices ([modelo de dados](data-model.md)). Nenhum outro serviço ganha tabela.

**Testes**:

- **`tasks-api`:** pytest em `tests/unit`, `tests/contract` e `tests/integration`, com o apoio de testes da SPEC-035.
- **`users-api`:** o comando de concessão e a carga local com a terceira permissão.
- **Aplicativo:** Jest e React Native Testing Library, como em `features/tasks` da SPEC-035.
- **Por cenário:** os casos estão em [contracts/README.md](contracts/README.md).

**Plataforma alvo**: o mesmo contêiner gerenciado do `tasks-api` (ADR-002), com a reconciliação ampliada; aplicativo Android e iOS.

**Partes afetadas**:

- `services/tasks-api`: migração, domínio, cinco casos de uso, rotas, reconciliação e permissões;
- `services/users-api`: o comando de concessão e a carga local passam a conceder `tasks.tasks.update`;
- `apps/mobile`: Minhas tarefas, detalhe, edição, devolução e exclusão, e a fachada `services/tasks`;
- no acervo, já alterados nesta branch: o contrato de Tarefas, a descrição de `lookupUserDirectory` no contrato de Usuários, o README dos contratos, o ADR-047, o ADR-046 e o ADR-019.

**Metas de desempenho**:

- SC-001 (tela em até 2 s com até 200 itens abertos): uma `listMyTasks`, a da aba aberta (D16), com uma consulta paginada, uma agregação das contagens e uma chamada a `lookupUserDirectory` (D3, D10 e D17).
- As alterações fazem uma gravação condicionada pela versão. Só a troca do responsável por um colega consulta Usuários.

**Restrições**:

- **LGPD e segurança (constituição, IV):**
  - quem não vê a tarefa recebe 404, inclusive quem a devolveu;
  - os eventos de auditoria não levam título, descrição nem motivo da devolução;
  - o histórico continua imutável no banco (SPEC-035, D12);
  - a foto só é emitida para quem já vê a pessoa na tarefa (DEC-025 q3).
- **Falhas:** *fail closed* com 503 quando a identidade não é conferida ou quando a troca do responsável não consegue consultar Usuários; a lista e o detalhe degradam sem nome ou foto (D10).
- **Offline:** itens carregados visíveis, ações indisponíveis, formulário de edição mantido (D14).
- **Alteração recusada (412):** o detalhe atualizado com o aviso, também a partir da edição, como no TAR 36.15 (D4).

**Escala e escopo**:

- até 200 itens abertos por colaborador (SC-001);
- 5 operações novas e 1 alterada, 1 permissão e 1 código de erro;
- 1 migração, 4 ações de histórico e 4 eventos de auditoria novos;
- no aplicativo, 3 telas (lista, detalhe e edição), 1 folha (devolução) e 2 confirmações (devolução e exclusão).

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | O `spec.md` foi esclarecido, sem `[NEEDS CLARIFICATION]`. As duas regras que faltavam foram decididas pelo Tech Lead em 2026-12-08, no planejamento, e entraram na spec: o status da devolvida (FR-009) e a devolvida com quem criou inativado (casos de borda). Spec, plano, contrato e ADRs ficam nesta branch, antes do código |
| II. Contrato primeiro e compatível | Passa | O contrato de Tarefas 0.2.0 está nesta branch, antes do código e do `/speckit-tasks`, e passa no lint do Redocly. Segue o ADR-010, o ADR-011, o ADR-012, o ADR-017 (`ETag` e `If-Match`) e o ADR-019 (revisto). `assigneeId` deixa de ser obrigatório sem ADR, porque nenhuma operação tem consumidor publicado (D1). Os campos opcionais `returnedBy` e `jobTitleName` entram antes do código (D22 e D23). Mocks do aplicativo pelo ADR-021 |
| III. Serviços donos dos próprios dados | Passa | Nome e foto vêm de Usuários e Arquivos por API, sem cópia (D10). Nenhuma tabela fora do `sura_tarefas` |
| IV. Segurança, autorização e LGPD | Passa | Toda operação exige permissão do ADR-007: `tasks.tasks.read` na lista e `tasks.tasks.update` nas alterações (D2, revisão do ADR-047). O papel na tarefa é conferido no servidor (D8). A devolvida com quem criou inativado, que muda quem vê, está na revisão do ADR-046 (D13). A guarda do lembrete concluído e depois excluído passa a seguir o ADR-046 (D24). Logs e auditoria sem conteúdo da tarefa |
| V. Auditoria, histórico e observabilidade | Passa | Item no histórico na mesma transação, com o valor anterior e o novo (FR-011 e SC-004), e evento `registration_changes` para cada alteração (D12). Correlação propagada nas chamadas a Usuários e Arquivos |
| VI. Testes em camadas | Passa | Cada cenário de aceite tem caso em [contracts/README.md](contracts/README.md). Os avisos a quem criou, na conclusão e na devolução, saíram dos cenários na análise de 2026-12-08, porque são da SPEC-037 (AGENTS.md: critério que depende de outra tarefa é dependência); ficam nas premissas da spec. SC-001 e a conferência com o Figma são manuais, com o resultado no PR |
| VII. Telas e estados | Passa, com pendências da UX/UI | Os estados e os frames 36.01 a 36.26 estão na spec. As abas, a busca fora da tela e a devolvida concluída estão decididas (DEC-052), e o "Desfazer" está na spec e no TAR 36.10. Pendente com a UX/UI: a entrada do módulo (SPEC-035). A conferência da tela pronta com os frames está no `tasks.md` (D14) |
| VIII. Clientes sem regra de negócio | Passa | Bloco, grupo, ordem, atraso, quem pode cada ação, devolução e versão são decididos no servidor. O cliente esconde ações pelo papel que a resposta mostra, mas trata 409 e 412 |
| IX. Simplicidade | Passa | Nenhum serviço, processo, dependência ou papel de banco novo. A reconciliação ganha um passo, e o comando de concessão, uma permissão |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho acrescentou o código `TASK_ACTION_NOT_ALLOWED` (princípio II, revisão do ADR-019) e o uso dos códigos transversais 412 e 428 do ADR-017, já no catálogo.

## Contratos e decisões do acervo

- **Contratos:**
  - **Alterado, neste PR:** [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml), versão 0.2.0. O resumo está em [contracts/README.md](contracts/README.md).
  - **Só descrição, neste PR:** `lookupUserDirectory`, no [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml).
  - **Registro, neste PR:** o [README dos contratos](../../docs/04-contratos/openapi/README.md), com a SPEC-036, `TASK_ACTION_NOT_ALLOWED` e `tasks.tasks.update`.
- **ADRs:**
  - **Revistos, neste PR, por decisão do Tech Lead de 2026-12-08:**
    - [ADR-047 — Quem atribui e quem vê tarefas](../../docs/02-arquitetura/adrs/ADR-047-quem-atribui-e-quem-ve-tarefas.md): a permissão `tasks.tasks.update` (D2);
    - [ADR-046 — Guarda e troca automática de responsável das tarefas](../../docs/02-arquitetura/adrs/ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md): a devolvida com quem criou inativado e a guarda do lembrete excluído pela pessoa (D9 e D13);
    - [ADR-019 — Respostas e erros de autorização](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md): `TASK_ACTION_NOT_ALLOWED` (D8).
  - **Seguidos:** ADR-001, ADR-002, ADR-003, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-015, ADR-017, ADR-021, ADR-022, ADR-029, ADR-031 e ADR-039.
- **Decisões do Suricato:** DEC-022 (q2 e q3), DEC-023 (q1 e q2), DEC-024 (q1 a q3), DEC-025 (q1 e q3), DEC-034 (q2), DEC-035, DEC-051 (q1 e q2) e DEC-052 (q1 a q3), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes).
- **Conflitos com PRs abertos** (AGENTS.md, "Como agir", item 5):
  - **SPEC-035 e SPEC-013, já na `dev`:**
    - o comando de concessão, o catálogo e a carga local foram implementados com duas permissões; as T008 e T017 a T019 acrescentam a terceira;
    - o contrato 0.2.0 já está nesta branch, e três testes de contrato da SPEC-035 que fecham a lista de operações e de campos falham até as T002, T003 e T021 (conferido em 2026-12-14);
    - o gestor de `resolveOrganizationalManager` é o responsável principal (SPEC-013), sem efeito nesta spec;
    - a SPEC-035 deixa para esta spec onde aparece a tarefa que volta a quem criou (D6 dela): ela vira lembrete pela regra e aparece em Lembretes, como o cenário 6 da história 3.
  - **#179, SPEC-037 (prazos e avisos):** usa a devolução (sem aviso de prazo para a devolvida), a reabertura e a mudança de prazo desta spec. É planejada depois da SPEC-040 (DEC-110 q1). Os avisos a quem criou, na conclusão e na devolução, são dela. O fuso da propriedade substitui `TASKS_TIME_ZONE` sem mudar o contrato (D11). A marca de novo no item (FR-006 dela) será um campo opcional em `TaskListItem`.
  - **#180, SPEC-038 (painel da equipe):** a devolvida, sem responsável, fica fora do painel naturalmente, porque o painel conta as tarefas pelo responsável. A premissa dela cita o ADR-045 para a DEC-023; o número certo é ADR-047.
  - **#181, SPEC-039 (busca):** trata "Devolvida" como status no filtro. No contrato, é a marca `returned`, com o status `todo`; o plano dela pode oferecer a opção "Devolvida" filtrando por `returned`. A ordem dos resultados (FR-007 dela) é a mesma de `listMyTasks` (D11). A premissa dela também cita o ADR-045 no lugar do ADR-047.
  - **ADR-049, já na `dev`:** registra a DEC-025. Esta spec segue a q1 e a q3; a q2 trata das listas de Usuários e de Estrutura. A lista desta spec não mostra foto (D17).

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/036-minhas-tarefas/
├── spec.md
├── plan.md               # Este arquivo
├── research.md           # Fase 0: decisões técnicas D1 a D15 (D16 a D21 estão neste plano)
├── data-model.md         # Fase 1: o que muda nas tabelas e nas transições
├── quickstart.md         # Fase 1: guia de validação
├── contracts/
│   └── README.md         # Fase 1: mudanças no contrato e casos de teste por cenário
├── checklists/
│   └── requirements.md
└── tasks.md              # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

Os caminhos são os do plano da SPEC-035; aqui estão só os arquivos novos ou alterados.

```text
services/tasks-api/
├── alembic/versions/20261208_tar002a_my_tasks.py   # version, devolução, assignee_id nulo, índices
├── src/tasks_api/
│   ├── register_permission_catalog.py              # três permissões (D2)
│   ├── domain/
│   │   ├── permissions.py                          # TASKS_UPDATE (D2)
│   │   ├── task.py                                 # returned, dueGroup, ordem, papéis (D5, D7, D11)
│   │   ├── task_actions.py                         # quem pode cada ação e as transições de status (D6 a D9)
│   │   ├── history.py e audit.py                   # ações e eventos novos (D12)
│   │   └── reassignment.py                         # passo da devolvida com quem criou inativado (D13)
│   ├── application/
│   │   ├── list_my_tasks.py                        # D3 e D10
│   │   ├── update_task.py                          # D6
│   │   ├── change_task_status.py                   # D7
│   │   ├── return_task.py                          # D5
│   │   ├── delete_task.py                          # D9
│   │   ├── task_people.py                          # nome e foto, com degradação (D10)
│   │   ├── visible_task.py                         # leitura com a regra de quem vê (D21)
│   │   ├── assignee_eligibility.py                 # conferência do colega, extraída de create_task.py (D21)
│   │   ├── get_task.py e reconcile_assignees.py    # pessoas no detalhe; passo novo (D10 e D13)
│   ├── infrastructure/
│   │   └── postgres_task_repository.py             # consultas por bloco, contagens e gravação por versão
│   └── api/
│       ├── etag.py                                 # copiado do org-api (D4)
│       ├── routes/tasks.py                         # as cinco rotas; assignee-options antes de {taskId}
│       └── schemas.py e errors.py                  # schemas novos; 409, 412 e 428
└── tests/unit, tests/contract e tests/integration

services/users-api/src/users_api/
├── grant_permissions_to_all_roles.py               # concede também tasks.tasks.update (D2)
└── seed_local.py                                   # perfis locais com as três permissões

apps/mobile/src/
├── app/tasks/
│   ├── _layout.jsx                                 # registra as três telas novas
│   ├── index.jsx                                   # Minhas tarefas (D14)
│   └── [id]/index.jsx e [id]/edit.jsx              # detalhe e edição
├── features/tasks/
│   ├── my-tasks-model.js                           # blocos, páginas e grupos vindos do servidor
│   ├── task-actions-model.js                       # ações visíveis pelo papel da resposta; If-Match
│   ├── task-notice.js e components/TaskNoticeHost.jsx  # aviso com a ação "Desfazer"
│   └── components/                                 # TaskListItem, TaskStatusBadge, TaskStatusControl, TaskFormFields, ReturnTaskSheet
└── services/tasks/                                 # cinco funções novas na fachada real e no mock
```

**Decisão de estrutura**:

- Nada de reorganização: os arquivos novos seguem as camadas da SPEC-035.
- As regras de papel e de transição ficam em `domain/task_actions.py`, sem banco nem HTTP, para serem testadas de forma unitária.
- A leitura do bloco, o grupo e a ordem ficam numa consulta só no repositório, com a data e a hora locais passadas como parâmetro (D11), para que a página e as contagens concordem.
- `etag.py` é copiado do `org-api`, e não movido para o `sura-common`, porque são 20 linhas e a constituição (IX) não pede a abstração agora.

## Ordem de entrega

Tudo nesta branch e neste PR (ADR-039, item 3):

1. **Base:** pronta. A SPEC-035 e a SPEC-013 estão na `dev` e nesta branch (`48adae43`), com o contrato 0.2.0 e as revisões dos ADRs. O `/speckit-implement` não espera outra spec.
2. **Fundação desta spec:** migração, permissão `tasks.tasks.update` (catálogo, comando e carga local), `etag.py`, os erros 409, 412 e 428 e o domínio de papéis e transições.
3. **Histórias 1 e 2 (P1):** `listMyTasks`, pessoas, `changeTaskStatus`, Minhas tarefas e o círculo no aplicativo. É o menor fluxo de ponta a ponta que gera valor (constituição, IX).
4. **Histórias 3 e 4 (P2):** `getTask` ampliado, `updateTask`, `returnTask`, o passo novo da reconciliação, o detalhe, a edição e a devolução.
5. **História 5 (P3):** `deleteTask` e a confirmação.
6. **Conferência com o Figma** de cada tela, com o resultado no PR.

## Decisões de 2026-12-14

Decisões técnicas de mão dupla que faltavam, achadas na análise do plano contra o código da SPEC-035 e os frames. Continuam a numeração da [pesquisa](research.md).

### D16. A tela pede só a aba aberta

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** `listMyTasks` é chamada ao abrir cada aba pela primeira vez. A aba já carregada fica em memória e é recarregada quando a tela volta ao foco ou depois de uma alteração que a afeta.

- **Motivo:** a DEC-052 q1 mostra uma aba por vez, e as abas dos frames não têm contador. Pedir as três de uma vez triplicaria as chamadas sem mostrar nada a mais.
- **Como desfazer:** pedir as três ao abrir a tela, em `my-tasks-model.js`. O contrato não muda.

### D17. A lista não emite URLs de foto

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** `listMyTasks` devolve `createdBy` e `assignee` só com `id` e `name`, sem chamar o Serviço de Arquivos. O detalhe continua com a foto.

- **Motivo:** o item dos TAR 36.01, 36.03 e 36.04 não mostra foto, e a D10 já previa esta saída. Evita até 100 chamadas por página.
- **Como desfazer:** ligar a emissão da foto na chamada a `task_people.py`. `photoUrl` já é opcional no contrato.

### D18. As alterações respondem sem as pessoas

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** `updateTask` e `changeTaskStatus` respondem sem `createdBy`, `assignee` e `returnInfo.returnedBy`. O aplicativo mantém as pessoas que já tinha depois de mudar o status e consulta `getTask` de novo depois de editar.

- **Motivo:** o contrato diz que manter o responsável não consulta Usuários, e o círculo não deve esperar outro serviço. Os três campos são opcionais.
- **Como desfazer:** resolver as pessoas também nas duas rotas, com `task_people.py`.

### D19. Propriedade e setor guardados não mudam a versão

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** na reconciliação, a atualização só da propriedade e do setor guardados (`UPDATE_LINKS`) não soma 1 a `version`. Ela passa a valer também para quem criou a tarefa devolvida, enquanto ele está ativo.

- **Motivo:** esses dados não aparecem na resposta; somar a versão recusaria com 412 uma edição que não conflita com nada. Sem a atualização na devolvida, quem criou e foi transferido antes de ser inativado teria a tarefa passada ao gestor da propriedade antiga, contra o ADR-046.
- **Como desfazer:** somar a versão também nesse caso, em `reconcile_assignees.py`.

### D20. Migração que passa no PostgreSQL e no SQLite

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** a `20261208_tar002a` usa `op.batch_alter_table("tasks")`, como as do `files-api` e do `org-api`, e apaga e recria `ix_tasks_retention` em volta do `batch`, no `upgrade` e no `downgrade`, com a mesma expressão. O `downgrade` devolve a quem criou a tarefa sem responsável antes de voltar o `not null`.

- **Motivo:** o teste de migrações da SPEC-035 roda em SQLite, que só altera coluna recriando a tabela e perde o índice por expressão; sem recriá-lo, o `downgrade` da `tar001a` falha com "no such index" (reproduzido em 2026-12-14).
- **Como desfazer:** trocar por `op.alter_column` e rodar o teste de migrações só no PostgreSQL.

### D21. Peças compartilhadas em vez de cópias

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** três trechos da SPEC-035 viram peças usadas também por esta spec, sem mudar comportamento: a leitura com a regra de quem vê e o `TaskAccessDenied` (`visible_task.py`, de `get_task.py`), a conferência do colega (`assignee_eligibility.py`, de `create_task.py`) e os campos do formulário (`TaskFormFields`, de `app/tasks/new.jsx`).

- **Motivo:** a regra de quem vê passa a valer em cinco operações, e a do colega, em duas. Copiar regra de segurança é como ela diverge.
- **Como desfazer:** devolver cada trecho ao arquivo de origem.

### D22. Quem devolveu, no item da lista (antes P1)

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** campo opcional `returnedBy` (`TaskPerson`) em `TaskListItem`, só em `sent` (T077).

- **Motivo:** a DEC-052 q3 e o TAR 36.03 pedem "Devolvida por <pessoa>", e o dado já está em `tasks.returned_by`. É acréscimo compatível.
- **Como desfazer:** retirar o campo do contrato e da resposta; o item volta a mostrar só o selo "Devolvida".

### D23. Cargo no detalhe (antes P2)

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** campo opcional `jobTitleName` em `TaskPerson`, só no detalhe, com o cliente de cargos que a SPEC-035 já tem (T080). Com o Serviço de Estrutura Organizacional fora do ar, o campo não vem, e o detalhe abre do mesmo jeito. A propriedade fica como divergência para a UX/UI, porque exigiria outra consulta.

- **Motivo:** os TAR 36.11 a 36.15 mostram o cargo sob o nome. É acréscimo compatível.
- **Como desfazer:** retirar o campo do contrato e da resposta.

### D24. Guarda contada da exclusão (antes P3)

**Correção, sem decisão nova:** o ADR-046 (revisto por esta spec em 2026-12-08) manda contar os 5 anos da exclusão no lembrete excluído, e `purge_expired.py` usa `coalesce(completed_at, deleted_at)`, que conta da conclusão. A rotina e `ix_tasks_retention` passam a `coalesce(deleted_at, completed_at)`, na migração desta spec, que já recria o índice (T005 e T081).

- **Motivo:** o código segue o ADR. O dado só fica guardado por mais tempo, nunca por menos, e nenhuma tarefa chega ao prazo antes de 2031.
- **Como desfazer:** voltar a expressão na rotina e no índice, com revisão do ADR-046.

### D25. Versão antiga e ação que deixou de caber

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** as alterações respondem nesta ordem: 428, 409 e 412. Quando a tarefa mudou e a ação deixou de caber, a resposta é 409 `TASK_ACTION_NOT_ALLOWED`, e o aplicativo recarrega a tarefa tanto no 409 quanto no 412.

- **Motivo:** o 409 diz o que de fato impede a ação, e recarregar nos dois casos deixa a tela igual ao servidor.
- **Como desfazer:** conferir a versão antes da ação em `changeTaskStatus`, `updateTask`, `returnTask` e `deleteTask`.

### D26. Expurgo quando a tarefa é reaberta no meio do lote

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** o expurgo repete a condição da guarda ao apagar. Se uma tarefa do lote mudou, desfaz a transação e refaz o lote com nova seleção, até 5 vezes; depois, para com `PurgeConflictError`, sem apagar nada do lote.

- **Motivo:** com a reabertura (D7), a concluída antiga pode voltar a ficar aberta entre a seleção e a exclusão, e o papel do expurgo não pode travar a linha (D12 da SPEC-035).
- **Como desfazer:** mudar `MAX_BATCH_ATTEMPTS`, em `purge_expired.py`.

## Pendências que não bloqueiam o plano

- **UX/UI:**
  - a entrada do módulo no aplicativo (SPEC-035). Até lá, Minhas tarefas abre só pela rota `/tasks`. Recomendação: o item de menu do TAR 37.07, da página da SPEC-037;
  - a aba inicial, que a spec não diz. A tela abre em Recebidas, a aba do TAR 36.01;
  - o TAR 36.15 diz quem mudou a tarefa e o quê ("Roberto Lima concluiu esta tarefa enquanto você editava"), e a resposta da API não traz quem mudou. O aviso sai sem o nome;
  - o detalhe do lembrete concluído, que nenhum frame desenha. A tela mostra Reabrir e Excluir, porque a FR-010 não limita a exclusão ao não concluído;
  - o vazio de Enviadas, sem frame. A tela usa o cartão das outras abas, com "Nada enviado por enquanto" e "Criar tarefa";
  - o acesso negado à lista e a falha ao recarregar ou ao buscar mais itens, sem frame. A tela usa o cartão com cadeado da SPEC-035 e um aviso com "Tentar novamente";
  - os avisos de falha ao concluir e ao desfazer, sem frame: "Esta tarefa não está mais disponível.", "Não foi possível concluir a tarefa. Tente novamente." e "Não foi possível desfazer. Para reabrir, abra a tarefa em Concluídas.", com ícone de atenção amarelo;
  - o lembrete concluído também mostra "Tarefa concluída.", o único texto do frame;
  - os TAR 36.17 a 36.19 dizem que o colega "vai ser avisado do novo prazo", e os avisos são da SPEC-037. A tela usa "Sem hora, o prazo vence no fim do dia.";
  - no detalhe, a propriedade ao lado do cargo e o selo extra "Atrasada" não aparecem (D23);
  - a devolução sem nome de quem criou, enviando, sem internet, com falha e com motivo acima de 500 caracteres, sem frame;
  - a exclusão em curso e a falha dela, sem frame;
  - o acesso negado e a falha ao mudar o status no detalhe, e a falha ao salvar a edição, sem frame;
  - o campo "Buscar tarefas" ainda está nos frames, e a DEC-052 q2 o tira até a SPEC-039.
- **Specs irmãs:** corrigir o ADR-045 para ADR-047 nas premissas da SPEC-038 e da SPEC-039, nos PRs delas.
- **Implantação, em cada ambiente:** registrar o catálogo `tasks` com as três permissões e rodar o comando de concessão. Se o ambiente já tiver recebido a SPEC-035, a nova execução só acrescenta `tasks.tasks.update`. Sem isso, ninguém além do `admin` altera tarefas.

## Acompanhamento de complexidade

Nenhuma violação a justificar. O desenho não acrescenta serviço, processo, dependência nem papel de banco; os processos e papéis da SPEC-035 já estão justificados no plano dela.
