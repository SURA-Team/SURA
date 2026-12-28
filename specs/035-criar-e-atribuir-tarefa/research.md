# Pesquisa: Criar e atribuir tarefa

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-04

As decisões D1 a D15 são técnicas, do Tech Lead (ADR-039, item 4). As de mão única estão no [ADR-047](../../docs/02-arquitetura/adrs/ADR-047-quem-atribui-e-quem-ve-tarefas.md) e no [ADR-046](../../docs/02-arquitetura/adrs/ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md), que registram a DEC-023 e a DEC-024 do Suricato, confirmadas em reunião em 2026-12-04.

## Situação atual do código

| Parte | O que existe | Lacuna |
| --- | --- | --- |
| Serviço de Tarefas | Previsto no [HLD geral do SURA](../../docs/02-arquitetura/hld/hld-geral-sura.md), seção 5.3. O banco `sura_tarefas` e `TAREFAS_DB_PASSWORD` já estão em `infra/compose/postgres/init/01-bancos-por-servico.sh:7` e `infra/compose/.env.example:18` | Não há serviço, contrato, contêiner nem rota no gateway |
| Colegas da propriedade | `listUserDirectory` e `lookupUserDirectory`, internas de Usuários, com `name`, `status`, `photoFileId`, `propertyId` e `jobTitleId`. Estão só na branch da SPEC-022 (#159), com o consumidor `chat` | Não aceitam `propertyId` como filtro, não trazem `sectorId` e não aceitam o consumidor `gerenciamento-de-tarefas`. Na `dev`, nenhuma rota lista colegas ativos com foto |
| Nome do cargo e foto | `lookupJobTitlesByIds` (Estrutura Organizacional) e `issueFileReadUrl` (Arquivos), ambas com o consumidor `chat` na branch da SPEC-022 | Não aceitam o consumidor `gerenciamento-de-tarefas` |
| Gestor organizacional | `RN-ORG-113` a `RN-ORG-115`. `getPropertySectorManagers` é rota de cliente e está `APROVADO_NAO_IMPLEMENTADO`. O `org-api` da `dev` guarda só o responsável da propriedade (`managerId`) | Nenhuma rota interna resolve o gestor. O responsável do setor chega com a SPEC-009 (#145) e a SPEC-013 (#150) |
| Aviso de inativação e transferência | Só à Auth API (revogação de sessões e cache de autorização). A SPEC-022 propõe `syncChatMember` mais uma reconciliação periódica | Nada avisa outros serviços |
| Identidade e permissões de quem chama | `auth_api_permission_resolver.py` do `org-api` confere o token em `GET /auth/me/permissions` e lê o `sub`. O catálogo de cada serviço é registrado em `PUT /permission-catalogs/{service}`, do Serviço de Usuários (`org_api/register_permission_catalog.py`) | Não há forma de conceder uma permissão a todos os perfis de uma vez: cada perfil recebe as dele em Vínculos → Perfis, e só o `admin` recebe todas sozinho (ADR-030) |
| Auditoria | `StructuredLogAuditTrail`, do `org-api`, sobre `sura_common.logging` | — |
| Histórico funcional | `user_official_link_history`, do `users-api`, gravado na mesma transação | Nenhum serviço aplica a permissão só de inclusão e leitura do ADR-029 |
| Idempotência | `Idempotency-Key` nas operações internas da Auth API, com `UniqueConstraint("user_id", "idempotency_key")` | — |
| Rotina | `files_api.jobs.*`: uma passagem por execução, com resumo em JSON. O `files-quarantine` roda em laço no Compose | — |

## D1. Serviço novo `tasks-api`

**Decisão** (Tech Lead, 2026-12-04): o módulo ganha o serviço `services/tasks-api`, com o pacote `tasks_api`, a porta interna 8050 (a 8040 é do `chat-api`, na SPEC-022) e o banco lógico `sura_tarefas`. O identificador nas rotas internas (`x-sura-consumidor` e `ServiceIdentifier`) é `gerenciamento-de-tarefas`, seguindo os nomes de módulo já usados. O serviço segue as camadas do padrão dos serviços Python e copia do `org-api` os clientes HTTP, o circuit breaker e a resolução da identidade.

**Motivo:** o serviço já está previsto no HLD (constituição, III), e o banco, no Compose. Tarefas tem dados próprios, com histórico e guarda, e não cabe em outro serviço.

**Alternativas descartadas:** guardar as tarefas no `chat-api`, porque mistura dois domínios e prende o módulo ao Chat; um nome em português (`tarefas-api`), porque os serviços existentes usam nomes em inglês.

## D2. Contrato `gerenciamento-de-tarefas.openapi.yaml`

**Decisão** (Tech Lead, 2026-12-04): contrato novo em `docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml`, versão 0.1.0, com três operações:

- `createTask` (`POST /tasks`);
- `getTask` (`GET /tasks/{taskId}`);
- `listAssigneeOptions` (`GET /tasks/assignee-options`).

Os nomes seguem o ADR-010 (`camelCase`, em inglês, como nos demais contratos). Não há rota de histórico: no MVP, nenhuma tela o mostra (FR-013), e a ausência de rota é o que impede alterar ou apagar um item pela API (cenário 2 da história 4).

**Motivo:** cada serviço publica o próprio contrato (README dos contratos). As três operações são o mínimo para as histórias 1, 2 e 3: criar, conferir quem vê e escolher o responsável.

**Alternativas descartadas:** o aplicativo consultar Usuários direto para a escolha do responsável, porque `listUserDirectory` é interna (ADR-031) e porque a regra "mesma propriedade" ficaria no cliente (constituição, VIII); uma rota de histórico só de leitura, porque nenhuma tela a usa no MVP.

## D3. Permissões próprias, concedidas a todos os perfis

**Decisão** (Tech Lead, 2026-12-04; registrada no ADR-047):

- **Catálogo:** o `tasks-api` declara e registra duas permissões, sem escopo, no catálogo `tasks` (ADR-007):
  - `tasks.tasks.create`: criar lembrete, atribuir tarefa e listar os colegas para a escolha (`createTask` e `listAssigneeOptions`);
  - `tasks.tasks.read`: consultar as próprias tarefas (`getTask`).

  O registro é o comando de implantação `python -m tasks_api.register_permission_catalog`, como no `org-api`.
- **Conferência:** o `tasks-api` confere o token e as permissões como o `org-api`, em `GET /auth/me/permissions`, com *fail closed* em 503, e lê o `sub`.
  - Sem a permissão, a resposta é HTTP 403 `FORBIDDEN`, com `details.requiredPermission` (ADR-019).
  - A permissão não amplia nada: a regra da mesma propriedade (D5) e a de quem vê (D4) continuam valendo para todos, inclusive para o `admin`.
- **Concessão a todos (DEC-023 q1):**
  - um comando do `users-api`, `python -m users_api.grant_permissions_to_all_roles`, acrescenta as duas permissões a todos os perfis existentes, sem retirar nada. É idempotente, gera um evento de auditoria por perfil alterado e roda uma vez em cada ambiente, na implantação desta spec, depois do registro do catálogo;
  - os perfis criados depois recebem as permissões na tela Vínculos → Perfis, por quem cria o perfil;
  - no ambiente local, a carga do `users-api` (`seed_local.py`) concede as duas permissões aos perfis locais;
  - o `admin` já as recebe pelo ADR-030.
- **Consultas a Usuários:** o lembrete não consulta Usuários, porque a sessão do inativado é revogada na inativação (ADR-005). A atribuição confere quem cria e o responsável em `lookupUserDirectory` (D5).

**Motivo:**

- O princípio IV da constituição exige que toda operação seja autorizada pela permissão do ADR-007.
- Com a permissão, restringir um perfil depois, como um perfil de terceirizado, é configuração, sem código nem ADR novo.
- A conferência não custa chamada a mais: a identidade já vem de `GET /auth/me/permissions`.

**Alternativas descartadas:**

- **Só autenticação, sem permissão:** contraria o princípio IV da constituição. Foi a primeira versão deste plano, trocada por decisão do Tech Lead em 2026-12-04.
- **Uma marca de "permissão padrão" no catálogo, que o Serviço de Usuários aplicaria a todo perfil, inclusive aos criados depois:** muda o modelo de autorização do ADR-007 e pede ADR próprio, para um caso que o comando único resolve.
- **Escopo `property` na permissão:** a regra da mesma propriedade é fixa pela DEC-023 q1, e não muda de perfil para perfil.

**Efeito na SPEC-030:** o cenário 4 da história 5 dela ("Quem não tem permissão de criar tarefa é recusado") passa a acontecer para o perfil sem `tasks.tasks.create`.

## D4. Quem vê e como o servidor recusa

**Decisão** (Tech Lead, 2026-12-04; registrada no ADR-047): primeiro vem a permissão: sem `tasks.tasks.read`, a resposta é 403 (D3). Com ela, `getTask` devolve a tarefa só para quem criou e para o responsável. Para qualquer outra pessoa, para a tarefa inexistente e para o lembrete excluído, a resposta é a mesma: HTTP 404 `TASK_NOT_FOUND`. Quando a tarefa existe e quem pede não a vê, o serviço registra o evento de segurança `TaskAccessDenied` (ADR-008). A leitura pelo gestor organizacional fica para a SPEC-038, pelo Painel da equipe, como diz o FR-008.

**Motivo:** o 404 não revela que o lembrete ou a tarefa de outra pessoa existe. O 403 do ADR-019 é para permissão ausente e exige `details.requiredPermission`: quem chega à regra de quem vê já tem a permissão. O cenário 3 da história 2 ("um terceiro que não é o gestor organizacional do responsável não a vê") continua atendido, porque nenhuma rota desta spec abre a tarefa ao gestor.

**Alternativas descartadas:** 403 `FORBIDDEN`, porque confirma a existência e não tem permissão a informar; resolver o gestor em `getTask` já nesta spec, porque o FR-008 manda o gestor pelo Painel da equipe, e a resolução depende da SPEC-009 e da SPEC-013.

**Código novo:** `TASK_NOT_FOUND` (404) entra no catálogo do [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e no README dos contratos, na classe Gerenciamento de Tarefas.

## D5. Colegas da propriedade e validação do responsável

**Decisão** (Tech Lead, 2026-12-04):

- **Propriedade de quem cria:** `lookupUserDirectory` com o `sub`. Só `status = active` conta. Sem `propertyId`, a lista de colegas vem vazia, e só o lembrete é possível.
- **Escolha do responsável (`listAssigneeOptions`):**
  - `listUserDirectory` com o parâmetro novo `propertyId`, a `search` (2 a 100 caracteres) e a paginação de Usuários;
  - quem pede fica fora da lista: o aplicativo mostra "Eu (lembrete)" no topo, porque conhece o próprio `id`;
  - o nome do cargo vem de `lookupJobTitlesByIds`, e a foto, de `issueFileReadUrl`, como o `chat-api` faz em `searchChatDirectory`;
  - sem Arquivos ou sem Estrutura Organizacional, o item vem sem `photoUrl` ou sem `jobTitleName`, e a lista continua (ADR-015, "Resiliência").
- **Validação em `createTask`:**
  - uma chamada a `lookupUserDirectory` com quem cria e o responsável;
  - o responsável precisa existir, estar `active` e ter o mesmo `propertyId` de quem cria (FR-007);
  - fora disso, HTTP 400 `VALIDATION_ERROR` com `details.field = assigneeId` e `details.reason = assignee_not_eligible`, a mesma razão para inexistente, inativo e de outra propriedade, para não revelar qual é o caso;
  - Usuários indisponível dá 503, e nada é criado.

**Motivo:** reaproveita as operações de diretório da SPEC-022, que já devolvem só os ativos, sem e-mail nem telefone, com busca sem diferença de acentos. Com o filtro por propriedade, a lista de uma propriedade com 300 colaboradores sai em uma página por consulta, dentro do SC-006.

**Alternativas descartadas:**

- Paginar todo o diretório e filtrar no `tasks-api`, porque varre todos os colaboradores a cada busca.
- Uma rota nova só para Tarefas em Usuários, porque duplica o diretório.
- Um código próprio (`TASK_ASSIGNEE_NOT_ELIGIBLE`), porque o cliente trata como erro de campo, como o ADR-019 prevê para vínculo incompatível.

**Dependência:** as operações vêm da SPEC-022, ainda sem merge (veja D13).

## D6. Lembrete derivado, sem coluna de tipo

**Decisão** (Tech Lead, 2026-12-04): o lembrete é a tarefa em que `createdById = assigneeId`, como define a spec. Não há coluna de tipo. A resposta traz `reminder` (booleano), calculado. Sem `assigneeId` no pedido, o responsável é quem cria (FR-004).

**Motivo:** a SPEC-036 transforma lembrete em tarefa e o contrário pela troca do responsável. Uma coluna de tipo teria de acompanhar cada troca.

**Consequência a acompanhar:** quando a tarefa volta a quem criou, na inativação ou na transferência (D10), ela passa a ser lembrete pela regra e só quem criou a vê. É o que a spec pede ("volta para quem criou"). Mostrá-la em Enviadas ou em Lembretes é decisão da SPEC-036.

## D7. Prazo, fuso e atraso

**Decisão** (Tech Lead, 2026-12-04):

- **Formato:** o prazo é gravado como data (`due_date`) e hora opcional (`due_time`), no horário local, sem fuso na coluna. No contrato, `dueDate` (`YYYY-MM-DD`) e `dueTime` (`HH:MM`); `dueTime` sem `dueDate` é recusado com 400.
- **Atraso (`overdue`):** calculado na leitura, no fuso `TASKS_TIME_ZONE`, com padrão `America/Sao_Paulo`.
  - sem hora, a tarefa fica atrasada a partir do dia seguinte ao prazo;
  - com hora, a partir do minuto seguinte;
  - a tarefa concluída nunca está atrasada.
- **Prazo no passado:** aceito (FR-015). A tarefa já nasce com `overdue = true` (cenário 8 da história 2).

**Motivo:** a spec trata o prazo como data com hora opcional, e a SPEC-037 (#179) pede o fuso da propriedade do responsável, que a Estrutura Organizacional ainda não guarda. Gravar o horário local e calcular na leitura deixa a SPEC-037 trocar a origem do fuso sem migrar dados.

**Alternativas descartadas:** gravar o prazo em UTC, porque um prazo "só data" não tem instante, e a troca de fuso deslocaria o dia; gravar o fuso em cada tarefa, porque a SPEC-037 liga o fuso à propriedade do responsável, que muda na transferência.

## D8. Toque duplo: `Idempotency-Key`

**Decisão** (Tech Lead, 2026-12-04):

- **Cabeçalho:** `createTask` exige `Idempotency-Key` (1 a 255 caracteres), como as operações internas da Auth API.
- **Gravação:** a chave fica na tarefa, com unicidade por `(created_by, idempotency_key)`.
- **Repetição:** um pedido repetido com a mesma chave devolve HTTP 200 com a tarefa já criada, sem histórico nem auditoria novos. O corpo do pedido repetido é ignorado.
- **Aplicativo:** gera uma chave (UUID v4) ao abrir o formulário e a mantém nas novas tentativas depois de erro ou de falta de conexão.

**Motivo:** o FR-014 pede uma tarefa só, mesmo com a resposta perdida. A trava do botão (estado "Salvando") não cobre a nova tentativa depois de um timeout.

**Alternativas descartadas:** detectar duplicata por título e tempo, porque recusaria duas tarefas legítimas iguais; recusar com 409 a chave repetida, porque o aplicativo precisaria de uma segunda chamada para saber o que foi criado.

## D9. Origem no Chat: só a referência

**Decisão** (Tech Lead, 2026-12-04):

- **O que se grava:** `source` (`type = chatMessage`, `conversationId` e `messageId`, identificadores opacos de até 64 caracteres). Nenhum texto da conversa é gravado além do que quem cria deixou no título e na descrição (cenário 4 da história 4).
- **O que se valida:** só o formato. O `tasks-api` não consulta o Chat.
- **Quem vê a referência:** os identificadores voltam a quem vê a tarefa.
- **Quem abre a mensagem:** o aplicativo pede a mensagem ao Chat, e é o Chat que decide se a mostra. Quem não participa recebe a recusa do Chat, e o aplicativo mostra o estado "Sem acesso", sem conteúdo. A mensagem apagada ou removida mostra o aviso da SPEC-031.

**Motivo:** o identificador não é conteúdo, e a autorização de leitura da conversa já é do Chat (ADR-042). Uma referência forjada não abre nada que a pessoa não poderia abrir. Validar a participação na criação exigiria uma rota interna que o Chat não tem.

**Alternativas descartadas:** o `tasks-api` perguntar ao Chat a participação de quem pede a cada leitura, porque acopla toda leitura de tarefa ao Chat; copiar o texto da mensagem para a origem, porque contraria o FR-010 (hoje na SPEC-030, DEC-034) e o cenário 4 da história 4.

**O que fica para a SPEC-030 e a SPEC-031:**

- a leitura de uma mensagem pelo identificador;
- a situação apagada ou removida;
- o link direto do aplicativo para a mensagem;
- quem publica na conversa o aviso "Fulano criou a tarefa X".

A recomendação para o plano da SPEC-030 é que o Chat publique o aviso. O pedido vem do aplicativo depois do `createTask`, com o `taskId`, e o Chat confere a tarefa numa operação interna do `tasks-api` (consumidor `chat`), acrescentada ao contrato desta spec quando aquele plano a definir.

**Escopo da história 3 no `tasks.md`** (Tech Lead, 2026-12-04): entram só a origem no `createTask`, a rota do formulário com o texto e a origem, o corte do título e o componente `TaskSourceLink`, que atendem os cenários 3.1, 3.3 e 3.8. Os cenários 3.2 e 3.4 a 3.7 ficam como dependência da SPEC-030 e da SPEC-031, sem tarefa nesta spec. Motivo: o dev entrega o que depende só desta spec, e nenhuma tarefa pede o que o Chat ainda não decidiu. Como desfazer: acrescentar as tarefas ao `tasks.md` quando os planos da SPEC-030 e da SPEC-031 existirem.

*Revisão de 2026-12-04 (DEC-034):* os cenários 3.2 e 3.5 a 3.7, o aviso na conversa do 3.4, o FR-010, o FR-011 e o SC-003 saíram desta spec e estão na história 5 da SPEC-030. O 3.4 fica aqui com o aviso flutuante e a volta para a conversa, com teste. Não sobra cenário sem tarefa.

## D10. Inativação e transferência: reconciliação no `tasks-api`

**Decisão** (Tech Lead, 2026-12-04, confirmada por ele no mesmo dia contra o aviso do `users-api`; regra de negócio na DEC-024 q2 e q3 e no ADR-046):

- **Processo:** `tasks-assignee-reconciliation`, em laço como o `files-quarantine`, a cada `TASKS_RECONCILIATION_INTERVAL_SECONDS` (padrão 900).
- **Leitura:** percorre os responsáveis distintos das tarefas abertas e, nas que não são lembrete, também quem criou, de 100 em 100, em `lookupUserDirectory`.
- **Responsável com `status = inactive`:**
  - **Lembrete dele:** é excluído. A linha fica, com `deleted_at` e `deletion_reason = assignee_inactivated`, e sai de toda leitura.
  - **Tarefa de outra pessoa:** passa ao gestor organizacional, resolvido pela operação interna nova `resolveOrganizationalManager`, de Estrutura Organizacional, com a propriedade e o setor guardados na tarefa.
    - Sem gestor ativo, ou com o gestor sendo o próprio inativado, volta a quem criou.
    - Se quem criou também estiver inativo, passa ao gestor organizacional de quem criou, resolvido com a propriedade e o setor de quem criou guardados na tarefa (DEC-035, decidida pelo Tech Lead em 2026-12-04, no ADR-046).
    - Sem gestor ativo de quem criou, ou com esse gestor sendo o próprio responsável inativado, a tarefa fica como está, e o processo registra `task_without_active_owner` no log.
- **Responsável ativo com `propertyId` diferente do guardado:**
  - **Tarefa de outra pessoa:** volta a quem criou.
  - **Lembrete:** continua com ele.
  - Em ambos os casos, a propriedade guardada é atualizada.
- **Responsável ativo na mesma propriedade:** o setor guardado é atualizado, sem histórico, porque não é dado mostrado ao colaborador.
- **Quem criou, ativo:** a propriedade e o setor dele guardados na tarefa são atualizados, sem histórico. Inativo, ficam os últimos conhecidos.
- **Registro de cada troca:**
  - transação própria, com `SELECT ... FOR UPDATE`;
  - item no histórico com `actor_type = system`, o motivo (`assignee_inactivated` ou `assignee_transferred`), o responsável anterior e o novo;
  - evento de auditoria.
- **Falha de Usuários ou de Estrutura Organizacional:** a passagem termina sem mudar nada e tenta de novo no próximo ciclo.

**Motivo:**

- Não há mensageria (HLD, seção 5.4), e nenhum serviço avisa Tarefas.
- A reconciliação não muda o `users-api`, que já está sendo alterado na inativação e na transferência por quatro PRs abertos (#150, #152, #154 e #159).
- O atraso de até 15 minutos não abre dado a quem não deveria vê-lo: o inativado perde as sessões na hora (ADR-005), e o transferido já via essas tarefas.
- A propriedade e o setor guardados, do responsável e de quem criou, existem porque o `lookupUserDirectory` não traz o vínculo de quem já foi inativado.

**Alternativas descartadas:**

- **Aviso do `users-api` mais reconciliação, como o `syncChatMember` da SPEC-022:** entrega na hora, mas acrescenta uma terceira chamada ao fim da inativação e da transferência e uma operação interna nova. Fica como evolução se o atraso de 15 minutos não bastar.
- **Chamada antes do commit, com 503 se Tarefas falhar, como o `check`/`apply` da SPEC-013:** uma falha de Tarefas impediria o RH de inativar alguém.
- **Fila gerenciada:** exige ADR novo (HLD, seção 5.4).

## D11. Gestor organizacional: operação interna nova em Estrutura Organizacional

**Decisão** (Tech Lead, 2026-12-04):

- **Operação:** `resolveOrganizationalManager` (`GET /organizational-managers/resolve?propertyId=&sectorId=`), interna, com o consumidor `gerenciamento-de-tarefas`.
- **Resposta:** `managerId` e `source` (`sector`, `property` ou `null`), pela ordem do `RN-ORG-114` e do `RN-ORG-115`.
- **Na `dev`:** o `org-api` resolve só pelo responsável da propriedade (`managerId`), porque o responsável principal do setor ainda não existe.
- **Depois:** a SPEC-013 deve receber merge antes desta e troca `properties.manager_id` pela tabela `property_managers`, de onde a operação lê o principal da propriedade. A fonte `sector` vem da `reference` da SPEC-009: entra nesta spec se a SPEC-009 já estiver na `dev` quando a T071 começar; senão, a SPEC-009 a acrescenta à mesma operação (revisão de 2026-12-04, depois do `/speckit-analyze`).

**Motivo:** a regra do gestor é de Estrutura Organizacional (`RN-ORG-113`), e o `tasks-api` não pode reproduzi-la (constituição, III). `getPropertySectorManagers` é rota de cliente e exige `structures.properties.read`, que o colaborador comum não tem.

**Alternativas descartadas:**

- Usar o `User.manager` do `getUser` de Usuários, porque ignora o responsável do setor e exige permissão de leitura de usuários.
- Esperar a SPEC-013, porque prende o FR-017 a uma spec sem planejamento concluído.

## D12. Histórico, auditoria e permissões de banco

**Decisão** (Tech Lead, 2026-12-04, com os três usuários de banco confirmados por ele no mesmo dia contra o *trigger*):

- **Tabela do histórico:** `task_history`, só com inclusão. O item é gravado na mesma transação da criação ou da troca (ADR-029). Leva a ação, quem fez (usuário ou sistema), a data e hora, as mudanças (campo, valor anterior e novo), o motivo e o identificador de correlação.
- **Auditoria:** a mesma alteração emite o evento da categoria `registration_changes` por `StructuredLogAuditTrail` (ADR-008). As ações são `TaskCreated`, `TaskAssigneeChangedBySystem`, `ReminderDeletedBySystem` e `TasksPurged`; a leitura recusada é `TaskAccessDenied`, na categoria `security`. Os eventos não levam título nem descrição.
- **Usuários de banco:** três papéis.
  - `sura_tarefas`, dono do banco, usado só pelas migrações (`tasks-api-init`);
  - `sura_tarefas_app`, do serviço e da reconciliação: `SELECT`, `INSERT` e `UPDATE` em `tasks`, e só `SELECT` e `INSERT` em `task_history`;
  - `sura_tarefas_expurgo`, da rotina de guarda: `SELECT` e `DELETE` nas duas tabelas.

  Os papéis são criados no init do Compose, com as senhas `TAREFAS_APP_DB_PASSWORD` e `TAREFAS_EXPURGO_DB_PASSWORD` no `.env`. Como o init só roda com o volume vazio, cada dev recria o banco local uma vez (`docker compose down -v`, que apaga os dados locais de todos os serviços), e a descrição do PR avisa o time. As permissões são dadas pela migração e conferidas por um teste de integração que tenta `UPDATE` e `DELETE` no histórico com o papel do serviço.

**Motivo:** o ADR-029 manda que o usuário da aplicação tenha só inclusão e leitura no histórico, e nenhum serviço ainda aplica a regra: o histórico do `users-api` é imutável só por convenção. O FR-012 ("NINGUÉM DEVE poder alterar nem apagar") pede a garantia no banco. A rotina de guarda precisa apagar, por isso tem papel próprio.

**Alternativas descartadas:** um *trigger* que recusa `UPDATE` e `DELETE`, com uma variável de sessão liberando a rotina de guarda, porque qualquer código poderia ligar a variável; manter o dono do banco como usuário da aplicação, porque o dono ignora as permissões.

## D13. Dependência da SPEC-022: branch empilhada

**Decisão** (Tech Lead, 2026-12-04):

- **Onde está a base:** as operações de diretório de Usuários, a `lookupJobTitlesByIds` e o consumidor do Chat em `issueFileReadUrl` estão na branch da SPEC-022 (#159), já com o planejamento concluído, o código e a revisão do QA em andamento.
- **Empilhada em 2026-12-04, por decisão do Tech Lead:** esta spec se empilhou na SPEC-022 por `git merge origin/feat/SPEC-022-conversas`, conforme o item 3 do ADR-039, sem esperar a revisão do QA dela.
  - O PR desta spec fica em rascunho até o merge da SPEC-022 e só recebe merge depois dele.
  - Quando a branch da SPEC-022 mudar, ela entra de novo aqui por `git merge`, nunca por rebase. Depois do merge dela, o dev dono traz a `dev`.
  - Se a revisão do QA mudar o contrato ou o plano da SPEC-022, esta spec se ajusta na própria branch.
- **Acréscimos nos contratos:** os acréscimos nos contratos de Usuários, Estrutura Organizacional e Arquivos (resumo em [contracts/README.md](contracts/README.md)) são feitos nesta branch logo depois da base entrar e antes de qualquer código, como primeira fase do `tasks.md`.

**Motivo:** os acréscimos são em operações que só existem na branch da SPEC-022. Escrevê-los agora, sobre a versão da `dev`, criaria cópias divergentes dessas operações.

**Alternativas descartadas:** duplicar as operações de diretório para Tarefas, porque cria duas rotas para o mesmo dado; esperar o merge da SPEC-022 sem empilhar, porque prende esta spec ao calendário da revisão dela sem necessidade.

## D14. Guarda de 5 anos: rotina de expurgo

**Decisão** (Tech Lead, 2026-12-04; regra na DEC-024 q1 e no ADR-046):

- **Rotina:** `python -m tasks_api.jobs.purge_expired`, uma passagem por execução, como as rotinas do `files-api`, com o papel `sura_tarefas_expurgo` (`TASKS_PURGE_DATABASE_URL`).
- **O que apaga:** as tarefas com `coalesce(completed_at, deleted_at)` anterior a `TASKS_RETENTION_YEARS` (padrão 5) anos. Primeiro o histórico delas, depois a tarefa, em lotes de 500, cada lote numa transação.
- **Registro:** um evento `TasksPurged` por lote, só com a quantidade.
- **O que nunca entra:** a tarefa aberta.
- **Base do lembrete excluído na inativação:** a data da exclusão.
- **Agendamento:** diário, pelo ambiente que executa o serviço, e chega com a escolha do provedor (ADR-044). No ambiente local, a rotina roda à mão.

**Motivo:** a primeira tarefa só completa 5 anos em 2031. Implementar e testar a rotina agora cumpre o FR-016, sem infraestrutura nova antes da escolha do provedor.

**Alternativas descartadas:** apagar a tarefa e manter o histórico, porque a DEC-024 q1 inclui o histórico na guarda; um laço permanente, como a reconciliação, porque uma execução diária basta.

**Pendência externa:** o prazo de 5 anos depende do jurídico ou do DPO, como na DEC-007. A troca do prazo é só de configuração.

## D15. Campo de prazo no aplicativo: texto com máscara

**Decisão** (Tech Lead, 2026-12-04): o prazo é digitado em `TextField`, com máscara `DD/MM/AAAA` para a data e `HH:MM` para a hora opcional. A validação no campo recusa data ou hora inexistente e hora sem data. O aplicativo converte para `dueDate` (`YYYY-MM-DD`) e `dueTime` (`HH:MM`) do contrato, e o servidor continua sendo quem decide (constituição, VIII).

**Motivo:** o aplicativo não tem seletor de data nem de hora, e o plano não prevê dependência nova. O campo com máscara usa o que já existe, e a API não muda se a UX/UI pedir outro formato depois.

**Alternativas descartadas:** a biblioteca `@react-native-community/datetimepicker`, porque acrescenta dependência ao aplicativo antes dos frames da UX/UI.

**Como desfazer:** trocar o componente do campo de prazo quando os frames chegarem, sem mudar o contrato nem o modelo do formulário.
