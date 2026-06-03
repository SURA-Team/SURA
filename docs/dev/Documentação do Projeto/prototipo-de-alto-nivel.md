# Protótipo de Alto Nível

## 1\. Identificação do Documento

**Projeto:** S.U.R.A. — Sistema Unificado Rede Andrade
**Documento:** Protótipo de Alto Nível (HLD)
**Versão:** 1.0
**Data:** 05/03/2026
**Status:** Em elaboração

## 2\. Objetivo e Escopo

### 2.1 Objetivo

Este documento descreve a arquitetura em alto nível (High Level Design) do S.U.R.A., cobrindo:

- Componentes e responsabilidades macro;
- Integrações principais;
- Fluxos de autenticação e controle de sessão;
- Decisões técnicas relevantes (JWT, Refresh Token, hashing de senha, RBAC);
- Requisitos de segurança e não funcionais;
- Premissas, restrições e pontos de evolução.

### 2.2 Escopo (o que está dentro do módulo)

#### 2.2.1 Autenticação e Acesso

O módulo contempla:

- **Login/Logout**;
- **Emissão e validação de tokens** (Access Token JWT e Refresh Token persistido);
- **Controle de sessão** (sessões por dispositivo/origem);
- **Renovação de tokens** via refresh token como fallback após expiração do access token ou HTTP 401 por token expirado;
- **Redefinição e alteração de senha**;
- **Rate limiting e bloqueio** por tentativas inválidas;
- **Auditoria e logs** de eventos de autenticação/autorizações.

### 2.3 Fora de escopo (dependências externas)

#### 2.3.1 Autenticação e Acesso

O módulo não contempla:

- **Cadastro/gestão completa de usuários** (módulo específico);
- **Gestão detalhada de perfis e permissões** (módulo de Perfis e Acessos), consumido/integrado pelo Auth.

## 3\. Visão Geral da Arquitetura

### 3.1 Stack e principais decisões

- **Frontend:** React
- **Backend:** Python
- **Banco de Dados:** PostgreSQL
- **Tokens:** JWT (Access Token) + Refresh Token persistido por hash e rotacionado a cada refresh bem-sucedido
- **Cache/Rate Limit:** Redis
- **Observabilidade:** CloudWatch Logs

### 3.2 Estratégia de tokens e sessão

- **Access Token (JWT):** curto, com validade de 15 minutos (900 segundos), assinado e validado a cada requisição protegida. Deve estar vinculado à sessão, preferencialmente por `sessionId` ou claim equivalente.
- **Refresh Token:** armazenado de forma segura por hash, **vinculado a User + Session**, com validade de 1 dia (86400 segundos). Todo refresh bem-sucedido deve rotacionar o refresh token e retornar o novo valor ao frontend.
- **Sessão:** representa o contexto do login/dispositivo (IP, user-agent, timestamps, status) e possui validade de 1 hora (3600 segundos). A sessão é diferente do refresh token; sessão expirada bloqueia refresh mesmo quando o refresh token ainda está dentro do TTL de 1 dia.
- **Cronômetro no frontend:** apenas UX. O backend é a fonte de verdade sobre validade da sessão.

### 3.3 Modelo de dados (visão macro)

Entidades principais:

- `User`, `Session`, `RefreshToken`, `LoginAttempt`, `UserLock`, `PasswordResetRequest`, `AuditLog`, `Role`, `Permission`, `UserRole`, `RolePermission`.

## 4\. Diagrama Macro de Componentes

> **_Referência:_**
> Arquitetura de solução — C4 Nível 1: Contexto

Arquitetura de solução — C4 Nível 2: Containers

Arquitetura de solução — C4 Nível 3: Componentes (Auth API)

### 4.1 Visão de Contexto (C4 — Nível 1)

**Atores:** Usuário, Administrador, Visitante
**Sistemas externos/integrados:**

- Serviço de RBAC/Permissões (Perfis e Hierarquia)
- Serviço de Email/SMS (para reset de senha)
- Audit & Logs (plataforma de observabilidade)

### 4.2 Visão de Containers (C4 — Nível 2)

- **Browser** → **React Web App**
- **AWS ALB** → **Nginx Reverse Proxy** → **Python Auth API (stateless)**
- **Redis** (cache/rate limit)
- **PostgreSQL (RDS)** (persistência de usuários, sessões, tokens, auditoria)
- **CloudWatch Logs** (logs, trilhas e auditoria)

