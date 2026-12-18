---

description: "Lista de tarefas da SPEC-033 — Busca no histórico"
---

# Tarefas: Busca no histórico

**Entrada**: documentos de desenho em `specs/033-busca-no-historico/`

**Tarefa no Suricato**: SPEC-033. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md) e o contrato OpenAPI de Chat, já alterado nesta branch.

**Testes**: cada cenário de aceite do `spec.md` tem ao menos uma tarefa de teste automatizado, citada pelo número (`2.5` é o cenário 5 da história 2). O que não se automatiza (SC-003, tempo de uso) tem verificação manual descrita, com o resultado na descrição do PR (princípio VI da constituição).

**Organização**: tarefas agrupadas por história de usuário. Escreva em português do Brasil e cite os identificadores do acervo.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo; **[História]**: US1 a US3, como no `spec.md`
- Citações de campo: `data-model.md` seguido de `tabela.coluna` apontam a definição canônica do campo.

## Convenções de caminho

- **chat-api**: `services/chat-api/src/chat_api/` e `services/chat-api/tests/`
- **Aplicativo**: `apps/mobile/src/`; **Contratos**: `docs/04-contratos/`

---

## Fase 1: Preparação

- [ ] T001 Conferir `alembic heads` do `chat-api` e usar a ponta como `down_revision` de `services/chat-api/alembic/versions/20261217_chat033_busca.py` (T3 do mapa de contrato; refazer se outra spec entrar antes)
- [ ] T002 [P] Regenerar o mock de contrato do Chat a partir do contrato alterado (ADR-021) em `infra/compose/mocks/`
- [ ] T003 [P] Acrescentar os tipos e o mock da busca do aplicativo no formato do contrato em `apps/mobile/src/services/chat/chat-types.js` e `apps/mobile/src/services/chat/search-service.mock.js`

---

## Fase 2: Base (bloqueia todas as histórias)

**⚠️ CRÍTICO**: nenhuma história começa antes de esta fase terminar

- [ ] T004 Criar a migração `20261217_chat033_busca` com a coluna `data-model.md` `messages.search_text` e o índice GIN parcial de texto completo, com descida, em `services/chat-api/alembic/versions/20261217_chat033_busca.py`
- [ ] T005 Teste de migração (subida, descida, índice usado pelo plano de consulta) em `services/chat-api/tests/integration/test_migration_chat033.py`
- [ ] T006 [P] Acrescentar `search_text` e o `Index` ao `MessageModel` em `services/chat-api/src/chat_api/infrastructure/database/models.py`
- [ ] T007 [P] Criar o domínio puro da busca (`search_document`: markdown fora, sem acento, sem caixa, símbolo vira espaço; consulta de texto por começo de palavra; `build_excerpt`; validação do `q`) em `services/chat-api/src/chat_api/domain/message_search.py`
- [ ] T008 [P] Teste unitário do domínio (markdown, acento, caixa, símbolos, URL, número, frase, mínimo de 2 caracteres, texto só de símbolos, corte e reticências do trecho) em `services/chat-api/tests/unit/test_message_search_domain.py`
- [ ] T009 Gravar `search_text` no envio e na edição, sem gravar nele o texto de mensagem excluída, em `services/chat-api/src/chat_api/application/message_service.py`, `application/message_change_service.py` e `infrastructure/postgres_message_repository.py` (`append` e `save_edit`)
- [ ] T010 Criar a rotina de preenchimento das mensagens antigas em `services/chat-api/src/chat_api/jobs/backfill_search_text.py`, a ser rodada à mão na implantação (pendência do Tech Lead), com o serviço no Compose local em `infra/compose/`, e o teste em `services/chat-api/tests/integration/test_backfill_search_text.py`
- [ ] T011 [P] Criar a porta e o log técnico sem o texto buscado, o trecho nem o nome da categoria em `services/chat-api/src/chat_api/application/ports/repositories.py` (`MessageSearchRepository`) e `infrastructure/search_log.py`

**Ponto de verificação**: coluna, índice e domínio prontos

---

## Fase 3: História 1 — Buscar uma palavra nas minhas conversas (P1) 🎯 MVP

**Objetivo**: buscar uma palavra e abrir a mensagem na conversa

**Teste independente**: buscar uma palavra conhecida e abrir o resultado na mensagem

### Testes da história 1

