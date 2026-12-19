# Plano de implementação: Painel da equipe

**Branch da spec**: `feat/SPEC-038-painel-da-equipe` | **Data**: 2026-12-18 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/038-painel-da-equipe/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4). Foi redigido em modo direto, com as decisões novas listadas para o veto dele na seção "Decisões técnicas". Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

O gestor organizacional abre o Painel da equipe, vê quatro indicadores e a lista das pessoas da equipe com as tarefas abertas e atrasadas de cada uma, abre as tarefas de uma pessoa só para leitura e atribui tarefa a quem é da mesma propriedade dele. Quem gerencia mais de uma equipe filtra por propriedade e setor.

A abordagem técnica, detalhada na [pesquisa](research.md):

- **Tudo no `tasks-api`, sem tabela nem migração.** A equipe é derivada a cada pedido (ADR-061, item 2); os indicadores e as contagens saem das tabelas e dos índices que já existem (D1 e D4).
- **Quem é gestor:** uma operação interna nova de Estrutura Organizacional, `getOrganizationalManagerUnits`, devolve os pares de propriedade e setor de que a pessoa é gestor (D2). O Serviço de Usuários diz quem está ativo neles, pelo filtro novo `sectorId` de `listUserDirectory` (D3).
- **Contrato de Tarefas 0.4.0** com três operações: `getTeamAccess`, `getTeamPanel` e `listTeamMemberTasks`. `getTask` passa a abrir a tarefa da equipe ao gestor, só para leitura (D5).
- **Recusa:** HTTP 403 `TASK_TEAM_NOT_MANAGER` para quem não é gestor; alterar tarefa que não é dele devolve 409 `TASK_ACTION_NOT_ALLOWED` (D6).
- **Aplicativo:** duas telas novas (painel e tarefas da pessoa), o detalhe e o formulário da SPEC-035 e da SPEC-036 reaproveitados, a entrada só para gestor (D9 a D11).

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`tasks-api`, `org-api` e `users-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: as dos serviços atuais. Nenhuma dependência nova no backend nem no aplicativo.

**Armazenamento**: PostgreSQL do `tasks-api` (`sura_tarefas`, ADR-001). **Nenhuma migração**: as consultas usam `ix_tasks_open_assignee` e `ix_tasks_done_assignee` da SPEC-036. Nenhum outro serviço ganha tabela (D1).

**Testes**:

- **`tasks-api`:** pytest em `tests/unit` (cálculo dos indicadores e regra do gestor), `tests/contract` e `tests/integration`.
- **`org-api`:** a regra das unidades de `getOrganizationalManagerUnits`; **`users-api`:** o filtro `sectorId`.
- **Aplicativo:** Jest e React Native Testing Library.
- **Por cenário:** os casos estão em [contracts/README.md](contracts/README.md).

**Plataforma alvo**: os contêineres atuais (ADR-002); aplicativo Android e iOS.

**Partes afetadas**:

- `services/tasks-api`: rotas, casos de uso, consulta de equipe e a regra de quem vê;
- `services/org-api`: `getOrganizationalManagerUnits`; `services/users-api`: o filtro `sectorId`;
- `apps/mobile`: painel, tarefas da pessoa, entrada do gestor e o formulário com responsável escolhido;
- no acervo, já alterados nesta branch: os contratos de Tarefas (0.4.0), de Estrutura Organizacional e de Usuários, o README dos contratos e as revisões do ADR-019, ADR-046 e ADR-047.

**Metas de desempenho**:

- SC-001 (painel em até 3 s para 50 pessoas e 2.000 tarefas abertas): duas consultas síncronas (D2 e D3, ADR-061) e uma consulta agregada por `assignee_id`, com os índices parciais da SPEC-036 (D4). A medida contra a meta é uma tarefa do `tasks.md`.

**Restrições**:

- **LGPD e segurança (constituição, IV):**
  - o gestor só lê tarefa atribuída a quem é da equipe agora (vínculo atual, sem cache) e nunca o lembrete;
  - a recusa de quem não é da equipe é 404, sem revelar que a tarefa existe (ADR-047);
  - a pessoa fora do ar nos serviços devolve 503 (*fail closed*).
- **Falhas:** nome, cargo e foto degradam como em Minhas tarefas (SPEC-036, D10); Estrutura e Usuários fora do ar recusam o painel.
- **Offline:** dados já carregados continuam visíveis, com a hora de `generatedAt`; atribuir fica indisponível (TAR 38.05).

**Escala e escopo**:

- 3 operações novas no contrato de Tarefas, 1 em Estrutura, 1 parâmetro em Usuários e 1 código de erro;
- no aplicativo, 2 telas novas, a entrada no menu do gestor e o filtro.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` sem `[NEEDS CLARIFICATION]`. O que falta fica como pendência com padrão provisório. Planejada sobre a base SPEC-036 (um nível, trazida por `git merge`), conforme a regra 4 do `AGENTS.md` |
| II. Contrato primeiro e compatível | Passa | Os três contratos foram alterados nesta branch, antes do código, e passam no lint do Redocly. Só acrescentam operação, parâmetro opcional e valor: nada é removido nem muda de tipo. Segue ADR-010, ADR-011, ADR-012 e ADR-019 (revisto) |
| III. Serviços donos dos próprios dados | Passa | A equipe vem de Estrutura e Usuários por API, sem réplica nem chave entre bancos (ADR-001) |
| IV. Segurança, autorização e LGPD | Passa | Sem permissão nova (ADR-061, item 1): `tasks.tasks.read` e a conferência do gestor no servidor, a cada pedido. A recusa tem código próprio (ADR-019, revisto). O gestor lê só tarefa atribuída, nunca lembrete. Chamada entre serviços com o token do ADR-031 |
| V. Auditoria, histórico e observabilidade | Passa | A leitura pelo gestor não é alteração: sem histórico. A tentativa de ler tarefa que não vê segue o evento `TaskAccessDenied` (ADR-008). Logs sem título, com correlação |
| VI. Testes em camadas | Passa | Cada cenário de aceite tem caso em [contracts/README.md](contracts/README.md) |
| VII. Telas e estados | Passa, com pendências da UX/UI | Estados e frames TAR 38.01 a 38.16 estão na spec. Pendências abaixo |
| VIII. Clientes sem regra de negócio | Passa | Equipe, indicadores, quem pode atribuir e quem é gestor são do servidor. O app mostra o que recebe |
| IX. Simplicidade | Passa | Sem tabela, cache, serviço nem dependência. A única operação nova fora de Tarefas é a que o ADR-061 já previu |

