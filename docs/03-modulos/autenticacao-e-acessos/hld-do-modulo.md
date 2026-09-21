# HLD do módulo — Autenticação e Acessos

## Controle do documento

| Campo | Valor |
| --- | --- |
| Documento | High-Level Design (HLD) do módulo de Autenticação e Acessos |
| Versão | 0.1 |
| Status | Em revisão |
| Data da revisão | 2026-09-21 |
| Fonte inicial | Documento legado `Protótipo de Alto Nível` (HLD), versão 1.0 de 05/03/2026, incluindo a atualização complementar de refresh token e sessão |
| Público-alvo | Desenvolvimento, arquitetura, qualidade e responsáveis técnicos |

## 1. Objetivo

Este documento apresenta a arquitetura de alto nível do serviço de Autenticação e Acessos: componentes, dados, fluxos macro, segurança, auditoria e decisões relacionadas.

Ele complementa o [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md) e não substitui o [Overview do módulo](README.md), os [requisitos funcionais](requisitos-funcionais.md), as [regras de negócio](regras-de-negocio.md), os [requisitos não funcionais](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md), os ADRs ou os contratos OpenAPI. Payloads, regras detalhadas e instruções de implementação permanecem nessas fontes ou nas Tasks.

A fonte legada foi considerada a referência mais recente do estado do backend de autenticação. Suas decisões foram registradas como propostas nos ADRs correspondentes e permanecem sujeitas à aprovação.

## 2. Escopo

### Incluído

- login e logout;
- emissão e validação de access token e refresh token;
- controle de sessão por dispositivo ou origem;
- renovação do acesso e rotação do refresh token;
- confirmação explícita de atividade da sessão;
- redefinição e alteração de senha;
- limite de requisições e bloqueio por tentativas inválidas;
- auditoria e logs dos eventos de autenticação e autorização.

### Fora do escopo

