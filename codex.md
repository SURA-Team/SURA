# Instruções CODEX

## Contexto do projeto

O S.U.R.A. (Sistema Unificado Rede Andrade) é uma plataforma corporativa interna da Rede Andrade para centralizar pessoas, processos, documentos, comunicação, operação e rastreabilidade em um ambiente único, seguro e escalável.

O foco técnico atual do repositório está no módulo de Autenticação e Acesso. Esse módulo é a primeira base para a separação do backend Python em microserviços e deve ser tratado como domínio crítico, pois envolve credenciais, sessão, tokens, auditoria e dados pessoais.

A pasta `docs/` é a fonte funcional e arquitetural do projeto. Antes de implementar mudanças relevantes, o Codex deve consultar principalmente:

- `docs/dev/Documentação do Projeto/PRD - Product Requirements Document-20260330115843.md`
- `docs/dev/Documentação do Projeto/HLD - High Level Design-20260330115831.md`
- `docs/dev/Documentação do Projeto/Documento de Regras de Negócio-20260330115852.md`
- `docs/dev/Documentação do Projeto/Fluxos Complementares de Autenticação-20260330115901.md`
- `docs/dev/Documentação do Projeto/Monitoramento, Observabilidade e Auditoria-20260330115909.md`
- `docs/dev/Documentação do Projeto/Segurança e conformidade-20260330115928.md`
- `docs/dev/Documentação do Projeto/Documentação CI-CD-20260330115957.md`

Quando houver conflito entre documentos, priorizar nesta ordem:

1. PRD e regras de negócio aprovadas.
2. HLD e documentação de arquitetura.
3. Documentos de segurança, observabilidade, CI/CD e infraestrutura.
4. README e código existente.

### Escopo resumido

Dentro do escopo atual:

- login e logout;
- autenticação por e-mail e senha;
- geração, validação, renovação e revogação de tokens;
- controle de sessão;
- redefinição e alteração de senha;
- controle de acesso por perfil/permissão;
- bloqueio por tentativas inválidas;
- auditoria de eventos de autenticação e autorização;
- logs estruturados, rastreabilidade e conformidade com LGPD;
- integração futura com serviços de usuários, permissões, auditoria e notificação.

Fora do escopo direto do `auth-api`:

- cadastro completo de usuários;
- gestão detalhada de perfis e permissões como fonte de verdade;
- envio direto de e-mail/SMS como responsabilidade permanente do serviço de autenticação;
- armazenamento de segredos em código ou arquivos versionados;
- acesso direto ao banco de outro microserviço.

### Requisitos funcionais de referência

- `RF-A01`: Autenticação por Login e Senha
- `RF-A02`: Geração de Access Token
- `RF-A03`: Geração de Refresh Token
- `RF-A04`: Renovação de Token
- `RF-A05`: Logout e Invalidação de Sessão
- `RF-A06`: Redefinição de Senha
- `RF-A07`: Controle de Acesso por Perfil
- `RF-A08`: Bloqueio por Tentativas Inválidas
- `RF-A09`: Registro de Tentativas de Login
- `RF-A10`: Registro de Bloqueio de Usuário
- `RF-A11`: Registro de Redefinição/Alteração de Senha
- `RF-A12`: Registro de Geração e Renovação de Tokens
- `RF-A13`: Registro de Logout
- `RF-A14`: Registro de Tentativas de Acesso Negado

### Requisitos não funcionais de referência

Segurança:

- `RNF-SEG-01`: Armazenamento Seguro de Senhas
- `RNF-SEG-02`: Criptografia de Credenciais em Trânsito
- `RNF-SEG-03`: Assinatura Digital de Tokens
- `RNF-SEG-04`: Emissão Condicionada de Tokens
- `RNF-SEG-05`: Invalidação de Sessão
- `RNF-SEG-06`: Controle de Acesso por Perfil
- `RNF-SEG-07`: Usuários Inativos Não Autenticam

Disponibilidade:

- `RNF-DISP-01`: Disponibilidade do Serviço
- `RNF-DISP-02`: Redundância do Serviço
- `RNF-DISP-03`: Alta Disponibilidade para Emissão de Token

Desempenho:

- `RNF-DESP-01`: Tempo Máximo de Resposta de Login
- `RNF-DESP-02`: Tempo Máximo de Validação de Token
- `RNF-DESP-03`: Escalabilidade

LGPD:

- `RNF-LGPD-01`: Proteção de Dados Sensíveis em Logs
- `RNF-LGPD-02`: Tratamento Adequado de Dados Pessoais
- `RNF-LGPD-03`: Minimização de Dados

