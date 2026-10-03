---
tipo: hld
aliases:
  - HLD do módulo — Autenticação e Acessos
  - HLD Auth
status: em-revisao
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-10-03
aprovado_por:
aprovado_em:
tags:
  - tipo/hld
  - status/em-revisao
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# HLD do módulo — Autenticação e Acessos

## Controle do documento

| Campo | Valor |
| --- | --- |
| Documento | High-Level Design (HLD) do módulo de Autenticação e Acessos |
| Versão | 0.1 |
| Status | Em revisão |
| Data da revisão | 2026-10-03 |
| Fonte inicial | Documento legado `Protótipo de Alto Nível` (HLD), versão 1.0 de 05/03/2026, incluindo a atualização complementar de refresh token e sessão |
| Público-alvo | Desenvolvimento, arquitetura, qualidade e responsáveis técnicos |

## 1. Objetivo

Este documento apresenta a arquitetura de alto nível do serviço de Autenticação e Acessos: componentes, dados, fluxos macro, segurança, auditoria e decisões relacionadas.

Ele complementa o [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md) e não substitui o [Overview de Autenticação e Acessos](README.md), os [requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md), as [regras de negócio de Autenticação e Acessos](regras-de-negocio.md), os [requisitos não funcionais de Autenticação e Acessos](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md), os ADRs ou os contratos OpenAPI. Payloads, regras detalhadas e instruções de implementação permanecem nessas fontes ou nas Tasks.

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
    Gateway[AWS WAF e API Gateway]
    Integracao[Integração privada e balanceamento]
    Auth[Auth API - Python stateless<br/>ECS com Fargate]
    PG[(PostgreSQL)]
    Redis[(Redis)]
    Perfis[Perfis e permissões]
    Email[Serviço de e-mail/SMS]
    Logs[CloudWatch Logs]

    Cliente --> Gateway --> Integracao --> Auth
    Auth --> PG
    Auth --> Redis
    Auth --> Perfis
    Auth --> Email
    Auth --> Logs
