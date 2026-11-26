# Casos de teste do escopo

**Spec**: [spec.md](../spec.md) | **Plano**: [plan.md](../plan.md)

Esta tabela não substitui os contratos oficiais nem o ADR-007. A regra está na seção "Avaliação do escopo nas operações" do [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), no [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) e no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml). Aqui ficam só os casos que os testes de cada serviço e do aplicativo cobrem, com a mesma carga de dados. As linhas de `countSectorUserLinks`, `listPropertyJobTitles`, `getPropertyFormOptions` e `listPropertyManagers` sem `propertyId` e as duas de falha no aplicativo foram acrescentadas ou corrigidas pela decisão DEC-016 do Suricato (q3, q5 e q6), em 2026-11-25.

## Carga comum

| Identificador | O que é |
| --- | --- |
| `property-1` | Propriedade de quem consulta |
| `property-2` | Outra propriedade |
| `sector-reception` | Setor presente nas duas propriedades (ADR-017) |
| `sector-kitchen` | Outro setor, só em `property-1` |
| `user-p1-recepcao` | Usuário ativo em `property-1` / `sector-reception` |
| `user-p1-cozinha` | Usuário ativo em `property-1` / `sector-kitchen` |
| `user-p2-recepcao` | Usuário ativo em `property-2` / `sector-reception` |
| `user-inativo` | Usuário inativo, sem vínculo |

## Perfis de quem consulta

| Perfil | Concessão | Vínculo oficial |
| --- | --- | --- |
| **SE** | Permissão sem escopo | Qualquer |
| **PR** | Permissão só com `property` | `property-1` / `sector-reception` |
| **ST** | Permissão só com `sector` (quando a permissão aceita) | `property-1` / `sector-reception` |
| **SV** | Permissão só com escopo | Nenhum |
| **AM** | A mesma permissão com escopo num perfil e sem escopo em outro | `property-1` / `sector-reception` |

**AM** sempre tem o mesmo resultado de **SE**: a concessão sem escopo prevalece.

## Usuários (`users-api`)

| Operação e alvo | SE | PR | ST | SV |
| --- | --- | --- | --- | --- |
| `listUsers`, sem filtros | Todos, menos o inativo | `user-p1-recepcao` e `user-p1-cozinha`; total 2 | `user-p1-recepcao`; total 1 | 403 |
| `listUsers`, `status=inactive` | `user-inativo` | Lista vazia | Lista vazia | 403 |
| `listUsers`, `propertyId=property-2` | `user-p2-recepcao` | Lista vazia | Lista vazia | 403 |
| `getUser` `user-p1-cozinha` | 200 | 200 | 403 | 403 |
| `getUser` `user-p2-recepcao` | 200 | 403 | 403 | 403 |
| `getUser` `user-inativo` | 200 | 403 | 403 | 403 |
| `getUser` identificador inexistente | 404 | 403 | 403 | 403 |
| `inviteUser` para `property-2` | 201 | 403 | 403 | 403 |
| `inviteUser` para `property-1` / `sector-kitchen`, cargo inferior | 201 | 201 | 403 | 403 |
| `inviteUser` para `property-1` / `sector-reception`, cargo não inferior | 201 | 403 | 403 | 403 |
| `listInvitations` | Convites próprios | Convites próprios no alcance | Convites próprios no alcance | 403 |
| `listPropertyUserLinks` `property-1` | 200 | 200 | não se aplica | 403 |
| `listPropertyUserLinks` `property-2` | 200 | 403 | não se aplica | 403 |
| `countPropertyUserLinks` `property-1` e `property-2` | 200 | 403, sem contagem parcial | não se aplica | 403 |
| `countSectorUserLinks` com pares só de `property-1` | 200 | 200 | não se aplica | 403 |
| `countSectorUserLinks` com pares de `property-1` e `property-2` | 200 | 403, sem contagem parcial | não se aplica | 403 |
| `listPropertyJobTitles` `property-1` | 200 | 200 | não se aplica | 403 |
| `listPropertyJobTitles` `property-1` e `property-2` | 200 | 403, sem resultado parcial | não se aplica | 403 |
| `listPropertyManagerCandidates`, sem `propertyId` | Só quem tem `structures.properties.manage` sem escopo e o `admin` | igual | igual | igual |
| `listPropertyManagerCandidates`, `propertyId=property-1` | Mais quem tem a permissão só com escopo e vínculo em `property-1` | igual | igual | igual |

