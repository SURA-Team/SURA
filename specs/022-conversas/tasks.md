---

description: "Lista de tarefas da SPEC-022 — Conversas: 1 pra 1, grupos e canais"
---

# Tarefas: Conversas — 1 pra 1, grupos e canais

**Entrada**: documentos de desenho em `specs/022-conversas/`

**Tarefa no Suricato**: SPEC-022. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md) e os contratos já alterados nesta branch:

- o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml);
- os contratos de [Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), [Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada entre parênteses (por exemplo, "cenário 2.3"). O que os cenários atribuem a outras specs (perfil restrito, reações, envio de mensagem e silenciar) é testado nelas.

**Organização**: as tarefas são agrupadas por história de usuário. As histórias 1 e 2 são P1. A história 2 vem primeiro porque os canais automáticos dão ao colaborador a primeira lista de conversas, e as demais histórias se apoiam na participação que ela sincroniza.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US4)

## Convenções de caminho

- **Chat**: código em `services/chat-api/src/chat_api/`; testes em `services/chat-api/tests/{unit,contract,integration}/`.
- **Usuários**: `services/users-api/src/users_api/` e `services/users-api/tests/`.
- **Estrutura Organizacional**: `services/org-api/src/org_api/` e `services/org-api/tests/`.
- **Aplicativo**: `apps/mobile/src/`.
- Rode tudo a partir da raiz do repositório.

## Dependências externas a esta lista