- [ ] T012 [P] [US1] Teste de contrato de `searchMessages` (resultado com trecho, autor, conversa e data; página vazia; cursor; 400 com `q` de uma letra) em `services/chat-api/tests/contract/test_search_messages_contract.py`
- [ ] T013 [US1] Testes de integração dos cenários 1.1 (resultados das mais recentes para as mais antigas, com trecho, autor, conversa e data), 1.3 ("deposito" encontra "Depósito", e outra grafia de caixa) e 1.4 (nenhum resultado: página vazia) em `services/chat-api/tests/integration/test_search_messages_basic.py`
- [ ] T014 [US1] Teste de integração do cenário 1.5: paginação por cursor `(created_at, id)` sem repetir nem perder resultado em `services/chat-api/tests/integration/test_search_messages_paging.py`
- [ ] T015 [US1] Medida do SC-001: primeira página com 100 mil mensagens legíveis, p95 abaixo de 500 ms no banco (R7), em `services/chat-api/tests/integration/test_search_performance.py`
- [ ] T016 [US1] Testes do aplicativo dos cenários 1.2 (tocar no resultado abre a conversa na mensagem, pelo `aroundSeq`, CHAT 33.07), 1.4 (estado vazio, CHAT 33.04) e 1.5 (carregar mais ao rolar), e do descarte de resposta de texto antigo, em `apps/mobile/src/features/chat/__tests__/message-search.test.js`
- [ ] T017 [US1] Verificação manual do SC-003 (achar uma mensagem de 3 meses atrás em menos de 30 segundos), com o resultado na descrição do PR

### Implementação da história 1

- [ ] T018 [P] [US1] Criar o repositório de busca (consulta por texto, ordem e cursor) em `services/chat-api/src/chat_api/infrastructure/postgres_message_search_repository.py`
- [ ] T019 [US1] Implementar o caso de uso `searchMessages` (perfis de autor pelo cache de `lookupUserDirectory`, propriedades por `lookupPropertiesByIds`, `viewerMarks` pelo `MarksReader`) em `services/chat-api/src/chat_api/application/message_search_service.py`
- [ ] T020 [US1] Implementar a rota e os esquemas `MessageSearchResult` e `MessageSearchPage` em `services/chat-api/src/chat_api/api/routes/search.py` e `api/schemas/search.py`, e registrar em `main.py`
- [ ] T021 [P] [US1] Aplicativo: serviço real da busca em `apps/mobile/src/services/chat/search-service{,.api}.js`; modelo e hook com espera de 400 ms sem digitar em `apps/mobile/src/features/chat/search-model.js` e `useMessageSearch.js`
- [ ] T022 [US1] Aplicativo: tela de busca com resultado, vazio, carregamento e erro (CHAT 33.01 a 33.04) e abertura da mensagem em destaque (33.07) em `apps/mobile/src/app/chat/search.jsx` e `apps/mobile/src/features/chat/components/SearchResultRow/`; a porta de entrada da busca depende da UX/UI (pendência 5 do plano)
- [ ] T023 [US1] Conferir tela por tela com os frames CHAT 33.01 a 33.04 e 33.07 e registrar o resultado na descrição do PR (`AGENTS.md`, regra 8)

**Ponto de verificação**: a história 1 funciona sozinha

---

## Fase 4: História 2 — Só o que a pessoa pode ler (P1)

**Objetivo**: a busca nunca devolve o que a pessoa não podia ler

**Teste independente**: buscar uma palavra de conversa alheia e conferir zero resultados

### Testes da história 2

- [ ] T024 [US2] **Teste de segurança por período (T7)**, antes de qualquer filtro: conversa de que nunca participou (2.1), grupo de que saiu, só até a data de saída (2.2), quem entrou depois, com `conversationId` alheio, sem filtro e com cada filtro (2.7, SC-002), em `services/chat-api/tests/integration/test_search_security.py`
- [ ] T047 [US2] Teste do log técnico: a linha de log da busca não contém o texto buscado, o trecho nem o nome da categoria (princípio V), em `services/chat-api/tests/integration/test_search_log.py`
- [ ] T025 [US2] Testes de integração dos cenários 2.3 (mensagem apagada ou removida não aparece), 2.4 (palavra só da versão anterior de mensagem editada não aparece) e da mensagem expurgada em `services/chat-api/tests/integration/test_search_deleted_edited.py`
- [ ] T026 [US2] Testes de integração dos cenários 2.5 (solicitação pendente ou arquivada aparece com `requestStatus`, e abrir não a aceita) e 2.6 (solicitação excluída não aparece) em `services/chat-api/tests/integration/test_search_requests.py`
- [ ] T027 [P] [US2] Teste de contrato do resultado de solicitação (`requestStatus` `pending` e `archived`) em `services/chat-api/tests/contract/test_search_request_status_contract.py`
- [ ] T028 [US2] Teste do aplicativo do cenário 2.5: a marca de solicitação no resultado (CHAT 33.03) e a abertura sem aceitar em `apps/mobile/src/features/chat/__tests__/search-request-result.test.js`

### Implementação da história 2

- [ ] T029 [US2] Aplicar o alcance por junção com os períodos de quem busca (`joined_seq`, `left_seq`), `deleted_at IS NULL`, solicitação `deleted` fora e `pending` e `archived` dentro, na consulta de `services/chat-api/src/chat_api/infrastructure/postgres_message_search_repository.py` (R3)
- [ ] T030 [US2] `conversationId` de conversa que a pessoa não lê devolve página vazia, sem 404, em `services/chat-api/src/chat_api/application/message_search_service.py`
- [ ] T031 [US2] Aplicativo: marca "Solicitação" no resultado e a abertura da solicitação sem aceitá-la em `apps/mobile/src/features/chat/components/SearchResultRow/`
- [ ] T032 [US2] Conferir com o frame CHAT 33.03 e registrar o resultado na descrição do PR

