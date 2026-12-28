# Pesquisa: Escopo das permissões no backend e no aplicativo

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-11-25

Levantamento do código na branch `docs/SPEC-020-escopo-de-permissoes` (base `dev` com o merge do #158). Cada decisão traz o que foi escolhido, o motivo e as alternativas descartadas. As decisões D1, D5 (inativos), D9 (histórico) e D13 (ADR) são de Eduardo Kipper, de 2026-11-24, tomadas no planejamento. Em 2026-11-25, depois do `/speckit-analyze` do dev dono, ele confirmou D3, D4, D6 e D7, completou a D7 e a D11 e definiu a cobertura do cenário 10 da US1 na decisão DEC-016 do Suricato (q1 a q7); as regras de permissão foram levadas ao ADR-007. As demais (D2, D8, D10 e D12) são decisões técnicas deste plano, a confirmar na revisão do Tech Lead.

## Situação atual do código

| Parte | O que existe | Lacuna |
| --- | --- | --- |
| `users-api`, catálogo | `services/users-api/src/users_api/domain/permissions.py:36-66`: `users.users.transfer` e `users.invitations.create` com `property` e `sector`; as demais com `()` | `users.users.read` e `users.links.read` sem escopo |
| `users-api`, avaliação | `Principal.scopes_of` (`domain/permissions.py:98-107`) e `in_scope` (`domain/transfer.py:76-91`), usados só por `transferUser`. As demais operações usam `require_unrestricted` (`application/permission_checks.py:12-16`) | Permissão com escopo tratada como ausente |
| `users-api`, vínculo de quem chama | `postgres_transfer_repository.py:45-53` lê `user_official_links` só para a transferência | Nenhum outro caso de uso conhece o vínculo de quem chama |
| `users-api`, convite | `invitation_service.py:16-18`: PENDENTE dos critérios de escopo e de cargo inferior, em *fail closed* | ADR-030 não implementado no convite |
| `users-api`, candidatos | `property_manager_candidate_queries.py:37-67` e `postgres_authorization_repository.py:93-124`: qualquer concessão de `structures.properties.manage`, com ou sem escopo, vale em todas as propriedades | Sem `propertyId`; o escopo é ignorado |
| `users-api`, concessão | `role_service.py:221-245` já recusa o escopo fora de `allowed_scopes` | Atende o FR-008 |
| `org-api`, catálogo | `domain/permissions.py:11-46` e `register_permission_catalog.py:50-62`: 13 permissões, todas com `allowedScopes: []` | Faltam `structures.propertySectorManagers.update` e `structures.history.read`; nenhum escopo registrado |
| `org-api`, avaliação | `Principal` só com `has_unrestricted` (`domain/permissions.py:78-96`); 6 verificações de `structures.properties.read` (`property_service.py:352`, `:376`, `:438`, `:465`; `property_form_service.py:28` e `:44`) | Sem `scopes_of` e sem meio de saber o vínculo de quem chama |
| `org-api`, chamadas ao `users-api` | `users_api_collaborator_counter.py:312-322` transforma qualquer status diferente de 200 em indisponibilidade (503) | O 403 do `users-api` vira 503 |
| `files-api` | `domain/permissions.py:26-61`: `PERMISSION_ALLOWED_SCOPES` vazio e recusa da permissão com escopo | Já atende o FR-010 |
| Aplicativo | `services/permissions/permissions-service.api.js:22-38` descarta o `scope`; `hooks/useUserPermissions.js` guarda só os códigos | Sem `scope`, sem o vínculo da própria pessoa; "Enviar arquivo" sem checagem (`app/files/index.jsx:238-240`, `:276` e `:425-437`); falha silenciosa do aviso de administrador único (`app/links/index.jsx:75-85`) |

## D1. Como o `org-api` conhece o vínculo de quem chama

- **Decisão** (Eduardo Kipper, 2026-11-24): operação interna nova no `users-api`, `getUserOfficialLink` (`GET /users/{id}/official-link`), que devolve só os identificadores de propriedade, setor e cargo do vínculo oficial. O `org-api` a chama com o `user_id` do token (claim `sub`, já lido pelo resolvedor de permissões) apenas quando a permissão exigida pela operação foi concedida só com escopo. Sem cache. Se ela falhar, a operação responde 503 (*fail closed*, FR-005). Até a TASK-USER-034, a rota segue o mesmo regime das outras rotas internas (ADR-031, rede interna).
- **Motivo**: o vínculo é do `users-api` (ADR-016) e muda na transferência; uma operação de propósito único não traz dado pessoal e não cria chamada para o `admin`, que tem tudo sem escopo.
- **Alternativas descartadas**: ampliar `getUserIdentity` (mistura dois propósitos numa operação consumida pela Auth API); devolver o vínculo em `/auth/me/permissions` (a Auth API passaria a depender do vínculo e a invalidar o cache a cada transferência); cache do vínculo no `org-api` (exigiria invalidação na transferência, sem ganho no MVP).

## D2. Onde fica a regra de alcance

- **Decisão**: uma função pura de domínio em cada serviço, sem pacote comum.
  - `users-api`: o `in_scope` sai de `domain/transfer.py` para `domain/scope.py`, com um tipo `Reach` montado a partir dos escopos concedidos (`Principal.scopes_of`) e do vínculo de quem chama: sem escopo, irrestrito; só com escopo e sem vínculo, recusa; com `property`, a propriedade; com `sector`, o par propriedade e setor. Os escopos concedidos por perfis diferentes se somam. A transferência passa a usar o mesmo módulo, sem mudar de comportamento.
  - `org-api`: `Principal.scopes_of` e uma função de alcance só para `property`, o único escopo das permissões `structures.*`.
- **Motivo**: a regra é pequena, e cada serviço aceita escopos diferentes. Um pacote comum seria uma abstração nova sem necessidade (constituição, IX), e o `sura-common` não recebe regra de serviço (III).
- **Alternativas descartadas**: módulo de alcance no `sura-common`; avaliação no gateway de API (contra o ADR-007).

## D3. Consulta de um recurso

- **Decisão** (confirmada por Eduardo Kipper em 2026-11-25, DEC-016, q1):
  - `org-api`: nas operações sob `/properties/{id}`, compara o `id` do caminho com a propriedade do vínculo antes de ler o banco; fora do alcance, 403, exista ou não a propriedade.
  - `users-api`, `getUser`: lê o usuário e responde 403 se ele não existir ou estiver fora do alcance, para quem tem a permissão só com escopo; `USER_NOT_FOUND` continua para quem tem a permissão sem escopo.
- **Motivo**: a resposta não revela se o recurso existe para quem não o alcança (spec, casos de borda). A comparação antes da leitura evita uma consulta inútil no `org-api`.
- **Alternativa descartada**: 404 antes do 403, que revelaria a existência de identificadores fora do alcance.

## D4. Listagens, buscas e contagens

- **Decisão** (confirmada por Eduardo Kipper em 2026-11-25, DEC-016, q2): o alcance vira uma condição da consulta no repositório, aplicada igualmente à página e ao `COUNT`, para que `totalItems` fique coerente (FR-003).
  - `listUsers`: `UserSearch` ganha a restrição de alcance, combinada com os filtros do cliente (`property_id` e `sector_id` já existem em `domain/user_query.py:69-72`). Filtro fora do alcance devolve a lista vazia, e não 403.
  - `listInvitations`: o `join` com `user_official_links` já existe (`postgres_invitation_repository.py:191-203`); recebe a condição de alcance.
  - `listProperties` e `list_selectable`: `PropertyQuery` ganha a restrição de identificadores de propriedade.
- **Motivo**: uma condição única evita total e itens divergentes e reaproveita os filtros que já existem.
- **Alternativa descartada**: filtrar no caso de uso depois da página, que quebraria a paginação e o total.

## D5. Usuário inativo

- **Decisão** (Eduardo Kipper, 2026-11-24): o inativo fica fora do alcance de qualquer escopo. Com escopo, `status=inactive` devolve a lista vazia e `getUser` de um inativo responde 403.
- **Motivo**: a inativação encerra o vínculo oficial (`RN-USER-82`), e o código já zera o vínculo do inativo (`postgres_user_directory.py:116-118` e `:160-171`). É o caminho mais simples e o mais seguro.
- **Alternativa descartada**: alcance pelo último vínculo, no histórico de vínculos.

## D6. Rotas internas de vínculos (`users.links.read`)

- **Decisão** (confirmada por Eduardo Kipper em 2026-11-25, DEC-016, q3): com `users.links.read` só com escopo `property`, todos os `propertyId` informados precisam ser a propriedade do vínculo de quem chama; basta um fora do alcance para 403, sem contagem parcial. O `org-api` passa a propagar o 403 do `users-api` como 403 `FORBIDDEN`, com o `requiredPermission` recebido, no lugar do 503 de hoje.
- **Motivo**: contagem parcial seria um número errado na tela. As listagens do `org-api` com escopo só pedem a própria propriedade, então o caso comum continua funcionando. O 503 de hoje esconde uma falta de permissão atrás de uma indisponibilidade.
- **Consequência**: telas que agregam várias propriedades, como a substituição dos setores do tipo (`replacePropertyTypeSectors`), exigem `users.links.read` sem escopo. O mesmo já acontece hoje com quem não tem `users.links.read`, que hoje recebe 503 e passa a receber 403.
- **Alternativa descartada**: omitir as propriedades fora do alcance, que daria totais parciais.

## D7. Candidato a responsável

- **Decisão** (confirmada e completada por Eduardo Kipper em 2026-11-25, DEC-016, q4 e q5): `listPropertyManagerCandidates` e `lookupUsersByIds` recebem `propertyId` opcional. O `users-api` separa as concessões de `structures.properties.manage` sem escopo (e o `admin`) das concessões só com `property`. Estas só contam quando `propertyId` é a propriedade do vínculo da pessoa. Sem `propertyId`, só contam as concessões sem escopo.
  - O `org-api` informa `propertyId` na conferência de `updateProperty` e de `activateProperty` e não o informa em `createProperty`, o que cumpre a decisão de 2026-11-24 para a propriedade nova.
  - `listPropertyManagers` recebe `propertyId` opcional e o repassa. O aplicativo o envia na edição e na reativação da propriedade.
  - Com `structures.properties.read` só com escopo, quem consulta `listPropertyManagers` precisa ter vínculo oficial. Com `propertyId`, ele precisa ser a propriedade do vínculo. Sem `propertyId`, como no cadastro de uma propriedade nova, a consulta é permitida e devolve só os candidatos com a permissão sem escopo (DEC-016, q5).
  - `getPropertyFormOptions` não aponta para nenhuma propriedade: com `structures.properties.read` só com escopo, é permitida a quem tem vínculo e responde 403 a quem não tem (DEC-016, q5).
- **Motivo**: a consulta já é por perfil; a condição nova é um `join` com `user_official_links` só para as concessões com escopo.
- **Alternativa descartada**: devolver a lista inteira e filtrar no `org-api`, que exigiria trazer o vínculo de cada candidato.

## D8. Convite

- **Decisão**: `inviteUser` passa a seguir o ADR-030. Com escopo, o destino precisa estar no alcance e o cargo de destino precisa ser inferior ao de quem convida; sem vínculo, 403. A árvore de cargos reaproveita a porta `JobTitleHierarchy` e o cliente da transferência (`application/ports/transfer.py:45-54` e `infrastructure/clients/org_api_job_title_hierarchy.py`). `listInvitations`, `resendInvitation` e `cancelInvitation` mantêm a regra "só quem convidou" e acrescentam o alcance sobre o vínculo indicado no convite.
- **Motivo**: o FR-006 manda seguir o ADR-030, e a peça de cargo inferior já existe na transferência.
- **Alternativa descartada**: só liberar a permissão com escopo sem conferir o cargo, o que contrariaria o ADR-030.

## D9. Histórico e responsáveis do setor

- **Decisão** (Eduardo Kipper, 2026-11-24, para o histórico do setor e do cargo): `structures.history.read` com escopo `property` vale para o histórico da propriedade e para o do setor na propriedade, e é recusada com 403 no histórico do setor e no do cargo. `structures.propertySectorManagers.update` com escopo `property` vale só para a própria propriedade (ADR-036).
- **Como entra no código**: as operações de histórico e de responsáveis do setor ainda não existem no `org-api` (contrato: `APROVADO_NAO_IMPLEMENTADO`). Esta spec declara as duas permissões no catálogo, com `property`, e entrega a função de alcance. As specs que criam as operações (SPEC-009, SPEC-012 e SPEC-013) as aplicam. Se alguma dessas operações já estiver na `dev` quando esta spec for implementada, esta spec aplica a regra a ela.
- **Motivo**: evita implementar aqui operações que pertencem a outras specs, sem deixar a regra sem dono.
- **Cobertura do cenário 10 da US1** (Eduardo Kipper, 2026-11-25, DEC-016, q7): na SPEC-020, o cenário é conferido pelo teste unitário da função de alcance (propriedade e setor na propriedade dentro do alcance; setor e cargo fora). O teste de contrato das operações de histórico fica com a SPEC-012.

## D10. Catálogos

- **Decisão**: o `org-api` passa a ter um mapa de escopos aceitos por permissão e registra `property` em `structures.properties.read`, `structures.properties.manage`, `structures.propertySectorManagers.update` e `structures.history.read`. O `users-api` registra `property` e `sector` em `users.users.read` e `property` em `users.links.read`. Nenhuma migração: `replace_catalog` atualiza `allowed_scopes` das permissões existentes (`postgres_authorization_repository.py:167-169`).
- **Ordem**: o registro dos escopos entra no mesmo deploy da avaliação. Um escopo registrado sem a avaliação pronta permitiria conceder algo que o serviço ainda recusa.

## D11. Aplicativo

- **Decisão**:
  - `permissions-service.api.js` e o mock devolvem as concessões (`{ code, scope }`), numa função nova `getUserGrants`; `getUserPermissions` continua devolvendo os códigos, para não mexer nas telas que só conferem permissões sem escopo.
  - `useUserPermissionsState` passa a expor as concessões e uma função `can(code, alvo)`:
    - sem escopo, concede;
    - com escopo e sem alvo, concede, porque o servidor limita o resultado (por exemplo, "Convidar colaborador");
    - com escopo e com alvo (`propertyId` e `sectorId`), concede só dentro do alcance do vínculo da própria pessoa;
    - com escopo e sem o vínculo da própria pessoa (a leitura falhou), não concede, com ou sem alvo (DEC-016, q6).
  - O vínculo da própria pessoa vem de `getMyProfile` (`GET /users/me`), já chamado em `services/auth/access-stage.js:37-47` e hoje descartado. O hook só o busca quando alguma concessão tem escopo. Se a leitura do vínculo falhar, as concessões com escopo não valem para nenhuma ação, com ou sem alvo, as concessões sem escopo continuam valendo, e o hook expõe o erro para a tela mostrar o estado de erro. Se a leitura das permissões falhar, nenhuma ação protegida é concedida (FR-022). Confirmado por Eduardo Kipper em 2026-11-25 (DEC-016, q6).
  - Telas que passam a conferir: "Enviar arquivo" (`files.files.create`); a edição do setor na propriedade (hoje sem checagem prévia); reenviar e cancelar convite (o 403 passa a mostrar o aviso de sem permissão); "Cadastrar cargo", que passa a exigir as mesmas permissões do formulário; e as ações dos detalhes de propriedade, setor na propriedade e usuário, que passam o alvo.
  - As telas de Usuários passam a mostrar o estado de erro, e não "sem acesso", quando as permissões não carregam (FR-022).
  - Vínculos: a falha de `hasSingleAdmin` vira estado de erro (FR-021), com o desenho da UX/UI.
- **Motivo**: muda o mínimo (constituição, IX) e mantém o servidor como quem decide (VIII). As concessões com escopo de permissões que não aceitam escopo não existem, porque a concessão é recusada (FR-008); por isso, o aplicativo não precisa conhecer o catálogo.
- **Alternativas descartadas**: contexto global de permissões, que reorganizaria as telas junto com a regra (IX); cópia no aplicativo da tabela de escopos aceitos, que divergiria do catálogo.

## D12. Testes

- **Decisão**: os três perfis da spec (escopo `property`, escopo `sector` e sem escopo), mais o perfil com escopo e sem vínculo, em cada operação alterada, conforme a tabela de [casos de teste](contracts/casos-de-teste-do-escopo.md). Os testes de contrato seguem o modelo de `services/users-api/tests/contract/test_transfer_contract.py` (`FakeResolver` com tokens por escopo e `user_id`).
- **Testes atuais que mudam** (hoje afirmam a recusa da permissão com escopo, ou o candidato com escopo em qualquer propriedade):
  - `users-api`:
    - `contract/test_user_queries_contract.py:388-395` e `:647-652`;
    - `contract/test_user_links_contract.py:236`;
    - `contract/test_sector_links_contract.py:225-242`;
    - `contract/test_invitation_contract.py:309-317`;
    - `contract/test_invitation_management_contract.py:378`, `:502` e `:722`;
    - `contract/test_property_manager_candidates_contract.py:253-256`;
    - `unit/test_RegisterPermissionCatalog.py:132-138`.
  - `org-api`:
    - `unit/test_Principal.py:71-77`;
    - `unit/test_PropertyFormService.py:26-28` e `:76-81`;
    - `contract/test_authorization_responses_contract.py:210-214`;
    - `unit/test_RegisterPermissionCatalog.py:38-42`.
  - Aplicativo: `services/__tests__/permissions-service.api.test.js:56-77` e `:91-100`.
- **Atenção nos fakes**: nos `FakeResolver` de `test_user_links_contract.py` e `test_sector_links_contract.py`, o token `com-escopo` não tem `user_id`; em `test_invitation_contract.py`, o `user-gestor` não está na carga. Com a regra nova, os três caem em "sem vínculo" (403). Os testes precisam de um usuário com vínculo para o caso permitido.

## D13. Onde a regra fica registrada

- **Decisão** (Eduardo Kipper, 2026-11-24): revisão do ADR-007, com a seção "Avaliação do escopo nas operações", feita neste PR. Os contratos de Usuários e de Estrutura Organizacional citam a seção.
- **Alternativa descartada**: ADR novo, que dividiria a regra do escopo em dois documentos.
