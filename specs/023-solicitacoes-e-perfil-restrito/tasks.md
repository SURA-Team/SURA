---

description: "Lista de tarefas da SPEC-023 — Solicitações de conversa e perfil restrito"
---

# Tarefas: Solicitações de conversa e perfil restrito

**Entrada**: documentos de desenho em `specs/023-solicitacoes-e-perfil-restrito/`

**Tarefa no Suricato**: SPEC-023. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md) e os contratos já alterados nesta branch:

- o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), versão 0.2.0;
- o [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada entre parênteses (por exemplo, "cenário 2.3"). Nos cenários 5.1 a 5.5, esta spec testa a regra (estado e efeito do envio); o push e o "entregue" de ponta a ponta são testados pela SPEC-028 e pela SPEC-025 ([pesquisa, R11](research.md#r11-push-e-entregue-enquanto-está-em-solicitações)).

**Organização**: as tarefas são agrupadas por história de usuário, na ordem de prioridade do spec.md. As histórias 1 e 2 são P1; a 3 e a 4, P2; a 5, P3.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US5)

## Convenções de caminho

- **Chat**: código em `services/chat-api/src/chat_api/`; testes em `services/chat-api/tests/{unit,contract,integration}/`.
- **Usuários**: `services/users-api/src/users_api/` e `services/users-api/tests/`.
- **Aplicativo**: `apps/mobile/src/`.
- Rode tudo a partir da raiz do repositório.

## Dependências externas a esta lista

- **SPEC-022** (PR #159): o `chat-api`, a participação, `can_publish`, o diretório e o cache de perfis. Esta branch está empilhada nela.
- **SPEC-024** (PR #161): `sendMessage`, a tabela `messages`, `seq` e `last_message_at`. **Nenhuma tarefa abaixo começa antes da T001** ([pesquisa, R13](research.md#r13-dependências-e-ordem-do-trabalho)). Os caminhos de `message_service.py` e dos testes de envio são os do plano da SPEC-024.
- **Frames do Chat no Figma** (UX/UI): ligados na tabela de estados da spec (CHAT 23.01 a 23.21). As tarefas de tela seguem esses frames.
- **SPEC-025 e SPEC-028**: aplicam o "entregue" e o push a partir do `request_status` e do `request_effect` desta spec.

---

## Fase 1: Preparação (infraestrutura compartilhada)

**Objetivo**: a branch tem o envio de mensagens, o contrato de `sendMessage` com a regra desta spec e o mock de cliente, para backend e aplicativo andarem em paralelo.

- [X] T001 Trazer o envio de mensagens para esta branch, depois do merge da SPEC-022: `git merge` da `dev` com a SPEC-024 já integrada, ou empilhamento nesta branch sobre a da SPEC-024 (item 3 do ADR-039, um nível só). Conferir que existem services/chat-api/src/chat_api/application/message_service.py, a migração `chat002` e `sendMessage` em docs/04-contratos/openapi/chat.openapi.yaml, e que `python -m pytest services/chat-api` passa antes de qualquer mudança
- [X] T002 Acrescentar à descrição de `sendMessage` em docs/04-contratos/openapi/chat.openapi.yaml o HTTP 403 `FORBIDDEN` com `details.requiredPermission: chat.restrictedProfiles.contact` (resposta `ForbiddenOrPasswordChangeRequired`) e os efeitos do envio sobre Solicitações, conforme [contracts/README.md](contracts/README.md#chat-depois-do-merge-da-spec-024); passar `sendMessage` a `AJUSTE_APROVADO`; rodar `npx @redocly/cli lint chat`
- [X] T003 [P] Acrescentar ao cliente do Chat no aplicativo as seis operações novas (`listConversationRequests`, `getConversationRequestsSummary`, `acceptConversationRequest`, `archiveConversationRequest`, `deleteConversationRequest`, `authorizeConversationContinuation`), o parâmetro `excludeRestricted` de `searchChatDirectory` e os tipos de `ConversationRequest`, `viewer.requestStatus`, `viewer.publishRestriction`, `viewer.canAuthorizeContinuation` e `ChatProfile.contactRestricted`, em apps/mobile/src/services/chat/chat-service.api.js, apps/mobile/src/services/chat/chat-service.js e apps/mobile/src/services/chat/chat-types.js
- [X] T004 [P] Acrescentar ao mock de cliente do Chat (ADR-021) as mesmas operações e campos, com fixtures de uma pessoa restrita, de solicitações pendentes e arquivadas de remetentes da Sede e de hotel e de um remetente inativo, em apps/mobile/src/services/chat/chat-service.mock.js e apps/mobile/src/services/mocks/fixtures/

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: permissões, permissões dos colegas vindas do `users-api`, banco, domínio, cliente do diretório e repositório prontos para todas as histórias.

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

### Permissões do Chat

- [X] T005 Acrescentar `chat.restrictedProfile.apply` e `chat.restrictedProfiles.contact` ao catálogo, sem escopo aceito e com as descrições de data-model.md (Permissões registradas), em services/chat-api/src/chat_api/domain/permissions.py, e cobrir o catálogo de cinco permissões em services/chat-api/tests/unit/test_register_permission_catalog.py

### Permissões dos colegas no `users-api`

- [X] T006 [P] Acrescentar `chat_permissions` a `UserDirectoryEntry` em services/users-api/src/users_api/domain/user.py e calculá-lo em services/users-api/src/users_api/infrastructure/postgres_chat_directory.py, conforme data-model.md (`UserDirectoryEntry.chatPermissions`): códigos com o prefixo `chat` concedidos sem escopo pela união dos perfis, todos os ativos para o `admin` (como `AuthorizationQueries.get`), sem os descontinuados, numa consulta por chamada, sem cache
- [X] T007 Acrescentar o parâmetro `excludeChatPermission` a `listUserDirectory` (aplicado antes da paginação; prefixo diferente de `chat` → HTTP 400 `VALIDATION_ERROR`) e o campo `chatPermissions` às respostas de `listUserDirectory` e `lookupUserDirectory`, em services/users-api/src/users_api/application/chat_directory_queries.py e nas rotas e schemas de services/users-api/src/users_api/api/ (depende de T006)
- [X] T008 [P] Testar `chatPermissions` e `excludeChatPermission`: perfil sem permissão do Chat (lista vazia), perfil restrito, `admin` com as cinco, concessão só com escopo fora da lista, permissão descontinuada fora da lista, prefixo inválido com 400, e a página cheia com o filtro, em services/users-api/tests/integration/test_PostgresChatDirectory.py e services/users-api/tests/contract/test_chat_directory_contract.py
- [X] T009 Passar `listUserDirectory` e `lookupUserDirectory` de `AJUSTE_APROVADO` a `IMPLEMENTADO` em docs/04-contratos/openapi/usuarios.openapi.yaml, depois de T007 e T008

### Banco e domínio do Chat

- [X] T010 Criar a migração `chat003` com as colunas, o `CHECK` e o índice parcial de data-model.md (`conversation_participants.request_status`, `.request_status_changed_at`, `.request_first_seq`, `.continuation_authorized_at`), preenchendo `accepted` nas participações das conversas 1 pra 1 que já existem, conforme data-model.md (Migração), em services/chat-api/alembic/versions/
- [X] T011 Acrescentar as quatro colunas ao modelo SQLAlchemy de `conversation_participants`, conforme data-model.md (`conversation_participants.request_status`, `.request_status_changed_at`, `.request_first_seq`, `.continuation_authorized_at`), em services/chat-api/src/chat_api/infrastructure/database/models.py (depende de T010)
- [X] T012 [P] Criar os estados e as transições da solicitação em services/chat-api/src/chat_api/domain/conversation_request.py, conforme a tabela de transições e o `request_effect` de data-model.md (`conversation_participants.request_status`, `.request_first_seq`): estado inicial de quem abre e do colega, aceitar, arquivar, excluir, recusa de arquivar e excluir com `accepted`, idempotência, envio pelo colega e pelo próprio participante, e o efeito `requestOpened`, `requestQuiet` ou `none`
- [X] T013 [P] Criar a regra do perfil restrito em services/chat-api/src/chat_api/domain/restricted_profile.py, conforme data-model.md (Quem escreve na conversa 1 pra 1; `conversation_participants.continuation_authorized_at`): `restricted_for` (colega com `chat.restrictedProfile.apply`, sem `chat.restrictedProfiles.contact` de quem escreve e sem autorização), `can_authorize_continuation` e quando o envio, o aceite e a autorização registram a autorização
- [X] T014 Estender `ViewerContext`, `can_publish` e `ConversationViewer` com o perfil restrito, `publish_restriction`, `can_authorize_continuation` e `request_status`, conforme data-model.md (`ConversationViewer.canPublish`, `.publishRestriction`, `.canAuthorizeContinuation`, `.requestStatus`), mantendo a conversa só leitura da SPEC-022 à frente da regra do perfil restrito ([pesquisa, R7](research.md#r7-quem-escreve-a-uma-pessoa-de-perfil-restrito)), em services/chat-api/src/chat_api/domain/conversation.py (depende de T013)
- [X] T015 [P] Criar a normalização do texto de busca (minúsculas, sem acento), a mesma do `users-api` em `listUserDirectory`, em services/chat-api/src/chat_api/domain/search_text.py
- [X] T016 [P] Testar T012 a T015 de forma unitária, com uma tabela por transição e por combinação de permissões (inclusive o caso de borda da pessoa restrita com as duas permissões e o de duas pessoas restritas sem `contact`), em services/chat-api/tests/unit/test_conversation_request.py, services/chat-api/tests/unit/test_restricted_profile_rules.py (o nome evita o conflito com o teste de integração de mesmo nome), services/chat-api/tests/unit/test_conversation.py e services/chat-api/tests/unit/test_search_text.py

### Diretório, perfis e repositório

- [X] T017 Ler `chatPermissions` e enviar `excludeChatPermission` no cliente do diretório, em services/chat-api/src/chat_api/infrastructure/clients/users_api_directory.py, e guardar as permissões no perfil em cache, com um método de consulta sem cache para as recusas ([pesquisa, R3](research.md#r3-como-o-chat-sabe-as-permissões-de-outro-colaborador)), em services/chat-api/src/chat_api/application/profile_resolver.py e services/chat-api/src/chat_api/application/ports/directory.py
- [X] T018 [P] Guardar o `type` da propriedade lido em `lookupPropertiesByIds`, para o filtro de Solicitações, em services/chat-api/src/chat_api/infrastructure/clients/org_api_structure_lookup.py
- [X] T019 [P] Testar T017 e T018: `chatPermissions` no cache, a consulta sem cache indo sempre ao `users-api`, e o `type` da propriedade, em services/chat-api/tests/unit/test_profile_resolver.py e services/chat-api/tests/integration/test_clients_against_mocks.py
- [X] T020 Acrescentar ao repositório e à porta a leitura e a gravação de `request_status`, `request_status_changed_at`, `request_first_seq` e `continuation_authorized_at`, com trava da participação nas ações, a leitura das pastas `pending` e `archived` (só com `last_message_at` e `request_first_seq` preenchidos) por cursor `(last_activity_at, id)`, a contagem de `pending` e a exclusão das conversas em `pending`, `archived` e `deleted` da lista principal, em services/chat-api/src/chat_api/infrastructure/postgres_conversation_repository.py e services/chat-api/src/chat_api/application/ports/repositories.py (depende de T011)
- [X] T021 Acrescentar aos schemas da API `ConversationRequest`, `PropertyType`, `RequestStatus`, os campos novos de `ConversationViewer` e `ChatProfile.contactRestricted`, conforme o contrato e data-model.md (`ConversationRequest.status`, `.sender`, `.lastActivityAt`; `ConversationViewer.publishRestriction`, `.requestStatus`), em services/chat-api/src/chat_api/api/schemas/conversations.py

**Ponto de verificação**: base pronta; as histórias de usuário já podem começar

---

## Fase 3: História de usuário 1 - Conversa nova chega em Solicitações (Prioridade: P1) 🎯 MVP

**Objetivo**: a conversa 1 pra 1 nova chega a quem recebe em Solicitações, e ele aceita, exclui ou arquiva; grupos e canais entram direto.

**Teste independente**: um colaborador envia a primeira mensagem a um colega; o colega vê a conversa em Solicitações, aceita e passa a vê-la na lista principal.

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

> **OBSERVAÇÃO: escreva estes testes PRIMEIRO e confirme que eles FALHAM antes da implementação**

- [X] T022 [P] [US1] Teste de contrato de `listConversationRequests` (pasta `inbox` e `archived`), `getConversationRequestsSummary`, `acceptConversationRequest`, `archiveConversationRequest` e `deleteConversationRequest`, com 204, 404 e 409, em services/chat-api/tests/contract/test_conversation_requests_contract.py
- [X] T023 [P] [US1] Teste de contrato de `viewer.requestStatus` em `listConversations` e `getConversation`, e da conversa em Solicitações fora de `listConversations`, em services/chat-api/tests/contract/test_conversation_list_contract.py e services/chat-api/tests/contract/test_direct_conversation_contract.py
- [X] T024 [P] [US1] Teste de integração de Solicitações em services/chat-api/tests/integration/test_conversation_requests.py:
  - primeira mensagem vai para Solicitações de quem recebe, fora da lista principal (cenário 1.1);
  - aceitar leva à lista principal, e as mensagens seguintes entram direto (cenário 1.2);
  - excluir tira só da caixa de quem recebe, sem nada para quem enviou, e a mensagem continua gravada (cenário 1.3);
  - mensagem nova depois de excluir volta a Solicitações (cenário 1.4);
  - arquivar manda as mensagens seguintes para Solicitações Arquivadas (cenário 1.5);
  - aceitar em Solicitações Arquivadas leva à lista principal (caso de borda);
  - remetente inativo: a solicitação continua visível, com `sender.status` `inactive`, e as ações valem (caso de borda)
- [X] T025 [P] [US1] Teste de integração do grupo e do canal na lista principal, sem passar por Solicitações (cenário 1.6), e das quatro ações respondendo 409 em grupo e canal, em services/chat-api/tests/integration/test_conversation_requests.py
- [X] T026 [P] [US1] Teste de integração das primeiras mensagens enviadas ao mesmo tempo pelos dois colaboradores: uma conversa só, aceita para os dois (caso de borda; [pesquisa, R6](research.md#r6-responder-é-aceitar)), em services/chat-api/tests/integration/test_conversation_requests.py

### Implementação da história de usuário 1

- [X] T027 [US1] Gravar o estado inicial na criação da conversa 1 pra 1 (`accepted` para quem abre, `pending` para o colega), conforme data-model.md (`conversation_participants.request_status`, `.request_status_changed_at`), em services/chat-api/src/chat_api/application/direct_conversation_service.py
- [X] T028 [US1] Aplicar no envio as transições de data-model.md (`conversation_participants.request_status`, `.request_first_seq`) — responder aceita; a mensagem do colega reabre a excluída e preenche `request_first_seq` — na mesma transação e com a mesma trava da conversa da gravação da mensagem, em services/chat-api/src/chat_api/application/message_service.py
- [X] T029 [US1] Tirar as solicitações da lista principal e preencher `viewer.requestStatus` na lista e no detalhe, conforme data-model.md (`ConversationViewer.requestStatus`), em services/chat-api/src/chat_api/application/conversation_queries.py
- [X] T030 [US1] Criar o caso de uso de aceitar, arquivar e excluir, com idempotência, 404 para quem não participa, 409 em grupo, canal e conversa já aceita, e os eventos de log `chat_request_accepted`, `chat_request_archived` e `chat_request_deleted` com correlação e sem texto ([pesquisa, R12](research.md#r12-histórico-auditoria-e-logs)), em services/chat-api/src/chat_api/application/conversation_request_service.py
- [X] T031 [US1] Criar a lista das pastas `inbox` e `archived` (caminho sem busca nem filtro, paginado no banco), com o `excerpt` lido na mensagem de `request_first_seq`, conforme data-model.md (`ConversationRequest.excerpt`, `ConversationRequest.requestedAt`), e o resumo com `pendingCount`, em services/chat-api/src/chat_api/application/conversation_request_queries.py
- [X] T032 [US1] Criar as rotas `GET /chat/conversation-requests`, `GET /chat/conversation-requests/summary`, `POST .../{conversationId}/accept`, `POST .../{conversationId}/archive` e `DELETE /chat/conversation-requests/{conversationId}`, registrá-las no app e confirmar que o gateway local já as encaminha pela regra de `/api/v1/chat/`, em services/chat-api/src/chat_api/api/routes/conversation_requests.py e services/chat-api/src/chat_api/main.py
- [X] T033 [US1] Tela: contador de solicitações na lista principal (frame 23.01), em apps/mobile/src/app/chat/index.jsx e apps/mobile/src/features/chat/useConversationRequestsSummary.js
- [X] T034 [US1] Tela: Solicitações com carregamento, vazio e preenchido (frames 23.02 a 23.04) e Solicitações Arquivadas com vazio e preenchido, sem contador (frames 23.11 e 23.12), em apps/mobile/src/app/chat/requests/index.jsx, apps/mobile/src/app/chat/requests/archived.jsx, apps/mobile/src/features/chat/useConversationRequests.js e apps/mobile/src/features/chat/components/RequestRow/
- [X] T035 [US1] Tela: solicitação aberta com aceitar, excluir e arquivar no lugar do campo de escrever, com a confirmação antes de excluir e de arquivar (frames 23.07 a 23.10), e a solicitação de remetente inativo, sem resposta possível (frame 23.13), em apps/mobile/src/app/chat/[id]/index.jsx e apps/mobile/src/features/chat/components/RequestActions/
- [X] T036 [P] [US1] Testes de tela da história 1 com o mock de cliente (contador, pastas, ações com confirmação, remetente inativo), em apps/mobile/src/features/chat/__tests__/requests.test.js
- [X] T074 [US1] Conferir as telas da história de usuário 1 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: aqui, a história de usuário 1 já funciona e pode ser testada sozinha

---

## Fase 4: História de usuário 2 - Perfil restrito só recebe conversa de quem tem permissão (Prioridade: P1)

**Objetivo**: quem não tem `chat.restrictedProfiles.contact` não inicia conversa nem escreve a quem tem perfil restrito; a pessoa restrita inicia conversa com qualquer um, e o outro lado responde.

**Teste independente**: com um perfil marcado como restrito e outro com a permissão, conferir que só o segundo consegue enviar a primeira mensagem à pessoa restrita.

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

- [X] T037 [P] [US2] Teste de contrato do 403 `FORBIDDEN` com `requiredPermission` em `openDirectConversation` e em `sendMessage`, e de `contactRestricted` em `searchChatDirectory`, em services/chat-api/tests/contract/test_direct_conversation_contract.py, no teste de contrato de `sendMessage` da SPEC-024 e em services/chat-api/tests/contract/test_directory_contract.py
- [X] T038 [P] [US2] Teste de integração do perfil restrito em services/chat-api/tests/integration/test_restricted_profile.py:
  - sem a permissão, a pessoa restrita aparece na busca com `contactRestricted` (cenário 2.1);
  - sem a permissão, a abertura e o envio direto na API recebem 403, e nada é criado (cenário 2.2);
  - com a permissão, a conversa chega em Solicitações da pessoa restrita (cenário 2.3);
  - lotado na Sede sem a permissão recebe 403 (cenário 2.4);
  - a pessoa restrita inicia conversa, e o outro lado responde sem 403 (cenário 2.5);
  - permissão retirada do perfil: a abertura seguinte recebe 403, com o mock de Usuários mudando entre as duas chamadas, sem esperar o cache (cenário 2.6, FR-013);
  - pessoa restrita com as duas permissões inicia e recebe conversa de outra restrita (caso de borda)
- [X] T039 [P] [US2] Teste de integração da auditoria do acesso negado: o 403 do perfil restrito grava o evento com `requiredPermission`, em services/chat-api/tests/integration/test_history_and_audit.py

### Implementação da história de usuário 2

- [X] T040 [US2] Recusar a abertura da conversa nova com pessoa restrita sem a permissão (403, nada criado) e devolver a conversa existente, com a consulta sem cache do colega, em services/chat-api/src/chat_api/application/direct_conversation_service.py
- [X] T041 [US2] Recusar o envio com 403 pela regra de T014, usando o `chatPermissions` da consulta sem cache que o envio da SPEC-024 já faz ao colega, e registrar a autorização de continuação quando quem envia tem `chat.restrictedProfile.apply`, conforme data-model.md (`conversation_participants.continuation_authorized_at`), em services/chat-api/src/chat_api/application/message_service.py
- [X] T042 [US2] Preencher `canPublish` e `publishRestriction` na lista e no detalhe pelo `chatPermissions` do cache de perfis, em services/chat-api/src/chat_api/application/conversation_queries.py
- [X] T043 [US2] Preencher `contactRestricted` nos itens de `searchChatDirectory`, conforme data-model.md (`ChatProfile.contactRestricted`), em services/chat-api/src/chat_api/application/directory_queries.py
- [X] T044 [US2] Mapear o 403 do perfil restrito para `FORBIDDEN` com `requiredPermission` e gravar o acesso negado, em services/chat-api/src/chat_api/api/errors.py e services/chat-api/src/chat_api/api/access_audit.py
- [X] T045 [US2] Tela: aviso de que a pessoa restrita recebe mensagens pela liderança, no diretório e na conversa sem campo de escrever (frames 23.14 e 23.15), em apps/mobile/src/features/chat/components/ColleagueRow/, apps/mobile/src/app/chat/new.jsx, apps/mobile/src/app/chat/[id]/index.jsx e apps/mobile/src/features/chat/components/RestrictedNotice/
- [X] T046 [P] [US2] Testes de tela da história 2 com o mock de cliente (aviso no diretório e na conversa, campo de escrever ausente), em apps/mobile/src/features/chat/__tests__/restricted-profile.test.js
- [X] T075 [US2] Conferir as telas da história de usuário 2 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: aqui, as histórias de usuário 1 e 2 funcionam de forma independente

---

## Fase 5: História de usuário 3 - Encontrar solicitações (Prioridade: P2)

**Objetivo**: busca pelo nome de quem enviou e filtro pelo tipo de propriedade (Sede ou Hotel) em Solicitações.

**Teste independente**: com solicitações de pessoas da Sede e de hotéis, filtrar por Hotel e buscar por nome.

### Testes da história de usuário 3 (ao menos um por cenário de aceite) ⚠️

- [X] T047 [P] [US3] Teste de contrato de `search` e `propertyType` em `listConversationRequests`, com 400 para valor inválido, em services/chat-api/tests/contract/test_conversation_requests_contract.py
- [X] T048 [P] [US3] Teste de integração da busca e do filtro em services/chat-api/tests/integration/test_conversation_request_search.py:
  - filtro `headquarters` traz só quem está lotado numa propriedade do tipo Sede (cenário 3.1);
  - busca por parte do nome, sem diferença de maiúsculas e acentos (cenário 3.2);
  - busca e filtro combinados sem resultado devolvem lista vazia (cenário 3.3);
  - remetente sem lotação fora de qualquer filtro;
  - com `propertyType` e Estrutura Organizacional fora do ar, 503; sem `propertyType`, itens sem a propriedade;
  - paginação por cursor estável com busca

### Implementação da história de usuário 3

- [X] T049 [US3] Acrescentar o caminho com busca ou filtro: ler a pasta inteira, resolver os perfis em lotes de 100 pelo cache e os tipos de propriedade, filtrar, ordenar e cortar pelo mesmo cursor ([pesquisa, R10](research.md#r10-solicitações-lista-busca-e-filtro)), em services/chat-api/src/chat_api/application/conversation_request_queries.py
- [X] T050 [US3] Aceitar e validar `search` e `propertyType` na rota, em services/chat-api/src/chat_api/api/routes/conversation_requests.py
- [X] T051 [US3] Tela: barra de busca com espera de 300 ms depois da última tecla, filtro Sede ou Hotel e vazio com "limpar" (frames 23.05 e 23.06), em apps/mobile/src/app/chat/requests/index.jsx e apps/mobile/src/features/chat/useConversationRequests.js
- [X] T052 [P] [US3] Testes de tela da busca, do filtro e do vazio com "limpar", em apps/mobile/src/features/chat/__tests__/requests.test.js
- [X] T076 [US3] Conferir as telas da história de usuário 3 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

**Ponto de verificação**: aqui, as histórias 1, 2 e 3 funcionam de forma independente

---

## Fase 6: História de usuário 4 - Perfil restrito em grupos e conversas que já existiam (Prioridade: P2)

**Objetivo**: ninguém contorna o perfil restrito criando grupo, e as conversas que já existiam ficam só leitura para quem não tem a permissão, até a pessoa restrita autorizar, aceitar ou escrever.

**Teste independente**: tentar adicionar a pessoa restrita a um grupo com e sem a permissão; marcar um perfil como restrito e conferir as conversas antigas.

### Testes da história de usuário 4 (ao menos um por cenário de aceite) ⚠️

- [X] T053 [P] [US4] Teste de contrato do 403 em `createGroup` e `addConversationParticipants`, de `excludeRestricted` em `searchChatDirectory` e de `authorizeConversationContinuation` (204, 403, 404 e 409), em services/chat-api/tests/contract/test_group_contract.py, services/chat-api/tests/contract/test_participants_contract.py, services/chat-api/tests/contract/test_directory_contract.py e services/chat-api/tests/contract/test_continuation_contract.py
- [X] T054 [P] [US4] Teste de integração de grupos em services/chat-api/tests/integration/test_restricted_groups.py:
  - dono sem a permissão: a pessoa restrita não aparece com `excludeRestricted`, com as páginas cheias, e a adição pela API recebe 403, sem adicionar ninguém (cenário 4.1);
  - dono com a permissão adiciona a pessoa restrita (cenário 4.2);
  - criação de grupo com pessoa restrita sem a permissão recebe 403, sem criar nada;
  - canal manual sem mudança, até a T078
- [X] T055 [P] [US4] Teste de integração das conversas que já existiam em services/chat-api/tests/integration/test_continuation.py:
  - B passa a ser restrita, e A sem a permissão vê o histórico, mas recebe 403 ao enviar, com `publishRestriction` (cenário 4.3);
  - B autoriza, e A volta a enviar (cenário 4.4);
  - B escreve, e A volta a enviar (cenário 4.5);
  - B aceitou a solicitação de quem tinha a permissão sem responder; a permissão sai do perfil de quem enviou, e ele continua enviando (cenário 4.6);
  - B deixa de ser restrita, e A volta a enviar sem autorização (caso de borda);
  - `canAuthorizeContinuation` só para B, só sem autorização e só com o outro lado sem a permissão

### Implementação da história de usuário 4

- [X] T056 [US4] Recusar com 403 a criação de grupo e a adição a grupo de pessoa restrita por quem não tem a permissão, com a consulta sem cache que já confere a situação dos colaboradores, sem mudar o canal manual, em services/chat-api/src/chat_api/application/group_and_channel_service.py
- [X] T057 [US4] Aplicar `excludeRestricted` em `searchChatDirectory`, pedindo `excludeChatPermission=chat.restrictedProfile.apply` a `listUserDirectory` só quando quem busca não tem a permissão, em services/chat-api/src/chat_api/application/directory_queries.py e services/chat-api/src/chat_api/api/routes/directory.py
- [X] T058 [US4] Criar a autorização de continuação (403 sem `chat.restrictedProfile.apply`, 409 em grupo e canal, idempotente, log `chat_continuation_authorized`) e registrar a autorização também no aceite feito por quem tem perfil restrito (cenário 4.6), conforme data-model.md (`conversation_participants.continuation_authorized_at`), em services/chat-api/src/chat_api/application/conversation_request_service.py
- [X] T059 [US4] Criar a rota `POST /chat/conversations/{conversationId}/continuation`, em services/chat-api/src/chat_api/api/routes/conversations.py
- [X] T060 [US4] Preencher `canAuthorizeContinuation` na lista e no detalhe, em services/chat-api/src/chat_api/application/conversation_queries.py
- [X] T061 [US4] Tela: conversa só leitura com o histórico visível e, para a pessoa restrita, a ação de autorizar a continuação com o sucesso (frames 23.16 a 23.18), em apps/mobile/src/app/chat/[id]/index.jsx e apps/mobile/src/features/chat/components/RestrictedNotice/
- [X] T062 [US4] Tela: a pessoa restrita fora das opções na escolha de participantes do grupo, por `excludeRestricted` (frame 23.19), em apps/mobile/src/features/chat/useColleaguePicker.js e apps/mobile/src/app/chat/[id]/add-participants.jsx
- [X] T063 [P] [US4] Testes de tela da conversa só leitura, da autorização e da escolha de participantes, em apps/mobile/src/features/chat/__tests__/restricted-profile.test.js e apps/mobile/src/features/chat/__tests__/group.test.js
- [X] T077 [US4] Conferir as telas da história de usuário 4 com os frames das telas desta história, na tabela de telas do spec.md, pelo MCP do Figma, conforme o item 8 de Spec-Driven Development do AGENTS.md e o princípio VII da constituição: abrir cada frame, comparar com a tela implementada e registrar o resultado, tela por tela, na descrição do PR. A divergência que contradiz uma regra ou decisão registrada vai à UX/UI; o que o frame não desenha não é decidido por quem implementa

### Canal manual (DEC-121, ADR-064)

Acrescentado em 2026-12-16, depois da decisão de 2026-12-15.

- [X] T078 [US4] Testes do canal manual em services/chat-api/tests/integration/test_restricted_groups.py e services/chat-api/tests/contract/test_channel_contract.py:
  - sem a permissão, criar o canal com a pessoa restrita ou adicioná-la recebe 403, também para quem tem `chat.channels.manage`, sem criar nem adicionar (cenário 4.7);
  - com a permissão, a pessoa restrita entra na criação e na adição (cenário 4.8);
  - quem já participa do canal e passa a ser restrita continua nele (caso de borda)
- [X] T079 [US4] Aplicar a checagem do grupo a `createChannel` e à adição a canal manual, em services/chat-api/src/chat_api/application/group_and_channel_service.py, e documentar o 403 em docs/04-contratos/openapi/chat.openapi.yaml
- [X] T080 [US4] Telas de criar canal e de adicionar participantes ao canal sem a pessoa restrita, esta com a legenda do ADR-064 (frame 23.19), e o aviso quando o servidor recusa, com o mock e os testes, em apps/mobile/src/app/chat/create.jsx, apps/mobile/src/app/chat/[id]/add-participants.jsx, apps/mobile/src/features/chat/ e apps/mobile/src/services/chat/chat-service.mock.js

**Ponto de verificação**: aqui, as histórias 1 a 4 funcionam de forma independente

---

## Fase 7: História de usuário 5 - Notificação e leitura enquanto está em Solicitações (Prioridade: P3)

**Objetivo**: o envio devolve o efeito para o push (um só por solicitação, nenhum em Arquivadas) e o estado que a SPEC-025 usa para mostrar só "entregue" até o aceite.

**Teste independente**: enviar três mensagens a um colega sem conversa aceita e conferir um efeito `requestOpened` só e o estado `pending` de quem recebe.

### Testes da história de usuário 5 (ao menos um por cenário de aceite) ⚠️

- [X] T064 [P] [US5] Teste de integração do efeito do envio em services/chat-api/tests/integration/test_request_effect.py:
  - a primeira mensagem devolve `requestOpened` com o remetente, sem o texto (cenário 5.1, SC-003);
  - as mensagens seguintes devolvem `requestQuiet` (cenário 5.2, SC-003);
  - em Solicitações Arquivadas, `requestQuiet`, e a conversa fica fora da lista principal e do `pendingCount` (cenário 5.3);
  - a solicitação reaberta depois de excluída devolve `requestOpened` de novo;
  - na conversa aceita, `none`
- [X] T065 [P] [US5] Teste de integração do estado que a SPEC-025 lê: quem recebe abre a solicitação e marca leitura (`markConversationRead`) sem aceitar, e o `request_status` continua `pending` (cenário 5.4); depois do aceite, `accepted` (cenário 5.5), em services/chat-api/tests/integration/test_request_effect.py

### Implementação da história de usuário 5

- [X] T066 [US5] Devolver o `request_effect` de T012 no resultado do caso de uso de envio, sem gravá-lo, e registrar o log `chat_request_opened` com correlação e sem texto, em services/chat-api/src/chat_api/application/message_service.py
- [X] T067 [US5] Descrever o `request_effect` e o `request_status` como ponto de integração para a SPEC-028 e a SPEC-025 na seção técnica do README do serviço, sem copiar a regra, com link para data-model.md, em services/chat-api/README.md

**Ponto de verificação**: todas as histórias de usuário funcionam de forma independente

---

## Fase 8: Acabamento e assuntos transversais

**Objetivo**: estados transversais das telas, cobertura de contrato, desempenho, validação de ponta a ponta e registro no PR.

- [X] T068 [P] Telas: sem conexão e erro com "tentar de novo" em Solicitações, Arquivadas, solicitação aberta e autorização, com as ações bloqueadas até reconectar (frames 23.20 e 23.21), em apps/mobile/src/app/chat/requests/ e apps/mobile/src/features/chat/components/ChatLoadStates/
- [X] T069 [P] Acrescentar as seis operações novas à conferência de cobertura do contrato, em services/chat-api/tests/contract/test_contract_coverage.py
- [X] T070 Passar as operações novas de `APROVADO_NAO_IMPLEMENTADO` a `IMPLEMENTADO` e as alteradas (inclusive `sendMessage`) de `AJUSTE_APROVADO` a `IMPLEMENTADO` em docs/04-contratos/openapi/chat.openapi.yaml, conferidas contra o código; rodar `npx @redocly/cli lint chat usuarios`
- [X] T071 Medir no ambiente local `listConversationRequests` com 500 solicitações, com e sem busca, e `listUserDirectory` com `chatPermissions` contra a medida anterior, conforme as metas de specs/023-solicitacoes-e-perfil-restrito/plan.md; o resultado vai na descrição do PR
- [X] T072 Rodar o [guia de validação](quickstart.md) de ponta a ponta e as verificações da raiz (`python -m ruff check` e `python -m pytest` em `services/chat-api` e `services/users-api`; `npm test`, `npm run lint` e `npx tsc --noEmit` em `apps/mobile`), com a verificação manual do SC-002: no aplicativo, com 50 solicitações de remetentes da Sede e de hotéis, cronometrar quanto se leva para achar uma solicitação pela busca e pelo filtro, com meta de menos de 15 segundos; o resultado de cada passo manual vai na descrição do PR
- [ ] T073 Escrever a descrição do PR: as decisões do Tech Lead de 2026-12-04 e da PO de 2026-11-26 e 2026-12-04 no formato "Decisão / Motivo / Como desfazer"; o ADR-045 e a revisão do ADR-007, com a lista dos documentos que citam o ADR-007 (AGENTS.md, Documentos, item 6); a pendência do canal manual para a PO; o limite de até 60 segundos nas telas ([pesquisa, R3](research.md#r3-como-o-chat-sabe-as-permissões-de-outro-colaborador)); e o que a SPEC-025 e a SPEC-028 testam de ponta a ponta. Atualizar à mão o status da tarefa SPEC-023 no Suricato (AGENTS.md, Spec-Driven Development, regra 10)

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: depende do merge da SPEC-022 e do envio da SPEC-024 na branch (T001). T003 e T004 podem começar logo depois de T001, em paralelo com a Fase 2.
- **Base (Fase 2)**: depende de T001 e T002; BLOQUEIA todas as histórias de usuário. O `users-api` (T006 a T009) e o domínio do Chat (T010 a T016) andam em paralelo; T017 depende de T006 e T007 para testar contra o contrato real, mas pode começar contra o mock.
- **Histórias de usuário (Fase 3 em diante)**: todas dependem da Base.
- **Acabamento (Fase 8)**: depende das histórias desejadas.

### Dependências entre histórias de usuário

- **US1 (P1)**: começa depois da Base. É a base das telas de Solicitações.
- **US2 (P1)**: começa depois da Base; testável sozinha. A T040 e a T027 mexem no mesmo arquivo: faça em sequência.
- **US3 (P2)**: depende da T031 (lista das pastas) da US1.
- **US4 (P2)**: começa depois da Base; a T058 estende o caso de uso da T030 (US1). Os cenários 4.3 a 4.6 usam o envio da T041 (US2).
- **US5 (P3)**: depende da T028 (US1); a T066 mexe em `message_service.py`, como a T028 e a T041: faça em sequência.

### Arquivos compartilhados entre histórias (sem [P] entre si)

- services/chat-api/src/chat_api/application/message_service.py: T028, T041, T066
- services/chat-api/src/chat_api/application/direct_conversation_service.py: T027, T040
- services/chat-api/src/chat_api/application/conversation_queries.py: T029, T042, T060
- services/chat-api/src/chat_api/application/conversation_request_service.py: T030, T058
- services/chat-api/src/chat_api/application/directory_queries.py: T043, T057
- apps/mobile/src/app/chat/[id]/index.jsx: T035, T045, T061

### Dentro de cada história de usuário

- Os testes DEVEM ser escritos e FALHAR antes da implementação
- Domínio antes dos casos de uso
- Casos de uso antes das rotas
- Cliente e mock (Fase 1) antes das telas
- História concluída antes de passar para a próxima prioridade

### Oportunidades de paralelismo

- Fase 1: T003 e T004
- Fase 2: T006 e T008 com T010 a T016; T012, T013 e T015; T018 com T017
- Os testes de cada história marcados com [P]
- Depois da Base: o aplicativo de uma história e o backend da seguinte

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Rodar juntos os testes da história de usuário 1:
Tarefa: "T022 Teste de contrato das operações de Solicitações em services/chat-api/tests/contract/test_conversation_requests_contract.py"
Tarefa: "T023 Teste de contrato de viewer.requestStatus em services/chat-api/tests/contract/test_conversation_list_contract.py"
Tarefa: "T024 Teste de integração de Solicitações em services/chat-api/tests/integration/test_conversation_requests.py"

# Na Base, rodar juntos o users-api e o domínio do Chat:
Tarefa: "T006 chatPermissions em services/users-api/src/users_api/infrastructure/postgres_chat_directory.py"
Tarefa: "T012 Estados da solicitação em services/chat-api/src/chat_api/domain/conversation_request.py"
Tarefa: "T013 Regra do perfil restrito em services/chat-api/src/chat_api/domain/restricted_profile.py"
```

---

## Estratégia de implementação

### MVP primeiro (só a história de usuário 1)

1. Concluir a Fase 1 (com a T001 já possível)
2. Concluir a Fase 2: Base (CRÍTICO, bloqueia todas as histórias)
3. Concluir a Fase 3: história de usuário 1
4. **PARAR E VALIDAR**: testar a história 1 sozinha, pelos passos "Solicitação nova" a "Grupo" do [guia de validação](quickstart.md)
5. Demonstrar, se estiver pronta

### Entrega incremental

1. Preparação + Base → base pronta
2. US1 → Solicitações (MVP)
3. US2 → perfil restrito; com a US1, entrega o pedido do RH
4. US3 → busca e filtro
5. US4 → grupos e conversas antigas, que fecham as brechas da US2
6. US5 → efeito para o push e estado para a leitura
7. Acabamento e PR pronto para revisão

## Observações

- Tarefas [P] = arquivos diferentes, sem dependências
- O rótulo [História] liga a tarefa à história de usuário, para rastreabilidade
- Cada etapa termina com commit pelo gancho `sura.commit`; durante a implementação, faça commit a cada tarefa ou grupo lógico
- Dúvidas durante a implementação vão ao Tech Lead como proposta de ajuste do `plan.md` (ADR-039, item 4)
- O canal manual entrou depois da DEC-121 (T078 a T080)