```

| Componente | Responsabilidade |
| --- | --- |
| AWS WAF e API Gateway | Entrada pública única do SURA, conforme a [seção 5.2 do HLD geral](../../02-arquitetura/hld/hld-geral-sura.md#52-camada-de-entrada): proteção de borda, roteamento e limites de requisição. |
| Integração privada e balanceamento | Encaminhamento do API Gateway às tarefas da Auth API em sub-redes privadas, sem exposição direta do serviço aos clientes. |
| Auth API | Serviço Python sem estado local, responsável por autenticação, tokens, sessões, senha e auditoria. Executa como serviço próprio no Amazon ECS com AWS Fargate. |
| PostgreSQL | Persistência de sessões, refresh tokens, tentativas, bloqueios, solicitações de redefinição e auditoria. |
| Redis | Contadores compartilhados de limite de requisições e cache de autorização, conforme [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) (status: Proposto). |
| Perfis e permissões | Fonte de verdade dos perfis e permissões, conforme ADR-007. |
| Serviço de e-mail/SMS | Entrega das instruções de redefinição de senha. |
| CloudWatch Logs | Recebimento de logs estruturados e eventos de auditoria. |

#### Plataforma de execução

A Auth API segue o [ADR-002](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md) (aceito) e a [seção 8.1 do HLD geral](../../02-arquitetura/hld/hld-geral-sura.md#81-organização-na-aws):

- **Entrada de tráfego:** AWS WAF e Amazon API Gateway; o gateway alcança o serviço por integração privada e balanceamento;
- **Execução:** um serviço Amazon ECS com AWS Fargate dedicado à Auth API, em sub-redes privadas, com definição de tarefa, health check, configuração e escala próprias;
- **Imagem:** imagem Docker versionada publicada no Amazon ECR;
- **Logs:** enviados ao CloudWatch Logs;
- **Infraestrutura:** descrita em Terraform, conforme o [ADR-024](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md).

> **Histórico — descrição legada:** a fonte legada (`Protótipo de Alto Nível`, versão 1.0 de 05/03/2026) descrevia a entrada como AWS ALB, Nginx como proxy reverso e execução em instâncias EC2. Essa descrição foi superada pelo ADR-002, que rejeita EC2 gerenciada pela equipe, e **não representa a arquitetura vigente**. A divergência, antes registrada aqui como pendência, foi encerrada pela [TASK-DOC-025](../../09-tasks/documentacao/task-doc-025-corrigir-plataforma-de-execucao-no-hld-do-modulo.md) em 2026-10-03. Eventual migração do que estiver em execução hoje é trabalho de infraestrutura, fora deste documento.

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

> **PENDENTE:** confirmar se `User` é uma cópia local mantida pela Auth API ou consulta ao módulo de Usuários, respeitando a propriedade de dados do ADR-001. O [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) atribui ao Serviço de Usuários a movimentação e a inativação de colaboradores, o que afeta a situação verificada por `RN-AUTH-01` e `RN-AUTH-03`.

> **PENDENTE:** revisar `PasswordResetRequest` diante do [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), que introduz duas credenciais distintas: o código de seis dígitos e o `resetToken` intermediário, ambos persistidos somente por hash, com validade, contagem de tentativas e controle de reenvio próprios.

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

O contrato define `activityPromptAfter` em segundos contados a partir do início ou da última extensão da sessão, com valor 2700 para uma sessão de 3600 segundos. Isso resolve a incoerência do exemplo legado de renovação, que apresentava 2700 com `SessionExpiresIn` igual a 2400.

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

O [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) propõe substituir o link com token por três etapas: envio de código de seis dígitos por e-mail, validação do código com emissão de um `resetToken` opaco de uso único e conclusão da redefinição com esse token. Ambas as credenciais permanecem persistidas somente por hash, com validade de 10 minutos.

O contrato define que a conclusão da redefinição marca o `resetToken` como utilizado e revoga **todas** as sessões e refresh tokens do usuário, o que satisfaz `RN-AUTH-10` e encerra também a sessão eventualmente em uso.

> **PENDENTE:** confirmar se a mesma invalidação se aplica à alteração autenticada de senha (`RF-AUTH-24`), que não possui operação no contrato.

> **PENDENTE:** o ADR-014 fixa o e-mail como canal, enquanto o [Overview de Autenticação e Acessos](README.md) registra e-mail e SMS como pendência da fonte legada. Confirmar o canal e o responsável pela entrega.

### 6.6 Consistência no cliente

Como o refresh token é rotacionado a cada renovação, o cliente não deve enviar renovações simultâneas com o mesmo refresh token. A implementação do cliente deve prever renovação única compartilhada entre requisições, repetição única da requisição original, sincronização de tokens, sessão e logout entre abas e prevenção de solicitações de confirmação duplicadas, sem enfraquecer a detecção de reutilização no backend.

> **PENDENTE:** detalhar essas instruções na Task de frontend correspondente.

## 7. Interfaces

As interfaces do módulo estão no [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml). Caminhos, parâmetros, payloads, respostas e códigos de erro não são reproduzidos aqui.

| Operação | Operação OpenAPI |
| --- | --- |
| Verificação de disponibilidade | `getHealth` |
| Login | `login` |
| Identidade do usuário autenticado e sessão | `getCurrentUser` |
| Permissões efetivas do usuário autenticado | `getCurrentUserPermissions` |
| Renovação do acesso | `refreshSession` |
| Confirmação de atividade | `confirmSessionActivity` |
| Logout | `logout` |
| Solicitação de código de redefinição de senha | `forgotPassword` |
| Validação do código de redefinição | `verifyPasswordCode` |
| Conclusão da redefinição de senha | `resetPassword` |
| Alteração de senha autenticada | `changePassword` |

O contrato aplica o prefixo público `/api/v1` ([ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md)), `camelCase` ([ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md)), envelope `success`/`data`/`error` com validação em HTTP 400 ([ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md)) e HTTP 403 com `FORBIDDEN` e `details.requiredPermission` ([ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)). As convenções compartilhadas estão em [convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md).

As operações `password/forgot`, `password/verify-code` e `password/reset` do [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) substituem `POST /auth/password/reset/request` e `POST /auth/password/reset/confirm` da fonte legada.

A alteração de senha autenticada (`RF-AUTH-24`) não constava do contrato de origem e foi acrescentada como `POST /auth/password/change`, no caminho sugerido por este HLD.

> **PENDENTE:** definir o efeito dessa alteração sobre as demais sessões e refresh tokens do usuário (`RN-AUTH-10`).

> **PENDENTE:** definir a raiz do recurso do usuário autenticado. O contrato mantém `GET /auth/me` (ADR-013) e `GET /me/permissions` (ADR-019).

> **PENDENTE:** o contrato define as claims do access token como `user_id`, `session_id`, `roles`, `token_type`, `iat` e `exp`, enquanto o ADR-005 registra `sub`, `iat` e `exp` como claims mínimas. Conciliar as duas definições.

> **PENDENTE:** o contrato descreve o refresh token como "opaco, assinado e persistido somente como SHA-256", sem mencionar o pepper proposto pelo ADR-005. Confirmar se existe assinatura e se o hash utiliza pepper.

> **PENDENTE:** a fonte legada cita o contrato `auth-api-refresh-token.openapi.yaml`, substituído pelo contrato publicado. Confirmar se pode ser descartado.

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

O [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) propõe devolver `roles` no objeto do usuário autenticado, com os códigos `admin`, `hr`, `manager` e `employee`, e o [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) propõe expor as permissões efetivas em `data.permissions` e responder HTTP 403 com `FORBIDDEN` e `details.requiredPermission`.

O ADR-007 registra que uma permissão pode ser **irrestrita ou condicional a um escopo**, conforme a [matriz de permissões de Estrutura Organizacional](../estrutura-organizacional/matriz-de-permissoes.md). Por isso cada item de `data.permissions` é um objeto com `code` e `scope` opcional.

O ADR-020 reserva o termo `role` ao papel de autorização em todo o SURA, mantendo o significado da entidade `Role` deste módulo. O catálogo de cargos organizacionais usa `jobTitle`.

> **PENDENTE:** o ADR-007 mantém em aberto o vocabulário do escopo, o módulo proprietário dos perfis e das permissões, os dados de autorização incluídos no access token e o comportamento de revogação quando perfis ou vínculos mudarem. Aprová-lo antes de tratar `roles` e `permissions` como contrato estável.

> **PENDENTE:** definir como o `AuthorizationService` avalia o escopo de uma permissão condicional, o que pode exigir consultar vínculos mantidos por Estrutura Organizacional e Usuários a cada requisição.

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

> **PENDENTE:** unificar a convenção de nomes dos eventos, hoje misturando `snake_case` em português e `PascalCase` em inglês, e os campos do schema geral (`RNF-AUD-09`). O [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) alcança apenas os contratos públicos e mantém pendente o seu alcance sobre os eventos de auditoria.

> **PENDENTE:** definir os eventos de auditoria das operações introduzidas pelo [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), em especial o envio e o reenvio do código, a validação do código e a emissão do `resetToken`, hoje não cobertos por `RN-AUTH-20` a `RN-AUTH-23`.

## 11. Disponibilidade e desempenho

- A Auth API não mantém estado local e pode escalar horizontalmente; PostgreSQL e Redis são dependências críticas.
- A escala horizontal ocorre pelo número de tarefas do serviço no ECS com Fargate, e produção utiliza múltiplas tarefas, conforme o ADR-002. O dimensionamento depende de testes de carga, pendentes na [seção 12 do HLD geral](../../02-arquitetura/hld/hld-geral-sura.md#12-pendências-para-evolução).
- Metas de disponibilidade e tempo de resposta estão em `RNF-DISP-01`, `RNF-DESP-01` e `RNF-DESP-02`. A fonte legada propõe 99,5% mensais, login em até 2 segundos e validação de token em até 500 milissegundos, ainda não aprovados.

Quando o limitador de requisições estiver indisponível, o contrato determina modo *fail closed*: a operação é impedida e a resposta é HTTP 503 com o código `AUTH_RATE_LIMIT_UNAVAILABLE`. O excesso de requisições retorna HTTP 429 com o header `Retry-After`.

> **PENDENTE:** registrar essa decisão no [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md), que ainda a mantém como item não decidido.

## 12. Decisões relacionadas

| ADR | Assunto | Status |
| --- | --- | --- |
| [ADR-001](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) | Persistência por microsserviço | Proposto |
| [ADR-002](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md) | Execução dos microsserviços no ECS com Fargate | Aceito |
| [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) | Ciclo de vida dos tokens e sessões | Proposto |
| [ADR-006](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) | Proteção e armazenamento de senhas | Proposto |
| [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) | Modelo de autorização | Proposto |
| [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) | Retenção e integridade da auditoria | Proposto |
| [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) | Redis para limite de requisições e cache | Proposto |
| [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) | `camelCase` nos contratos públicos | Proposto |
| [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) | Validação HTTP 400 segura e estrita | Proposto |
| [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) | Versionamento público em `/api/v1` | Proposto |
| [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) | Identidade e papéis na autenticação | Proposto |
| [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) | Recuperação de senha com código de seis dígitos | Proposto |
| [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) | Mutações de colaboradores no Serviço de Usuários | Proposto |
| [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) | Respostas e erros de autorização | Proposto |

## 13. Riscos

| Risco | Tratamento |
| --- | --- |
| Renovações simultâneas com o mesmo refresh token acionarem falsamente a detecção de reutilização | Renovação única compartilhada no cliente ([seção 6.6](#66-consistência-no-cliente)) |
| Indisponibilidade do Redis afetar login e renovação | Comportamento pendente no ADR-009 |
| Divergência entre a infraestrutura da fonte legada e a do HLD geral | Encerrada: plataforma alinhada ao ADR-002 e descrição legada registrada como histórico na [seção 3.1](#31-visão-lógica) |
| Código de seis dígitos ampliar a superfície de tentativa automatizada na redefinição de senha | Limite de tentativas e de reenvio do ADR-014, a ser registrado em requisito não funcional ([seção 6.5](#65-redefinição-e-alteração-de-senha) e `RNF-SEG-08`) |
| `roles` e `permissions` serem implementados antes da aprovação integral do ADR-007 | Pendência da [seção 9](#9-autorização) |
| Avaliação do escopo das permissões condicionais depender de dados de outros domínios a cada requisição | Pendência da [seção 9](#9-autorização); cache de autorização previsto no [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) |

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

A implantação segue a [seção 8 do HLD geral](../../02-arquitetura/hld/hld-geral-sura.md#8-arquitetura-de-implantação): serviço ECS com Fargate por ambiente e pipeline com imagem versionada no ECR.

> **PENDENTE:** revisar a seção de ambientes e deploy da fonte legada contra o HLD geral, o ADR-002 e o ADR-004, descartando o que se refere a ALB, Nginx ou EC2, e, quando aplicável, registrar o restante em `docs/08-operacao/`.

> **PENDENTE:** a fonte legada cita DER, diagrama de classes, diagramas de sequência e diagramas C4 que não estão neste repositório. Publicá-los em `docs/02-arquitetura/diagramas/` ou `assets/diagramas/` e referenciá-los aqui.

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
