# S.U.R.A. – Sistema Unificado Rede Andrade

## Visão Geral

O **S.U.R.A. (Sistema Unificado Rede Andrade)** é uma plataforma corporativa **multiplataforma (Desktop e Mobile)** criada para centralizar **pessoas, processos, documentos e comunicação** da Rede Andrade em um único ambiente **padronizado, seguro e escalável**.

O sistema atua como o **hub central da operação hoteleira**, apoiando **governança, eficiência operacional, compliance e crescimento sustentável**.

---

## Objetivo

Unificar e organizar a operação corporativa da Rede Andrade, eliminando a fragmentação de informações e processos, garantindo:

- Padronização operacional  
- Rastreabilidade e controle de dados  
- Comunicação interna clara e auditável  
- Segurança da informação e compliance  

---

## Público-Alvo

A plataforma atende diferentes perfis, com níveis distintos de acesso:

- Funcionários operacionais  
- Gestores de setor  
- Gerentes de hotel e regionais  
- Equipes corporativas e administrativas  
- Diretoria, auditoria, compliance e TI  

---

## Principais Problemas Resolvidos

- Fragmentação da informação em múltiplos sistemas e canais  
- Comunicação interna ineficiente e não rastreável  
- Falta de padronização de processos entre hotéis e setores  
- Riscos operacionais e legais por ausência de controle e auditoria  
- Baixa visibilidade de performance e engajamento  

---

## Funcionalidades-Chave

- Base corporativa única de usuários, hotéis e hierarquias  
- Comunicação interna estruturada (chat e chamados)  
- Agenda e organização operacional  
- Repositório seguro de documentos e controle de prazos  
- Procedimentos padrão, treinamentos e materiais de apoio  
- Indicadores de desempenho, pontuação e ranking  

---

## Diferencial Estratégico

O **S.U.R.A.** integra **pessoas, processos, comunicação, documentos e conhecimento** em uma única plataforma, oferecendo uma **visão sistêmica da operação hoteleira** e sustentando a evolução da Rede Andrade.

---

## Status

### V1.0 - Módulo de Cadastros

📌 **Em desenvolvimento**

---

## Documentação

A fonte de verdade do projeto — requisitos, regras de negócio, ADRs, contratos
OpenAPI e Tasks — é o acervo em [`docs/`](docs/README.md), que veio do antigo
repositório `docs-sura` ([ADR-038](docs/02-arquitetura/adrs/ADR-038-monorepo-do-sura.md)).
O aplicativo React Native fica em [`apps/mobile/`](apps/mobile/README.md). Este
README descreve somente como trabalhar no código. A pasta `docs/dev/` é
documentação legada e não deve ser usada como fonte; as instruções para agentes
de IA estão em [`AGENTS.md`](AGENTS.md) e o uso das skills dos agentes está em
[`docs/skills.md`](docs/skills.md).

---

## Convencao de Comandos

Os comandos de desenvolvimento devem ser executados de acordo com a estrutura
real de cada projeto. O aplicativo fica em `apps/mobile/`, com os comandos no
[README do aplicativo](apps/mobile/README.md).

### Backend

O servico de autenticacao fica em `services/auth-api/` e possui configuracao
propria em `pyproject.toml`. Os testes podem ser executados a partir da raiz:

```bash
.\.venv\Scripts\python -m pytest services/auth-api
```

#### Refresh Token no `auth-api`

As regras de tokens e sessões do SURA estão no
[ADR-005 — Ciclo de vida dos tokens e sessões](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md),
e o contrato da rota de refresh está no
[contrato OpenAPI de Autenticação e Acessos](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml),
ambos no repositório `docs-sura`.

O código atual do `auth-api` ainda **não** segue o ADR-005:

| Elemento | Código atual | ADR-005 |
| --- | --- | --- |
| Access token | 15 minutos (`900` s) | 15 minutos, assinado em RS256 |
| Refresh token | 1 dia (`86400` s) | 7 dias, vinculado a usuário, sessão e dispositivo |
| Sessão | 1 hora fixa (`3600` s) | 30 minutos de inatividade, com teto de 12 horas |

A adequação está nas Tasks
[TASK-AUTH-014](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-auth-014-migrar-assinatura-para-rs256.md),
[TASK-AUTH-015](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-auth-015-sessao-deslizante.md) e
[TASK-AUTH-016](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-auth-016-refresh-token-por-dispositivo.md).
Já seguem o ADR-005 no código atual: a rotação do refresh token a cada renovação,
a persistência somente do hash e o tratamento do reuso de um token já rotacionado
como suspeita de comprometimento. O frontend pode exibir cronômetro de sessão
apenas como UX; o backend é a fonte de verdade sobre a validade da sessão.

#### Permissões no `auth-api`

A [TASK-AUTH-018](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md)
implementa no `auth-api`:

- `GET /api/v1/auth/me/permissions`: consulta `getUserAuthorization` no Serviço de Usuários,
  guarda o resultado no Redis (`AUTHORIZATION_CACHE_BACKEND`, com o mesmo `REDIS_URL` do
  rate limit) e responde HTTP 503 com `SERVICE_UNAVAILABLE` quando o Serviço de Usuários
  ou o Redis não respondem;
- `POST /api/v1/auth/authorization-cache/invalidations`: operação interna, chamada pelo
  Serviço de Usuários com `userIds` ou `all`. Como as demais operações internas, exige o
  token de serviço fora de `local` e `test` (veja "Token de serviço no `auth-api`").

A entrada de cache vale até ser invalidada. Os `roles` do access token também vêm de
`getUserAuthorization`, pelo mesmo cache, no login e em cada renovação. Sem resposta do
Serviço de Usuários ou do Redis, nenhum token é emitido e a resposta é HTTP 503 com
`SERVICE_UNAVAILABLE`. Um usuário inexistente ou em `USER_INVALID_STATE` recebe HTTP 401,
como na consulta de identidade. As colunas locais de papéis ainda existem, mas não chegam
mais ao token.

