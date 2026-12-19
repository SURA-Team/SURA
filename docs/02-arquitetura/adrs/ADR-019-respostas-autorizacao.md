---
tipo: adr
status: aprovado
identificador: ADR-019
decisao: aceito
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-12-19
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# ADR-019 — Respostas e erros de autorização

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-10-15 |
| Decisores | Tech Lead, Dev Backend |
| Revisão | Em 2026-12-18, pela SPEC-038 — Painel da equipe e pelo [ADR-061](ADR-061-avisos-de-tarefa-e-painel-da-equipe.md) (item 4), decisão do Tech Lead, a classe Gerenciamento de Tarefas recebe `TASK_TEAM_NOT_MANAGER` (403), e a recusa do painel passa a ser a terceira exceção do "Detalhe do 403", conforme a seção dos códigos de Tarefas. Em 2026-12-09, pela SPEC-002 — Acesso por pastas em Arquivos, decisão do Tech Lead no [`plan.md`](../../../specs/002-acesso-por-pastas/plan.md) dela, a classe Arquivos recebe `FOLDER_NOT_FOUND` e `EMERGENCY_ACCESS_NOT_FOUND` (404), `FOLDER_ACCESS_DENIED` (403, com `details.reason` no lugar de `details.requiredPermission`, porque o acesso à pasta não é permissão do catálogo, [ADR-054](ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md), item 1) e `FOLDER_NAME_ALREADY_EXISTS`, `FOLDER_NOT_EMPTY`, `ACCESS_GRANT_ALREADY_EXISTS` e `EMERGENCY_ACCESS_ALREADY_OPEN` (409), conforme a seção dos códigos de Arquivos. Em 2026-12-09, pela SPEC-001 — Envio e pré-visualização de arquivo, decisão do Tech Lead no [`plan.md`](../../../specs/001-envio-e-previa-de-arquivo/plan.md) dela, a classe Arquivos recebe `FILE_UPLOAD_CLOSED` e `FILE_CONTENT_NOT_RECEIVED` (409), das operações `renewFileUploadUrl` e `completeFileUpload`, conforme a seção dos códigos de Arquivos. Em 2026-12-01, pela SPEC-022 e pelo [ADR-042](ADR-042-canais-automaticos-e-participacao-no-chat.md), decisão do Tech Lead, entra a classe Chat, com `CONVERSATION_NOT_FOUND` (404), `CONVERSATION_ACTION_NOT_ALLOWED`, `CONVERSATION_USER_UNAVAILABLE` e `CONVERSATION_OWNER_SUCCESSOR_REQUIRED` (409), e a conversa de que o colaborador não participa recebe 404, e não 403, conforme a seção dos códigos do Chat. Em 2026-11-27, pela SPEC-004 e pela decisão registrada nos Esclarecimentos do [`spec.md`](../../../specs/004-token-de-servico/spec.md) dela, a classe Autenticação recebe `AUTH_SERVICE_TOKEN_FAILED` (401), a recusa da emissão do token de serviço do [ADR-031](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md), e o 403 da operação interna que recusa o serviço chamador vem com `details` vazio, sem `requiredPermission` (seção "Detalhe do 403"). Em 2026-10-15, por decisão do Tech Lead, a indisponibilidade da resolução de permissões passa a usar o código transversal `SERVICE_UNAVAILABLE` (503), conforme o [ADR-007](ADR-007-modelo-de-autorizacao.md) e o [ADR-025](ADR-025-dados-de-usuario-na-autenticacao.md); `SERVICE_UNAVAILABLE` entra na classe Transversais, a classe Autorização deixa o catálogo e `AUTH_PERMISSION_RESOLUTION_UNAVAILABLE` fica descontinuado. A revisão de 2026-10-06 acrescentou ao catálogo de Estrutura Organizacional `SECTOR_NOT_FOUND` (404), `SECTOR_ALREADY_INACTIVE` (409), `JOB_TITLE_NOT_FOUND` (404), `JOB_TITLE_ALREADY_EXISTS` (409), `JOB_TITLE_ALREADY_ACTIVE` (409), `JOB_TITLE_ALREADY_INACTIVE` (409), `JOB_TITLE_HAS_LINKED_USERS` (409) e `JOB_TITLE_IN_USE` (409), decorrentes das operações de setor e de cargo declaradas no contrato de Estrutura Organizacional pela [TASK-DOC-038](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md) e das decisões do Tech Lead de 2026-10-06; acrescenta a classe Usuários, com `USER_NOT_FOUND` (404), `USER_ALREADY_INACTIVE` (409) e `USER_IS_LAST_PROPERTY_MANAGER` (409), decorrente do contrato do Serviço de Usuários elaborado pela [TASK-DOC-030](../../09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md); em 2026-10-06, acrescenta a classe Arquivos, com `FILE_NOT_FOUND` (404) e `FILE_IN_QUARANTINE` (409), decorrente do [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml) elaborado pela TASK-DOC-033 e pela TASK-DOC-040; a revisão de 2026-10-05 acrescentou `SECTOR_HAS_LINKED_USERS` ao catálogo de Estrutura Organizacional, decorrente da revisão de 2026-10-05 do [ADR-017](ADR-017-presenca-e-vinculo-setores.md); o restante da versão aceita em 2026-09-28 permanece |
| Revisão | Em 2026-12-10, pela SPEC-031, pela SPEC-032 e pela SPEC-034, decisão do Tech Lead, a classe Chat recebe `MESSAGE_WINDOW_EXPIRED` (409), `PINNED_MESSAGES_LIMIT_REACHED` (409), `MESSAGE_CATEGORY_NAME_TAKEN` (409), `MESSAGE_CATEGORY_LIMIT_REACHED` (409), `MESSAGE_CATEGORY_NOT_FOUND` (404) e `LINK_PREVIEW_NOT_FOUND` (404), e as recusas de moderação e de fixação seguem o [ADR-063](ADR-063-moderacao-e-fixacao-de-mensagens-no-chat.md) (seção dos códigos do Chat). Em 2026-12-14, decisão da Tech Lead (D-031-1, D-034-3 e D-034-4), a mensagem excluída responde `MESSAGE_NOT_FOUND` também a editar, fixar, favoritar e categorizar, com a exceção da repetição de `deleteMessage`, que devolve o aviso; favoritar e categorizar seguem a regra de participação vigente. Em 2026-12-10, pela SPEC-026 e pelo item 6 do [ADR-042](ADR-042-canais-automaticos-e-participacao-no-chat.md) (DEC-017 q2), decisão do Tech Lead, `CONVERSATION_NOT_FOUND` deixa de responder a quem já participou da conversa nas leituras que seguem esse item (`getConversation`, `listConversationMessages` e `listConversationHistory`): quem saiu ou foi retirado lê só os períodos em que participou, e as demais operações continuam exigindo participação vigente (seção dos códigos do Chat); pela SPEC-025, entra `MESSAGE_NOT_FOUND` (404) na classe Chat. Em 2026-12-09, pela SPEC-001 — Envio e pré-visualização de arquivo, decisão do Tech Lead no [`plan.md`](../../../specs/001-envio-e-previa-de-arquivo/plan.md) dela, a classe Arquivos recebe `FILE_UPLOAD_CLOSED` e `FILE_CONTENT_NOT_RECEIVED` (409), das operações `renewFileUploadUrl` e `completeFileUpload`, conforme a seção dos códigos de Arquivos. Em 2026-12-08, pela SPEC-036, decisão do Tech Lead, a classe Gerenciamento de Tarefas recebe `TASK_ACTION_NOT_ALLOWED` (409), conforme a seção dos códigos de Tarefas. Em 2026-12-01, pela SPEC-022 e pelo [ADR-042](ADR-042-canais-automaticos-e-participacao-no-chat.md), decisão do Tech Lead, entra a classe Chat, com `CONVERSATION_NOT_FOUND` (404), `CONVERSATION_ACTION_NOT_ALLOWED`, `CONVERSATION_USER_UNAVAILABLE` e `CONVERSATION_OWNER_SUCCESSOR_REQUIRED` (409), e a conversa de que o colaborador não participa recebe 404, e não 403, conforme a seção dos códigos do Chat. Em 2026-11-27, pela SPEC-004 e pela decisão registrada nos Esclarecimentos do [`spec.md`](../../../specs/004-token-de-servico/spec.md) dela, a classe Autenticação recebe `AUTH_SERVICE_TOKEN_FAILED` (401), a recusa da emissão do token de serviço do [ADR-031](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md), e o 403 da operação interna que recusa o serviço chamador vem com `details` vazio, sem `requiredPermission` (seção "Detalhe do 403"). Em 2026-10-15, por decisão do Tech Lead, a indisponibilidade da resolução de permissões passa a usar o código transversal `SERVICE_UNAVAILABLE` (503), conforme o [ADR-007](ADR-007-modelo-de-autorizacao.md) e o [ADR-025](ADR-025-dados-de-usuario-na-autenticacao.md); `SERVICE_UNAVAILABLE` entra na classe Transversais, a classe Autorização deixa o catálogo e `AUTH_PERMISSION_RESOLUTION_UNAVAILABLE` fica descontinuado. A revisão de 2026-10-06 acrescentou ao catálogo de Estrutura Organizacional `SECTOR_NOT_FOUND` (404), `SECTOR_ALREADY_INACTIVE` (409), `JOB_TITLE_NOT_FOUND` (404), `JOB_TITLE_ALREADY_EXISTS` (409), `JOB_TITLE_ALREADY_ACTIVE` (409), `JOB_TITLE_ALREADY_INACTIVE` (409), `JOB_TITLE_HAS_LINKED_USERS` (409) e `JOB_TITLE_IN_USE` (409), decorrentes das operações de setor e de cargo declaradas no contrato de Estrutura Organizacional pela [TASK-DOC-038](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md) e das decisões do Tech Lead de 2026-10-06; acrescenta a classe Usuários, com `USER_NOT_FOUND` (404), `USER_ALREADY_INACTIVE` (409) e `USER_IS_LAST_PROPERTY_MANAGER` (409), decorrente do contrato do Serviço de Usuários elaborado pela [TASK-DOC-030](../../09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md); em 2026-10-06, acrescenta a classe Arquivos, com `FILE_NOT_FOUND` (404) e `FILE_IN_QUARANTINE` (409), decorrente do [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml) elaborado pela TASK-DOC-033 e pela TASK-DOC-040; a revisão de 2026-10-05 acrescentou `SECTOR_HAS_LINKED_USERS` ao catálogo de Estrutura Organizacional, decorrente da revisão de 2026-10-05 do [ADR-017](ADR-017-presenca-e-vinculo-setores.md); o restante da versão aceita em 2026-09-28 permanece |

