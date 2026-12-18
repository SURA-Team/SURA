---
tipo: hld
aliases:
  - HLD do módulo — Autenticação e Acessos
  - HLD Auth
status: aprovado
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/hld
  - status/aprovado
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# HLD do módulo — Autenticação e Acessos

## Controle do documento

| Campo | Valor |
| --- | --- |
| Documento | High-Level Design (HLD) do módulo de Autenticação e Acessos |
| Versão | 0.1 |
| Status | Aprovado |
| Data da revisão | 2026-10-05 |
| Fonte inicial | Documento legado `Protótipo de Alto Nível` (HLD), versão 1.0 de 05/03/2026, incluindo a atualização complementar de refresh token e sessão |
| Público-alvo | Desenvolvimento, arquitetura, qualidade e responsáveis técnicos |

## 1. Objetivo

Este documento apresenta a arquitetura de alto nível do serviço de Autenticação e Acessos: componentes, dados, fluxos macro, segurança, auditoria e decisões relacionadas.

Ele complementa o [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md) e não substitui o [Overview de Autenticação e Acessos](README.md), os [requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md), as [regras de negócio de Autenticação e Acessos](regras-de-negocio.md), os [requisitos não funcionais de Autenticação e Acessos](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md), os ADRs ou os contratos OpenAPI. Payloads, regras detalhadas e instruções de implementação permanecem nessas fontes ou nas Tasks.

A fonte legada foi considerada a referência inicial do estado do backend de autenticação. As decisões arquiteturais derivadas dela foram avaliadas nos ADRs correspondentes; somente ADRs aceitos e aprovados constituem decisões vigentes.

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
- ambientes, pipeline e estratégia de deploy, tratados no HLD geral, no [ADR-004](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md) e em `docs/08-operacao/`.

O [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), na revisão de 2026-10-02, resolve a divergência: o Serviço de Usuários, por meio do braço de Perfis e Permissões, é proprietário de perfis, permissões registradas e vínculos de acesso, enquanto a Auth API consulta e expõe esses dados ao restante do SURA.

## 3. Componentes

### 3.1 Visão lógica

```mermaid
flowchart LR
    Cliente[Cliente autenticado]
    Gateway[WAF e gateway de API]
    Integracao[Integração privada e balanceamento]
    Auth[Auth API - Python stateless<br/>contêiner gerenciado]
    PG[(PostgreSQL)]
    Redis[(Redis)]
    Perfis[Perfis e permissões]
    Email[Serviço de e-mail]
    Logs[Serviço de logs centralizado]

    Cliente --> Gateway --> Integracao --> Auth
    Auth --> PG
    Auth --> Redis
    Auth --> Perfis
    Auth --> Email
    Auth --> Logs
```

