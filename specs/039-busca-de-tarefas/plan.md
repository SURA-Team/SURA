# Plano de implementação: Busca e filtros de tarefas

**Branch da spec**: `feat/SPEC-039-busca-de-tarefas` | **Data**: 2026-12-18 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/039-busca-de-tarefas/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4). Foi redigido em modo direto, com as decisões novas listadas para o veto dele na seção "Decisões técnicas". Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

O colaborador busca tarefas e lembretes por texto no título e na descrição, com filtros de status, responsável e prazo, dentro do que ele pode ver, inclusive as concluídas há mais de 30 dias. O gestor alterna entre "Minhas" e "Equipe".

A abordagem técnica, detalhada na [pesquisa](research.md):

- **Tudo no `tasks-api`.** Uma coluna de texto buscável em `tasks` (`search_text`), com índice de texto do PostgreSQL, no mesmo desenho da SPEC-033 (D1 e D2). Sem serviço de busca novo (constituição, IX).
- **Quem vê** é uma condição da própria consulta: `mine` usa só o banco; `team` usa a equipe da SPEC-038 (D3).
- **Contrato de Tarefas 0.3.0** com duas operações: `searchTasks` e `listSearchAssignees` (D4 e D6).
- **Aplicativo:** a tela de busca, o filtro e o seletor de responsável, abertos pelo campo "Buscar tarefas" de Minhas tarefas (D10 e D11).

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`tasks-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: as do `tasks-api`. Nenhuma dependência nova no backend nem no aplicativo.

**Armazenamento**: PostgreSQL do `tasks-api` (`sura_tarefas`, ADR-001). Uma migração acrescenta `tasks.search_text` e dois índices ([modelo de dados](data-model.md)); nenhum outro serviço ganha tabela.

**Testes**:

- **`tasks-api`:** pytest em `tests/unit` (normalização do texto, ordem e filtros), `tests/contract` e `tests/integration` (consulta com o índice, escopo e segurança).
- **Aplicativo:** Jest e React Native Testing Library.
- **Por cenário:** os casos estão em [contracts/README.md](contracts/README.md).

**Plataforma alvo**: o contêiner atual do `tasks-api` (ADR-002), com uma rotina de preenchimento do texto das tarefas antigas. Aplicativo Android e iOS.

**Partes afetadas**:

- `services/tasks-api`: migração, normalização, rotina de preenchimento, consulta de busca e duas rotas;
- `apps/mobile`: tela de busca, filtros, seletor de responsável e a entrada em Minhas tarefas;
- no acervo, já alterados nesta branch: o [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml) (0.3.0) e o README dos contratos.

**Metas de desempenho**:

- SC-001 (primeira página em até 2 s com até 10 mil tarefas visíveis): índice GIN parcial no texto e índices por criador e por responsável (D1, D4).
- SC-003 (reencontrar uma concluída de 3 meses em menos de 30 s): a busca inclui todas as concluídas ainda guardadas.

**Restrições**:

- **LGPD e segurança (constituição, IV):**
  - o servidor devolve só o que `getTask` abre; a busca nunca confia no filtro enviado pelo cliente (SC-002);
  - o texto buscado não vai para log nem auditoria (D9);
  - a pessoa fora do ar nos serviços de equipe devolve 503 em `scope=team` (*fail closed*).
- **Falhas:** nome e foto degradam como em Minhas tarefas (SPEC-036, D10).
- **Offline:** a busca fica indisponível, com aviso (TAR 39.12).

**Escala e escopo**:

- 2 operações novas, 1 coluna, 2 índices e 1 rotina;
- no aplicativo, 1 tela de busca, 1 folha de filtros e 1 seletor de responsável.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` sem `[NEEDS CLARIFICATION]`. O que falta fica como pendência com padrão provisório. Planejada sobre a base SPEC-036 (um nível, trazida por `git merge`); a parte "Equipe" espera a SPEC-038, conforme a regra 4 do `AGENTS.md` |
| II. Contrato primeiro e compatível | Passa | O contrato de Tarefas 0.3.0 está nesta branch, antes do código, e passa no lint do Redocly. Só acrescenta operações. Segue ADR-010, ADR-011, ADR-012 e ADR-019 |
| III. Serviços donos dos próprios dados | Passa | O texto vive no banco do `tasks-api`. Nome e foto vêm de Usuários e Arquivos por API, sem cópia |
| IV. Segurança, autorização e LGPD | Passa | Sem permissão nova (ADR-061, item 1): `tasks.tasks.read`. A regra de quem vê é a de `getTask` (ADR-047), aplicada na própria consulta. A equipe é conferida a cada pedido (ADR-061, item 2) |
| V. Auditoria, histórico e observabilidade | Passa | Leitura do que a pessoa já via não é evento de auditoria (ADR-008). Logs JSON com contagens e correlação, sem o texto (D9) |
| VI. Testes em camadas | Passa | Cada cenário de aceite tem caso em [contracts/README.md](contracts/README.md) |
| VII. Telas e estados | Passa, com pendências da UX/UI | Estados e frames TAR 39.01 a 39.12 estão na spec. Pendências abaixo |
| VIII. Clientes sem regra de negócio | Passa | Quem vê, normalização, ordem e filtros são do servidor. O app só manda o texto e os filtros |
| IX. Simplicidade | Passa | Sem OpenSearch nem extensão nova do PostgreSQL. A normalização repete a da SPEC-033 em poucas linhas, com os mesmos casos de teste (D2) |