**Depois do desenho da Fase 1**: a verificação continua igual.

## Contratos e decisões do acervo

- **Contratos alterados, neste PR** (resumo em [contracts/README.md](contracts/README.md)):
  - [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml), versão 0.4.0;
  - [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): `getOrganizationalManagerUnits`;
  - [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml): `sectorId` em `listUserDirectory`;
  - [README dos contratos](../../docs/04-contratos/openapi/README.md): o código `TASK_TEAM_NOT_MANAGER`.
- **ADRs:**
  - **Revistos, neste PR, como o ADR-061 manda:** [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) (o código e a segunda exceção do 403), [ADR-046](../../docs/02-arquitetura/adrs/ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md) e [ADR-047](../../docs/02-arquitetura/adrs/ADR-047-quem-atribui-e-quem-ve-tarefas.md) (linha "Revisão" para o ADR-061) e o [ADR-061](../../docs/02-arquitetura/adrs/ADR-061-avisos-de-tarefa-e-painel-da-equipe.md) (resposta da DEC-093).
  - **Seguidos:** ADR-001, ADR-002, ADR-003, ADR-007, ADR-010, ADR-011, ADR-012, ADR-015, ADR-029, ADR-031, ADR-046, ADR-047 e ADR-061.
- **Decisões do Suricato:** DEC-023 q2, DEC-024 q2, DEC-093 (o gestor do principal do setor é o principal da propriedade) e as decisões da PO de 2026-12-02 citadas no `spec.md`, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes).
- **Conflitos com PRs abertos** (AGENTS.md, "Como agir", item 5):
  - **#178, SPEC-036:** base desta spec. O contrato de Tarefas desta branch parte da versão 0.2.0 dela.
  - **#179, SPEC-037:** a entrada do painel no menu (TAR 38.07) é acrescentada sobre a entrada de Minhas tarefas dela (TAR 37.07). Como não há empilhamento em dois níveis, essa tarefa espera o merge da 037 (D11). Sem outro conflito de contrato: a 037 só altera Notificações.
  - **#181, SPEC-039:** o filtro "Minhas/Equipe" usa `getTeamPanel` e a regra de equipe desta spec; o plano dela espera o merge desta.
  - **#167 (SPEC-030):** entrou antes na `dev`, com o contrato de Tarefas em 0.3.0 (`getTaskSummary`). No merge da `dev` nesta branch, em 2026-12-19, esta spec passou a 0.4.0; as operações não colidem. A origem no detalhe (TAR 38.13) usa a consulta dela (`getMessageReference`), que também responde a quem não participa da conversa.

## Decisões técnicas

Todas são **proposta do Tech Lead no modo direto** (2026-12-18), listadas para veto. O motivo e o modo de desfazer de cada uma estão na [pesquisa](research.md), no item de mesmo número.