Auditoria:

- `RNF-AUD-01`: Retenção e Armazenamento de Logs
- `RNF-AUD-02`: Rastreabilidade e Correlação de Eventos
- `RNF-AUD-03`: Integridade e Imutabilidade dos Logs
- `RNF-AUD-04`: Controle de Acesso aos Logs
- `RNF-AUD-05`: Sincronização de Tempo
- `RNF-AUD-06`: Padronização de Formato e Campos Obrigatórios

### Regras de negócio de referência

- `RB-AUT-001` a `RB-AUT-008`: Login e acesso
- `RB-AUT-009` a `RB-AUT-012`: Token de acesso
- `RB-AUT-013` a `RB-AUT-015`: Token de atualização
- `RB-AUT-016` a `RB-AUT-020`: Renovação de token
- `RB-AUT-021` a `RB-AUT-023`: Logout e controle de sessão
- `RB-AUT-024` a `RB-AUT-027`: Redefinição e gerenciamento de senha
- `RB-AUT-028` a `RB-AUT-031`: Controle de acesso por perfil e permissão
- `RB-AUT-032` a `RB-AUT-034`: Bloqueio por tentativas inválidas
- `RB-AUT-035` a `RB-AUT-045`: Auditorias de autenticação e autorização
- `RB-AUT-046` a `RB-AUT-053`: Segurança, privacidade e rastreabilidade

### Fluxos principais de referência

- Login com credenciais válidas.
- Login com senha incorreta.
- Login com usuário inativo.
- Login com usuário bloqueado.
- Bloqueio temporário por excesso de tentativas inválidas.
- Validação de access token.
- Renovação por refresh token.
- Rejeição de refresh token inválido, expirado ou revogado.
- Logout com invalidação de sessão/token.
- Solicitação e confirmação de redefinição de senha.
- Registro de auditoria para sucesso, falha e acesso negado.

### Entidades de domínio citadas

- `User`
- `Session`
- `RefreshToken`
- `LoginAttempt`
- `UserLock`
- `PasswordResetRequest`
- `AuditLog`
- `Role`
- `Permission`
- `UserRole`
- `RolePermission`

### Stack e infraestrutura de referência

- Frontend: React, Vite e TypeScript.
- Backend: Python, APIs REST e microserviços.
- Banco de dados: PostgreSQL, preferencialmente Amazon RDS nos ambientes AWS.
- Cache/rate limit: Redis.
- Tokens: JWT para access token e refresh token persistido como hash.
- Hash de senha: bcrypt no código atual; Argon2id pode ser avaliado como evolução.
- Containerização: Docker.
- Cloud: AWS na região `sa-east-1`.
- Observabilidade: CloudWatch Logs, CloudTrail, S3 de auditoria, SNS e AWS X-Ray/OpenTelemetry.
- Segredos: AWS Secrets Manager ou mecanismo equivalente por ambiente.

### Observabilidade, auditoria e segurança

- Logs devem ser JSON estruturado.
- Campos mínimos esperados: `timestamp`, `level`, `service`, `env`, `message`, `request_id`.
- Campos recomendados: `http_method`, `path`, `status_code`, `latency_ms`, `trace_id`, `span_id`.
- Logs não podem conter senha, tokens completos, chaves, secrets ou dados sensíveis sem mascaramento.
- Toda operação crítica de autenticação deve gerar evento de auditoria.
- Toda comunicação em ambiente real deve usar HTTPS/TLS.
- Credenciais devem ter rotação e menor privilégio.
- Acesso administrativo em AWS deve usar MFA e preferencialmente Session Manager.

### Ambientes e entrega

- Ambientes previstos: DEV, HML/QA e PRD.
- Promoção recomendada: DEV -> HML/QA -> PRD.
- Branches documentadas: `main`, `develop`, `feature/*`, `hotfix/*`, `release/*`.
- Deploy em produção deve ser controlado e com aprovação.
- Estratégias aceitas: Blue/Green, Rolling Update, Canary e Recreate para DEV.
- Quality gates esperados: testes, build, lint, cobertura mínima e ausência de vulnerabilidades críticas.
- Versionamento recomendado: SemVer.

### Diretrizes para o Codex

- Ler este arquivo e a documentação em `docs/` antes de alterar arquitetura.
- Preservar mensagens de erro neutras em autenticação para evitar enumeração de usuários.
- Manter respostas e erros alinhados ao envelope padronizado do backend.
- Tratar segurança, auditoria e LGPD como requisitos de primeira ordem.
- Não misturar migração estrutural com implementação de novas regras funcionais.
- Ao implementar microserviços, definir ownership, contrato e testes antes da integração.
- Ao tocar em autenticação, revisar impactos em sessão, tokens, auditoria, logs e rate limit.
- Manter comentários em código, arquivos de configuração, exemplos e documentação técnica em português, considerando que a equipe ainda não possui inglês técnico avançado.