### 4.3 Visão de Componentes (C4 — Nível 3 — Auth API)

Principais componentes internos:

- **Controllers**
  - `AuthController` — endpoints de login, refresh, confirmação de atividade, logout, reset/alteração de senha
- **Services**
  - `AuthService` — orquestra o login e decisões de autenticação
  - `AuthorizationService` — validações RBAC/permissões
  - `RateLimitService` — limites e proteção contra brute force
  - `PasswordService` — hashing/verificação e políticas de senha
  - `TokenService` — emissão/validação/refresh e rotação de tokens
  - `AuditService` — geração e envio de eventos estruturados
- **Repositories**
  - `UserRepository`
  - `TokenRepository`
  - `AuditRepository`

## 5\. Fluxos Principais

### 5.1 Login (validação de credenciais e status)

> **_Referência:_**

**Endpoint sugerido:** `POST /auth/login`

**Passos macro:**

1. Frontend envia **email + senha**.
2. Auth API aplica **rate limit** (por IP/identificador) e valida payload.
3. Auth API busca usuário por email (UserRepository).
4. Valida:
   - **Status do usuário** (ATIVO vs INATIVO/BLOQUEADO);
   - Se há **UserLock ativo** (bloqueio temporário).
5. Valida senha:
   - `PasswordService.checkPassword(plain, passwordHash)`
6. Em caso de falha:
   - Registra `LoginAttempt` e evento `audit` com motivo padronizado;
   - Incrementa contagem de falhas; se exceder limite (ex.: 5), cria `UserLock`.
7. Em caso de sucesso:
   - Cria/atualiza `Session` (contexto IP/user-agent);
   - Emite **Access Token (JWT)** e **Refresh Token**;
   - Persiste Refresh Token como **hash** vinculado à sessão/usuário;
   - Registra evento `login_success` e `token_emitido`.
8. Retorna `200` com tokens e metadados mínimos.

**Saídas:**

- `access_token` (JWT)
- `refresh_token` (string opaca; somente hash é persistido)
- `expires_in`, `refresh_expires_in`, `token_type`, `session_id`, `session_expires_at`, `session_expires_in`, `activity_prompt_after`

### 5.2 Geração de Access Token e Refresh Token

**Responsável:** `TokenService`

**Access Token (JWT):**

- Claims mínimas:
  - `sub` (userId)
  - `roles` (lista de roles ativas) e/ou `perms` (opcional, se decidido)
  - `iat`, `exp`
  - `iss`, `aud` (quando aplicável)
- Assinatura:
  - HMAC (HS256)
- Expiração:
  - 15 minutos (900 segundos).

**Refresh Token:**

- Token opaco gerado por CSPRNG ou mecanismo equivalente seguro;
- Persistência: **somente hash** (`tokenHash`);
- Expiração: 1 dia (86400 segundos);
- Rotação: obrigatória em todo refresh bem-sucedido;
- Campos típicos:
  - `issuedAt`, `expiresAt`, `revokedAt`, `replacedByTokenId`, `reuseDetectedAt`, `sessionId`, `userId`, `status`.

### 5.3 Refresh de sessão

> **_Referência:_**

**Endpoint sugerido:** `POST /auth/refresh`

**Política atualizada:**

- Requer refresh token válido, não expirado e não revogado;
- Deve estar **vinculado ao usuário + sessão**;
- Deve validar que a sessão continua ativa e dentro da validade de 1 hora;
- Deve negar refresh quando a sessão estiver expirada, revogada ou comprometida, mesmo se o refresh token ainda estiver dentro do TTL de 1 dia;
- Deve rotacionar o refresh token em todo refresh bem-sucedido;
- Deve ser acionado como fallback quando o access token expirar ou quando uma requisição protegida receber HTTP 401 por token expirado;
- Não deve ser chamado proativamente por timer apenas porque se passaram 15 minutos;
- Se usuário estiver INATIVO/BLOQUEADO → negar.

**Passos macro:**

1. Frontend envia o refresh token atual no body JSON.
2. Auth API valida estrutura, assinatura e faz lookup por `tokenHash`.
3. Valida:
   - expiração/revogação;
   - vínculo com sessão e usuário;
   - status da sessão;
   - expiração da sessão;
   - status do usuário.