**Ponto de verificação**: as histórias 1 e 2 funcionam sozinhas

---

## Fase 5: História 3 — Filtrar por pessoa, data, conversa e categoria (P2)

**Objetivo**: combinar filtros com a palavra

**Teste independente**: buscar com cada filtro e com todos juntos

### Testes da história 3

- [ ] T033 [P] [US3] Teste de contrato de `listSearchPeople` e dos filtros de `searchMessages` (`senderId`, `createdFrom`, `createdTo`, `conversationId`, `categoryId`, período invertido, categoria de outra pessoa com 404 `MESSAGE_CATEGORY_NOT_FOUND`) em `services/chat-api/tests/contract/test_search_filters_contract.py`
- [ ] T034 [US3] Testes de integração dos cenários 3.1 (pessoa), 3.2 (período, `createdTo` exclusivo), 3.3 (conversa de qualquer tipo) e 3.4 (categoria pessoal, também com o período de participação) em `services/chat-api/tests/integration/test_search_filters.py`
- [ ] T035 [US3] Teste de integração do cenário 3.6: `listSearchPeople` devolve só quem esteve na conversa enquanto a pessoa podia lê-la (sobreposição de períodos) em `services/chat-api/tests/integration/test_search_people.py`
- [ ] T036 [US3] Teste de integração do cenário 3.5: filtros combinados sem resultado devolvem página vazia, e a busca só com filtro, sem `q`, vale em `services/chat-api/tests/integration/test_search_combined_filters.py`
- [ ] T037 [US3] Testes do aplicativo dos cenários 3.1 a 3.4 (folha de filtros, CHAT 33.05 e 33.06) e 3.5 (estado vazio com "limpar filtros", CHAT 33.04) em `apps/mobile/src/features/chat/__tests__/search-filters.test.js`

### Implementação da história 3

- [ ] T038 [US3] Filtros por pessoa, período, conversa e categoria na consulta e a validação (`q` de uma letra ou sem `q` e sem filtro: 400 no campo `q`) em `services/chat-api/src/chat_api/infrastructure/postgres_message_search_repository.py` e `domain/message_search.py`
- [ ] T039 [US3] Implementar `listSearchPeople` em `services/chat-api/src/chat_api/application/message_search_service.py` e a rota em `api/routes/search.py`
- [ ] T040 [P] [US3] Aplicativo: filtros (pessoa pela rota nova; "Categoria" por `GET /chat/categories`; "Conversa" por `listConversations`; período em UTC pelos limites do dia local) em `apps/mobile/src/features/chat/useSearchPeople.js` e `components/SearchFilterSheet/`
- [ ] T041 [US3] Conferir tela por tela com os frames CHAT 33.05, 33.06, 33.08 e 33.09 e registrar o resultado na descrição do PR; o filtro "fixadas ou favoritas" e o destaque da palavra dependem da PO

**Ponto de verificação**: as três histórias funcionam sozinhas

---

## Fase 6: Acabamento e assuntos transversais

- [ ] T042 [P] Documentar a rotina de preenchimento e o mock em `services/chat-api/README.md` e `apps/mobile/README.md`
- [ ] T043 Passar o `x-sura-status` de `searchMessages` e `listSearchPeople` para `IMPLEMENTADO` e conferir a versão do contrato contra a `dev`; resolver os conflitos de cabeçalho com as SPEC-029 e SPEC-030 no segundo merge
- [ ] T044 [P] Conferir que a legenda de anexo (SPEC-029) e a resposta em thread (SPEC-030) gravam `search_text` pelo mesmo `search_document`, quando essas specs entrarem
- [ ] T045 [P] Rodar `ruff` e `pytest` do `chat-api` e as verificações do aplicativo (`apps/mobile/AGENTS.md`)
- [ ] T046 Validar o [quickstart.md](quickstart.md) de ponta a ponta

---

## Dependências e ordem de execução

- **Preparação → Base**: a Base bloqueia as histórias.
- **US1 e US2 (P1)**: depois da Base; o teste de segurança por período (T024) vem **antes** de qualquer filtro (T038).
- **US3 (P2)**: depende da consulta da US1 e do alcance da US2.
- **Acabamento**: depois das histórias desejadas.
- Dentro de cada história: testes primeiro (devem falhar), domínio, repositório, casos de uso, rotas, aplicativo e a conferência com o Figma.

## Paralelismo

- Preparação: T002 e T003. Base: T006, T007, T008 e T011 depois de T004. US1: T012 e T018 e T021.

## Estratégia de implementação

**MVP**: Preparação, Base e as histórias 1 e 2 juntas (a busca só sai com o alcance seguro); depois os filtros.

## Observações

- O Figma é conferido pelo MCP antes de escrever cada tela (T023, T032, T041); o que o frame não desenha, como a porta de entrada da busca, não é preenchido por escolha de quem implementa.
- Dúvida durante a implementação vai ao Tech Lead como proposta de ajuste do `plan.md`.
