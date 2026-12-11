---

description: "Lista de tarefas da SPEC-001 — Envio e pré-visualização de arquivo"
---

# Tarefas: Envio e pré-visualização de arquivo

**Entrada**: documentos de desenho em `specs/001-envio-e-previa-de-arquivo/`

**Tarefa no Suricato**: `SPEC-001` — Envio e pré-visualização de arquivo. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md), [quickstart.md](quickstart.md) e o [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado. Quando o cenário não puder ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição). A [cobertura](#cobertura-dos-cenários-de-aceite) está no fim.

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente.

**Decisões que o spec.md já traz**: a PO aplicou as decisões nos commits `675b5e15` (2026-12-09), `66acb98c`, `e6cdbd7f` e `23f04787` (2026-12-10). Os rótulos desta lista são os números definitivos do `spec.md`; não há rótulo provisório.

- `DEC-065`: FR-011 e ARQ 01.19 sem promessa de aviso; a História 6 e o FR-021 saem (nenhuma tarefa para eles); nada de "baixar"; as URLs de leitura em lote (`getFileReadUrls`, `DEC-025` q2) são o **FR-022** e o **cenário 3 da História 5** (US5-c3); FR-004 e a premissa de documentos citam o ADR-053;
- foto de perfil de outra pessoa entregue a qualquer pessoa autenticada em `getFileReadUrls` (FR-022 e US5-c3; D2 do plano, revisão de 2026-12-09 do ADR-049, item 3);
- `DEC-079` q1: até 10 arquivos por envio; ao escolher mais de 10, ficam os 10 primeiros, com o aviso "Você pode enviar até 10 arquivos por vez" do **ARQ 01.34** (**cenário 10 da História 1**, US1-c10, e FR-003); o limite aparece escrito no ARQ 01.01, "Você pode escolher até 10 arquivos de uma vez" (FR-002);
- `DEC-079` q2: "Cancelar" volta sem pop-up e sem rascunho (**FR-014** e **cenário 11 da História 1**, US1-c11); o cenário 3 da História 3 sai, e o "Continuar de onde parou?" do envio é o **ARQ 14.01, da SPEC-014**, que esta spec não mostra (nenhuma tarefa de tela para ele);
- `DEC-079` q3: a tela de resultado (ARQ 01.19 a 01.22) mostra a situação enquanto está aberta; o texto do ARQ 01.19 diz que o arquivo aparece em "Ver arquivos" quando for liberado; a busca continua só com os liberados, também quando o colaborador fecha o aplicativo durante o envio ou a verificação (caso de borda).

**Figma**: o MCP do Figma não foi usado na geração desta lista. As tarefas de conferência abrem os frames pelos links da tabela "Telas e frames do Figma" do spec.md; o ARQ 14.01 está na página da SPEC-014 (WIREFRAME, `node-id=3179-41493`).

Escreva em português do Brasil.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US5)
- **Cobre**: cenários de aceite que o teste confere, no formato `US<n>-c<m>`
- Caminhos a partir da raiz do repositório; `files-api` é `services/files-api/`, e `mobile` é `apps/mobile/src/`

---

## Fase 1: Preparação (infraestrutura compartilhada)

**Objetivo**: dependências novas, configuração do ambiente local e as duas provas técnicas do aplicativo (ordem de implementação do plano, passos 1 e 5)