4. **Detecção de reuse**:
   - se token já foi rotacionado/replaced → tratar como possível comprometimento:
     - revogar cadeia de tokens da sessão;
     - encerrar e marcar sessão como comprometida;
     - emitir auditoria de segurança.
5. Marca o refresh token atual como rotacionado, revogado ou substituído e registra `replacedByTokenId` quando o modelo suportar.
6. Emite novo refresh token vinculado à mesma sessão.
7. Emite novo access token vinculado à sessão.
8. Aplica rate limit por Redis, com limite inicial de 5 tentativas por minuto por combinação de UserId e IP. Quando o UserId não puder ser identificado, utiliza IP e identificador do refresh token, quando disponível.
9. Registra auditoria: `token_renovado`/`token_refreshed`, `TokenRefreshSucceeded`, `RefreshTokenRotated` ou falha técnica detalhada.
10. Retorna `200` com novo access token, novo refresh token e metadados da sessão (`SessionExpiresAt`, `SessionExpiresIn`, `ActivityPromptAfter`, `RequiresActivityConfirmation`).

**Resposta conceitual:**

```json
{
  "AccessToken": "novo-access-token",
  "RefreshToken": "novo-refresh-token",
  "TokenType": "Bearer",
  "ExpiresIn": 900,
  "RefreshExpiresIn": 86400,
  "SessionExpiresAt": "2026-05-16T15:30:00Z",
  "SessionExpiresIn": 2400,
  "ActivityPromptAfter": 2700,
  "RequiresActivityConfirmation": false
}
```

O refresh acionado por expiração/401 não deve resetar `SessionExpiresAt`. A sessão só é estendida por confirmação explícita de atividade.

### 5.3.1 Confirmação de atividade da sessão

**Endpoint sugerido:** `POST /auth/session/confirm-activity`

**Motivo:** separar refresh por expiração/401 da confirmação explícita do usuário, facilitar auditoria e testes, e deixar claro que confirmação de atividade estende apenas a sessão.

**Política:**

1. A sessão dura 60 minutos.
2. Entre 45 e 60 minutos, o frontend deve exibir um popup perguntando: `Você ainda está aí, {Nome}?`.
3. O nome deve vir de contexto autenticado seguro, não de dados sensíveis gravados no cronômetro.
4. O cronômetro do frontend é apenas UX; o backend é a fonte de verdade.
5. Se o usuário confirmar antes da sessão expirar, o backend estende a sessão por mais 1 hora a partir da confirmação.
6. A confirmação deve validar a sessão ou o contexto autenticado definido na implementação.
7. A confirmação não deve gerar novo access token, não deve gerar novo refresh token e não deve revogar nem substituir o refresh token atual.
8. Se a sessão já expirou, a confirmação deve ser negada.

**Resposta conceitual:**

```json
{
  "SessionExpiresAt": "2026-05-16T16:15:00Z",
  "SessionExpiresIn": 3600,
  "ActivityPromptAfter": 2700,
  "RequiresActivityConfirmation": false
}
```

### 5.3.2 Concorrência, múltiplas requisições e múltiplas abas

Como o refresh token é rotacionado a cada renovação, o frontend deve evitar múltiplas chamadas simultâneas com o mesmo refresh token. Estratégias esperadas:

- single-flight refresh;
- fila de requests aguardando uma única Promise de refresh;
- retry único da requisição original;
- atualização atômica dos tokens;
- `BroadcastChannel` para sincronizar tokens/sessão entre abas;
- prevenção de múltiplos popups simultâneos;
- sincronização de logout entre abas;
- cuidado para não enfraquecer reuse detection no backend.

### 5.4 Alteração e redefinição de senha

#### 5.4.1 Solicitação de redefinição (Forgot Password)

**Endpoint sugerido:** `POST /auth/password/reset/request`

1. Usuário informa identificador (email).
2. Auth API valida rate limit e registra tentativa (sem revelar se usuário existe).
3. Se usuário existir:
   - gera token opaco (CSPRNG), persiste **hash** em `PasswordResetRequest`;
   - define expiração (ex.: 30 min) e `usedAt` nulo;
   - envia link via **Email/SMS Service**.
4. Registra auditoria `senha_reset_solicitada`.

#### 5.4.2 Confirmação de redefinição (Reset Password)

**Endpoint sugerido:** `POST /auth/password/reset/confirm`