| Nº | Decisão | Motivo | Como desfazer |
| --- | --- | --- | --- |
| D1 | Nenhuma tabela, cache nem migração; a equipe é derivada a cada pedido | ADR-061, item 2; `RN-ORG-117` e `RN-ORG-118` valem na hora | Cache de vida curta |
| D2 | `getOrganizationalManagerUnits` em Estrutura: pares (propriedade, setor) com os nomes e a fonte | ADR-061, consequências; nomes de uma vez, sem consulta extra para o filtro | Operação por propriedade |
| D3 | A equipe vem de `listUserDirectory` com `propertyId` e o novo `sectorId` repetido, uma chamada por propriedade | O Serviço de Usuários é dono do vínculo vigente (ADR-061) | Operação própria de equipe em Usuários |
| D4 | Indicadores e contagens numa consulta agregada por `assignee_id`, sem lembretes, devolvidas nem excluídas | SC-001 com os índices da SPEC-036 | Coluna de resumo |
| D5 | Três operações no contrato de Tarefas e `getTask` aberto ao gestor para leitura | O detalhe e as ações já existem (SPEC-036) | Operação de leitura própria para a equipe |
| D6 | 403 `TASK_TEAM_NOT_MANAGER`; tarefa de fora da equipe, 404; alteração sem papel, 409 | ADR-061, itens 3 e 4 | — |
| D7 | `getTeamAccess` devolve 200 com `isManager`; o painel e as tarefas da pessoa devolvem 403 | O app precisa decidir a entrada sem tratar erro | Usar o 403 do painel |
| D8 | `onTimePercent` em inteiro, arredondado ao mais próximo; nulo sem dado | Mostra "sem dado", e não 0% (FR-004) | Uma casa decimal |
| D9 | `canAssign` calculado no servidor pela propriedade do gestor; o painel não pagina (até 200 pessoas) | FR-007; SC-001 fala em 50 pessoas | Paginar `members` |
| D10 | Telas novas em `app/tasks/team/`; o detalhe e o formulário são os existentes | Sem regra de negócio no cliente | — |
| D11 | A entrada do gestor usa `getTeamAccess` e fica abaixo de Minhas tarefas; até a 037, o painel abre pela rota | TAR 38.07 depende da SPEC-037 | — |
| D12 | Log do painel: contagens e latência de cada dependência, sem nomes nem títulos | Princípios IV e V | — |

## Pendências que não bloqueiam o plano

- **PO:**
  - **P1. DEC-093** (quem é gestor do responsável principal do setor): respondida em 2026-12-10 e confirmada em 2026-12-11. É o principal da propriedade. A implementação, nesta branch, acrescenta `sectorManagers` a `getOrganizationalManagerUnits` e `userId` opcional a `resolveOrganizationalManager` (D2), e registra a regra nas `RN-ORG-114` e `RN-ORG-115` e numa revisão do ADR-061.
  - **P2. Arredondamento de `onTimePercent`.** Recomendação: inteiro (D8).
- **UX/UI:**
  - o filtro com nenhuma pessoa na unidade escolhida (a lista vazia com o filtro aplicado, sem frame);
  - a hora da última atualização no estado sem conexão (TAR 38.05) e o texto do TAR 38.16 dependem dos frames;
  - a entrada do painel no menu (TAR 38.07) depende da entrada de Minhas tarefas (SPEC-035, SPEC-036 e SPEC-037).
- **Specs irmãs:** nada em aberto.
- **Implantação:** nenhuma etapa além de publicar o `org-api` e o `users-api` antes do `tasks-api`.
- **Divergência no código, resolvida nesta branch:** `organizational_manager_queries.py` resolvia só a fonte `property`, embora os responsáveis de setor já estivessem na `dev` (SPEC-009). `resolveOrganizationalManager` (usada pela SPEC-035) e `getOrganizationalManagerUnits` agora calculam as duas fontes pela mesma regra (`RN-ORG-114` e `RN-ORG-115`), na T003.
- **Conflito com a SPEC-002, resolvido no merge da `dev` (2026-12-19):** a SPEC-002 entrou na `dev` com uma `getUserManagedUnits` própria (`GET /managed-units/{userId}`, para o Serviço de Arquivos), com outra regra: as responsabilidades diretas da pessoa, inclusive as adicionais. A operação desta spec (D2) mantém a rota `GET /organizational-managers/managed-units` e passa a `getOrganizationalManagerUnits`, porque o contrato não pode repetir o `operationId` e a autorização interna do `org-api` é indexada por ele. A consequência do ADR-061 que dizia que a rota era uma só foi corrigida no mesmo merge.

