# Plano de implementação: Criar e atribuir tarefa

**Branch da spec**: `feat/SPEC-035-criar-e-atribuir-tarefa` | **Data**: 2026-12-04 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/035-criar-e-atribuir-tarefa/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

**Dev dono**: Eduardo Kipper, também Tech Lead desta spec. Por decisão dele, de 2026-12-04, o `tasks.md` é detalhado para um dev júnior: tarefas pequenas, cada uma com os arquivos que altera e os testes que escreve. Motivo: o plano envolve um serviço novo, três serviços existentes e o aplicativo; tarefas pequenas facilitam a revisão do QA e permitem dividir o trabalho depois.

## Resumo

O colaborador cria um lembrete para si ou atribui uma tarefa a um colega ativo da mesma propriedade, inclusive a partir de uma mensagem do Chat. Toda criação e toda troca de responsável ficam no histórico e na auditoria. Quem vê a tarefa e o que acontece na inativação, na transferência e no fim da guarda seguem a DEC-023 e a DEC-024 do Suricato, confirmadas em 2026-12-04 e registradas no ADR-045 e no ADR-046, criados neste PR.

A abordagem técnica, detalhada na [pesquisa](research.md):

- **Serviço:** o `tasks-api`, novo, previsto no HLD, com banco `sura_tarefas` e contrato próprio, de três operações: `createTask`, `getTask` e `listAssigneeOptions` (D1 e D2).
- **Acesso:**
  - duas permissões próprias, `tasks.tasks.create` e `tasks.tasks.read`, concedidas a todos os perfis na implantação, porque todo colaborador cria e atribui (D3);
  - a tarefa é vista só por quem criou e pelo responsável; os demais recebem 404 `TASK_NOT_FOUND`;
  - o gestor entra pelo Painel da equipe, na SPEC-038 (D4).
- **Colegas:**
  - vêm do diretório de Usuários criado pela SPEC-022, filtrado pela propriedade de quem pede, com o cargo de Estrutura Organizacional e a foto de Arquivos (D5);
  - o responsável é conferido no servidor (FR-007).
- **Modelo:**
  - o lembrete é derivado de quem criou ser o responsável (D6);
  - o prazo é data com hora opcional, no horário local, e o atraso é calculado na leitura (D7);
  - a criação é idempotente por `Idempotency-Key` (D8);
  - a origem no Chat guarda só os identificadores (D9).