1. Recebe token + nova senha.
2. Valida token (hash) e expiração/uso único.
3. Atualiza `User.passwordHash` (bcrypt/Argon2).
4. Marca request como `usedAt`.
5. **Invalida sessões ativas** e refresh tokens do usuário.
6. Registra auditoria `senha_alterada` ou `senha_reset_falha`.

#### 5.4.3 Alteração de senha (logado)

**Endpoint sugerido:** `POST /auth/password/change`

1. Requer access token válido.
2. Recebe senha atual + nova senha.
3. Valida senha atual, política de senha e atualização.
4. Invalida refresh tokens/sessões conforme política.
5. Registra auditoria.

## 6\. Estratégia de Criptografia e Armazenamento Seguro

### 6.1 Senhas

**Recomendação:** usar **Argon2id** (preferível) ou **bcrypt** (compatível e amplamente adotado).

- Nunca armazenar senha em texto puro;
- Armazenar `passwordHash` + parâmetros do algoritmo;
- Aplicar políticas:
  - tamanho mínimo
  - complexidade (se aplicável)
  - bloqueio/reuso (roadmap)

### 6.2 Tokens e segredos

- **Refresh tokens e reset tokens** devem ser armazenados como **hash** (ex.: SHA-256 + pepper).
- **Pepper** em segredo gerenciado (KMS/Secrets Manager).
- Rotação periódica de chaves JWT quando aplicável.

### 6.3 Em trânsito

- Todo tráfego via **HTTPS/TLS 1.2+**.

## 7\. Estratégia de Controle de Acesso (RBAC + Permissões)

### 7.1 Modelo

- `User` ↔ `Role` (N:N via `UserRole`)
- `Role` ↔ `Permission` (N:N via `RolePermission`)

### 7.2 Integração com módulo de Perfis e Hierarquia

Opções:

1. **Fonte de verdade externa** (Perfis e Hierarquia): Auth consulta/valida roles/perms via API/cache.
2. **Espelhamento no Auth DB**: Auth mantém cópia sincronizada (melhor performance, maior complexidade).

**Decisão sugerida (HLD):** iniciar com **espelhamento controlado** + cache Redis para baixa latência em autorização, mantendo o módulo de Perfis como master.

### 7.3 Avaliação por requisição

- A cada requisição autenticada:
  - validar JWT;
  - checar permissões exigidas pela rota/ação;
  - responder `403` quando sem permissão.
- Registrar auditoria de acesso negado (sem expor segredos).

## 8\. Auditoria de Autenticação e Logs

### 8.1 Eventos mínimos

- `login_success`, `login_failure`
- `usuario_bloqueado`, `usuario_desbloqueado`
- `token_emitido`, `token_renovado`/`token_refreshed`
- `TokenRefreshSucceeded`
- `TokenRefreshDeniedExpiredToken`
- `TokenRefreshDeniedRevokedToken`
- `TokenRefreshDeniedInvalidToken`
- `TokenRefreshDeniedInactiveUser`
- `TokenRefreshDeniedBlockedUser`
- `TokenRefreshDeniedRateLimited`
- `RefreshTokenRotated`
- `RefreshTokenReuseDetected`
- `TokenRefreshDeniedExpiredSession`
- `SessionActivityConfirmationRequested`
- `SessionActivityConfirmed`
- `logout`
- `senha_reset_solicitada`, `senha_alterada`, `senha_reset_falha`
- `acesso_negado_autenticacao`, `acesso_negado_autorizacao`

### 8.2 Padrão de log (estruturado)

Formato **JSON** com campos:

- `timestamp`
- `event_type`
- `result`
- `user_id` (quando aplicável)
- `origin_ip`
- `user_agent` (quando aplicável)
- `resource` (rota/ação)
- `trace_id` / `correlation_id`
- `metadata` (sanitizada)

**Regras:** nunca registrar senha, refresh token/access token completos.

Para eventos de renovação de token, os campos mínimos esperados são: `UserId` quando disponível, `RefreshTokenId` quando disponível, `IpAddress`, `UserAgent`, `EventType`, `FailureReason` quando aplicável, `CreatedAt` e `CorrelationId` ou `RequestId` quando disponível. Motivos de falha devem ser claros para auditoria, sem expor o valor completo do access token ou refresh token.

### 8.3 Retenção e imutabilidade