## Plano de Monorepo - SURA

O objetivo é planejar a migracao do repositorio SURA para uma estrutura de monorepo, mantendo o frontend React/Vite e separando o backend Python em microservicos evolutivos.

Este documento deve orientar as proximas alteracoes feitas por Codex ou por desenvolvedores humanos. A migracao estrutural ainda nao deve ser executada sem uma etapa separada de implementacao.

## Estado atual observado

```text
SURA/
|-- backend/
|   |-- model/
|   |   |-- api_response.py
|   |   `-- user.py
|   |-- services/
|   |   |-- auth_service.py
|   |   |-- password_service.py
|   |   `-- response_builder.py
|   `-- tests/
|       `-- unit/
|           `-- services/
|               |-- test_auth_service.py
|               `-- test_password_service.py
|-- frontend/
|   |-- src/
|   |-- package.json
|   |-- package-lock.json
|   `-- vite.config.ts
|-- docs/
|-- README.md
`-- .gitignore
```

Resumo tecnico:

- O frontend ja usa React, Vite, TypeScript, Vitest e Storybook.
- O backend atual contem regras iniciais do modulo de autenticacao, com testes unitarios.
- O backend ainda nao possui `pyproject.toml`, `requirements.txt`, servidor HTTP versionado ou configuracao formal de pacote.
- A documentacao existente aponta uma arquitetura com Auth API Python, PostgreSQL, Redis, JWT, refresh token persistido, auditoria e observabilidade.

## Estrutura alvo planejada