#### Usuário autenticado no `auth-api`

A [TASK-AUTH-026](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-auth-026-unificar-usuario-autenticado-e-papeis.md)
faz `POST /api/v1/auth/login` e `GET /api/v1/auth/me` devolverem o mesmo objeto `user`,
com exatamente `id`, `email` e `roles`, conforme o esquema `User` do contrato e o
[ADR-013](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md):

```json
{"id": "dev-user-local", "email": "admin@sura.local", "roles": ["admin"]}
```

- `roles` são os mesmos códigos gravados no access token emitido: em minúsculas, sem
  repetição e nunca vazios. Um código desconhecido pela Auth API é devolvido normalmente;
- um usuário sem perfil válido não conclui o login e recebe HTTP 401 com
  `AUTH_LOGIN_FAILED` (`RN-AUTH-12`);
- em `GET /api/v1/auth/me`, `roles` vem do access token apresentado, sem nova consulta, e
  o `email` vem de `getUserIdentity` no Serviço de Usuários a cada chamada, sem cache
  ([ADR-025](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md)).
  Sem resposta do Serviço de Usuários, a rota responde HTTP 503 com `SERVICE_UNAVAILABLE`;
  usuário inexistente ou sem situação que permita sessão recebe HTTP 401 com
  `AUTH_ACCESS_TOKEN_FAILED`;
- as permissões ficam só em `GET /api/v1/auth/me/permissions`; `/me/permissions` não
  existe e responde HTTP 404.

#### Token de serviço no `auth-api`

A [SPEC-004](specs/004-token-de-servico/spec.md) implementa no `auth-api` o token de
serviço do
[ADR-031 — Autenticação entre serviços e rotas internas](docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md):

- `POST /api/v1/auth/service-tokens` (`issueServiceToken`) emite o token para um serviço
  cadastrado, com o identificador e o segredo dele no corpo;
- `GET /api/v1/.well-known/jwks.json` publica as chaves do access token e as do token de
  serviço, com `kid` diferentes;
- as quatro operações internas (`invalidateAuthorizationCache`, `revokeUserSessions`,
  `issueTemporaryPassword` e `revokeTemporaryPassword`) exigem o token de serviço em
  `Authorization` fora de `local` e `test`.

Os serviços cadastrados ficam em `REGISTERED_SERVICES`
(`services/auth-api/src/auth_api/domain/service_client.py`). A Auth API guarda só o hash
SHA-256 de cada segredo, num JSON `{"<serviceId>": ["<hash>"]}`. As variáveis estão em
`infra/compose/.env.example`.

**Rotação da chave do token de serviço.** O access token não muda em nenhum passo.

1. Gere um par RSA novo, de pelo menos 2048 bits, diferente do par do access token.
2. Publique a chave pública anterior: no gerenciador de segredos, grave o par novo em
   `SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID`, e a versão anterior (`AWSPREVIOUS`) continua
   publicada; com arquivo (`local`, `test` e `development`), troque o PEM de
   `SERVICE_TOKEN_PRIVATE_KEY_FILE` e acrescente a chave pública anterior em
   `SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES`.
3. Reimplante a Auth API. O `getJwks` passa a trazer as duas chaves de serviço, e os
   tokens assinados com a anterior continuam aceitos até expirar.
4. Depois de 15 minutos, retire a chave anterior da configuração e reimplante.

**Troca do segredo de um serviço.**

1. Gere o segredo novo, com pelo menos 32 bytes aleatórios (por exemplo,
   `python -c "import secrets; print(secrets.token_urlsafe(32))"`), e calcule o hash:
   `python -c "import hashlib,sys; print(hashlib.sha256(sys.argv[1].encode()).hexdigest())" <segredo>`.
2. Acrescente o hash novo ao lado do atual, no máximo dois por serviço, e reimplante a
   Auth API.
3. Troque o segredo no gerenciador de segredos do serviço chamador e reimplante-o.
4. Retire o hash antigo e reimplante a Auth API. A partir daí, o segredo antigo recebe
   HTTP 401 `AUTH_SERVICE_TOKEN_FAILED`.

Comandos úteis do backend:

```bash
python -m ruff check services/auth-api/src services/auth-api/tests
python -m pytest services/auth-api
```

Novos microservicos devem seguir o mesmo padrao: codigo em `services/<nome-do-servico>/`,
dependencias em `pyproject.toml` e testes isolados no diretorio do proprio servico.

### Pacotes Python Compartilhados

O pacote comum fica em `packages/python/sura-common/` e deve conter apenas
utilitarios transversais. Os testes podem ser executados a partir da raiz:

```bash
.\.venv\Scripts\python -m pytest packages/python/sura-common
```

### Infra Local

O ambiente local com Docker Compose fica em `infra/compose/docker-compose.yml`.
Antes de subir os servicos, crie o arquivo `.env` local a partir do exemplo:

```powershell
Copy-Item infra/compose/.env.example infra/compose/.env
```

O arquivo `infra/compose/.env` e ignorado pelo Git e deve conter apenas valores
locais, nunca credenciais reais de ambientes compartilhados ou produtivos.