- [X] T001 [P] Acrescentar `pypdf` (licença BSD) às dependências em `services/files-api/pyproject.toml` ([pesquisa, R5](research.md#r5-validação-própria-de-documento-e-de-áudio-adr-053-item-3))
- [ ] T002 [P] Instalar `expo-document-picker`, `react-native-webview` e `pdfjs-dist` com `npx expo install` em `apps/mobile/package.json`, conferindo as versões na documentação versionada do Expo SDK 58 (`apps/mobile/AGENTS.md`)
- [X] T003 [P] Configurar `SERVICE_CLIENT_SECRET` e `USERS_API_BASE_URL` do `files-api` em `infra/compose/docker-compose.yml` e `infra/compose/.env.example`, com `USERS_API_BASE_URL` apontando para o `mock-usuarios` até a SPEC-009 ([plano, M3](plan.md#m3--consumidor-arquivos-no-users-api-sem-a-spec-009)), e o hash do segredo de `arquivos` no arquivo de hashes local do `auth-api`, como o do `chat`
- [X] T004 [P] Conferir que o `mock-arquivos` (Prism) em `infra/compose/docker-compose.yml` serve as 5 operações novas do contrato de Arquivos (`getFileUploadPolicy`, `completeFileUpload`, `renewFileUploadUrl`, `getFileUploaderOptions`, `getFileReadUrls`), para o aplicativo trabalhar em paralelo (ADR-021)
- [ ] T005 [P] Prova técnica no *development build* Android e iOS: PDF de 25 MB baixado para a memória e passado ao PDF.js dentro do `react-native-webview`, sem gravar no aparelho; registrar o resultado na descrição do PR e, se falhar, levar ao Tech Lead a reserva `react-native-pdf` ([pesquisa, R10](research.md#r10-pré-visualização-de-pdf-no-aplicativo-fr-015-e-fr-018))
- [ ] T006 [P] Prova técnica do envio com progresso: `createUploadTask` do `expo-file-system` (ou o caminho `legacy`, conforme a documentação do SDK 58) com `PUT` binário no Android e no iOS, e `XMLHttpRequest` com `upload.onprogress` na web; registrar o resultado na descrição do PR ([pesquisa, R13](research.md#r13-progresso-do-envio-fr-008))

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: domínio por finalidade, política de envio, permissões, migrações, a D1 e a camada de serviço do aplicativo

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

### Testes da base

- [X] T007 [P] Testes unitários da política de envio em `services/files-api/tests/unit/test_UploadPolicy.py`: tipos e tamanhos por finalidade (10 MB imagem, 25 MB documento e áudio, áudio até 300 s só em `chatAttachment`), documento e áudio só com `FILES_SCAN_BACKEND` configurado, `propertyPhoto` e `profilePhoto` só com imagem (ADR-015, ADR-053, item 2)
- [X] T008 [P] Testes unitários da visibilidade por finalidade em `services/files-api/tests/unit/test_FileRecordVisibility.py`, pela tabela "Quem vê cada arquivo" do [modelo de dados](data-model.md#quem-vê-cada-arquivo-filerecordis_visible_to), inclusive a foto de perfil de outra pessoa só pelo lote (D2)
- [X] T009 [P] Testes unitários das permissões por finalidade e do catálogo em `services/files-api/tests/unit/test_FilePermissions.py` e `services/files-api/tests/unit/test_RegisterPermissionCatalog.py`: `files.chatAttachments.create` para `chatAttachment`, `files.files.create` para as demais (ADR-054, item 4)
- [X] T010 [P] Testes das migrações em `services/files-api/tests/unit/test_AlembicMigrations.py`: `20261209_spec001a` alarga `content_type` e cria `ix_files_uploaders`; `20261209_spec001b` troca para `propertyPhoto` só os `general` com vínculo `property`, e o `downgrade` volta a `general`
- [X] T011 [P] Testes da rotina de órfãos por finalidade em `services/files-api/tests/unit/test_OrphanFileCleanup.py` e `services/files-api/tests/unit/test_RemoveOrphanFilesJob.py`: `propertyPhoto`, `profilePhoto` e `chatAttachment` sem vínculo há mais de 24 h são removidos; `general` liberado nunca; `general` em quarentena, sem `scan_requested_at` e com `uploaded_at` (criação do registro) há mais de 24 h (conteúdo nunca recebido), é removido, e o criado há menos de 24 h não (D1, revisão de 2026-12-09 do ADR-015). Cobre o caso de borda do registro cujo conteúdo nunca chega

### Implementação da base

- [X] T012 Acrescentar a `services/files-api/src/files_api/domain/file.py` os valores novos de `FileContentType`, `FilePurpose` (`chatAttachment` e `propertyPhoto`) e `RejectionReason` (`document_not_allowed`, `audio_not_allowed`) e reescrever `FileRecord.is_visible_to` por finalidade, conforme [data-model.md](data-model.md), campos `Arquivo.content_type`, `Arquivo.purpose` e `Arquivo.name` (obrigatório com `general`)
- [X] T013 Criar `services/files-api/src/files_api/domain/upload_policy.py` com a tabela de tipos e tamanhos por finalidade e a condição do ambiente, conforme [data-model.md](data-model.md#tipos-aceitos-por-finalidade), campo `Arquivo.size_bytes` (depende de T012)
- [X] T014 [P] Acrescentar `FILES_CHAT_ATTACHMENTS_CREATE` e a permissão exigida por finalidade em `services/files-api/src/files_api/domain/permissions.py` e o código novo em `services/files-api/src/files_api/register_permission_catalog.py`
- [X] T015 Criar a migração `services/files-api/alembic/versions/20261209_spec001a_tipos_e_responsaveis.py` e ajustar `services/files-api/src/files_api/infrastructure/database/models/file.py`, conforme [data-model.md](data-model.md), campo `Arquivo.content_type` (`VARCHAR(128)`) e índice `ix_files_uploaders`
- [X] T016 Criar a migração de dados `services/files-api/alembic/versions/20261209_spec001b_finalidade_foto_da_propriedade.py`, encadeada na `spec001a`, conforme [data-model.md](data-model.md), campo `Arquivo.purpose` (D1)
- [X] T017 Aplicar a regra por finalidade, conforme [data-model.md](data-model.md#situações-e-transições), campos `Arquivo.unlinked_at`, `Arquivo.scan_requested_at` e `Arquivo.uploaded_at` (a janela de 24 h do `general` em quarentena conta da criação do registro), em `services/files-api/src/files_api/application/orphan_cleanup.py` e no filtro do repositório em `services/files-api/src/files_api/infrastructure/repositories/postgres_file_repository.py` e `in_memory_file_repository.py` (D1; depende de T012)
- [X] T018 [P] Acrescentar `exists(key)` à porta `services/files-api/src/files_api/application/ports/object_storage.py`, a `services/files-api/src/files_api/infrastructure/storage/s3_object_storage.py` e a `services/files-api/tests/unit/storage_fakes.py`, com teste em `services/files-api/tests/unit/test_S3ObjectStorage.py`
- [X] T019 Atualizar os esquemas e literais em `services/files-api/src/files_api/api/schemas/file.py` e `services/files-api/src/files_api/api/routes/files.py`: `FilePurpose`, `FileContentType`, `ResourceType` com `chatMessage`, `sizeBytes` até 25 MB, `name` até 255 caracteres; e as respostas `UploadForbidden` (403), `FileUploadClosed` (409 `FILE_UPLOAD_CLOSED`) e `FileContentNotReceived` (409 `FILE_CONTENT_NOT_RECEIVED`) em `services/files-api/src/files_api/api/errors.py` e `services/files-api/src/files_api/application/errors.py` (ADR-019 revisado nesta branch)
- [X] T020 [P] Carregar as operações e os esquemas novos em `services/files-api/tests/contract/files_contract_support.py` e cobrir `chatMessage` em `linkFile` e `unlinkFile` em `services/files-api/tests/contract/test_file_links_contract.py`
- [X] T021 [P] Acrescentar a `services/files-api/src/files_api/settings.py` `SERVICE_CLIENT_SECRET` (obrigatório fora de `local` e `test`, ADR-031) e o cliente de Usuários (`USERS_API_BASE_URL`, timeout de 2 s, uma retentativa, circuit breaker de 5 falhas e 30 s), com testes em `services/files-api/tests/unit/test_FilesSettings.py`
- [ ] T022 [P] Acrescentar ao mock de cliente `apps/mobile/src/services/files/files-service.mock.js` e aos dados `apps/mobile/src/services/mocks/fixtures/files-fixtures.js` as operações novas, as finalidades novas, o progresso simulado e a falha no meio do envio, ligável no modo mock (FR-008, ADR-021), com testes em `apps/mobile/src/services/__tests__/files-service.test.js`
- [ ] T023 [P] Acrescentar a `apps/mobile/src/services/files/files-service.api.js` e à fachada `apps/mobile/src/services/files/files-service.js` as operações `getFileUploadPolicy`, `completeFileUpload`, `renewFileUploadUrl`, `getFileUploaderOptions` e `getFileReadUrls`, e o parâmetro `purpose` em `uploadImage`, com testes em `apps/mobile/src/services/__tests__/files-service.api.test.js`
- [ ] T024 Ler os tipos e os limites da política em `apps/mobile/src/services/files/file-types.js` e `apps/mobile/src/services/files/file-rules.js`, com a reserva "só imagens" quando a política não responde ([pesquisa, R4](research.md#r4-tipos-tamanhos-e-política-por-ambiente-adr-053-item-2)), com testes em `apps/mobile/src/features/files/__tests__/file-models.test.js` (depende de T023)
- [ ] T025 Enviar `purpose: propertyPhoto` no cadastro e na edição da propriedade em `apps/mobile/src/features/properties/components/PropertyPhotoStep/index.jsx`, com teste em `apps/mobile/src/features/properties/__tests__/photo-upload-sequence.test.js` (D1; depende de T023)

**Ponto de verificação**: base pronta; `ruff` e `pytest` do `files-api` e `npm test` do aplicativo verdes. As histórias podem começar em paralelo.

---

## Fase 3: História de usuário 1 - Enviar um arquivo em três etapas até a verificação (Prioridade: P1) 🎯 MVP

**Objetivo**: envio em três etapas, de um ou de até 10 arquivos, com política por ambiente, `createFile` por finalidade, `PUT` com progresso e `completeFileUpload`, até "Enviado e em verificação"

**Teste independente**: com o `files-api` local ou com o mock, um colaborador com `files.files.create` envia um PDF válido e chega ao ARQ 01.19

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

> Escreva estes testes primeiro e confirme que eles falham antes da implementação.

- [X] T026 [P] [US1] Teste de contrato de `getFileUploadPolicy` em `services/files-api/tests/contract/test_get_file_upload_policy_contract.py`: com e sem `FILES_SCAN_BACKEND`, e sem token (FR-002)
- [X] T027 [P] [US1] Ampliar `services/files-api/tests/contract/test_create_file_contract.py`: tipo não aceito para a finalidade e tamanho acima do limite do tipo com `VALIDATION_ERROR` e `details.field`, `name` ausente ou inválido com `general`, `chatAttachment` sem `files.chatAttachments.create` com 403 e `requiredPermission`, sem `files.files.create` com 403. Cobre US1-c3, US1-c4, US1-c5 e US1-c8 no servidor (FR-005, FR-013)
- [X] T028 [P] [US1] Teste de contrato de `completeFileUpload` em `services/files-api/tests/contract/test_complete_file_upload_contract.py`: 202 com o arquivo, 409 `FILE_CONTENT_NOT_RECEIVED` sem o objeto, 403 para quem não criou, 404, idempotência. Cobre US1-c7 no servidor
- [X] T029 [P] [US1] Testes unitários de `createFile` por finalidade em `services/files-api/tests/unit/test_FileServiceCreate.py` e de `completeFileUpload` em `services/files-api/tests/unit/test_UploadCompletion.py` (existência do objeto, só quem criou, log `file_upload_completed` com a correlação e sem o nome do arquivo)
- [X] T030 [P] [US1] Teste de integração do envio em `services/files-api/tests/integration/test_UploadCompletionIntegration.py`: `createFile` → `PUT` no armazenamento local com `Content-Type` e `sizeBytes` fixados → `completeFileUpload` com 202
- [ ] T031 [P] [US1] Testes do modelo do envio em `apps/mobile/src/features/files/__tests__/file-models.test.js`: itens, situações, limite de 10 que mantém os 10 primeiros, na ordem de escolha, e sinaliza o excesso, também quando a pessoa acrescenta arquivos a uma seleção já feita ([plano, M6](plan.md#m6--limite-de-10-contado-sobre-o-envio-inteiro)). Cobre US1-c10 no modelo
- [ ] T032 [P] [US1] Testes de tela (RNTL) do envio em `apps/mobile/src/features/files/__tests__/file-upload-flow.test.js`, com o mock de cliente: US1-c1 (indicador das três etapas e "Etapa X de 3 · cerca de 1 min"), US1-c2 (ARQ 01.07), US1-c3 (ARQ 01.08 com nome e motivo), US1-c4 (ARQ 01.09 com nome e tamanho), US1-c5 (ARQ 01.10 e 01.11, a etapa não avança), US1-c6 (a Revisão mostra nome, tipo e tamanho de cada arquivo, ARQ 01.05 e 01.06, FR-007; no envio, porcentagem e "x de y MB", sem tempo restante, botão bloqueado), US1-c8 (ARQ 01.17 com o 403 do servidor), US1-c9 (vários arquivos, cada um com nome, andamento e resultado, e a falha de um não desfaz os outros) e US1-c11 (em cada uma das três etapas, "Cancelar" encerra o envio e volta sem pop-up de confirmação, sem gravar rascunho no aparelho e sem mostrar "Continuar de onde parou?" ao reabrir, FR-014)
- [ ] T033 [P] [US1] Teste de tela (RNTL) do resultado em `apps/mobile/src/features/files/__tests__/file-upload-result.test.js`: US1-c7 (ARQ 01.19 com "Enviar outro arquivo" e "Ver arquivos", sem ação de abrir nem de baixar, sem promessa de aviso e com o texto de que o arquivo aparece em "Ver arquivos" quando for liberado, `DEC-065` q1 e `DEC-079` q3)
- [ ] T034 [P] [US1] Teste do envio binário com progresso em `apps/mobile/src/services/__tests__/upload-binary.test.js`, com o `expo-file-system` e o `XMLHttpRequest` simulados: progresso em bytes, `Content-Type` igual ao declarado e falha no meio

### Implementação da história de usuário 1

- [X] T035 [US1] Validar `createFile` pela política e pela permissão da finalidade em `services/files-api/src/files_api/application/file_service.py` (T4: `name` obrigatório com `general`; entra junto ou depois de T025, D1)
- [X] T036 [US1] Criar `services/files-api/src/files_api/application/upload_completion.py` com `completeFileUpload` (permissão de `createFile` para a finalidade do arquivo e só quem criou, conforme a tabela "Permissões" de [data-model.md](data-model.md#permissões-domainpermissionspy); existência do objeto; resposta com o arquivo na situação atual)
- [X] T037 [US1] Expor `GET /files/upload-policy` e `POST /files/{fileId}/upload-completion` em `services/files-api/src/files_api/api/routes/files.py`, com `services/files-api/src/files_api/api/presenters.py` e a injeção em `services/files-api/src/files_api/api/dependencies.py` (depende de T035 e T036)
- [ ] T038 [P] [US1] Criar `apps/mobile/src/services/files/upload-binary.js` e `apps/mobile/src/services/files/upload-binary.web.js` com o envio por `PUT` e o progresso, pelo resultado de T006
- [ ] T039 [US1] Reescrever `apps/mobile/src/features/files/file-upload-model.js` com os itens do envio (até 10), as situações e o encadeamento `createFile` → `PUT` → `completeFileUpload`, um arquivo por vez, conforme [data-model.md](data-model.md#aplicativo), modelo "Item do envio" ([pesquisa, R11](research.md#r11-vários-arquivos-e-falha-parcial-fr-003))
- [ ] T040 [US1] Etapa Arquivo em `apps/mobile/src/features/files/components/FileSelectStep/index.jsx`: `expo-document-picker` com vários arquivos e os tipos da política, `expo-image-picker` com `selectionLimit` igual às vagas que restam até 10 (M6), formatos e tamanho máximo vindos de `getFileUploadPolicy`, erros ARQ 01.07, 01.08, 01.09 e 01.12 por arquivo
- [ ] T041 [P] [US1] Etapas Detalhes e Revisão em `apps/mobile/src/features/files/components/FileDetailsStep/index.jsx` e `apps/mobile/src/features/files/components/FileReviewStep/index.jsx`: nome por arquivo, preenchido e editável, ARQ 01.10 e 01.11; nome, tipo e tamanho por arquivo (ARQ 01.03 a 01.06)
- [ ] T042 [US1] Fluxo e andamento em `apps/mobile/src/features/files/components/FileUploadFlow/index.jsx`, `apps/mobile/src/features/files/components/FileUploadProgress/index.jsx` (novo) e `apps/mobile/src/app/files/upload.jsx`: Stepper "Etapa X de 3 · cerca de 1 min", barra de ação fixa, ARQ 01.13 e 01.14, ARQ 01.17; "Cancelar" encerra o envio e volta sem pop-up e sem rascunho, e o envio não guarda nada no aparelho nem mostra o "Continuar de onde parou?" (ARQ 14.01, da SPEC-014), retirando qualquer resto do pop-up de descarte (FR-014, US1-c11, `DEC-079` q2) (depende de T038 a T041)
- [ ] T043 [US1] Estado "Enviado e em verificação" (ARQ 01.19) e resultado de vários arquivos (ARQ 01.22) em `apps/mobile/src/features/files/components/FileUploadResult/index.jsx`, com o texto da `DEC-079` q3
- [ ] T044 [US1] Aviso de limite de arquivos (ARQ 01.34, no padrão do ARQ 01.12) em `apps/mobile/src/features/files/components/FileSelectStep/index.jsx` e `apps/mobile/src/features/files/components/FileUploadAlert/index.jsx`: "Você pode enviar até 10 arquivos por vez", mantendo os 10 primeiros, e o limite escrito junto dos formatos no ARQ 01.01, "Você pode escolher até 10 arquivos de uma vez" (FR-002), com teste de tela em `apps/mobile/src/features/files/__tests__/file-upload-flow.test.js`: 12 documentos escolhidos deixam os 10 primeiros e mostram o aviso; o texto do limite aparece na etapa Arquivo. Cobre US1-c10 (depende de T040)
- [ ] T045 [US1] Conferência com o Figma: abrir os frames ARQ 01.01 a 01.17, 01.19 e 01.34 e conferir as telas prontas; registrar o resultado tela por tela na descrição do PR, e a divergência do frame com a regra como pedido à UX/UI (por exemplo, se o ARQ 01.19 ainda prometer aviso). Abrir também o ARQ 14.01, da SPEC-014 (WIREFRAME, `node-id=3179-41493`), só para o trecho que cabe a esta spec: a etapa Arquivo por baixo do aviso segue o ARQ 01.01, e o envio desta spec não mostra o aviso "Continuar de onde parou?" nem o selo "Rascunho salvo" (US1-c11, `DEC-079` q2); o aviso e o selo são conferidos pela SPEC-014

**Ponto de verificação**: a história 1 funciona sozinha: o envio chega ao ARQ 01.19 com o serviço local e com o mock.

---

## Fase 4: História de usuário 2 - Saber o resultado da verificação (Prioridade: P1)

**Objetivo**: verificação iniciada na confirmação do envio, validação própria de documento e de áudio, *fail closed* e as telas de resultado

**Teste independente**: enviar um arquivo válido e um que a verificação recusa e conferir a tela de resultado de cada um

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

- [X] T046 [P] [US2] Teste de integração da verificação imediata em `services/files-api/tests/integration/test_UploadCompletionIntegration.py`: com a rotina `files-quarantine` parada, `completeFileUpload` leva o arquivo a `released` com a varredura simulada `approve`. Cobre US2-c1
- [X] T047 [P] [US2] Testes unitários da verificação em `services/files-api/tests/unit/test_QuarantineVerification.py`: validador por família de tipo, cópia do conteúdo verificado para a chave própria, `reject` e validação recusada levam a `removed` com o `RejectionReason` só no registro interno, `no_response` e `unavailable` no prazo do ADR-023 levam a `removed` e nunca a `released`; o conteúdo que não corresponde ao tipo declarado é recusado na verificação. Cobre US2-c2, US2-c3 e US2-c4 no servidor e o caso de borda do conteúdo diferente do tipo declarado
- [X] T048 [P] [US2] Testes unitários dos validadores em `services/files-api/tests/unit/test_PdfValidator.py`, `test_OoxmlValidator.py`, `test_TextValidator.py` e `test_Mp4AudioValidator.py`, com as recusas da tabela de [pesquisa, R5](research.md#r5-validação-própria-de-documento-e-de-áudio-adr-053-item-3) (PDF criptografado, com `/JavaScript`, `/Launch` ou arquivo embutido; OOXML com macro, sem a parte principal ou acima dos limites de descompactação; texto não UTF-8 ou com byte nulo; áudio fora de `M4A`, com mais de uma trilha ou acima de 300 s)
- [X] T049 [P] [US2] Teste de integração do tempo de validação de 25 MB em `services/files-api/tests/integration/test_DocumentValidationIntegration.py`, com PDF, XLSX e áudio; o tempo vai na descrição do PR (critério de revisão do ADR-023)
- [X] T050 [P] [US2] Ampliar `services/files-api/tests/contract/test_get_file_preview_url_contract.py` e `services/files-api/tests/contract/test_get_file_contract.py`: arquivo `quarantined` não recebe URL de leitura, e `getFile` devolve só a situação, sem motivo. Cobre US2-c5 no servidor
- [ ] T051 [P] [US2] Testes do acompanhamento por arquivo (`useFileVerification`) em `apps/mobile/src/features/files/__tests__/file-verification.test.js`: uma consulta por arquivo, para ao sair da tela, 403 mantém ARQ 01.19 e para de consultar ([plano, M1](plan.md#m1--acompanhamento-do-resultado-por-quem-não-tem-filesfilesread)), 404 vai para ARQ 01.30
- [ ] T052 [P] [US2] Testes de tela (RNTL) do resultado em `apps/mobile/src/features/files/__tests__/file-upload-result.test.js`: US2-c2 (ARQ 01.20 com "Ver arquivo"), US2-c3 (ARQ 01.21 com o texto genérico, sem motivo, e "Enviar nova versão" abrindo um envio novo), US2-c4 (`removed` depois do prazo mostra o recusado), US2-c5 (em verificação nunca aparece como liberado, nem com ação de abrir), e o resultado de vários arquivos (ARQ 01.22)

### Implementação da história de usuário 2

- [X] T053 [US2] Criar a porta `services/files-api/src/files_api/application/ports/content_validator.py` e adaptar `services/files-api/src/files_api/infrastructure/images/pillow_content_inspector.py` e `pillow_jpeg_converter.py` a ela, sem mudar a regra da imagem
- [X] T054 [P] [US2] Criar os validadores `services/files-api/src/files_api/infrastructure/documents/pdf_validator.py`, `ooxml_validator.py` e `text_validator.py` (depende de T053)
- [X] T055 [P] [US2] Criar `services/files-api/src/files_api/infrastructure/media/mp4_audio_validator.py` (depende de T053)
- [X] T056 [US2] Escolher o validador pela família do tipo e copiar os bytes aprovados de documento e áudio para a chave do conteúdo verificado em `services/files-api/src/files_api/application/quarantine.py`; trocar as docstrings de `quarantine.py` e `services/files-api/src/files_api/jobs/verify_quarantine.py` para "rotina de contingência", sem `PENDENTE` (depende de T054 e T055)
- [X] T057 [US2] Rodar `QuarantineVerification.verify` depois da resposta de `completeFileUpload`, numa tarefa em segundo plano do FastAPI, em `services/files-api/src/files_api/application/upload_completion.py` e `services/files-api/src/files_api/api/routes/files.py` ([pesquisa, R1](research.md#r1-confirmação-do-fim-do-envio-t1); depende de T036 e T056)
- [ ] T058 [US2] Um acompanhamento por arquivo em `apps/mobile/src/features/files/useFileVerification.js`, com o tratamento do 403 de M1
- [ ] T059 [US2] Estados "Arquivo liberado" (ARQ 01.20) e "Arquivo recusado" (ARQ 01.21) e a situação de cada arquivo no ARQ 01.22 em `apps/mobile/src/features/files/components/FileUploadResult/index.jsx`; "Enviar nova versão" abre um envio novo (FR-012, DOC-076 q1)
- [ ] T060 [US2] Conferência com o Figma: frames ARQ 01.19 a 01.22, tela por tela, com o resultado na descrição do PR

**Ponto de verificação**: as histórias 1 e 2 funcionam de forma independente; o quickstart, cenários 3, 4, 6 e 7, passa.

---

## Fase 5: História de usuário 3 - Tentar de novo depois de uma falha no envio (Prioridade: P2)

**Objetivo**: falha total e parcial, nova tentativa no mesmo registro e nova URL de escrita. "Cancelar" sem pop-up (FR-014) é o cenário 11 da História 1 e fica na Fase 3 (T032 e T042)

**Teste independente**: simular no mock a falha no meio do envio e conferir a tela de falha e a nova tentativa

### Testes da história de usuário 3 (ao menos um por cenário de aceite) ⚠️

- [ ] T061 [P] [US3] Teste de contrato de `renewFileUploadUrl` em `services/files-api/tests/contract/test_renew_file_upload_url_contract.py`: nova URL para o mesmo `fileId`, 409 `FILE_UPLOAD_CLOSED` depois de pedida a verificação ou com o arquivo `removed`, 403 para quem não criou, 404. Cobre US3-c2 no servidor
- [ ] T062 [P] [US3] Testes unitários de `renewFileUploadUrl` em `services/files-api/tests/unit/test_FileServiceRenewUploadUrl.py`
- [ ] T063 [P] [US3] Testes de tela (RNTL) da falha em `apps/mobile/src/features/files/__tests__/file-upload-retry.test.js`, com a falha do mock: US3-c1 (ARQ 01.15 mantém o arquivo e o nome; ARQ 01.16 quando só parte falha), US3-c2 ("Tentar de novo" repete só os que falharam, sem novo `createFile`; tenta `completeFileUpload` antes de reenviar; pede `renewFileUploadUrl` se a URL venceu)

### Implementação da história de usuário 3

- [ ] T064 [US3] Implementar `renewFileUploadUrl` (permissão de `createFile` para a finalidade e só quem criou) em `services/files-api/src/files_api/application/file_service.py` e expor `POST /files/{fileId}/upload-url` em `services/files-api/src/files_api/api/routes/files.py` (campo `Arquivo.scan_requested_at` de [data-model.md](data-model.md) fecha a renovação)
- [ ] T065 [US3] Nova tentativa no mesmo `fileId` em `apps/mobile/src/features/files/file-upload-model.js`: confirmar antes de reenviar, reenviar pela URL vigente ou pedir outra ([pesquisa, R2](research.md#r2-url-de-escrita-e-nova-tentativa-t2))
- [ ] T066 [US3] Estados ARQ 01.15 e 01.16 em `apps/mobile/src/features/files/components/FileUploadFlow/index.jsx` e `apps/mobile/src/features/files/components/FileUploadAlert/index.jsx`, mantendo o arquivo escolhido e o nome preenchido
- [ ] T067 [US3] Conferência com o Figma: frames ARQ 01.15 e 01.16, com o resultado na descrição do PR

**Ponto de verificação**: a falha no mock não perde o arquivo nem o nome, e a nova tentativa não cria registro (quickstart, cenários 8 e 9).

---

## Fase 6: História de usuário 4 - Pré-visualizar um arquivo liberado e entender cada estado (Prioridade: P2)

**Objetivo**: visibilidade por finalidade no servidor, PDF pelo PDF.js e os estados ARQ 01.23 a 01.31

**Teste independente**: abrir arquivos liberado, em verificação, sem permissão, indisponível e com acesso expirado e conferir cada tela

### Testes da história de usuário 4 (ao menos um por cenário de aceite) ⚠️

- [ ] T068 [P] [US4] Ampliar `services/files-api/tests/contract/test_get_file_contract.py` e `test_get_file_preview_url_contract.py`: `propertyPhoto`, `profilePhoto` e `chatAttachment` de outra pessoa respondem como o contrato manda; documento liberado sem URL de pré-visualização onde o contrato diz; sem `files.files.read` com 403. Cobre US4-c5 e US4-c7 no servidor
- [ ] T069 [P] [US4] Testes unitários em `services/files-api/tests/unit/test_FileQueryService.py` e `test_FileReadUrlService.py` com a visibilidade por finalidade
- [ ] T070 [P] [US4] Testes de tela (RNTL) da pré-visualização em `apps/mobile/src/features/files/__tests__/file-preview.test.js`: US4-c1 (imagem, ARQ 01.23, inclusive a HEIC convertida para JPEG na entrada, FR-018, e PDF com o `PdfPreview` simulado, ARQ 01.24: topo, área e "Informações"), US4-c2 (XLSX com "Prévia indisponível", ARQ 01.25), US4-c3 (ARQ 01.27, sem conteúdo), US4-c4 (ARQ 01.26), US4-c5 (ARQ 01.28 com "Voltar para arquivos"), US4-c6 (ao vencer `expiresAt`, o conteúdo some e aparece ARQ 01.29, sem "Solicitar novo acesso"), US4-c7 (ARQ 01.30) e US4-c8 (ARQ 01.31 com "Tentar novamente"); nenhuma ação de baixar em nenhum estado
- [ ] T071 [P] [US4] Teste do componente de PDF em `apps/mobile/src/features/files/__tests__/pdf-preview.test.js`, com a WebView simulada: recebe os bytes, sem cache e sem navegação externa, descarta os bytes ao expirar, sem barra de ferramentas nem "baixar" ([plano, M4](plan.md#m4--pré-visualização-de-pdf-teste-automatizado-e-verificação-manual))
- [ ] T072 [US4] Verificação manual de US4-c1 com PDF real no *development build* Android e iOS e na web (páginas exibidas, nada gravado no aparelho, sem "baixar"); resultado na descrição do PR (M4)

### Implementação da história de usuário 4

- [ ] T073 [US4] Aplicar `FileRecord.is_visible_to` por finalidade em `services/files-api/src/files_api/application/file_query_service.py` e `services/files-api/src/files_api/application/file_read_url_service.py`
- [ ] T074 [P] [US4] Criar `apps/mobile/src/features/files/components/PdfPreview/index.jsx` (WebView com página HTML local e `pdfjs-dist`) e `apps/mobile/src/features/files/components/PdfPreview/index.web.jsx` (PDF.js direto), com o PDF baixado para a memória pela URL assinada ([pesquisa, R10](research.md#r10-pré-visualização-de-pdf-no-aplicativo-fr-015-e-fr-018))
- [ ] T075 [US4] Estados da pré-visualização em `apps/mobile/src/features/files/file-preview-model.js` e `apps/mobile/src/app/files/[id]/index.jsx`, com `apps/mobile/src/features/files/components/FileStateMessage/index.jsx` e `FileInfoCard/index.jsx`: imagem, PDF, formato sem pré-visualização e os estados de ARQ 01.26 a 01.31 (depende de T074)
- [ ] T076 [US4] Conferência com o Figma: frames ARQ 01.23 a 01.31, tela por tela, com o resultado na descrição do PR

**Ponto de verificação**: cada estado da pré-visualização aparece na situação correspondente (SC-005), e o acesso expirado cai em ARQ 01.29 (SC-006).

---

## Fase 7: História de usuário 5 - Ver quem enviou o arquivo e URLs de leitura em lote (Prioridade: P3)

**Objetivo**: nome de quem enviou resolvido em Usuários, opções do filtro "Responsável pelo envio" e `getFileReadUrls` (FR-022, `DEC-065` q5), com a regra da foto de perfil da D2

**Teste independente**: com arquivos de dois colaboradores, conferir o nome na lista e no detalhe e as opções do filtro; pedir as URLs de 3 arquivos em lote

### Testes da história de usuário 5 (ao menos um por cenário de aceite) ⚠️

- [ ] T077 [P] [US5] Testes unitários do cliente de Usuários e do token de serviço em `services/files-api/tests/unit/test_UsersApiLookup.py` e `services/files-api/tests/unit/test_ServiceToken.py`: até 100 identificadores por chamada, timeout, uma retentativa, circuit breaker, falha devolve sem nomes e registra `users_lookup_failed` com a correlação e sem o nome; a chamada leva o identificador de correlação da requisição
- [ ] T078 [P] [US5] Ampliar `services/files-api/tests/contract/test_get_file_contract.py` e `services/files-api/tests/contract/test_search_files_contract.py`: `uploadedByName` presente com Usuários respondendo e ausente sem resposta, sem falhar; `searchFiles` só com `general` liberado, sem o arquivo em quarentena cujo envio ou verificação ficou pela metade. Cobre US5-c1 no servidor e o caso de borda do aplicativo fechado durante o envio ou a verificação (`DEC-079` q3, `DEC-011` q1)
- [ ] T079 [P] [US5] Teste de contrato de `getFileUploaderOptions` em `services/files-api/tests/contract/test_get_file_uploader_options_contract.py`: agrupado por quem enviou, ordenado pelo envio mais recente, paginado (padrão 20, máximo 100), com os nomes. Cobre US5-c2 no servidor
- [ ] T080 [P] [US5] Teste de contrato de `getFileReadUrls` em `services/files-api/tests/contract/test_get_file_read_urls_contract.py`: só os liberados que a pessoa pode receber, na ordem pedida, repetido volta uma vez, validade de 15 minutos, 0 ou 101 identificadores e identificador acima de 64 caracteres com 400; foto de perfil de outra pessoa entregue a quem tem só a sessão ativa, sem permissão `files.*`, e sem token com 401. Cobre US5-c3 (FR-022)
- [ ] T081 [P] [US5] Testes unitários de `getFileReadUrls` em `services/files-api/tests/unit/test_FileReadUrlsService.py`: `general` com `files.files.read`; `propertyPhoto` e `chatAttachment` só para quem enviou; foto de perfil de outra pessoa a qualquer pessoa autenticada se `released` e com vínculo `userProfile` vigente, e a trocada (sem vínculo vigente) não (D2). Cobre US5-c3 (FR-022)
- [ ] T082 [P] [US5] Teste de integração em `services/files-api/tests/integration/test_PostgresIntegration.py`: o lote faz uma consulta ao banco, e `getFileUploaderOptions` usa `ix_files_uploaders`; e em `services/files-api/tests/integration/test_UsersLookupIntegration.py`, o cliente de Usuários contra o `mock-usuarios`
- [ ] T083 [P] [US5] Testes de tela (RNTL) em `apps/mobile/src/features/files/__tests__/file-screens.test.js`: US5-c1 ("Enviado por <nome>" na lista e no detalhe, ARQ 01.32, e sem o nome quando ele não vem) e US5-c2 (opções do filtro "Responsável pelo envio" não vazias, ARQ 01.33)
- [ ] T084 [P] [US5] Testes do gancho `useFileReadUrls` em `apps/mobile/src/features/files/__tests__/file-read-urls.test.js`: uma chamada por página, pede de novo perto de `expiresAt`, não guarda a URL além dele, iniciais enquanto a foto não chega (ADR-049). Cobre US5-c3 no aplicativo

### Implementação da história de usuário 5

- [ ] T085 [P] [US5] Criar a porta `services/files-api/src/files_api/application/ports/user_directory.py` e os clientes `services/files-api/src/files_api/infrastructure/clients/service_token.py` e `services/files-api/src/files_api/infrastructure/clients/users_api_lookup.py`, copiando o padrão do `chat-api` (inclusive a propagação do identificador de correlação, princípio V) e o circuit breaker do próprio `files-api`; ligar em `services/files-api/src/files_api/main.py` ([pesquisa, R6](research.md#r6-nome-de-quem-enviou-t3))
- [ ] T086 [US5] Nome de quem enviou em `getFile` e em `searchFiles`, uma chamada por resposta, e `searchFiles` só com `general`, em `services/files-api/src/files_api/application/file_query_service.py`, `services/files-api/src/files_api/application/file_search_service.py` e no repositório (depende de T085)
- [ ] T087 [US5] Criar `services/files-api/src/files_api/application/file_uploader_options.py`, a consulta agrupada por `Arquivo.uploaded_by_id` ([data-model.md](data-model.md), índice `ix_files_uploaders`) no repositório e a rota `GET /files/uploaders` em `services/files-api/src/files_api/api/routes/files.py` ([pesquisa, R7](research.md#r7-opções-do-filtro-responsável-pelo-envio-fr-020); depende de T085)
- [ ] T088 [US5] Leitura em lote no repositório (`WHERE id IN (...)`) e `getFileReadUrls` em `services/files-api/src/files_api/application/file_read_url_service.py`, com a rota `POST /files/read-urls` em `services/files-api/src/files_api/api/routes/files.py` ([pesquisa, R9](research.md#r9-urls-de-leitura-em-lote-dec-025-q2-e-q3-adr-049-dec-065-q5))
- [ ] T089 [US5] Incluir `arquivos` entre os consumidores de `lookupUsersByIds` em `services/users-api/src/users_api/api/internal_auth.py`, com o teste de contrato do consumidor no `users-api`. **Só se a SPEC-009 tiver merge antes do fim da implementação; senão sai desta spec e vai como pedido ao PR da SPEC-009 ([plano, M3](plan.md#m3--consumidor-arquivos-no-users-api-sem-a-spec-009))**
- [ ] T090 [P] [US5] `getFileUploaderOptions` real em `apps/mobile/src/features/files/useFileUploaderOptions.js` e "Enviado por" em `apps/mobile/src/features/files/components/FileCard/index.jsx`, `FileFilterPanel/index.jsx` e `apps/mobile/src/features/files/file-presentation.js`
- [ ] T091 [P] [US5] Criar `apps/mobile/src/features/files/useFileReadUrls.js` para as listas; a troca das listas de pessoas para a foto não é desta spec
- [ ] T092 [US5] Conferência com o Figma: frames ARQ 01.32 e 01.33, com o resultado na descrição do PR

**Ponto de verificação**: os nomes aparecem e somem sem quebrar a tela quando Usuários não responde; o lote devolve só os liberados (quickstart, cenários 13 e 14).

---

## Fase 8: Acabamento e assuntos transversais

**Objetivo**: documentação técnica, validações completas e a descrição do PR

- [ ] T093 [P] Atualizar `services/files-api/README.md` (variáveis novas, verificação imediata e rotina de contingência) e `apps/mobile/docs/mocks.md` (progresso e falha simulados)
- [ ] T094 Conferir que o código segue o contrato de Arquivos e que o contrato não precisa de ajuste; se precisar, alterar `docs/04-contratos/openapi/arquivos.openapi.yaml` na mesma branch e validar com `npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/arquivos.openapi.yaml`
- [ ] T095 Rodar `python -m ruff check services/files-api/src services/files-api/tests`, `python -m pytest services/files-api`, `npm --prefix apps/mobile test` e `npm --prefix apps/mobile run lint`, e as verificações de `apps/mobile/AGENTS.md`
- [ ] T096 Percorrer o [quickstart.md](quickstart.md), cenários 1 a 17, e medir o tempo de um envio de ponta a ponta em conexão estável (SC-001, até 2 minutos) e o p95 de `getFileReadUrls` com 100 identificadores (meta do plano); registrar na descrição do PR
- [ ] T097 Montar a descrição do PR: conferência com o Figma tela por tela (T045, com o ARQ 01.34 e o trecho do ARQ 14.01; T060, T067, T076, T092), verificações manuais (T005, T006, T072), tempo de validação de 25 MB (T049), as decisões M1 a M6 do plano no formato Decisão / Motivo / Como desfazer e a situação de T089 (SPEC-009)

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências. T005 e T006 são provas e vêm antes das telas de PDF (T074) e do envio binário (T038)
- **Base (Fase 2)**: depende da Preparação; bloqueia todas as histórias
- **Histórias (Fases 3 a 7)**: dependem da Base
  - US1 e US2 são P1. A US2 usa `completeFileUpload` da US1 (T036) para iniciar a verificação (T057), mas os validadores (T053 a T056) começam em paralelo com a US1
  - US3 depende do fluxo do envio da US1 (T039 e T042)
  - US4 e US5 só dependem da Base
- **Acabamento (Fase 8)**: depois das histórias

### Dependências fora da lista

- **T089** espera o merge da SPEC-009 (M3)
- **T035** (`name` obrigatório) entra junto ou depois de **T025** (`propertyPhoto` no aplicativo), pela D1

### Dentro de cada história

- Os testes são escritos primeiro e falham antes da implementação
- Domínio antes dos casos de uso; casos de uso antes das rotas; serviço do aplicativo antes das telas
- A conferência com o Figma fecha cada história com tela

### Oportunidades de paralelismo

- Fase 1: T001 a T006 todas em paralelo
- Fase 2: os testes T007 a T011 em paralelo; no aplicativo, T022 e T023 em paralelo com todo o backend
- Terminada a Base, o backend da US1 e da US2 (validadores) e o aplicativo da US4 e da US5 podem andar ao mesmo tempo, com o mock do aplicativo e o Prism

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Testes da US1 juntos:
Tarefa: "T026 Teste de contrato de getFileUploadPolicy em services/files-api/tests/contract/test_get_file_upload_policy_contract.py"
Tarefa: "T028 Teste de contrato de completeFileUpload em services/files-api/tests/contract/test_complete_file_upload_contract.py"
Tarefa: "T032 Testes de tela do envio em apps/mobile/src/features/files/__tests__/file-upload-flow.test.js"

# Backend e aplicativo juntos:
Tarefa: "T036 completeFileUpload em services/files-api/src/files_api/application/upload_completion.py"
Tarefa: "T038 upload-binary.js e upload-binary.web.js em apps/mobile/src/services/files/"
```

## Exemplo de paralelismo: história de usuário 2

```bash
Tarefa: "T054 Validadores de documento em services/files-api/src/files_api/infrastructure/documents/"
Tarefa: "T055 Validador de áudio em services/files-api/src/files_api/infrastructure/media/mp4_audio_validator.py"
Tarefa: "T052 Testes de tela do resultado em apps/mobile/src/features/files/__tests__/file-upload-result.test.js"
```

---

## Estratégia de implementação

### MVP primeiro (histórias 1 e 2, ambas P1)

1. Fase 1 e Fase 2
2. Fase 3 (US1): o envio chega ao ARQ 01.19
3. Fase 4 (US2): o resultado aparece, e documento e áudio passam pela validação própria
4. **Parar e validar** com o quickstart, cenários 1 a 7 e 10

### Entrega incremental

1. Base → US1 → US2 (MVP)
2. US3 (nova tentativa) → US4 (pré-visualização) → US5 (quem enviou e lote)
3. Tudo na mesma branch e no mesmo PR; o PR passa a pronto para revisão quando a Fase 8 termina

---

## Cobertura dos cenários de aceite

| Cenário | Teste automatizado | Verificação manual |
| --- | --- | --- |
| US1-c1 | T032 | T045 |
| US1-c2 | T032 | — |
| US1-c3 | T027, T032 | — |
| US1-c4 | T027, T032 | — |
| US1-c5 | T027, T032 | — |
| US1-c6 | T032, T034 | — |
| US1-c7 | T028, T030, T033 | — |
| US1-c8 | T027, T032 | — |
| US1-c9 | T031, T032 | — |
| US1-c10 (`DEC-079` q1) | T031, T044 | T045 (ARQ 01.34) |
| US1-c11 (FR-014, `DEC-079` q2) | T032 | T045 (trecho do ARQ 14.01) |
| US2-c1 | T046 | — |
| US2-c2 | T047, T052 | — |
| US2-c3 | T047, T048, T052 | — |
| US2-c4 | T047, T052 | — |
| US2-c5 | T050, T052 | — |
| US3-c1 | T063 | — |
| US3-c2 | T061, T062, T063 | — |
| US4-c1 | T070, T071 | T072 |
| US4-c2 | T070 | — |
| US4-c3 | T070 | — |
| US4-c4 | T070 | — |
| US4-c5 | T068, T070 | — |
| US4-c6 | T070 | — |
| US4-c7 | T068, T070 | — |
| US4-c8 | T070 | — |
| US5-c1 | T078, T083 | — |
| US5-c2 | T079, T083 | — |
| US5-c3 (FR-022, com a D2) | T080, T081, T082, T084 | — |

Casos de borda que viraram comportamento: registro cujo conteúdo nunca chega (T011), aplicativo fechado durante o envio ou a verificação (T078, quickstart 4), conteúdo diferente do tipo declarado (T047), vários arquivos com falha parcial (T032, T063), verificação que termina com a tela aberta ou fechada (T051), HEIC (T070) e documento sem pré-visualização (T070).

Fora desta lista, por decisão: o cenário 3 da História 3 e o "Continuar de onde parou?" do envio (ARQ 14.01, da SPEC-014; `DEC-079` q2), a História 6 e o FR-021 (`DEC-065` q3), o aviso de liberação (SPEC-040) e o download (`DEC-065` q4).

## Observações

- Tarefas [P] mexem em arquivos diferentes e não dependem de tarefa pendente
- Cada história pode ser concluída e testada sozinha, com o mock do aplicativo e o Prism
- Faça commit a cada tarefa ou grupo lógico de tarefas, na branch `feat/SPEC-001-envio-e-previa-de-arquivo`
- Dúvida durante a implementação vai ao Tech Lead como proposta de ajuste do `plan.md`
