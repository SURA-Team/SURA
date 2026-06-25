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

## Status

### V1.0 - Módulo de Autenticação

✅ **Implementado**

---

## Estrutura do Monorepo

```text
SURA/
├── apps/
│   └── web/                          # Frontend React + Vite + TypeScript
│       ├── src/
│       │   ├── App.tsx
│       │   └── app/
│       │       ├── pages/            # login, forgot-password, reset-password, dashboard
│       │       ├── services/auth/    # login.ts, forgot-password.ts, reset-password.ts
│       │       └── components/ui/    # Input, Button
│       └── package.json
├── docs/                             # Diagramas, contratos de API, documentação do módulo
├── infra/
│   ├── compose/
│   │   ├── .env.example
│   │   └── docker-compose.yml
│   └── docker/
│       ├── auth-api.Dockerfile
│       └── web.Dockerfile
├── packages/
│   └── python/
│       └── sura-common/              # Utilitários transversais Python
│           ├── src/sura_common/
│           └── pyproject.toml
├── services/
│   └── auth-api/                     # API de autenticação FastAPI
│       ├── src/auth_api/
│       │   ├── api/                  # Rotas, schemas, dependências
│       │   ├── application/          # Serviços, portas, lógica de negócio
│       │   ├── domain/               # Entidades e regras de domínio
│       │   └── infrastructure/       # Repositórios, e-mail, banco, migrations
│       ├── migrations/               # Alembic
│       ├── alembic.ini
│       └── pyproject.toml
├── scripts/
│   ├── create_admin_user.py
│   └── README.md
└── README.md
```

---

## Principais Aplicações e Serviços

### `services/auth-api`

API de autenticação em FastAPI. Responsável por:

- Login com access token e refresh token
- Refresh token com rotação atômica e detecção de reuse
- Gerenciamento de sessões
- Fluxo completo de reset de senha (solicitação e confirmação)
- Envio de e-mail de reset via SMTP (Mailpit em ambiente local)
- Auditoria de eventos de autenticação
- Rate limit por IP (Redis ou in-memory)
- CORS configurável
- Bootstrap de usuário admin/dev local
- Persistência em PostgreSQL (repositórios in-memory para testes e desenvolvimento)

**Endpoints disponíveis:**

| Método | Rota                          | Descrição                              |
|--------|-------------------------------|----------------------------------------|
| POST   | `/auth/login`                 | Autenticação com e-mail e senha        |
| POST   | `/auth/refresh`               | Rotação de refresh token               |
| POST   | `/auth/logout`                | Encerramento da sessão                 |
| GET    | `/auth/me`                    | Dados do usuário autenticado           |
| POST   | `/auth/session/confirm-activity` | Confirmação de atividade da sessão  |
| POST   | `/auth/password/forgot`       | Solicitação de reset de senha          |
| POST   | `/auth/password/reset`        | Confirmação de nova senha com token    |
| GET    | `/health`                     | Health check da aplicação              |

### `apps/web`

Aplicação web React + Vite + TypeScript. Telas implementadas:

| Rota                          | Tela                                   |
|-------------------------------|----------------------------------------|
| `/`                           | Login                                  |
| `/esqueci-minha-senha`        | Solicitação de reset de senha          |
| `/reset-password?token=...`   | Criação de nova senha via token        |
| `/dashboard`                  | Área autenticada (próximo módulo)      |

### `packages/python/sura-common`

Pacote Python compartilhado com utilitários transversais: erros, logging, respostas padronizadas e rastreamento.

---

## Pré-requisitos

- Docker e Docker Compose
- Node.js 18+ e npm (para desenvolvimento frontend local)
- Python 3.12+ e virtualenv (para testes e scripts locais)

---

## Configuração Local

### 1. Criar o arquivo `.env` local

```powershell
Copy-Item infra/compose/.env.example infra/compose/.env
```

Ajuste as variáveis conforme necessário. O arquivo `infra/compose/.env` é ignorado pelo Git e **nunca deve conter credenciais de ambientes compartilhados ou produtivos**.

### 2. Criar o virtualenv Python (opcional, para testes e scripts no host)

```bash
python -m venv .venv
.venv\Scripts\activate       # Windows
source .venv/bin/activate    # Linux/macOS
pip install -e "services/auth-api[dev]" -e "packages/python/sura-common"
```

---

## Subindo com Docker Compose

A stack local inclui PostgreSQL, Redis, Mailpit, Auth API e Frontend.

```bash
cd infra/compose
docker compose up -d --build
```

Para encerrar:

```bash
cd infra/compose
docker compose down
```

Para rebuildar apenas o Auth API:

```bash
cd infra/compose
docker compose up -d --build auth-api
```

**Portas locais:**