```text
SURA/
|-- apps/
|   `-- web/
|       |-- src/
|       |-- public/
|       |-- package.json
|       |-- package-lock.json
|       |-- vite.config.ts
|       `-- tsconfig.json
|-- services/
|   |-- auth-api/
|   |   |-- src/
|   |   |   `-- auth_api/
|   |   |       |-- api/
|   |   |       |-- application/
|   |   |       |-- domain/
|   |   |       |-- infrastructure/
|   |   |       |-- config/
|   |   |       `-- main.py
|   |   |-- tests/
|   |   |-- pyproject.toml
|   |   |-- Dockerfile
|   |   `-- README.md
|   |-- users-api/
|   |   |-- src/
|   |   |-- tests/
|   |   |-- pyproject.toml
|   |   |-- Dockerfile
|   |   `-- README.md
|   |-- permissions-api/
|   |   |-- src/
|   |   |-- tests/
|   |   |-- pyproject.toml
|   |   |-- Dockerfile
|   |   `-- README.md
|   |-- audit-api/
|   |   |-- src/
|   |   |-- tests/
|   |   |-- pyproject.toml
|   |   |-- Dockerfile
|   |   `-- README.md
|   `-- notification-api/
|       |-- src/
|       |-- tests/
|       |-- pyproject.toml
|       |-- Dockerfile
|       `-- README.md
|-- packages/
|   |-- python/
|   |   `-- sura-common/
|   |       |-- src/
|   |       |   `-- sura_common/
|   |       |       |-- responses/
|   |       |       |-- logging/
|   |       |       |-- errors/
|   |       |       `-- tracing/
|   |       |-- tests/
|   |       `-- pyproject.toml
|   `-- ts/
|       |-- ui/
|       |-- api-client/
|       `-- config/
|-- infra/
|   |-- docker/
|   |-- compose/
|   `-- terraform/
|-- scripts/
|-- docs/
|-- .github/
|   `-- workflows/
|-- .env.example
|-- .gitignore
|-- README.md
`-- codex.md
```

## Responsabilidade dos diretorios

### `apps/`

Aplicacoes executaveis voltadas ao usuario final.

- `apps/web`: aplicacao React/Vite atualmente em `frontend/`.
- Nao deve conter regras de negocio do backend.
- Deve consumir APIs por contratos HTTP bem definidos.

### `services/`

Microservicos Python independentes, cada um com seu proprio pacote, testes, dependencias e deploy.

- Cada servico deve poder ser testado e empacotado isoladamente.
- Cada servico deve possuir ownership claro de dominio e dados.
- Um servico nao deve acessar diretamente o banco de outro servico.
- Integracao entre servicos deve ocorrer por API, eventos ou contratos explicitamente documentados.

### `packages/`

Codigo compartilhado, pequeno e transversal.

Permitido:

- envelopes padronizados de resposta;
- erros base;
- utilitarios de logs estruturados;
- propagacao de `correlation-id`/`trace-id`;
- clientes HTTP gerados ou escritos sobre contratos estaveis;
- componentes visuais reutilizaveis no frontend.

Nao permitido:

- regras de negocio especificas de um microservico;
- acesso direto a banco de dados de servicos;
- dependencias circulares;
- "atalhos" que acoplem dominios separados.

### `infra/`

Arquivos de infraestrutura local e futura infraestrutura como codigo.

- `infra/compose`: composicoes locais para desenvolvimento.
- `infra/docker`: arquivos auxiliares de container.
- `infra/terraform`: infraestrutura cloud quando o projeto chegar nessa etapa.

### `docs/`

Documentacao funcional, tecnica, arquitetural e historica. Deve ser preservada durante a migracao.

## Microservicos planejados

### `auth-api`

Primeiro microservico a ser criado, derivado do backend atual.

Responsabilidades:

- login e logout;
- emissao e validacao de access token;
- emissao, rotacao, revogacao e validacao de refresh token;
- controle de sessao;
- redefinicao e alteracao de senha;
- bloqueio temporario por tentativas invalidas;
- publicacao ou envio de eventos de auditoria relacionados a autenticacao.

Codigo atual que tende a migrar para este servico:

- `backend/model/user.py` -> `services/auth-api/src/auth_api/domain/user.py`
- `backend/services/auth_service.py` -> `services/auth-api/src/auth_api/application/auth_service.py`
- `backend/services/password_service.py` -> `services/auth-api/src/auth_api/application/password_service.py`
- testes de autenticacao -> `services/auth-api/tests/unit/`

### `users-api`

Servico responsavel por cadastro e gestao de usuarios como fonte de verdade cadastral.

Responsabilidades previstas:

- usuarios;
- status cadastral;
- dados funcionais minimos;
- vinculos com hoteis, setores ou hierarquia quando o modulo de cadastros avancar.

Observacao: o HLD atual indica que a gestao completa de usuarios esta fora do escopo do modulo de autenticacao. Por isso, `auth-api` deve consultar ou sincronizar dados de usuario sem virar dono do cadastro completo.

### `permissions-api`

Servico responsavel por perfis, permissoes e autorizacao.

Responsabilidades previstas:

- roles;
- permissions;
- vinculos usuario-perfil;
- vinculos perfil-permissao;
- avaliacao de permissao por recurso/acao;
- suporte a cache para baixa latencia.

### `audit-api`

Servico responsavel por trilhas de auditoria e eventos de seguranca.

Responsabilidades previstas:

- receber eventos estruturados;
- persistir logs/auditoria conforme politica;
- garantir campos minimos: timestamp, event_type, result, user_id quando aplicavel, origin, trace_id;
- impedir persistencia de senha, tokens completos e segredos.

### `notification-api`

Servico responsavel por notificacoes externas.

Responsabilidades previstas:

- e-mail de redefinicao de senha;
- SMS quando adotado;
- notificacoes ao suporte em bloqueios ou excesso de acessos negados;
- templates e politicas de envio.

## Padrao interno sugerido para servicos Python

Cada microservico deve seguir uma divisao clara:

```text
src/<service_package>/
|-- api/
|   |-- routes/
|   |-- schemas/
|   `-- dependencies.py
|-- application/
|   |-- services/
|   `-- use_cases/
|-- domain/
|   |-- entities/
|   |-- value_objects/
|   `-- policies/
|-- infrastructure/
|   |-- repositories/
|   |-- database/
|   |-- external_clients/
|   `-- messaging/
|-- config/
|   `-- settings.py
`-- main.py
```

Diretrizes:

- `domain` nao deve depender de frameworks HTTP, banco ou fila.
- `application` orquestra casos de uso e regras do servico.
- `infrastructure` implementa persistencia, clientes externos e integracoes.
- `api` expoe contratos HTTP e valida payloads.
- `tests/unit` testa dominio e aplicacao.
- `tests/integration` testa banco, API e integracoes controladas.

## Padrao de API

Manter envelope padronizado:

```json
{
  "success": true,
  "data": {}
}
```

```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "Mensagem segura para o consumidor.",
    "details": {}
  }
}
```

Regras:

- Mensagens de erro de login e reset de senha devem evitar enumeracao de usuarios.
- Detalhes tecnicos devem ir para logs estruturados, nao para resposta publica.
- Toda requisicao entre servicos deve propagar `correlation-id` ou `trace-id`.
