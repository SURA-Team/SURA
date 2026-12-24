---
tipo: contrato
aliases:
  - Contratos OpenAPI
  - Convenções dos contratos OpenAPI
status: aprovado
area: contratos
atualizado_em: 2026-12-24
tags:
  - tipo/contrato
  - status/aprovado
  - area/contratos
---

# Contratos OpenAPI

Esta pasta mantém os contratos de integração HTTP do SURA. Ela registra apenas o contexto
que não pertence ao schema; endpoints, parâmetros, payloads, respostas e erros ficam nos
arquivos OpenAPI.

## Organização

Existe um arquivo por microsserviço, conforme a seção 5.3 do
[HLD geral](../../02-arquitetura/hld/hld-geral-sura.md), que determina a publicação de um
contrato OpenAPI por serviço.

| Arquivo | Serviço | Módulo |
| --- | --- | --- |
| [contrato OpenAPI de Autenticação e Acessos](autenticacao-e-acessos.openapi.yaml) | Autenticação e Acessos | [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md) |
| [contrato OpenAPI de Estrutura Organizacional](estrutura-organizacional.openapi.yaml) | Estrutura Organizacional | [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (sem Overview) |
| [Contrato OpenAPI de Arquivos](arquivos.openapi.yaml) | Arquivos | [Overview de Arquivos](../../03-modulos/arquivos/README.md) |
| [contrato OpenAPI de Usuários](usuarios.openapi.yaml) | Usuários | [Overview de Usuários](../../03-modulos/usuarios/README.md) |
| [Contrato OpenAPI de Chat](chat.openapi.yaml) | Chat | Sem Overview; [SPEC-022 — Conversas: 1 pra 1, grupos e canais](../../../specs/022-conversas/spec.md) e [SPEC-023 — Solicitações de conversa e perfil restrito](../../../specs/023-solicitacoes-e-perfil-restrito/spec.md) |
| [Contrato OpenAPI de Gerenciamento de Tarefas](gerenciamento-de-tarefas.openapi.yaml) | Gerenciamento de Tarefas | [SPEC-035 — Criar e atribuir tarefa](../../../specs/035-criar-e-atribuir-tarefa/spec.md), [SPEC-036 — Minhas tarefas](../../../specs/036-minhas-tarefas/spec.md), [SPEC-038 — Painel da equipe](../../../specs/038-painel-da-equipe/spec.md) e [SPEC-039 — Busca e filtros de tarefas](../../../specs/039-busca-de-tarefas/spec.md) (sem Overview) |
| [Contrato OpenAPI de Notificações](notificacoes.openapi.yaml) | Notificações | Transversal; [SPEC-040 — Notificações do SURA](../../../specs/040-notificacoes-do-sura/spec.md) |

Os contratos de Autenticação e Acessos e de Estrutura Organizacional derivam do contrato de
API do SURA, versão 1.0.0 de 22/09/2026, consolidado a partir do backend `auth-api`, do
contrato do aplicativo e dos alinhamentos da mesma data. O contrato de Usuários foi
elaborado pela [TASK-DOC-030 — Elaborar o contrato OpenAPI do Serviço de Usuários](../../09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md)
e completado pela [TASK-DOC-039 — Completar o contrato de Usuários para as features do MVP](../../09-tasks/documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md),
a partir dos ADRs e das Feature Specs do módulo. O contrato de Arquivos foi elaborado pela
TASK-DOC-033 e pela TASK-DOC-040, a partir do
[ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), do
[ADR-023](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) e
das Feature Specs de Arquivos.

O contrato REST do Chat nasceu na SPEC-022, com as conversas e os participantes; as
mensagens e o contrato WebSocket entram pela SPEC-024. A SPEC-023 acrescenta Solicitações
e o perfil restrito, e as mensagens fixadas, favoritas e categorizadas entram pela SPEC-034.

O contrato de Gerenciamento de Tarefas foi elaborado na SPEC-035 (`specs/035-criar-e-atribuir-tarefa/`), a partir do
[ADR-047](../../02-arquitetura/adrs/ADR-047-quem-atribui-e-quem-ve-tarefas.md) e do
[ADR-046](../../02-arquitetura/adrs/ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md),
e ampliado na SPEC-036 (`specs/036-minhas-tarefas/`), com a lista Minhas tarefas, a edição, o
status, a devolução e a exclusão do lembrete.

O contrato de Notificações foi elaborado na SPEC-040 (`specs/040-notificacoes-do-sura/`), a partir do
[ADR-060](../../02-arquitetura/adrs/ADR-060-push-do-aplicativo-por-fcm-e-apns.md). É por ele que todos os
serviços publicam avisos: nenhum outro contrato tem rota de push, de central ou de aviso lido.
A [SPEC-028 — Notificações e silenciar conversa](../../../specs/028-notificacoes/spec.md) acrescenta
os tipos de aviso do Chat e a tela `conversation`.

Os contratos permanecem em arquivos separados porque cada microsserviço publica e evolui o
seu próprio contrato. Eles compartilham nomes de componentes, como `bearerAuth`, `Error`,
`ValidationError` e `AccessTokenFailed`, e por isso não devem ser fundidos em um único
arquivo: a fusão exigiria renomear esses componentes e quebraria a correspondência entre
contrato e serviço.

## Ferramenta e validação

O arquivo [`redocly.yaml`](../../../redocly.yaml), na raiz do repositório, registra os
contratos com apelidos. Um único comando alcança todos:

```bash
npx @redocly/cli lint                          # valida todos os contratos
npx @redocly/cli lint autenticacao-e-acessos   # valida um contrato pelo apelido
npx @redocly/cli stats estrutura-organizacional
```

Para visualizar os contratos como documentação navegável, gere o HTML de todos eles a
partir da raiz do repositório:

```bash
powershell -ExecutionPolicy Bypass -File scripts/gerar-visualizacao.ps1   # Windows
sh scripts/gerar-visualizacao.sh                                          # Git Bash, macOS e Linux
```

O script gera um HTML por contrato registrado no `redocly.yaml`, em
`docs/04-contratos/visualizacao/`. O contrato alterado numa branch é gerado a partir do
próprio arquivo, já que a alteração é feita no caminho final, por PR.

Essa pasta é ignorada pelo Git: o YAML é a fonte, e o HTML não é versionado. Gere-o de
novo sempre que um contrato mudar, inclusive depois de atualizar a branch.

A regra `info-license` está desativada porque o SURA é um sistema interno e não distribui
suas APIs sob licença pública.

## Base pública e versionamento

Todas as rotas públicas são expostas sob `/api/v1` pelo gateway de API, conforme o
[ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md). Os caminhos
internos dos microsserviços podem diferir, desde que o gateway preserve o contrato
público. Por isso, cada arquivo declara `servers: /api/v1` e os caminhos são relativos a
essa base.

## Convenções compartilhadas

| Tema | Regra | Decisão |
| --- | --- | --- |
| Nomenclatura | `camelCase` em parâmetros, requisições e respostas | [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) |
| Identificadores | Strings opacas; o cliente não infere formato ou significado | — |
| Data e hora | ISO 8601 em UTC, preferencialmente com sufixo `Z` | — |
| Enumerações | Minúsculas, não traduzidas no JSON | — |
| Envelope de sucesso | `{ "success": true, "data": {} }` | — |
| Envelope de erro | `{ "success": false, "error": { "code", "message", "details" } }` | [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) e [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) |
| Validação | HTTP 400, sem ecoar o valor recebido, com rejeição de campos desconhecidos no corpo | ADR-011 |
| Autenticação | HTTP 401 | — |
| Autorização | HTTP 403, código `FORBIDDEN` e `details.requiredPermission` | ADR-019 |
| Limite de requisições | HTTP 429 com header `Retry-After`; indisponibilidade do limitador retorna HTTP 503 e impede a operação | [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) |
| Respostas de arquivo | Podem usar outro `Content-Type` e não utilizam o envelope JSON | [ADR-018](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) |

Respostas de erro continuam usando o envelope JSON mesmo quando a resposta de sucesso não
é JSON.

## Catálogo de códigos de erro

O campo `error.code` do envelope usa um código por classe de erro, conforme o
[ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).
Os contratos de cada serviço declaram os códigos que suas operações produzem; este catálogo
reúne em um só lugar os códigos vigentes.

### Regra de crescimento

- **classes transversais** têm um código único, compartilhado por todas as operações;
- **falhas de domínio** mantêm código específico quando o consumidor precisa distinguir o
  motivo para agir;
- um código novo só existe quando o cliente precisa tratá-lo de forma diferente de um já
  existente.

O catálogo cresce por motivo, e não por operação. A rejeição a códigos por operação vale
para o HTTP 403, que usa sempre `FORBIDDEN`; os códigos por operação de autenticação são
mantidos porque descrevem falhas de domínio com tratamentos distintos no cliente.

### Códigos vigentes

| Classe | Códigos | Decisão |
| --- | --- | --- |
| Transversais | `VALIDATION_ERROR` (400), `FORBIDDEN` (403), `PRECONDITION_FAILED` (412), `PRECONDITION_REQUIRED` (428), `SERVICE_UNAVAILABLE` (503) | ADR-019; `VALIDATION_ERROR` conforme o ADR-011; `PRECONDITION_FAILED` e `PRECONDITION_REQUIRED` conforme o ADR-017; `SERVICE_UNAVAILABLE` acrescentado pelo [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) e usado também na indisponibilidade da resolução de permissões, conforme o ADR-007 e a revisão de 2026-10-15 do ADR-019 |
| Autenticação | `AUTH_LOGIN_FAILED`, `AUTH_ACCESS_TOKEN_FAILED` (401), `AUTH_REFRESH_FAILED`, `AUTH_LOGOUT_FAILED` | ADR-019 |
| Primeiro acesso | `AUTH_TEMPORARY_PASSWORD_EXPIRED` (401), `AUTH_PASSWORD_CHANGE_REQUIRED` (403) | [ADR-026](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Aceito) |
| Limite de requisições | `AUTH_RATE_LIMIT_EXCEEDED` (429), `AUTH_RATE_LIMIT_UNAVAILABLE` (503) | ADR-019 e ADR-009 |
| Recuperação de senha | `PASSWORD_CODE_INVALID`, `PASSWORD_CODE_EXPIRED`, `PASSWORD_CODE_ALREADY_USED`, `PASSWORD_CODE_ATTEMPTS_EXCEEDED`, `PASSWORD_RESET_TOKEN_INVALID`, `PASSWORD_RESET_TOKEN_EXPIRED`, `PASSWORD_RESET_TOKEN_ALREADY_USED` | ADR-019 e [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) |
| Estrutura Organizacional | `PROPERTY_NOT_FOUND`, `PROPERTY_ALREADY_EXISTS`, `PROPERTY_ALREADY_INACTIVE`, `PROPERTY_HAS_LINKED_USERS`, `SECTOR_ALREADY_EXISTS` | ADR-019 |
| Usuários | `USER_NOT_FOUND` (404), `USER_EMAIL_ALREADY_IN_USE`, `USER_INVITATION_ALREADY_PENDING`, `USER_EMAIL_BELONGS_TO_INACTIVE_USER`, `USER_CPF_ALREADY_IN_USE`, `USER_INVALID_STATE`, `USER_LINK_CHANGED`, `IDEMPOTENCY_KEY_CONFLICT` (409), `ADDRESS_NOT_FOUND` (404), `USER_CPF_ATTEMPTS_EXCEEDED` (429) | Contrato de Usuários; códigos de convite e autocadastro decididos pelo Tech Lead em 2026-10-07 (TASK-DOC-041); `USER_CPF_ATTEMPTS_EXCEEDED` pelo [ADR-057](../../02-arquitetura/adrs/ADR-057-cpf-ja-em-uso-e-limite-de-tentativas.md) e pela decisão D4 do [plano da SPEC-017](../../../specs/017-autocadastro/plan.md); `IDEMPOTENCY_KEY_CONFLICT` só na operação interna `cancelPendingInvitations` (SPEC-010) |
| Perfis e permissões | `ROLE_NOT_FOUND` (404), `ROLE_ALREADY_EXISTS`, `ROLE_IN_USE`, `ROLE_IS_PROTECTED`, `JOB_TITLE_WITHOUT_ROLES`, `USER_ADMIN_MINIMUM`, `USER_WITHOUT_ROLES` (409) | Contrato de Usuários e [ADR-030](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) |
| Árvore de cargos | `JOB_TITLE_HIERARCHY_CYCLE` (409) | Contrato de Estrutura Organizacional e ADR-030 |
| Chat | `CONVERSATION_NOT_FOUND` (404), `CONVERSATION_ACTION_NOT_ALLOWED`, `CONVERSATION_USER_UNAVAILABLE`, `CONVERSATION_OWNER_SUCCESSOR_REQUIRED` (409) | Contrato de Chat e revisão de 2026-12-01 do ADR-019 (SPEC-022) |
| Chat — mensagens fixadas e salvas | `MESSAGE_NOT_FOUND`, `MESSAGE_CATEGORY_NOT_FOUND` (404), `PINNED_MESSAGES_LIMIT_REACHED`, `MESSAGE_CATEGORY_NAME_TAKEN`, `MESSAGE_CATEGORY_LIMIT_REACHED` (409). `MESSAGE_NOT_FOUND` é da SPEC-031 | Contrato de Chat (SPEC-034) |
| Gerenciamento de Tarefas | `TASK_NOT_FOUND` (404), `TASK_ACTION_NOT_ALLOWED` (409), `TASK_TEAM_NOT_MANAGER` (403) | ADR-019 e [ADR-047](../../02-arquitetura/adrs/ADR-047-quem-atribui-e-quem-ve-tarefas.md); `TASK_ACTION_NOT_ALLOWED` pela revisão de 2026-12-08 do ADR-019 (SPEC-036); `TASK_TEAM_NOT_MANAGER` pela revisão de 2026-12-18 do ADR-019 e pelo [ADR-061](../../02-arquitetura/adrs/ADR-061-avisos-de-tarefa-e-painel-da-equipe.md) (SPEC-038) |
| Notificações | Nenhum código próprio: o aviso inexistente, vencido ou de outra pessoa é ignorado por `markNotificationsAsRead` | Contrato de Notificações (SPEC-040) |

Toda falha de validação usa `VALIDATION_ERROR`, conforme o ADR-011. As falhas específicas
da recuperação de senha retornam HTTP 400 sem revelar se a conta existe, e o esgotamento
das tentativas do código (`PASSWORD_CODE_ATTEMPTS_EXCEEDED`) é distinto do excesso de
requisições à rota (`AUTH_RATE_LIMIT_EXCEEDED`), conforme o ADR-014.
`AUTH_RATE_LIMIT_UNAVAILABLE` permanece restrito à indisponibilidade do limitador de
requisições.

`AUTH_PASSWORD_CHANGE_REQUIRED` é a única exceção à regra de que o HTTP 403 usa sempre
`FORBIDDEN`. Ele não indica permissão ausente: indica que a sessão foi aberta com a senha
temporária do convite e que a troca de senha ainda não foi concluída. O cliente precisa
tratá-lo de forma diferente de `FORBIDDEN`, abrindo a troca de senha, o que atende à regra
de crescimento acima. A exceção foi decidida pelo Tech Lead em 2026-10-07 e está
registrada no ADR-026.

A indisponibilidade da resolução de permissões — falha do Serviço de Usuários, do Redis ou
da própria consulta — usa `SERVICE_UNAVAILABLE` (503), e a operação é impedida em modo
*fail closed*, conforme o [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md),
o [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) e a
revisão de 2026-10-15 do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md),
decidida pelo Tech Lead.