## Dependências

- **SPEC-036:** base deste planejamento, trazida por `git merge`. O PR desta spec fica em rascunho até o merge dela.
- **SPEC-013 e SPEC-009:** os responsáveis de propriedade e de setor, que alimentam `getOrganizationalManagerUnits` (o ADR-061 pede o merge delas antes da implementação).
- **SPEC-037:** só para a entrada do menu (D11). A tarefa correspondente do `tasks.md` espera o merge dela.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/038-painel-da-equipe/
├── spec.md
├── plan.md               # Este arquivo
├── research.md           # Fase 0: motivos e alternativas de D1 a D12
├── data-model.md         # Fase 1: a equipe derivada e as consultas
├── quickstart.md         # Fase 1: guia de validação
├── contracts/
│   └── README.md         # Fase 1: mudanças nos contratos e casos de teste por cenário
├── checklists/
│   └── requirements.md
└── tasks.md              # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/tasks-api/src/tasks_api/
├── domain/
│   └── team_indicators.py            # on-time, grupos e arredondamento, sem banco (D4 e D8)
├── application/
│   ├── team_scope.py                 # unidades do gestor e a equipe (D2 e D3)
│   ├── get_team_access.py
│   ├── get_team_panel.py
│   ├── list_team_member_tasks.py
│   ├── visible_task.py               # passa a abrir a tarefa da equipe, só leitura (D5)
│   └── ports/managed_units.py
├── infrastructure/
│   ├── clients/org_api_managed_units.py      # `getOrganizationalManagerUnits`
│   ├── clients/users_api_directory.py        # `listUserDirectory` por propriedade e setores
│   └── postgres_task_repository.py           # consulta agregada da equipe e a lista da pessoa
└── api/
    ├── routes/team.py                # as três rotas, registradas antes de `/tasks/{taskId}`
    ├── schemas.py e errors.py        # schemas novos e `TASK_TEAM_NOT_MANAGER`
    └── dependencies.py

services/org-api/src/org_api/
├── application/organizational_manager_queries.py   # unidades do gestor (D2)
└── api/routes/organizational_managers.py           # `GET /organizational-managers/managed-units`

services/users-api/src/users_api/                    # filtro `sectorId` de `listUserDirectory` (D3)

apps/mobile/src/
├── app/tasks/team/index.jsx          # painel e filtro
├── app/tasks/team/[userId].jsx       # tarefas da pessoa
├── app/tasks/new.jsx                 # aceita o responsável já escolhido (TAR 38.15)
├── features/tasks/team/              # modelo do painel, filtro e acesso do gestor
└── services/tasks/                   # três funções novas na fachada real e no mock
```

**Decisão de estrutura**:

- Nada de reorganização: os arquivos novos seguem as camadas de cada serviço.
- A regra dos indicadores fica em `domain/team_indicators.py`, sem banco nem relógio, para testes unitários.
- As rotas da equipe são registradas antes de `/tasks/{taskId}`, como `assignee-options`.

## Ordem de implementação

Tudo nesta branch e neste PR (ADR-039, item 3):

1. **Base:** SPEC-036 trazida por `git merge`. O `/speckit-implement` só começa depois do merge da SPEC-013 e da SPEC-009 na `dev`.
2. **Fundação:** `getOrganizationalManagerUnits` e o filtro `sectorId`; a regra da equipe (`team_scope`) e o código de erro.
3. **História 1 (P1):** `getTeamAccess`, `getTeamPanel` e o painel no aplicativo. É o menor fluxo de ponta a ponta (constituição, IX).
4. **História 2 (P1):** `listTeamMemberTasks`, a leitura em `getTask` e as telas da pessoa e do detalhe.
5. **História 3 (P2):** atribuir pelo painel, com `canAssign` e o TAR 38.16.
6. **História 4 (P3):** o filtro por propriedade e setor.
7. **Entrada no menu** (TAR 38.07), depois do merge da SPEC-037.
8. **Conferência com o Figma** de cada tela, com o resultado no PR.

## Conferência com o Figma

Os frames não foram abertos neste planejamento. Na implementação, cada tarefa de tela abre pelo MCP do Figma os frames da tabela de telas do `spec.md` (TAR 38.01 a 38.16) e confere a tela pronta contra eles. O resultado, tela por tela, vai na descrição do PR.

## Ajustes sugeridos ao `spec.md`

- Feito na análise de 2026-12-18: ADR-045 trocado por ADR-047 no `spec.md`.
- Feito em 2026-12-18: DEC-093 citada no FR-002 e nos casos de borda do `spec.md`.

## Acompanhamento de complexidade

Nenhuma violação a justificar.
