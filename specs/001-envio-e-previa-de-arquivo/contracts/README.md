# Contratos da SPEC-001

Esta pasta não guarda contrato. O contrato oficial é o [Contrato OpenAPI de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml), alterado nesta branch antes do código (constituição, princípio II). Só acréscimos: nenhuma rota ou campo existente sai, e `issueFileReadUrl`, `linkFile` e `unlinkFile` não mudam de assinatura (conflito C9 do planejamento).

## Operações novas em Arquivos

| Operação | Rota | Permissão | Quem chama |
| --- | --- | --- | --- |
| `getFileUploadPolicy` | `GET /files/upload-policy` | Só o access token | Aplicativo |
| `getFileUploaderOptions` | `GET /files/uploaders` | `files.files.read` | Aplicativo |
| `getFileReadUrls` | `POST /files/read-urls` | Por arquivo, pela finalidade | Aplicativo (listas de pessoas, DEC-025 q2) |
| `renewFileUploadUrl` | `POST /files/{fileId}/upload-url` | A de `createFile` para a finalidade, só quem criou | Aplicativo |
| `completeFileUpload` | `POST /files/{fileId}/upload-completion` | A de `createFile` para a finalidade, só quem criou | Aplicativo |

## Operações alteradas em Arquivos

| Operação | Mudança | Status |
| --- | --- | --- |
| `createFile` | Tipos e tamanhos por finalidade e por ambiente (ADR-053); `files.chatAttachments.create` para `chatAttachment`; `name` obrigatório com `general`; envio confirmado por `completeFileUpload` | `AJUSTE_APROVADO` |
| `searchFiles` | Só a biblioteca (`general`); `uploadedByName` em cada item | `AJUSTE_APROVADO` |
| `getFile` | `uploadedByName`; foto da propriedade e anexo do Chat só para quem os enviou | `AJUSTE_APROVADO` |
| `getFilePreviewUrl` | Mesma regra de visibilidade do `getFile` | `AJUSTE_APROVADO` |
| `issueFileReadUrl`, `linkFile`, `unlinkFile` | Só o valor `chatMessage` no `resourceType` | `IMPLEMENTADO`, sem mudança de assinatura |

## Esquemas

- **Alterados:** `FileContentType` (PDF, DOCX, XLSX, PPTX, TXT, CSV e `audio/mp4`), `FilePurpose` (`chatAttachment` e `propertyPhoto`, este pela D1, na revisão de 2026-12-09 do ADR-015), `ResourceType` (`chatMessage`), `CreateFileInput` (`name` com até 255 caracteres e obrigatório com `general`; `sizeBytes` até 25 MB), `FileUpload` (validade de 10 minutos e forma do envio), `File` (`uploadedByName` opcional), `FileStatus` (sem as pendências).
- **Novos:** `FileUploadPolicy`, `FilePurposeUploadPolicy`, `FileTypeLimit`, `FileUploader`, `FileReadUrlsInput` e `FileReadUrlItem`.
- **Respostas novas:** `UploadForbidden` (403), `FileUploadClosed` (409 `FILE_UPLOAD_CLOSED`) e `FileContentNotReceived` (409 `FILE_CONTENT_NOT_RECEIVED`). Os dois códigos entram no catálogo do [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), revisado nesta branch.

## Outros documentos alterados

| Documento | Mudança |
| --- | --- |
| [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) | Só `arquivos` no `x-sura-consumidor` de `lookupUsersByIds` |
| [Matriz de Permissões — Arquivos](../../../docs/03-modulos/arquivos/matriz-de-permissoes.md) | `files.chatAttachments.create` e as operações novas nas seções 2 e 5 |
| [Contratos OpenAPI](../../../docs/04-contratos/openapi/README.md) | Códigos de permissão de Arquivos e responsabilidade do serviço |
| [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) | `FILE_UPLOAD_CLOSED` e `FILE_CONTENT_NOT_RECEIVED` |

## O que fica para outras specs

- **SPEC-002:** `folderId` em `createFile` e em `File` (DEC-066 q3), as operações de pastas e de acesso, `files.folders.readAll` e a regra de leitura por pasta em `getFile`, `searchFiles`, `getFilePreviewUrl`, `getFileReadUrls` e `getFileUploaderOptions` (ADR-054, item 9).
- **SPEC-029:** o `chat` no `x-sura-consumidor` de `linkFile` e `unlinkFile`, o identificador do recurso `chatMessage` e como quem enviou o anexo vê a recusa (o `getFile` exige `files.files.read`).
- **Contrato de Usuários e de Estrutura Organizacional:** `photoFileId` no `UserLink` e no `LinkedUser` (DEC-025 q2) não é desta spec.

## Mocks

- O aplicativo usa o mock de cliente de Arquivos em `apps/mobile/src/services/files/files-service.mock.js`, que ganha as operações novas, o progresso simulado e a falha no meio do envio (FR-008, ADR-021).
- O `files-api` chama `lookupUsersByIds` no mock de Usuários do Compose (Prism), até a SPEC-009 implementar a operação no `users-api`.
- O mock de Arquivos do Compose (`mock-arquivos`, Prism) passa a servir as operações novas assim que o contrato entra.
