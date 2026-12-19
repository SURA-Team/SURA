# notifications-api — Serviço de Notificações

Serviço de Notificações do SURA, criado pela [SPEC-040 — Notificações do SURA](../../specs/040-notificacoes-do-sura/spec.md). Recebe dos módulos os eventos que geram aviso, monta a central de cada colaborador e envia o push, e expõe o [Contrato OpenAPI de Notificações](../../docs/04-contratos/openapi/notificacoes.openapi.yaml). As decisões técnicas estão no [plano da SPEC-040](../../specs/040-notificacoes-do-sura/plan.md), na [pesquisa](../../specs/040-notificacoes-do-sura/research.md) e no [modelo de dados](../../specs/040-notificacoes-do-sura/data-model.md).

Este README descreve só como o código funciona e como trabalhar nele.

## Situação

Entregues a base e a parte do servidor das histórias 1 e 2 (Fases 1 a 4 do [`tasks.md`](../../specs/040-notificacoes-do-sura/tasks.md)): o banco, o catálogo de tipos, a publicação interna `publishNotifications`, o despacho (central e push), o registro do aparelho e as cinco operações da central. Da Fase 8, já estão a rotina diária de guarda e os testes de tipo novo e de canal único.

A [SPEC-037 — Prazos e avisos](../../specs/037-prazos-e-avisos/spec.md) acrescentou ao catálogo os oito tipos do módulo `tasks`, sem `params`: cinco avisos de mudança, agrupados por item, e três de prazo (`dueEve`, `dueToday` e `taskOverdue`), agrupados pelo `groupKey` do tipo e do horário. O toque no aviso de tarefa abre a tela `taskDetail`, com o `taskId`; o push agrupado abre a central.

## Camadas

```text
src/notifications_api/
|-- api/             dependências (autenticação, token de serviço, correlação), erros, validação estrita e rotas
|-- application/     casos de uso e portas (identidade, diretório de Usuários, push, repositórios)
|-- domain/          catálogo de tipos (título, resumo, push, destino e agrupamento), sem banco nem HTTP
|-- infrastructure/  modelos SQLAlchemy, repositórios PostgreSQL e clientes HTTP
|-- jobs/            passagem do despacho (dispatch_pending) e rotina diária de guarda (purge_expired)
`-- main.py
```

- O banco é o `sura_notificacoes`, com migrações em `alembic/`: `notification_events` (a caixa de entrada dos eventos), `notifications` (a central) e `push_devices`.
- Cada tipo de aviso fica no catálogo do código (`domain/catalog.py`): o módulo dono, os parâmetros aceitos, o título, o resumo, o push e o destino do toque. Um tipo novo entra no catálogo e no contrato, na mesma spec.
- A publicação aceita só os tipos do módulo de quem chama (`usuarios`, `arquivos`, `chat` e `gerenciamento-de-tarefas`), com o token de serviço do ADR-031. Em `local` e `test`, o token é dispensado e o módulo não é conferido. O gateway responde 404 para `/api/v1/notifications/events`.
- O pedido repetido com a mesma chave (`eventKey`) não grava de novo: a resposta diz `duplicate`. O lote é tudo ou nada: um evento inválido recusa o pedido inteiro com 400.
- O serviço não guarda nome nem situação dos colaboradores: busca-os em Usuários (`lookupUserDirectory`, em lotes de 100). O access token é validado pela Auth API, em `getCurrentUserPermissions`.
- Os clientes HTTP (`infrastructure/clients/`) têm timeout, retentativa só de leitura, circuit breaker por serviço e propagam `X-Correlation-ID`. Com `SERVICE_CLIENT_SECRET`, enviam o token de serviço, um por destino.
- Depois do 202, o despacho dos eventos aceitos começa em segundo plano no próprio processo: confere em Usuários quem recebe, descarta o inativado (e apaga os aparelhos dele), o desconhecido e o autor, grava os avisos e apaga os dados do evento numa transação, e então envia um push por destinatário e grupo. O laço `notifications-dispatch` do Compose roda `python -m notifications_api.jobs.dispatch_pending` a cada `NOTIFICATIONS_DISPATCH_INTERVAL_SECONDS` e pega o que sobrou (Usuários fora, reserva vencida).
- A central mostra só os avisos dos últimos `NOTIFICATIONS_RETENTION_DAYS` dias, mesmo que a rotina de guarda atrase. A rotina `python -m notifications_api.jobs.purge_expired` apaga, em lotes de 1000, os avisos e os eventos (processados ou ainda pendentes) com `occurred_at` além desse prazo e os registros de aparelho vencidos, e escreve uma linha JSON com o corte e as contagens (`notifications_purge_finished`). Sai com 1 quando a configuração é inválida ou a passagem falha; o que sobrou sai na execução seguinte.
- O push vai ao emissor simulado em `local` e `test` (`infrastructure/push/fake_sender.py`); fora deles, ao FCM no Android e ao APNs no iPhone, cada um só com a própria credencial. Os logs levam só o resumo do token (`tokenRef`).
- Os módulos emissores publicam com o cliente `sura_common.notifications`; veja o [README do sura-common](../../packages/python/sura-common/README.md).

## Como rodar

Com o Compose da raiz, o serviço sobe com o banco e aplica as migrações antes do uvicorn; o acesso público é pelo gateway, em `/api/v1/notifications`, e a publicação só pela rede interna, em `http://notifications-api:8060/api/v1/notifications/events`. Quem já tinha o volume do banco cria o `sura_notificacoes` com os comandos do [README da raiz](../../README.md#bancos-por-serviço).

