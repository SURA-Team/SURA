# Contratos da SPEC-002

Esta pasta não guarda contrato. Os contratos oficiais foram alterados nesta branch antes do código (constituição, princípio II), só com acréscimos: nenhuma rota ou campo existente sai, e `issueFileReadUrl`, `linkFile` e `unlinkFile` não mudam de assinatura (conflito C9). Validação: `npx --yes @redocly/cli lint arquivos usuarios estrutura-organizacional`, sem erro nem aviso.

## Arquivos — operações novas (tag `Pastas`, todas `APROVADO_NAO_IMPLEMENTADO`)

[Contrato OpenAPI de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml). Rotas sob `/api/v1`; o gateway passa a encaminhar `/folders` ao `files-api` ([pesquisa, R12](../research.md#r12-caminho-folders-e-gateway)).

| Operação | Rota | Quem pode |
| --- | --- | --- |
| `listFolders` | `GET /folders` | `files.files.read`; só as pastas acessíveis. `canCreateFolder` diz se a pessoa pode criar no nível (M1 do plano) |
| `createFolder` | `POST /folders` | `files.files.create` e ser responsável da unidade dona (`DEC-080` q2; senão, `unitManager`): na raiz, da unidade do vínculo oficial (sem vínculo, `ownerUnit`); na subpasta, da unidade dona da pasta-mãe, que passa à subpasta (`DEC-080` q1) |
| `getFolder` | `GET /folders/{folderId}` | `files.files.read` e acesso à pasta |
| `renameFolder` | `PATCH /folders/{folderId}` | `files.files.create` e acesso à pasta (`DEC-066` q2) |
| `deleteFolder` | `DELETE /folders/{folderId}` | `files.files.create` e acesso à pasta; só vazia (409 `FOLDER_NOT_EMPTY`) |
| `getFolderAccess` | `GET /folders/{folderId}/grants` | `files.files.read` e acesso à pasta; `canManageAccess` diz se pode alterar |
| `createFolderGrant` | `POST /folders/{folderId}/grants` | Responsável da unidade dona |
| `deleteFolderGrant` | `DELETE /folders/{folderId}/grants/{grantId}` | Responsável da unidade dona; idempotente |
| `openFolderEmergencyAccess` | `POST /folders/{folderId}/emergency-accesses` | Perfil `admin` e `files.files.read` (senão, `adminOnly`) |
| `getFolderEmergencyAccess` | `GET /folders/{folderId}/emergency-accesses/{emergencyAccessId}` | Responsável da unidade dona ou quem abriu |
| `getFileAccess` | `GET /folders/{folderId}/files/{fileId}/access` | `files.files.read` e acesso ao arquivo |
| `setFileAccessMode` | `PUT /folders/{folderId}/files/{fileId}/access` | Responsável da unidade dona; ao passar a `own`, copia as concessões vigentes da pasta (`DEC-080` q3, M2 do plano); a troca é um item só no histórico (M4) |
| `createFileGrant` | `POST /folders/{folderId}/files/{fileId}/access/grants` | Responsável da unidade dona; arquivo em `own` |
| `deleteFileGrant` | `DELETE /folders/{folderId}/files/{fileId}/access/grants/{grantId}` | Responsável da unidade dona; idempotente |
| `getFolderGrantOptions` | `GET /folders/{folderId}/grant-options` | Responsável da unidade dona; perfis (menos o `admin`), propriedades e setores ativos, com os nomes (D1); 503 se Usuários ou Estrutura falharem |

## Arquivos — operações alteradas

| Operação | Mudança |
| --- | --- |
| `searchFiles` | Parâmetros `folderId` e `withoutFolder` (não vêm juntos); regra de acesso por pasta; 403 `FOLDER_ACCESS_DENIED`; 404 `FOLDER_NOT_FOUND` |
| `createFile` | `folderId` opcional, só com `general` (`DEC-066` q3); 403 `FOLDER_ACCESS_DENIED`; 503 |
| `getFile`, `getFilePreviewUrl` | Regra de acesso por pasta; 403 `FOLDER_ACCESS_DENIED`; 503 |
| `getFileReadUrls`, `getFileUploaderOptions` | Regra de acesso por pasta |

## Arquivos — permissões, schemas e respostas

- Permissão nova `files.folders.readAll` (Diretoria), registrada com `includedInAdmin: false`.
- Schemas novos: `Folder`, `FolderGrantOptions`, `FolderOwnerUnit`, `FolderViewerAccess`, `CreateFolderInput`, `RenameFolderInput`, `AccessGrantType`, `AccessGrant`, `CreateAccessGrantInput`, `FolderAccess`, `FileAccessMode`, `FileAccess`, `FileAccessModeInput`, `CreateEmergencyAccessInput`, `EmergencyAccess` e os envelopes.
- Campos novos: `CreateFileInput.folderId`, `File.folderId` e `File.accessMode`.
- Respostas e códigos novos: `FOLDER_NOT_FOUND`, `FOLDER_ACCESS_DENIED` (com `details.reason`: `folderAccess`, `unitManager`, `adminOnly` ou `ownerUnit`), `FOLDER_NAME_ALREADY_EXISTS`, `FOLDER_NOT_EMPTY`, `ACCESS_GRANT_ALREADY_EXISTS`, `EMERGENCY_ACCESS_ALREADY_OPEN`, `EMERGENCY_ACCESS_NOT_FOUND` e a resposta `ServiceUnavailable`.
- `x-sura-pendencias`: nomes e opções da concessão (D1 do plano, decidida e escrita nos contratos; a implementação de `listPropertyDirectory` espera a SPEC-009) e o aviso de emergência (`DEC-060`). As regras da D2 e da D3 saíram das pendências em 2026-12-10: estão no ADR-054 revisado (PR #203) e na `DEC-081`, e o texto das operações as descreve.

## Usuários

[Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml).

| Operação ou schema | Mudança |
| --- | --- |
| `PermissionCatalogInput.permissions[]`, `CatalogPermission` | Campo opcional `includedInAdmin` (padrão verdadeiro) |
| `registerPermissionCatalog` | Mudar `includedInAdmin` invalida o cache de autorização dos usuários com `admin` |
| `getUserAuthorization` | O `admin` não recebe as permissões com `includedInAdmin: false`; `arquivos` como consumidor, lendo só `roles`, sem cache |
| `getUserOfficialLink` | `arquivos` como consumidor |
| `listRoleDirectory` | Nova: `GET /roles/directory`, interna, token de serviço, consumidor `arquivos`, `APROVADO_NAO_IMPLEMENTADO`. Os perfis, menos o `admin`, com código e nome, ordenados pelo nome; schema `RoleDirectoryEntry` (D1) |

## Estrutura Organizacional

[Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml).

| Operação | Mudança |
| --- | --- |
| `getUserManagedUnits` | Nova: `GET /managed-units/{userId}`, interna, token de serviço, consumidor `arquivos`, `APROVADO_NAO_IMPLEMENTADO`. A implementação espera o merge da SPEC-013 e da SPEC-009 |
| `lookupPropertiesByIds` | `arquivos` como consumidor (tipo da propriedade, para a unidade dona) |
| `listPropertyDirectory` | Nova: `GET /properties/directory`, interna, token de serviço, consumidor `arquivos`, `APROVADO_NAO_IMPLEMENTADO`. As propriedades ativas, com tipo e setores ativos, e os nomes; schema `PropertyDirectoryEntry` (D1). A implementação espera o merge da SPEC-009 |

## Outros documentos alterados nesta branch

| Documento | Mudança |
| --- | --- |
| [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) | Os 7 códigos novos e a segunda exceção do "Detalhe do 403" (`FOLDER_ACCESS_DENIED`) |
| [Matriz de Permissões — Arquivos](../../../docs/03-modulos/arquivos/matriz-de-permissoes.md) | Operações de pasta, `files.folders.readAll` e a exceção do `admin` |
| [README dos contratos](../../../docs/04-contratos/openapi/README.md) | `files.folders.readAll` na lista de permissões de Arquivos |