- **Inativação e transferência:** uma reconciliação periódica no `tasks-api` aplica a DEC-024 q2 e q3, sem mudar o `users-api`. Estrutura Organizacional ganha uma operação interna que resolve o gestor organizacional (D10 e D11).
- **Histórico:** tabela só de inclusão, com permissões de banco separadas para o serviço e para a rotina de guarda, que apaga o que passou de 5 anos (D12 e D14).
- **Dependência:** as operações de diretório estão na SPEC-022, ainda sem merge. Esta spec se empilhou na branch dela em 2026-12-04 e só recebe merge depois dela (D13).

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`tasks-api`, `org-api`, `users-api` e `files-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: as do `org-api`: FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, psycopg 3, httpx, uvicorn e `sura-common`. Nenhuma dependência nova no backend nem no aplicativo.

**Armazenamento**: PostgreSQL do `tasks-api` (ADR-001), banco `sura_tarefas`, já previsto no Compose, com as tabelas `tasks` e `task_history` e três papéis de banco ([modelo de dados](data-model.md)). Nenhum outro serviço ganha tabela.

**Testes**:

- **`tasks-api`:** pytest em `tests/unit`, `tests/contract` e `tests/integration`, com o banco do Compose, como no `org-api`.
- **`org-api` e `users-api`:** testes de contrato das operações internas alteradas.
- **Aplicativo:** Jest e React Native Testing Library, como em `features/users`.
- **Por cenário:** os casos estão em [contracts/README.md](contracts/README.md).

**Plataforma alvo**: serviço em contêiner gerenciado (ADR-002), com o processo de reconciliação em laço e a rotina de guarda de execução diária; aplicativo Android e iOS.

**Partes afetadas**:

- `services/tasks-api`, novo;
- `services/org-api`: operação interna `resolveOrganizationalManager` e o consumidor novo em `lookupJobTitlesByIds`;
- `services/users-api`: filtro `propertyId`, campo `sectorId` e o consumidor novo no diretório; comando que concede as duas permissões a todos os perfis; carga local com as permissões;
- `services/files-api`: o consumidor novo em `issueFileReadUrl`;
- `apps/mobile`: formulário de criação, escolha do responsável e componente da origem;
- `infra/compose`: contêineres do `tasks-api` (serviço, migrações, registro do catálogo e reconciliação), papéis de banco, rota no gateway e mock pelo Prism;
- no acervo: o contrato novo, os acréscimos nos contratos de Usuários, Estrutura Organizacional e Arquivos, o README dos contratos, o `redocly.yaml`, o ADR-019, o ADR-045 e o ADR-046.

**Metas de desempenho**:

- A conferência das permissões não acrescenta chamada: a identidade já vem de `GET /auth/me/permissions`, com o cache de autorização da Auth API (ADR-009).
- `createTask` com responsável faz uma consulta a Usuários; o lembrete não faz nenhuma.
- `listAssigneeOptions` atende o SC-006 com uma consulta filtrada por propriedade, uma consulta de cargos em lote e a emissão das fotos, como o `chat-api` faz em `searchChatDirectory`. A página padrão tem 50 itens.
- A reconciliação faz uma consulta a cada 100 responsáveis.

**Restrições**:

- **LGPD e segurança (constituição, IV):**
  - a tarefa de outra pessoa não se revela (404);
  - a origem não traz conteúdo da conversa;
  - os eventos de auditoria não trazem título nem descrição;
  - o histórico é imutável no banco.
- **Falhas:** *fail closed* com 503 quando a identidade ou o Serviço de Usuários não respondem.
- **Offline:** o aplicativo mantém o formulário e a `Idempotency-Key` para a nova tentativa.

**Escala e escopo**:

- até 300 colaboradores ativos por propriedade (SC-006);
- 3 operações públicas, 1 interna nova e 2 permissões;
- 6 acréscimos em operações internas existentes;
- 2 tabelas, 1 processo em laço e 1 rotina;
- no aplicativo, 1 tela (formulário), 1 folha (escolha do responsável) e 1 componente (origem).

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | O `spec.md` foi esclarecido em 2026-12-02, sem `[NEEDS CLARIFICATION]`, e as premissas da DEC-023 e da DEC-024 foram confirmadas em 2026-12-04. Spec, plano, contrato e ADRs ficam na branch da spec, antes do código. A história 3 depende de specs do Chat sem planejamento (veja Ordem de entrega) |
| II. Contrato primeiro e compatível | Passa | O contrato novo de Gerenciamento de Tarefas e os acréscimos em Usuários, Estrutura Organizacional e Arquivos estão nesta branch desde 2026-12-04, antes de qualquer código e do `/speckit-tasks`, feitos sobre a SPEC-022 empilhada (D13), porque alteram operações que só existem nela. Falta só o valor `gerenciamento-de-tarefas` em `ServiceIdentifier`, de Autenticação e Acessos, que entra com a SPEC-004 (contracts/README.md). Tudo é acréscimo e segue o ADR-010, o ADR-011, o ADR-012 e o ADR-019 (revisto neste PR). Mocks de dependência e de cliente pelo ADR-021 |
| III. Serviços donos dos próprios dados | Passa | Serviço previsto no HLD, seção 5.3, com banco próprio. Usuários, cargos, fotos e gestor são consultados por API. A propriedade e o setor do responsável ficam guardados como referência, com origem e atualização descritas (D10) |
| IV. Segurança, autorização e LGPD | Passa | Toda operação exige permissão do ADR-007: `tasks.tasks.create` ou `tasks.tasks.read`, concedidas a todos os perfis (D3). Além dela, valem a regra da mesma propriedade e a de quem vê. As decisões de mão única estão no ADR-045 (permissões, quem atribui e quem vê, DEC-023) e no ADR-046 (guarda, inativação e transferência, DEC-024). O token e as permissões são conferidos como no `org-api`, em *fail closed*. As rotas internas seguem o ADR-031. A guarda de 5 anos depende de validação jurídica, registrada como pendência externa |
| V. Auditoria, histórico e observabilidade | Passa | Item no histórico na mesma transação e evento `registration_changes` a cada criação e troca; `TaskAccessDenied` na leitura recusada (D12). Logs JSON com o `X-Correlation-ID` propagado nas chamadas e guardado no histórico |
| VI. Testes em camadas | Passa | Cada cenário de aceite tem caso em [contracts/README.md](contracts/README.md). Os cenários 3.5 a 3.7 dependem do Chat e terão verificação no aplicativo e manual. O teste de integração confere a imutabilidade do histórico com o papel do serviço |
| VII. Telas e estados | Passa, com pendência da UX/UI | Os estados e os frames 35.01 a 35.21 estão na spec desde 2026-12-04. Falta a entrada do módulo no aplicativo, pedido à UX/UI registrado na spec. O código usa os componentes que o aplicativo já tem (`TextField`, `OptionSheet`, `SearchField`, `PersonRow`, `StateCard`, `InlineNotice` e `Button`). Os componentes do módulo citados na spec (`Tarefas / Pessoa da equipe` e `Tarefas / Aviso flutuante`) usam o equivalente existente (`PersonRow` e o aviso do Chat); o que não tiver equivalente nasce em `features/tasks/components/` |
| VIII. Clientes sem regra de negócio | Passa | Permissão, propriedade, responsável, lembrete, atraso e visibilidade são decididos no servidor. O aplicativo esconde a criação sem `tasks.tasks.create`, como nas outras áreas (`useUserPermissions`), mas o 403 continua tratado. Também corta o texto do Chat no título e mostra "Eu (lembrete)", que é apresentação |
| IX. Simplicidade | Passa, com justificativas | Serviço novo previsto no HLD. O processo de reconciliação, a rotina de guarda e os papéis de banco a mais estão justificados em "Acompanhamento de complexidade". Nenhuma dependência nova, nenhuma fila e nenhuma mudança no fluxo de inativação do `users-api` |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho acrescentou a operação interna `resolveOrganizationalManager` (princípio III) e o código `TASK_NOT_FOUND` no ADR-019 (princípio II).

**Revisão de 2026-12-04**: a primeira versão deste plano dispensava permissão e só exigia login, o que contrariava o princípio IV. Por decisão do Tech Lead, as operações passam a exigir `tasks.tasks.create` e `tasks.tasks.read`, concedidas a todos os perfis (D3 e ADR-045).

## Contratos e decisões do acervo

- **Contratos:**
  - **Novo, neste PR:** [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml), com `createTask`, `getTask` e `listAssigneeOptions` e as permissões `tasks.tasks.create` e `tasks.tasks.read`, registrado no `redocly.yaml` e no [README dos contratos](../../docs/04-contratos/openapi/README.md), junto com o código `TASK_NOT_FOUND`.
  - **Acréscimos feitos em 2026-12-04, sobre a SPEC-022 empilhada, antes do código (D13):** [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml). A lista está em [contracts/README.md](contracts/README.md).
  - A pasta `contracts/` desta spec traz só esse resumo e os casos de teste.
- **ADRs:**
  - **Novos, neste PR:** [ADR-045 — Quem atribui e quem vê tarefas](../../docs/02-arquitetura/adrs/ADR-045-quem-atribui-e-quem-ve-tarefas.md) (DEC-023 e as permissões) e [ADR-046 — Guarda e troca automática de responsável das tarefas](../../docs/02-arquitetura/adrs/ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md) (DEC-024). Os números 040 a 043 estão reservados em branches abertas, e o 044 está na `dev`.
  - **Revisto, neste PR:** [ADR-019 — Respostas e erros de autorização](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), com a classe Gerenciamento de Tarefas no catálogo.
  - **Seguidos:** ADR-001, ADR-002, ADR-003, ADR-005, ADR-007, ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, ADR-015, ADR-021, ADR-022, ADR-029, ADR-030, ADR-031, ADR-039 e ADR-044.
- **Decisões do Suricato:** DEC-022 (q1 a q3), DEC-023 (q1 e q2) e DEC-024 (q1 a q3), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes).
- **Conflitos com PRs abertos** (AGENTS.md, "Como agir", item 5):
  - **#159, SPEC-022 (Conversas):**
    - é a base desta spec, empilhada em 2026-12-04 (D13). Os acréscimos de consumidor, o `propertyId` e o `sectorId` no diretório mudam operações dela;
    - resolução: os acréscimos entram só nesta branch, e quem revisa a SPEC-022 é avisado no PR;
    - os conflitos de texto no README dos contratos, no `redocly.yaml` e no ADR-019 já foram resolvidos no merge, com os dois lados.
  - **#145, SPEC-009, e #150, SPEC-013 (responsáveis do setor):**
    - a SPEC-013 está em validação e deve receber merge antes desta. Ela troca `properties.manager_id` pela tabela `property_managers`, e `resolveOrganizationalManager` lê o principal de lá (T071);
    - a fonte `sector` entra nesta spec, reaproveitando a `reference` da SPEC-009, se ela já estiver na `dev` quando a T071 começar; senão, a SPEC-009 a acrescenta, sem mudar o contrato (revisão de 2026-12-04, depois do `/speckit-analyze`).
  - **#137, SPEC-004 (token de serviço):** o `ServiceIdentifier` ganha `gerenciamento-de-tarefas` na spec que receber merge depois. Até lá, `local` e `test` dispensam o token, como nas demais rotas internas.
  - **#167, SPEC-030 (comandos do Chat):**
    - a história 5 dela depende deste contrato;
    - a recusa por permissão do cenário 4 dela acontece para o perfil sem `tasks.tasks.create` (ADR-045);
    - recomendação para o plano dela: o Chat publica o aviso "Fulano criou a tarefa X", confere a tarefa numa operação interna do `tasks-api` e define o link direto para a mensagem (D9).
  - **#168, SPEC-031 (exclusão de mensagens):** a situação apagada ou removida vem do Chat; esta spec só mostra o aviso dela.
  - **#178 a #181, SPEC-036 a SPEC-039:** usam o modelo desta spec. Pontos a levar a elas:
    - o responsável pode ficar nulo na devolução (SPEC-036), com migração simples (`drop not null`);
    - o controle de versão de concorrência entra com a edição (SPEC-036);
    - o fuso vem da propriedade do responsável (SPEC-037), sem migração (D7);
    - a busca sem acento pede índice próprio (SPEC-039);
    - a tarefa que volta a quem criou passa a ser lembrete pela regra (D6), e onde ela aparece é decisão da SPEC-036.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/035-criar-e-atribuir-tarefa/
├── spec.md
├── plan.md               # Este arquivo
├── research.md           # Fase 0: decisões técnicas D1 a D15
├── data-model.md         # Fase 1: tabelas, transições e papéis de banco
├── quickstart.md         # Fase 1: guia de validação
├── contracts/
│   └── README.md         # Fase 1: acréscimos nos contratos e casos de teste por cenário
├── checklists/
│   └── requirements.md
└── tasks.md              # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/tasks-api/                              # novo (D1)
├── pyproject.toml                               # mesmas dependências do org-api
├── alembic/versions/                            # tasks, task_history e permissões dos papéis (D12)
├── src/tasks_api/
│   ├── register_permission_catalog.py           # catálogo `tasks`, como no org-api (D3)
│   ├── domain/
│   │   ├── permissions.py                       # tasks.tasks.create e tasks.tasks.read (D3)
│   │   ├── task.py                              # título, lembrete, prazo e atraso (D6 e D7)
│   │   ├── history.py                           # item do histórico e mudanças
│   │   └── reassignment.py                      # regra da inativação e da transferência (D10)
│   ├── application/
│   │   ├── ports/                               # repositórios, diretório, cargos, fotos, gestor, auditoria
│   │   ├── create_task.py                       # validação do responsável e idempotência (D5 e D8)
│   │   ├── get_task.py                          # quem vê (D4)
│   │   ├── list_assignee_options.py             # colegas da propriedade (D5)
│   │   └── reconcile_assignees.py               # trocas automáticas (D10)
│   ├── infrastructure/
│   │   ├── database/                            # modelos e repositórios PostgreSQL
│   │   ├── clients/                             # auth_api_permission_resolver, users_api_directory,
│   │   │                                        # org_api_job_titles, org_api_manager, files_api_read_url,
│   │   │                                        # circuit_breaker (padrão do org-api)
│   │   └── audit/structured_log_audit_trail.py
│   ├── api/                                     # rotas, schemas, erros e dependências
│   ├── jobs/
│   │   ├── reconcile_assignees.py               # laço, ou --once
│   │   └── purge_expired.py                     # guarda (D14)
│   ├── settings.py
│   └── main.py
└── tests/unit, tests/contract e tests/integration

services/org-api/src/org_api/
├── application/organizational_manager_queries.py   # novo: RN-ORG-114 e RN-ORG-115 (D11)
└── api/routes/                                     # resolveOrganizationalManager; consumidor em lookupJobTitlesByIds

services/users-api/src/users_api/
├── grant_permissions_to_all_roles.py               # novo: concede permissões a todos os perfis, uma vez (D3)
├── seed_local.py                                   # perfis locais com tasks.tasks.create e tasks.tasks.read
├── api/routes/ e api/internal_auth.py              # propertyId, sectorId e consumidor no diretório
└── infrastructure/                                 # filtro por propriedade na consulta do diretório

services/files-api/src/files_api/                   # consumidor em issueFileReadUrl

apps/mobile/src/
├── app/tasks/new.jsx                               # formulário; parâmetros opcionais de origem e texto (história 3)
├── features/tasks/
│   ├── task-form-model.js                          # título de uma linha, corte do texto do Chat, chave do pedido
│   └── components/AssigneePicker/ e TaskSourceLink/
└── services/tasks/                                 # fachada real e mock (docs/mocks.md)

infra/
├── compose/docker-compose.yml                      # tasks-api, -init, -catalogo, reconciliação, mock-tarefas (Prism);
│                                                   # o -catalogo entra no depends_on da users-api-carga
├── compose/postgres/init/                          # papéis sura_tarefas_app e sura_tarefas_expurgo
├── compose/gateway/nginx.conf                      # /api/v1/tasks
├── compose/mocks/toxiproxy.json                    # porta 8671 para o mock (a 8670 é do mock-chat)
└── docker/                                         # Dockerfile do tasks-api
```