### Agendamento das rotinas

As duas rotinas fazem uma passagem e terminam; quem executa cuida da repetição, com as mesmas variáveis do serviço.

| Rotina | Comando | No Compose | Frequência |
| --- | --- | --- | --- |
| Despacho do que sobrou | `python -m notifications_api.jobs.dispatch_pending` | Laço `notifications-dispatch` | A cada `NOTIFICATIONS_DISPATCH_INTERVAL_SECONDS` (30) |
| Guarda | `python -m notifications_api.jobs.purge_expired` | Laço `notifications-purge` | A cada `NOTIFICATIONS_PURGE_INTERVAL_SECONDS` (86400, uma vez por dia) |

Na nuvem, cada uma vira uma tarefa agendada com a mesma imagem. Duas execuções da guarda ao mesmo tempo não se atrapalham: cada lote reserva as linhas com `FOR UPDATE SKIP LOCKED`.

Fora do Docker:

```bash
cd services/notifications-api
python -m pip install -e "../../packages/python/sura-common[dev]" -e ".[dev]"
alembic upgrade head
uvicorn notifications_api.main:app --port 8060
```

### Variáveis

Lidas em `src/notifications_api/settings.py`.

| Variável | Padrão | Para |
| --- | --- | --- |
| `DATABASE_URL` | — | Banco do serviço |
| `SURA_ENV` | `local` | Ambiente. Fora de `local` e `test`, `SERVICE_CLIENT_SECRET` é obrigatório |
| `SERVICE_CLIENT_SECRET` | — | Segredo do cliente de serviço `notificacoes` na Auth API |
| `AUTH_API_BASE_URL`, `USERS_API_BASE_URL` | `http://localhost:<porta>/api/v1` | URLs-base das dependências, já com `/api/v1` |
| `<DEPENDÊNCIA>_TIMEOUT_SECONDS`, `_MAX_RETRIES`, `_CIRCUIT_FAILURE_THRESHOLD`, `_CIRCUIT_RESET_SECONDS` | `2`, `1`, `5`, `30` | Limites de cada dependência (prefixos `AUTH_API` e `USERS_API`) |
| `NOTIFICATIONS_DISPATCH_LEASE_SECONDS` | `60` | Reserva de um evento pelo despacho |
| `NOTIFICATIONS_DISPATCH_RETRY_MIN_SECONDS`, `NOTIFICATIONS_DISPATCH_RETRY_MAX_SECONDS` | `5`, `300` | Espera entre as tentativas de um evento |
| `NOTIFICATIONS_DISPATCH_INTERVAL_SECONDS`, `NOTIFICATIONS_DISPATCH_BATCH_SIZE` | `30`, `50` | Passagem do despacho |
| `NOTIFICATIONS_PUSH_CUTOFF_SECONDS` | `900` | Evento mais antigo que isso vai à central sem push |
| `NOTIFICATIONS_PUSH_TIMEOUT_SECONDS` | `5` | Tempo limite do FCM e do APNs |
| `NOTIFICATIONS_DEVICE_TTL_DAYS` | `7` | Validade do registro do aparelho |
| `NOTIFICATIONS_RETENTION_DAYS` | `30` | Guarda dos avisos e dos eventos |
| `NOTIFICATIONS_PURGE_INTERVAL_SECONDS` | `86400` | Intervalo do laço `notifications-purge` do Compose (lido só pelo laço) |
| `NOTIFICATIONS_FCM_PROJECT_ID`, `_FCM_CLIENT_EMAIL`, `_FCM_PRIVATE_KEY` | — | Credenciais do FCM. Sem elas, o push é simulado |
| `NOTIFICATIONS_APNS_TEAM_ID`, `_APNS_KEY_ID`, `_APNS_PRIVATE_KEY`, `_APNS_BUNDLE_ID`, `_APNS_USE_SANDBOX` | — | Credenciais do APNs. Sem elas, o push é simulado |

As chaves do FCM e do APNs nunca entram no repositório nem no log.

## Testes

```bash
python -m ruff check services/notifications-api/src services/notifications-api/tests services/notifications-api/alembic
python -m pytest services/notifications-api
```

Os testes de integração e de contrato usam PostgreSQL de verdade, num banco vazio cujo dono seja o usuário da URL, em `NOTIFICATIONS_TEST_POSTGRES_URL` (ex.: `postgresql+psycopg://sura_notificacoes:<senha>@127.0.0.1:5432/notificacoes_test`). Sem a variável, eles são pulados; no CI, o job `Python lint/test notifications-api` cria o banco e roda todos.