## Contexto

O contrato proposto pelo frontend trazia códigos de proibição específicos por operação e uma lista direta de permissões, o que ampliava o vocabulário de erros e divergia do envelope comum.

O [ADR-007](ADR-007-modelo-de-autorizacao.md) fechou o modelo de autorização: permissões podem ser condicionais a escopo, com vocabulário fechado de cinco valores, e são resolvidas pela Auth API a cada requisição.

## Decisão

### Consulta de permissões

`GET /auth/me/permissions` retorna o envelope padrão com `data.permissions`, na raiz definida pelo [ADR-013](ADR-013-identidade-e-papeis-na-autenticacao.md).

Cada item é um objeto com `code` e `scope` opcional, e não um código simples: a [matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) distingue permissão irrestrita de permissão condicional. `scope`, quando presente, pertence à enumeração fechada de `self`, `team`, `sector`, `property` e `managementChain`, definida no ADR-007.

### Distinção entre 401, 403 e 503

| Situação | Status | Código |
|---|---|---|
| Sem credencial, credencial inválida ou expirada, sessão encerrada | 401 | `AUTH_ACCESS_TOKEN_FAILED` |
| Credencial válida, permissão ausente | 403 | `FORBIDDEN` |
| Permissão não pôde ser resolvida por indisponibilidade de dependência, cache ou consulta | 503 | `SERVICE_UNAVAILABLE` |