- Enviar logs para plataforma de observabilidade (CloudWatch/ELK/etc.);
- Restringir acesso (mínimo privilégio);
- Preferir políticas WORM/imutabilidade quando exigido por compliance.

## 9\. Tratamento de Erros e Respostas Padronizadas da API

### 9.1 Convenção de respostas

**Sucesso (exemplo):**

```json
{
  "success": true,
  "data": {}
}
```

**Erro (exemplo):**

```json
{
  "success": false,
  "error": {
    "code": "AUTH_INVALID_CREDENTIALS",
    "message": "Credenciais inválidas.",
    "details": {}
  }
}
```

### 9.2 Códigos HTTP recomendados

- `200` OK: login/refresh bem-sucedidos
- `400` Bad Request: payload inválido
- `401` Unauthorized: token inválido/expirado, credenciais inválidas
- `403` Forbidden: autenticado, porém sem permissão
- `409` Conflict: tentativa de reuse/estado inválido (opcional, dependendo de estratégia)
- `429` Too Many Requests: rate limit
- `500` Internal Server Error: falhas não esperadas

### 9.3 Segurança na mensagem

- Evitar enumeração de usuários:
- respostas de login e reset devem ser “neutras” quando possível.
- Motivos detalhados apenas no log/auditoria (com códigos padronizados).

---

## 10\. Requisitos Não Funcionais Atendidos

### 10.1 Segurança

- Hash seguro de senha (bcrypt/Argon2id)
- HTTPS/TLS 1.2+
- Tokens assinados
- Refresh token persistido como hash e revogável
- Logs sem segredos e com minimização de dados (LGPD)

### 10.2 Disponibilidade

- Meta mínima: **99,5% mensal**
- API stateless → suporta **escala horizontal**
- Dependências críticas:
  - Redis (rate limit)
  - PostgreSQL (tokens/sessões/auditoria)
- Estratégias:
  - health checks no ALB
  - multi-AZ para RDS (recomendado)
  - observabilidade e alertas

### 10.3 Desempenho

- Login ≤ 2s em operação normal
- Validação de token ≤ 500ms
- Caches para autorização (Redis) e otimizações de query

### 10.4 Conformidade LGPD

- Minimização de dados em tokens e logs
- Dados sensíveis não persistidos em claro
- Retenção e acesso controlado aos logs

### 10.5 Integridade

- Integridade referencial no modelo (FKs)
- Regras de revogação e rotação de tokens
- Invalidação de sessão no logout e reset de senha

## 11\. Premissas, Restrições e Evolução Futura

### 11.1 Premissas

- Usuários são geridos por módulo externo (fonte de verdade do cadastro).
- Serviços de Email/SMS disponíveis para reset.
- Infra AWS com ALB + instâncias (EC2) e observabilidade.

### 11.2 Restrições

- Backend deve ser stateless (exceto persistência em DB/Redis).
- Logs não podem conter segredos (senha/tokens).
- Regras de bloqueio e rate limiting devem ser aplicadas em múltiplas instâncias.

### 11.3 Evoluções futuras (roadmap)

- MFA (TOTP/SMS/Push) e step-up authentication
- OAuth2/OpenID Connect para integrações
- Device fingerprinting e risk-based authentication
- Gestão avançada de sessões (revogar todas, por dispositivo)
- Assinatura assimétrica (RS256/ES256) + rotação de chaves automatizada
- Centralização de políticas de autorização (OPA/ABAC) se necessário

---

## 12\. Definição de Ambientes e Estratégia de Deploy

### 12.1 Ambientes previstos

Serão mantidos três ambientes principais ao longo do ciclo de vida da aplicação:

**1\. Ambiente de Desenvolvimento (DEV)**
Destinado às atividades de desenvolvimento, testes unitários e validação técnica das funcionalidades.
Características principais:

- Utilizado por desenvolvedores e equipe técnica para evolução do sistema;
- Infraestrutura simplificada quando comparada aos demais ambientes;
- Base de dados isolada, contendo **dados fictícios ou anonimizados**;
- Permite deploy frequente e iterativo (CI/CD);
- Logs e métricas disponíveis para diagnóstico técnico.
  Componentes típicos:
- React Web App (build de desenvolvimento)
- Auth API (Python)
- Redis
- PostgreSQL (instância DEV)
- CloudWatch Logs (ou equivalente)

