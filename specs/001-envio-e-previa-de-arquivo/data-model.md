# Modelo de dados: Envio e pré-visualização de arquivo

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-09

Tudo fica no banco lógico do Serviço de Arquivos (`files-api`, ADR-001). Nenhum dado de outro serviço é guardado: o nome de quem enviou é resolvido a cada resposta em Usuários ([pesquisa, R6](research.md#r6-nome-de-quem-enviou-t3)). As tabelas `files` e `file_links` já existem (TASK-ARQ-001 e TASK-ARQ-002); esta spec só acrescenta valores, alarga uma coluna e cria um índice.

## Arquivo (`files`)

| Campo | Tipo | Mudança nesta spec | Regra |
| --- | --- | --- | --- |
| `id` | `VARCHAR(64)` | — | `file-<uuid>` |
| `name` | `VARCHAR(255)`, nulo | — | Obrigatório com `purpose = general`: sem espaços nas pontas, de 1 a 255 caracteres, sem caractere de controle (FR-006). Opcional nas demais finalidades |
| `content_type` | `VARCHAR(32)` → `VARCHAR(128)` | Coluna alargada; valores novos | Um dos valores de `FileContentType` do contrato, aceito para a finalidade ([pesquisa, R4](research.md#r4-tipos-tamanhos-e-política-por-ambiente-adr-053-item-2)) |
| `size_bytes` | `BIGINT` | — | Até 10.485.760 para imagem e até 26.214.400 para documento e áudio |
| `purpose` | `VARCHAR(32)` | Valores novos `chatAttachment` e `propertyPhoto` (D1) | Imutável |
| `status` | `VARCHAR(16)` | — | `quarantined`, `released` ou `removed` (ADR-023) |
| `storage_key` | `VARCHAR(255)` | — | Chave do objeto no bucket |
| `uploaded_by_id` | `VARCHAR(64)` | Entra no índice novo | `sub` do access token |
| `uploaded_at`, `updated_at` | `TIMESTAMPTZ` | — | |
| `unlinked_at` | `TIMESTAMPTZ` | — | Início da janela do órfão |
| `scan_requested_at` | `TIMESTAMPTZ`, nulo | — | Preenchido quando a verificação começa; a partir dele, `renewFileUploadUrl` responde `FILE_UPLOAD_CLOSED` |

**Índice novo:** `ix_files_uploaders` em `(status, purpose, uploaded_by_id, uploaded_at)`, para `getFileUploaderOptions` ([pesquisa, R7](research.md#r7-opções-do-filtro-responsável-pelo-envio-fr-020)).

**Migração Alembic** (`20261209_spec001a_tipos_e_responsaveis.py`): alarga `content_type`, cria o índice. Só acréscimo, sem conversão de dados. A troca de `general` para `propertyPhoto` nos arquivos com vínculo `property` é uma segunda migração (`20261209_spec001b_finalidade_foto_da_propriedade.py`), pela D1.

### Tipos aceitos por finalidade

A tabela é a da descrição do [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml) ("Finalidades, tipos e tamanhos"); no código, fica em `files_api/domain/upload_policy.py`, junto da condição do ambiente (documento e áudio só com `FILES_SCAN_BACKEND` configurado, ADR-053, item 2).

### Quem vê cada arquivo (`FileRecord.is_visible_to`)

| Finalidade | `getFile`, `getFilePreviewUrl` | `searchFiles`, `getFileUploaderOptions` | `getFileReadUrls` |
| --- | --- | --- | --- |
| `general` | Quem tem `files.files.read` | Sim, só `released` | Quem tem `files.files.read` |
| `profilePhoto` | Só quem enviou | Não | Quem enviou; a de outra pessoa, a qualquer pessoa autenticada se `released` e com vínculo `userProfile` vigente (D2, revisão de 2026-12-09 do ADR-049, item 3) |
| `propertyPhoto` | Só quem enviou | Não | Só quem enviou |
| `chatAttachment` | Só quem enviou | Não | Só quem enviou |

A leitura pelo serviço dono do recurso continua em `issueFileReadUrl`, sem mudança. A regra de pasta entra pela SPEC-002 (ADR-054, item 9).

### Situações e transições

```text
createFile ──► quarantined (aguardando envio)
                 │  PUT na URL assinada; renewFileUploadUrl pode emitir outra URL
                 ▼
               quarantined (aguardando verificação)
                 │  completeFileUpload ou rotina files-quarantine
                 ▼
               quarantined (varredura pedida, scan_requested_at)
                 ├─ aprovado em até 15 min ─► released
                 └─ reprovado, sem resultado ou validação recusada ─► removed
released/quarantined ── rotina de órfãos ──► removed
```

- **Rotina de órfãos (D1):** remove `propertyPhoto`, `profilePhoto` e `chatAttachment` sem vínculo há mais de 24 horas, como hoje; na biblioteca (`general`), remove só o registro `quarantined` sem verificação pedida e com `uploaded_at` (criação do registro) há mais de 24 horas (conteúdo nunca recebido). A regra está na revisão de 2026-12-09 do ADR-015.
- **Motivo da remoção:** só no registro interno (`RejectionReason`), com os valores novos `document_not_allowed` e `audio_not_allowed` ([pesquisa, R5](research.md#r5-validação-própria-de-documento-e-de-áudio-adr-053-item-3)). Nunca vai ao cliente (FR-012).

## Vínculo (`file_links`)

Sem mudança de estrutura. `resource_type` passa a aceitar `chatMessage` (SPEC-029). A coluna já é `VARCHAR(64)`, e a lista fechada fica no literal da rota.

## Conteúdo no armazenamento de objetos

| Chave | Bucket | Quem escreve | Mudança |
| --- | --- | --- | --- |
| `storage_key` | Quarentena | O cliente, pela URL assinada | `ObjectStorage` ganha `exists(key)`, para `completeFileUpload` |
| Chave do conteúdo verificado (`reprocessed_key`) | Quarentena | O `files-api` | Imagem: o JPEG convertido. Documento e áudio: cópia dos bytes aprovados, sem reescrita (ADR-053, item 4) |
| `storage_key` | Arquivos liberados | O `files-api`, na liberação | — |

## Permissões (`domain/permissions.py`)

| Código | Mudança | Exigida em |
| --- | --- | --- |
| `files.files.create` | Descrição atualizada | `createFile` (`general`, `profilePhoto`, `propertyPhoto`), `renewFileUploadUrl`, `completeFileUpload` |
| `files.files.read` | — | `searchFiles`, `getFile`, `getFilePreviewUrl`, `getFileUploaderOptions`, `getFileReadUrls` (`general`) |
| `files.chatAttachments.create` | Nova, sem escopo | `createFile` (`chatAttachment`), `renewFileUploadUrl`, `completeFileUpload` |

## Aplicativo

| Modelo | Onde | Conteúdo |
| --- | --- | --- |
| Política de envio | `services/files/` | Resposta de `getFileUploadPolicy`, guardada na sessão; reserva: só imagens |
| Item do envio | `features/files/file-upload-model.js` | Arquivo escolhido (URI, tipo, tamanho), nome editado, `fileId`, URL de escrita e validade, andamento (bytes enviados), situação (`pending`, `uploading`, `uploaded`, `failed`, `quarantined`, `released`, `removed`, `unavailable`). Até 10 itens |
| Acesso de leitura | Pré-visualização | URL e `expiresAt`, só em memória, descartados ao vencer (FR-016) |