- **Frames do Chat no Figma** (UX/UI): ligados na tabela de estados da spec (CHAT 22.01 a 22.29). As tarefas de tela do aplicativo (marcadas "tela") seguem esses frames.
- **SPEC-004** (token de serviço): entrou na `dev` pelo [#137](https://github.com/SURA-Team/SURA/pull/137) antes desta spec, e a T086 voltou para cá, conforme a [DEC-032](https://suricatotask.lovable.app/decisoes) q1. Com a T086, o `chat-api` e o aviso do `users-api` ao Chat enviam o token de serviço quando `SERVICE_CLIENT_SECRET` está definido; sem ele, as chamadas internas seguem a regra de `local` e `test`, sem token.

---

## Fase 1: Preparação (infraestrutura compartilhada)

**Objetivo**: o `chat-api` existe, sobe no Compose com banco próprio e responde ao health check pelo gateway.

- [X] T001 Criar o serviço `chat-api` com o `pyproject.toml` (as dependências do `org-api`: FastAPI, SQLAlchemy 2, Alembic, psycopg 3, httpx, uvicorn e `sura-common`; extras `dev` com pytest e ruff), `alembic.ini`, `alembic/env.py`, `README.md` (como rodar e testar, sem regras de negócio) e a árvore de pacotes do plano em services/chat-api/
- [X] T002 Criar `ChatSettings`, com a URL do banco, as URLs-base de Auth API, Usuários, Estrutura Organizacional e Arquivos (já com `/api/v1`), os timeouts, `CHAT_RECONCILIATION_INTERVAL_SECONDS` (padrão 900) e `SURA_ENV`, em services/chat-api/src/chat_api/settings.py
- [X] T003 Criar o `main.py` com o FastAPI, o `/health`, o log JSON e a propagação do identificador de correlação do `sura-common`, e os tratadores de erro no envelope `{ success, error }`, em services/chat-api/src/chat_api/main.py e services/chat-api/src/chat_api/api/errors.py
- [X] T004 [P] Criar o Dockerfile do `chat-api`, no modelo do `org-api`, em infra/docker/chat-api.Dockerfile
- [X] T005 [P] Acrescentar o banco e o usuário `sura_chat`, com a senha `CHAT_DB_PASSWORD`, em infra/compose/postgres/init/01-bancos-por-servico.sh
- [X] T006 Acrescentar ao Compose os serviços `chat-api-init` (migrações), `chat-api` (porta interna 8040, sem porta publicada), `chat-api-catalogo` (registro do catálogo de permissões), `chat-member-reconciliation` (laço com `python -m chat_api.jobs.reconcile_members`, como o `files-quarantine`) e `mock-chat` (Prism sobre o contrato do Chat), e o proxy do mock do Chat na porta 8670 do Toxiproxy, em infra/compose/docker-compose.yml e infra/compose/mocks/toxiproxy.json
- [X] T007 Rotear `/api/v1/chat/` para o `chat-api`, exceto `/api/v1/chat/members/`, e bloquear `/api/v1/users/directory`, `/api/v1/properties/lookup` e `/api/v1/job-titles/lookup`, que hoje cairiam nos padrões do `users-api` e do `org-api` (ADR-031; pesquisa, R12), em infra/compose/gateway/nginx.conf
- [X] T008 [P] Documentar `CHAT_DB_PASSWORD`, as variáveis do `chat-api` e `USERS_CHAT_API_BASE_URL` em .env.example e infra/compose/.env.example; incluir o `chat-api`, a rotina de reconciliação e o mock do Chat nas tabelas de portas e de dependências do README.md da raiz

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: banco, domínio, autenticação, clientes dos outros serviços e operações internas novas prontos para todas as histórias.

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

### Banco e domínio

- [X] T009 Criar a migração inicial com as quatro tabelas, os `CHECK`, os índices únicos parciais e os índices de leitura de data-model.md: `chat_members` (`user_id`, `status`, `property_id`, `effective_at`, `updated_at`); `conversations` (`type`, `channel_kind`, `property_id`, `name`, `direct_key`, `created_by`, `created_at`, `last_activity_at`, `last_message_at`); `conversation_participants` (`role`, `can_publish`, `joined_at`, `left_at`, `left_reason`, `removed_by`); `conversation_history` (`action`, `actor_user_id`, `subject_user_id`, `reason`, `occurred_at`, `correlation_id`). A migração cria a linha do canal geral e dá ao usuário da aplicação só `INSERT` e `SELECT` em `conversation_history` (ADR-029). Em services/chat-api/alembic/versions/0001_conversas.py
- [X] T010 Criar os modelos SQLAlchemy e a sessão das quatro tabelas, conforme data-model.md (`chat_members`, `conversations`, `conversation_participants` e `conversation_history`), em services/chat-api/src/chat_api/infrastructure/database/
- [X] T011 [P] Criar os tipos e as regras puras da conversa em services/chat-api/src/chat_api/domain/conversation.py, conforme data-model.md (`conversations.type`, `conversations.channel_kind`, `conversations.name`, `conversations.direct_key`). Inclui:
  - a coerência entre tipo e campos e a normalização do nome (corte dos espaços das pontas);
  - a chave do par;
  - as regras de `viewer`:
    - `canPublish`: no geral, só com `chat.generalChannel.publish`; no da propriedade, todos (FR-007a); no manual, o dono ou `can_publish`; falso com `readOnly`;
    - `canManageParticipants` e `canLeave`;
  - `readOnly`: 1 pra 1 com o colega inativo ou canal de propriedade inativa.
- [X] T012 [P] Criar as regras puras de participação em services/chat-api/src/chat_api/domain/participation.py, conforme data-model.md (`conversation_participants.role`, `.can_publish`, `.joined_at`, `.left_at`, `.left_reason`, `.removed_by`) e a tabela de transições:
  - abrir e encerrar período;
  - sucessão na saída do dono, com sucessor obrigatório quando restam outros participantes;
  - sucessão na inativação do dono, pelo `joined_at` mais antigo do período vigente.
- [X] T013 [P] Criar a decisão dos canais automáticos a partir do estado do colaborador em services/chat-api/src/chat_api/domain/member.py, conforme data-model.md (`chat_members.status`, `.property_id`, `.effective_at`):
  - o aviso mais antigo é ignorado;
  - `active` com ou sem propriedade;
  - troca de propriedade;
  - `inactive`;
  - reativação só com os canais automáticos.
- [X] T014 [P] Criar as ações e os motivos do histórico, conforme data-model.md (`conversation_history.action` e `.reason`), e as três permissões, conforme data-model.md (Permissões registradas), em services/chat-api/src/chat_api/domain/history.py e services/chat-api/src/chat_api/domain/permissions.py
- [X] T015 [P] Testes unitários de T011 a T014 em services/chat-api/tests/unit/:
  - `test_conversation.py`: viewer e readOnly;
  - `test_participation.py`: sucessão;
  - `test_member.py`: ordem pelo `effectiveAt`, troca de propriedade, inativação e reativação;
  - `test_history.py`.
- [X] T016 Criar os repositórios Postgres de membros, conversas, participações e histórico. A gravação da mudança e do item do histórico acontece na mesma transação (ADR-029), e o histórico nunca é atualizado nem excluído. Em services/chat-api/src/chat_api/infrastructure/postgres_member_repository.py, postgres_conversation_repository.py e postgres_history_repository.py, com as portas em services/chat-api/src/chat_api/application/ports/
- [X] T017 [P] Testes de integração do banco em services/chat-api/tests/integration/test_database_constraints.py:
  - um canal geral só;
  - um canal por propriedade;
  - uma conversa por par;
  - um período vigente por pessoa e conversa;
  - um dono vigente por conversa;
  - `UPDATE` e `DELETE` em `conversation_history` recusados para o usuário da aplicação.

### Autenticação, permissões e erros

- [X] T018 Copiar do `org-api` a validação do access token pela Auth API, em `getCurrentUserPermissions` (ADR-005), a resolução de permissões por `getCurrentUserPermissions` com timeout, retentativa, circuit breaker e *fail closed* em 503 (ADR-007) e o tratamento de `AUTH_PASSWORD_CHANGE_REQUIRED` (ADR-026), em services/chat-api/src/chat_api/infrastructure/clients/auth_api_permission_resolver.py, services/chat-api/src/chat_api/infrastructure/clients/circuit_breaker.py e services/chat-api/src/chat_api/api/dependencies.py
- [X] T019 Criar os erros de aplicação e o mapeamento para o contrato. A ordem das conferências é: autenticação, conversa visível (404), permissão (403), regra da conversa (409). Os códigos são `CONVERSATION_NOT_FOUND`, `CONVERSATION_ACTION_NOT_ALLOWED`, `CONVERSATION_USER_UNAVAILABLE` (com `details.unavailableUserIds`), `CONVERSATION_OWNER_SUCCESSOR_REQUIRED`, `FORBIDDEN` com `requiredPermission` e `SERVICE_UNAVAILABLE`. Em services/chat-api/src/chat_api/application/errors.py e services/chat-api/src/chat_api/api/errors.py
- [X] T020 Criar `require_internal_consumer`, no desenho do `files-api`, com `syncChatMember` aceito só do `usuarios` e a dispensa do token em `local` e `test`, em services/chat-api/src/chat_api/api/internal_auth.py
- [X] T021 [P] Testes de contrato das respostas transversais em services/chat-api/tests/contract/test_auth_responses_contract.py:
  - 401 sem token;
  - 403 `AUTH_PASSWORD_CHANGE_REQUIRED`;
  - 503 com a Auth API fora;
  - 400 com campo desconhecido e com parâmetro desconhecido, sem ecoar o valor (ADR-011).
- [X] T022 Criar o registro do catálogo `chat` (três permissões, sem escopo, conforme data-model.md, Permissões registradas) em `registerPermissionCatalog` do Serviço de Usuários, em services/chat-api/src/chat_api/jobs/register_permission_catalog.py, com teste em services/chat-api/tests/unit/test_register_permission_catalog.py

### Operações internas novas em Usuários e Estrutura Organizacional

- [X] T023 [P] Implementar `listUserDirectory` e `lookupUserDirectory` conforme o contrato de Usuários. A busca é só pelo nome, sem acento e sem diferença de maiúsculas; só `active` em `listUserDirectory`; nunca e-mail, telefone ou CPF. As duas operações têm o consumidor `chat` em `INTERNAL_OPERATION_CONSUMERS`. Em services/users-api/src/users_api/application/chat_directory_queries.py, services/users-api/src/users_api/infrastructure/postgres_chat_directory.py, services/users-api/src/users_api/api/routes.py e services/users-api/src/users_api/api/internal_auth.py
- [X] T024 [P] Testes de contrato de T023 em services/users-api/tests/contract/test_chat_directory_contract.py:
  - campos de `UserDirectoryEntry`, sem chaves de contato;
  - ordem pelo nome;
  - limite de 100 identificadores;
  - identificador inexistente fora da lista;
  - repetido uma vez só;
  - consumidor diferente de `chat` recusado com token exigido.
- [X] T025 [P] Criar `require_internal_consumer` no `org-api`, no desenho do `files-api` (ADR-031), e implementar `lookupPropertiesByIds` e `lookupJobTitlesByIds`, com o consumidor `chat`, em services/org-api/src/org_api/api/internal_auth.py, services/org-api/src/org_api/application/structure_lookup_queries.py, services/org-api/src/org_api/api/routes/properties.py e services/org-api/src/org_api/api/routes/job_titles.py. As rotas `/properties/lookup` e `/job-titles/lookup` ficam declaradas antes das rotas com `{id}`.
- [X] T026 [P] Testes de contrato de T025 em services/org-api/tests/contract/test_structure_lookup_contract.py:
  - campos de `PropertyLookupItem` e `JobTitleLookupItem`;
  - qualquer situação;
  - ordem e repetição;
  - limite de 100;
  - consumidor recusado.

### Clientes e perfil exibido

- [X] T027 Criar os clientes HTTP de `listUserDirectory` e `lookupUserDirectory`, `lookupPropertiesByIds` e `lookupJobTitlesByIds` e `issueFileReadUrl`, com timeout, retentativa só de leitura, circuit breaker e correlação (HLD, seção 5.4), em services/chat-api/src/chat_api/infrastructure/clients/users_api_directory.py, org_api_structure_lookup.py e files_api_read_url.py
- [X] T028 Criar o `ProfileResolver`, que monta o `ChatProfile` em lote (até 100 identificadores por chamada), conforme data-model.md (Perfil exibido). Cache em memória: 60 s para perfis e nomes, 10 min para a URL da foto. Sem Estrutura ou Arquivos, o perfil volta sem cargo, propriedade ou foto; sem Usuários, erro de indisponibilidade. Qualquer situação diferente de `active` vira `inactive`. Em services/chat-api/src/chat_api/application/profile_resolver.py
- [X] T029 [P] Testes de T027 e T028:
  - unitários do cache e da degradação em services/chat-api/tests/unit/test_profile_resolver.py;
  - de integração dos clientes contra os mocks Prism, com latência e queda pelo Toxiproxy, em services/chat-api/tests/integration/test_clients_against_mocks.py.

### Aplicativo

- [X] T030 [P] Criar o cliente HTTP das 12 operações públicas do contrato do Chat e o mock de cliente, com o canal geral, o canal de uma propriedade, uma conversa 1 pra 1, um grupo e um canal manual, em apps/mobile/src/services/chat/ e apps/mobile/src/services/mocks/, no padrão de apps/mobile/src/services/users/
- [X] T031 [P] Testes do cliente e do mock (envelopes, cursor, erros `CONVERSATION_*`) em apps/mobile/src/services/__tests__/chat.test.js

**Ponto de verificação**: base pronta; as histórias de usuário já podem começar

---

## Fase 3: História de usuário 2 - Canal geral e canal da propriedade automáticos (Prioridade: P1) 🎯 MVP

**Objetivo**: todo colaborador ativo participa do canal geral e do canal da sua propriedade, e a participação acompanha transferência, inativação e reativação sem ação manual.

**Teste independente**: sincronizar um colaborador lotado numa propriedade e conferir que ele vê o canal geral e o canal da propriedade; transferi-lo e conferir a troca de canal.

### Testes da história de usuário 2 ⚠️

> **Escreva estes testes PRIMEIRO e confirme que eles FALHAM antes da implementação**

- [X] T032 [P] [US2] Testes de contrato de `syncChatMember` em services/chat-api/tests/contract/test_member_sync_contract.py:
  - 204 em `active` com propriedade, sem propriedade e em `inactive`;
  - 400 com `inactive` e `propertyId` preenchido;
  - 400 com campo desconhecido;
  - repetição idempotente;
  - aviso com `effectiveAt` mais antigo ignorado;
  - consumidor diferente de `usuarios` recusado fora de `local` e `test`.
- [X] T033 [P] [US2] Testes de integração da sincronização em services/chat-api/tests/integration/test_member_sync.py:
  - (cenário 2.1) ativo lotado participa do geral e do canal da propriedade;
  - (cenário 2.2) o primeiro lotado de uma propriedade cria o canal dela, e avisos simultâneos para a mesma propriedade criam um canal só;
  - (cenário 2.3) a troca de `propertyId` encerra o período antigo com `transferred` e abre o novo, com `participantDeparted` e `participantJoined` (`transfer`) no histórico;
  - (cenário 2.4) a inativação encerra todos os períodos de grupos e canais com `inactivated` e mantém a conversa 1 pra 1;
  - (cenário 2.5) a reativação volta só ao geral e ao canal da propriedade;
  - (caso de borda) sem lotação, só o canal geral;
  - (FR-006) depois de qualquer sincronização, não existe conversa `channel` além do canal geral, dos canais das propriedades e dos canais manuais criados no teste, ou seja, nenhum canal por setor.
- [X] T034 [P] [US2] Testes de contrato de `listConversations` e `getConversation` para os canais automáticos em services/chat-api/tests/contract/test_conversation_list_contract.py:
  - (cenário 2.1) geral e canal da propriedade na lista;
  - (cenário 2.6) `viewer.canPublish` falso no geral sem `chat.generalChannel.publish`;
  - (cenário 2.7) `viewer.canPublish` verdadeiro com a permissão;
  - (cenário 2.8) `viewer.canPublish` verdadeiro no canal da propriedade para todo lotado, sem permissão;
  - `canLeave` falso nos dois;
  - (caso de borda) canal de propriedade inativa com `readOnly` verdadeiro e `property.status: inactive`;
  - ordem por `lastActivityAt`, cursor e `nextCursor` nulo na última página;
  - colaborador que não está ativo recebe lista vazia.
- [X] T035 [P] [US2] Teste de integração da correção no acesso (SC-002) em services/chat-api/tests/integration/test_access_self_heal.py. Com `chat_members` desatualizado e o mock de `lookupUserDirectory` devolvendo a propriedade nova, `listConversations` já mostra o canal novo. Com Usuários fora, a resposta é 503.
- [X] T036 [P] [US2] Testes da reconciliação em services/chat-api/tests/integration/test_member_reconciliation.py:
  - percorre todas as páginas de `listUserDirectory`;
  - corrige a propriedade e a situação;
  - inativa quem saiu da lista depois de conferir em `lookupUserDirectory`;
  - faz a carga inicial com o banco vazio;
  - não muda nada numa segunda passagem.
- [X] T037 [P] [US2] Testes do aviso no `users-api` em services/users-api/tests/unit/test_chat_member_sync.py:
  - o aviso é feito depois do commit de `completeMyRegistration`, `transferUser` (só com troca de propriedade) e `inactivateUser` (depois de confirmada a revogação), com o estado atual e o `effectiveAt`;
  - com o Chat fora, a operação conclui e o log traz `chat_member_sync_failed`, com a correlação e sem dado pessoal;
  - até 3 tentativas.
- [X] T038 [P] [US2] (cenário 2.6) Teste do aplicativo: a conversa do canal geral sem `viewer.canPublish` não mostra o campo de escrever e mostra as mensagens; (cenário 2.8) no canal da propriedade, o campo de escrever aparece, em apps/mobile/src/features/chat/__tests__/conversation-screen.test.js

### Implementação da história de usuário 2

- [X] T039 [US2] Implementar o `MemberSyncService`, que aplica o estado conforme a decisão de T013. Ele cria o canal da propriedade na primeira vez, por inserção com conflito no índice único, e encerra e abre os períodos. Na inativação, faz a sucessão do dono de T012. Grava o histórico com os motivos de data-model.md (`conversation_history.reason`). Tudo numa transação por colaborador. Em services/chat-api/src/chat_api/application/member_sync_service.py
- [X] T040 [US2] Implementar a rota `syncChatMember` (`PUT /api/v1/chat/members/{userId}`), com `require_internal_consumer`, em services/chat-api/src/chat_api/api/routes/internal.py
- [X] T041 [US2] Implementar `ConversationQueries` com a lista paginada por cursor e o detalhe. O cursor é opaco e codifica `(last_activity_at, id)`, conforme data-model.md (`conversations.last_activity_at`). Só entram os períodos vigentes. O canal da propriedade recebe o nome e a situação de `lookupPropertiesByIds`, e o `viewer` vem de T011. Antes da lista roda a correção no acesso, com `lookupUserDirectory` do próprio colaborador e `MemberSyncService`. Em services/chat-api/src/chat_api/application/conversation_queries.py
- [X] T042 [US2] Implementar as rotas `listConversations` e `getConversation`, com 404 para quem não participa hoje, em services/chat-api/src/chat_api/api/routes/conversations.py e services/chat-api/src/chat_api/api/schemas/
- [X] T043 [US2] Implementar a rotina de reconciliação, com `listUserDirectory` página a página, `lookupUserDirectory` para quem sumiu da lista, `MemberSyncService` e o log do resumo da passagem, em services/chat-api/src/chat_api/application/member_reconciliation.py e services/chat-api/src/chat_api/jobs/reconcile_members.py
- [X] T044 [US2] Implementar no `users-api` o cliente `syncChatMember` (timeout de 2 s, até 3 tentativas, circuit breaker) e a porta. As chamadas acontecem depois do commit em `SelfRegistrationService`, `UserTransferService` (só com troca de propriedade) e `UserInactivationService` (depois de confirmar a revogação). Em services/users-api/src/users_api/infrastructure/clients/chat_api_member_sync.py, services/users-api/src/users_api/application/ports/chat_member_sync.py, services/users-api/src/users_api/application/self_registration_service.py, user_transfer_service.py e user_inactivation_service.py, com `CHAT_API_BASE_URL` em services/users-api/src/users_api/settings.py (no Compose, vinda de `USERS_CHAT_API_BASE_URL` do `.env`)
- [X] T045 [US2] (tela) Criar a lista de conversas e a tela da conversa, com os estados de carregamento, preenchido, erro e sem conexão da tabela de estados da spec. O campo de escrever segue `viewer.canPublish`, e a conversa só leitura mostra o aviso. Em apps/mobile/src/app/chat/ e apps/mobile/src/features/chat/
- [X] T046 [P] [US2] Testes do aplicativo da lista em apps/mobile/src/features/chat/__tests__/conversation-list.test.js:
- [X] T093 [US2] Conferir as telas da história de usuário 2 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa
  - (cenário 2.1) geral e canal da propriedade identificáveis por tipo;
  - estados de carregamento, erro e sem conexão.

**Ponto de verificação**: a história 2 funciona sozinha: com o Compose, o colaborador sincronizado vê os dois canais e troca de canal ao ser transferido.

---

## Fase 4: História de usuário 1 - Conversa 1 pra 1 com um colega (Prioridade: P1)

**Objetivo**: o colaborador encontra um colega pelo nome e abre uma conversa privada, única por par, vendo só nome, foto, cargo e propriedade.

**Teste independente**: com dois colaboradores ativos, um abre a conversa com o outro, e ela aparece na lista de quem a abriu. Para o colega, ela aparece depois da primeira mensagem, que é da SPEC-024 (pesquisa, R15.1).

### Testes da história de usuário 1 ⚠️

- [X] T047 [P] [US1] Testes de contrato de `searchChatDirectory` em services/chat-api/tests/contract/test_directory_contract.py:
  - (cenário 1.1) nome, foto, cargo e propriedade;
  - nenhuma chave `email`, `phone`, `cpf` ou `address` em nenhum nível da resposta (SC-003);
  - o próprio colaborador fora;
  - sem resultado, lista vazia;
  - `search` com 1 caractere recusado;
  - Estrutura fora, itens sem cargo e propriedade;
  - Usuários fora, 503.
- [X] T048 [P] [US1] Testes de contrato de `openDirectConversation` em services/chat-api/tests/contract/test_direct_conversation_contract.py:
  - (cenário 1.2) 201 na primeira vez;
  - (cenário 1.3) 200 com o mesmo `id` na segunda, também quando o colega abre com o primeiro;
  - (cenário 1.4) colega inativo sem conversa existente, 409 `CONVERSATION_USER_UNAVAILABLE`; com conversa existente, 200 com `readOnly` verdadeiro;
  - (caso de borda) consigo mesmo, 400;
  - colaborador autenticado não ativo, 409 `CONVERSATION_ACTION_NOT_ALLOWED`.
- [X] T049 [P] [US1] Teste de integração da concorrência: dois pedidos simultâneos do mesmo par criam uma conversa só (FR-002), conforme data-model.md (`conversations.direct_key`), em services/chat-api/tests/integration/test_direct_conversation_concurrency.py
- [X] T050 [P] [US1] Testes de contrato da lista para a conversa 1 pra 1 em services/chat-api/tests/contract/test_conversation_list_contract.py:
  - `counterpart` com o `ChatProfile`;
  - a conversa aparece para quem abriu e não aparece para o colega enquanto `last_message_at` é nula, conforme data-model.md (`conversations.last_message_at`);
  - (cenário 1.4) com o colega inativado, `counterpart.status: inactive` e `readOnly` verdadeiro.
- [X] T051 [P] [US1] (cenário 1.1) Testes do aplicativo em apps/mobile/src/features/chat/__tests__/new-conversation.test.js:
  - a busca mostra nome, foto, cargo e propriedade;
  - "nenhum colega encontrado";
  - o colega inativo aparece com "(inativo)" na lista.

### Implementação da história de usuário 1

- [X] T052 [US1] Implementar a busca de colegas sobre `listUserDirectory`, com o `ProfileResolver` e sem o próprio colaborador, e a rota `searchChatDirectory`, em services/chat-api/src/chat_api/application/directory_queries.py e services/chat-api/src/chat_api/api/routes/directory.py
- [X] T053 [US1] Implementar o `DirectConversationService`. Ele confere o colaborador autenticado e o colega em `lookupUserDirectory`. A conversa é criada por inserção com conflito em `direct_key`, conforme data-model.md (`conversations.direct_key`, `conversations.created_by`), com os dois períodos de participação. A conversa existente é devolvida. Em services/chat-api/src/chat_api/application/direct_conversation_service.py
- [X] T054 [US1] Implementar a rota `openDirectConversation` (`POST /api/v1/chat/direct-conversations`), com 200 ou 201, em services/chat-api/src/chat_api/api/routes/conversations.py
- [X] T055 [US1] Ajustar `ConversationQueries` para a conversa 1 pra 1: `counterpart`, `readOnly` com o colega inativo e visibilidade para quem não criou só com `last_message_at`, em services/chat-api/src/chat_api/application/conversation_queries.py
- [X] T056 [US1] (tela) Criar a tela "Nova conversa", com a busca de colegas e os estados preenchido, vazio, erro e sem conexão (criação bloqueada sem conexão), em apps/mobile/src/app/chat/ e apps/mobile/src/features/chat/
- [X] T057 [P] [US1] (cenário 1.4) Teste do aplicativo: na conversa 1 pra 1 com `counterpart.status: inactive` e `readOnly`, o nome aparece com "(inativo)" e o campo de escrever não aparece, em apps/mobile/src/features/chat/__tests__/conversation-screen.test.js
- [X] T094 [US1] Conferir as telas da história de usuário 1 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: as histórias 1 e 2 funcionam de forma independente.

---

## Fase 5: História de usuário 3 - Grupos (Prioridade: P2)

**Objetivo**: qualquer colaborador cria grupo e fica como dono; só o dono adiciona e remove; qualquer participante sai; o grupo nunca fica sem dono.

**Teste independente**: criar um grupo com três colegas, remover um e conferir que só os participantes atuais aparecem e recebem a conversa.

### Testes da história de usuário 3 ⚠️

- [X] T058 [P] [US3] Testes de contrato de `createGroup` em services/chat-api/tests/contract/test_group_contract.py:
  - (cenário 3.1) 201, o grupo na lista dos participantes e quem criou como `owner`;
  - nome vazio, só espaços ou com mais de 80 caracteres e `participantIds` vazio, repetido ou com mais de 100, 400, conforme data-model.md (`conversations.name`);
  - colega inativo, 409 com `details.unavailableUserIds` e nada criado;
  - (caso de borda) nome repetido aceito.
- [X] T059 [P] [US3] Testes de contrato de `addConversationParticipants` e `removeConversationParticipant` no grupo em services/chat-api/tests/contract/test_participants_contract.py:
  - (cenário 3.2) o dono adiciona, e quem já participa é ignorado;
  - (cenário 3.3) o dono remove; o removido recebe 404 ao consultar o grupo e some da lista; remover quem não participa responde 204;
  - (cenário 3.4) não dono, 409 `CONVERSATION_ACTION_NOT_ALLOWED`;
  - `canPublish` no grupo, 400;
  - remover o dono ou a si mesmo, 409.
- [X] T060 [P] [US3] Testes de contrato de `leaveConversation` no grupo em services/chat-api/tests/contract/test_leave_contract.py:
  - (cenário 3.5) o participante sai, e os demais veem `participantLeft` no histórico;
  - (cenário 3.6) o dono sem `newOwnerId`, ou com `newOwnerId` de quem não participa, recebe 409 `CONVERSATION_OWNER_SUCCESSOR_REQUIRED`; com sucessor válido, 204, e o sucessor vira `owner` com `ownerChanged` (`ownerLeft`);
  - (caso de borda) o último participante sai sem sucessor, e o grupo some da lista de todos.
- [X] T061 [P] [US3] (cenário 3.7) Teste de integração: inativar o dono por `syncChatMember` faz dono o participante com o `joined_at` mais antigo, com `ownerChanged` (`ownerInactivated`) na mesma transação, em services/chat-api/tests/integration/test_owner_succession.py
- [X] T062 [P] [US3] Testes de contrato de `listConversationParticipants` e `listConversationHistory` em services/chat-api/tests/contract/test_participants_contract.py:
  - o dono primeiro e os demais por entrada;
  - paginação;
  - o histórico só com itens dentro dos períodos de quem consulta: quem entrou depois não vê a criação (DEC-017 q3);
  - cursor.
- [X] T063 [P] [US3] Testes do aplicativo em apps/mobile/src/features/chat/__tests__/group.test.js:
  - (cenário 3.4) sem as ações de adicionar e remover para quem não é dono;
  - confirmação antes de remover e antes de sair;
  - (cenário 3.6) a escolha do novo dono antes de sair;
  - sem conexão, a criação do grupo fica bloqueada, com o aviso de sem conexão.

### Implementação da história de usuário 3

- [X] T064 [US3] Implementar no `GroupAndChannelService` a criação do grupo, a adição, a remoção e a saída. Cada uma valida os colegas em `lookupUserDirectory`, aplica as regras de T011 e T012 e grava o histórico (`conversationCreated`, `participantAdded`, `participantRemoved`, `participantLeft` e `ownerChanged`), conforme data-model.md (`conversation_history.action`, `.actor_user_id`, `.subject_user_id`). Cada uma também emite o evento de "Alterações de cadastro" (ADR-008) no log estruturado. Em services/chat-api/src/chat_api/application/group_and_channel_service.py
- [X] T065 [US3] Implementar as rotas `createGroup`, `listConversationParticipants`, `addConversationParticipants`, `removeConversationParticipant`, `leaveConversation` e `listConversationHistory` em services/chat-api/src/chat_api/api/routes/conversations.py e services/chat-api/src/chat_api/api/routes/participants.py
- [X] T066 [US3] Implementar as consultas de participantes e do histórico, com o recorte pelos períodos de quem consulta, conforme data-model.md (`conversation_participants.joined_at`, `.left_at`; `conversation_history.occurred_at`), em services/chat-api/src/chat_api/application/conversation_queries.py
- [X] T067 [US3] (tela) Criar as telas "Criar grupo ou canal" (nome, participantes, erros, sucesso abrindo o grupo, e criação bloqueada sem conexão) e "Detalhe do grupo ou canal" (participantes, dono, adição de participantes, confirmações e escolha do novo dono), e o aviso de quem saiu do grupo na conversa (cenário 3.5), em apps/mobile/src/app/chat/ e apps/mobile/src/features/chat/
- [X] T095 [US3] Conferir as telas da história de usuário 3 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: as histórias 1, 2 e 3 funcionam de forma independente.

---

## Fase 6: História de usuário 4 - Canais manuais com participantes selecionados (Prioridade: P3)

**Objetivo**: quem tem `chat.channels.create` cria canal com participantes escolhidos e define quem publica; a saída é livre nos canais manuais e não existe nos automáticos.

**Teste independente**: com um perfil com a permissão, criar um canal e conferir quem o vê e quem publica; com um perfil sem ela, conferir que a criação não está disponível.

### Testes da história de usuário 4 ⚠️

- [X] T068 [P] [US4] Testes de contrato de `createChannel` em services/chat-api/tests/contract/test_channel_contract.py:
  - (cenário 4.1) 201 com a permissão, o canal na lista dos participantes escolhidos e `channelKind: manual`;
  - (cenário 4.2) sem a permissão, 403 `FORBIDDEN` com `requiredPermission: chat.channels.create`;
  - `publisherIds` fora de `participantIds`, 400.
- [X] T069 [P] [US4] Testes de contrato da publicação no canal manual em services/chat-api/tests/contract/test_channel_contract.py:
  - (cenário 4.3) `viewer.canPublish` verdadeiro para o dono e para quem está em `publisherIds`, falso para os demais, conforme data-model.md (`conversation_participants.can_publish`);
  - `updateConversationParticipant` libera e retira, com `publisherGranted` e `publisherRevoked` no histórico;
  - não dono sem `chat.channels.manage`, 403 com `requiredPermission: chat.channels.manage`;
  - com `chat.channels.manage`, 204;
  - no dono ou fora do canal manual, 409.
- [X] T070 [P] [US4] Testes de contrato da saída nos canais em services/chat-api/tests/contract/test_leave_contract.py:
  - (cenário 4.4) o participante sai do canal manual;
  - (cenário 4.5) sair do canal geral ou do canal da propriedade, 409 `CONVERSATION_ACTION_NOT_ALLOWED`, com `viewer.canLeave` falso;
  - (cenário 4.6) o dono do canal manual sem `newOwnerId` recebe 409 `CONVERSATION_OWNER_SUCCESSOR_REQUIRED`; com sucessor válido, o sucessor vira dono e passa a publicar; na inativação do dono, vira dono o participante mais antigo (FR-010b).
- [X] T071 [P] [US4] Testes do aplicativo em apps/mobile/src/features/chat/__tests__/channel.test.js:
  - (cenário 4.2) a opção de criar canal só aparece com `chat.channels.create` em `getCurrentUserPermissions`;
  - (cenário 4.3) o campo de escrever segue `viewer.canPublish`;
  - (cenário 4.5) sem "Sair" nos canais automáticos.

### Implementação da história de usuário 4

- [X] T072 [US4] Acrescentar ao `GroupAndChannelService` a criação do canal manual (com `publisherIds`), a gestão por dono ou `chat.channels.manage` e a liberação e retirada da publicação, com o histórico. Incluir a recusa de saída nos canais automáticos. Em services/chat-api/src/chat_api/application/group_and_channel_service.py
- [X] T073 [US4] Implementar as rotas `createChannel` e `updateConversationParticipant` e a checagem de `chat.channels.manage` em `addConversationParticipants` e `removeConversationParticipant`, em services/chat-api/src/chat_api/api/routes/conversations.py e services/chat-api/src/chat_api/api/routes/participants.py
- [X] T074 [US4] (tela) Acrescentar às telas da história 3 a criação de canal (escondida sem a permissão), a escolha de quem publica, a liberação e sua confirmação no detalhe do canal, o canal manual sem liberação para publicar e a saída do canal manual com a escolha do novo dono (cenários 4.3, 4.4 e 4.6), em apps/mobile/src/features/chat/
- [X] T096 [US4] Conferir as telas da história de usuário 4 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: todas as histórias funcionam de forma independente.

---

## Fase 7: Acabamento e assuntos transversais

**Objetivo**: conformidade com o contrato, segurança, documentação técnica e validação de ponta a ponta.

- [X] T075 [P] Teste de contrato que percorre todas as respostas de sucesso do `chat-api` nos testes e falha se aparecer a chave `email`, `phone`, `cpf`, `address` ou `birthDate` (FR-003, SC-003), em services/chat-api/tests/contract/test_no_contact_data_contract.py
- [X] T076 [P] Teste que confere cada rota do `chat-api` contra o contrato do Chat (operação, método, caminho, códigos de resposta e `x-sura-consumidor` de `syncChatMember`), com os valores escritos no teste, como no `users-api`, em services/chat-api/tests/contract/test_contract_coverage.py
- [X] T077 [P] Teste com `caplog` de que os logs do `chat-api` e o `chat_member_sync_failed` do `users-api` não trazem token, nome, e-mail ou telefone (princípio IV), em services/chat-api/tests/unit/test_logging.py e services/users-api/tests/unit/test_chat_member_sync.py
- [X] T078 Medir com o Compose o p95 de `listConversations` (abaixo de 500 ms) e de `syncChatMember` (abaixo de 300 ms) com as dependências saudáveis, e registrar o resultado na descrição do PR
- [X] T079 [P] Atualizar a documentação técnica: o README.md do `chat-api` (camadas, rotina de reconciliação, variáveis), o README.md da raiz (portas e dependências), o apps/mobile/docs/product-status.md e o apps/mobile/docs/api-contract.md
- [X] T080 Passar o `x-sura-status` de cada operação entregue para `IMPLEMENTADO` em docs/04-contratos/openapi/chat.openapi.yaml, usuarios.openapi.yaml e estrutura-organizacional.openapi.yaml, conferindo contra o código
- [X] T081 Rodar `npx @redocly/cli lint`, `python -m ruff check` e `python -m pytest` no `chat-api`, no `users-api`, no `org-api` e no `sura-common`, além de `npm test`, `npm run lint` e `npx tsc --noEmit` em apps/mobile, e corrigir o que falhar
- [X] T082 Validar o [quickstart.md](quickstart.md) de ponta a ponta, inclusive a falha do Chat, a reconciliação e o gateway, e registrar o resultado na descrição do PR
- [X] T083 Verificação manual das telas contra os frames do Figma (estados da tabela da spec), com o resultado na descrição do PR (princípio VI)
- [X] T084 Na descrição do PR, listar as dependências abertas:
  - o que os cenários atribuem a outras specs: perfil restrito (SPEC-023), envio e entrega de mensagens (SPEC-024), silenciar (SPEC-028) e reações (SPEC-030);
  - reativação de usuário chamando `syncChatMember`;
  - T086;
  - o limite da atualização da participação quando o aviso do `users-api` falha: próximo acesso do colaborador e até um intervalo da reconciliação para os demais (pesquisa, R3).
- [X] T085 [P] Teste de integração do histórico e da auditoria em services/chat-api/tests/integration/test_history_and_audit.py: cada criação, adição, remoção, saída e liberação gera um item em `conversation_history` e um evento de "Alterações de cadastro" no log; as entradas e saídas automáticas geram só o item do histórico (pesquisa, R11)
- [X] T086 **Voltou para esta spec em 2026-12-07.** Entre 2026-12-03 e 2026-12-07 ela esteve transferida para a SPEC-004, conforme a [DEC-032](https://suricatotask.lovable.app/decisoes) q1, decidida por quem responde pelo papel de PO (regra 9 de Spec-Driven Development do AGENTS.md). A mesma decisão a trouxe de volta, porque o [#137](https://github.com/SURA-Team/SURA/pull/137) (SPEC-004) entrou na `dev` antes desta spec. Os itens:
  - feito: acrescentar `chat` ao `ServiceIdentifier` do contrato de Autenticação e Acessos e a `REGISTERED_SERVICES` em services/auth-api/src/auth_api/domain/service_client.py, com o teste que confere os dois;
  - feito: os clientes do `chat-api` e do `users-api` pedem o token de serviço, como a [pesquisa](research.md) já previa ("o `chat-api` pede token de serviço para chamar o `users-api`, o `org-api` e o `files-api`"). O pedido, o cache por destino e a renovação ficam no `ServiceTokenProvider`, em packages/python/sura-common/src/sura_common/service_auth/provider.py, o cliente comum que a pesquisa da SPEC-004 deixou para a TASK-USER-034; a chamada a `issueServiceToken` fica em services/chat-api/src/chat_api/infrastructure/clients/service_token.py e services/users-api/src/users_api/infrastructure/clients/service_token.py, com o segredo em `SERVICE_CLIENT_SECRET`. O `InternalHttpCaller` do Chat envia o token a Usuários, Estrutura Organizacional e Arquivos, o registro do catálogo também, e o access token do usuário vai ao `files-api` em `X-Forwarded-Authorization`. No `users-api`, só o aviso ao Chat (`syncChatMember`) envia o token; as demais chamadas internas dele seguem na TASK-USER-034. A decisão vai no PR, em "Decisão / Motivo / Como desfazer". Testes em packages/python/sura-common/tests/unit/service_auth/test_provider.py, services/chat-api/tests/unit/test_service_token.py e test_register_permission_catalog.py e services/users-api/tests/unit/test_chat_member_sync.py;
  - feito: declarar `security: serviceToken` em `listUserDirectory`, `lookupUserDirectory`, `lookupPropertiesByIds`, `lookupJobTitlesByIds` e `syncChatMember`, com as respostas 401 `ServiceTokenFailed` e 403 `ServiceNotAllowed`, e retirar o `x-sura-pendencia` dessas operações. Os testes de integração do `chat-api` contra os mocks Prism enviam um token de serviço de teste, em services/chat-api/tests/integration/test_clients_against_mocks.py;
  - feito: incluir o `chat` em `INTERNAL_OPERATION_CONSUMERS` de `issueFileReadUrl` em services/files-api/src/files_api/api/internal_auth.py, e no teste que confere essa lista;
  - feito: incluir o `chat` em `INTERNAL_OPERATION_CONSUMERS` de `registerPermissionCatalog` em services/users-api/src/users_api/api/internal_auth.py, e no teste que confere essa lista. O contrato de Usuários já diz "todos os serviços do SURA", e o `chat-api` registra o próprio catálogo por essa operação;
  - feito: corrigir o `x-sura-pendencia` de `listUserDirectory` e `lookupUserDirectory`, no contrato de Usuários, e de `lookupPropertiesByIds` e `lookupJobTitlesByIds`, no de Estrutura Organizacional, que diziam que a credencial do serviço chamador não é exigida. Com a declaração do token, o `x-sura-pendencia` saiu dessas operações.
- [X] T087 (SC-001) Verificação manual no aplicativo, com o `chat-api` no Compose: cronometrar, em 5 tentativas, o tempo entre a lista de conversas e a conversa 1 pra 1 aberta com um colega encontrado pela busca. Todas precisam ficar abaixo de 30 segundos, e o resultado vai na descrição do PR. A tarefa depende das telas T045 e T056 e roda sobre o [quickstart.md](quickstart.md)
- [X] T088 ([DEC-027](https://suricatotask.lovable.app/decisoes) q6, CHAT 22.10) Na criação do grupo e do canal manual, gravar no histórico um `participantAdded` por participante inicial, na mesma transação do `conversationCreated` e logo depois dele, todos no mesmo instante, para o app mostrar "Você adicionou…". Sem mudar o contrato nem o esquema. Em services/chat-api/src/chat_api/application/group_and_channel_service.py, com os testes em services/chat-api/tests/contract/test_group_contract.py, test_channel_contract.py e test_participants_contract.py e em tests/integration/test_history_and_audit.py
- [X] T089 (FR-010b e FR-011; revisão do QA no [#159](https://github.com/SURA-Team/SURA/pull/159)) Corrigir as duas corridas com a inativação, sem mudar o contrato nem o esquema: (1) a inativação trava os grupos e canais manuais antes de escolher o sucessor, relê sob a trava o papel do inativado, e a promoção que não atinge o sucessor desfaz a transação, para o grupo nunca ficar sem dono; (2) a criação e a adição travam cada colaborador e recusam, com 409 `CONVERSATION_USER_UNAVAILABLE`, quem a inativação já tirou do Chat. A trava do colaborador vem sempre antes da trava da conversa. Em services/chat-api/src/chat_api/application/member_sync_service.py e group_and_channel_service.py, com os testes em services/chat-api/tests/integration/test_corridas_com_a_inativacao.py, tests/integration/test_owner_succession.py e tests/unit/test_promote_owner.py
- [X] T090 (revisão do QA no [#159](https://github.com/SURA-Team/SURA/pull/159), comentários que não bloqueiam) Sem mudar regra nem esquema: no `chat-api`, a criação do grupo, do canal e da 1 pra 1 monta a resposta com a consulta a Usuários feita antes de gravar, sem 503 depois do commit; `getConversation` conta os participantes no banco e busca só o dono; as URLs das fotos são pedidas em paralelo; a linha de quem consulta em `listConversationParticipants` segue `viewer.canPublish`; a falha ao gravar o acesso negado vai ao log JSON, com a correlação. No contrato de Usuários, `maxItems` nos itens de `listUserDirectory`. No aplicativo, a criação não fica presa em "Sem conexão" depois que a conexão volta, o canal pedido espera as permissões, a adição de participantes mostra a falha ao carregar a conversa, e o aviso do 409 sem lista não diz que retirou alguém. A CI espera os 5 mocks. No cenário 1.2, Solicitações e perfil restrito passam a só apontar para a SPEC-023
- [X] T091 (revisão do QA no [#159](https://github.com/SURA-Team/SURA/pull/159), conferência com o Figma, itens 2, 4 e 5; QA manual, achados 1 e 2) Sem mudar contrato, regra nem esquema: na lista de conversas, as conversas que já chegaram ficam no cartão, com linhas em esqueleto abaixo delas e "Carregando conversas…" sob o cartão, na primeira carga, ao tentar de novo e ao carregar mais (CHAT 22.02); na criação do canal, "Quem pode publicar" vem logo abaixo dos selecionados, antes da lista de colegas (CHAT 22.09); no detalhe do canal manual, o dono continua com a etiqueta "Dono", como no grupo, pela DEC-026 q4, e o resumo do canal continua com "você gerencia" (CHAT 22.13). Na quickstart, a validação local com `SURA_ENV=local` até o #137 e o 409 da inativação só para quem ainda não tem conversa com o inativo. Em apps/mobile/src/app/chat/index.jsx e create.jsx e em apps/mobile/src/features/chat/components/ChatParts, com os testes em apps/mobile/src/features/chat/__tests__/conversation-list.test.js e channel.test.js
- [X] T092 (revisão do QA no [#159](https://github.com/SURA-Team/SURA/pull/159), conferência com o Figma, itens 1 e 3 e observação do CHAT 22.19) Registrar as decisões no spec.md, sem mudar código, contrato nem esquema: pela DEC-026 q1, a linha "Colega inativo" da tabela de estados deixa de citar o CHAT 22.04, porque a busca de colegas traz só colegas ativos; pela [DEC-036](https://suricatotask.lovable.app/decisoes), a busca na lista de conversas (CHAT 22.01 e 22.21) vai para a SPEC-033, e o aviso de propriedade inativada na conversa (CHAT 22.19), para a SPEC-026. Em specs/022-conversas/spec.md
- [X] T097 (revisão da T086 pelo Tech Lead no [#159](https://github.com/SURA-Team/SURA/pull/159), em 2026-12-07) Sem mudar contrato, regra nem esquema: (1) no `InternalHttpCaller` do `chat-api` e no aviso `syncChatMember` do `users-api`, o token de serviço é pedido antes do circuit breaker, para que a falha da Auth API não deixe reservada para sempre a chamada de teste do circuito meio aberto; (2) o `ServiceTokenProvider` do `sura-common` passa a ter uma trava por destino, com o pedido à Auth API fora da trava geral, e, depois de uma falha, o destino espera 5 s antes de pedir de novo, falhando na hora nesse intervalo; (3) fora de `local` e `test`, o `chat-api` e o `users-api` não sobem sem `SERVICE_CLIENT_SECRET`. Em packages/python/sura-common/src/sura_common/service_auth/provider.py, services/chat-api/src/chat_api/infrastructure/clients/internal_http.py e settings.py e services/users-api/src/users_api/infrastructure/clients/chat_api_member_sync.py e settings.py, com os testes em packages/python/sura-common/tests/unit/service_auth/test_provider.py, services/chat-api/tests/unit/test_service_token.py e services/users-api/tests/unit/test_chat_member_sync.py
- [X] T098 (homologação manual do Tech Lead no Expo Go, em 2026-12-07) Na lista "Quem pode publicar" de "Novo canal" (CHAT 22.09), o switch e o rótulo ficam alinhados à direita, como no frame: o switch não se desloca quando o rótulo troca entre "Pode publicar" e "Só lê". Em apps/mobile/src/features/chat/components/ChatParts/index.jsx (`PublishSwitch`)

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências; pode começar na hora.
- **Base (Fase 2)**: depende da Preparação e bloqueia todas as histórias. Dentro dela, T023 a T026 (`users-api` e `org-api`) e T030 e T031 (aplicativo) correm em paralelo com o `chat-api`.
- **História 2 (Fase 3)**: depende da Base.
- **História 1 (Fase 4)**: depende da Base. Usa a lista de T041 e T042, então começa depois deles ou com eles prontos.
- **História 3 (Fase 5)**: depende da Base e de T041 e T042. A sucessão na inativação (T061) usa T039.
- **História 4 (Fase 6)**: depende da história 3, porque estende o `GroupAndChannelService` e as rotas de participantes.
- **Acabamento (Fase 7)**: depende das histórias entregues.
- **Telas** (T045, T056, T067 e T074): seguem os frames da tabela de estados da spec.

### Dentro de cada história

- Os testes são escritos e falham antes da implementação.
- Domínio antes dos casos de uso, casos de uso antes das rotas, rotas antes das telas.

### Oportunidades de paralelismo

- Fase 1: T004, T005 e T008.
- Fase 2: T011 a T014 (domínio, arquivos diferentes); T017, T021 e T029 (testes); T023 e T024 (`users-api`), T025 e T026 (`org-api`), T030 e T031 (aplicativo), cada par num serviço diferente.
- Em cada história, todos os testes marcados com [P].
- Com duas pessoas: uma no `chat-api` (US2 → US1 → US3 → US4) e outra no `users-api`, no `org-api` e no aplicativo.

---

## Exemplo de paralelismo: história de usuário 2

```bash
# Testes da história 2, juntos:
Tarefa: "T032 Testes de contrato de syncChatMember em services/chat-api/tests/contract/test_member_sync_contract.py"
Tarefa: "T033 Testes de integração da sincronização em services/chat-api/tests/integration/test_member_sync.py"
Tarefa: "T034 Testes de contrato da lista em services/chat-api/tests/contract/test_conversation_list_contract.py"
Tarefa: "T037 Testes do aviso no users-api em services/users-api/tests/unit/test_chat_member_sync.py"

# Implementação em serviços diferentes, juntas:
Tarefa: "T039 MemberSyncService em services/chat-api/src/chat_api/application/member_sync_service.py"
Tarefa: "T044 Cliente syncChatMember no users-api em services/users-api/src/users_api/infrastructure/clients/chat_api_member_sync.py"
```

---

## Estratégia de implementação

### MVP primeiro (história 2)

1. Fase 1: Preparação.
2. Fase 2: Base (crítica, bloqueia todas as histórias).
3. Fase 3: história 2. Cada colaborador já tem o canal geral e o da sua propriedade, que acompanham a lotação.
4. **Parar e validar**: seções 3 e 4 do [quickstart.md](quickstart.md), nas linhas de canais automáticos, transferência, inativação e reconciliação.

### Entrega incremental

1. Preparação + Base → base pronta.
2. História 2 → canais automáticos (MVP).
3. História 1 → conversa 1 pra 1.
4. História 3 → grupos.
5. História 4 → canais manuais.
6. Acabamento → PR pronto para revisão do QA.

## Observações

- As tarefas [P] mexem em arquivos diferentes, sem dependências.
- O commit de cada etapa é feito pelo gancho `sura.commit`; durante a implementação, faça commits por tarefa ou grupo lógico.
- Uma dúvida durante a implementação vai ao Tech Lead como proposta de ajuste do `plan.md` (ADR-039, item 4).