**Decisão de estrutura**:

- O `tasks-api` segue as camadas do padrão dos serviços Python.
- Do `org-api`, copia os clientes HTTP, o circuit breaker, a resolução da identidade e a auditoria. Do `files-api`, copia a forma das rotinas (`jobs/`).
- As regras de lembrete, atraso e troca automática ficam no domínio, sem banco nem HTTP, para serem testadas de forma unitária.
- No `org-api`, no `users-api` e no `files-api`, as mudanças são acréscimos, sem reorganizar o que existe.
- No aplicativo, os nomes de pasta seguem o código atual, em inglês.

## Ordem de entrega

Tudo nesta branch e neste PR (ADR-039, item 3):

1. **Base:** a SPEC-022 já está nesta branch, empilhada em 2026-12-04 (D13). Os acréscimos nos contratos de Usuários, Estrutura Organizacional e Arquivos já estão nesta branch, decididos pelo Tech Lead em 2026-12-04, antes do `/speckit-tasks`. O PR fica em rascunho até o merge da SPEC-022.
2. **Histórias 1, 2 e 4 (P1 e P2):** `tasks-api` com as três operações, as permissões e o registro do catálogo, histórico, auditoria e papéis de banco; o comando de concessão das permissões a todos os perfis; os acréscimos no `users-api`, no `org-api` e no `files-api`; o Compose; o formulário e a escolha do responsável no aplicativo. É o menor fluxo de ponta a ponta que gera valor (constituição, IX).
3. **FR-016 a FR-018:** `resolveOrganizationalManager`, a reconciliação e a rotina de guarda.
4. **História 3 (P2)**, com o escopo decidido pelo Tech Lead em 2026-12-04 (D9):
   - nesta spec, e só isto entra no `tasks.md`: a origem no `createTask`, a rota do formulário com o texto e a origem, o corte do título e o componente `TaskSourceLink`;
   - o que depende do Chat — a ação na mensagem, o comando /tarefa, o aviso na conversa, abrir a mensagem e os avisos de apagada ou removida — espera o planejamento da SPEC-030 e da SPEC-031. Os cenários 3.2 e 3.4 a 3.7 entram no `tasks.md` como dependência, sem tarefa, e são conferidos quando aqueles planos existirem.

   Se os cenários 3.2 e 3.4 a 3.7 ficarem travados por mais de 3 dias úteis, saem para uma spec de continuação, com a aprovação de quem responde pelo papel de PO (AGENTS.md, regra 9).