**2\. Ambiente de Homologação (HML / QA)**
Ambiente destinado à **validação funcional, testes integrados e homologação de releases** antes da liberação para produção.
Características principais:

- Infraestrutura semelhante à produção para validação mais fiel do comportamento do sistema;
- Utilizado por QA, arquitetura e stakeholders para validação das funcionalidades;
- Integração com serviços externos simulados ou ambientes de homologação;
- Base de dados isolada contendo **dados mascarados ou controlados**;
- Utilizado para execução de:
  - testes de regressão
  - testes de integração
  - testes de segurança
  - validação de fluxos críticos (login, refresh, reset de senha).

**3\. Ambiente de Produção (PRD)**
Ambiente utilizado pelos usuários finais e responsável pela operação real do sistema.
Características principais:

- Infraestrutura **altamente disponível e resiliente**;
- Componentes implantados com práticas de alta disponibilidade (ex.: multi-AZ para banco de dados);
- Monitoramento, auditoria e observabilidade habilitados;
- Controles rigorosos de acesso e gestão de segredos;
- Deploy controlado por pipeline de entrega contínua.
  Componentes típicos:
- AWS ALB
- Nginx Reverse Proxy
- Auth API (Python — stateless)
- Redis (cache e rate limiting)
- PostgreSQL RDS (persistência de usuários, sessões e tokens)
- CloudWatch Logs / Observabilidade
  Essa configuração segue a arquitetura descrita anteriormente no documento, onde a API é **stateless e escalável horizontalmente**, enquanto os dados persistentes são mantidos em PostgreSQL e Redis. HLD - High Level Design-2026030…

### 12.2 Estratégia de Deploy

A estratégia de implantação do sistema segue o modelo de **CI/CD (Continuous Integration / Continuous Delivery)**, permitindo entregas frequentes e controladas.
Fluxo de deploy recomendado:

1. **Commit e integração**
   - Código versionado em repositório Git.
   - Execução automática de:
     - build
     - testes unitários
     - análise estática de código.
2. **Deploy automático em DEV**
   - Após aprovação do pipeline, a versão é implantada automaticamente no ambiente de desenvolvimento.
   - Utilizado para validação técnica e integração inicial.
3. **Promoção para homologação**
   - Após validação no DEV, a versão é promovida para **homologação**.
   - Execução de testes funcionais, integrados e de regressão.
4. **Deploy em produção**
   - Deploy realizado apenas após aprovação da homologação.
   - Pode utilizar estratégias como:
     - **Rolling Deploy**
     - **Blue/Green Deploy** (preferível para minimizar downtime)
     - **Canary Release** (quando aplicável).

Como a API é **stateless**, novas versões podem ser implantadas sem impacto direto em sessões ativas, desde que mantida compatibilidade com os contratos da API e estrutura de dados.

### 12.3 Segregação de dados

Cada ambiente possui **bancos de dados totalmente independentes**, garantindo isolamento completo entre desenvolvimento, testes e operação real.
Diretrizes de segregação:

- **DEV**
  - Dados sintéticos ou gerados para testes.
  - Nenhum dado real de usuários.
- **HML**
  - Dados anonimizados ou mascarados.
  - Possível replicação controlada de dados estruturais para validação de comportamento.
- **PROD**
  _ Dados reais de usuários e sessões.
  _ Proteção com controles de segurança, auditoria e conformidade LGPD.
  Medidas adicionais:
- Credenciais e segredos armazenados em **Secrets Manager/KMS**;
- Políticas de acesso separadas por ambiente (IAM);
- Logs segregados por ambiente;
- Rotação de segredos e tokens conforme política de segurança.
  Essa segregação garante:
- isolamento operacional;
- proteção de dados sensíveis;
- redução de riscos durante testes e evoluções do sistema.

---

## Referências (artefatos existentes)

- Documentação Técnica — Módulo de Autenticação e Acesso (Requisitos + Arquitetura)
- DER — Documento de Entidade e Relacionamentos (diagrama + documentação complementar)
- DC — Diagrama de Classes
- Diagramas de Sequência — Login e Refresh Token
- Diagramas C4 — Contexto, Containers e Componentes
- Contrato OpenAPI — `docs/dev/Contratos de API/auth-api-refresh-token.openapi.yaml`
## Atualização complementar do refresh token e sessão