### Códigos descontinuados

| Código | Situação | Decisão |
| --- | --- | --- |
| `AUTH_CONFIRM_ACTIVITY_FAILED` | Descontinuado junto da operação de confirmação de atividade da sessão, que o produzia. **Não deve ser reutilizado** | [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) e ADR-019 |
| `AUTH_PERMISSION_RESOLUTION_UNAVAILABLE` | Substituído por `SERVICE_UNAVAILABLE` na indisponibilidade da resolução de permissões. **Não deve ser reutilizado** | Revisão de 2026-10-15 do ADR-019, conforme o ADR-007 e o ADR-025 |

## Extensões utilizadas

Os arquivos usam extensões `x-sura-*` para preservar a rastreabilidade exigida pelo
repositório sem duplicar conteúdo:

| Extensão | Onde | Finalidade |
| --- | --- | --- |
| `x-sura-status` | Operação e esquema | Situação de implementação, conforme a tabela abaixo |
| `x-sura-permissao` | Operação | Permissão exigida, validada no servidor |
| `x-sura-consumidor` | Operação | Serviço consumidor de uma operação de consumo interno, como `estrutura-organizacional`; operação sem a extensão é chamada pelos clientes |
| `x-sura-requisitos` | Operação | Requisitos funcionais relacionados, por identificador |
| `x-sura-regras` | Operação | Regras de negócio relacionadas, por identificador |
| `x-sura-adrs` | Documento | Decisões arquiteturais que sustentam o contrato |
| `x-sura-consumidor` | Operação | Lista dos módulos que consomem uma operação de consumo interno, conforme a seção [Responsabilidades entre serviços](#responsabilidades-entre-serviços) |
| `x-sura-pendencia` / `x-sura-pendencias` | Operação e documento | Itens que ainda dependem de decisão e não devem ser inferidos |

### Vocabulário de `x-sura-status`

| Status | Significado |
| --- | --- |
| `IMPLEMENTADO` | Disponível no backend atual e compatível com este contrato |
| `AJUSTE_APROVADO` | Existe no backend, mas precisa ser alterado para atender a este contrato |
| `APROVADO_NAO_IMPLEMENTADO` | Contrato definido, porém sem implementação disponível |

Lacunas que impedem a implementação são registradas como `PENDENTE`, nas extensões
`x-sura-pendencia` ou na descrição do campo correspondente.

### Contrato antes do código

O contrato entra na `dev` antes do código, para as outras specs já planejarem sobre ele.
A marca diz aos testes de contrato o que ainda falta implementar:

| O que é novo | O que marcar |
| --- | --- |
| Rota | A operação, com `APROVADO_NAO_IMPLEMENTADO` |
| Parâmetro opcional, código de resposta ou consumidor interno de uma rota que já existe | A operação, com `AJUSTE_APROVADO` |
| Campo ou valor de `enum` de um esquema que já existe | O esquema, com `AJUSTE_APROVADO`. O campo novo de resposta entra fora de `required` |

O PR que implementa troca a marca da operação para `IMPLEMENTADO`, tira a do esquema e passa
o campo para `required`, quando ele for sempre enviado. Quando a marca falta num trecho que um
teste de contrato compara com o código, o teste falha e diz o que marcar.

## Responsabilidades entre serviços

| Responsabilidade | Serviço |
| --- | --- |
| Login, sessão, tokens, recuperação de senha e resolução de permissões, com cache | Autenticação e Acessos |
| Propriedades, setores, vínculos propriedade–setor, catálogo e árvore de cargos | Estrutura Organizacional |
| Usuários, movimentação e inativação de colaboradores | Usuários |
| Perfis, catálogo de permissões, perfis dos cargos e perfis dos usuários | Usuários ([ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e ADR-030) |
| Upload, verificação, armazenamento e entrega de arquivos e fotos | Arquivos |
| Conversas, participantes, canais automáticos e histórico das conversas | Chat ([ADR-042](../../02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md)) |
| Solicitações de conversa e perfil restrito | Chat ([ADR-045](../../02-arquitetura/adrs/ADR-045-perfil-restrito-e-solicitacoes-no-chat.md)) |

Operações de consumo interno, chamadas apenas por outros serviços do SURA, ficam no
contrato OpenAPI do serviço que as fornece, e não em contrato separado, conforme decisão de
O Tech Lead em 2026-10-06. Cada uma recebe a tag `Interno` e a extensão
`x-sura-consumidor`, com o serviço consumidor. Assim, cada serviço publica um único
contrato para as suas interfaces REST, como determina a seção 5.3 do
[HLD geral](../../02-arquitetura/hld/hld-geral-sura.md), e o mock de dependência do
[ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) é
gerado desse mesmo contrato. Os mecanismos de consistência entre serviços continuam
detalhados nos HLDs e ADRs correspondentes.

A autenticação entre serviços e a exposição das rotas internas por ambiente estão no
[ADR-031 — Autenticação entre serviços e exposição das rotas internas](../../02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md),
com token de serviço emitido pela Auth API em `Authorization`, token do
usuário opcional em `X-Forwarded-Authorization` e `x-sura-consumidor` como a lista dos
serviços autorizados em cada operação. As operações com a tag `Interno` declaram o token
de serviço no esquema `serviceToken`; as que ainda não o declaram dizem o motivo na
própria operação.

## Códigos de permissão

Os códigos de permissão seguem o padrão `<serviço>.<recurso>.<ação>`, como
`structures.properties.read` no contrato de Estrutura Organizacional, conforme decisão de
O Tech Lead em 2026-10-06 para o contrato de Usuários. Cada parte começa por letra
minúscula e usa camelCase. Cada serviço declara as próprias permissões, com os escopos que
cada uma aceita, e as registra no Serviço de Usuários na implantação
(`registerPermissionCatalog`), conforme o
[ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e o ADR-030. Um
serviço só registra códigos do próprio prefixo, e um código descontinuado não é
reutilizado.

| Contrato | Códigos |
| --- | --- |
| Usuários | `users.users.read`, `users.users.transfer`, `users.users.inactivate`, `users.links.read`, `users.invitations.create` e `users.personalData.read`. `users.users.create` foi removido com o `createUser`, em 2026-10-07 (TASK-DOC-041). Perfis e permissões: `users.roles.read`, `users.roles.create`, `users.roles.update`, `users.roles.delete`, `users.jobTitleRoles.update`, `users.userRoles.update` e `users.adminRole.assign`, esta reservada ao `admin` (ADR-030) |
| Autenticação e Acessos | `auth.audit.read` — consultar e exportar a auditoria exigida pelo [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md), sem escopo. Código decidido pelo Tech Lead em 2026-10-08 (ADR-030) |
| Chat | `chat.generalChannel.publish`, `chat.channels.create` e `chat.channels.manage`, sem escopo (SPEC-022 e [ADR-042](../../02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md)); `chat.restrictedProfile.apply` e `chat.restrictedProfiles.contact`, sem escopo (SPEC-023 e [ADR-045](../../02-arquitetura/adrs/ADR-045-perfil-restrito-e-solicitacoes-no-chat.md)). `chat.channels.manage` também fixa e desafixa mensagens em qualquer canal (DEC-008 q2, SPEC-034, [ADR-063](../../02-arquitetura/adrs/ADR-063-moderacao-e-fixacao-de-mensagens-no-chat.md)). `chat.messages.moderate` — remover mensagens de outras pessoas em grupos e canais, sem escopo ([SPEC-031](../../../specs/031-edicao-e-exclusao-de-mensagens/plan.md), DEC-004 q4, [ADR-063](../../02-arquitetura/adrs/ADR-063-moderacao-e-fixacao-de-mensagens-no-chat.md)) |
| Arquivos | `files.files.read`, `files.files.create`, `files.chatAttachments.create` e `files.folders.readAll`, sem escopo. A terceira é do anexo do Chat (SPEC-001), e a última, da Diretoria, fica fora do acesso implícito do `admin` (SPEC-002); as duas pelo [ADR-054](../../02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md) |
| Gerenciamento de Tarefas | `tasks.tasks.create`, `tasks.tasks.read` e `tasks.tasks.update`, sem escopo e concedidas a todos os perfis (SPEC-035, SPEC-036 e [ADR-047](../../02-arquitetura/adrs/ADR-047-quem-atribui-e-quem-ve-tarefas.md)) |
| Notificações | Nenhuma: cada colaborador autenticado vê, marca e registra só o que é dele (SPEC-040) |

As operações e os escopos aceitos de cada permissão estão na
[Matriz de Permissões — Usuários](../../03-modulos/usuarios/matriz-de-permissoes.md), na
[Matriz de Permissões — Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md)
e na [Matriz de Permissões — Arquivos](../../03-modulos/arquivos/matriz-de-permissoes.md).

## Cargo e papel de autorização

O termo `role` designa exclusivamente **perfil de autorização** em todo o SURA. Os códigos
de perfil formam uma lista aberta, em minúsculas, cadastrada no Serviço de Usuários, e
`admin` é o único código garantido, conforme o
[ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) e a
entidade `Role` do [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md).

Cargo e perfil continuam sendo conceitos distintos, com donos diferentes, mas o cargo
determina perfis: o usuário recebe os perfis vinculados ao cargo do seu vínculo oficial,
além dos atribuídos diretamente, conforme o ADR-030.

O **cargo organizacional** usa o termo `jobTitle`, conforme o
[ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md). O contrato de
API de origem usava `role` para os dois conceitos; a tabela abaixo registra a
correspondência para quem consumia aquele documento ou os mocks do frontend.

| Elemento | Contrato de origem | Contrato vigente |
| --- | --- | --- |
| Rota do catálogo de cargos | `GET /roles` | `GET /job-titles` |
| Cargos do setor no cadastro | `roleIds` | `jobTitleIds` |
| Cargos resolvidos do setor | `roles` | `jobTitles` |
| Contagem de cargos na propriedade | `rolesCount` | `jobTitlesCount` |

## Escopo das permissões

Uma permissão pode ser irrestrita ou condicional a um escopo, conforme as matrizes de
permissões de cada módulo e o
[ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md). Por isso
`GET /auth/me/permissions` retorna objetos com `code` e `scope` opcional. Como cada serviço
avalia o escopo da operação que executa está na
[seção “Avaliação do escopo nas operações” do ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md#avaliação-do-escopo-nas-operações).

O vocabulário de `scope` é a enumeração fechada do ADR-007: `self`, `team`, `sector`,
`property` e `managementChain`. Acrescentar um valor exige alteração de contrato e novo
ADR. O catálogo de cada serviço informa quais desses escopos cada permissão aceita, e o
vínculo entre perfil e permissão só aceita um deles ou nenhum (ADR-030).

Nas permissões de convite (`users.invitations.create`) e de transferência
(`users.users.transfer`), o escopo `property` ou `sector` também limita o cargo: só
alcança cargos inferiores ao de quem executa, na árvore de cargos de Estrutura
Organizacional. Sem escopo, alcança qualquer cargo (ADR-030).

## Concorrência

As operações abaixo exigem controle otimista por `ETag` e `If-Match`, conforme o
[ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md):

| Escrita com `If-Match` | Leitura que devolve o `ETag` |
| --- | --- |
| `PUT /property-types/{type}/sectors` | `GET /property-types/{type}/sectors` |
| `PUT /properties/{id}` e `POST /properties/{id}/inactivate` | `GET /properties/{id}` |
| `PUT /sectors/{id}` e `POST /sectors/{id}/inactivate` | `GET /sectors/{id}` |
| `PUT /sectors/{id}/job-titles` | `GET /sectors/{id}/job-titles` |

A divergência retorna HTTP 412 (`PRECONDITION_FAILED`) e a ausência do header retorna
HTTP 428 (`PRECONDITION_REQUIRED`).

## Pendências dos contratos

> **PENDENTE:** definir a pessoa ou equipe responsável por cada contrato e o processo de
> revisão pelas equipes consumidoras e provedoras.

> **PENDENTE:** definir os hosts de desenvolvimento, homologação e produção.

> **PENDENTE:** definir a ferramenta e o processo de validação automática dos contratos.

> **PENDENTE:** definir o efeito de `POST /auth/password/change` sobre as demais sessões e
> refresh tokens do usuário (`RN-AUTH-10`). A operação não constava do contrato de origem e
> foi acrescentada para atender `RF-AUTH-24`.

> **PENDENTE:** definir a política completa de composição de senha, conforme o
> [ADR-006](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md).

> **PENDENTE:** definir a estratégia de compatibilidade e o prazo de migração das rotas
> atuais do `auth-api`, hoje em `PascalCase` e sem `/api/v1`.

## Pastas relacionadas

- `docs/04-contratos/websocket/` — [Contrato WebSocket do Chat](../websocket/chat.asyncapi.yaml),
  em AsyncAPI 3.0, com os eventos que o servidor envia ao aparelho (SPEC-024, SPEC-034 e
  ADR-043);
- `docs/04-contratos/eventos/` — contratos de eventos, a serem criados somente quando sua
  adoção estiver confirmada.

---

**Área:** [Contratos](../../00-governanca/areas/area-contratos.md)