## Pendências que não bloqueiam o plano

- **UX/UI:** onde o módulo entra no aplicativo (pedido já registrado na spec). Até lá, o formulário é aberto pela rota `/tasks/new`. Os frames chegaram em 2026-12-04; o prazo continua digitado com máscara (D15), a conferir contra os frames 35.02 e 35.03. Depois de salvar, o aplicativo volta para a tela de onde veio, até a SPEC-036 criar Minhas tarefas.
- **PO:** quando o responsável inativado não tem gestor ativo e quem criou também está inativo, a tarefa fica como está, e o caso vai para o log (D10).
  - Recomendação a registrar na aba Decisões do Suricato: passar a tarefa ao gestor organizacional de quem criou. Motivo: alguém da mesma estrutura passa a conduzir a demanda.
  - O comportamento atual não perde dado, e o caso é raro.
- **PO:** os limites de 200 caracteres no título e de 4.000 na descrição são técnicos (D2 e data-model). A descrição cabe a mensagem inteira do Chat. A PO pode pedir outro limite de título sem impacto no desenho.
- **Jurídico ou DPO (externo):** o prazo de 5 anos da guarda, como na DEC-007. Muda por configuração (`TASKS_RETENTION_YEARS`).
- **Aviso ao time, na descrição do PR:** os dois usuários de banco novos de Tarefas exigem recriar o banco local uma vez (`docker compose down -v`), o que apaga os dados locais de todos os serviços (D12).
- **Implantação, em cada ambiente:** registrar o catálogo `tasks` e rodar uma vez o comando que concede `tasks.tasks.create` e `tasks.tasks.read` a todos os perfis. Sem isso, só o `admin` cria tarefas. Os perfis criados depois recebem as permissões em Vínculos → Perfis.
- **Infraestrutura:** o agendamento diário da rotina de guarda e o processo da reconciliação no ambiente de nuvem chegam com a escolha do provedor (ADR-044). A primeira exclusão real só acontece em 2031.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
| --- | --- | --- |
| Processo novo em laço (`tasks-assignee-reconciliation`) | O FR-017 e o FR-018 exigem reagir à inativação e à transferência, e nenhum serviço avisa Tarefas (D10) | Avisar pelo `users-api` mexe na inativação e na transferência, que quatro PRs abertos já alteram, e ainda precisaria da reconciliação para as falhas, como na SPEC-022 |
| Rotina de guarda (`purge_expired`) | O FR-016 exige excluir depois de 5 anos (D14) | Um laço permanente gastaria um contêiner para uma execução diária |
| Dois papéis de banco a mais | O ADR-029 e o FR-012 exigem que o serviço só inclua e leia o histórico, e só a rotina de guarda pode apagar (D12) | Um *trigger* com variável de sessão pode ser desligado por qualquer código do serviço |
| Propriedade e setor do responsável guardados na tarefa | O vínculo do inativado não fica disponível em Usuários, e sem ele não há como achar o gestor (D10) | Pedir o vínculo antigo a Usuários exige operação nova de histórico de vínculos |
