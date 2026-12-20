# users-api — Serviço de Usuários

Serviço de Usuários do SURA. Nesta versão, expõe à Auth API as duas consultas da [TASK-USER-001](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-001-expor-consulta-de-usuario-para-a-auth-api.md), conforme o [ADR-025](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md); a Estrutura Organizacional, as consultas de vínculos e contagens da [TASK-USER-003](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md), conforme o [ADR-016](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md); e a base de perfis e permissões da [TASK-USER-004](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md), conforme o [ADR-007](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e o [ADR-030](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md). Todas seguem o [contrato OpenAPI de Usuários](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/usuarios.openapi.yaml).

## Rotas

| Operação | Rota | Quem chama |
| --- | --- | --- |
| `findUserIdentityByEmail` | `GET /api/v1/users/identity?email=` | Auth API |
| `getUserIdentity` | `GET /api/v1/users/{id}/identity` | Auth API |
| `getUserAuthorization` | `GET /api/v1/users/{id}/authorization` | Auth API |
| `registerPermissionCatalog` | `PUT /api/v1/permission-catalogs/{service}` | cada serviço |
| `listPropertyUserLinks` | `GET /api/v1/users/links?propertyId=&page=&pageSize=` | Estrutura Organizacional |
| `countPropertyUserLinks` | `GET /api/v1/users/link-counts?propertyId=` (repetido, até 100) | Estrutura Organizacional |
| `countSectorUserLinks` | `GET /api/v1/users/sector-link-counts?sectorId=&propertyId=` (cada um repetido, até 100) | Estrutura Organizacional |
| `countStructureUserLinks` | `GET /api/v1/users/structure-link-counts?sectorId=&jobTitleId=` (um setor, cargos repetidos, até 100, ou ambos) | Estrutura Organizacional |
| `cancelPendingInvitations` | `POST /api/v1/users/invitations/pending-cancellations` | Estrutura Organizacional |
| `listPropertyJobTitles` | `GET /api/v1/users/property-job-titles?propertyId=` (repetido, até 100) | Estrutura Organizacional |
| `countJobTitleUserLinks` | `GET /api/v1/users/job-title-link-counts?jobTitleId=&sectorId=` (`jobTitleId` repetido, até 100) | Estrutura Organizacional |
| `listJobTitleUserPreviews` | `GET /api/v1/users/job-title-user-previews?jobTitleId=&limit=` | Estrutura Organizacional |
| `listPropertyUserPreviews` | `GET /api/v1/users/property-user-previews?propertyId=&limit=` (`propertyId` repetido, até 100) | Estrutura Organizacional |
| `listPropertyManagerCandidates` | `GET /api/v1/users/property-manager-candidates?query=&limit=` | Estrutura Organizacional |
| `lookupUsersByIds` | `GET /api/v1/users/lookup?id=&propertyId=` (`id` repetido, até 100) | Estrutura Organizacional |
| `listRoles` | `GET /api/v1/roles?page=&pageSize=` | aplicativo |
| `getRole` | `GET /api/v1/roles/{code}` | aplicativo |
| `replaceRolePermissions` | `PUT /api/v1/roles/{code}/permissions` | aplicativo |
| `listPermissions` | `GET /api/v1/permissions?service=&includeDiscontinued=` | aplicativo |
| `lookupAddressByPostalCode` | `GET /api/v1/users/address-lookup?postalCode=` | aplicativo, pelo gateway |
| `getMyProfile` | `GET /api/v1/users/me` | aplicativo, pelo gateway |
| `completeMyRegistration` | `POST /api/v1/users/me/registration` | aplicativo, pelo gateway |
| `transferUser` | `POST /api/v1/users/{id}/transfer` | aplicativo, pelo gateway |
| `reactivateUser` | `POST /api/v1/users/{id}/reactivate` | aplicativo, pelo gateway |
| Health check | `GET /health` | — |

`lookupUsersByIds` devolve `id`, `name` e `managerCandidate` de cada identificador encontrado, em qualquer situação, com o mesmo critério de candidato de `listPropertyManagerCandidates`, inclusive o `propertyId` (SPEC-013, SPEC-020).

Na transferência para outra propriedade e na inativação, o serviço consulta `checkUserPropertyManagerChange` em Estrutura Organizacional antes de gravar e chama `applyUserPropertyManagerChange` antes do commit, com o identificador da transferência ou o `inactivationId` como chave (SPEC-013, ADR-040). Os bloqueios voltam como 409 `USER_IS_LAST_PROPERTY_MANAGER` e `USER_IS_PRIMARY_PROPERTY_MANAGER`, e o aviso de limite, em `warnings` da transferência. Se o commit falhar depois do `apply`, o log JSON `property_managers_applied_without_commit` traz a chave, para a correção manual.

As consultas de identidade devolvem só `id`, `email` e `status`. O serviço não guarda nem recebe senha: a credencial fica na Auth API. O e-mail é gravado em minúsculas e comparado de forma exata. O log de acesso troca os valores da query string por `***`, para não gravar o e-mail.

`getUserAuthorization` devolve os perfis do usuário e a união das permissões deles; o `admin` recebe todas as permissões ativas, sem escopo. `registerPermissionCatalog` substitui o catálogo de um serviço: a permissão ausente é descontinuada, sai dos perfis e não volta; nesse caso, o registro só é concluído depois que a Auth API confirma `POST /auth/authorization-cache/invalidations` com `all: true` e, sem a confirmação, responde HTTP 503 sem mudar nada. Todo registro gera evento de auditoria em JSON na saída padrão. O perfil `admin` é criado pela migration, e o catálogo `users` é registrado pelo comando da seção [Catálogo de permissões](#catálogo-de-permissões).

As consultas de identidade não têm credencial: a autenticação entre serviços depende de ADR próprio, ainda não criado, e até lá o serviço não pode ser exposto fora do ambiente local.

`listPropertyManagerCandidates` ([TASK-USER-011](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-011-buscar-candidatos-a-responsavel-de-propriedade.md)) também não tem credencial. Devolve os usuários `active` cujos perfis concedem `structures.properties.manage`, com ou sem escopo, com o mesmo cálculo de `getUserAuthorization`: o `admin` entra quando a permissão está registrada, e permissão descontinuada não conta. O serviço busca `query` no nome ou no e-mail sem caixa e sem acento, ordena pelo nome sem acento, com desempate por `id`, e corta em `limit` (1 a 50, padrão 8). Usuário sem nome fica de fora, e `phone` nunca vem, porque o serviço não guarda telefone. Cada chamada grava uma linha de log em JSON com o `X-Correlation-ID` e a quantidade de itens, sem o texto buscado.

### Perfis e catálogo

A [TASK-USER-015](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-015-consultar-perfis-e-substituir-permissoes.md) expõe ao aplicativo as consultas de perfis e do catálogo, com `users.roles.read`, e a substituição das permissões de um perfil, com `users.roles.update`. `listRoles` ordena por `name` (e `code`, no empate); o `admin` sai com `protected: true` e `permissions` vazio, porque recebe todas as permissões ativas. `listPermissions` ordena por `code` e só devolve as descontinuadas com `includeDiscontinued=true`. O serviço ainda não guarda a descrição do perfil, e `description` não vem.

`replaceRolePermissions` confere a lista contra o catálogo e responde 400 `VALIDATION_ERROR` com o código recusado em `details.field`; o `admin` é recusado com 409 `ROLE_IS_PROTECTED`. A gravação só é confirmada depois que a Auth API confirma `POST /auth/authorization-cache/invalidations` com os `userIds` dos usuários com o perfil (lotes de até 1000); sem a confirmação, a resposta é 503 e nada muda. Depois do commit, a invalidação é repetida como melhor esforço. Perfil sem usuários não chama a Auth API. Toda substituição gera evento de auditoria em JSON na saída padrão.

### Convites

`inviteUser` e `resendInvitation` ([TASK-USER-005](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-005-implementar-cadastro-de-usuario.md)) pedem à Auth API a emissão da senha temporária (`issueTemporaryPassword`). Quem envia o e-mail único do convite, com a senha temporária e o link de download do aplicativo, é a Auth API; este serviço não envia e-mail nem tem configuração de SMTP ou de link ([ADR-026](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), [TASK-USER-020](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-020-deixar-de-enviar-o-e-mail-de-download.md)). O convite é apresentado como enviado assim que a Auth API confirma a emissão; sem a confirmação, a resposta é HTTP 503 e a repetição retoma o envio com a mesma chave.

`cancelPendingInvitations` (SPEC-010, ADR-026) cancela em lote os convites pendentes dos alvos informados por Estrutura Organizacional. Revoga cada senha temporária na Auth API antes de mudar qualquer situação: se uma revogação falhar, responde 503 e nenhum convite é cancelado. Repetir com a mesma `operationKey` retoma o que ficou pendente e devolve o total da chave; a mesma chave com outro motivo ou outra origem responde 409 `IDEMPOTENCY_KEY_CONFLICT`. O convite aceito ou cancelado durante o lote não é alterado nem contado. Se algum foi reenviado nesse meio-tempo, responde 503 sem cancelar nada, e a repetição com a mesma chave revoga a senha nova. Não exige permissão do usuário, que é só o autor registrado na auditoria.

### Vínculos e contagens

São colaboradores da propriedade os usuários com vínculo oficial nela e situação `active`, `registration_pending` ou `blocked`, conforme a decisão de Eduardo Kipper de 2026-10-15. A lista e a contagem usam o mesmo critério, e propriedade sem colaboradores ou desconhecida devolve zero, e não erro. O colaborador que ainda não concluiu o autocadastro aparece sem `name`, no fim da lista.

A [TASK-USER-012](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-012-contar-vinculos-por-setor.md) acrescenta duas consultas com o mesmo critério de colaborador:

- `countSectorUserLinks` devolve um item por par setor e propriedade, sem repetição, na ordem dos setores e, em cada setor, na das propriedades, com `linkedUsersCount` (colaboradores) e `pendingInvitationsCount` (usuários em `invited` ou `invitation_expired` cujo vínculo indicado no convite está no par). Convites cancelados e usuários inativos não entram. Estrutura Organizacional a usa para recusar a retirada de setor do tipo de propriedade.
- `listPropertyJobTitles` devolve, por propriedade, os `jobTitleId` distintos dos colaboradores, em ordem crescente (por ponto de código, calculada no serviço, e não pela collation do banco), sem filtrar pela situação do cargo nem do setor.

A SPEC-010 acrescenta `countStructureUserLinks`, que conta, no mesmo critério, os colaboradores e os convites pendentes de um setor, de cargos ou de cargos dentro do setor, em todas as propriedades, e o `pendingInvitationsCount` em `countPropertyUserLinks`. Exige `users.links.read` sem escopo.

Par ou propriedade sem vínculo, ou desconhecidos, devolvem zero ou lista vazia, e não erro.

As cinco exigem o Bearer de quem chama, repassado por Estrutura Organizacional, e a permissão `users.links.read`, resolvida pela Auth API (`GET /auth/me/permissions`, ADR-007) com timeout, retentativa e circuit breaker. Sem token, a resposta é 401; sem a permissão, 403 `FORBIDDEN`; com a Auth API fora do ar, 503 `SERVICE_UNAVAILABLE`. A falha da Auth API vai para o log em JSON, com o `X-Correlation-ID` recebido e sem o token.

Até a [TASK-AUTH-018](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), a auth-api não responde `getCurrentUserPermissions`, e no Compose essas rotas respondem 503.

A SPEC-011 acrescenta três consultas internas das telas, com o token de serviço do ADR-031 e o mesmo critério de colaborador:

- `countJobTitleUserLinks` devolve, por cargo, `linkedUsersCount` e `propertiesCount`, na rede ou só no `sectorId`. Soma a rede inteira, por isso exige `users.links.read` sem escopo (403 `FORBIDDEN` sem ela).
- `listJobTitleUserPreviews` devolve até `limit` pessoas do cargo (`id`, `name`, `propertyId`) que quem consulta pode ver com `users.users.read`; `totalCount` só vem com a permissão sem escopo.
- `listPropertyUserPreviews` devolve até `limit` pessoas de cada propriedade no alcance de `users.users.read`; a propriedade fora do alcance não aparece, sem 403.

### Consulta de endereço por CEP

`lookupAddressByPostalCode` ([TASK-USER-016](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-016-consultar-endereco-por-cep.md), [ADR-027](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md)) exige só um token válido, conferido pela Auth API como nas demais rotas, sem permissão específica. O CEP é aceito com 8 dígitos, com ou sem hífen; fora disso, a resposta é 400 `VALIDATION_ERROR`, sem chamar o ViaCEP.

O serviço chama o ViaCEP (`GET {VIACEP_BASE_URL}/{cep}/json/`, sem Bearer, sem identificador de correlação e sem nenhum dado além do CEP), com timeout, retentativa e circuit breaker (`VIACEP_*` no [`.env.example`](.env.example)). Não há cache nem limite próprio de consultas: vale só o limite do próprio ViaCEP (decisão de Eduardo Kipper de 2026-10-23).

O ViaCEP é opcional. CEP não encontrado, ViaCEP sem resposta no tempo limite, com erro, bloqueando por excesso (429), sem internet ou com o circuito aberto respondem 404 `ADDRESS_NOT_FOUND`, e o aplicativo só não preenche o endereço automaticamente, sem bloquear o cadastro.

O ambiente local chama o ViaCEP real (decisão de 2026-10-22): para o preenchimento automático, o `users-api` precisa de saída para a internet. Não existe implementação simulada escolhida por configuração; os testes automatizados trocam o transporte HTTP por um dublê.

O log da falha do ViaCEP não grava o CEP consultado.

### Perfil próprio e autocadastro

`getMyProfile` e `completeMyRegistration` ([TASK-USER-021](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-021-perfil-proprio-e-autocadastro.md), [FEAT-USER-013](https://github.com/SURA-Team/docs-sura/blob/main/docs/03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md)) só exigem um token válido. O usuário é o da claim `sub`; sem ela, ou com um usuário que não existe aqui, a resposta é 401.

- A primeira chamada a uma das duas passa o usuário de `invited` a `registration_pending` (ADR-026), com o evento de auditoria `UserRegistrationStarted`. A sessão restrita do primeiro acesso é recusada antes, pela Auth API (403 `AUTH_PASSWORD_CHANGE_REQUIRED`).
- `getMyProfile` devolve o `User` com CPF, telefone, endereço e `photoFileId`. Os nomes do vínculo vêm de Estrutura com o token do próprio usuário; se Estrutura recusar ou não responder, o perfil sai sem `officialLink` e sem `manager`.
- `completeMyRegistration` exige `registration_pending` (senão, 409 `USER_INVALID_STATE`), valida o CPF (11 dígitos, verificadores, não repetidos) e recusa campo desconhecido com 400 `VALIDATION_ERROR`, com o caminho completo em `details.field` (por exemplo, `address.postalCode`). CPF de outro usuário responde 409 `USER_CPF_ALREADY_IN_USE`. O telefone só precisa não ser vazio, porque a validação está PENDENTE na FEAT-USER-013.
- Com `photoFileId`, o serviço chama `linkFile` do Serviço de Arquivos (`PUT /files/{fileId}/links/userProfile/{userId}`, `FILES_API_*` no [`.env.example`](.env.example)) antes de confirmar a transação: arquivo inexistente responde 400 com `details.field` igual a `photoFileId`, e o serviço fora do ar, 503; nos dois casos nada é gravado.
- Concluído, o usuário passa a `active`, e o evento `UserRegistrationCompleted` registra só se houve foto, sem CPF, telefone ou endereço.

### Transferência

`transferUser` (`POST /api/v1/users/{id}/transfer`, [TASK-USER-017](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-017-transferir-usuario.md)) troca o vínculo oficial pelo destino do corpo e devolve o usuário com os campos do `getUser`, menos os dados pessoais: só o e-mail, sempre completo. A máscara do [ADR-055](../../docs/02-arquitetura/adrs/ADR-055-mascaramento-de-dados-pessoais-em-usuarios.md) nesta resposta é da SPEC-018. O vínculo vigente continua em `user_official_links`, um por usuário; o anterior vai para `user_official_link_history`, com `ended_at` e `ended_by`, na mesma transação.

- Exige `users.users.transfer`. Sem escopo, vale para qualquer destino; com `property` ou `sector`, a origem (vínculo atual) e o destino precisam estar na propriedade (ou na propriedade e no setor) de quem transfere, e o cargo de destino precisa estar abaixo do cargo dele na árvore de cargos. Quem não tem o `admin` só transfere quem está abaixo dele na árvore, e só quem tem o `admin` transfere um `admin` ou um usuário sem vínculo. Recusas respondem 403 `FORBIDDEN`.
- A árvore vem de `getJobTitleAncestors` do org-api (`GET /job-titles/{id}/ancestors`), pelo mesmo cliente da validação do vínculo; resposta inutilizável responde 503. A transferência do `admin` com a permissão sem escopo não a consulta.
- O destino é validado em Estrutura Organizacional pela mesma consulta do convite. Destino igual ao vínculo atual responde 409 `TRANSFER_SAME_DESTINATION`, sem histórico; convite pendente responde 409 `USER_INVALID_STATE`.
- Com `expectedLink` no corpo (opcional), o vínculo atual é conferido logo depois do destino igual: se for outro, ou se o usuário não tiver vínculo, a resposta é 409 `USER_LINK_CHANGED`, e nada muda. Uma mudança simultânea, entre essa leitura e a gravação, responde 409 `USER_INVALID_STATE`, também sem mudar nada.
- Na troca de cargo, `roles` é obrigatório e substitui os perfis, mantendo o `admin` que o usuário já tenha; a lista vazia só é aceita para quem tem o `admin` (sem ele, 409 `USER_WITHOUT_ROLES`).
- Em toda transferência, o serviço chama `POST /auth/authorization-cache/invalidations` com o `userId` antes de confirmar a transação e, sem a confirmação, responde 503 sem mudar nada. Depois do commit, repete a chamada como melhor esforço: a falha só gera log.
- Cada transferência gera o evento de auditoria `UserTransferred`, com o vínculo anterior, o novo e, quando mudam, os perfis.

### Reativação

`reactivateUser` ([ADR-056](../../docs/02-arquitetura/adrs/ADR-056-reativacao-de-usuario.md), [SPEC-016](../../specs/016-edicao-e-reativacao-de-usuario/research.md), D2 a D4) exige `users.users.reactivate`, sem escopo, e a `Idempotency-Key` do cliente.

- O pedido aceito fica pendente em `user_reactivations`, com o usuário ainda `inactive`. O `id` dele é a chave de `issueTemporaryPassword`, chamada com a finalidade `reactivation`. Só depois da confirmação da Auth API, numa transação, o vínculo antigo vai para `user_official_link_history`, com a data da última inativação, e o usuário passa a `active`, com o novo vínculo e a cópia dos perfis do cargo. Quem não concluiu o autocadastro, e por isso não tem nome, passa a `registration_pending` e o conclui em `completeMyRegistration`.
- Sem a Auth API, a resposta é 503 e a repetição com a mesma chave retoma a pendente. Outra chave a substitui, e a pendente com 24 horas ou mais não é retomada. A reativação concluída em `user_reactivations` é o histórico funcional ([ADR-029](../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md)).
- Os eventos de auditoria são `UserReactivationRequested` e `UserReactivated`, sem dados pessoais.

### Aviso ao Chat

Depois do commit de `completeMyRegistration`, de `transferUser` (só quando a propriedade muda), de `inactivateUser` (depois de confirmada a revogação) e de `reactivateUser` (só quando o usuário volta `active`), o serviço chama `syncChatMember` do Chat (`PUT /chat/members/{userId}`, `CHAT_API_*` no [`.env.example`](.env.example)), conforme a pesquisa da [SPEC-022](../../specs/022-conversas/research.md), R3.

- O corpo leva o estado atual, lido depois do commit, e não o evento: `active` com a propriedade do vínculo oficial vigente (nula sem vínculo), ou `inactive` sem propriedade. O `effectiveAt` é tomado antes dessa leitura. Usuário em outra situação, como o autocadastro pendente ou o bloqueado, não é enviado.
- Timeout de 2 segundos, até 3 tentativas e circuit breaker. A falha não desfaz nem impede a operação: vai para o log JSON como `chat_member_sync_failed`, com a correlação e sem dado pessoal, e o Chat corrige a diferença no acesso e na reconciliação.
- Com `SERVICE_CLIENT_SECRET`, o aviso leva o token de serviço do `usuarios` para o `chat` (ADR-031, T086 da SPEC-022), pedido à Auth API e guardado em cache pelo `ServiceTokenProvider` do `sura-common`. Sem o segredo, o aviso sai sem o token, o que só `local` e `test` aceitam. A falha na Auth API vai para o log com o motivo `service_token_unavailable`. O `X-Correlation-ID` da requisição é repassado.

### Avisos ao Serviço de Notificações

O serviço publica avisos no Serviço de Notificações por `publishNotifications` ([Contrato OpenAPI de Notificações](../../docs/04-contratos/openapi/notificacoes.openapi.yaml)), pelo pedido de envio da [SPEC-040](../../specs/040-notificacoes-do-sura/plan.md) (D3; [ADR-060](../../docs/02-arquitetura/adrs/ADR-060-push-do-aplicativo-por-fcm-e-apns.md)):

- O evento é gravado na tabela `notification_outbox` na mesma transação do fato (`infrastructure/postgres_notification_outbox.py`), e desfeito com ela.
- `application/notification_outbox.py` publica os pedidos vencidos em lotes de até 100 e apaga o aceito. Os outros voltam com espera crescente, de 5 segundos a 5 minutos, ou de uma hora quando o Serviço de Notificações os recusa com 400 ou 403; o pedido com mais de 30 dias é apagado sem publicar. A reserva de 60 segundos impede duas passagens de publicarem o mesmo pedido. A tabela vem da migração `20261214_spec040a_notification_outbox`.
- A rotina `python -m users_api.jobs.publish_notifications` faz uma passagem e termina, com as variáveis do serviço. No Compose, o laço `users-notifications` a repete a cada `USERS_NOTIFICATIONS_INTERVAL_SECONDS` (padrão `30`). A saída é uma linha JSON por pedido com falha e um resumo, sem dado pessoal.
- O cliente (`infrastructure/clients/notifications_api_publisher.py`) usa o `NotificationPublisher` do `sura-common`, com o token de serviço do `usuarios` para `notificacoes` quando há `SERVICE_CLIENT_SECRET` (ADR-031). Variáveis `NOTIFICATIONS_API_BASE_URL` (no Compose, `http://notifications-api:8060/api/v1`) e `NOTIFICATIONS_API_TIMEOUT_SECONDS` (padrão `3`).
- Ainda nenhum fato grava pedido: `stage_notification` não é chamado em nenhum caso de uso. O aviso de convite cancelado (história 3 da SPEC-040, T081 a T084) espera a SPEC-010; até lá, o `users-api` não publica nenhum aviso. A foto de perfil recusada é avisada pelo `files-api`.

O Serviço de Notificações consulta `lookupUserDirectory`, que aceita o consumidor `notificacoes`.

## Como rodar

Na composição local, `users-api-init` aplica as migrations e encerra; `users-api-catalogo` registra o [catálogo de permissões de Usuários](#catálogo-de-permissões) e encerra; o `users-api` sobe depois das migrations, sem esperar o registro, na porta `8020`, com o banco `sura_usuarios`. A carga inicial roda no `users-api-carga`, depois que o `users-api` fica saudável e os registros dos catálogos de Usuários (`users-api-catalogo`) e de Estrutura Organizacional (`org-api-catalogo`) terminam com sucesso (TASK-INFRA-019).

Fora do Docker, da raiz do monorepo, com as variáveis de [`.env.example`](.env.example):

```bash
python -m pip install -e "packages/python/sura-common[dev]" -e "services/users-api[dev]"
python -m ruff check services/users-api/src services/users-api/tests services/users-api/alembic
python -m pytest services/users-api
cd services/users-api
alembic upgrade head
python -m users_api.register_permission_catalog
python -m users_api.seed_local
uvicorn users_api.main:app --port 8020
```

Os testes de integração contra PostgreSQL de verdade (`tests/integration`) aplicam as migrations e só rodam com `USERS_TEST_POSTGRES_URL` apontando para um banco vazio e descartável; sem a variável, aparecem como ignorados (`skipped`):

```bash
USERS_TEST_POSTGRES_URL=postgresql+psycopg://postgres:SENHA@127.0.0.1:5432/users_test \
    python -m pytest services/users-api/tests/integration
```

A carga inicial (`users_api.seed_local`) só roda com `SURA_ENV=local`, não fica nas migrations e não duplica registros. Os dados são fictícios e cobrem todas as situações do `UserStatus`. Inclui o `dev-user-local` (`admin@sura.local`), o mesmo usuário de desenvolvimento da auth-api, com o perfil `admin`. Na `property-1` há três colaboradores, e a `property-2` só tem convites, com contagem zero.

Para a busca de responsáveis de propriedade, a carga inclui a `user-8` (Ana Prado), ativa, com o perfil `gerente-de-propriedade`, que concede `structures.properties.manage` sem escopo, e a `user-9` (Mariana Souza), ativa, com o perfil `recepcao`, que não a concede. A carga não registra o catálogo de Estrutura Organizacional, para não descontinuar as demais permissões `structures.*`. Se `structures.properties.manage` ainda não estiver registrada, a carga grava o resto, pula só a concessão, avisa para rodar antes o registro do catálogo de Estrutura Organizacional (TASK-ORG-020) e termina com sucesso. No Compose, o `users-api-carga` já roda depois do registro; fora dele, rode o registro antes da carga, ou repita a carga depois, para completar a concessão.

Os cargos, setores e propriedades dos vínculos (`job-title-receptionist`, `job-title-cook`, `sector-reception`, `sector-kitchen`, `property-1` e `property-2`) são criados no `org-api` pela carga dele, `org_api.seed_local` (serviço `org-api-carga` no Compose), com os mesmos identificadores.

## Catálogo de permissões

O serviço declara as 14 permissões `users.*` do contrato de Usuários em `PERMISSION_CATALOG` (`users_api/domain/permissions.py`) e as registra pelo comando de implantação da [TASK-USER-014](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-014-registrar-catalogo-de-permissoes-de-usuarios.md):

```bash
cd services/users-api
python -m users_api.register_permission_catalog
```

O comando usa as mesmas variáveis do serviço (`DATABASE_URL`, `SURA_ENV` e `AUTH_API_*`) e o mesmo caso de uso de `registerPermissionCatalog` (`PUT /api/v1/permission-catalogs/users`), direto no banco, sem passar pela rota HTTP; por isso roda antes de o `users-api` atender. O efeito é o da operação: inclui as permissões novas, descontinua as ausentes e, nesse caso, só conclui depois que a Auth API confirma a invalidação de todo o cache de autorização; todo registro gera evento de auditoria. Repetir com o mesmo catálogo não muda nada e não chama a invalidação. Cada execução grava uma linha de log em JSON com o resultado (`registered`, `included` e `discontinued`), e uma falha (banco ou Auth API indisponível, catálogo inválido) grava o motivo e termina com código de saída 1.

Escopos aceitos: `users.invitations.create` e `users.users.transfer` aceitam `property` e `sector`; as demais, inclusive `users.adminRole.assign`, ficam com `allowedScopes: []`, por decisão de Eduardo Kipper de 2026-10-22. As rotas continuam exigindo a permissão sem escopo.

No Compose, o serviço `users-api-catalogo` roda o comando a cada subida, depois de `users-api-init`. Como no `org-api-catalogo`, uma falha não impede o `users-api` de subir: só o `users-api-carga` espera que ele termine com sucesso. PENDENTE: em homologação e produção, a falha do registro deve barrar a implantação. Se falhar, confira `docker compose logs users-api-catalogo`, corrija e suba de novo, o que não duplica nada:

```powershell
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml up -d users-api-catalogo users-api-carga
```

A descontinuação de uma permissão chama a Auth API, e o `users-api-catalogo` não espera por ela: se ela ainda não estiver saudável, o registro falha e basta repetir o comando acima.

### Limpeza manual do cache do administrador

> **PENDENTE:** hoje o registro só invalida o cache de autorização quando **descontinua** uma permissão ([ADR-030](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), "Invalidação do cache de autorização"). A invalidação ao **incluir** permissões aguarda a revisão do ADR-030 e do contrato de Usuários, em rascunho.

A entrada do cache não expira. Num banco em que o administrador local já tem cache, como uma composição que já subia antes deste registro, ele só recebe as permissões recém-incluídas (`users.*` ou de outro serviço) depois que a entrada dele for apagada no Redis da composição:

```powershell
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec redis redis-cli DEL "auth-api:authorization:{dev-user-local}:entry"
```

Para apagar o cache de todos os usuários, incremente a versão global, como faz a invalidação da Auth API:

```powershell
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec redis redis-cli INCR auth-api:authorization:global-version
```

A limpeza vale só para o ambiente local. Ela não muda nada no banco, e a próxima requisição recarrega as permissões do `users-api`.

## Auth API: mock ou serviço real

Desde a [TASK-AUTH-030](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-auth-030-separar-credencial-e-consultar-servico-de-usuarios.md), a auth-api não guarda e-mail nem situação: lê os dois deste serviço no login, em cada renovação e na redefinição de senha, e responde HTTP 503 quando ele não responde. No Compose, ela consulta por padrão este serviço real (TASK-INFRA-019). Para entrar com o usuário de desenvolvimento, defina no `infra/compose/.env`:

```text
AUTH_DEV_USER_ENABLED=true
AUTH_DEV_USER_ID=dev-user-local
```

e entre com `admin@sura.local` e a `AUTH_DEV_USER_PASSWORD`. Para voltar ao mock pelo Toxiproxy, que devolve sempre o `user-1` dos exemplos do contrato, acrescente `AUTH_USERS_API_BASE_URL=http://toxiproxy:8667` e use `AUTH_DEV_USER_ID=user-1`. Fora do Docker, use `USERS_API_BASE_URL=http://localhost:8020/api/v1`.
