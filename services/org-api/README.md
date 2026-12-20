# org-api — Estrutura Organizacional

Serviço de Estrutura Organizacional do SURA. Nesta versão, ele implementa:

- o cadastro e a manutenção de propriedades da [TASK-ORG-008](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md), conforme a [FEAT-ORG-001](https://github.com/SURA-Team/docs-sura/blob/main/docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- o cadastro, o detalhe, a edição, a listagem e a inativação de setores da [TASK-ORG-009](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md), conforme a [FEAT-ORG-003](https://github.com/SURA-Team/docs-sura/blob/main/docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md).
- o catálogo de cargos em rota própria da [TASK-ORG-004](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-004-catalogo-de-cargos-em-rota-propria.md), conforme o [ADR-020](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- a lista de cargos do setor da [TASK-ORG-010](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md), conforme a [FEAT-ORG-004](https://github.com/SURA-Team/docs-sura/blob/main/docs/03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md);
- a foto da propriedade por `photoFileId` da [TASK-ORG-001](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-001-foto-da-propriedade-por-filed.md), conforme o [ADR-015](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), e o vínculo dela no Serviço de Arquivos da [TASK-ORG-022](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-022-vincular-foto-da-propriedade-no-servico-de-arquivos.md);
- as opções do formulário de propriedade, a busca de responsáveis e o registro do catálogo de permissões da [TASK-ORG-020](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md).

As rotas seguem o [contrato OpenAPI de Estrutura Organizacional](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml).

## Rotas

| Operação | Rota |
| --- | --- |
| `listProperties` | `GET /api/v1/properties` |
| `createProperty` | `POST /api/v1/properties` |
| `getPropertyFormOptions` | `GET /api/v1/properties/form-options` |
| `listPropertyManagers` | `GET /api/v1/properties/managers` |
| `getProperty` | `GET /api/v1/properties/{id}` |
| `updateProperty` | `PUT /api/v1/properties/{id}` |
| `inactivateProperty` | `POST /api/v1/properties/{id}/inactivate` |
| `getPropertyInactivationImpact` | `GET /api/v1/properties/{id}/inactivation-impact` |
| `activateProperty` | `POST /api/v1/properties/{id}/activate` |
| `listPropertyLinkedUsers` | `GET /api/v1/properties/{id}/linked-users` |
| `listPropertyHistory` | `GET /api/v1/properties/{id}/history` |
| `listPropertySectorHistory` | `GET /api/v1/properties/{id}/sectors/{sectorId}/history` |
| `exportPropertySectorHistory` | `GET /api/v1/properties/{id}/sectors/{sectorId}/history/export` |
| `checkUserPropertyManagerChange` | `POST /api/v1/property-managers/user-changes/check` (consumo interno do Serviço de Usuários) |
| `applyUserPropertyManagerChange` | `PUT /api/v1/property-managers/user-changes/{operationId}` (consumo interno do Serviço de Usuários) |
| `resolveOrganizationalManager` | `GET /api/v1/organizational-managers/resolve` (consumo interno do Serviço de Gerenciamento de Tarefas) |
| `getOrganizationalManagerUnits` | `GET /api/v1/organizational-managers/managed-units` (consumo interno do Serviço de Gerenciamento de Tarefas, SPEC-038) |
| `getUnitManagers` | `GET /api/v1/unit-managers` (consumo interno do Serviço de Arquivos, SPEC-002) |
| `getUserManagedUnits` | `GET /api/v1/managed-units/{userId}` (consumo interno do Serviço de Arquivos, SPEC-002) |
| `listPropertyDirectory` | `GET /api/v1/properties/directory` (consumo interno do Serviço de Arquivos, SPEC-002) |
| `listJobTitles` | `GET /api/v1/job-titles` |
| `createJobTitle` | `POST /api/v1/job-titles` |
| `getJobTitle` | `GET /api/v1/job-titles/{id}` |
| `getJobTitleAncestors` | `GET /api/v1/job-titles/{id}/ancestors` (consumo interno do Serviço de Usuários) |
| `updateJobTitle` | `PUT /api/v1/job-titles/{id}` |
| `deleteJobTitle` | `DELETE /api/v1/job-titles/{id}` |
| `activateJobTitle` | `POST /api/v1/job-titles/{id}/activate` |
| `inactivateJobTitle` | `POST /api/v1/job-titles/{id}/inactivate` |
| `getJobTitleInactivationImpact` | `GET /api/v1/job-titles/{id}/inactivation-impact` |
| `listJobTitleHistory` | `GET /api/v1/job-titles/{id}/history` |
| `listSectors` | `GET /api/v1/sectors` |
| `createSector` | `POST /api/v1/sectors` |
| `getSector` | `GET /api/v1/sectors/{id}` |
| `updateSector` | `PUT /api/v1/sectors/{id}` |
| `inactivateSector` | `POST /api/v1/sectors/{id}/inactivate` |
| `getSectorInactivationImpact` | `GET /api/v1/sectors/{id}/inactivation-impact` |
| `activateSector` | `POST /api/v1/sectors/{id}/activate` |
| `listSectorHistory` | `GET /api/v1/sectors/{id}/history` |
| `getSectorJobTitles` | `GET /api/v1/sectors/{id}/job-titles` |
| `listSectorPropertyManagement` | `GET /api/v1/sectors/{id}/property-management` |
| `replaceSectorJobTitles` | `PUT /api/v1/sectors/{id}/job-titles` |
| `getSectorJobTitlesRemovalImpact` | `GET /api/v1/sectors/{id}/job-titles/removal-impact?jobTitleId=` (repetido, até 100) |
| `exportSectorsReport` | `GET /api/v1/sectors/report` |
| `getPropertyTypeSectors` | `GET /api/v1/property-types/{type}/sectors` |
| `replacePropertyTypeSectors` | `PUT /api/v1/property-types/{type}/sectors` |
| `getPropertyTypeSectorsRemovalImpact` | `GET /api/v1/property-types/{type}/sectors/removal-impact?sectorId=` (repetido, até 100) |
| Health check | `GET /health` |

O tipo da propriedade (`type`) é informado só no cadastro. A edição usa o `PropertyUpdateInput` do contrato, sem `type`, e responde HTTP 400 com `VALIDATION_ERROR` no campo `type` quando ele é enviado, porque o [ADR-017](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) torna o tipo imutável.

### Busca e filtros das listagens

As três listagens (`/properties`, `/sectors` e `/job-titles`) seguem a mesma regra da TASK-ORG-011 e da FEAT-ORG-007:

- **Situação:** sem `status`, os registros inativos não são devolvidos (propriedades: só `active` e `implementation`); com `status=inactive`, só os inativos aparecem (`RN-ORG-167` a `RN-ORG-170`).
- **Ordenação:** `sortBy` aceita `name` (padrão) ou `createdAt`, e `sortOrder` aceita `asc` (padrão) ou `desc`.
- **Paginação:** `pageSize` vai até 100. A resposta informa `page`, `pageSize`, `totalItems` e `totalPages`, e uma página além da última devolve a última, com o número dela.
- **Parâmetro desconhecido ou valor inválido:** HTTP 400 com `VALIDATION_ERROR` (ADR-011).

Em `/properties`, `search` procura o nome ou o CNPJ, sem diferenciar maiúsculas, acentos e máscara: `46.905.193/0001-20` e `46905193000120` encontram a mesma propriedade. Um texto com letras não é tratado como CNPJ. Os filtros são `type` (`hotel` ou `headquarters`) e `region`. O vocabulário de `region` está PENDENTE no contrato; o serviço aceita as cinco regiões do IBGE em inglês (`north`, `northeast`, `center_west`, `southeast` e `south`), como a resposta as devolve, e uma região desconhecida não encontra nenhuma propriedade. A busca por nome compara com a coluna `normalized_name`, calculada na gravação (migration `20261015_org011a`), porque o PostgreSQL sem extensão não ignora acentos.

## Catálogo de cargos

O catálogo é único em todo o SURA: o cargo não pertence a um setor, e os setores o escolhem no catálogo. O termo `role` fica reservado ao papel de autorização, e o cargo usa `jobTitle` (ADR-020). Por isso `GET /roles` não existe e responde HTTP 404.

- **Cadastro e edição:** o corpo (`JobTitleInput`) tem só `name` e `description`. `code` e `status` são recusados com HTTP 400 em `VALIDATION_ERROR`, porque o código é gerado pelo sistema e a situação muda por rotas próprias. O cargo nasce ativo.
- **Nome único:** o nome é único em todo o catálogo, sem diferenciar caixa, acentos nem espaços repetidos. Nome repetido responde HTTP 409 com `JOB_TITLE_ALREADY_EXISTS`. A unicidade também vale no banco (coluna `name_key`), o que cobre cadastros simultâneos.
- **Código:** `CAR-NNNN`, gerado por uma `SEQUENCE` do PostgreSQL (`job_titles_code_seq`). Um número consumido nunca volta, mesmo que o cadastro falhe, e um nome repetido recusado antes de gravar não gasta número. Sem PostgreSQL (backend em memória), um contador do processo faz esse papel.
- **Listagem:** paginada por `page` e `pageSize` (até 100), com `search` por trecho do nome sem diferenciar caixa, `sortBy` (`name` ou `createdAt`, padrão `name`), `sortOrder` (`asc` ou `desc`) e `status`. Sem `status`, os cargos inativos não aparecem; com `status=inactive`, só eles aparecem. Parâmetro desconhecido ou inválido responde HTTP 400.
- **Situação:** ativar um cargo ativo e inativar um inativo respondem HTTP 409 (`JOB_TITLE_ALREADY_ACTIVE` e `JOB_TITLE_ALREADY_INACTIVE`). Os bloqueios da inativação estão em [Bloqueios e efeitos da inativação e da retirada](#bloqueios-e-efeitos-da-inativação-e-da-retirada).
- **Exclusão:** HTTP 204 sem corpo, só para cargo que nunca entrou em uso. Um cargo que consta da lista de algum setor ou que tem ocupantes responde HTTP 409 com `JOB_TITLE_IN_USE`, `details.sectorsCount` e `details.linkedUsersCount`, e a saída é retirá-lo das listas ou inativá-lo.

Permissões (ADR-007): `structures.jobTitles.read` para consultar, `structures.jobTitles.create` para cadastrar, `structures.jobTitles.update` para editar, ativar e inativar, e `structures.jobTitles.delete` para excluir. Sem a permissão, a resposta é HTTP 403 com `details.requiredPermission`.

### Árvore de cargos

Pela [TASK-USER-017](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-017-transferir-usuario.md), o cargo guarda o cargo superior (`parent_job_title_id`, nulo no topo; migration `20261023_user017b`), conforme o ADR-030. O cargo novo nasce no topo e a edição não muda o superior. `GET /job-titles/{id}/ancestors` (`getJobTitleAncestors`) devolve `jobTitleId` e `ancestors`, do superior imediato ao topo, sem o próprio cargo, cada um como `JobTitle` com `parentJobTitleId`; os superiores inativos entram com a situação. Exige `structures.jobTitles.read` sem escopo; cargo inexistente responde 404 `JOB_TITLE_NOT_FOUND`. É consumida pelo Serviço de Usuários nas travas da transferência, repassando o Bearer de quem chama. Um ciclo na árvore interrompe a cadeia.

Pela [TASK-ORG-057](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-057-arvore-de-cargos.md):

- **Definir o superior:** `PUT /job-titles/{id}/parent` (`updateJobTitleParent`), com corpo `{"parentJobTitleId": "<id>"}` ou `{"parentJobTitleId": null}` para o topo; o campo é obrigatório. Superior inexistente, inativo ou igual ao próprio cargo responde HTTP 400 `VALIDATION_ERROR` com `details.field` igual a `parentJobTitleId`; superior que está abaixo do cargo responde HTTP 409 `JOB_TITLE_HIERARCHY_CYCLE`, sem alterar a árvore. Exige `structures.jobTitles.update` e gera o evento `JobTitleParentUpdated`, com o superior anterior e o novo. Nome, descrição, situação, vínculos e perfis não mudam. A conferência do ciclo e a gravação acontecem na mesma transação, sob uma trava de transação do PostgreSQL (`pg_advisory_xact_lock`), para que duas definições simultâneas não formem ciclo.
- **`parentJobTitleId`:** sai em todo `JobTitle` (detalhe, listagem, cargos do setor e cadeia de superiores), com `null` no topo.
- **Filtro `descendantOf`:** `GET /job-titles?descendantOf=<id>` devolve os cargos abaixo do informado, em qualquer nível, sem ele; cargo inexistente ou sem inferiores devolve página vazia. Combina-se com os demais filtros, e o total corresponde ao resultado filtrado.
- **Inativação e exclusão:** os cargos inferiores não impedem (ADR-052). Cada cargo diretamente abaixo, ativo ou inativo, passa ao superior do cargo removido, ou ao topo, na mesma transação e sob a trava da árvore; os eventos `JobTitleInactivated` e `JobTitleDeleted` trazem os religados em `relinkedJobTitleIds` e o novo superior em `inheritedParentJobTitleId` (SPEC-010, D7 e D13).

## Setores

O nome do setor é único sem diferenciar maiúsculas, acentos e espaços repetidos; um nome já usado responde HTTP 409 com `SECTOR_ALREADY_EXISTS`, no cadastro e na edição. A listagem segue a regra de situação, ordenação e paginação descrita em "Busca e filtros das listagens". `search` procura o nome sem diferenciar maiúsculas e acentos, `type` filtra pelo tipo do setor, e `presence` (`hotels` ou `headquarters`) devolve os setores vinculados ao tipo de propriedade correspondente, lidos de `PUT /property-types/{type}/sectors` (ADR-017). Os três se combinam.

O detalhe, a edição, a inativação e a reativação devolvem o header `ETag` com a versão do setor, no formato `"v<versão>"`. A versão começa em 1 e sobe a cada escrita. A edição, a inativação e a reativação exigem essa versão em `If-Match` ([ADR-017](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md)):

- sem `If-Match`, HTTP 428 com `PRECONDITION_REQUIRED`;
- com versão diferente da atual, ou fora do formato, HTTP 412 com `PRECONDITION_FAILED`. No PostgreSQL, a linha do setor fica bloqueada durante a gravação, para que duas escritas a partir da mesma versão não passem juntas.

A edição usa o `SectorUpdateInput` (`name` e `type`) e exige `structures.sectors.update`. A inativação exige a mesma permissão e responde HTTP 409 com `SECTOR_ALREADY_INACTIVE` para setor já inativo e com `SECTOR_HAS_LINKED_USERS` enquanto o setor estiver em algum tipo de propriedade (`RN-ORG-61`), com os tipos em `details.propertyTypes`. Usuários, convites e responsabilidades não são impedimentos próprios (ADR-052). A conferência roda uma vez, dentro da gravação e com o setor bloqueado contra o vínculo por tipo simultâneo: no PostgreSQL, na transação da gravação, com a linha do setor bloqueada; no backend em memória, sob a trava que o repositório de setores divide com o dos setores por tipo. A inativação esvazia a lista de cargos do setor e sobe a versão dela, sem alterar os cargos do catálogo nem as listas dos demais setores; a quantidade retirada vai em `removedJobTitlesCount` do evento `SectorInactivated` (SPEC-010, D8). O tipo editável, o 409 para setor já inativo e a permissão da inativação seguem o desenho provisório do contrato.

## Reativação de setor e de propriedade

`POST /sectors/{id}/activate` e `POST /properties/{id}/activate` ([TASK-ORG-023](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-023-reativar-setor-e-propriedade.md)) seguem o contrato da TASK-DOC-047, ainda em revisão no [docs-sura#175](https://github.com/SURA-Team/docs-sura/pull/175). As duas exigem a permissão de edição do recurso (`structures.sectors.update` e `structures.properties.update`) e o `If-Match` com a versão atual, como a inativação (428 sem ele, 412 com versão diferente), e devolvem o recurso com o novo `ETag`. Como na edição, o corpo inválido (400), a permissão (403) e o recurso inexistente (404) respondem antes da comparação de versão (412), e a situação (409) é conferida por último.

- **Setor:** sem corpo. Volta a `active`; o setor ativo responde HTTP 409 com `SECTOR_ALREADY_ACTIVE`. Nada mais muda: a inativação exige o setor fora de todo tipo de propriedade, e a reativação não o devolve a nenhum tipo (`RN-ORG-71`), então `presence` volta vazia e `propertiesCount` zero.
- **Propriedade:** o corpo (`PropertyActivateInput`) traz só `managerId`, obrigatório e com as validações do cadastro (`RN-ORG-31`); sem ele, vazio ou com outro campo, a resposta é HTTP 400 com `VALIDATION_ERROR` (ADR-011). A propriedade volta sempre a `active`, mesmo que tenha sido inativada em `implementation`, com o responsável informado. A inativação (`inactivateProperty`) encerra o responsável (`RN-ORG-21`): a propriedade inativa sai sem `managerId` no detalhe, na listagem e na resposta da inativação, e o encerramento fica no evento `PropertyInactivated`, em `metadata.endedResponsibility` (usuário, escopo `property`, propriedade, data de encerramento e origem `inactivateProperty`, `RN-ORG-23`). Não há migração: a coluna `manager_id` já aceita nulo, e propriedades inativadas antes desta versão mantêm o responsável gravado até a reativação.
- **Conferência do responsável:** o cadastro, a edição que troca o responsável e a reativação conferem o `managerId` em `listPropertyManagerCandidates` do Serviço de Usuários (é candidato o usuário `active` com `structures.properties.manage`), pelo mesmo cliente de `GET /properties/managers`: timeout, uma retentativa e o circuit breaker do Serviço de Usuários, sem cache. A operação não busca por identificador, então o `org-api` pede a lista sem `query` com `limit=50` e procura o `managerId` nela. Quem não é candidato recebe HTTP 400 `VALIDATION_ERROR` em `details.field: managerId`, porque o contrato de Estrutura não tem código próprio. Com o Serviço de Usuários fora do ar, ou com a lista cheia (50) sem o `managerId`, a resposta é HTTP 503 `SERVICE_UNAVAILABLE`, e nada é gravado. A edição que mantém o responsável não consulta o Serviço de Usuários. A propriedade `active` ou em `implementation` responde HTTP 409 com `PROPERTY_NOT_INACTIVE`. Os demais dados do cadastro ficam como estavam; vínculos, responsabilidades e convites encerrados na inativação não voltam (`RN-ORG-27` a `RN-ORG-29`).

`presence` e `propertiesCount` não são gravados no setor: são calculados a cada resposta a partir dos vínculos de setores por tipo (ADR-017, TASK-ORG-015). `presence` lista `hotels` e `headquarters` conforme os tipos aos quais o setor está vinculado, e `propertiesCount` soma as propriedades não inativas desses tipos. Na listagem, os vínculos são lidos uma vez por página (uma consulta por tipo de propriedade, nenhuma por setor), e a contagem por tipo roda no máximo uma vez por página, só quando algum setor da página está vinculado.

- **Código:** `SET-NNNN`, gerado por uma `SEQUENCE` do PostgreSQL (`sectors_code_seq`) e devolvido em `code` em toda resposta que traz o setor ([TASK-ORG-019](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-019-gerar-codigo-interno-do-setor.md)). É único, não muda na edição nem na inativação e nunca é reutilizado; acima de 9999 a numeração continua com mais dígitos (`RN-ORG-66`). O número só é consumido depois das recusas do cadastro, e um número consumido nunca volta, mesmo que a gravação falhe. `code` na entrada do cadastro ou da edição responde HTTP 400, como qualquer campo desconhecido. A migration `20261022_org019a` numera os setores já cadastrados na ordem de cadastro, com a mesma sequence. Sem PostgreSQL (backend em memória), um contador do processo faz esse papel.

`GET /sectors/form-options` devolve os tipos de setor, com rótulo e valor, e nenhum cargo: os cargos têm rota própria, `GET /job-titles` (ADR-020). Exige `structures.sectors.read`.

## Cadastro de propriedades

Ajustado pela [TASK-ORG-014](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md):

- **Campos obrigatórios:** `managerId` e `status` são obrigatórios em `POST /properties`, além do tipo, nome, CNPJ e endereço (`RN-ORG-198`). Faltando um deles, a resposta é HTTP 400 em `VALIDATION_ERROR`.
- **Situação no cadastro:** só `active` e `implementation`. `status=inactive` responde HTTP 400 em `VALIDATION_ERROR`, qualquer que seja a permissão (`RN-ORG-199`).
- **Código:** `PRO-NNNN`, gerado por uma `SEQUENCE` do PostgreSQL (`properties_code_seq`) e devolvido em `code` em toda resposta que traz a propriedade. É único, não muda na edição nem na inativação e nunca é reutilizado; acima de 9999 a numeração continua com mais dígitos (`RN-ORG-02`). `code` na entrada do cadastro ou da edição responde HTTP 400. A migration `20261018_org014a` numera as propriedades já cadastradas na ordem de cadastro, com a mesma sequence. Sem PostgreSQL (backend em memória), um contador do processo faz esse papel.

## Conformidade com o contrato de Propriedades

Ajustado pela [TASK-ORG-056](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-056-conformidade-do-org-api-com-o-contrato-de-propriedades.md):

- **`sectors`:** o detalhe e as demais respostas de uma propriedade (cadastro, edição, inativação e reativação) trazem `sectors`, os setores do tipo da propriedade como `SectorRef` (`id` e `name`), na mesma lista e ordem de `GET /property-types/{type}/sectors`, inclusive o setor vinculado que ficou inativo (ADR-017). A listagem não traz `sectors`, como o schema `Property` permite.
- **`managerName`:** o detalhe e as demais respostas de uma propriedade com `managerId` trazem o nome do responsável, tirado da mesma lista da conferência do responsável: `listPropertyManagerCandidates` sem `query`, com `limit=50`, procurando o `managerId`. A escrita que já consultou a lista a reaproveita, sem segunda chamada. O nome fica ausente quando o responsável não está entre os 50 primeiros candidatos, quando deixou de ser candidato (por exemplo, bloqueado ou sem `structures.properties.manage`) e quando o Serviço de Usuários não responde; a propriedade é devolvida mesmo assim. A listagem não traz `managerName`. PENDENTE: o contrato de Usuários não tem consulta de usuário por identificador para este serviço.
- **`collaboratorsCount`:** o detalhe e a listagem sempre trazem o campo: 0 para a propriedade sem colaboradores e `null` sem resposta do Serviço de Usuários (SPEC-011).
- **`managerId` obrigatório na edição:** `PUT /properties/{id}` sem `managerId`, com `null` ou vazio responde HTTP 400 com `VALIDATION_ERROR` em `details.field: managerId`, como o `PropertyUpdateInput` do contrato, sem alterar a propriedade. A exceção é a propriedade inativa, que fica sem responsável (`RN-ORG-21`): nela, `managerId` ausente ou `null` é aceito, por decisão de Eduardo Kipper de 2026-11-05 (vazio continua recusado). Um `managerId` informado na propriedade inativa responde HTTP 400 com `VALIDATION_ERROR` em `details.field: managerId`, sem consultar o Serviço de Usuários nem alterar a propriedade: para definir um responsável, a propriedade é reativada (`activateProperty`), por decisão de Eduardo Kipper de 2026-11-06.
- **Colaboradores vinculados:** `GET /properties/{id}/linked-users` (`listPropertyLinkedUsers`) exige `structures.properties.read` e aceita só `page` e `pageSize` (até 100, padrão 20). A fonte é `GET /users/links` (`listPropertyUserLinks`, ADR-016), que define quem é colaborador, a ordem e a paginação; a página vem como o Serviço de Usuários a devolve, sem cache, porque os itens trazem o e-mail. O setor de cada item (`sector`) vem do cadastro de setores. `name` fica ausente para quem não concluiu o autocadastro. `email` só existe no item para quem tem `users.personalData.read` sem escopo; sem ela, o campo não existe no objeto. O item não tem `cpf`: por decisão de Eduardo Kipper de 2026-11-05, o campo sai do `LinkedUser`, porque o `UserLink` de `listPropertyUserLinks` não traz o CPF. Propriedade inexistente responde HTTP 404 `PROPERTY_NOT_FOUND` sem consultar o Serviço de Usuários; Serviço de Usuários fora do ar, ou um vínculo com setor que este serviço não conhece, responde HTTP 503 `SERVICE_UNAVAILABLE`.

## Opções do formulário e responsáveis de propriedade

Pela [TASK-ORG-020](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md), as duas rotas atendem o cadastro e a edição de propriedade. Ambas exigem `structures.properties.read` (sem ela, HTTP 403), respondem HTTP 400 com `VALIDATION_ERROR` a parâmetro desconhecido e são declaradas antes de `/properties/{id}`, para que `form-options` e `managers` não sejam lidos como identificador.

- **`GET /properties/form-options`:** devolve `types` (`hotel` "Hotel" e `headquarters` "Sede"), `statuses` (só `active` "Ativa" e `implementation` "Em implantação", as situações aceitas no cadastro) e `states` (as 27 UFs, com a sigla em `value` e o rótulo "PR — Paraná"). Não consulta outro serviço. Os valores ficam em `domain/property_form_options.py`.
- **`GET /properties/managers`:** repassa `query` e `limit` a `listPropertyManagerCandidates` (`GET /users/property-manager-candidates`) do Serviço de Usuários e devolve os itens recebidos, na mesma ordem, no formato `Manager`. Quem pode ser responsável (usuários ativos com `structures.properties.manage`, inclusive quem tem o `admin`), a busca no nome e no e-mail e a ordenação por nome são do Serviço de Usuários. `limit` vai de 1 a 50, com padrão 8; fora disso, ou não inteiro, HTTP 400 sem chamar o Serviço de Usuários. `query` aceita até 254 caracteres, o mesmo limite do Serviço de Usuários, para que um texto maior seja recusado com 400, e não chegue como indisponibilidade. A chamada não leva o access token de quem chama, porque a operação não exige credencial de usuário. Sem resposta do Serviço de Usuários (rede, timeout, circuito aberto, erro ou resposta fora do contrato), HTTP 503 com `SERVICE_UNAVAILABLE`.

A permissão `structures.properties.manage` consta do catálogo do serviço (`domain/permissions.py`), mas não autoriza nenhuma operação: só marca quem aparece na busca de responsáveis.

### Registro do catálogo de permissões

O catálogo `PERMISSION_CATALOG` é registrado no Serviço de Usuários pelo comando de implantação abaixo (ADR-007), que envia `PUT /permission-catalogs/structures` com todas as permissões, a descrição de cada uma (`PERMISSION_DESCRIPTIONS`) e `allowedScopes: []`, porque este serviço ainda não avalia escopo. Sem esse registro, nenhuma permissão `structures.*` pode ser dada a um perfil.

```bash
USERS_API_BASE_URL=http://localhost:8020/api/v1 python -m org_api.register_permission_catalog
```

O comando é idempotente: rodar de novo devolve o mesmo `registered` e `discontinued` vazio. Ele escreve uma linha JSON no logger `org_api.permission_catalog` com `registered` e `discontinued` e termina com código de saída 1 quando o registro falha (Serviço de Usuários fora do ar, recusa ou resposta fora do contrato). Uma permissão retirada do catálogo é descontinuada no Serviço de Usuários, sai dos perfis e não volta.

No Docker Compose, o serviço `org-api-catalogo` roda o comando uma vez contra o `users-api` real, depois que ele fica saudável. A falha não impede o `org-api` de subir; confira com `docker compose logs org-api-catalogo`. A carga inicial do `users-api` (`users-api-carga`) só roda depois que o registro termina com sucesso (TASK-INFRA-019), porque ela dá `structures.properties.manage` ao perfil `gerente-de-propriedade`. Se o registro falhar, a carga não roda: corrija e suba de novo os dois, o que não duplica nada:

```bash
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml up -d org-api-catalogo users-api-carga
```

### Carga inicial local

A carga `org_api.seed_local` (TASK-INFRA-019) cria os registros que a carga do `users-api` usa nos vínculos oficiais, com os mesmos identificadores. Sem eles, o `users-api` recebe 404 ao buscar no `org-api` os nomes dos vínculos, e `listUsers` responde HTTP 503:

| Registro | Identificadores |
| --- | --- |
| Cargos | `job-title-receptionist`, `job-title-cook` |
| Setores (`operational`) | `sector-reception`, `sector-kitchen` |
| Propriedades (`hotel`, `active`) | `property-1`, `property-2` |
| Setores do tipo `hotel` | `sector-reception`, `sector-kitchen`, acrescentados ao fim da lista atual |
| Cargos de cada setor | `job-title-receptionist` em `sector-reception`, `job-title-cook` em `sector-kitchen` |

Os nomes terminam em "(carga local)", para não colidir com o que a equipe cadastra pelo aplicativo, e os códigos saem das mesmas sequências do cadastro. A carga só roda com `SURA_ENV=local`, não fica nas migrations e não duplica registros: o que já existe com o mesmo identificador fica como está, e só os vínculos que faltam são acrescentados. Um nome ou CNPJ já usado por outro registro vira aviso no log, e a carga segue com o restante. No Compose, o serviço `org-api-carga` a roda uma vez, depois que o `org-api` aplica as migrations e fica saudável. Fora do Docker:

```bash
SURA_ENV=local DATABASE_URL=postgresql+psycopg://sura_org:SENHA@localhost:5432/sura_org python -m org_api.seed_local
```

### Busca de responsáveis com o mock

No Compose, o `org-api` usa por padrão o `users-api` real (TASK-INFRA-019). Para usar o mock do Serviço de Usuários (ADR-021) pelo Toxiproxy, que devolve o exemplo de `listPropertyManagerCandidates` do contrato, defina `ORG_USERS_API_BASE_URL=http://toxiproxy:8667` no `infra/compose/.env` e recrie o `org-api`. Com o mock, os cenários de falha usam o Toxiproxy:

| Cenário | Como provocar |
| --- | --- |
| Sucesso | O mock devolve o exemplo do contrato |
| Indisponibilidade | `docker compose -f infra/compose/docker-compose.yml exec toxiproxy /toxiproxy-cli toggle mock-usuarios` (repita para religar) |
| Sem resposta no timeout | `docker compose -f infra/compose/docker-compose.yml exec toxiproxy /toxiproxy-cli toxic add -t latency -a latency=5000 mock-usuarios` (retire com `toxic remove -n latency_downstream mock-usuarios`) |
| Lista vazia | O contrato de Usuários não tem exemplo de lista vazia, e o Prism não a devolve. O caso é coberto pelos testes de contrato, com o Serviço de Usuários simulado |

## Controle otimista de concorrência

A propriedade tem uma versão inteira, que começa em 1 e sobe a cada escrita (edição, inativação e reativação). `GET`, `PUT`, `POST .../inactivate` e `POST .../activate` de `/api/v1/properties/{id}` devolvem o header `ETag` com essa versão, no formato `"v<n>"`, como no exemplo do contrato. `PUT /properties/{id}`, `POST /properties/{id}/inactivate` e `POST /properties/{id}/activate` exigem o `If-Match` com o `ETag` lido ([ADR-017](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md)):

| Situação | Resposta |
| --- | --- |
| `If-Match` ausente | HTTP 428 com `PRECONDITION_REQUIRED` |
| `If-Match` diferente da versão atual, inventado ou fora do formato | HTTP 412 com `PRECONDITION_FAILED`, e nada é alterado |

A permissão (403), o corpo inválido (400) e a propriedade inexistente (404) respondem antes da comparação de versão. No PostgreSQL, a linha fica bloqueada durante a gravação, então duas escritas a partir da mesma versão não passam juntas: a segunda responde 412 e a primeira permanece. Cadastro e listagem não exigem `If-Match` e não mudam a versão.

### Relatório de setores em CSV

`GET /sectors/report` (TASK-ORG-003, `exportSectorsReport`) exige `structures.sectors.read` e aceita `status`, `search`, `presence` e `type`, os mesmos filtros da listagem, sem paginação: o arquivo traz todas as linhas, ordenadas por nome. O CSV segue o ADR-018: baixado direto, em UTF-8 com BOM, delimitador `;`, linhas terminadas em CRLF, valor com `;`, aspas ou quebra de linha entre aspas duplas e cabeçalhos em português (`Setor;Tipo;Presença;Propriedades;Colaboradores;Status`). O nome do arquivo é `relatorio-setores-AAAA-MM-DD.csv`. Erros de validação (400) e de permissão (403) respondem em JSON, como nas demais rotas. A montagem do arquivo está em `domain/csv_report.py`.

- **Fórmulas do Excel:** valores que começam com `=`, `+`, `-`, `@`, tabulação ou retorno de carro recebem um apóstrofo na frente para não serem executados como fórmula. É uma escolha desta entrega, sujeita à revisão.
- **Auditoria:** cada exportação gera o evento `SectorsReportExported`, da categoria Segurança (retida por 5 anos, ADR-008), com o usuário, o instante, os filtros e o número de linhas em `metadata`.
- **Colunas de contagem:** `Colaboradores` traz o mesmo `collaboratorsCount` da listagem (TASK-ORG-026, veja "Colaboradores e ranking de presença dos setores") e sai vazia quando o Serviço de Usuários não responde. `Propriedades` continua vazia enquanto o vínculo de setores a propriedade (TASK-ORG-002) não alimenta o relatório. O contrato ainda não define colunas de data ou decimal, então a formatação pt-BR dessas células existe em `csv_report.py`, mas nenhuma coluna a usa.
- **Pendência do contrato:** a autenticação do download acionado diretamente pelo navegador (sem `Authorization`) e a codificação para abertura direta no Excel continuam em aberto no contrato (`x-sura-pendencia`). A rota exige o token no cabeçalho.

## Contadores e dados agregados das telas (SPEC-011)

Os números que dependem de quem ocupa cada vínculo vêm do Serviço de Usuários (ADR-016), em nome de quem faz a requisição e sem cache. Três situações têm representações diferentes, montadas em `application/aggregates.py`: o número calculado (inclusive 0); `null`, quando o Serviço de Usuários não responde; e o campo ausente, quando ele recusa por falta de alcance (ADR-007). Nunca vira zero nem total parcial.

| Resposta | O que ganha |
| --- | --- |
| `listJobTitles` | `indicators` (cargos ativos, total, inativos e colaboradores, com a mesma busca e os mesmos filtros) e `collaboratorsCount` por item |
| `getJobTitle` | `collaboratorsCount`, `propertiesCount` e `linkedUsers`, a prévia de até três pessoas com o nome da propriedade |
| `getSectorJobTitles` | `collaboratorsCount` de cada cargo no setor |
| `listSectorPropertyManagement` | as propriedades do setor (todas as situações, com `status`, `region`, `search`, `page` e `pageSize`), cada uma com `primaryManager` e `teamCount`; a busca vale para o nome da propriedade e o do responsável principal |
| `listProperties` | `collaboratorPreviews`, até três pessoas, só nas propriedades que quem consulta pode ver |
| `getPropertyTypeSectors` | `propertiesCount` do tipo, com as inativas (DEC-067 q1); não vem do Serviço de Usuários |

## Cargos do setor

Pela [TASK-ORG-010](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md), cada setor tem uma lista de cargos escolhidos no catálogo de `GET /job-titles` (ADR-020). Um mesmo cargo pode constar da lista de vários setores, conforme o modelo decidido em 2026-10-06 na TASK-DOC-038.

- **Consulta:** `GET /sectors/{id}/job-titles` devolve `sectorId` e `jobTitles`, com o `JobTitle` completo de cada cargo, e o `ETag` da versão da lista. Um setor sem vínculo devolve a lista vazia na versão 1. Setor inexistente responde HTTP 404. Exige `structures.sectors.read`, desenho provisório do contrato.
- **Substituição:** `PUT /sectors/{id}/job-titles` troca a lista completa de uma vez, ou não muda nada. Exige o `If-Match` (428 e 412). `jobTitleIds` pode ser vazio, e repetidos são tratados como conjunto. Setor inativo responde HTTP 409 com `SECTOR_ALREADY_INACTIVE`. Cargo inexistente responde HTTP 400 em `jobTitleIds`, e cargo inativo também, mas só quando entra na lista agora (`RN-ORG-98`): o cargo inativado depois de entrar na lista pode continuar nela (`RN-ORG-99`), para a lista seguir editável. Essa leitura foi confirmada por Eduardo Kipper em 2026-10-21; o contrato ainda fala só em "cargo inativo". Exige `structures.sectorJobTitles.update`, o nome de três partes da TASK-DOC-045. A alteração emite `SectorJobTitlesReplaced`.
- **Banco:** tabelas `sector_job_titles` e `sector_job_title_versions` (migration `20261020_org010a`), com chaves estrangeiras para `sectors` e `job_titles`. A gravação bloqueia o setor e os cargos para leitura e confere de novo, na mesma transação, que estão ativos.
- **Detalhe do setor:** `getSector` não traz os cargos. O schema `Sector` do contrato não tem `jobTitles` desde a TASK-DOC-043, e os cargos do setor são consultados só em `getSectorJobTitles`.

## Setores por tipo de propriedade

Pelo ADR-017, os setores são vinculados ao **tipo** de propriedade (`hotel` e `headquarters`), e não a cada propriedade: toda propriedade de um tipo tem os setores desse tipo. `PUT /properties/{id}/sectors` não existe.

- **Consulta:** `GET /property-types/{type}/sectors` devolve a lista, com o nome dos setores, e o `ETag` da versão da lista. Um tipo sem vínculo devolve a lista vazia na versão 1. A lista mostra também o setor vinculado que ficou inativo; reenviá-la com ele responde HTTP 400.
- **Substituição:** `PUT /property-types/{type}/sectors` troca a lista completa de uma vez, ou não muda nada. Exige o `If-Match` (428 e 412, como acima). `sectorIds` pode ser vazio, e repetidos são tratados como conjunto, sem erro. Só setores ativos do cadastro de setores são aceitos: setor inexistente ou inativo responde HTTP 400 em `sectorIds`. A gravação confere de novo que os setores estão ativos: no PostgreSQL, com os setores bloqueados para leitura; no backend em memória, sob a trava do repositório de setores. No PostgreSQL, a chave estrangeira de `property_type_sectors.sector_id` (migration `20261020_org015a`, com índice em `sector_id`) impede também vínculo com setor que não existe. A retirada de um setor com usuários ativos ou convites pendentes em alguma propriedade do tipo responde HTTP 409 com `SECTOR_HAS_LINKED_USERS` e os detalhes do contrato.
- **Retirada conferida no Serviço de Usuários** ([TASK-USER-012](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-user-012-contar-vinculos-por-setor.md)): o `UsersApiPropertyTypeSectorInspector` chama `countSectorUserLinks` para os setores retirados e todas as propriedades do tipo, inclusive as inativas, em blocos de até 100 setores e 100 propriedades. A contagem é lida na hora, sem cache, porque decide uma escrita. Sem resposta do Serviço de Usuários (rede, circuito aberto, erro ou resposta fora do contrato), a retirada responde HTTP 503 com `SERVICE_UNAVAILABLE` e nada muda. A substituição que só acrescenta setores, e a retirada em tipo sem propriedades, não consultam o Serviço de Usuários. A consulta repassa o token de quem chama: sem `users.links.read`, o Serviço de Usuários recusa e a retirada também responde 503.
- **Versões independentes:** a lista de cada tipo tem a própria versão (tabela `property_type_sector_versions`). Substituir os setores de um tipo não muda a versão das propriedades.
- **Presença:** `presence` do setor não é gravada. O detalhe e a edição de um setor leem os tipos aos quais ele está vinculado (`types_of_sector`); a listagem e o relatório leem a lista de cada tipo uma vez. Um setor sem vínculo tem lista vazia.
- **Permissões:** `structures.sectors.read` para consultar e `structures.propertyTypeSectors.update` para substituir.

## Bloqueios e efeitos da inativação e da retirada

A inativação de propriedade, de setor e de cargo, a retirada de setor de um tipo e a retirada de cargo da lista de um setor seguem o [ADR-052](../../docs/02-arquitetura/adrs/ADR-052-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md) e a [SPEC-010](../../specs/010-bloqueios-de-inativacao/spec.md).

- **Bloqueio:** só o que o ADR-052 lista recusa a operação, com HTTP 409 e o detalhe em `details`. As contagens vêm do Serviço de Usuários na hora, sem cache; sem resposta dele, a operação responde HTTP 503 e nada muda.
- **Convites pendentes:** não bloqueiam. São cancelados em lote por `cancelPendingInvitations`, dentro da transação e antes do `commit`, e a resposta traz a quantidade em `effects.cancelledInvitationsCount`. Retiradas com mais de 100 itens vão em blocos de 100.
- **Repetição:** cada operação leva uma chave própria ao Serviço de Usuários, e a chamada é repetida uma vez com a mesma chave. Sem resposta conclusiva, a estrutura não muda, a operação responde HTTP 503 e o evento de auditoria sai com resultado `unknown`.
- **Consulta prévia:** as cinco rotas `inactivation-impact` e `removal-impact` devolvem `blocked`, `code` e `details` com a mesma avaliação da operação, sem mudar nada.

O cancelamento usa o token de serviço do [ADR-031](../../docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md), pedido à Auth API com o identificador `estrutura-organizacional` e o segredo de `SERVICE_CLIENT_SECRET`. O segredo vem do gerenciador de segredos e nunca é versionado; a Auth API guarda só o hash dele, cadastrado como em "Troca do segredo de um serviço", no [README da raiz](../../README.md#token-de-serviço-no-auth-api). Fora de `local` e `test`, a variável é obrigatória: sem ela, as configurações são recusadas, e as migrations e o serviço não sobem. Em `local` e `test`, vazia, as chamadas ao Serviço de Usuários seguem só com o token do usuário. No Compose, o `org-api` roda sempre com `SURA_ENV=local`, como os outros serviços, e não precisa do segredo. O tempo limite de cada chamada de cancelamento é `USERS_API_CANCELLATION_TIMEOUT_SECONDS`, de 15 segundos por padrão.

## Colaboradores e ranking de presença dos setores

Pela [TASK-ORG-026](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-026-contagem-de-colaboradores-e-ranking-de-presenca-dos-setores.md):

- **`collaboratorsCount`:** `listSectors`, `getSector`, `updateSector`, `inactivateSector` e a coluna Colaboradores de `exportSectorsReport` trazem a soma de `linkedUsersCount` de `countSectorUserLinks` do setor em todas as propriedades do cadastro, inclusive as inativas. Convites pendentes não contam. O `UsersApiSectorCollaboratorCounter` faz uma consulta por página (ou pelo relatório inteiro), dividida pelo cliente em blocos de até 100 setores e 100 propriedades, com o timeout, a retentativa e o circuit breaker do Serviço de Usuários, sem cache. Sem propriedade cadastrada, o Serviço de Usuários não é chamado e o valor é 0; o setor recém-cadastrado vem com 0 sem consulta.
- **Serviço de Usuários fora do ar:** a resposta continua com sucesso e `collaboratorsCount: null` (no CSV, a célula vazia), por decisão de Eduardo Kipper em 2026-10-22. A falha vai para o log `dependency_failure`, e depois das falhas seguidas o circuito abre e o serviço deixa de ser chamado até o intervalo de reabertura.
- **Ranking:** `GET /sectors/presence-ranking` (`getSectorPresenceRanking`) exige `structures.sectors.read`, considera só os setores ativos de toda a rede e ignora os filtros da listagem. `metric` aceita `properties` (padrão, o `propertiesCount`) e `collaborators` (o `collaboratorsCount`); `limit`, a partir de 1, corta a lista depois da ordenação. A ordem é decrescente por `value`, e o empate fica na ordem por nome (ordenação estável). `max` é o maior valor da rede, ou 0 sem setores. Com `metric=collaborators` e o Serviço de Usuários fora do ar, todo `value` e o `max` vêm `null`, e a lista fica na ordem por nome. Parâmetro desconhecido ou inválido responde HTTP 400 com `VALIDATION_ERROR` e `details.field`.

## Foto da propriedade

A propriedade guarda só o `photoFileId`, o identificador do arquivo no Serviço de Arquivos, conforme o [ADR-015](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md). Toda resposta que devolve uma propriedade (cadastro, edição, detalhe, listagem e inativação) pede ao Serviço de Arquivos a URL assinada de leitura e a devolve em `photoUrl`. A URL não é guardada: cada leitura pede uma nova.

- `photoUrl` enviada no cadastro ou na edição responde HTTP 400 com `VALIDATION_ERROR` no campo `photoUrl`, porque o schema de entrada não tem esse campo;
- sem `photoFileId`, o Serviço de Arquivos não é chamado e a resposta sai sem `photoUrl`;
- arquivo inexistente, removido (404) ou em quarentena (409) sai sem `photoUrl`, sem contar como falha do serviço;
- com o Serviço de Arquivos indisponível, a resposta sai sem `photoUrl`, e as demais fotos da mesma listagem não são pedidas, para não somar um timeout por propriedade;
- o mesmo `photoFileId` em várias propriedades da mesma listagem é pedido uma vez.

O vínculo da foto com a propriedade é registrado no Serviço de Arquivos ([TASK-ORG-022](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-022-vincular-foto-da-propriedade-no-servico-de-arquivos.md)), para que a rotina de órfãos do ADR-015 não apague a foto de uma propriedade salva:

- o cadastro com `photoFileId` chama `linkFile` (`PUT /files/{fileId}/links/property/{propertyId}`) depois de gravar a propriedade;
- a edição que troca a foto chama `linkFile` para a nova e depois `unlinkFile` (`DELETE` na mesma rota) para a anterior; a edição que retira a foto só chama `unlinkFile` para a anterior;
- a edição que não muda o `photoFileId` não chama o Serviço de Arquivos;
- as chamadas usam o timeout, a retentativa e o circuit breaker das variáveis `FILES_API_*`, com o mesmo circuito de `issueFileReadUrl`, e repassam o token do usuário;
- quando o vínculo ou o desvínculo falha (arquivo inexistente, identificador recusado, token recusado ou serviço indisponível), a propriedade continua salva e a resposta continua de sucesso. A falha vai para o log de dependência (`eventType: dependency_failure`) e para um evento de auditoria com `result: failure` (`PropertyPhotoLinkFailed` ou `PropertyPhotoUnlinkFailed`), com `fileId` e o motivo em `metadata`;
- `unlinkFile` com HTTP 404 não é falha: sem arquivo, não há vínculo a desfazer;
- a inativação da propriedade não mexe no vínculo da foto.

## Como rodar

Da raiz do monorepo:

```bash
python -m pip install -e "packages/python/sura-common[dev]" -e "services/org-api[dev]"
python -m ruff check services/org-api/src services/org-api/tests services/org-api/alembic
python -m pytest services/org-api
uvicorn org_api.main:app --port 8010
```

Com PostgreSQL, defina `ORG_REPOSITORY_BACKEND=postgres` e `DATABASE_URL`, e aplique as migrations de dentro de `services/org-api`:

```bash
alembic upgrade head
```

As variáveis estão em [`.env.example`](.env.example).

Os testes de integração contra PostgreSQL de verdade (a sequência do código do cargo e a migration) só rodam com `ORG_TEST_POSTGRES_URL` apontando para um banco vazio e descartável, porque o SQLite dos testes unitários não tem `SEQUENCE`:

```bash
ORG_TEST_POSTGRES_URL=postgresql+psycopg://postgres:SENHA@127.0.0.1:5432/org_test \
    python -m pytest services/org-api/tests/integration
```

Sem a variável, esses testes aparecem como ignorados (`skipped`).

## Responsáveis da propriedade

A propriedade tem de 1 a 5 responsáveis, com um principal, na tabela `property_managers` (SPEC-013, [ADR-040](../../docs/02-arquitetura/adrs/ADR-040-responsaveis-da-propriedade-lista-e-transferencia.md)). As regras da lista ficam em `domain/property_managers.py`, e a lista é gravada junto com a propriedade, na mesma transação. A migração `20261127_spec013a` copia o antigo `manager_id` das propriedades não inativas como principal e remove a coluna; o `downgrade` a recria com o principal e perde os adicionais.

A resposta traz `managers`, com o principal primeiro, e mantém `managerId` e `managerName`, obsoletos, com o principal. A escrita só aceita `managers`; `managerId` é recusado com 400.

As operações internas `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange` calculam e aplicam o efeito da transferência e da inativação de usuário sobre os responsáveis (`domain/user_manager_change.py`). O `apply` é idempotente pela chave da operação, guardada em `property_manager_changes`. As duas verificam o token de serviço do ADR-031 fora de `local` e `test` (`api/internal_auth.py`, variável `JWT_ISSUER`); token ausente ou inválido responde 401 `AUTH_ACCESS_TOKEN_FAILED`, e outro serviço, 403 `FORBIDDEN`. Até a TASK-USER-034, o Serviço de Usuários as chama sem o token, como as demais chamadas internas.

### Gestor organizacional

`resolveOrganizationalManager` e `getOrganizationalManagerUnits` seguem a mesma regra, em `application/organizational_manager_queries.py` ([ADR-061 — Avisos de tarefa e Painel da equipe](../../docs/02-arquitetura/adrs/ADR-061-avisos-de-tarefa-e-painel-da-equipe.md), `RN-ORG-113` a `RN-ORG-116`): o gestor de uma unidade (propriedade, setor) é o responsável principal do setor, quando ele tem um (fonte `sector`), e, senão, o principal da propriedade (fonte `property`). O principal do setor não é gestor de si mesmo: o gestor dele é o principal da propriedade (DEC-093), e por isso `resolveOrganizationalManager` aceita `userId`, de quem se procura o gestor. Os responsáveis adicionais não são gestores, e a propriedade ou o setor inativos ficam fora. `getOrganizationalManagerUnits` devolve todas as unidades de uma pessoa (`units`) e, à parte, os principais de setor que respondem a ela (`sectorManagers`), em ordem de nome da propriedade e do setor, sem acento nem diferença de maiúsculas; as duas listas vazias dizem que ela não é gestor de ninguém. As duas são lidas pelo `tasks-api` com o token de serviço (`api/internal_auth.py`).

Toda mudança na lista gera o evento de auditoria `PropertyManagersChanged`, com a origem e, nas operações internas, a chave da operação. A mesma mudança grava o item `managersChanged` no histórico da propriedade, na mesma transação (veja "Histórico da estrutura").

## Auditoria

Cadastro, edição, inativação e reativação de propriedade (`PropertyActivated` na reativação), as operações de setor (`SectorCreated`, `SectorUpdated`, `SectorInactivated` e `SectorActivated`), a substituição dos setores de um tipo (`PropertyTypeSectorsReplaced`), a substituição dos cargos de um setor (`SectorJobTitlesReplaced`) e as cinco operações de cargo (`JobTitleCreated`, `JobTitleUpdated`, `JobTitleActivated`, `JobTitleInactivated` e `JobTitleDeleted`) emitem um evento da categoria "Alterações de cadastro" do [ADR-008](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) como uma linha JSON na saída padrão, pelo logger `org_api.audit`, com `sura_common.logging`. O evento não é gravado no banco: o ADR-008 rejeita a tabela de auditoria no PostgreSQL, e o [ADR-029](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md) confirma que a trilha vai para a saída do processo. O histórico funcional, mostrado ao usuário, é outro registro: veja "Histórico da estrutura".

Exemplo de evento:

```json
{"timestamp": "2026-10-08T12:00:00+00:00", "level": "INFO", "service": "org-api", "env": "local", "message": "Evento de auditoria", "eventType": "audit", "auditEventId": "audit-…", "category": "registration_changes", "action": "PropertyCreated", "resourceType": "property", "resourceId": "property-…", "userId": "user-1", "result": "success", "correlationId": "…", "occurredAt": "2026-10-08T12:00:00+00:00"}
```

## Histórico da estrutura

As alterações de propriedade, setor, setores do tipo, cargos do setor, cargo e responsáveis ficam na tabela `structure_history_entries` (SPEC-012, [ADR-058](../../docs/02-arquitetura/adrs/ADR-058-historico-da-estrutura-so-de-insercao.md)). O item é gravado na transação da alteração e não é alterado nem excluído: no PostgreSQL, um gatilho recusa as duas operações.

**Todo método de escrita novo de um repositório recebe `history`**, sem valor padrão. O serviço pede o escritor ao `HistoryRecorder` (`application/history_recorder.py`) antes da transação, e o repositório o chama dentro dela, com o estado anterior lido com a linha travada. Os itens são montados por funções de `domain/history.py`. `NO_HISTORY` é só para a carga local e para testes.

A consulta exige `structures.history.read`. Com a permissão só no escopo `property`, quem consulta alcança a própria propriedade e os setores nela; o histórico do setor e o do cargo exigem a permissão sem escopo. `getProperty` traz os 5 itens mais recentes em `history` e omite o campo para quem não pode vê-los ou quando o vínculo não pode ser consultado.

A exportação devolve o CSV em fluxo, em blocos de 1.000 itens, no mesmo formato do relatório de setores. Antes do primeiro byte, ela confere o teto, lê o primeiro bloco e emite o evento `PropertySectorHistoryExported`, da categoria Segurança, com os filtros e o número de linhas. As colunas estão em `domain/history_report.py`.

| Variável | Uso | Padrão |
| --- | --- | --- |
| `HISTORY_NAMES_TIMEOUT_SECONDS` | Limite, em segundos, da consulta dos nomes gravados no item (`lookupUsersByIds`): uma tentativa por lote de 100 nomes. Sem resposta, a alteração é gravada e o item fica sem o nome | `1` |
| `HISTORY_EXPORT_MAX_ITEMS` | Máximo de itens de uma exportação. Acima dele, a resposta é HTTP 400 com `details.reason` `export_limit_exceeded`, sem arquivo parcial | `50000` |

## Dependências de outros serviços

| Dependência | Uso | Situação |
| --- | --- | --- |
| Auth API | `GET /auth/me/permissions` (`getCurrentUserPermissions`), com o access token recebido, para resolver as permissões (ADR-007). Variáveis `AUTH_API_*` | A operação está no contrato de Autenticação e Acessos, mas ainda não está implementada no `auth-api`. Indisponível, a operação responde HTTP 503 com `SERVICE_UNAVAILABLE` (fail closed) |
| Serviço de Usuários | `GET /users/link-counts` (`countPropertyUserLinks`), com o access token recebido, para contar os colaboradores de até 100 propriedades por chamada (ADR-016), `GET /users/sector-link-counts` (`countSectorUserLinks`), para a retirada de setor do tipo (TASK-USER-012) e o `collaboratorsCount` dos setores (TASK-ORG-026), `GET /users/property-job-titles` (`listPropertyJobTitles`), para o `jobTitlesCount` (TASK-ORG-010), e `GET /users/links` (`listPropertyUserLinks`), para os colaboradores vinculados (TASK-ORG-056), `GET /users/structure-link-counts` (`countStructureUserLinks`) e `POST /users/invitations/pending-cancellations` (`cancelPendingInvitations`), para os bloqueios e o cancelamento de convites (SPEC-010), `GET /users/property-manager-candidates` (`listPropertyManagerCandidates`), sem o access token, para a busca de responsáveis (TASK-ORG-020), `GET /users/lookup` (`lookupUsersByIds`), sem o access token e em lotes de 100 identificadores, para conferir os responsáveis da propriedade no cadastro, na edição e na reativação e para os nomes de `managers` na leitura (SPEC-013), e `PUT /permission-catalogs/structures` (`registerPermissionCatalog`), no comando de registro do catálogo. Variáveis `USERS_API_*` | Implementadas no `users-api` (TASK-USER-003, TASK-USER-004, TASK-USER-011 e TASK-USER-012). Indisponível, a listagem e o detalhe da propriedade saem sem `collaboratorsCount` e sem `jobTitlesCount`, os setores saem com `collaboratorsCount: null` (TASK-ORG-026), e a inativação, a retirada de setor do tipo e a busca de responsáveis e os colaboradores vinculados respondem HTTP 503 com `SERVICE_UNAVAILABLE`. Na leitura, os responsáveis saem sem `name`; no cadastro, na edição que acrescenta responsável e na reativação, a resposta é 503, e nada é gravado (SPEC-013) |
| Serviço de Arquivos | `GET /files/{fileId}/read-url` (`issueFileReadUrl`), com o access token recebido, para resolver `photoUrl` a partir de `photoFileId`, uma chamada por arquivo (ADR-015). Variáveis `FILES_API_*` | Implementada no `files-api` pela TASK-ARQ-001. Indisponível, as respostas saem sem `photoUrl` |
| Serviço de Arquivos | `PUT` e `DELETE /files/{fileId}/links/property/{propertyId}` (`linkFile` e `unlinkFile`), com o access token recebido, ao salvar, trocar ou retirar a foto (TASK-ORG-022). Mesmas variáveis `FILES_API_*` e mesmo circuito | Implementadas no `files-api`. Indisponível, a propriedade é salva e a falha vai para o log e a auditoria |
| BrasilAPI (externa) | `GET /cnpj/v1/{cnpj}`, sem credencial nem identificador de correlação e enviando só o CNPJ, para sugerir o nome da propriedade em `lookupCompanyByDocument` (TASK-ORG-054, [ADR-033](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-033-consulta-de-empresa-por-cnpj-com-brasilapi.md)). Chamada real em todos os ambientes, inclusive o local; os testes usam um dublê do transporte HTTP. Variáveis `BRASILAPI_*` | Sem cache e sem limite próprio. CNPJ não encontrado, recusa da BrasilAPI, tempo limite, falha, falta de internet ou circuito aberto respondem HTTP 404 com `COMPANY_NOT_FOUND`, e o colaborador preenche o nome manualmente. O log de falha não leva o CNPJ |
| ViaCEP (externa) | `GET /{cep}/json/`, sem credencial nem identificador de correlação e enviando só o CEP, para preencher o endereço da propriedade em `lookupPropertyAddressByPostalCode` (SPEC-005, [ADR-027](../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) e decisão DOC-058 do Suricato). Chamada real em todos os ambientes, inclusive o local; os testes usam um dublê do transporte HTTP. Variáveis `VIACEP_*` | Sem cache e sem limite próprio. CEP não encontrado, recusa do ViaCEP, tempo limite, falha, falta de internet ou circuito aberto respondem HTTP 404 com `ADDRESS_NOT_FOUND`, e o colaborador preenche o endereço manualmente. O log de falha não leva o CEP |

Todas as chamadas têm timeout, uma retentativa por serem leituras idempotentes, circuit breaker (um por dependência: as consultas do Serviço de Usuários, inclusive a busca de responsáveis, dividem o mesmo) e propagação do `X-Correlation-ID` (HLD geral, seção 5.4), menos as da BrasilAPI e do ViaCEP: por serem externas, recebem só o CNPJ ou o CEP, sem o `X-Correlation-ID` (ADR-033 e ADR-027), e o identificador fica só no log de falha. As duas consultas exigem que o `org-api` tenha saída para a internet em homologação e produção (ADR-027, TASK-INFRA-008); sem ela, respondem `COMPANY_NOT_FOUND` e `ADDRESS_NOT_FOUND`, e o cadastro segue à mão. Cada falha (rede, circuito aberto, status inesperado ou resposta fora do contrato) gera uma linha JSON de nível WARNING no logger `org_api.dependencies`, com `dependency`, `reason`, `statusCode` ou `errorType` e `correlationId`, sem o token. A recusa do token (401) e a senha temporária (403 `AUTH_PASSWORD_CHANGE_REQUIRED`) da Auth API não são falhas e não são registradas. As URLs base incluem o prefixo `/api/v1`; o mock de dependência do ADR-021 serve as rotas sem o prefixo, então, com ele, a URL base é só o endereço do Toxiproxy.

### Contagem de colaboradores: cache e fronteira com o Serviço de Usuários

A contagem de colaboradores de cada propriedade vem do Serviço de Usuários, e Estrutura Organizacional não grava nem copia dado de usuário no próprio banco (ADR-001 e ADR-016). Para não chamar o serviço a cada listagem, o cliente guarda a contagem de cada propriedade **em memória**, no processo, por `USERS_API_LINK_COUNT_CACHE_TTL_SECONDS` segundos:

- uma segunda consulta dentro da validade não chama o Serviço de Usuários, e só as propriedades fora do cache são pedidas;
- só respostas bem-sucedidas entram no cache, e uma falha não guarda valor nenhum;
- com o Serviço de Usuários indisponível, a consulta da propriedade responde com sucesso e sem `collaboratorsCount`.

O ADR-016 pede cache de vida curta, mas não fixa o prazo. O padrão é de 60 segundos, decisão do responsável pela TASK-ORG-005 em 2026-10-15, ainda sujeita à aprovação da Task; com 0, o cache fica desligado e toda consulta vai ao Serviço de Usuários. O cache serve só para a contagem exibida: a inativação de propriedade (`RN-ORG-13`) consulta o Serviço de Usuários na hora, sem ler o cache.

O `jobTitlesCount` da propriedade ([TASK-ORG-010](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md)) segue o mesmo caminho: os cargos distintos de quem tem vínculo oficial vêm de `listPropertyJobTitles`, com o mesmo cache de `USERS_API_LINK_COUNT_CACHE_TTL_SECONDS`, em uma consulta por página da listagem. Estrutura Organizacional conta só os que estão ativos no catálogo de cargos; um identificador que não está no catálogo não conta. Sem resposta do Serviço de Usuários, a propriedade sai sem `jobTitlesCount`.

Este serviço só consulta: nenhuma rota altera lotação ou situação de usuário. Uma tentativa de `POST`, `PUT`, `PATCH` ou `DELETE` em `/properties/{id}/linked-users` responde HTTP 404 ou 405, e `POST /users/{id}/transfer` e `POST /users/{id}/inactivate` pertencem ao Serviço de Usuários.

## Limites desta versão

- Uma permissão condicional a escopo (`scope`) ainda não autoriza a operação: só a permissão irrestrita autoriza.
- `photoFileId` e `photoDescription` são guardados como recebidos: o contrato de Estrutura Organizacional não tem código de erro para `photoFileId` de arquivo inexistente.
- Um vínculo que falhou não é refeito automaticamente: a foto fica sem vínculo até a próxima edição que troque o `photoFileId`, e a rotina de órfãos pode removê-la. A falha fica registrada no log e na auditoria.
- A inativação da propriedade ainda não desfaz o vínculo da foto: o contrato não trata o caso (pendência da TASK-ORG-022).
- A lista de propriedades selecionáveis para novos vínculos existe no caso de uso (`PropertyService.list_selectable`), mas o contrato ainda não tem rota para ela.
- No Docker Compose local, o serviço sobe com PostgreSQL e os serviços reais de Autenticação e Acessos, Usuários e Arquivos (TASK-INFRA-019), com a volta ao mock por variável, e é acessado pelo ponto de entrada único (TASK-INFRA-015); veja a seção "Ponto de entrada único" do [`README.md`](../../README.md#ponto-de-entrada-único) da raiz.
- **Cargos nos setores:** o cadastro de setor não recebe cargos ([TASK-ORG-021](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-021-retirar-cargos-do-cadastro-de-setor.md)). `createSector` aceita só `name` e `type`, e `jobTitleIds`, mesmo vazio, responde HTTP 400 com `VALIDATION_ERROR` no campo `jobTitleIds`, como qualquer campo desconhecido. As respostas de setor (`createSector`, `getSector`, `listSectors`, `updateSector` e `inactivateSector`) não trazem `jobTitles`. A lista de cargos do setor é consultada em `GET /sectors/{id}/job-titles` e mantida por `PUT /sectors/{id}/job-titles` (TASK-ORG-010), sem mudança.
- **`collaboratorsCount` do setor:** vem do Serviço de Usuários (TASK-ORG-026); veja "Colaboradores e ranking de presença dos setores".

### Limites do catálogo de cargos

O contrato marca estes pontos como provisórios ou PENDENTES, e esta versão não escolhe por conta própria:

- **Filtro `sectorType`** ([TASK-ORG-017](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-017-filtro-sectortype-pelos-setores-do-cargo.md)): o cargo não tem tipo próprio. O filtro devolve os cargos listados por pelo menos um setor **ativo** do tipo, lidos das listas de cargos dos setores (`sector_job_titles`, TASK-ORG-010), antes da paginação, então `totalItems` e `totalPages` acompanham o resultado filtrado. Um cargo em setores de dois tipos aparece nos dois filtros; um cargo que nenhum setor ativo lista não aparece em nenhum. O registro dessa base no contrato de Estrutura Organizacional segue no pull request irmão da Task, no `docs-sura`.
- **Formato do código:** `CAR-NNNN` segue o exemplo do contrato, que marca o formato como PENDENTE.
- **Histórico da renomeação** (`RN-ORG-90`): a troca de nome emite o evento `JobTitleUpdated` e grava um item no histórico do cargo (SPEC-012).
- **Permissão de ativar e inativar:** usa `structures.jobTitles.update`, o desenho provisório do contrato; a Matriz de permissões (em revisão) diferencia essas ações da edição.
- **Migrations:** a `20261014_org004a` parte da `20261014_org002b`, no fim da cadeia `20261005_org008a → 20261005_org009a → 20261013_org009b → 20261014_org002a → 20261014_org002b`, e o Alembic tem uma só head.

### Limites do vínculo de setores

O contrato e a Task deixam estes pontos para outras entregas, e esta versão não escolhe por conta própria:

- **Setor não autorizado (HTTP 403):** depende de a Auth API resolver o escopo `sector` ([TASK-AUTH-018](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md)). Uma permissão condicional a escopo ainda não autoriza a operação.
- **Migrations:** `20261014_org002a` parte da `20261013_org009b` e `20261014_org002b` parte da `20261014_org002a`, em uma única cadeia do Alembic. A TASK-ORG-004 continua a cadeia depois delas, e a `20261020_org015a`, da chave estrangeira do vínculo, parte da `20261018_org014a`, a head anterior.