Este complemento substitui a política anterior que indicava refresh token de 1 hora, renovação simples sem rotação e rotação somente após confirmação de atividade. A política vigente separa renovação de tokens por expiração/401 da confirmação explícita de atividade da sessão.

### Decisões formalizadas

- O access token possui validade de 15 minutos (900 segundos).
- O refresh token possui validade de 1 dia (86400 segundos).
- A sessão possui validade de 1 hora (3600 segundos).
- O refresh token deve ser rotacionado a cada refresh bem-sucedido.
- Todo refresh bem-sucedido deve validar refresh token, validar sessão, revogar/substituir o refresh token atual, emitir novo refresh token, emitir novo access token e retornar o novo refresh token.
- O refresh token bruto nunca deve ser salvo; somente hash e metadados não sensíveis devem ser persistidos.
- O refresh token deve estar vinculado à sessão.
- O conceito/campo `replacedByTokenId` deve rastrear a rotação quando o modelo suportar.
- Reuse de refresh token antigo deve ser tratado como suspeita de comprometimento e deve permitir revogar ou marcar a sessão como comprometida.
- Sessão expirada, revogada ou comprometida deve bloquear refresh mesmo quando o refresh token ainda estiver dentro do TTL de 1 dia.
- A renovação deve ocorrer como fallback quando o access token expirar ou quando uma requisição protegida receber HTTP 401 por token expirado.
- O frontend não deve chamar refresh automaticamente por timer apenas porque se passaram 15 minutos.
- O refresh acionado por expiração/401 não deve estender `SessionExpiresAt`.
- A confirmação explícita de atividade deve estender a sessão por mais 1 hora a partir da confirmação.
- A confirmação explícita de atividade não deve gerar novo access token, não deve gerar novo refresh token e não deve revogar/substituir o refresh token atual.
- Entre 45 e 60 minutos de sessão, o frontend deve exibir popup de atividade usando texto como `Você ainda está aí, {Nome}?`.
- O cronômetro do frontend é apenas UX e não é fonte de verdade para segurança.
- O frontend não deve armazenar dados sensíveis no cronômetro; pode armazenar `SessionExpiresAt`, `SessionExpiresIn`, `ActivityPromptAfter`, estado local de popup e tempo restante visual.
- A implementação frontend deve prever single-flight refresh, fila de requests, retry único, sincronização por `BroadcastChannel`, prevenção de múltiplos popups e sincronização de logout entre abas.
- A rota de renovação deve possuir controle de rate limit por Redis. Inicialmente, deve permitir no máximo 5 tentativas por minuto por combinação de UserId e IP. Quando o usuário não puder ser identificado, o controle deve considerar IP e identificador do refresh token, quando disponível. Ao exceder o limite, o sistema deve retornar HTTP 429 Too Many Requests e não deve emitir novo access token.
- Toda tentativa de renovação de token deve gerar evento de auditoria. Eventos de sucesso e falha devem ser registrados em logs estruturados e enviados para o mecanismo de observabilidade vigente, incluindo CloudWatch Logs quando aplicável. Em caso de falha, o motivo da negativa deve ser registrado de forma objetiva, sem expor dados sensíveis do token.

### Pendências abertas

- Definir a implementação final de persistência: banco real com migrations ou repositório estruturado em memória enquanto o padrão de banco do auth-api não estiver definido.
- Definir a fonte segura do nome do usuário usado no popup de atividade.

### Observação sobre auditoria e logging

- Para fins de regra de negócio, a referência atual de evento para renovação permanece `token_renovado`.
- A nomenclatura técnica mínima dos eventos de renovação é: `TokenRefreshSucceeded`, `RefreshTokenRotated`, `RefreshTokenReuseDetected`, `TokenRefreshDeniedExpiredToken`, `TokenRefreshDeniedExpiredSession`, `TokenRefreshDeniedRevokedToken`, `TokenRefreshDeniedInvalidToken`, `TokenRefreshDeniedInactiveUser`, `TokenRefreshDeniedBlockedUser`, `TokenRefreshDeniedRateLimited`, `SessionActivityConfirmationRequested` e `SessionActivityConfirmed`.
- Os eventos devem conter, quando disponível: UserId, RefreshTokenId, IpAddress, UserAgent, EventType, FailureReason, CreatedAt e CorrelationId ou RequestId.
- O valor completo do access token e do refresh token não deve ser registrado em logs.