**Depois do desenho da Fase 1**: a verificação continua igual.

## Contratos e decisões do acervo

- **Contratos:**
  - **Alterado, neste PR:** [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml), versão 0.3.0. O resumo está em [contracts/README.md](contracts/README.md).
  - **Registro, neste PR:** o [README dos contratos](../../docs/04-contratos/openapi/README.md).
  - **Usa, sem alterar:** `getUserManagedUnits` (Estrutura Organizacional) e o filtro `sectorId` de `listUserDirectory` (Usuários), da SPEC-038, só em `scope=team`.
- **ADRs seguidos:** ADR-001, ADR-002, ADR-007, ADR-010, ADR-011, ADR-012, ADR-015, ADR-019, ADR-044, ADR-046, ADR-047 e ADR-061. Nenhum é alterado.
- **Decisões do Suricato:** DEC-023 q2, DEC-024 q1, DEC-052 q2 (o campo "Buscar tarefas" sai de Minhas tarefas até esta spec) e as decisões da PO de 2026-12-02 citadas no `spec.md`, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes).
- **Conflitos com PRs abertos** (AGENTS.md, "Como agir", item 5):
  - **#178, SPEC-036:** base desta spec. O campo "Buscar tarefas" volta a Minhas tarefas aqui, e a "Devolvida" do filtro é a marca `returned` da SPEC-036 (`returned_at` preenchido).
  - **#180, SPEC-038:** o contrato de Tarefas dela também passa a 0.3.0, com a tag `Equipe`, a resposta `TeamForbidden` e o código `TASK_TEAM_NOT_MANAGER`, que esta spec repete igual para o `scope=team`. O merge da segunda junta as duas definições e renumera a versão; o README dos contratos muda na mesma linha. O `scope=team` e o filtro "Minhas / Equipe" só funcionam depois do merge dela.
  - **#179, SPEC-037:** a migração dela também parte da SPEC-036. O merge da segunda refaz o `down_revision` (regra T3 do Chat, repetida aqui).
  - **#170, SPEC-033:** só as regras de texto, copiadas em código (D2). Sem dependência de código.
  - **Premissa desta spec:** cita o ADR-045 no lugar do ADR-047 (PR #181).

## Decisões técnicas

Todas são **proposta do Tech Lead no modo direto** (2026-12-18), listadas para veto. O motivo e o modo de desfazer de cada uma estão na [pesquisa](research.md), no item de mesmo número.

| Nº | Decisão | Motivo | Como desfazer |
| --- | --- | --- | --- |
| D1 | `tasks.search_text` (nulável) e índice GIN parcial `to_tsvector('simple', search_text)`; a busca encontra o começo das palavras | Cumpre o texto da SPEC-033 sem extensão que o provedor ainda não confirmou (ADR-044) | Migração de descida |
| D2 | `search_text` calculado em Python no envio e na edição, pela função `search_document` (sem acento, sem caixa, símbolo vira espaço); tarefas antigas por rotina de preenchimento | Uma regra de normalização por serviço, com os mesmos casos de teste da SPEC-033 | Apagar a rotina e a coluna |
| D3 | `scope` `mine` (padrão) ou `team`; o alcance é uma condição SQL, sem consulta a outros serviços em `mine` | Quem vê é regra de acesso (SC-002); a maioria das buscas não depende de outro serviço | Consulta por etapas |
| D4 | Índice novo `ix_tasks_assignee_visible` (`assignee_id`, parcial em `deleted_at is null`) | Os índices parciais da SPEC-036 só valem com `status` na consulta | Remover o índice |
| D5 | Filtros em SQL; prazo no fuso `TASKS_TIME_ZONE`; "Devolvida" é `returned_at` preenchido; status somam (ou) e filtros diferentes combinam (e) | FR-005 e FR-006 | — |
| D6 | Ordem das abertas pelo prazo e das concluídas pela conclusão, em página com `Pagination` e `totalItems` | FR-007; mesmo formato de `listMyTasks` | Cursor, sem total |
| D7 | `listSearchAssignees`: ids distintos no alcance (até 500), nomes de Usuários, filtro e ordem por nome em memória | O nome é de outro serviço (ADR-001); a lista de responsáveis visíveis é pequena | Coluna de nome guardada |
| D8 | `box` calculado no servidor: `reminders`, `received`, `sent` ou `team` | O app não decide regra | — |
| D9 | Log sem `q`, sem título e sem nome; sem evento de auditoria | O texto buscado pode ser sensível | Acrescentar o campo ao log |
| D10 | Tela de busca própria em `app/tasks/search.jsx`; espera de 400 ms sem digitar; resposta de texto antigo descartada | Mesmo comportamento da SPEC-033 | — |
| D11 | O filtro "Minhas / Equipe" aparece só para quem `getTeamAccess` (SPEC-038) diz ser gestor; o padrão é "Minhas" | FR-003; padrão decidido pela UX/UI | Padrão "Equipe" |

## Pendências que não bloqueiam o plano

- **UX/UI:**
  - o valor inicial do filtro "Minhas / Equipe" do gestor (TAR 39.02). Recomendação: "Minhas";
  - se os frames mostram o total de resultados; a API devolve `totalItems`;
  - a escolha do período de datas (TAR 39.07), que reaproveita o seletor de data do formulário se ele servir;
  - o estado de "Buscar tarefas" em Minhas tarefas depois que a DEC-052 q2 o tirou (TAR 36.01).
- **Specs irmãs:** corrigir o ADR-045 para ADR-047 na premissa desta spec (PR #181).
- **Implantação:** depois da migração, rodar `python -m tasks_api.jobs.backfill_search_text`. Enquanto isso, as tarefas antigas não aparecem na busca por texto.

## Dependências

- **SPEC-036:** base deste planejamento, trazida por `git merge`. O PR desta spec fica em rascunho até o merge dela.
- **SPEC-038:** só para `scope=team`, `getTeamAccess` e o filtro "Minhas / Equipe". As tarefas do `tasks.md` dessa parte esperam o merge dela.
- **SPEC-033:** só as regras de texto, sem código.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/039-busca-de-tarefas/
├── spec.md
├── plan.md               # Este arquivo
├── research.md           # Fase 0: motivos e alternativas de D1 a D11
├── data-model.md         # Fase 1: coluna, índices e consulta
├── quickstart.md         # Fase 1: guia de validação
├── contracts/
│   └── README.md         # Fase 1: mudanças no contrato e casos de teste por cenário
├── checklists/
│   └── requirements.md
└── tasks.md              # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/tasks-api/
├── alembic/versions/20261218_tar004a_task_search.py   # search_text e índices
└── src/tasks_api/
    ├── domain/
    │   └── search_text.py                # `search_document` e a consulta normalizada (D1 e D2)
    ├── application/
    │   ├── search_tasks.py               # alcance, filtros e ordem (D3, D5 e D6)
    │   ├── list_search_assignees.py      # D7
    │   ├── create_task.py e update_task.py   # passam a gravar `search_text`
    │   └── backfill_search_text.py       # preenche as tarefas antigas
    ├── infrastructure/postgres_task_repository.py   # consulta de busca
    ├── jobs/backfill_search_text.py
    └── api/routes/search.py              # as duas rotas, antes de `/tasks/{taskId}`

apps/mobile/src/
├── app/tasks/search.jsx                  # busca e resultados
├── features/tasks/search/                # modelo da busca, filtros e espera de digitação
├── features/tasks/components/            # TaskSearchItem, TaskSearchFilters, AssigneeFilterPicker
├── app/tasks/index.jsx                   # campo "Buscar tarefas" no topo (TAR 36.01)
└── services/tasks/                       # duas funções novas na fachada real e no mock
```

**Decisão de estrutura**:

- Nada de reorganização: os arquivos novos seguem as camadas do `tasks-api`.
- A normalização e a consulta ficam em `domain/search_text.py`, sem banco, para testes unitários com os mesmos casos da SPEC-033.
- As rotas de busca são registradas antes de `/tasks/{taskId}`, como `assignee-options`.

## Ordem de implementação

Tudo nesta branch e neste PR (ADR-039, item 3):

1. **Base:** SPEC-036 trazida por `git merge`.
2. **Fundação:** migração, normalização, gravação do texto nos casos de uso e a rotina de preenchimento.
3. **História 1 (P1):** `searchTasks` com `scope=mine`, a ordem e a tela de busca no aplicativo. É o menor fluxo de ponta a ponta (constituição, IX).
4. **História 2 (P1):** a segurança do alcance, com os testes de contrato e de integração; depois do merge da SPEC-038, `scope=team` e o filtro "Minhas / Equipe".
5. **História 3 (P2):** os filtros de status, responsável e prazo e `listSearchAssignees`.
6. **Conferência com o Figma** de cada tela, com o resultado no PR.

## Conferência com o Figma

Os frames não foram abertos neste planejamento. Na implementação, cada tarefa de tela abre pelo MCP do Figma os frames da tabela de telas do `spec.md` (TAR 39.01 a 39.12) e confere a tela pronta contra eles. O resultado, tela por tela, vai na descrição do PR.

## Ajustes sugeridos ao `spec.md`

- Trocar ADR-045 por ADR-047 na premissa (PR #181).
- Dizer que "Próximos 7 dias" inclui hoje e o sétimo dia depois (cenário 3.4), e que "Devolvida" é a tarefa sem responsável por devolução.

## Acompanhamento de complexidade

Nenhuma violação a justificar. A normalização repetida da SPEC-033 é consciente: um pacote compartilhado exigiria coordenar os dois PRs e `packages/` não recebe regra de serviço (constituição, III).
