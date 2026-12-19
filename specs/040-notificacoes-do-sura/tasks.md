---

description: "Lista de tarefas para implementar a SPEC-040 — Notificações do SURA"
---

# Tarefas: Notificações do SURA

**Entrada**: documentos de desenho em `specs/040-notificacoes-do-sura/`

**Tarefa no Suricato**: SPEC-040 — Notificações do SURA. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (D1 a D20), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md) e o [Contrato OpenAPI de Notificações](../../docs/04-contratos/openapi/notificacoes.openapi.yaml).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado. Os casos completos de cada cenário estão em [contracts/README.md](contracts/README.md), seção "Casos de teste por cenário"; a tarefa de teste cobre todos os casos da linha do cenário que ela cita.

**Organização**: por história de usuário. Dentro de cada fase, o que começa já na `dev` vem antes do que espera outro PR.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência de tarefa aberta)
- **[História]**: US1 a US5, do spec.md
- **Espera #NNN**: só começa depois do merge desse PR na `dev`, trazido para esta branch por merge
- **Espera D19-X**: só começa depois da resposta ao ponto X da [pesquisa, D19](research.md#d19-o-que-não-está-decidido) (DEC-115: A é a q1, B a q2, C a q3, D a q4 e E a q5)
- Os caminhos são relativos à raiz do repositório

## Convenções desta spec

- **Serviço novo**: `services/notifications-api/`, pacote `notifications_api`, porta 8060, banco `sura_notificacoes`, identificador `notificacoes`, variáveis `NOTIFICATIONS_*` (D1).
- **Serviço de referência**: `services/tasks-api/`. Copie e adapte; não importe código de outro serviço.
- **Idioma**: mensagens, comentários e logs em português do Brasil; identificadores de código em inglês.
- **Testes de integração** do serviço usam PostgreSQL pela variável `NOTIFICATIONS_TEST_POSTGRES_URL` e são pulados sem ela. Na entrega, não podem aparecer como pulados.
- **Aplicativo**: leia antes `apps/mobile/AGENTS.md` e a documentação do Expo 58. Abra o frame no Figma antes do código da tela.
- **Textos**: os de aviso vêm de [data-model.md, Catálogo](data-model.md#catálogo-domínio-sem-tabela); os de tela, dos frames.

---

## Fase 1: Preparação (esqueleto do `notifications-api`)

**Objetivo**: o serviço sobe, responde à verificação de saúde e tem os testes no CI, sem regra de negócio.

- [X] T001 Criar `services/notifications-api/pyproject.toml` a partir de `services/tasks-api/pyproject.toml` (nome `sura-notifications-api`, pacote `notifications_api`), com `httpx[http2]` no lugar de `httpx` (D8), e as pastas `src/notifications_api/` e `tests/unit`, `tests/contract`, `tests/integration` e `tests/support`
- [X] T002 [P] Criar `services/notifications-api/src/notifications_api/settings.py`, com teste em `services/notifications-api/tests/unit/test_settings.py`: `DATABASE_URL`, `AUTH_API_BASE_URL`, `USERS_API_BASE_URL`, tempos limite, ambiente, e os prazos de D4, D9 e D15 (reserva de 60 s, espera de 5 s a 5 min, corte do push em 15 min, aparelho em 7 dias, guarda de 30 dias), mais as credenciais do FCM e do APNs, vazias por padrão
- [X] T003 [P] Copiar de `services/tasks-api/src/tasks_api/infrastructure/` para `services/notifications-api/src/notifications_api/infrastructure/`: `json_logging.py`, `clients/circuit_breaker.py`, `clients/dependency_failure_log.py`, `clients/internal_http.py` e `clients/service_token.py`, com os testes unitários correspondentes em `services/notifications-api/tests/unit/`
- [X] T004 [P] Criar `services/notifications-api/alembic.ini`, `services/notifications-api/alembic/env.py` e `services/notifications-api/src/notifications_api/infrastructure/database/base.py` e `session.py`, no modelo do `tasks-api`
- [X] T005 Criar `services/notifications-api/src/notifications_api/main.py` e `services/notifications-api/src/notifications_api/api/errors.py` (prefixo `/api/v1`, `X-Correlation-ID`, envelope do `sura-common`, 400 do ADR-011 e `/health`), com teste em `services/notifications-api/tests/contract/test_health_contract.py` (depende de T001 a T003)
- [X] T006 [P] Criar `infra/docker/notifications-api.Dockerfile` a partir de `infra/docker/tasks-api.Dockerfile`, com a porta 8060
- [X] T007 Acrescentar `notificacoes` a `SERVICOS` em `infra/compose/postgres/init/01-bancos-por-servico.sh`, `NOTIFICACOES_DB_PASSWORD` e as variáveis do serviço em `infra/compose/.env.example`, e o serviço `notifications-api` (migração ao subir e verificação de saúde) em `infra/compose/docker-compose.yml` (depende de T006)
- [X] T008 [P] Acrescentar a `infra/compose/gateway/nginx.conf` o 404 de `/api/v1/notifications/events`, **antes** da rota `/api/v1/notifications`, que aponta para `notifications-api:8060` (ADR-031)
- [X] T009 [P] Acrescentar o simulador `mock-notificacoes` (Prism) a `infra/compose/docker-compose.yml` e o proxy na porta 8672 a `infra/compose/mocks/toxiproxy.json` (ADR-021)
- [X] T010 [P] Acrescentar a `.github/workflows/ci.yml` o filtro `notifications_api` e o job de lint e testes, no modelo do `chat-api` (PostgreSQL de serviço e `NOTIFICATIONS_TEST_POSTGRES_URL`), com `docs/04-contratos/openapi/` entre os caminhos do filtro
- [X] T011 [P] Criar `services/notifications-api/README.md` e acrescentar o serviço às tabelas de portas, mocks, dependências e gateway do `README.md` da raiz, com o comando que cria o banco em quem já tem o volume

**Ponto de verificação**: o serviço sobe no Compose, `/health` responde, e o job do CI roda.

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: banco, catálogo, publicação e identidade, que todas as histórias usam.

**CRÍTICO**: nenhuma história começa antes desta fase. T012 e T013 são as primeiras, porque os contratos desta branch já trazem `notificacoes`. Os testes dos dois serviços usam uma cópia da lista e não acusam a diferença sozinhos: a cópia muda na mesma tarefa.

### Identificador do serviço (ADR-031)

- [X] T012 [P] Acrescentar `notificacoes` a `REGISTERED_SERVICES` em `services/auth-api/src/auth_api/domain/service_client.py`, com o caso em `services/auth-api/tests/unit/test_ServiceClientDomain.py`
- [X] T013 [P] Aceitar o consumidor `notificacoes` em `lookupUserDirectory`, e só nela, em `services/users-api/src/users_api/api/internal_auth.py`, com o caso em `services/users-api/tests/contract/test_internal_service_auth_contract.py`

### Banco

- [X] T014 Criar os modelos em `services/notifications-api/src/notifications_api/infrastructure/database/models.py`, conforme as definições de `data-model.md`:
  - `notification_events.id`, `notification_events.module`, `notification_events.event_key`, `notification_events.type`, `notification_events.occurred_at`, `notification_events.payload`, `notification_events.attempts`, `notification_events.next_attempt_at`, `notification_events.lease_until`, `notification_events.received_at` e `notification_events.processed_at`;
  - `notifications.id`, `notifications.event_id`, `notifications.recipient_id`, `notifications.module`, `notifications.type`, `notifications.item_id`, `notifications.group_key`, `notifications.title`, `notifications.summary`, `notifications.actor_id`, `notifications.actor_name`, `notifications.target_screen`, `notifications.target_params`, `notifications.occurred_at`, `notifications.read_at` e `notifications.created_at`;
  - `push_devices.id`, `push_devices.device_key`, `push_devices.user_id`, `push_devices.platform`, `push_devices.push_token`, `push_devices.push_token_hash`, `push_devices.registered_at` e `push_devices.expires_at`
- [X] T015 Criar a migração `services/notifications-api/alembic/versions/20261214_notif001a_create_notifications.py`, com as três tabelas, o `check` de `notification_events.payload` e todos os índices e unicidades de `data-model.md` (depende de T014)
- [X] T016 [P] Testar a migração em `services/notifications-api/tests/unit/test_alembic_migrations.py` (uma cabeça só e `downgrade`) e as restrições em `services/notifications-api/tests/integration/test_database_constraints.py` (evento repetido, aviso repetido, `payload` nulo só quando processado, aparelho e token únicos) (depende de T015)

### Catálogo

- [X] T017 [P] Escrever `services/notifications-api/tests/unit/test_catalog.py`, parametrizado por todas as entradas: textos dos quatro tipos iguais aos de `data-model.md`; push sem nenhum valor de `params` fora de `push_params` (SC-003; cenários 3.2 e 4.3); destino só com identificadores; parâmetro obrigatório ausente ou desconhecido recusado; resumo sem `propertyName`
- [X] T018 Criar `services/notifications-api/src/notifications_api/domain/catalog.py` (D6), com os quatro tipos, o módulo de cada consumidor e o texto agrupado de convites e de arquivos (40.09). O resumo do convite nasce só com o motivo `sector_inactivated`; os outros são da T088. Até lá, o evento com outro motivo é aceito, e o resumo termina em "foi cancelado.", sem a causa (depende de T017)
- [X] T019 [P] Criar `services/notifications-api/tests/contract/test_catalog_contract.py`: tipos, módulos, telas e parâmetros do catálogo iguais aos do contrato oficial (FR-003)

### Identidade, portas e repositórios

- [X] T020 [P] Criar as portas em `services/notifications-api/src/notifications_api/application/ports/`: `repositories.py` (eventos, avisos, aparelhos e unidade de trabalho), `user_directory.py`, `identity.py` e `push_sender.py`
- [X] T021 [P] Criar a identidade das operações públicas em `services/notifications-api/src/notifications_api/infrastructure/clients/auth_api_identity.py` e `services/notifications-api/src/notifications_api/api/dependencies.py`, no modelo de `auth_api_permission_resolver.py` do `tasks-api`, sem exigir permissão (D2): 401 sem token, 403 `AUTH_PASSWORD_CHANGE_REQUIRED` e 503 com a Auth API fora. Teste em `services/notifications-api/tests/contract/test_identity_contract.py`, com uma rota de apoio; cada teste de contrato das operações públicas (T038, T060, T062 e T064) repete o 401, o 403 e o 503
- [X] T022 [P] Criar `services/notifications-api/src/notifications_api/api/internal_auth.py`, no modelo do `users-api`, com a lista de consumidores de `publishNotifications`, e o teste em `services/notifications-api/tests/contract/test_internal_service_auth_contract.py` (401, 403 e lista igual à do contrato)
- [X] T023 [P] Criar o cliente de `lookupUserDirectory` em `services/notifications-api/src/notifications_api/infrastructure/clients/users_api_directory.py` (lotes de 100; devolve nome e situação; falha vira erro de dependência), com teste em `services/notifications-api/tests/unit/test_users_api_directory.py`
- [X] T024 Criar os repositórios em `services/notifications-api/src/notifications_api/infrastructure/`: `postgres_event_repository.py` (gravação sem repetir, reserva com `FOR UPDATE SKIP LOCKED`, devolução e conclusão), `postgres_notification_repository.py`, `postgres_push_device_repository.py` e `postgres_unit_of_work.py` (depende de T015 e T020)
- [X] T025 Criar o apoio dos testes em `services/notifications-api/tests/support/`: `notifications_app.py`, `notifications_database.py` e `stubs.py` (diretório, identidade, relógio e **dois tipos de teste**, um de `chat` fora da central e um de `tasks` dentro dela, registrados só nos testes)
- [X] T026 [P] Criar `services/notifications-api/tests/contract/test_contract_coverage.py`, no modelo do `tasks-api`: toda operação do contrato tem rota com o mesmo `operationId`, e nenhuma rota fora dele existe. Falha até o fim da história 2

### Publicação

- [X] T027 [P] Escrever `services/notifications-api/tests/contract/test_publish_notifications_contract.py` (202 `accepted` e `duplicate`, 400 com `details.field` sem gravar nada, tipo de outro módulo, `pendingCount` só em tipo fora da central, data no futuro, limites de 100 eventos e 500 destinatários) e `services/notifications-api/tests/integration/test_publish_idempotency.py` (dois pedidos iguais ao mesmo tempo gravam um evento)
- [X] T028 Implementar `publishNotifications`: `services/notifications-api/src/notifications_api/application/publish_notifications.py`, `services/notifications-api/src/notifications_api/api/schemas.py` e `services/notifications-api/src/notifications_api/api/routes/events.py` (D3; depende de T018, T022, T024 e T027)
- [X] T029 [P] Escrever `packages/python/sura-common/tests/unit/notifications/test_publisher.py`: lote de até 100 eventos; 202 devolve os aceitos; 400 num lote isola o evento inválido, reenviando um a um; 400 e 403 de um evento só são definitivos; 401, 5xx e tempo esgotado são temporários; o erro não traz `params`
- [X] T030 Criar o cliente em `packages/python/sura-common/src/sura_common/notifications/` (`NotificationEvent`, `NotificationPublisher` e o resultado por evento), com a chamada HTTP e o token injetados, e descrevê-lo em `packages/python/sura-common/README.md` (D3; depende de T029)

### Aplicativo

- [X] T031 [P] Criar a fachada em `apps/mobile/src/services/notifications/` (`notifications-service.js`, `.api.js` e `.mock.js`, pelo `selectServiceImplementation`) e os dados de `apps/mobile/src/services/mocks/fixtures/notifications-fixtures.js`, para as sete operações públicas, com teste em `apps/mobile/src/services/__tests__/notifications-service.test.js`

**Ponto de verificação**: um aviso publicado fica gravado uma vez só, e os testes de contrato do `auth-api`, do `users-api` e do catálogo passam.

---

## Fase 3: História de usuário 1 - Todo aviso segue as mesmas regras (Prioridade: P1) MVP

**Objetivo**: o aviso publicado por qualquer módulo chega ao celular com as mesmas regras, e o toque abre o item.

**Teste independente**: publicar um aviso de cada módulo, com os tipos desta spec e os dois tipos de teste, e conferir no emissor simulado o conteúdo, os destinatários descartados e o agrupamento.

### Testes da história de usuário 1

- [X] T032 [P] [US1] Cenário 1.1: um push por aparelho, com título e texto do catálogo e o autor quando houver, para cada tipo e para os dois tipos de teste, em `services/notifications-api/tests/integration/test_dispatch_push.py`
- [X] T033 [P] [US1] Cenário 1.2: toque com sessão, sem sessão (abre depois do login), com outra pessoa no aparelho, destino desconhecido e item que responde 404 ou 403 (abre o 40.10), em `apps/mobile/src/services/notifications/__tests__/notification-response.test.js`
- [X] T034 [P] [US1] Cenários 1.3 e 1.4: inativado sem aviso, sem push e com os aparelhos apagados; registro vencido e removido não recebem; autor descartado e os outros recebem, em `services/notifications-api/tests/integration/test_dispatch_recipients.py`
- [X] T035 [P] [US1] Cenário 1.5: sem permissão, não registra e apaga o registro; o 40.11 aparece no Chat, entre as abas e a lista, e o botão abre os ajustes; some quando a permissão volta; nada na web, em `apps/mobile/src/features/notifications/__tests__/notifications-off-notice.test.js`
- [X] T036 [P] [US1] Cenário 1.6: chave do cartão igual no grupo, som só no primeiro, quantidade a partir do segundo, grupos diferentes separados, `pendingCount` no tipo fora da central e chave de até 64 bytes no iPhone, em `services/notifications-api/tests/unit/test_push_grouping.py` e `services/notifications-api/tests/integration/test_dispatch_push.py`
- [X] T037 [P] [US1] Robustez do despacho (D4): Usuários fora mantém o evento; dois despachantes não repetem; reserva vencida volta; `payload` apagado ao concluir; evento com mais de 15 minutos vai à central sem push; falha do push não desfaz o aviso, em `services/notifications-api/tests/integration/test_dispatch_resilience.py`
- [X] T038 [P] [US1] Contrato de `registerPushDevice` e `removePushDevice` em `services/notifications-api/tests/contract/test_push_device_contract.py`, e a substituição por aparelho e por token, a renovação e a remoção só do próprio em `services/notifications-api/tests/integration/test_push_devices.py`
- [X] T039 [P] [US1] Emissores com `httpx.MockTransport` (pedidos ao FCM e ao APNs, JWT com chave de teste, canal, `tag`, `apns-collapse-id`, `thread-id`, expiração de 24 horas, até 2 repetições em 429 e 5xx, token recusado, plataforma sem credencial) em `services/notifications-api/tests/unit/test_push_senders.py`
- [X] T040 [P] [US1] Logs sem token completo, `deviceIdentifier`, nome, e-mail, título nem texto, em `services/notifications-api/tests/unit/test_notification_logging.py`
- [X] T041 [P] [US1] Registro no aplicativo: depois do login, na volta ao primeiro plano e na troca do token; nada na web nem sem configuração do FCM; remoção antes do logout, sem bloqueá-lo, em `apps/mobile/src/services/notifications/__tests__/push-registration.test.js`
- [X] T042 [P] [US1] Primeiro plano (D12): o push do item aberto não aparece e marca o aviso como lido; o de outro item aparece, em `apps/mobile/src/services/notifications/__tests__/notification-handler.test.js`

### Implementação da história de usuário 1 — servidor

- [X] T043 [P] [US1] Criar `services/notifications-api/src/notifications_api/domain/notification.py` (grupo e chave do cartão) e `services/notifications-api/src/notifications_api/domain/push.py` (mensagem e resultado do envio), conforme D7 e `data-model.md`, "Conteúdo do push"
- [X] T044 [US1] Implementar o despacho em `services/notifications-api/src/notifications_api/application/dispatch_notifications.py` (D4, D5 e D7; depende de T023, T024 e T043)
- [X] T045 [US1] Ligar o despacho imediato depois do 202 em `services/notifications-api/src/notifications_api/api/routes/events.py` e criar a passagem `services/notifications-api/src/notifications_api/jobs/dispatch_pending.py`, com o laço `notifications-dispatch` de 30 segundos em `infra/compose/docker-compose.yml` (depende de T044)
- [X] T046 [P] [US1] Criar o registro do aparelho em `services/notifications-api/src/notifications_api/application/push_devices.py` e as rotas em `services/notifications-api/src/notifications_api/api/routes/push_devices.py` (D9)
- [X] T047 [P] [US1] Criar o emissor simulado em `services/notifications-api/src/notifications_api/infrastructure/push/fake_sender.py`
- [X] T048 [P] [US1] Criar o emissor do FCM em `services/notifications-api/src/notifications_api/infrastructure/push/fcm_sender.py` (HTTP v1, JWT RS256 com `cryptography`)
- [X] T049 [P] [US1] Criar o emissor do APNs em `services/notifications-api/src/notifications_api/infrastructure/push/apns_sender.py` (HTTP/2, JWT ES256)
- [X] T050 [US1] Criar a escolha do emissor por plataforma e ambiente em `services/notifications-api/src/notifications_api/infrastructure/push/routing_sender.py` e ligá-la em `services/notifications-api/src/notifications_api/api/dependencies.py` (D8; depende de T047 a T049)

### Implementação da história de usuário 1 — aplicativo

- [X] T051 [US1] Instalar `expo-notifications` na versão do SDK 58 em `apps/mobile/package.json` e configurar o plugin em `apps/mobile/app.json`, sem arquivo de credencial no repositório
- [X] T052 [US1] Criar `apps/mobile/src/services/notifications/push-registration.js` (permissão pedida uma vez, token nativo, registro e remoção) e ligá-lo ao login e ao logout em `apps/mobile/src/providers/AuthProvider.jsx` (D9 e D14; depende de T031 e T051)
- [X] T053 [P] [US1] Criar `apps/mobile/src/services/notifications/notification-channels.js` (canais com e sem som) e `apps/mobile/src/services/notifications/notification-handler.js`, com o registro dos itens abertos (D7 e D12; depende de T051)
- [X] T054 [US1] Criar `apps/mobile/src/services/notifications/notification-targets.js`, com uma entrada por tela (confere o item no serviço do módulo e devolve a rota), e `apps/mobile/src/services/notifications/notification-response.js`, com o destino pendente até o login, ligado em `apps/mobile/src/app/_layout.jsx`. Entradas desta tarefa: `file`, para `/files/[id]`, e `notificationCenter`. Sem conexão, abre a tela do item, que já trata esse estado (FR-008; depende de T051 e T055)
- [X] T055 [P] [US1] Criar a tela do NOTIF 40.10 em `apps/mobile/src/app/notifications/unavailable.jsx` e `apps/mobile/src/features/notifications/components/UnavailableItem/index.jsx`
- [X] T056 [US1] Criar o aviso do NOTIF 40.11 em `apps/mobile/src/features/notifications/components/NotificationsOffNotice/index.jsx` e mostrá-lo em `apps/mobile/src/app/chat/index.jsx` (D14; depende de T052)
- [x] T057 [US1] Mostrar o aviso do NOTIF 40.11 nas outras telas que a resposta definir, em `apps/mobile/src/app/home.jsx` ou na tela decidida, com teste em `apps/mobile/src/features/notifications/__tests__/notifications-off-notice.test.js`. **Espera D19-C**
- [x] T058 [US1] Ajustar o destino do push agrupado em `services/notifications-api/src/notifications_api/domain/catalog.py`, com o caso em `services/notifications-api/tests/unit/test_catalog.py`. **Espera D19-B**
- [X] T059 [US1] Conferência com o Figma: abrir pelo MCP os NOTIF 40.08, 40.09, 40.10 e 40.11 e comparar com `apps/mobile/src/features/notifications/` e com os textos de `services/notifications-api/src/notifications_api/domain/catalog.py`. Resultado, tela por tela, na descrição do PR

**Ponto de verificação**: um aviso publicado aparece no emissor simulado com as regras da história, e o toque abre o item ou o 40.10.

---

## Fase 4: História de usuário 2 - Central de notificações (Prioridade: P1)

**Objetivo**: o sino mostra quantos avisos não lidos há, e a central os lista, abre e marca como lidos em todos os aparelhos.

**Teste independente**: publicar três avisos de módulos diferentes, conferir o 3 no sino e a ordem, abrir um e conferir o 2 neste aparelho e em outro.

### Testes da história de usuário 2

- [X] T060 [P] [US2] Cenário 2.1, servidor: contrato de `getNotificationUnreadSummary` e de `listUnreadNotificationItems`, com avisos e itens contados por módulo, em `services/notifications-api/tests/contract/test_unread_contract.py`
- [X] T061 [P] [US2] Cenário 2.1, aplicativo: sino com número, "99+" e sem contador, com o total lido pelo leitor de tela, em `apps/mobile/src/components/layout/__tests__/notification-bell.test.js`
- [X] T062 [P] [US2] Cenários 2.2 e 2.6, servidor: ordem, cursor com avisos na mesma hora, aviso novo durante a leitura, lista vazia e aviso de outra pessoa fora, em `services/notifications-api/tests/contract/test_list_notifications_contract.py` e `services/notifications-api/tests/integration/test_notification_center.py`
- [X] T063 [P] [US2] Cenários 2.2, 2.6 e 2.7, aplicativo: linha com os campos do 40.03, grupos HOJE e ONTEM, tipo desconhecido com título e resumo recebidos, 40.04, 40.05, 40.06 com a lista já carregada, 40.07 sem nada carregado, "Tentar de novo" e atualização ao reconectar, em `apps/mobile/src/features/notifications/__tests__/notification-center.test.js`
- [X] T064 [P] [US2] Cenários 2.3, 2.4 e 2.5, servidor: marcar por aviso e por item, repetir sem mudar `read_at`, ignorar o de outra pessoa, marcar todos só do próprio e contador do módulo igual ao da central, em `services/notifications-api/tests/integration/test_mark_as_read.py` e `services/notifications-api/tests/contract/test_mark_as_read_contract.py`
- [X] T065 [P] [US2] Cenários 2.3, 2.4 e 2.8, aplicativo: tocar abre o item, marca como lido e diminui o sino; "Marcar todos como lidos" zera; item indisponível abre o 40.10 e volta à central, em `apps/mobile/src/features/notifications/__tests__/notification-center-actions.test.js`
- [X] T066 [P] [US2] Cenário 2.5, aplicativo: `useOpenNotificationItem("tasks", [id])` marca ao abrir, ao chegar o push e ao sair; o resumo do módulo `tasks` muda junto. A tela de Minhas tarefas é conferida na SPEC-037, em `apps/mobile/src/features/notifications/__tests__/use-open-notification-item.test.js`
- [X] T067 [P] [US2] Atualização do sino (D13): ao entrar, voltar ao primeiro plano, reconectar, receber push e abrir tela principal com 30 segundos de intervalo; nenhum temporizador; logout zera, em `apps/mobile/src/providers/__tests__/notifications-provider.test.js`

### Implementação da história de usuário 2

- [X] T068 [US2] Implementar lista, resumo, itens não lidos e marcação em `services/notifications-api/src/notifications_api/application/notification_center.py` e nas consultas de `services/notifications-api/src/notifications_api/infrastructure/postgres_notification_repository.py`, sempre com o filtro de 30 dias (FR-019; D10 e D11)
- [X] T069 [US2] Criar as cinco rotas da central em `services/notifications-api/src/notifications_api/api/routes/center.py`, com os schemas em `services/notifications-api/src/notifications_api/api/schemas.py` (depende de T068; T026 passa a verde)
- [X] T070 [US2] Criar `apps/mobile/src/providers/NotificationsProvider.jsx` (resumo, última lista em memória e atualização de D13) e ligá-lo em `apps/mobile/src/app/_layout.jsx` (depende de T031 e T052)
- [X] T071 [US2] Acrescentar o sino, à esquerda do menu, em `apps/mobile/src/components/layout/AppHeader/index.jsx`, com o componente em `apps/mobile/src/features/notifications/components/NotificationBell/index.jsx` e o ícone em `apps/mobile/src/components/ui/Icon/index.jsx`, se faltar (depende de T070)
- [X] T072 [P] [US2] Criar `apps/mobile/src/features/notifications/notification-list-model.js` (grupos por dia, hora, nome e ícone do módulo, autor) com teste em `apps/mobile/src/features/notifications/__tests__/notification-list-model.test.js`
- [X] T073 [US2] Criar a central em `apps/mobile/src/app/notifications/index.jsx`, `apps/mobile/src/app/notifications/_layout.jsx` e `apps/mobile/src/features/notifications/components/NotificationList/index.jsx`, com os estados 40.03 a 40.07 e o carregamento da página seguinte (depende de T054, T070 e T072)
- [X] T074 [US2] Criar `apps/mobile/src/features/notifications/useOpenNotificationItem.js` (D11 e D12) e usá-lo no detalhe do arquivo, em `apps/mobile/src/app/files/[id]/index.jsx` (depende de T053 e T070)
- [X] T075 [US2] Conferência com o Figma: abrir pelo MCP os NOTIF 40.01 a 40.07 e comparar com o sino e a central, nas telas principais de todos os módulos. Resultado, tela por tela, na descrição do PR, com as divergências de D19

**Ponto de verificação**: com as histórias 1 e 2, qualquer módulo pode publicar. As SPEC-028 e 037 só acrescentam tipos.

---

## Fase 5: História de usuário 3 - Aviso de convite cancelado (Prioridade: P2)

**Objetivo**: quem convidou sabe que o convite foi cancelado, por quê e por quem.

**Teste independente**: convidar para um setor, inativá-lo com outra conta e conferir o push sem dados do convidado e o aviso com o e-mail, a propriedade e o motivo.

### Começa já

- [X] T076 [P] [US3] Cenários 3.2, 3.3 e 3.5, servidor: publicar `users.invitationCancelled` gera push sem e-mail, propriedade nem setor, resumo com os três e o autor, e nada para quem convidou e foi inativado, em `services/notifications-api/tests/integration/test_invitation_cancelled.py`
- [X] T077 [P] [US3] Cenário 3.4: três convites com a mesma `groupKey` geram um push "3 convites cancelados" e três avisos, numa publicação e em duas, em `services/notifications-api/tests/integration/test_invitation_cancelled.py`
- [X] T078 [P] [US3] Testar o pedido de envio do `users-api` (D3): gravado e desfeito com a transação, apagado no 202, repetido depois de falha, lote com um inválido, pedido de mais de 30 dias apagado e duas passagens simultâneas sem repetir, em `services/users-api/tests/integration/test_NotificationOutbox.py`
- [X] T079 [US3] Criar a tabela em `services/users-api/src/users_api/infrastructure/database/models.py` e a migração `services/users-api/alembic/versions/20261214_spec040a_notification_outbox.py`, conforme `data-model.md` (`notification_outbox.id`, `notification_outbox.event_key`, `notification_outbox.event`, `notification_outbox.attempts`, `notification_outbox.next_attempt_at`, `notification_outbox.last_error` e `notification_outbox.created_at`), e o repositório `services/users-api/src/users_api/infrastructure/postgres_notification_outbox.py`. A cada merge da `dev`, refazer a migração sobre a ponta atual
- [X] T080 [US3] Criar o cliente `services/users-api/src/users_api/infrastructure/clients/notifications_api_publisher.py`, sobre `sura_common.notifications`, a passagem `services/users-api/src/users_api/jobs/publish_notifications.py` e o laço `users-notifications` de 30 segundos em `infra/compose/docker-compose.yml`, com `NOTIFICATIONS_API_BASE_URL` em `services/users-api/src/users_api/settings.py` e em `infra/compose/.env.example` (depende de T030 e T079)

### Espera a SPEC-010

- [ ] T081 [US3] Acrescentar `origin.resourceName` opcional a `cancelPendingInvitations` em `docs/04-contratos/openapi/usuarios.openapi.yaml` e rodar o lint. **Espera #189**
- [ ] T082 [P] [US3] Cenário 3.1: cada um dos cinco motivos grava um pedido, com quem convidou, autor, `eventKey` e `groupKey` de D16; cancelamento desfeito ou individual não grava; retomada pela mesma chave não repete; nome da propriedade indisponível não impede, em `services/users-api/tests/integration/test_InvitationCancelledNotifications.py`. **Espera #189**
- [ ] T083 [US3] Criar `services/users-api/src/users_api/application/invitation_notifications.py` (monta o evento) e gravar o pedido na transação que confirma o cancelamento, chamada por `services/users-api/src/users_api/application/invitation_batch_cancellation.py`, com a publicação imediata depois do commit (D16; depende de T080 a T082). **Espera #189**
- [ ] T084 [P] [US3] Aceitar `origin.resourceName` na rota do `users-api`, em `services/users-api/src/users_api/api/`, e enviá-lo pelo `org-api`, em `services/org-api/src/org_api/infrastructure/clients/users_api_invitation_canceller.py` e `services/org-api/src/org_api/application/invitation_cancellation.py`, nas cinco operações, com os testes de contrato dos dois serviços (depende de T081). **Espera #189**
- [ ] T085 [P] [US3] Cenário 3.6: as cinco confirmações mostram o trecho "e quem enviou cada um será avisado", no plural e no singular, e nada muda sem convites, em `apps/mobile/src/features/properties/__tests__/`, `sectors/__tests__/`, `job-titles/__tests__/` e `links/__tests__/` de `apps/mobile/src/features/`. **Espera #189**
- [ ] T086 [US3] Repor o trecho nas confirmações em `apps/mobile/src/features/properties/property-dialogs.js`, `apps/mobile/src/features/sectors/sector-dialogs.js`, `apps/mobile/src/features/job-titles/job-title-dialogs.js` e `apps/mobile/src/features/links/link-dialogs.js` (FR-016; D16; depende de T085). **Espera #189**, com as telas da SPEC-010 prontas (T065 a T074 dela)

### Espera resposta

- [x] T087 [US3] Definir o toque no aviso de convite cancelado (cenário 3.3) em `services/notifications-api/src/notifications_api/domain/catalog.py` e, se abrir outra tela, em `apps/mobile/src/services/notifications/notification-targets.js` e no contrato, com teste em `apps/mobile/src/features/notifications/__tests__/notification-center-actions.test.js`. **Espera D19-A**
- [x] T088 [US3] Escrever os resumos dos outros quatro motivos em `services/notifications-api/src/notifications_api/domain/catalog.py`, com um caso por motivo em `services/notifications-api/tests/unit/test_catalog.py` (cenário 3.3). **Espera D19-E**
- [ ] T089 [US3] Conferência com o Figma: abrir pelo MCP as linhas de convite do NOTIF 40.03, 40.08 e 40.09 e os PROP, SET e CARG 10.01 e VINC 10.01 e 10.04, e comparar com as telas de T086 e com o aviso. Resultado na descrição do PR (depende de T086 e T087)

**Ponto de verificação**: inativar um setor com convites avisa quem convidou.

---

## Fase 6: História de usuário 4 - Aviso de arquivo liberado ou recusado (Prioridade: P2)

**Objetivo**: quem enviou sabe o resultado da verificação sem ficar na tela.

**Teste independente**: enviar um arquivo, sair da tela e conferir o push sem o nome e o aviso que abre o arquivo ou a indicação de recusado.

### Começa já

- [X] T090 [P] [US4] Cenários 4.3 e 4.5, servidor: cinco avisos do mesmo envio, publicados em momentos diferentes, geram um cartão que termina em "5 arquivos verificados / 4 liberados e 1 recusado.", um som e cinco avisos; nenhum push traz o nome do arquivo; só liberados e só recusados mostram uma quantidade, em `services/notifications-api/tests/integration/test_file_verified.py`
- [X] T091 [P] [US4] Testar o pedido de envio do `files-api`, com os casos de T078, em `services/files-api/tests/unit/test_NotificationOutbox.py`
- [X] T092 [US4] Criar a tabela em `services/files-api/src/files_api/infrastructure/database/models/` e a migração `services/files-api/alembic/versions/20261214_spec040a_notification_outbox.py`, com os campos de `data-model.md` citados em T079, e o repositório `services/files-api/src/files_api/infrastructure/repositories/postgres_notification_outbox.py`. Refazer a migração sobre a ponta da `dev` depois do #191
- [X] T093 [US4] Criar o cliente `services/files-api/src/files_api/infrastructure/clients/notifications_api_publisher.py`, a passagem `services/files-api/src/files_api/jobs/publish_notifications.py` e o laço `files-notifications` em `infra/compose/docker-compose.yml`, com a URL em `services/files-api/src/files_api/settings.py` (depende de T030 e T092)

### Espera a SPEC-001

- [X] T094 [US4] Acrescentar `uploadBatchId` opcional a `CreateFileInput` em `docs/04-contratos/openapi/arquivos.openapi.yaml` e rodar o lint. **Espera #191**
- [X] T095 [P] [US4] Cenários 4.1 e 4.2, servidor: liberado, recusado pela varredura, por prazo e por conteúdo inválido gravam um pedido na transação da mudança; foto da propriedade, anexo do Chat, exclusão e limpeza de órfãos não gravam; o motivo não vai no evento, em `services/files-api/tests/unit/test_FileNotifications.py` e `services/files-api/tests/integration/test_FileNotifications.py`. **Espera #191**
- [X] T096 [US4] Criar `services/files-api/src/files_api/application/file_notifications.py` e gravar o pedido dentro de `transition`, em `services/files-api/src/files_api/infrastructure/repositories/postgres_file_repository.py`, chamado por `services/files-api/src/files_api/application/quarantine.py`, com a publicação logo depois de cada mudança confirmada, sem esperar o fim da passagem de `services/files-api/src/files_api/jobs/verify_quarantine.py` (SC-002) (D17; depende de T093 e T095). **Espera #191**
- [X] T097 [US4] Gravar `files.upload_batch_id` (`data-model.md`, "Campos novos nos contratos dos emissores") na criação do arquivo, com migração em `services/files-api/alembic/versions/`, e usá-lo como `groupKey`; teste de contrato em `services/files-api/tests/contract/` (depende de T094). **Espera #191**
- [X] T098 [P] [US4] Cenários 4.1, 4.2 e 4.4, aplicativo: o liberado abre o arquivo; o recusado abre o ARQ 01.21 sem motivo e sem consultar o arquivo; com a tela de resultado aberta, o push não aparece e os avisos do envio ficam lidos, inclusive quando o resultado chega antes do aviso, em `apps/mobile/src/features/files/__tests__/file-notifications.test.js`. **Espera #191**
- [X] T099 [US4] Gerar o `uploadBatchId` ao confirmar o envio em `apps/mobile/src/features/files/components/FileUploadFlow/index.jsx` e mandá-lo em `apps/mobile/src/services/files/files-service.api.js` e `files-service.mock.js` (depende de T097). **Espera #191**
- [X] T100 [US4] Criar o destino `rejectedFile` em `apps/mobile/src/app/files/rejected.jsx`, com o estado ARQ 01.21 de `apps/mobile/src/features/files/components/FileUploadResult/index.jsx`, e a entrada em `apps/mobile/src/services/notifications/notification-targets.js` (depende de T054 e T098). **Espera #191**
- [X] T101 [US4] Usar `useOpenNotificationItem("files", ids)` na tela de resultado e repor "Você será avisado nas notificações quando o arquivo for liberado", em `apps/mobile/src/features/files/components/FileUploadResult/index.jsx` e `apps/mobile/src/features/files/file-upload-texts.js` (FR-016 e DEC-065 q1; depende de T074 e T098). **Espera #191**
- [X] T102 [US4] Conferência com o Figma: abrir pelo MCP as linhas de arquivo do NOTIF 40.03, 40.08 e 40.09 e os ARQ 01.19 a 01.22, e comparar com as telas de T100 e T101. Resultado na descrição do PR. **Espera #191**

**Ponto de verificação**: um envio de vários arquivos avisa quem enviou uma vez, com um aviso por arquivo.

---

## Fase 7: História de usuário 5 - Aviso de foto de perfil recusada (Prioridade: P3)

**Objetivo**: a foto recusada depois da conclusão também avisa, sem mudar o pop-up USR 17.21.

**Teste independente**: recusar a foto com o aplicativo fechado e conferir o push, o aviso e a tela que abre.

- [X] T103 [P] [US5] Cenário 5.1, servidor: foto vinculada recusada grava `profile.photoRejected`; sem vínculo ou liberada, não grava, em `services/files-api/tests/integration/test_FileNotifications.py`. **Espera #191 e #197**
- [X] T104 [US5] Acrescentar a foto a `services/files-api/src/files_api/application/file_notifications.py`, com a consulta do vínculo na mesma transação (D18; depende de T096 e T103). **Espera #191 e #197**
- [X] T105 [P] [US5] Cenários 5.1 e 5.2, aplicativo: o toque abre o envio de nova foto; abrir pela central não grava a marca do pop-up, que aparece uma vez por foto; a foto já trocada abre o 40.10, em `apps/mobile/src/features/first-access/__tests__/rejected-photo-notification.test.js`. **Espera #197**
- [X] T106 [US5] Criar o destino `profilePhoto` em `apps/mobile/src/services/notifications/notification-targets.js`, que abre o envio de nova foto de `apps/mobile/src/features/first-access/components/RejectedPhotoNotice/index.jsx` (depende de T054 e T105). **Espera #197**
- [X] T107 [US5] Conferência com o Figma: abrir pelo MCP a linha da foto do NOTIF 40.03 e do 40.08 e o USR 17.21, e comparar com `apps/mobile/src/features/first-access/components/RejectedPhotoNotice/index.jsx` aberto pelo aviso. Resultado na descrição do PR. **Espera #197**

**Ponto de verificação**: todas as histórias funcionam de forma independente.

---

## Fase 8: Acabamento e assuntos transversais

- [X] T108 [P] Testar a guarda (FR-019; D15): aviso de 31 dias fora da lista e do contador antes da rotina; a rotina apaga avisos, eventos e aparelhos vencidos e mantém os de 29 dias, em `services/notifications-api/tests/integration/test_purge_expired.py`
- [X] T109 Criar a rotina diária `services/notifications-api/src/notifications_api/jobs/purge_expired.py`, com resumo em JSON, e descrever o agendamento em `services/notifications-api/README.md` (depende de T108)
- [X] T110 [P] Testar que um tipo novo entra só com a entrada no catálogo e a publicação, com os tipos de teste de T025 da publicação ao push e à central (SC-005), em `services/notifications-api/tests/integration/test_new_type.py`
- [X] T111 [P] Testar que só `services/notifications-api/` cita os endereços do FCM e do APNs ou guarda token de push, que o serviço não trata silêncio nem chama o Chat, e que não há rota nem tela para desligar tipos de aviso (FR-001, FR-017, FR-018 e SC-001), em `services/notifications-api/tests/unit/test_single_channel.py`
- [x] T112 [P] Atualizar a documentação do aplicativo em `apps/mobile/docs/architecture.md`, `api-contract.md`, `mocks.md`, `security-and-data.md` e `product-status.md`, e os README de `services/users-api/`, `services/files-api/` e `services/org-api/`
- [X] T113 Passar as operações a `IMPLEMENTADO` em `docs/04-contratos/openapi/notificacoes.openapi.yaml` e nos acréscimos de Usuários e Arquivos, e rodar o lint do Redocly
- [x] T114 Rodar as verificações da seção 1 do [quickstart.md](quickstart.md) e os roteiros das seções 2 a 4, com o resultado na descrição do PR
- [x] T115 Medir o SC-002 pela seção 5 do [quickstart.md](quickstart.md), até o emissor simulado, e registrar no PR
- [ ] T116 Verificação manual em aparelho Android e iPhone com *development build*: push com o aplicativo fechado, cartão agrupado, som único e toque (cenários 1.1, 1.2 e 1.6), com o resultado na descrição do PR e os passos em `apps/mobile/docs/testing.md`. **Espera as contas do FCM e do APNs (`PENDENTE`)**. Se elas não chegarem antes da homologação, vira spec de continuação, com aprovação do PO

---

## Dependências e ordem de execução

### Entre fases

- **Preparação (Fase 1)**: começa já.
- **Base (Fase 2)**: depende da Preparação, menos T012, T013, T029, T030 e T031, que começam já. Bloqueia as histórias.
- **Histórias 1 e 2 (P1)**: dependem só da Base. A 2 usa o provedor, o destino do toque e o tratador da 1 (T052 a T054).
- **Histórias 3 e 4 (P2)**: a parte "Começa já" depende de T028, T030 e T044; o resto, do PR indicado.
- **História 5 (P3)**: depende de T096, da história 4.
- **Acabamento**: T108 a T111 dependem das histórias 1 e 2; T112 a T115, de todas.

### O que espera o quê

| Espera | Tarefas |
| --- | --- |
| #189 (SPEC-010) | T081 a T086 e, por depender de T086, T089 |
| #191 (SPEC-001) | T094 a T104 |
| #197 (SPEC-017) | T103 a T107 |
| D19-A | T087 e, por depender dela, T089 |
| D19-B | T058 |
| D19-C | T057 |
| D19-E | T088 |
| Contas do FCM e do APNs | T116 |

Os pontos D19 não são preenchidos por suposição: T057, T058, T087 e T088 não começam sem a resposta da UX/UI ou do PO, registrada no Suricato.

D19-D não tem tarefa: se a resposta for incluir o aviso do acesso de emergência nesta spec, o Tech Lead acrescenta o tipo e o emissor.

T113 e T114 fecham o PR e, por isso, só terminam depois de todas. O merge da spec também espera o PR dos ADRs (`docs/SPEC-040-adr-do-servico-de-notificacoes`).

### Dentro de cada história

Testes antes da implementação; domínio, casos de uso e rotas, nesta ordem; o aplicativo pode seguir em paralelo, no modo mock.

## Cobertura dos requisitos

| Requisito | Tarefas |
| --- | --- |
| FR-001 | T027 a T030, T083, T096, T111 |
| FR-002 | Sem código: cada módulo decide quando avisar e quem recebe (D20); T025 prova com tipos de teste |
| FR-003 | T017 a T019 |
| FR-004 | T032, T042, T044, T045 |
| FR-005 e FR-006 | T034, T044 |
| FR-007 | T017, T018, T040 |
| FR-008 | T033, T054, T055 |
| FR-009 | T036, T043, T053 |
| FR-010 e FR-011 | T060 a T065, T068 a T073 |
| FR-012 | T064 a T066, T074 |
| FR-013 | T076, T077, T082 a T084, T088 |
| FR-014 | T090, T095, T096 |
| FR-015 | T103 a T106 |
| FR-016 | T085, T086, T101 |
| FR-017 e FR-018 | T111 |
| FR-019 | T068, T108, T109 |
| SC-001, SC-003 e SC-005 | T111, T017 e T110 |
| SC-002 | T045, T115 |
| SC-004 | T064, T065 |

## Paralelismo

Com duas pessoas, depois da Base: uma no servidor (T043 a T050, depois T068 e T069) e outra no aplicativo (T051 a T056, depois T070 a T074), no modo mock.

```text
Base:       T012, T013, T017, T020, T021, T022, T023, T029 e T031
História 1: T032 a T042 (testes), depois T046, T047, T048, T049 e T055
História 2: T060 a T067 (testes) e T072
Emissores:  T076 a T078, T090 e T091
```

## Estratégia

1. **Primeiro fluxo de ponta a ponta:** Fases 1 e 2, e as histórias 1 e 2 com o emissor simulado. É o MVP e o que as SPEC-028 e 037 precisam para consumir o serviço.
2. **Emissores:** a parte "Começa já" das histórias 3 e 4.
3. **A cada merge** do #189, do #191 e do #197: trazer a `dev`, refazer as migrações sobre a ponta e executar as tarefas marcadas.
4. **Se um deles atrasar:** o PO decide se a história correspondente vai para uma spec de continuação, para o restante receber merge.