É a leitura padrão do HTTP, e a distinção entre 401 e 403 dá à auditoria dois eventos naturalmente distintos, como `RN-AUTH-29` exige. É também o que permite ao aplicativo saber quando acionar a renovação do [ADR-005](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md): 401 pede renovação, 403 não.

### Detalhe do 403

O HTTP 403 informa a permissão exigida em `details.requiredPermission`, **sempre**.

A exceção é o 403 da operação interna que recusa o **serviço** chamador por não estar em `x-sura-consumidor` ([ADR-031](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md)): não há permissão de usuário a informar, e a resposta vem com `details` vazio (`{}`, o padrão do envelope de erro do `sura-common`), sem `requiredPermission`. Quem chama consulta o `x-sura-consumidor` da operação no contrato. O 403 de permissão de usuário na mesma operação, quando houver, continua com `details.requiredPermission`. Exceção registrada na revisão de 2026-11-27 (SPEC-004), que formaliza o que o `users-api` e o `files-api` já respondem.

A segunda exceção é `FOLDER_ACCESS_DENIED`, de Arquivos: falta o acesso à pasta, que não é permissão do catálogo ([ADR-054](ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md), item 1), e a resposta traz `details.reason` no lugar de `requiredPermission`. A falta da permissão `files.*` da ação continua com `FORBIDDEN` e `details.requiredPermission`. Exceção registrada na revisão de 2026-12-09 (SPEC-002).