| Serviço    | Porta  | URL                          |
|------------|--------|------------------------------|
| Frontend   | `5173` | http://localhost:5173        |
| Auth API   | `8000` | http://localhost:8000/health |
| PostgreSQL | `5432` | —                            |
| Redis      | `6379` | —                            |
| Mailpit    | `8025` | http://localhost:8025        |
| Mailpit SMTP | `1025` | — (interno ao compose)     |

---

## Migrations

As migrations são gerenciadas pelo Alembic e devem ser aplicadas **dentro do container**, a partir do diretório correto da aplicação.

**Aplicar migrations:**

```bash
cd infra/compose
docker compose exec auth-api sh -lc "cd /app/services/auth-api && python -m alembic upgrade head"
```

**Verificar migration atual:**

```bash
cd infra/compose
docker compose exec auth-api sh -lc "cd /app/services/auth-api && python -m alembic current"
```

**Verificar tabela `password_reset_tokens`:**

```bash
cd infra/compose
docker compose exec postgres psql -U sura_local -d sura_local -c "\d password_reset_tokens"
```

> **Atenção:** Sempre execute o Alembic com `cd /app/services/auth-api` para garantir que o `alembic.ini` seja encontrado corretamente.

---

## Usuário Admin/Dev Local

O script `scripts/create_admin_user.py` cria o primeiro usuário administrador diretamente no banco, sem depender de rota HTTP, token ou sessão.

**Configuração via `infra/compose/.env`:**

```env
AUTH_DEV_USER_EMAIL=admin@sura.local
AUTH_DEV_USER_PASSWORD=Admin@123456
AUTH_DEV_USER_ID=dev-user-local
AUTH_DEV_USER_ROLES=admin
AUTH_DEV_USER_STATUS=ACTIVE
```

**Execução (Linux/macOS):**

```bash
python scripts/create_admin_user.py
```

**Execução no Windows com caminho de usuário com acento:**

```powershell
$env:PYTHONPATH = "C:\Users\Usuário\Desktop\SURA\services\auth-api\src;C:\Users\Usuário\Desktop\SURA\packages\python\sura-common\src"
python scripts/create_admin_user.py
```

Consulte também `scripts/README.md` para mais detalhes.

---

## Fluxos Principais

### Login

1. Acesse `http://localhost:5173`
2. Preencha e-mail e senha
3. Ao autenticar com sucesso, o sistema redireciona para `/dashboard`

O frontend envia `POST /auth/login` com `{ "Email": "...", "Password": "..." }`.

### Refresh Token

- O access token tem validade de 15 minutos (`900s`)
- O refresh token tem validade de 1 dia (`86400s`)
- A sessão tem validade de 1 hora (`3600s`); sessão expirada bloqueia o refresh mesmo que o refresh token ainda seja válido
- Todo refresh bem-sucedido rotaciona o refresh token e emite novo access token
- O valor bruto do refresh token nunca é persistido; apenas o hash é armazenado
- Reuse de refresh token já rotacionado é tratado como suspeita de comprometimento da sessão

### Reset de Senha

**Passo 1 — Solicitação:**

1. Na tela de login, clique em "Esqueci minha senha"
2. Informe o e-mail cadastrado e clique em "Enviar link de redefinição"
3. O backend cria um token, salva apenas o hash e envia o e-mail via SMTP

> A resposta é sempre genérica para não revelar se o e-mail existe.

**Passo 2 — E-mail local (Mailpit):**

1. Acesse `http://localhost:8025`
2. Abra o e-mail recebido
3. Copie o link de redefinição (contém o token bruto como parâmetro `?token=...`)

**Passo 3 — Nova senha:**

1. Acesse o link copiado (rota `/reset-password?token=...`)
2. Defina a nova senha seguindo as regras de segurança exibidas
3. Clique em "Salvar nova senha"
4. O sistema valida o token por hash, troca a senha, revoga sessões e refresh tokens ativos e redireciona para o login

**Segurança do fluxo:**

- O token bruto nunca é salvo no banco; apenas o hash SHA-256
- O token bruto aparece somente no e-mail enviado ao usuário
- O hash nunca é exposto em respostas de API
- Respostas públicas são genéricas para evitar enumeração de usuários
- O `NoOpPasswordResetEmailSender` é bloqueado em ambiente de produção
- Rate limit específico para as rotas de reset

---

## Variáveis de Ambiente

Todas as variáveis são configuradas em `infra/compose/.env` (criado a partir de `.env.example`).

### Banco de Dados

| Variável       | Descrição                                      |
|----------------|------------------------------------------------|
| `DATABASE_URL` | URL de conexão PostgreSQL (usada pelos scripts e pelo container) |
| `POSTGRES_DB`  | Nome do banco (usado pelo Docker Compose)      |
| `POSTGRES_USER` | Usuário do banco                              |
| `POSTGRES_PASSWORD` | Senha do banco                           |