- cadastro e gestão completa de usuários, responsabilidade do módulo de Usuários;
- gestão detalhada de perfis e permissões, consumida pelo serviço de autenticação conforme o [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- ambientes, pipeline e estratégia de deploy, tratados no HLD geral, no [ADR-004](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md) e em `docs/08-operacao/`.

> **PENDENTE:** a fonte legada coloca a gestão detalhada de perfis e permissões fora do módulo, enquanto o HLD geral atribui ao serviço de Autenticação e Acessos o "controle de perfis e permissões". A divergência deve ser resolvida no ADR-007.

## 3. Componentes

### 3.1 Visão lógica

```mermaid
flowchart LR
    Cliente[Cliente autenticado]
    Entrada[Camada de entrada]
    Auth[Auth API - Python stateless]
    PG[(PostgreSQL)]
    Redis[(Redis)]
    Perfis[Perfis e permissões]
    Email[Serviço de e-mail/SMS]
    Logs[CloudWatch Logs]

    Cliente --> Entrada --> Auth
    Auth --> PG
    Auth --> Redis
    Auth --> Perfis
    Auth --> Email
    Auth --> Logs
```

| Componente | Responsabilidade |
| --- | --- |
| Auth API | Serviço Python sem estado local, responsável por autenticação, tokens, sessões, senha e auditoria. |
| PostgreSQL | Persistência de sessões, refresh tokens, tentativas, bloqueios, solicitações de redefinição e auditoria. |
| Redis | Contadores compartilhados de limite de requisições e cache de autorização, conforme [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) (status: Proposto). |
| Perfis e permissões | Fonte de verdade dos perfis e permissões, conforme ADR-007. |
| Serviço de e-mail/SMS | Entrega das instruções de redefinição de senha. |
| CloudWatch Logs | Recebimento de logs estruturados e eventos de auditoria. |

> **PENDENTE:** a fonte legada descreve a entrada como AWS ALB, Nginx como proxy reverso e instâncias EC2. O HLD geral e o [ADR-002](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md) propõem WAF, API Gateway e Amazon ECS com AWS Fargate, e o ADR-002 rejeita EC2 gerenciada pela equipe. Confirmar qual arquitetura de entrada e execução é vigente e atualizar o HLD geral ou o ADR-002.

> **PENDENTE:** a fonte legada cita cliente web em React no navegador, e o HLD geral cita somente aplicativo React Native e futuro aplicativo desktop. Confirmar os clientes do SURA.

### 3.2 Componentes internos da Auth API

| Camada | Componente | Responsabilidade |
| --- | --- | --- |
| Controller | `AuthController` | Expõe login, renovação, confirmação de atividade, logout, redefinição e alteração de senha. |
| Service | `AuthService` | Orquestra o login e as decisões de autenticação. |
| Service | `AuthorizationService` | Avalia perfis e permissões. |
| Service | `RateLimitService` | Aplica limites de requisição e proteção contra força bruta. |
| Service | `PasswordService` | Deriva e verifica senhas e aplica a política de senha. |
| Service | `TokenService` | Emite, valida, renova e rotaciona tokens. |
| Service | `AuditService` | Gera e envia eventos estruturados de auditoria. |
| Repository | `UserRepository`, `TokenRepository`, `AuditRepository` | Acesso aos dados persistidos. |

## 4. Dados em alto nível

| Entidade | Finalidade | Propriedade |
| --- | --- | --- |
| `User` | Identidade, situação e hash da senha usados na autenticação | Dados cadastrais pertencem ao módulo de Usuários |
| `Session` | Contexto do login: origem, user-agent, datas, situação e validade | Auth |
| `RefreshToken` | Hash do refresh token, vínculo com usuário e sessão, situação e rastreio da rotação | Auth |
| `LoginAttempt` | Tentativas de login | Auth |
| `UserLock` | Bloqueio temporário por tentativas inválidas | Auth |
| `PasswordResetRequest` | Hash da comprovação de redefinição, validade e uso | Auth |
| `AuditLog` | Eventos de auditoria | Auth |
| `Role`, `Permission`, `UserRole`, `RolePermission` | Modelo de autorização por perfis e permissões | Conforme ADR-007 |

A sessão e o refresh token são entidades distintas: o refresh token pode estar dentro da validade e, ainda assim, ser recusado porque a sessão expirou, foi encerrada ou foi comprometida (`RN-AUTH-31` e `RN-AUTH-32`).

> **PENDENTE:** definir a implementação final da persistência: banco com migrations ou repositório estruturado em memória enquanto o padrão de banco da Auth API não estiver definido. Para a arquitetura alvo, considerar o [ADR-001](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md).

> **PENDENTE:** confirmar se `User` é uma cópia local mantida pela Auth API ou consulta ao módulo de Usuários, respeitando a propriedade de dados do ADR-001.

## 5. Tokens e sessão

Os valores abaixo são a proposta registrada no [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Proposto) e não devem ser tratados como contrato até sua aprovação.

| Elemento | Proposta |
| --- | --- |
| Access token | JWT assinado, validade de 15 minutos, vinculado à sessão |
| Refresh token | Valor opaco, persistido somente como hash, vinculado a usuário e sessão, validade de 1 dia e rotação a cada renovação bem-sucedida |
| Sessão | Validade de 1 hora, estendida somente por confirmação explícita de atividade |
| Temporizador no cliente | Apenas experiência de uso; o backend é a fonte de verdade da validade |

## 6. Fluxos principais

Os fluxos abaixo descrevem responsabilidades entre componentes. Comportamento funcional, estados de interface e contratos permanecem nas fontes indicadas.

### 6.1 Login

Requisitos e regras: `RF-AUTH-01`, `RF-AUTH-02`, `RF-AUTH-03`, `RF-AUTH-06`, `RF-AUTH-10`, `RN-AUTH-01`, `RN-AUTH-14` e `RN-AUTH-15`.

1. A Auth API aplica o limite de requisições e valida a entrada.
2. Busca o usuário, verifica sua situação e a existência de bloqueio ativo.
3. Verifica a senha por meio do `PasswordService`.
4. Em falha, registra a tentativa e a auditoria e cria bloqueio ao atingir o limite vigente.
5. Em sucesso, cria a sessão, emite os tokens, persiste o hash do refresh token e registra a auditoria.

> **PENDENTE:** confirmar se o login sempre cria nova sessão ou pode reutilizar uma sessão existente. A fonte legada cita "cria/atualiza".

### 6.2 Renovação do acesso

Requisitos e regras: `RF-AUTH-04`, `RF-AUTH-19`, `RN-AUTH-03`, `RN-AUTH-06`, `RN-AUTH-07`, `RN-AUTH-08`, `RN-AUTH-31`, `RN-AUTH-32` e `RN-AUTH-33`.

```mermaid
sequenceDiagram
    participant C as Cliente
    participant A as Auth API
    participant R as Redis
    participant D as PostgreSQL

    C->>A: requisição protegida com access token expirado
    A-->>C: HTTP 401 por token expirado
    C->>A: renovação com refresh token atual
    A->>R: verifica limite de requisições
    A->>D: localiza refresh token por hash
    A->>D: valida token, sessão e situação do usuário
    A->>D: substitui o refresh token atual e registra a rotação
    A-->>C: novo access token, novo refresh token e dados da sessão
    C->>A: repete uma única vez a requisição original
```

- A renovação ocorre como alternativa após expiração do access token ou HTTP 401 por token expirado, e não por temporizador.
- A renovação não altera a validade da sessão.
- O uso de um refresh token já substituído é tratado como possível comprometimento: a cadeia de tokens da sessão é revogada, a sessão é marcada como comprometida e um evento de segurança é registrado.
- O limite de requisições da renovação está em `RNF-SEG-08`; quando excedido, nenhum token é emitido.

> **PENDENTE:** a sequência legada aplica o limite de requisições no passo 8, depois da emissão dos tokens, o que contradiz a decisão de não emitir tokens quando o limite for excedido. Este documento considera a verificação antes da emissão; confirmar na revisão do ADR-005.

> **PENDENTE:** a sequência legada cita validação de "assinatura" do refresh token, embora ele seja um valor opaco localizado por hash. Confirmar se existe assinatura ou se a validação é somente por hash.

### 6.3 Confirmação de atividade da sessão

Requisitos e regras: `RF-AUTH-23`, `RF-AUTH-25`, `RN-AUTH-34`, `RN-AUTH-35`, `RN-AUTH-36` e `RN-AUTH-37`.

A confirmação é uma operação separada da renovação para facilitar auditoria e testes. Ela estende apenas a sessão e não emite, revoga ou substitui tokens.

> **PENDENTE:** definir a fonte segura do nome do usuário exibido na solicitação de confirmação.

> **PENDENTE:** definir a referência de tempo de `ActivityPromptAfter`. No exemplo legado de renovação, o valor 2700 aparece com `SessionExpiresIn` igual a 2400, o que só é coerente se o valor for contado a partir do início ou da última extensão da sessão.

> **PENDENTE:** documentar o fluxo, os estados e a mensagem da solicitação de confirmação nos artefatos de UX/UI e de conteúdo. A fonte legada propõe o texto `Você ainda está aí, {Nome}?`.

### 6.4 Logout

Requisitos e regras: `RF-AUTH-05`, `RF-AUTH-20`, `RN-AUTH-05` e `RN-AUTH-25`.

O logout encerra a sessão e impede novas renovações vinculadas a ela.

### 6.5 Redefinição e alteração de senha

Requisitos e regras: `RF-AUTH-07`, `RF-AUTH-08`, `RF-AUTH-14`, `RF-AUTH-15`, `RF-AUTH-17`, `RF-AUTH-24`, `RN-AUTH-09`, `RN-AUTH-10` e `RN-AUTH-11`.

- A solicitação de redefinição responde de forma neutra, sem revelar se o usuário existe (`RNF-SEG-07`).
- A comprovação de redefinição é um valor opaco, persistido somente como hash (`RNF-SEG-09`), com validade limitada e uso único.
- A conclusão da redefinição atualiza o hash da senha e invalida as sessões e os refresh tokens do usuário.
- A alteração de senha por usuário autenticado exige access token válido e confirmação da senha atual.

### 6.6 Consistência no cliente

Como o refresh token é rotacionado a cada renovação, o cliente não deve enviar renovações simultâneas com o mesmo refresh token. A implementação do cliente deve prever renovação única compartilhada entre requisições, repetição única da requisição original, sincronização de tokens, sessão e logout entre abas e prevenção de solicitações de confirmação duplicadas, sem enfraquecer a detecção de reutilização no backend.

> **PENDENTE:** detalhar essas instruções na Task de frontend correspondente.

## 7. Interfaces

As interfaces abaixo são sugeridas pela fonte legada e devem ser formalizadas no contrato OpenAPI do módulo.

| Operação | Método e caminho sugeridos |
| --- | --- |
| Login | `POST /auth/login` |
| Renovação do acesso | `POST /auth/refresh` |
| Confirmação de atividade | `POST /auth/session/confirm-activity` |
| Solicitação de redefinição de senha | `POST /auth/password/reset/request` |
| Conclusão da redefinição de senha | `POST /auth/password/reset/confirm` |
| Alteração de senha autenticada | `POST /auth/password/change` |

> **PENDENTE:** a fonte legada cita o contrato `auth-api-refresh-token.openapi.yaml`, que não está neste repositório. Publicá-lo em `docs/04-contratos/openapi/`.

> **PENDENTE:** definir o caminho do logout, que não consta na fonte legada.

> **PENDENTE:** os caminhos sugeridos não utilizam o prefixo de versão `/v1` previsto no HLD geral.

> **PENDENTE:** a fonte legada propõe respostas com envelope `success`, `data` e `error`, mas os exemplos de renovação e confirmação não utilizam envelope e misturam `snake_case` no login com `PascalCase` na renovação. Definir a convenção no contrato.

> **PENDENTE:** definir se a reutilização de refresh token retorna HTTP 401 ou HTTP 409. A fonte legada trata o 409 como opcional.

## 8. Segurança

| Tema | Diretriz | Referência |
| --- | --- | --- |
| Senhas | Função de derivação de senha; a fonte legada prefere Argon2id e aceita bcrypt | [ADR-006](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), `RNF-SEG-05` |
| Refresh tokens e comprovações de redefinição | Armazenamento somente por hash; a fonte legada propõe SHA-256 com pepper em segredo gerenciado | ADR-005, `RNF-SEG-09` |
| Assinatura do access token | A fonte legada propõe HS256 e prevê RS256 ou ES256 como evolução | ADR-005, `RNF-SEG-03` |
| Trânsito | HTTPS com TLS 1.2 ou superior | `RNF-SEG-02` |
| Força bruta | Limite de requisições e bloqueio aplicados de forma consistente entre instâncias | `RN-AUTH-14`, `RNF-SEG-08`, ADR-009 |
| Enumeração de usuários | Respostas neutras no login e na redefinição; motivos detalhados somente na auditoria | `RNF-SEG-07` |
| Segredos | Pepper e chaves em AWS Secrets Manager ou KMS | HLD geral |

## 9. Autorização

A cada requisição autenticada, o access token é validado e as permissões exigidas pela operação são verificadas. A falta de permissão resulta em HTTP 403 e gera auditoria de acesso negado (`RF-AUTH-21` e `RN-AUTH-29`).

A fonte legada sugere manter o módulo de Perfis como fonte de verdade, com espelhamento controlado no banco da Auth API e cache em Redis. Essa proposta está registrada no ADR-007 e depende de aprovação.

## 10. Auditoria e observabilidade

Os eventos são enviados em JSON estruturado ao CloudWatch Logs e não podem conter senhas nem tokens completos (`RNF-LGPD-01`, `RNF-LGPD-04` e `RNF-AUD-06`). A retenção e a imutabilidade dependem do [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

Nomenclatura proposta pela fonte legada, a ser formalizada no contrato de eventos:

| Grupo | Eventos |
| --- | --- |
| Login e bloqueio | `login_success`, `login_failure`, `usuario_bloqueado`, `usuario_desbloqueado` |
| Emissão e logout | `token_emitido`, `logout` |
| Renovação — referência de negócio | `token_renovado` |
| Renovação — nomes técnicos | `TokenRefreshSucceeded`, `RefreshTokenRotated`, `RefreshTokenReuseDetected`, `TokenRefreshDeniedExpiredToken`, `TokenRefreshDeniedExpiredSession`, `TokenRefreshDeniedRevokedToken`, `TokenRefreshDeniedInvalidToken`, `TokenRefreshDeniedInactiveUser`, `TokenRefreshDeniedBlockedUser`, `TokenRefreshDeniedRateLimited` |
| Atividade da sessão | `SessionActivityConfirmationRequested`, `SessionActivityConfirmed` |
| Senha | `senha_reset_solicitada`, `senha_alterada`, `senha_reset_falha` |
| Acesso negado | `acesso_negado_autenticacao`, `acesso_negado_autorizacao` |

Campos propostos para os eventos de renovação, quando disponíveis: `UserId`, `RefreshTokenId`, `IpAddress`, `UserAgent`, `EventType`, `FailureReason`, `CreatedAt` e `CorrelationId` ou `RequestId`.

> **PENDENTE:** unificar a convenção de nomes dos eventos, hoje misturando `snake_case` em português e `PascalCase` em inglês, e os campos do schema geral (`RNF-AUD-09`).

## 11. Disponibilidade e desempenho

- A Auth API não mantém estado local e pode escalar horizontalmente; PostgreSQL e Redis são dependências críticas.
- Metas de disponibilidade e tempo de resposta estão em `RNF-DISP-01`, `RNF-DESP-01` e `RNF-DESP-02`. A fonte legada propõe 99,5% mensais, login em até 2 segundos e validação de token em até 500 milissegundos, ainda não aprovados.

> **PENDENTE:** definir o comportamento da renovação e do login quando o Redis estiver indisponível (ADR-009).

## 12. Decisões relacionadas

| ADR | Assunto | Status |
| --- | --- | --- |
| [ADR-001](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) | Persistência por microsserviço | Proposto |
| [ADR-002](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md) | Execução dos microsserviços no ECS com Fargate | Proposto |
| [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) | Ciclo de vida dos tokens e sessões | Proposto |
| [ADR-006](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) | Proteção e armazenamento de senhas | Proposto |
| [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) | Modelo de autorização | Proposto |
| [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) | Retenção e integridade da auditoria | Proposto |
| [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) | Redis para limite de requisições e cache | Proposto |

## 13. Riscos

| Risco | Tratamento |
| --- | --- |
| Renovações simultâneas com o mesmo refresh token acionarem falsamente a detecção de reutilização | Renovação única compartilhada no cliente (seção 6.6) |
| Indisponibilidade do Redis afetar login e renovação | Comportamento pendente no ADR-009 |
| Divergência entre a infraestrutura da fonte legada e a do HLD geral | Pendência da seção 3.1 |

## 14. Evoluções previstas

Itens citados pela fonte legada como evolução, sem aprovação ou prazo:

- autenticação multifator e autenticação adicional para operações sensíveis;
- OAuth2 e OpenID Connect para integrações;
- identificação de dispositivo e autenticação baseada em risco;
- gestão avançada de sessões, incluindo revogação de todas as sessões ou por dispositivo;
- assinatura assimétrica com rotação automatizada de chaves;
- centralização de políticas de autorização, caso necessário.

## 15. Pendências

As pendências específicas estão registradas nas seções correspondentes. Pendências gerais:

> **PENDENTE:** a fonte legada cita os atores Usuário, Administrador e Visitante sem defini-los. Confirmar os perfis no Overview do módulo e nos documentos de Produto.

> **PENDENTE:** a seção de ambientes e deploy da fonte legada deve ser revisada contra o HLD geral e o ADR-004 e, quando aplicável, registrada em `docs/08-operacao/`.

> **PENDENTE:** a fonte legada cita DER, diagrama de classes, diagramas de sequência e diagramas C4 que não estão neste repositório. Publicá-los em `docs/02-arquitetura/diagramas/` ou `assets/diagramas/` e referenciá-los aqui.