A terceira exceção é o 403 `TASK_TEAM_NOT_MANAGER`, de quem tem `tasks.tasks.read` e pede o Painel da equipe sem ser gestor organizacional de ninguém: não há permissão a informar, e a resposta vem com `details` vazio. Registrada na revisão de 2026-12-18 (SPEC-038 e [ADR-061](ADR-061-avisos-de-tarefa-e-painel-da-equipe.md), item 4).

O vocabulário de permissões passa a ser público e documentado. O público do SURA é interno e já autenticado, e o ganho de diagnóstico — para o suporte e para a mensagem que o aplicativo mostra ao usuário — supera o risco de revelar nomes de permissão a quem já está dentro do sistema.

A autorização é sempre validada no servidor. A lista devolvida por `GET /auth/me/permissions` serve para o aplicativo antecipar restrições na interface, nunca como decisão de acesso.

### Catálogo de códigos de erro

O envelope usa um código por classe de erro. A regra de crescimento:

- **classes transversais** têm um código único, compartilhado por todas as operações;
- **falhas de domínio** mantêm código específico, quando o consumidor precisa distinguir o motivo para agir;
- um código novo só existe quando o cliente precisa tratá-lo de forma diferente de um já existente.

Catálogo vigente, consolidado a partir dos contratos:

| Classe | Códigos |
|---|---|
| Transversais | `VALIDATION_ERROR` (400), `FORBIDDEN` (403), `PRECONDITION_FAILED` (412), `PRECONDITION_REQUIRED` (428), `SERVICE_UNAVAILABLE` (503) |
| Autenticação | `AUTH_LOGIN_FAILED`, `AUTH_ACCESS_TOKEN_FAILED`, `AUTH_REFRESH_FAILED`, `AUTH_LOGOUT_FAILED`, `AUTH_SERVICE_TOKEN_FAILED` (401) |
| Limite de requisições | `AUTH_RATE_LIMIT_EXCEEDED` (429), `AUTH_RATE_LIMIT_UNAVAILABLE` (503) |
| Recuperação de senha | `PASSWORD_CODE_INVALID`, `PASSWORD_CODE_EXPIRED`, `PASSWORD_CODE_ALREADY_USED`, `PASSWORD_CODE_ATTEMPTS_EXCEEDED`, `PASSWORD_RESET_TOKEN_INVALID`, `PASSWORD_RESET_TOKEN_EXPIRED`, `PASSWORD_RESET_TOKEN_ALREADY_USED` |
| Estrutura Organizacional | `PROPERTY_NOT_FOUND`, `PROPERTY_ALREADY_EXISTS`, `PROPERTY_ALREADY_INACTIVE`, `PROPERTY_HAS_LINKED_USERS`, `SECTOR_ALREADY_EXISTS`, `SECTOR_HAS_LINKED_USERS` (409), `SECTOR_NOT_FOUND` (404), `SECTOR_ALREADY_INACTIVE` (409), `JOB_TITLE_NOT_FOUND` (404), `JOB_TITLE_ALREADY_EXISTS` (409), `JOB_TITLE_ALREADY_ACTIVE` (409), `JOB_TITLE_ALREADY_INACTIVE` (409), `JOB_TITLE_HAS_LINKED_USERS` (409), `JOB_TITLE_IN_USE` (409) |
| Usuários | `USER_NOT_FOUND` (404), `USER_ALREADY_INACTIVE` (409), `USER_IS_LAST_PROPERTY_MANAGER` (409) |
| Arquivos | `FILE_NOT_FOUND` (404), `FILE_IN_QUARANTINE` (409), `FILE_UPLOAD_CLOSED` (409), `FILE_CONTENT_NOT_RECEIVED` (409), `FOLDER_NOT_FOUND` (404), `FOLDER_ACCESS_DENIED` (403), `FOLDER_NAME_ALREADY_EXISTS` (409), `FOLDER_NOT_EMPTY` (409), `ACCESS_GRANT_ALREADY_EXISTS` (409), `EMERGENCY_ACCESS_ALREADY_OPEN` (409), `EMERGENCY_ACCESS_NOT_FOUND` (404) |
| Chat | `CONVERSATION_NOT_FOUND` (404), `MESSAGE_NOT_FOUND` (404), `MESSAGE_CATEGORY_NOT_FOUND` (404), `LINK_PREVIEW_NOT_FOUND` (404), `CONVERSATION_ACTION_NOT_ALLOWED` (409), `CONVERSATION_USER_UNAVAILABLE` (409), `CONVERSATION_OWNER_SUCCESSOR_REQUIRED` (409), `MESSAGE_WINDOW_EXPIRED` (409), `PINNED_MESSAGES_LIMIT_REACHED` (409), `MESSAGE_CATEGORY_NAME_TAKEN` (409), `MESSAGE_CATEGORY_LIMIT_REACHED` (409) |
| Gerenciamento de Tarefas | `TASK_NOT_FOUND` (404), `TASK_ACTION_NOT_ALLOWED` (409), `TASK_TEAM_NOT_MANAGER` (403) |