| Componente | Responsabilidade |
| --- | --- |
| WAF e gateway de API | Entrada pública única do SURA, conforme a [seção 5.2 do HLD geral](../../02-arquitetura/hld/hld-geral-sura.md#52-camada-de-entrada): proteção de borda, roteamento e limites de requisição. |
| Integração privada e balanceamento | Encaminhamento do gateway de API às instâncias da Auth API em sub-redes privadas, sem exposição direta do serviço aos clientes. |
| Auth API | Serviço Python sem estado local, responsável por autenticação, tokens, sessões, senha e auditoria. Executa como serviço próprio em contêineres gerenciados. |
| PostgreSQL | Persistência de sessões, refresh tokens, tentativas, bloqueios, solicitações de redefinição e auditoria. |
| Redis | Contadores compartilhados de limite de requisições e cache de autorização, conforme [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) (status: Aceito). |
| Perfis e permissões | O Serviço de Usuários é a fonte de verdade de perfis, permissões registradas e vínculos de acesso, conforme o ADR-007. |
| Serviço de e-mail | Entrega do código de redefinição de senha. |
| Serviço de logs centralizado | Recebimento de logs estruturados e eventos de auditoria. |

#### Plataforma de execução

A Auth API segue o [ADR-002](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md) e a [seção 8.1 do HLD geral](../../02-arquitetura/hld/hld-geral-sura.md#81-organização-na-nuvem):

- **Entrada de tráfego:** WAF e gateway de API; o gateway alcança o serviço por integração privada e balanceamento;
- **Execução:** um serviço de contêineres gerenciados dedicado à Auth API, em sub-redes privadas, com definição de execução, health check, configuração e escala próprias;
- **Imagem:** imagem Docker versionada publicada no registro privado de imagens;
- **Logs:** enviados ao serviço de logs centralizado;
- **Infraestrutura:** descrita em Terraform, conforme o [ADR-024](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md).

> **Histórico — descrição legada:** a fonte legada (`Protótipo de Alto Nível`, versão 1.0 de 05/03/2026) descrevia a entrada como um balanceador de carga do provedor, Nginx como proxy reverso e execução em máquinas virtuais. Essa descrição foi superada pelo ADR-002, que rejeita máquinas virtuais gerenciadas pela equipe, e **não representa a arquitetura vigente**. A divergência com o HLD geral foi encerrada pela [TASK-DOC-025](../../09-tasks/documentacao/task-doc-025-corrigir-plataforma-de-execucao-no-hld-do-modulo.md) em 2026-10-03. Eventual migração do que estiver em execução hoje é trabalho de infraestrutura, fora deste documento.

Os clientes do SURA são o aplicativo React Native e o futuro aplicativo desktop, conforme a [seção 5.1 do HLD geral](../../02-arquitetura/hld/hld-geral-sura.md#51-clientes).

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

| Entidade               | Finalidade                                                                                                                                                                                               | Propriedade                                      |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| `User`                 | Credencial do usuário: hash da senha associado ao identificador do Serviço de Usuários, conforme o [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md)                    | Auth                                             |
| `Session`              | Contexto do login: origem, user-agent, datas, situação e validade                                                                                                                                        | Auth                                             |
| `RefreshToken`         | Hash do refresh token, vínculo com usuário, sessão e dispositivo, situação e rastreio da rotação                                                                                                         | Auth                                             |
| Dispositivo            | Identificador opaco gerado pelo aplicativo no primeiro uso, vínculo com o usuário e situação de revogação, conforme o [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) | Auth                                             |
| `LoginAttempt`         | Tentativas de login                                                                                                                                                                                      | Auth                                             |
| `UserLock`             | Bloqueio temporário por tentativas inválidas                                                                                                                                                             | Auth                                             |
| `PasswordResetRequest` | Solicitação de recuperação de senha com duas credenciais distintas, conforme o [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md): o código de seis dígitos enviado por e-mail e o `resetToken` emitido somente depois da validação bem-sucedida do código. Cada credencial tem hash, validade e situação de uso próprios; o valor bruto nunca é gravado | Auth                                             |
| `AuditLog`             | Eventos de auditoria                                                                                                                                                                                     | Auth                                             |
| `Role`                 | Perfil de autorização, identificado por código estável em minúsculas levado em `roles`, conforme o [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md). A Auth API apenas o consulta e o mantém em cache no Redis | Serviço de Usuários, conforme o [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) |

Papéis, permissões e vínculos de acesso não fazem parte do modelo de dados da Auth API. A entidade `Role` mantém o significado de perfil de autorização, mas deixa de ser propriedade da Auth API, conforme o ADR-013, e consta da tabela para registrar esse significado e sua propriedade. Conforme o [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), o Serviço de Usuários é proprietário desses dados, e a Auth API os consulta e mantém somente cache no Redis, sem espelhamento em seu banco.

A sessão e o refresh token são entidades distintas: o refresh token pode estar dentro da validade e, ainda assim, ser recusado porque a sessão expirou, foi encerrada ou foi comprometida (`RN-AUTH-31` e `RN-AUTH-32`).

> **PENDENTE:** substituir o repositório estruturado em memória pela persistência alvo em banco PostgreSQL lógico e credenciais exclusivos da Auth API, com migrations controladas pelo serviço, conforme o [ADR-001](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md).

O e-mail e a situação do usuário pertencem ao Serviço de Usuários e não são replicados nem mantidos em cache pela Auth API. O [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) define a consulta síncrona a esse serviço no login, na renovação e na solicitação de redefinição de senha, para localizar o usuário e aplicar `RN-AUTH-01` e `RN-AUTH-03`, e a resposta HTTP 503 com `SERVICE_UNAVAILABLE` quando ele estiver indisponível.
## 5. Tokens e sessão

Os valores abaixo foram definidos pelo [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Aceito).

| Elemento | Decisão vigente |
| --- | --- |
| Access token | JWT RS256, validade de 15 minutos, vinculado à sessão |
| Refresh token | Valor opaco, persistido somente como hash SHA-256 com *pepper*, vinculado a usuário, sessão e dispositivo, validade de 7 dias e rotação a cada renovação bem-sucedida |
| Sessão | Janela de inatividade de 30 minutos e teto absoluto de 12 horas, renovada pelo uso sem confirmação explícita |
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

O limite de requisições deve ser verificado antes da emissão dos tokens. Quando excedido, nenhum token é emitido, conforme os ADRs [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) e [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md).

> **PENDENTE:** a sequência legada cita validação de "assinatura" do refresh token, embora ele seja um valor opaco localizado por hash. Confirmar se existe assinatura ou se a validação é somente por hash.

### 6.3 Sessão deslizante

A sessão é renovada pelo uso, conforme o [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md):

- cada requisição autenticada bem-sucedida renova a janela de inatividade de 30 minutos;
- 30 minutos sem nenhuma requisição encerram a sessão;
- independentemente da atividade, a sessão termina 12 horas após sua criação, pelo teto absoluto;
- o backend não emite aviso de expiração nem exige ação do usuário para manter a sessão.

### 6.4 Logout

Requisitos e regras: `RF-AUTH-05`, `RF-AUTH-20`, `RN-AUTH-05` e `RN-AUTH-25`.

O logout encerra a sessão e impede novas renovações vinculadas a ela.

### 6.5 Redefinição e alteração de senha

Requisitos e regras: `RF-AUTH-07`, `RF-AUTH-08`, `RF-AUTH-14`, `RF-AUTH-15`, `RF-AUTH-17`, `RF-AUTH-24`, `RN-AUTH-09`, `RN-AUTH-10` e `RN-AUTH-11`.

- A solicitação de redefinição responde de forma neutra, sem revelar se o usuário existe (`RNF-SEG-07`).
- A comprovação de redefinição é um valor opaco, persistido somente como hash (`RNF-SEG-09`), com validade limitada e uso único.
- A conclusão da redefinição atualiza o hash da senha e invalida as sessões e os refresh tokens do usuário.
- A alteração de senha por usuário autenticado exige access token válido e confirmação da senha atual.

O [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) substitui o link com token por três etapas: envio de código de seis dígitos por e-mail, validação do código com emissão de um `resetToken` opaco de uso único e conclusão da redefinição com esse token. Ambas as credenciais permanecem persistidas somente por hash, com validade de 10 minutos.

O contrato define que a conclusão da redefinição marca o `resetToken` como utilizado e revoga **todas** as sessões e refresh tokens do usuário, o que satisfaz `RN-AUTH-10` e encerra também a sessão eventualmente em uso.

> **PENDENTE:** confirmar se a mesma invalidação se aplica à alteração autenticada de senha (`RF-AUTH-24`), que não possui operação no contrato.

> **PENDENTE:** definir o componente responsável pelo envio e pela operação da entrega do código por e-mail. O canal único já está definido no [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md); SMS está fora do escopo.

### 6.6 Consistência no cliente

Como o refresh token é rotacionado a cada renovação, o cliente não deve enviar renovações simultâneas com o mesmo refresh token. A implementação do cliente deve prever renovação única compartilhada entre requisições, repetição única da requisição original, sincronização de tokens, sessão e logout entre abas e prevenção de solicitações de confirmação duplicadas, sem enfraquecer a detecção de reutilização no backend.

> **PENDENTE:** detalhar essas instruções na Task de frontend correspondente.

## 7. Interfaces

As interfaces do módulo estão no [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml). Parâmetros, payloads, respostas e códigos de erro não são reproduzidos aqui. Os caminhos abaixo são relativos ao prefixo público `/api/v1`, declarado em `servers` no contrato.

| Operação | Caminho | Operação OpenAPI |
| --- | --- | --- |
| Verificação de disponibilidade | `GET /health` | `getHealth` |
| Login | `POST /auth/login` | `login` |
| Identidade do usuário autenticado e sessão | `GET /auth/me` | `getCurrentUser` |
| Permissões efetivas do usuário autenticado | `GET /auth/me/permissions` | `getCurrentUserPermissions` |
| Renovação do acesso | `POST /auth/refresh` | `refreshSession` |
| Logout | `POST /auth/logout` | `logout` |
| Solicitação de código de redefinição de senha | `POST /auth/password/forgot` | `forgotPassword` |
| Validação do código de redefinição | `POST /auth/password/verify-code` | `verifyPasswordCode` |
| Conclusão da redefinição de senha | `POST /auth/password/reset` | `resetPassword` |
| Alteração de senha autenticada | `POST /auth/password/change` | `changePassword` |

O contrato aplica o prefixo público `/api/v1` ([ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md)), `camelCase` ([ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md)), envelope `success`/`data`/`error` com validação em HTTP 400 ([ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md)) e HTTP 403 com `FORBIDDEN` e `details.requiredPermission` ([ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)). As convenções compartilhadas estão em [convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md).

As operações `password/forgot`, `password/verify-code` e `password/reset` do [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) substituem as duas rotas de redefinição da fonte legada, identificadas no próprio ADR-014, que deixam de fazer parte das interfaces do módulo.

A alteração de senha autenticada (`RF-AUTH-24`) não constava do contrato de origem e foi acrescentada como `POST /auth/password/change`, no caminho sugerido por este HLD.

> **PENDENTE:** definir o efeito dessa alteração sobre as demais sessões e refresh tokens do usuário (`RN-AUTH-10`).

Os ADRs [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) e [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) definem uma raiz única para o usuário autenticado, `/auth/me`: `GET /auth/me` devolve o mesmo objeto `User` do login, e `GET /auth/me/permissions` devolve as permissões efetivas.

> **PENDENTE:** alinhar o contrato às claims `sub`, `sessionId`, `roles`, `iat`, `exp`, `iss` e `aud` definidas no [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), removendo `user_id` e `token_type` e substituindo `session_id` por `sessionId`.

> **PENDENTE:** alinhar o contrato e a implementação ao [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md): o refresh token é opaco, não é JWT e seu hash SHA-256 utiliza *pepper* em segredo gerenciado. A implementação do *pepper* está encaminhada na [TASK-AUTH-016](../../09-tasks/backend/task-auth-016-refresh-token-por-dispositivo.md).

> **PENDENTE:** a fonte legada cita o contrato `auth-api-refresh-token.openapi.yaml`, substituído pelo contrato publicado. Confirmar se pode ser descartado.

## 8. Segurança

| Tema | Diretriz | Referência |
| --- | --- | --- |
| Senhas | Função de derivação de senha; a fonte legada prefere Argon2id e aceita bcrypt | [ADR-006](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), `RNF-SEG-05` |
| Refresh tokens e comprovações de redefinição | Armazenamento somente por hash; refresh token em SHA-256 com *pepper* em segredo gerenciado | ADR-005, `RNF-SEG-09` |
| Assinatura do access token | RS256, com chave privada exclusiva da Auth API e publicação da chave pública | ADR-005, `RNF-SEG-03` |
| Trânsito | HTTPS com TLS 1.2 ou superior | `RNF-SEG-02` |
| Força bruta | Limite de requisições e bloqueio aplicados de forma consistente entre instâncias | `RN-AUTH-14`, `RNF-SEG-08`, ADR-009 |
| Enumeração de usuários | Respostas neutras no login e na redefinição; motivos detalhados somente na auditoria | `RNF-SEG-07` |
| Segredos | Pepper e chaves no gerenciador de segredos ou no serviço de chaves do provedor | HLD geral |

## 9. Autorização

A cada requisição autenticada, o access token é validado e as permissões exigidas pela operação são verificadas. A falta de permissão resulta em HTTP 403 e gera auditoria de acesso negado (`RF-AUTH-21` e `RN-AUTH-29`).

O [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) rejeita o espelhamento de perfis no banco da Auth API: o Serviço de Usuários é a fonte de verdade, e a Auth API consulta esse serviço e mantém cache no Redis.

O [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) define `roles` no objeto do usuário autenticado, com os códigos dos perfis do usuário em lista aberta, em minúsculas, e `admin` como único código garantido, e o [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) define as permissões efetivas em `data.permissions` e a resposta HTTP 403 com `FORBIDDEN` e `details.requiredPermission`.

O ADR-007 registra que uma permissão pode ser **irrestrita ou condicional a um escopo**, conforme a [matriz de permissões de Estrutura Organizacional](../estrutura-organizacional/matriz-de-permissoes.md). Por isso cada item de `data.permissions` é um objeto com `code` e `scope` opcional.

O ADR-020 reserva o termo `role` ao papel de autorização em todo o SURA, mantendo o significado da entidade `Role` deste módulo. O catálogo de cargos organizacionais usa `jobTitle`.

O [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) define o vocabulário fechado de escopo, atribui perfis e vínculos de acesso ao Serviço de Usuários, mantém somente `roles` no access token e exige invalidação imediata do cache quando as permissões de um perfil ou o vínculo entre usuário e perfil mudarem.

> **PENDENTE:** definir como o `AuthorizationService` avalia o escopo de uma permissão condicional, o que pode exigir consultar vínculos mantidos por Estrutura Organizacional e Usuários a cada requisição.

## 10. Auditoria e observabilidade

Os eventos são enviados em JSON estruturado ao serviço de logs centralizado e não podem conter senhas nem tokens completos (`RNF-LGPD-01`, `RNF-LGPD-04` e `RNF-AUD-06`). A retenção e a imutabilidade estão definidas no [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md): os eventos de segurança, como login, falha de autenticação, sessão, renovação e autorização negada, são retidos por 5 anos e arquivados em armazenamento de objetos com retenção imutável (WORM), conforme a [seção 9 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#9-observabilidade-e-auditoria).

Conforme o [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), os nomes e os campos dos eventos de auditoria usam `camelCase` (`RNF-AUD-09`). Nomenclatura da fonte legada convertida para essa convenção, a ser formalizada no contrato de eventos:

| Grupo | Eventos |
| --- | --- |
| Login e bloqueio | `loginSuccess`, `loginFailure`, `loginBlocked`, `loginUnblocked` |
| Emissão e logout | `tokenEmitido`, `logout` |
| Renovação — referência de negócio | `tokenRenovado` |
| Renovação — nomes técnicos | `tokenRefreshSucceeded`, `refreshTokenRotated`, `refreshTokenReuseDetected`, `tokenRefreshDeniedExpiredToken`, `tokenRefreshDeniedExpiredSession`, `tokenRefreshDeniedRevokedToken`, `tokenRefreshDeniedInvalidToken`, `tokenRefreshDeniedInactiveUser`, `tokenRefreshDeniedBlockedUser`, `tokenRefreshDeniedRateLimited` |
| Senha | `senhaResetSolicitada`, `senhaAlterada`, `senhaResetFalha` |
| Acesso negado | `acessoNegadoAutenticacao`, `acessoNegadoAutorizacao` |

Os eventos de bloqueio e desbloqueio do login são `loginBlocked` e `loginUnblocked`, os nomes gravados pela Auth API, que substituem `usuarioBloqueado` e `usuarioDesbloqueado` da fonte legada, conforme o [ADR-041 — Bloqueio de login por tentativas inválidas](../../02-arquitetura/adrs/ADR-041-bloqueio-de-login-por-tentativas-invalidas.md).

Campos propostos para os eventos de renovação, quando disponíveis: `userId`, `refreshTokenId`, `ipAddress`, `userAgent`, `eventType`, `failureReason`, `createdAt` e `correlationId` ou `requestId`.

A conversão mantém o idioma de cada nome, como prevê o ADR-010 para os campos em português. Eventos já gravados permanecem no formato anterior, e consultas sobre a trilha histórica precisam considerar as duas convenções. A conversão no código está na [TASK-AUTH-023 — Migrar o auth-api para camelCase e /api/v1](../../09-tasks/backend/task-auth-023-migrar-para-camelcase-e-api-v1.md).

> **PENDENTE:** decidir o idioma dos nomes e dos campos dos eventos de auditoria, hoje misturado entre português e inglês. O ADR-010 não trata o idioma; a decisão deve ser registrada no contrato de eventos ou em ADR próprio.

> **PENDENTE:** definir os eventos de auditoria para envio e reenvio do código, validação do código e emissão do `resetToken` introduzidos pelo [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), ainda não cobertos por `RN-AUTH-20` a `RN-AUTH-23`.

## 11. Disponibilidade e desempenho

- A Auth API não mantém estado local e pode escalar horizontalmente; PostgreSQL e Redis são dependências críticas.
- A escala horizontal ocorre pelo número de instâncias do serviço, e produção utiliza múltiplas instâncias, conforme o ADR-002. O dimensionamento depende de testes de carga, pendentes na [seção 12 do HLD geral](../../02-arquitetura/hld/hld-geral-sura.md#12-pendências-para-evolução).
- Metas de disponibilidade e tempo de resposta estão em `RNF-DISP-01`, `RNF-DESP-01` e `RNF-DESP-02`. A fonte legada propõe 99,5% mensais, login em até 2 segundos e validação de token em até 500 milissegundos, ainda não aprovados.

Quando o limitador de requisições estiver indisponível, o contrato determina modo *fail closed*: a operação é impedida e a resposta é HTTP 503 com o código `AUTH_RATE_LIMIT_UNAVAILABLE`. O excesso de requisições retorna HTTP 429 com o header `Retry-After`.

O modo *fail closed* e a resposta HTTP 503 com `AUTH_RATE_LIMIT_UNAVAILABLE` estão definidos no [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md).

## 12. Decisões relacionadas

| ADR | Assunto | Status |
| --- | --- | --- |
| [ADR-001](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) | Persistência por microsserviço | Aceito |
| [ADR-002](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md) | Execução dos microsserviços em contêineres gerenciados | Aceito |
| [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) | Ciclo de vida dos tokens e sessões | Aceito |
| [ADR-006](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) | Proteção e armazenamento de senhas | Aceito |
| [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) | Modelo de autorização | Aceito |
| [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) | Retenção e integridade da auditoria | Aceito |
| [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) | Redis para limite de requisições e cache | Aceito |
| [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) | `camelCase` nos contratos públicos | Aceito |
| [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) | Validação HTTP 400 segura e estrita | Aceito |
| [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) | Versionamento público em `/api/v1` | Aceito |
| [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) | Identidade e papéis na autenticação | Aceito |
| [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) | Recuperação de senha com código de seis dígitos | Aceito |
| [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) | Mutações de colaboradores no Serviço de Usuários | Aceito |
| [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) | Respostas e erros de autorização | Aceito |
| [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) | Dados de usuário na autenticação | Aceito |

## 13. Riscos

| Risco | Tratamento |
| --- | --- |
| Renovações simultâneas com o mesmo refresh token acionarem falsamente a detecção de reutilização | Renovação única compartilhada no cliente ([seção 6.6](#66-consistência-no-cliente)) |
| Indisponibilidade do Redis afetar login e renovação | Modo *fail closed* com HTTP 503, conforme o ADR-009; monitorar o Redis como dependência crítica |
| Divergência entre a infraestrutura da fonte legada e a do HLD geral | Encerrada: plataforma alinhada ao ADR-002 e descrição legada registrada como histórico na [seção 3.1](#31-visão-lógica) |
| Código de seis dígitos ampliar a superfície de tentativa automatizada na redefinição de senha | Limite de tentativas e de reenvio do ADR-014, a ser registrado em requisito não funcional ([seção 6.5](#65-redefinição-e-alteração-de-senha) e `RNF-SEG-08`) |
| `roles` e `permissions` divergirem do modelo aceito no ADR-007 | Aplicar propriedade, escopos e invalidação conforme a [seção 9](#9-autorização) |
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

A implantação segue a [seção 8 do HLD geral](../../02-arquitetura/hld/hld-geral-sura.md#8-arquitetura-de-implantação): serviço de contêineres gerenciados por ambiente e pipeline com imagem versionada no registro privado de imagens.

> **PENDENTE:** revisar a seção de ambientes e deploy da fonte legada contra o HLD geral, o ADR-002 e a decisão vigente do [ADR-004](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md), descartando o que se refere ao balanceador de carga da fonte legada, ao Nginx ou às máquinas virtuais, e, quando aplicável, registrar o resultado em `docs/08-operacao/`.

> **PENDENTE:** a fonte legada cita DER, diagrama de classes, diagramas de sequência e diagramas C4 que não estão neste repositório. Publicá-los em `docs/02-arquitetura/diagramas/` ou `assets/diagramas/` e referenciá-los aqui.