### Aplicação

| Variável              | Descrição                                 |
|-----------------------|-------------------------------------------|
| `SURA_ENV`            | Ambiente (`development`, `production`)    |
| `SURA_LOG_LEVEL`      | Nível de log (`INFO`, `DEBUG`, etc.)      |

### Tokens e Sessão

| Variável                               | Padrão    | Descrição                                            |
|----------------------------------------|-----------|------------------------------------------------------|
| `JWT_SECRET`                           | —         | Segredo para assinar access tokens                   |
| `REFRESH_SECRET`                       | —         | Segredo para assinar refresh tokens                  |
| `JWT_ALGORITHM`                        | `HS256`   | Algoritmo JWT                                        |
| `ACCESS_TOKEN_TTL_SECONDS`             | `900`     | Validade do access token (15 min)                    |
| `REFRESH_TOKEN_TTL_SECONDS`            | `86400`   | Validade do refresh token (1 dia)                    |
| `SESSION_TTL_SECONDS`                  | `3600`    | Validade da sessão (1 hora)                          |
| `SESSION_ACTIVITY_PROMPT_AFTER_SECONDS`| `2700`    | Tempo para solicitar confirmação de atividade (45 min)|
| `REFRESH_ROTATION_ENABLED`             | `true`    | Habilita rotação de refresh token                    |

### Usuário Dev/Admin Local

| Variável                  | Descrição                                           |
|---------------------------|-----------------------------------------------------|
| `AUTH_DEV_USER_ENABLED`   | Habilita criação automática do usuário dev no boot  |
| `AUTH_DEV_USER_ID`        | ID do usuário dev                                   |
| `AUTH_DEV_USER_EMAIL`     | E-mail do usuário dev                               |
| `AUTH_DEV_USER_PASSWORD`  | Senha em texto puro (convertida pelo serviço)       |
| `AUTH_DEV_USER_ROLES`     | Roles do usuário dev (ex.: `admin`)                 |
| `AUTH_DEV_USER_STATUS`    | Status (`ACTIVE`, `INACTIVE`, `BLOCKED`)            |

### Reset de Senha

| Variável                                   | Padrão   | Descrição                                            |
|--------------------------------------------|----------|------------------------------------------------------|
| `PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND`  | `memory` | Backend do repositório de tokens (`memory`, `postgres`) |
| `PASSWORD_RESET_TOKEN_TTL_SECONDS`         | `1800`   | Validade do token de reset (30 min)                  |
| `PASSWORD_RESET_EMAIL_SENDER_BACKEND`      | `smtp`   | Backend de envio de e-mail (`noop`, `smtp`)          |
| `PASSWORD_RESET_EMAIL_FROM`                | —        | Endereço remetente                                   |
| `PASSWORD_RESET_URL_BASE`                  | —        | Base da URL do link de reset                         |
| `PASSWORD_FORGOT_RATE_LIMIT_MAX_REQUESTS`  | `5`      | Máximo de solicitações de forgot por janela          |
| `PASSWORD_FORGOT_RATE_LIMIT_WINDOW_SECONDS`| `300`    | Janela de rate limit do forgot (segundos)            |
| `PASSWORD_RESET_RATE_LIMIT_MAX_REQUESTS`   | `5`      | Máximo de tentativas de reset por janela             |
| `PASSWORD_RESET_RATE_LIMIT_WINDOW_SECONDS` | `300`    | Janela de rate limit do reset (segundos)             |

### SMTP

| Variável               | Padrão     | Descrição                              |
|------------------------|------------|----------------------------------------|
| `SMTP_HOST`            | `mailpit`  | Host SMTP                              |
| `SMTP_PORT`            | `1025`     | Porta SMTP                             |
| `SMTP_USERNAME`        | —          | Usuário SMTP (opcional em dev local)   |
| `SMTP_PASSWORD`        | —          | Senha SMTP (opcional em dev local)     |
| `SMTP_USE_TLS`         | `false`    | Habilita TLS direto                    |
| `SMTP_STARTTLS`        | `false`    | Habilita STARTTLS                      |
| `SMTP_TIMEOUT_SECONDS` | `10`       | Timeout de conexão SMTP                |

### Redis e Rate Limit

| Variável             | Padrão                    | Descrição                            |
|----------------------|---------------------------|--------------------------------------|
| `REDIS_URL`          | `redis://redis:6379/0`    | URL de conexão Redis                 |
| `RATE_LIMIT_BACKEND` | `redis`                   | Backend de rate limit (`redis`, `memory`) |

### Frontend

| Variável           | Padrão                    | Descrição                          |
|--------------------|---------------------------|------------------------------------|
| `VITE_API_BASE_URL`| `http://localhost:8000`   | URL base da API consumida pelo frontend |