Na classe Estrutura Organizacional, os códigos de cargo e de setor acrescentados em 2026-10-06 seguem os padrões já existentes para a propriedade — `*_NOT_FOUND`, `*_ALREADY_EXISTS`, `*_ALREADY_INACTIVE` e `*_HAS_LINKED_USERS` —, e `JOB_TITLE_IN_USE` distingue a exclusão recusada de um cargo que consta da lista de algum setor ou tem ocupantes, caso em que o cliente orienta a inativação em vez da exclusão.

> **PENDENTE:** decidir entre o desenho provisório dos códigos `*_ALREADY_*` de setor e de cargo — `SECTOR_ALREADY_INACTIVE`, `JOB_TITLE_ALREADY_ACTIVE` e `JOB_TITLE_ALREADY_INACTIVE`, com HTTP 409, seguindo `PROPERTY_ALREADY_INACTIVE` — e a alternativa de tornar a ativação e a inativação idempotentes, com HTTP 200 e sem esses códigos.

> **PENDENTE:** decidir entre o desenho provisório de `JOB_TITLE_HAS_LINKED_USERS`, usado na inativação de cargo com ocupantes ativos ou convites pendentes e na retirada do cargo da lista de um setor, e a alternativa de reutilizar `JOB_TITLE_IN_USE` nesses casos.

> **PENDENTE:** decidir entre o desenho provisório de `SECTOR_ALREADY_INACTIVE` também para recusar o vínculo de cargos a setor inativo e a alternativa de um código próprio, como `SECTOR_INACTIVE`.

`TASK_NOT_FOUND` responde da mesma forma à tarefa inexistente, à que quem pede não vê e ao lembrete excluído, para não revelar que a tarefa de outra pessoa existe, conforme o [ADR-047 — Quem atribui e quem vê tarefas](ADR-047-quem-atribui-e-quem-ve-tarefas.md). Acrescentado em 2026-12-04, pela SPEC-035.

`TASK_ACTION_NOT_ALLOWED` informa que a tarefa não admite a ação para quem a pediu, ou no estado em que está, como o responsável editar o prazo ou alguém excluir uma tarefa atribuída. Segue o `CONVERSATION_ACTION_NOT_ALLOWED` do Chat: quem chega à regra já tem `tasks.tasks.update` e vê a tarefa, por isso não cabe o 403 com `requiredPermission` nem o 404. O aplicativo já esconde essas ações; o código cobre a chamada direta à API. Acrescentado em 2026-12-08, pela SPEC-036.

`TASK_TEAM_NOT_MANAGER` informa que quem pediu o Painel da equipe, ou as tarefas de uma pessoa da equipe, não é gestor organizacional de ninguém. É um 403 sem `requiredPermission`, porque a pessoa já tem `tasks.tasks.read`; não cabe o 404, porque o painel não é um recurso de outra pessoa a esconder, e o aplicativo precisa distinguir "sem equipe" de "não encontrado" para mostrar o TAR 38.06. O aplicativo já esconde a entrada do painel; o código cobre o acesso direto. Acrescentado em 2026-12-18, pela SPEC-038 e pelo ADR-061.

Os códigos de Usuários seguem a regra de crescimento acima. Validações de entrada do Serviço de Usuários, inclusive vínculo oficial incompleto, inexistente ou incompatível, usam `VALIDATION_ERROR`, como a referência inválida a arquivo ou a setor em Estrutura Organizacional. Os três códigos próprios existem porque o cliente precisa agir de forma diferente em cada caso:

