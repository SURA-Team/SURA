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
OpenAPI e Tasks — é o repositório
[`docs-sura`](https://github.com/SURA-Team/docs-sura). Este README descreve
somente como trabalhar no código deste repositório. A pasta `docs/dev/` é
documentação legada e não deve ser usada como fonte; as instruções para agentes
de IA estão em [`AGENTS.md`](AGENTS.md).

---

## Convencao de Comandos

Os comandos de desenvolvimento devem ser executados de acordo com a estrutura
real de cada projeto. O frontend fica em `apps/web/` e, no estado atual do
repositorio, deve ser acionado com `npm --prefix apps/web`.

### Frontend

```bash
npm --prefix apps/web run dev
npm --prefix apps/web run test
npm --prefix apps/web run build
npm --prefix apps/web run lint
```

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
| Web | `5173` | `http://localhost:5173` |
| Auth API | `8000` | `http://localhost:8000/health` |
| PostgreSQL | `5432` | `pg_isready` interno |
| Redis | `6379` | `redis-cli ping` interno |

### CI/CD

Os workflows ficam em `.github/workflows/`.

O workflow `CI` detecta mudancas por area antes de executar os jobs. Quando
possivel, somente os projetos afetados rodam lint, testes, build ou build de
imagem Docker.

Jobs principais:

- `Frontend lint/test/build`: roda quando `apps/web/` ou configuracao raiz do
  workspace JavaScript muda.
- `Python lint/test sura-common`: roda quando `packages/python/sura-common/`
  muda.
- `Python lint/test auth-api`: roda quando `services/auth-api/` ou
  `packages/python/sura-common/` muda.
- `Testes de contrato`: roda quando contratos, rotas HTTP ou envelopes de
  resposta mudam.
- `Build de imagens Docker`: roda quando infraestrutura Docker ou projetos
  empacotados por imagem mudam.
- `Scanning de dependencias`: job preparado, mas desativado ate a base de
  dependencias estabilizar.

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
|   `-- web/
|       |-- public/
|       |-- src/
|       |-- package-lock.json
|       |-- package.json
|       |-- tsconfig.json
|       `-- vite.config.ts
|-- docs/
|-- infra/
|   |-- compose/
|   |   |-- .env.example
|   |   `-- docker-compose.yml
|   `-- docker/
|       |-- auth-api.Dockerfile
|       `-- web.Dockerfile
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