Os mocks de dependência leem os contratos de `docs/04-contratos/openapi/`, no
próprio checkout (veja [Mocks de dependência](#mocks-de-dependência)). Se faltar
algum dos contratos usados pelos mocks, o Toxiproxy não sobe e nenhum mock fica
disponível.

Para subir a stack local:

```powershell
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml up --build
```

Para encerrar a stack local:

```powershell
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml down
```

Portas locais:

| Servico | Porta | Health check |
| --- | --- | --- |
| Ponto de entrada (gateway) | `8080` (`GATEWAY_PORT`) | Veja [Ponto de entrada único](#ponto-de-entrada-único) |
| Auth API | `8000` | `http://localhost:8000/health` |
| Org API | sem porta publicada; acesso pelo gateway | `/health` interno, na porta `8010` |
| Serviço de Usuários (`users-api`) | `8020` | `http://localhost:8020/health` |
| Files API | sem porta publicada; acesso pelo gateway | `/health` interno, na porta `8030` |
| Rotina da quarentena (`files-quarantine`) | sem porta | Log da passagem (`quarantine_pass_finished`) |
| Chat API (`chat-api`) | sem porta publicada; acesso pelo gateway | `/health` interno, na porta `8040` |
| Reconciliação do Chat (`chat-member-reconciliation`) | sem porta | Log do resumo da passagem |
| Tasks API (`tasks-api`) | sem porta publicada; acesso pelo gateway | `/health` interno, na porta `8050` |
| Reconciliação do responsável das tarefas (`tasks-assignee-reconciliation`) | sem porta | Log do resumo da passagem |
| Notifications API (`notifications-api`) | sem porta publicada; acesso pelo gateway | `/health` interno, na porta `8060` |
| PostgreSQL | `5432` | `pg_isready` interno |
| Redis | `6379` | `redis-cli ping` interno |
| Armazenamento S3 (SeaweedFS) | `9000` (interface em `S3_BIND`) | `http://localhost:9000/healthz` |
| Toxiproxy (API de controle) | `8474` | `toxiproxy-cli list` interno |
| Mock de Estrutura Organizacional (via Toxiproxy) | `8666` | Prism na porta interna `4010` |
| Mock de Usuários (via Toxiproxy) | `8667` | Prism na porta interna `4010` |
| Mock de Arquivos (via Toxiproxy) | `8668` | Prism na porta interna `4010` |
| Mock de Autenticação e Acessos (via Toxiproxy) | `8669` | Prism na porta interna `4010` |
| Mock de Chat (via Toxiproxy) | `8670` | Prism na porta interna `4010` |
| Mock de Gerenciamento de Tarefas (via Toxiproxy) | `8671` | Prism na porta interna `4010` |
| Mock de Notificações (via Toxiproxy) | `8672` | Prism na porta interna `4010` |
| Mailpit | `1025` (SMTP) e `8025` (interface) | `http://localhost:8025` |

Os e-mails da `auth-api` (código de redefinição de senha e e-mail único do convite, com a
senha temporária e o link de download do aplicativo) chegam ao Mailpit. O link do convite
vem de `APP_DOWNLOAD_URL`, fictício e fixo no `infra/compose/.env.example`
(`https://sura.local/app`); sem ele, a `auth-api` não sobe, salvo com `SURA_ENV` `local` ou
`test` e `PASSWORD_RESET_EMAIL_SENDER_BACKEND=noop`, que não envia e-mail. Conforme o
[ADR-026](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md)
e a TASK-AUTH-041. O `users-api` não envia e-mail no convite (TASK-USER-020).

O ambiente segue o
[ADR-022](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md):
não usa credencial do provedor de nuvem e sobe sem conexão com a internet depois que as
imagens foram baixadas uma vez (`up -d --pull never` com a interface de rede desligada).

#### Atualizando um ambiente existente

Quem já tinha o ambiente antes dos bancos por serviço precisa, uma única vez:

1. copiar as novas chaves do `infra/compose/.env.example` para o
   `infra/compose/.env` (senhas `*_DB_PASSWORD` e `S3_*`) e remover a
   `DOCS_SURA_DIR`, que deixou de ser usada com o monorepo;
2. recriar os volumes, porque os bancos por serviço só são criados com o volume
   vazio. **Isso apaga os dados locais do PostgreSQL, do Redis e do S3:**

```powershell
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml down -v
```

Desde a TASK-INFRA-019, a composição usa os serviços reais por padrão (veja
[Mocks de dependência](#mocks-de-dependência)). Num `.env` antigo, troque
`AUTH_DEV_USER_ID=user-1` por `dev-user-local`, para entrar com `admin@sura.local`.
`AUTH_USERS_API_BASE_URL` e `ORG_USERS_API_BASE_URL` descomentadas com o endereço do
`users-api` real continuam valendo e podem sair. Não é preciso recriar os volumes: as cargas novas (`users-api-carga` e
`org-api-carga`) rodam no próximo `up` e só incluem o que falta.

#### Bancos por serviço

O PostgreSQL tem um banco lógico e um usuário por serviço, conforme o
[ADR-001](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md).
O script `infra/compose/postgres/init/01-bancos-por-servico.sh` cria os bancos
`sura_auth`, `sura_usuarios`, `sura_org`, `sura_arquivos`, `sura_chat`,
`sura_tarefas` e `sura_notificacoes`, cada um acessível somente pelo usuário de mesmo nome. As senhas
vêm das variáveis `<SERVICO>_DB_PASSWORD` do `infra/compose/.env`.

O `sura_tarefas` tem ainda dois papéis, criados por
`infra/compose/postgres/init/02-papeis-de-tarefas.sh` (SPEC-035): `sura_tarefas_app`, usado
pelo `tasks-api` e pela reconciliação, e `sura_tarefas_expurgo`, usado só pela rotina de
guarda. As senhas são `TAREFAS_APP_DB_PASSWORD` e `TAREFAS_EXPURGO_DB_PASSWORD`, e as
permissões nas tabelas vêm da migração do `tasks-api`. **Quem já tinha o volume do banco
antes da SPEC-035 precisa copiar as duas senhas do `infra/compose/.env.example` e recriar o
volume com `down -v`, o que apaga os dados locais.** Veja o
[README do `tasks-api`](services/tasks-api/README.md).

O `sura_notificacoes`, do `notifications-api` (SPEC-040), entrou depois. Quem já tinha o
volume do banco pode criá-lo sem apagar os dados: copie `NOTIFICACOES_DB_PASSWORD` do
`infra/compose/.env.example` para o `infra/compose/.env` e rode, com o PostgreSQL de pé
(troque `<senha>` pelo valor do `.env` e `sura_admin` pelo `POSTGRES_USER`, se mudou):

```powershell
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec postgres psql -v ON_ERROR_STOP=1 -U sura_admin -d sura_admin -c "CREATE ROLE sura_notificacoes LOGIN PASSWORD '<senha>'"
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec postgres psql -v ON_ERROR_STOP=1 -U sura_admin -d sura_admin -c "CREATE DATABASE sura_notificacoes OWNER sura_notificacoes"
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec postgres psql -v ON_ERROR_STOP=1 -U sura_admin -d sura_admin -c "REVOKE ALL ON DATABASE sura_notificacoes FROM PUBLIC" -c "GRANT CONNECT, TEMPORARY ON DATABASE sura_notificacoes TO sura_notificacoes"
```

O script roda apenas quando o volume do banco está vazio. Depois de mudar as
senhas ou a lista de serviços, recrie o volume (isso apaga os dados locais):

```powershell
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml down -v
```

Para conferir o isolamento, tente abrir o banco de outro serviço com o usuário
do `auth-api`. O comando deve falhar com `permission denied for database`:

```powershell
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec postgres psql -U sura_auth -d sura_usuarios -c "select 1"
```

#### Armazenamento de arquivos

O contêiner `s3` roda o [SeaweedFS](https://github.com/seaweedfs/seaweedfs),
compatível com a API do S3, na porta `9000`. Ele não reproduz retenção imutável nem
políticas de ciclo de vida. A imagem comunitária do MinIO deixou de ser
publicada, por isso ele não é usado; para trocar a imagem, defina `S3_IMAGE`.

As credenciais são geradas na inicialização por `infra/compose/s3/iniciar-s3.sh`,
a partir do `infra/compose/.env`:

- `S3_ROOT_USER`/`S3_ROOT_PASSWORD`: administrador, só para preparar o ambiente;
- `S3_ACCESS_KEY_ID`/`S3_SECRET_ACCESS_KEY`: Serviço de Arquivos, com leitura,
  escrita e listagem apenas nos buckets `S3_BUCKET_ARQUIVOS` e `S3_BUCKET_QUARENTENA`.

O contêiner `s3-init` cria os dois buckets e encerra: `S3_BUCKET_QUARENTENA` recebe
os envios até a verificação de conteúdo, e `S3_BUCKET_ARQUIVOS` guarda só o conteúdo
liberado. Detalhes em [`services/files-api/README.md`](services/files-api/README.md).

Os serviços acessam o armazenamento por `S3_ENDPOINT_URL` (`http://s3:9000`). As
URLs assinadas entregues ao navegador ou ao aplicativo devem ser geradas com
`S3_PUBLIC_ENDPOINT_URL` (`http://localhost:9000`), porque a assinatura inclui o
endereço. O aplicativo envia o binário direto por essa URL
([ADR-015](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)),
então ela precisa ser alcançável de onde o aplicativo roda:

| Onde o aplicativo roda | `S3_PUBLIC_ENDPOINT_URL` | `S3_BIND` |
| --- | --- | --- |
| Navegador no mesmo computador | `http://localhost:9000` (padrão) | `127.0.0.1` (padrão) |
| Emulador Android | `http://10.0.2.2:9000` | `127.0.0.1` (padrão) |
| Aparelho físico pela rede local | `http://<IP do computador na rede local>:9000` | `0.0.0.0` |
| Aparelho físico por USB, com `adb reverse tcp:9000 tcp:9000` | `http://localhost:9000` (padrão) | `127.0.0.1` (padrão) |

Como o gateway, o S3 só escuta em `127.0.0.1` por padrão (`S3_BIND`, TASK-INFRA-019).
`S3_BIND=0.0.0.0` expõe o armazenamento na rede local, e qualquer pessoa na rede que
conheça as credenciais do `.env` lê e grava os buckets: use só em rede confiável e
volte ao padrão depois. Depois de mudar as variáveis, recrie os contêineres afetados:

```powershell
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml up -d s3 files-api files-quarantine
```

Para verificar as URLs assinadas de leitura e de escrita sem depender de um
serviço (a primeira execução baixa o `boto3`):

```powershell
docker run --rm --network sura-local_default --env-file infra/compose/.env -e S3_PUBLIC_ENDPOINT_URL=http://s3:9000 -v ./infra/compose/s3:/s3:ro python:3.12-slim sh -c "pip install -q boto3 && python /s3/verificar_url_assinada.py"
```

#### Mocks de dependência

Quando um serviço depende de outro que ainda não existe, ele consome um mock
gerado do contrato OpenAPI, conforme o
[ADR-021](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md):

```text
serviço consumidor  ->  Toxiproxy  ->  Prism (mock gerado do contrato)
```

- O **Prism** responde com os exemplos declarados no contrato. O mock não é
  escrito à mão: para mudar uma resposta, mude o contrato em `docs/04-contratos/openapi/`.
- O **Toxiproxy** fica entre o consumidor e o mock e simula latência, queda e
  reset de conexão, para exercitar timeout e circuit breaker.

Os contratos são lidos de `docs/04-contratos/openapi/`, na branch que estiver em
checkout: os mocks acompanham o contrato da mesma branch do código.

| Dependência | Contrato | Consumidor dentro do Compose | Consumidor fora do Docker |
| --- | --- | --- | --- |
| Estrutura Organizacional | `estrutura-organizacional.openapi.yaml` | `http://toxiproxy:8666` | `http://localhost:8666` |
| Usuários | `usuarios.openapi.yaml` | `http://toxiproxy:8667` | `http://localhost:8667` |
| Arquivos | `arquivos.openapi.yaml` | `http://toxiproxy:8668` | `http://localhost:8668` |
| Autenticação e Acessos | `autenticacao-e-acessos.openapi.yaml` | `http://toxiproxy:8669` | `http://localhost:8669` |
| Chat | `chat.openapi.yaml` | `http://toxiproxy:8670` | `http://localhost:8670` |
| Gerenciamento de Tarefas | `gerenciamento-de-tarefas.openapi.yaml` | `http://toxiproxy:8671` | `http://localhost:8671` |
| Notificações | `notificacoes.openapi.yaml` | `http://toxiproxy:8672` | `http://localhost:8672` |

Desde a
[TASK-INFRA-019](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/infraestrutura/task-infra-019-servicos-reais-no-ambiente-local.md),
os serviços da composição usam, por padrão, os serviços reais uns dos outros. Os
mocks e o Toxiproxy continuam na composição para simular falhas: para voltar ao
mock, defina no `infra/compose/.env` a variável do consumidor e recrie só ele (por
exemplo, `up -d org-api`). Sem nenhuma dessas variáveis, vale o serviço real.

| Consumidor | Dependência | Padrão (serviço real) | Variável para o mock | Valor do mock |
| --- | --- | --- | --- | --- |
| `auth-api` | Usuários | `http://users-api:8020/api/v1` | `AUTH_USERS_API_BASE_URL` | `http://toxiproxy:8667` |
| `org-api` | Autenticação e Acessos | `http://auth-api:8000/api/v1` | `ORG_AUTH_API_BASE_URL` | `http://toxiproxy:8669` |
| `org-api` | Usuários | `http://users-api:8020/api/v1` | `ORG_USERS_API_BASE_URL` | `http://toxiproxy:8667` |
| `files-api` e `files-quarantine` | Autenticação e Acessos | `http://auth-api:8000/api/v1` | `FILES_AUTH_API_BASE_URL` | `http://toxiproxy:8669` |
| `users-api` e as cargas dele | Estrutura Organizacional | `http://org-api:8010/api/v1` | `USERS_ORG_API_BASE_URL` | `http://toxiproxy:8666` |
| `users-api` | Chat (`syncChatMember`) | `http://chat-api:8040/api/v1` | `USERS_CHAT_API_BASE_URL` | `http://toxiproxy:8670` |
| `chat-api` e `chat-member-reconciliation` | Autenticação e Acessos | `http://auth-api:8000/api/v1` | `CHAT_AUTH_API_BASE_URL` | `http://toxiproxy:8669` |
| `chat-api` e `chat-member-reconciliation` | Usuários | `http://users-api:8020/api/v1` | `CHAT_USERS_API_BASE_URL` | `http://toxiproxy:8667` |
| `chat-api` | Estrutura Organizacional | `http://org-api:8010/api/v1` | `CHAT_ORG_API_BASE_URL` | `http://toxiproxy:8666` |
| `chat-api` | Arquivos | `http://files-api:8030/api/v1` | `CHAT_FILES_API_BASE_URL` | `http://toxiproxy:8668` |
| `tasks-api` e `tasks-assignee-reconciliation` | Autenticação e Acessos | `http://auth-api:8000/api/v1` | `TASKS_AUTH_API_BASE_URL` | `http://toxiproxy:8669` |
| `tasks-api` e `tasks-assignee-reconciliation` | Usuários | `http://users-api:8020/api/v1` | `TASKS_USERS_API_BASE_URL` | `http://toxiproxy:8667` |
| `tasks-api` e `tasks-assignee-reconciliation` | Estrutura Organizacional | `http://org-api:8010/api/v1` | `TASKS_ORG_API_BASE_URL` | `http://toxiproxy:8666` |
| `tasks-api` | Arquivos | `http://files-api:8030/api/v1` | `TASKS_FILES_API_BASE_URL` | `http://toxiproxy:8668` |
| `notifications-api` | Autenticação e Acessos | `http://auth-api:8000/api/v1` | `NOTIFICATIONS_AUTH_API_BASE_URL` | `http://toxiproxy:8669` |
| `notifications-api` | Usuários | `http://users-api:8020/api/v1` | `NOTIFICATIONS_USERS_API_BASE_URL` | `http://toxiproxy:8667` |

O `org-api` chama sempre o `files-api` real, e o `users-api`, a Auth API real. O
mock de Arquivos continua disponível para serviços fora do Docker. O registro do
catálogo de permissões do `org-api` (serviço `org-api-catalogo`) sempre usa o
`users-api` real; veja o [README do `org-api`](services/org-api/README.md). A
configuração vale só para a composição local: a pasta `infra/compose/` não entra
nas imagens dos serviços (limite 1 do ADR-021).

O mock serve as rotas sem o prefixo `/api/v1` (por exemplo,
`http://localhost:8666/job-titles`), porque o contrato declara o servidor como
caminho relativo.

Para escolher outra resposta declarada no contrato, envie o cabeçalho
`Prefer`, por exemplo `Prefer: code=404` ou `Prefer: example=<nome>`.

Para simular falhas de rede, use o `toxiproxy-cli` do contêiner:

```powershell
# Latência de 3 segundos em cada resposta
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec toxiproxy /toxiproxy-cli toxic add -t latency -a latency=3000 -n lentidao mock-org
# Remove a latência
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec toxiproxy /toxiproxy-cli toxic remove -n lentidao mock-org
# Derruba e restabelece a conexão (execute duas vezes)
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec toxiproxy /toxiproxy-cli toggle mock-org
```

Para incluir um mock, adicione um serviço `mock-<nome>` no `docker-compose.yml`
apontando para o contrato e uma entrada em `infra/compose/mocks/toxiproxy.json`
com uma porta nova.

Os mocks existem só no ambiente local. A pasta `infra/compose/` está no
`.dockerignore`, então nenhuma configuração de mock entra nas imagens dos
serviços que vão para homologação ou produção.

#### Ponto de entrada único

O contêiner `gateway` (Nginx) é o equivalente local do gateway de API
([HLD geral, seção 5.2](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/hld/hld-geral-sura.md#52-camada-de-entrada)),
entregue pela
[TASK-INFRA-015](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/infraestrutura/task-infra-015-ponto-de-entrada-unico-no-ambiente-local.md).
Ele escuta na porta `8080` do host (`GATEWAY_PORT`) e encaminha cada
`/api/v1/<recurso>` ao serviço dono, com o mesmo caminho e com o
`X-Correlation-ID` recebido. As rotas ficam em `infra/compose/gateway/nginx.conf`.

URL base a configurar nos clientes, que acrescentam `/api/v1/...`:

| Cliente | Variável | Valor |
| --- | --- | --- |
| Aplicativo no navegador (`npm run web`) | `EXPO_PUBLIC_API_BASE_URL` | `http://localhost:8080` |
| Aplicativo no emulador Android | `EXPO_PUBLIC_API_BASE_URL` | `http://10.0.2.2:8080` |
| Aplicativo em aparelho físico | `EXPO_PUBLIC_API_BASE_URL` | `http://<IP do computador na rede local>:8080` |

Por padrão o gateway só escuta em `127.0.0.1` (`GATEWAY_BIND`), o que atende o
navegador e o emulador Android no mesmo computador. Para o aparelho físico, ou
para abrir o aplicativo pelo IP, defina `GATEWAY_BIND=0.0.0.0` no `.env`. Isso
expõe na rede local serviços que aceitam token de teste sem assinatura: use só
em rede confiável e volte ao padrão depois.

| Caminho | Destino |
| --- | --- |
| `/api/v1/auth/login`, `refresh`, `logout`, `me`, `me/permissions` e `password/(forgot\|verify-code\|reset\|change)` | `auth-api` |
| `/api/v1/properties`, `/api/v1/sectors`, `/api/v1/job-titles`, `/api/v1/property-types` | `org-api` |
| `/api/v1/files` e `/api/v1/folders` (SPEC-002) | `files-api` |
| `/api/v1/chat/` e as subrotas, menos `/api/v1/chat/members/` | `chat-api` |
| `/api/v1/tasks` e as subrotas | `tasks-api` |
| `/api/v1/notifications` e as subrotas, menos `/api/v1/notifications/events` | `notifications-api` |
| `/api/v1/users` e as subrotas de cliente (`invitations`, `me`, `me/registration`, `address-lookup`, `{id}`, `{id}/invitation/resend`, `{id}/invitation/cancel`, `{id}/transfer`, `{id}/inactivate`, `{id}/reactivate` e `{id}/roles`), `/api/v1/roles`, `/api/v1/roles/{code}`, `/api/v1/roles/{code}/permissions`, `/api/v1/permissions` e `/api/v1/job-title-roles/{jobTitleId}` | `users-api` |
| Qualquer outro | HTTP 404, com os cabeçalhos CORS |

As operações de consumo interno (`x-sura-consumidor` no contrato) não passam pelo
gateway e respondem HTTP 404: os serviços as chamam pela rede interna da
composição. São as do `auth-api`, como
`POST /api/v1/auth/users/{userId}/sessions/revoke` e
`POST /api/v1/auth/authorization-cache/invalidations`, e as do `users-api`
(TASK-INFRA-019): `/users/links`, `/users/link-counts`,
`/users/sector-link-counts`, `/users/structure-link-counts` (SPEC-010),
`/users/job-title-link-counts`, `/users/job-title-user-previews` e
`/users/property-user-previews` (SPEC-011), `/users/property-job-titles`,
`/users/property-manager-candidates`, `/users/identity`, `/users/lookup` (SPEC-013),
`/users/{id}/identity`, `/users/{id}/authorization`, `/users/directory`,
`/users/directory/lookup`, `/users/{id}/official-link`, `/roles/directory` (SPEC-002) e
`/permission-catalogs/{service}`; as do `org-api`, `/properties/lookup`,
`/properties/directory`, `/managed-units/{userId}` (SPEC-002), `/job-titles/lookup` e
`/organizational-managers/resolve` (SPEC-035); a do `chat-api`, `/chat/members/{userId}`
(SPEC-022); e a do `notifications-api`, `/notifications/events` (SPEC-040). As rotas do
`users-api` são uma lista fechada: uma operação de cliente nova no contrato precisa
ser acrescentada em `infra/compose/gateway/nginx.conf`.

O CORS dos clientes de navegador é respondido só pelo gateway
([TASK-INFRA-018](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/infraestrutura/task-infra-018-autenticacao-e-cors-no-ponto-de-entrada-local.md)),
em `infra/compose/gateway/cors.conf`. O preflight (`OPTIONS`) é respondido sem
chegar ao serviço, e os cabeçalhos CORS dos serviços são descartados. As origens
aceitas ficam em `GATEWAY_CORS_ALLOWED_ORIGINS`, separadas por vírgula e sem
curinga; o padrão é `http://localhost:8081` (aplicativo no navegador). Origem
fora da lista não recebe
`Access-Control-Allow-Origin`, e o navegador bloqueia a resposta. Para abrir o
aplicativo pelo IP, acrescente a origem e recrie o gateway:

```powershell
# infra/compose/.env
GATEWAY_CORS_ALLOWED_ORIGINS=http://localhost:8081,http://<IP>:8081
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml up -d gateway
```

O `CORS_ALLOWED_ORIGINS` do `auth-api` só vale para quem chama a porta `8000`
diretamente.

Para testar pelo gateway, entre com o usuário de desenvolvimento
(`AUTH_DEV_USER_ENABLED=true` e `AUTH_DEV_USER_ID=dev-user-local` no `.env`, senha em
`AUTH_DEV_USER_PASSWORD`) e use o access token recebido. O `org-api`, o `files-api`
e o `users-api` resolvem as permissões dele na Auth API real:

```powershell
$body = '{"email":"admin@sura.local","password":"<AUTH_DEV_USER_PASSWORD>","deviceIdentifier":"teste-local"}'
$login = Invoke-RestMethod -Method Post http://localhost:8080/api/v1/auth/login -ContentType "application/json" -Body $body
$token = $login.data.accessToken
curl.exe -i http://localhost:8080/api/v1/properties -H "Authorization: Bearer $token" -H "X-Correlation-ID: teste-gateway-1"
```

Para ver a falha de resolução de permissão, aponte o `org-api` para o mock
(`ORG_AUTH_API_BASE_URL=http://toxiproxy:8669` no `.env` e `up -d org-api`) e
derrube o mock de Autenticação e Acessos. A requisição ao `org-api` passa a
responder HTTP 503 com `AUTH_PERMISSION_RESOLUTION_UNAVAILABLE`. Execute o
`toggle` de novo para restabelecer:

```powershell
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec toxiproxy /toxiproxy-cli toggle mock-auth
```

Com o mock, o `org-api` só lê a claim `sub` do token e recebe as permissões dos
exemplos do contrato; o token de login da Auth API real também serve.

#### Cargas iniciais e ordem de subida

A composição roda as cargas fictícias do ambiente local nesta ordem
(TASK-INFRA-019):

1. `users-api-init` aplica as migrations do `users-api`; `users-api-catalogo`
   registra o catálogo de permissões de Usuários direto no banco
   ([TASK-USER-014](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-014-registrar-catalogo-de-permissoes-de-usuarios.md)).
   O `users-api` sobe depois das migrations, sem esperar o registro: como no
   `org-api-catalogo`, uma falha do `users-api-catalogo` não impede o `users-api`
   de subir, só a carga (PENDENTE: em homologação e produção, a falha do registro
   deve barrar a implantação);
2. os registros dos catálogos de permissões dos outros serviços rodam contra o
   `users-api` real: o `org-api-catalogo` e o `files-api-catalogo`
   ([TASK-ARQ-006](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-arq-006-registrar-catalogo-de-permissoes-de-arquivos.md)).
   Todos os registros são dependências do `users-api-carga`;
3. `users-api-carga` roda a carga do `users-api`
   ([README do `users-api`](services/users-api/README.md)), que concede ao perfil
   `gerente-de-propriedade` uma permissão de Estrutura Organizacional já registrada;
4. `org-api-carga` roda a carga do `org-api`, depois que ele aplica as migrations:
   cria os cargos, setores e propriedades que os vínculos da carga do `users-api`
   usam, com os mesmos identificadores (`job-title-receptionist`, `job-title-cook`,
   `sector-reception`, `sector-kitchen`, `property-1` e `property-2`). Veja o
   [README do `org-api`](services/org-api/README.md#carga-inicial-local).

As cargas são idempotentes e rodam a cada `up`. Se um registro de catálogo falhar,
o `users-api-carga` não roda: confira o log do registro, corrija e repita com
`up -d users-api-catalogo org-api-catalogo files-api-catalogo users-api-carga`.

#### Aplicativo sem mocks

Para rodar o aplicativo (`sura-app`) contra a composição, sem os mocks do próprio
aplicativo:

1. no `infra/compose/.env`, deixe comentadas as variáveis de volta ao mock da
   tabela de [Mocks de dependência](#mocks-de-dependência) e defina
   `AUTH_DEV_USER_ENABLED=true` e `AUTH_DEV_USER_ID=dev-user-local`;
2. para o aparelho físico pela rede local, defina também `GATEWAY_BIND=0.0.0.0`,
   `S3_BIND=0.0.0.0` e `S3_PUBLIC_ENDPOINT_URL=http://<IP do computador>:9000`; para
   o emulador Android, só `S3_PUBLIC_ENDPOINT_URL=http://10.0.2.2:9000` (veja
   [Armazenamento de arquivos](#armazenamento-de-arquivos)); para o modo web pelo
   IP, acrescente a origem em `GATEWAY_CORS_ALLOWED_ORIGINS`;
3. suba a composição:

   ```powershell
   docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml up -d --build
   ```

4. confira que as cargas e o registro do catálogo terminaram com código 0:

   ```powershell
   docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml ps -a users-api-catalogo org-api-catalogo files-api-catalogo users-api-carga org-api-carga
   ```

5. no aplicativo, defina `EXPO_PUBLIC_USE_MOCKS=false` e
   `EXPO_PUBLIC_API_BASE_URL` com o endereço do gateway da tabela acima, e entre
   com `admin@sura.local` e a `AUTH_DEV_USER_PASSWORD`;
6. os e-mails do convite e da recuperação de senha chegam ao Mailpit, em
   `http://localhost:8025`.

As permissões dos módulos de Usuários e de Arquivos só chegam ao administrador
depois que os catálogos deles forem registrados (TASK-USER-014 e TASK-ARQ-006).
Até lá, as operações desses módulos respondem HTTP 403. Numa base em que o
administrador já tem autorização no cache da Auth API, as permissões novas só
chegam depois de limpar o cache à mão; veja o
[README do `users-api`](services/users-api/README.md#catálogo-de-permissões) e o
[README do `files-api`](services/files-api/README.md#registro-do-catálogo-de-permissões).

#### Serviço de Arquivos e rotina da quarentena

Entregue pela TASK-INFRA-016. O `files-api` sobe com o banco `sura_arquivos`,
aplica as migrations ao subir e usa os dois buckets do S3 local e a varredura
simulada (`FILES_SCAN_BACKEND=simulated`, com `SURA_ENV=local`). O contêiner
`files-quarantine` usa a mesma imagem e roda
`python -m files_api.jobs.verify_quarantine` em laço, a cada
`FILES_QUARANTINE_INTERVAL_SECONDS` segundos (padrão `30`). Assim, um arquivo
enviado pela URL assinada passa a `released` sozinho, em até um intervalo depois
do envio, sem execução manual da rotina. O comportamento da rotina está em
[`services/files-api/README.md`](services/files-api/README.md#rotina-da-quarentena).

Para acompanhar as passagens:

```powershell
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml logs -f files-quarantine
```

Para testar a reprovação ou o prazo de 15 minutos, mude
`FILES_SCAN_SIMULATED_RESULT` (`reject`, `no_response` ou `unavailable`) no
`infra/compose/.env` e recrie os dois contêineres com
`up -d files-api files-quarantine`.

Limites atuais:

- O `files-api` resolve as permissões na Auth API real (TASK-INFRA-019). As
  permissões `files.*` só existem depois do registro do catálogo de Arquivos
  ([TASK-ARQ-006](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-arq-006-registrar-catalogo-de-permissoes-de-arquivos.md));
  até lá, `POST /api/v1/files` responde HTTP 403, inclusive ao administrador.
- As URLs assinadas usam `S3_PUBLIC_ENDPOINT_URL` (`http://localhost:9000`). Para o
  emulador Android ou o aparelho físico, veja
  [Armazenamento de arquivos](#armazenamento-de-arquivos).
- Com `SURA_ENV=local`, as operações internas do `files-api` (`read-url` e
  vínculos) também respondem pelo gateway.

#### WSL

Quando o Docker roda dentro do WSL, o Ubuntu é desligado alguns segundos depois
que o último terminal dele é fechado, e os contêineres param junto. Mantenha um
terminal do Ubuntu aberto enquanto usa o ambiente.

### CI/CD

Os workflows ficam em `.github/workflows/`.

O workflow `CI` roda em todo PR, inclusive em rascunho, e depois de cada merge
na `dev` e na `main`. Um push novo no mesmo PR cancela a execução anterior.

Ele detecta as áreas que mudaram e roda só o que elas pedem. Mudança num
contrato de `docs/04-contratos/` roda os sete serviços. No fim, o check
`CI verde` resume o resultado: passa quando nenhum job falhou.

Jobs principais:

- `Python lint/test`: um job só, com um passo para cada pacote afetado
  (`sura-common`, `auth-api`, `org-api`, `users-api` e `files-api`). O passo de
  um serviço roda quando o serviço ou `packages/python/sura-common/` muda. Os
  testes de contrato da `auth-api` rodam dentro do passo dela.
- `Python lint/test chat-api`: job próprio, porque sobe PostgreSQL e os mocks.
- `Python lint/test tasks-api`: job próprio, porque sobe PostgreSQL e os mocks.
- `Python lint/test notifications-api`: job próprio, porque sobe PostgreSQL (SPEC-040).
- `Aplicativo`: testes, lint e tipos de `apps/mobile/` (`ci-mobile.yml`).
- `Partes das specs e scripts`: confere a tabela de partes de cada `tasks.md` e
  testa os scripts de `scripts/`.
- `Build de imagens Docker`: roda quando um Dockerfile, o `.dockerignore` ou as
  dependências dos projetos empacotados por imagem mudam.
- `Scanning de dependencias`: job preparado, mas desativado ate a base de
  dependencias estabilizar.

O workflow `Suricato` (`suricato-sync.yml`) leva as partes das specs e o status
dos PRs para o gestor de tarefas, conforme o
[README de `scripts/`](scripts/README.md).

O workflow `CD` deve promover ambientes sempre nesta ordem:

```text
DEV -> HML -> PRD
```

As etapas de deploy ainda sao placeholders e devem ser substituidas pelos
comandos reais quando a infraestrutura de entrega estiver definida.

---

## Arquitetura Atual de Pastas (Frontend e Backend)

```text
SURA/
|-- apps/
|   `-- mobile/
|-- docs/
|-- infra/
|   |-- compose/
|   |   |-- postgres/init/
|   |   |-- mocks/
|   |   |-- s3/
|   |   |-- .env.example
|   |   `-- docker-compose.yml
|   `-- docker/
|       `-- auth-api.Dockerfile
|-- packages/
|   `-- python/
|       `-- sura-common/
|           |-- src/
|           |   `-- sura_common/
|           |       |-- errors/
|           |       |-- logging/
|           |       |-- responses/
|           |       `-- tracing/
|           |-- tests/
|           `-- pyproject.toml
|-- services/
|   `-- auth-api/
|       |-- src/
|       |   `-- auth_api/
|       |       |-- api/
|       |       |-- application/
|       |       |-- domain/
|       |       `-- infrastructure/
|       |-- tests/
|       `-- pyproject.toml
|-- scripts/
|-- .env.example
`-- README.md
```

---

## Licença

Este é um projeto proprietário e confidencial da Rede Andrade Administracao de Hoteis LTDA. O código-fonte não
é open source e não pode ser copiado, modificado, distribuído ou utilizado sem
autorização expressa do titular. Consulte o arquivo [LICENSE](LICENSE) e os
[avisos de terceiros](THIRD_PARTY_NOTICES.md).