Na linha dos candidatos, o perfil é o do candidato, e não o de quem consulta: a operação é interna e não exige permissão de usuário.

## Estrutura Organizacional (`org-api`)

| Operação e alvo | SE | PR | SV |
| --- | --- | --- | --- |
| `listProperties` | Todas; total coerente | Só `property-1`; total 1 | 403 |
| `getProperty` `property-1` | 200 | 200 | 403 |
| `getProperty` `property-2` | 200 | 403 | 403 |
| `getProperty` identificador inexistente | 404 | 403 | 403 |
| `listPropertyLinkedUsers` `property-1`, com `users.links.read` sem escopo | 200 | 200 | 403 |
| `getPropertyFormOptions` | 200 | 200 | 403 |
| `listPropertyManagers`, sem `propertyId` | 200 | 200, só os candidatos com `structures.properties.manage` sem escopo | 403 |
| `listPropertyManagers`, `propertyId=property-1` | 200 | 200 | 403 |
| `createProperty` com responsável que tem `structures.properties.manage` só com escopo | 400 `VALIDATION_ERROR` em `managerId` | igual | igual |
| `updateProperty` `property-1` com responsável que tem a permissão só com escopo e vínculo em `property-1` | 200 | igual | igual |
| Consulta ao `users-api` recusada com 403 | 403 com o `requiredPermission` recebido, e não 503 | igual | igual |
| `getUserOfficialLink` indisponível | Sem chamada (200 normal) | 503 | 503 |
| `listSectorHistory` e `listJobTitleHistory` (quando existirem) | 200 | 403 | 403 |
| `listPropertyHistory` `property-1` (quando existir) | 200 | 200 | 403 |

Nas linhas de `createProperty` e `updateProperty`, o perfil da coluna é o de quem faz a operação, com `structures.properties.create` ou `structures.properties.update` sem escopo. O que varia é o responsável escolhido.

## Catálogo e concessão

| Caso | Resultado |
| --- | --- |
| Catálogo registrado pelo `org-api` e pelo `users-api` | `allowedScopes` igual à tabela do [modelo de dados](../data-model.md) |
| Conceder `users.users.read` com `property` a um perfil | Aceito |
| Conceder `structures.sectors.read` com `property` | 400 `VALIDATION_ERROR` (FR-008) |
| `files-api`, `files.files.create` com escopo | 403 (sem mudança, FR-010) |

## Aplicativo

| Situação | Resultado esperado |
| --- | --- |
| Sem `files.files.create` | "Enviar arquivo" não aparece, e nenhuma requisição de criação é feita |
| `structures.properties.update` sem escopo | Ações do detalhe de qualquer propriedade aparecem |
| Ação de propriedade com a concessão só com escopo, propriedade fora do alcance | A ação não aparece |
| `users.invitations.create` só com escopo, sem alvo | "Convidar colaborador" aparece; o servidor trava os campos |
| Falha ao ler as permissões | Nenhuma ação protegida aparece, e a tela mostra o estado de erro (FR-022) |
| Falha ao ler o próprio vínculo, com concessões com e sem escopo | As ações das concessões com escopo não aparecem, com ou sem alvo; as das concessões sem escopo aparecem; a tela mostra o estado de erro (DEC-016, q6) |
| 403 do servidor depois de a ação aparecer | Aviso "Sem permissão para esta ação" |
| Falha da consulta do aviso de administrador único | Estado de erro em Vínculos |