---

## Testes

### Backend

```bash
# A partir da raiz, com o virtualenv ativado:
python -m ruff check services/auth-api/src services/auth-api/tests
python -m pytest services/auth-api -q

# Ou diretamente no diretório do serviço:
cd services/auth-api
python -m ruff check .
python -m pytest tests/unit -q
python -m pytest tests/contract -q
python -m pytest -q
```

### Pacote Compartilhado

```bash
python -m pytest packages/python/sura-common -q
```

### Frontend

```bash
cd apps/web
npm install
npm run lint
npm run build
npm test
```

---

## CI/CD

Os workflows ficam em `.github/workflows/`.

O workflow `CI` detecta mudanças por área antes de executar os jobs. Quando possível, somente os projetos afetados rodam lint, testes, build ou build de imagem Docker.

Jobs principais:

- **Frontend lint/test/build**: acionado por mudanças em `apps/web/`
- **Python lint/test sura-common**: acionado por mudanças em `packages/python/sura-common/`
- **Python lint/test auth-api**: acionado por mudanças em `services/auth-api/` ou `packages/python/sura-common/`
- **Testes de contrato**: acionado por mudanças em contratos, rotas HTTP ou envelopes de resposta
- **Build de imagens Docker**: acionado por mudanças em infraestrutura Docker ou projetos empacotados

O workflow `CD` promove ambientes na ordem: `DEV → HML → PRD`. As etapas de deploy são placeholders e serão substituídas pelos comandos reais quando a infraestrutura de entrega estiver definida.

---

## Troubleshooting

### `relation "password_reset_tokens" does not exist`

**Causa:** Migration não foi aplicada ou a imagem Docker está desatualizada.

**Solução:**

```bash
cd infra/compose
docker compose up -d --build auth-api
docker compose exec auth-api sh -lc "cd /app/services/auth-api && python -m alembic upgrade head"
```

---

### `No 'script_location' key found in configuration`

**Causa:** Alembic foi executado fora do diretório `/app/services/auth-api` dentro do container.

**Solução:** Sempre prefixe com `cd /app/services/auth-api`:

```bash
docker compose exec auth-api sh -lc "cd /app/services/auth-api && python -m alembic upgrade head"
```

---

### Login local falhando com `AUTH_LOGIN_FAILED`

Verifique:

1. Se o usuário foi criado — execute `scripts/create_admin_user.py`
2. Se `AUTH_DEV_USER_ENABLED=true` na variável de ambiente (habilita criação automática no boot)
3. Se a senha não foi alterada pelo fluxo de reset (nesse caso, crie novamente via script)

---

### E-mail não aparece no Mailpit

Verifique:

1. `PASSWORD_RESET_EMAIL_SENDER_BACKEND=smtp` no `.env`
2. `SMTP_HOST=mailpit` no `.env`
3. Auth API foi rebuiltado após a última mudança de configuração
4. Mailpit acessível em `http://localhost:8025`

---

### Link `localhost:5173/reset-password` recusando conexão

O frontend precisa estar rodando. O backend pode ser testado via Postman ou curl mesmo sem o frontend.

---

### `ModuleNotFoundError` ao rodar scripts no Windows com caminho de usuário com acento

**Causa:** O Python não encontra os módulos internos do projeto devido ao caminho do usuário.

**Solução:**

```powershell
$env:PYTHONPATH = "C:\Users\Usuário\Desktop\SURA\services\auth-api\src;C:\Users\Usuário\Desktop\SURA\packages\python\sura-common\src"
python scripts/create_admin_user.py
```

---

## Segurança e Boas Práticas

- Nunca commitar `infra/compose/.env` — ele está no `.gitignore`
- Nunca usar `AUTH_DEV_USER_ENABLED=true` em produção
- Nunca usar `PASSWORD_RESET_EMAIL_SENDER_BACKEND=noop` em produção
- Usar segredos fortes para `JWT_SECRET` e `REFRESH_SECRET` em todos os ambientes não-locais
- O token bruto de reset nunca é persistido no banco; apenas o hash SHA-256
- Respostas de API para o fluxo de reset são sempre genéricas para evitar enumeração de usuários

---

## Fluxo de Desenvolvimento

Novos microserviços devem seguir o mesmo padrão: código em `services/<nome>/`, dependências em `pyproject.toml` e testes isolados no diretório do próprio serviço.

O pacote `sura-common` deve conter apenas utilitários genuinamente transversais; lógica de negócio específica de um serviço não deve residir ali.

Para o frontend, componentes reutilizáveis ficam em `src/app/components/ui/`, serviços de integração com a API ficam em `src/app/services/`, e cada tela tem seu próprio diretório em `src/app/pages/`.