- `USER_NOT_FOUND` distingue o usuário inexistente de uma falha de validação ou de permissão, como `PROPERTY_NOT_FOUND` em Estrutura Organizacional;
- `USER_ALREADY_INACTIVE` informa que a transferência ou a inativação não se aplica a usuário inativo, como `PROPERTY_ALREADY_INACTIVE`;
- `USER_IS_LAST_PROPERTY_MANAGER` informa que a inativação foi bloqueada até que outro responsável seja definido para a propriedade, conforme a [FEAT-USER-006 — Inativação de usuário com motivo e lista restritiva](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md) e `RN-USER-85`, das [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (em revisão). O cliente orienta a definição de outro responsável antes de repetir a inativação.

Os códigos de Arquivos seguem a regra de crescimento acima:

- `FILE_NOT_FOUND` identifica arquivo inexistente e, nas operações que entregam conteúdo, arquivo removido. Para o consumidor, os dois casos têm o mesmo tratamento — não há conteúdo a servir, de forma definitiva —, e a situação `removed` continua visível na consulta do arquivo;
- `FILE_IN_QUARANTINE` identifica o arquivo ainda em verificação, para o qual nenhum acesso de leitura é emitido, conforme o [ADR-023](ADR-023-verificacao-de-conteudo-e-antimalware.md). A situação é temporária, e o consumidor precisa distingui-la da inexistência para informar que o arquivo está em verificação;
- tipo não aceito e tamanho acima do máximo do [ADR-015](ADR-015-fotos-pelo-servico-de-arquivos.md) são falhas de validação e usam `VALIDATION_ERROR`. As dimensões e o conteúdo real são verificados na quarentena, depois do envio, e não produzem código de erro síncrono: o arquivo reprovado passa à situação removida;
- `FILE_UPLOAD_CLOSED` informa que o envio de um registro já terminou (a verificação começou, ou o arquivo foi liberado ou removido) e que uma nova URL de escrita não é emitida para ele. O cliente cria outro registro, em vez de repetir o pedido (SPEC-001);
- `FILE_CONTENT_NOT_RECEIVED` informa, na confirmação do fim do envio, que o conteúdo ainda não chegou ao armazenamento. O cliente envia o binário de novo antes de confirmar, o que não faria diante de uma falha de validação (SPEC-001).
- `FOLDER_ACCESS_DENIED` é a segunda exceção da seção "Detalhe do 403": a pessoa tem a permissão `files.*` da ação, mas não o acesso à pasta, que é uma segunda camada fora do catálogo de permissões ([ADR-054](ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md), item 1). Não há `requiredPermission` a informar; `details.reason` diz o que falta (`folderAccess`, `unitManager`, `adminOnly` ou `ownerUnit`), porque o aplicativo mostra uma tela diferente em cada caso, inclusive a oferta do acesso de emergência ao `admin`. Diferente do Chat, a resposta é 403, e não 404: a SPEC-002 pede a tela de "sem acesso à pasta" (SPEC-002);
- `FOLDER_NOT_FOUND` e `EMERGENCY_ACCESS_NOT_FOUND` distinguem a pasta e o acesso de emergência inexistentes, como `FILE_NOT_FOUND`;
- `FOLDER_NAME_ALREADY_EXISTS` e `FOLDER_NOT_EMPTY` são recusas de domínio com tela própria: o nome repetido no mesmo nível e a exclusão de pasta com conteúdo, em que o cliente avisa o que falta tirar (SPEC-002);
- `ACCESS_GRANT_ALREADY_EXISTS` informa que a concessão já existe, e o cliente recarrega a lista em vez de repetir o pedido; `EMERGENCY_ACCESS_ALREADY_OPEN` informa que o acesso de emergência vigente não é prorrogado, e o cliente mostra o tempo restante dele (SPEC-002).

Os códigos do Chat, do [Contrato OpenAPI de Chat](../../04-contratos/openapi/chat.openapi.yaml), seguem a regra de crescimento acima:

- `CONVERSATION_NOT_FOUND` responde à conversa inexistente **e** à conversa de que o colaborador não participa hoje. Nas leituras que seguem o item 6 do [ADR-042](ADR-042-canais-automaticos-e-participacao-no-chat.md) — `getConversation`, `listConversationMessages` e `listConversationHistory` —, o código responde à conversa inexistente e à conversa de que o colaborador **nunca** participou; quem saiu ou foi retirado recebe 200, só com o que aconteceu nos períodos em que participou, recortado pelo servidor. As demais operações, como enviar e marcar como lida, continuam exigindo participação vigente e respondem `CONVERSATION_NOT_FOUND` a quem saiu. É exceção à regra de que a falta de acesso usa HTTP 403: participar de uma conversa não é uma permissão do [ADR-007](ADR-007-modelo-de-autorizacao.md), e não há `requiredPermission` a informar. A mesma resposta para os dois casos também evita revelar que um grupo privado existe. A recusa por permissão do Chat, como `chat.channels.create`, continua com 403 `FORBIDDEN`;
- `MESSAGE_NOT_FOUND` responde à mensagem inexistente e à mensagem que o colaborador não vê numa conversa que ele vê, como a de um período em que não participava ou a excluída. O cliente precisa distingui-la de `CONVERSATION_NOT_FOUND`: a conversa continua aberta, e só a mensagem some. Exceção: a repetição de `deleteMessage` sobre a mensagem já excluída devolve o aviso dela (HTTP 200, sem nova gravação), para que a nova tentativa depois de falha de rede não vire erro (SPEC-031, D-031-1, decisão da Tech Lead em 2026-12-14). A primeira operação a usá-lo é `getMessageInfo` (SPEC-025);
- `CONVERSATION_ACTION_NOT_ALLOWED` informa que a conversa não admite a ação para quem a pediu, como sair do canal geral ou gerenciar um grupo sem ser o dono. O aplicativo já esconde essas ações; o código cobre a chamada direta à API;
- `CONVERSATION_USER_UNAVAILABLE` informa que um colega está inativo, ainda não está ativo ou não existe, para que o cliente o tire da seleção;
- `CONVERSATION_OWNER_SUCCESSOR_REQUIRED` informa que o dono precisa escolher o novo dono antes de sair, e o cliente abre essa escolha;
- `MESSAGE_WINDOW_EXPIRED` informa que o prazo de 15 minutos para o autor editar ou excluir a própria mensagem acabou, medido pelo relógio do servidor (DEC-004 q1, SPEC-031). O cliente mostra o erro de prazo vencido, em vez do de ação não permitida;
- `PINNED_MESSAGES_LIMIT_REACHED` informa que a conversa já tem 3 mensagens fixadas ([ADR-050](ADR-050-presenca-notificacoes-e-fixadas-no-chat.md), item 5; SPEC-034), e o cliente oferece desafixar uma delas;
- `MESSAGE_CATEGORY_NAME_TAKEN` informa que a pessoa já tem uma categoria com esse nome, e o cliente mostra o erro no campo do nome;
- `MESSAGE_CATEGORY_LIMIT_REACHED` informa que a pessoa já tem 20 categorias, e o cliente explica o limite;
- `MESSAGE_CATEGORY_NOT_FOUND` responde à categoria inexistente e à de outra pessoa, que não se distinguem, como em `CONVERSATION_NOT_FOUND`. O cliente tira a categoria da tela;
- `LINK_PREVIEW_NOT_FOUND` responde, com a mesma resposta para todos os casos, à imagem de prévia de link inexistente, sem imagem ou de mensagem excluída, à que o colaborador não vê e à imagem que a origem não serve dentro dos limites do [ADR-051](ADR-051-previa-de-links-no-chat.md) (SPEC-032). O cliente mostra a prévia sem a imagem;
- a remoção de mensagem de outra pessoa e a fixação seguem o [ADR-063](ADR-063-moderacao-e-fixacao-de-mensagens-no-chat.md): 403 `FORBIDDEN`, com `details.requiredPermission`, quando `chat.messages.moderate` ou `chat.channels.manage` liberariam a ação, e 409 `CONVERSATION_ACTION_NOT_ALLOWED` nos demais casos.

`AUTH_SERVICE_TOKEN_FAILED` é a recusa da emissão do token de serviço, por segredo incorreto ou serviço não cadastrado, com a mesma resposta nos dois casos ([ADR-031](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md)). Segue a regra de crescimento: o chamador é um serviço, e a recusa é um erro de configuração dele, que não se resolve repetindo o pedido. Por isso não reaproveita `AUTH_ACCESS_TOKEN_FAILED`, que pede a renovação do token, nem `AUTH_LOGIN_FAILED`, que é do login de pessoas. As operações internas que recebem o token de serviço continuam usando `AUTH_ACCESS_TOKEN_FAILED` e `FORBIDDEN`, sem código novo.

`SERVICE_UNAVAILABLE` identifica qualquer dependência indisponível, inclusive a resolução de permissões, conforme o ADR-025: o cliente trata todas da mesma forma, informando a indisponibilidade e permitindo tentar de novo depois. Na resolução de permissões, a operação é impedida em modo *fail closed*, conforme o ADR-007. Esse código não substitui `AUTH_RATE_LIMIT_UNAVAILABLE`, que permanece restrito à indisponibilidade do limitador de requisições.

`AUTH_PERMISSION_RESOLUTION_UNAVAILABLE` fica **descontinuado** pela revisão de 2026-10-15, substituído por `SERVICE_UNAVAILABLE`, e não deve ser reutilizado.

`AUTH_CONFIRM_ACTIVITY_FAILED` fica **descontinuado** pelo ADR-005, junto da operação que o produzia, e não deve ser reutilizado.

Toda falha de validação usa `VALIDATION_ERROR`, conforme o [ADR-011](ADR-011-validacao-http-400-segura-e-estrita.md), e as respostas de erro usam o envelope JSON mesmo quando a resposta de sucesso não é JSON.

## Consequências

- A indisponibilidade da resolução de permissões usa o código transversal `SERVICE_UNAVAILABLE`, tratado pelo cliente como qualquer outra indisponibilidade, e continua distinta da indisponibilidade do limitador de requisições;
- O cliente ganha tratamento genérico para falta de permissão, sem precisar conhecer um código por operação;
- a permissão exigida passa a fazer parte do contrato público: renomear uma permissão vira mudança de contrato;
- o catálogo deixa de crescer por operação e passa a crescer por motivo, o que é verificável em revisão de contrato;
- a distinção entre 401 e 403 é o que permite ao aplicativo decidir entre renovar o token e mostrar uma mensagem de acesso negado;
- os códigos por operação de autenticação — `AUTH_LOGIN_FAILED`, `AUTH_REFRESH_FAILED`, `AUTH_LOGOUT_FAILED` — são mantidos porque descrevem falhas de domínio com tratamentos distintos no cliente, e não proibições. A rejeição a códigos por operação vale para o 403;
- o catálogo consolidado aqui precisa ser espelhado nas [convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md), que hoje não o reúnem em um só lugar.

## Alternativas consideradas

Sobre o 403:

- **Código de proibição por operação:** rejeitada pelo crescimento desnecessário do catálogo;
- **403 sem detalhe algum, com a permissão apenas em log:** rejeitada por obrigar o suporte a consultar log a cada dúvida;
- **Expor apenas o prefixo do domínio da permissão:** rejeitada por ser insuficiente quando o usuário tem leitura e não tem escrita no mesmo domínio;
- **Expor o detalhe somente fora de produção:** rejeitada por fazer o contrato público se comportar de formas diferentes conforme o ambiente.

Sobre 401 e 403:

- **401 apenas para ausência de credencial, com token inválido caindo em 403:** rejeitada por apagar a diferença entre renovar o token e não ter direito;
- **403 para os dois casos:** rejeitada por impedir o aplicativo de saber quando acionar a renovação;
- **404 no lugar de 403 em recurso sensível:** preterida por exigir classificar recurso a recurso e conviver com 404 que não significa inexistência.

Sobre a lista de permissões:

- **Devolver apenas códigos, sem `scope`:** rejeitada por fazer o aplicativo descobrir restrição somente ao receber HTTP 403.

Sobre a indisponibilidade da resolução de permissões:

- **Código próprio, `AUTH_PERMISSION_RESOLUTION_UNAVAILABLE`:** adotado na versão de 2026-09-28 e descontinuado na revisão de 2026-10-15, porque o cliente não trata essa falha de forma diferente das demais indisponibilidades, o que contraria a regra de crescimento do catálogo, conforme o ADR-025.

## Critérios de revisão

Reavaliar a exposição de `details.requiredPermission` se o SURA passar a ter usuários externos à Rede Andrade. Reavaliar a regra do catálogo se o número de códigos crescer a ponto de o cliente precisar de agrupamento.

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `getCurrentUserPermissions`;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operações `transferUser` e `inactivateUser`, origem dos códigos de Usuários;
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml), origem de `FILE_NOT_FOUND` e `FILE_IN_QUARANTINE`;
- [ADR-015 — Fotos pelo Serviço de Arquivos](ADR-015-fotos-pelo-servico-de-arquivos.md) e [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](ADR-023-verificacao-de-conteudo-e-antimalware.md);
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md);
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), `RF-AUTH-09` e `RF-AUTH-21`;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-13` e `RN-AUTH-29`;
- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-013 — Identidade e papéis na autenticação](ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-025 — Dados de usuário na autenticação](ADR-025-dados-de-usuario-na-autenticacao.md), origem de `SERVICE_UNAVAILABLE`;
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](ADR-017-presenca-e-vinculo-setores.md), origem de `PRECONDITION_FAILED`, `PRECONDITION_REQUIRED` e `SECTOR_HAS_LINKED_USERS`;
- [ADR-020 — Catálogo de cargos em rota própria](ADR-020-catalogo-cargos-rota-propria.md), que expõe o ciclo completo de cargos;
- [TASK-DOC-038 — Atualizar e completar o contrato de Estrutura Organizacional para as features do MVP](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md), origem dos códigos de setor e de cargo acrescentados em 2026-10-06.
