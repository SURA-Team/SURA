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

### V1.0 - Módulo de Autenticação e Acesso

📌 **Em desenvolvimento**

---

## Convencao de Comandos

Os comandos de desenvolvimento devem ser expostos a partir da raiz do monorepo
sempre que possivel. O frontend fica em `apps/web/` e pode ser acionado pelo
workspace npm raiz.

### Frontend

```bash
npm run web:dev
npm run web:test
npm run web:build
npm run web:lint
```

### Backend

O servico de autenticacao fica em `services/auth-api/` e possui configuracao
propria em `pyproject.toml`. Os testes podem ser executados a partir da raiz:

```bash
.\.venv\Scripts\python -m pytest services/auth-api
```

#### Refresh Token no `auth-api`

- O `JwtTokenService` gera refresh token para renovação de sessão sem exigir novo login.
- A validade do refresh token é de 1 hora.
- O token continua válido até o instante exato em que completa 1 hora; após esse limite, deve ser rejeitado.
- O refresh token fica vinculado ao usuário e à sessão informada na emissão.
- O valor bruto do refresh token não é persistido; somente o hash é armazenado no registro salvo pelo serviço.
- A implementação atual reutiliza o mesmo refresh token após validação bem-sucedida, evitando rotação por padrão no nível de serviço.
- O contrato HTTP público da rota de refresh ainda não foi formalizado no código deste repositório; nesta etapa, a implementação ficou restrita ao serviço de aplicação e aos testes automatizados do `auth-api`.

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
|-- package.json
`-- README.md
```
