---

description: "Lista de tarefas da SPEC-002 — Acesso por pastas em Arquivos"
---

# Tarefas: Acesso por pastas em Arquivos

**Entrada**: documentos de desenho em `specs/002-acesso-por-pastas/`

**Tarefa no Suricato**: SPEC-002 — Acesso por pastas em Arquivos. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md), [quickstart.md](quickstart.md) e o [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml), o [de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml) e o [de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml).

**Testes**: cada cenário de aceite do `spec.md` e cada cenário dos ajustes abaixo tem ao menos uma tarefa de teste automatizado (`tests/unit`, `tests/contract` ou `tests/integration` no serviço; Jest e React Native Testing Library no aplicativo). O que não pode ser automatizado, como a conferência com o Figma, tem a verificação manual descrita, e o resultado vai na descrição do PR (princípio VI da constituição). A [matriz de cobertura](#matriz-de-cobertura) liga cada cenário às tarefas.

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US6)
- **⏳ En**: a tarefa espera a dependência externa `En` (tabela abaixo)

## Dependências externas

| Código | Espera | Tarefas |
| --- | --- | --- |
| **E1** | Existir um perfil além do `admin` (`DEC-066` q1). No MVP só há o administrador, que não vê o conteúdo das pastas | **Todas as tarefas de código desta lista** (T001 em diante). O planejamento não espera |
| **E2** | Merge da SPEC-013 (`property_managers`) e da SPEC-009 (`property_sector_managers`) na `dev` | T110, T112, T113 a T116 e T118 (`getUserManagedUnits` no `org-api`). Até lá, o `files-api` usa o mock do Prism (ADR-021) |
| **E3** | Merge da SPEC-009 na `dev` | T111, T112, T117 e T118 (`listPropertyDirectory` no `org-api`). Até lá, o mock do Prism |
| **E4** | SPEC-040 — notificação do aplicativo (`DEC-060`) | T100 a T102 (aviso aos responsáveis, FR-018, ARQ 02.43 e 02.44). Até lá, a abertura fica só na auditoria e o SC-004 é cumprido em parte (ADR-054, Consequências) |
| **E5** | Frame da UX/UI da pasta compartilhada sem a pasta-mãe no início de Arquivos (`DEC-081` q1; o frame ainda não existe) | T051 e o item correspondente de T054 |
| **E7** | Frame da UX/UI do ponto de partida do envio, dentro de uma pasta ou na raiz, com o nome da pasta de destino na etapa Detalhes (`DEC-066` q3) | T052 e o item correspondente de T054 |
| **E6** | O código da SPEC-001 nesta branch (o Tech Lead traz a `feat/SPEC-001-envio-e-previa-de-arquivo` no fim), com a migração `20261209_spec001b`, `getFileReadUrls`, `getFileUploaderOptions` e o `createFile` com `name` | T011, T018, T019, T036 e T040 a T043; por consequência, tudo o que usa o banco do `files-api` (T022, T028, T029 e os testes de integração), porque a migração encadeia na `20261209_spec001b`. O domínio, os clientes e o aplicativo sobre o mock não esperam |

## Ajustes do `spec.md` tratados como vigentes

Decididos e tratados como vigentes; a PO os aplica. As tarefas e os testes já os seguem. Os códigos `AJ-nn` valem só nesta spec.

**Atualização de 2026-12-09, depois do commit `1fda4cf2` da PO (`DEC-066`):** já estão no `spec.md` o AJ-01 (premissa), o AJ-02 (FR-020 e cenário 8 da História 1), o AJ-03 (FR-019 e cenário 9), o AJ-04 (FR-021 e cenário 7) e o AJ-05 (cenário 2 da História 2). O AJ-04 ficou diferente do previsto: o destino é a pasta em que o envio começou, ou "Arquivos fora de pastas" se começou na raiz, sem escolha de pasta, e a etapa Detalhes mostra o nome da pasta de destino; o ponto de partida tem frame a desenhar (E7). Faltam o AJ-06 e os AJ-07 a AJ-12 (`DEC-080`, `DEC-081` e D1).

| Código | Origem | Ajuste | Cenário de aceite tratado como vigente |
| --- | --- | --- | --- |
| AJ-01 | `DEC-066` q1 | Premissa: a implementação espera um perfil além do `admin` | — (dependência E1) |
| AJ-02 | `DEC-066` q2 | FR nova: "Arquivos fora de pastas" (ARQ 02.01) | **US1-A**: Dado um arquivo `general` sem pasta, quando quem tem `files.files.read` abre o início de Arquivos, então o arquivo aparece em "Arquivos fora de pastas", com a regra atual de leitura (ADR-054, item 6) |
| AJ-03 | `DEC-066` q2 | FR nova: renomear pasta (ARQ 02.09 e 02.12), com o item no histórico | **US1-B**: Dado quem tem `files.files.create` e acesso à pasta, quando a renomeia, então o novo nome aparece e a mudança fica no histórico funcional e em "Alterações de cadastro"; com nome repetido no mesmo nível, recusa (ARQ 02.11) |
| AJ-04 | `DEC-066` q3 | FR-021: o envio grava na pasta em que começou, ou em "Arquivos fora de pastas" se começou na raiz; Detalhes mostra a pasta de destino (`folderId` em `createFile`) | **US1-C**: Dado quem tem `files.files.create` e acesso à pasta, quando envia um arquivo com a pasta de destino, então o arquivo nasce na pasta e segue o acesso dela; sem acesso à pasta, o envio é negado |
| AJ-05 | `DEC-066` q2 | Sai a contagem de pessoas antes de salvar (ARQ 02.17, 02.23, 02.24 e 02.28); o "alcance da retirada" do cenário 2 da História 2 vira a confirmação da retirada | **US2-c2 ajustado**: antes de retirar, a tela pede confirmação, sem contagem de pessoas |
| AJ-06 | `DEC-066` | A premissa da permissão da Diretoria e da auditoria cita o ADR-054 (itens 4, 5 e 10) | — (texto) |
| AJ-07 | `DEC-080` q2 | FR-001: só os responsáveis da unidade dona, com `files.files.create`, criam pastas e subpastas; cenários 1 e 2 da História 1 passam a "responsável da unidade"; o botão de criar só aparece para quem pode criar | **US1-c1 e US1-c2 ajustados** e **US1-D**: Dado quem tem `files.files.create` e não é responsável da unidade dona, quando tenta criar pasta ou subpasta, então é negado (403 `unitManager`) e a tela não mostra a criação |
| AJ-08 | `DEC-080` q1 | FR-002: a subpasta é da unidade dona da pasta-mãe | **US1-E**: Dado uma pasta do Financeiro, quando um responsável dela cria uma subpasta, então a subpasta é do Financeiro, qualquer que seja o vínculo oficial de quem cria |
| AJ-09 | `DEC-080` q3 | FR-014: o arquivo que passa a ter acesso próprio começa com cópia das concessões vigentes da pasta | **US2-A**: Dado uma pasta com concessões vigentes, quando o responsável deixa um arquivo com acesso próprio, então o arquivo começa com a cópia dessas concessões, ninguém perde o acesso pela troca, e as mudanças seguintes na pasta não valem para ele (ARQ 02.27 e 02.28) |
| AJ-10 | `DEC-081` q1 | A subpasta acessível cuja pasta-mãe a pessoa não acessa aparece no início, com as pastas da raiz, sem caminho e com o nome da unidade dona (`sharedWithoutParent`, `ownerUnit`) | **US1-F**: Dado uma subpasta concedida a quem não acessa a pasta-mãe, quando ele abre o início de Arquivos, então a subpasta aparece com as pastas da raiz, sem o caminho e com o nome da unidade dona |
| AJ-11 | `DEC-081` q2 | O nome não se repete no mesmo nível, sem diferenciar maiúsculas de minúsculas (raiz: mesma unidade dona; subpasta: irmãs), ARQ 02.11 | **US1-G**: Dado uma pasta "Notas fiscais", quando alguém cria "notas FISCAIS" no mesmo nível, então é recusado; em outro nível ou noutra unidade dona na raiz, é aceito |
| AJ-12 | D1 do plano | A tela de conceder (ARQ 02.22) e os nomes de perfil, propriedade e setor vêm de `getFolderGrantOptions`, `listRoleDirectory` e `listPropertyDirectory` | **US2-B**: Dado o responsável da unidade dona, sem `users.roles.read` nem `structures.*.read`, quando abre a tela de conceder, então vê os perfis (sem o `admin`), as propriedades e os setores ativos com os nomes |

## Convenções de caminho

- `files-api`: `services/files-api/src/files_api/` e `services/files-api/tests/`
- `users-api`: `services/users-api/src/users_api/` e `services/users-api/tests/`
- `org-api`: `services/org-api/src/org_api/` e `services/org-api/tests/`
- Aplicativo: `apps/mobile/src/`
- Casos de acesso compartilhados entre o avaliador e o SQL: `services/files-api/tests/support/access_cases.py` ([pesquisa, R4](research.md#r4-predicado-de-visibilidade))

---

## Fase 1: Preparação (infraestrutura compartilhada)

**Objetivo**: configuração, gateway e mocks para frontend e backend trabalharem em paralelo. ⏳ E1

- [ ] T001 Conferir E1 e E6 antes de começar e registrar na descrição do PR: o perfil além do `admin` que existe e a presença de `20261209_spec001b` em services/files-api/alembic/versions/ (sem E6, começar só pelas tarefas que não a pedem)
- [ ] T002 [P] Acrescentar `ORG_API_BASE_URL`, timeout de 2 s e uma retentativa do cliente de Estrutura em services/files-api/src/files_api/settings.py e services/files-api/.env.example, com o teste em services/files-api/tests/unit/test_FilesSettings.py
- [ ] T003 [P] Em infra/compose/docker-compose.yml, apontar `ORG_API_BASE_URL` do `files-api` para o mock do Prism de Estrutura Organizacional e conferir que os mocks de Usuários e de Estrutura servem `getUserAuthorization`, `getUserOfficialLink`, `listRoleDirectory`, `getUserManagedUnits`, `listPropertyDirectory` e `lookupPropertiesByIds` (ADR-021)
- [ ] T004 [P] Encaminhar `^/api/v1/(files|folders)(/|$)` ao `files-api` em infra/compose/gateway/nginx.conf ([pesquisa, R12](research.md#r12-caminho-folders-e-gateway))
- [ ] T005 [P] Criar o mock de cliente das 15 operações de pasta e dos campos novos de `searchFiles` e `createFile` em apps/mobile/src/services/files/folders-service.mock.js, a partir dos exemplos do contrato, com o teste em apps/mobile/src/services/__tests__/folders-service.test.js

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: modelo de dados, avaliador de acesso, contexto de acesso, auditoria e `includedInAdmin`. ⏳ E1

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

### Testes da base

- [ ] T006 [P] Escrever os casos de acesso compartilhados em services/files-api/tests/support/access_cases.py: os 4 caminhos do ADR-054 (Diretoria, responsável da unidade dona, concessão `role`/`property`/`propertySector`/`user`, emergência do `admin`), o responsável da propriedade-sede negado na pasta de setor (FR-005), a subpasta sem herança (FR-009), a concessão individual e a emergência pela hora da consulta (T11), o arquivo `folder` e `own`, a pessoa com mais de um caminho o arquivo `general` fora de pastas e a pasta cuja unidade dona não tem responsável (só a Diretoria e a emergência acessam)
- [ ] T007 [P] Testes unitários do avaliador com os casos de T006, inclusive a razão da negação (`folderAccess`, `unitManager`, `adminOnly`, `ownerUnit`), em services/files-api/tests/unit/test_AccessEvaluator.py
- [ ] T008 [P] Testes unitários da pasta (regras de `data-model.md` `folders.name`; unidade dona na raiz: propriedade no hotel, setor na propriedade na sede; subpasta com a unidade dona da pasta-mãe, AJ-08) em services/files-api/tests/unit/test_FolderDomain.py
- [ ] T009 [P] Testes unitários do acesso de emergência (1 hora, vigência, sem prorrogação, FR-015) em services/files-api/tests/unit/test_EmergencyAccessDomain.py
- [ ] T010 [P] Testes unitários dos clientes, com token de serviço, propagação do identificador de correlação (princípio V), timeout, retentativa, *circuit breaker* e *fail closed*: services/files-api/tests/unit/test_UsersApiAccessClient.py (`getUserAuthorization` lendo só `roles`, `getUserOfficialLink`, `listRoleDirectory`) e services/files-api/tests/unit/test_OrgApiManagedUnitsClient.py (`getUserManagedUnits` com listas vazias para pessoa desconhecida, `lookupPropertiesByIds`, `listPropertyDirectory`)
- [ ] T011 [P] Testes da migração `20261210_spec002a` (encadeia na `20261209_spec001b`, só acrescenta; arquivos existentes com `folder_id` nulo e `access_mode = folder`) em services/files-api/tests/unit/test_AlembicMigrations.py ⏳ E6
- [ ] T012 [P] Testes unitários do contexto de acesso: as 3 consultas em paralelo, nenhuma consulta para o arquivo fora de pastas nem para quem tem `files.folders.readAll`, duas consultas seguidas consultam duas vezes (sem cache, SC-002) e a fonte fora do ar marcada como indisponível, em services/files-api/tests/unit/test_AccessContextService.py
- [ ] T013 [P] Testes unitários da auditoria de acesso ("Acesso excepcional a arquivos" e "Alterações de cadastro", ADR-054, item 10; motivo e nome fora do log técnico) em services/files-api/tests/unit/test_StructuredLogAccessAuditLog.py
- [ ] T014 [P] `users-api`: testes de `includedInAdmin` (padrão verdadeiro; o `admin` não recebe a permissão com falso em `getUserAuthorization`; outro perfil que a tenha a recebe; mudar o campo invalida o cache dos usuários com `admin`) em services/users-api/tests/unit/test_RegisterPermissionCatalog.py e services/users-api/tests/contract/test_authorization_contract.py
- [ ] T015 [P] Teste de contrato dos códigos novos (`FOLDER_ACCESS_DENIED` com `details.reason` e sem `requiredPermission`, os outros 6 códigos e `ServiceUnavailable`, ADR-019) em services/files-api/tests/contract/test_folder_errors_contract.py

### Implementação da base

- [ ] T016 [P] `FILES_FOLDERS_READ_ALL` em services/files-api/src/files_api/domain/permissions.py e `files.folders.readAll`, sem escopo (FR-004), com `includedInAdmin: false` em services/files-api/src/files_api/register_permission_catalog.py, com o teste em services/files-api/tests/unit/test_RegisterPermissionCatalog.py
- [ ] T017 [P] Criar `Folder` e as regras de nome e de unidade dona em services/files-api/src/files_api/domain/folder.py (`data-model.md` `folders.name`, `folders.parent_id`, `folders.owner_property_id`, `folders.owner_sector_id`)
- [ ] T018 Acrescentar `folder_id` e `access_mode` a services/files-api/src/files_api/domain/file.py (`data-model.md` `files.folder_id`, `files.access_mode`) ⏳ E6
- [ ] T019 Criar a migração services/files-api/alembic/versions/20261210_spec002a_pastas_e_acesso.py com `folders`, `access_grants`, `emergency_accesses`, `folder_history` e as colunas novas de `files`, com as colunas, os índices e os `CHECK` do `data-model.md`: `folders.id`, `folders.name`, `folders.parent_id`, `folders.owner_property_id`, `folders.owner_sector_id`, `folders.created_by_id`, `folders.created_at`, `folders.updated_at`, `folders.deleted_at`, `folders.deleted_by_id`; `access_grants.id`, `access_grants.folder_id`, `access_grants.file_id`, `access_grants.grant_type`, `access_grants.role_code`, `access_grants.property_id`, `access_grants.sector_id`, `access_grants.user_id`, `access_grants.reason`, `access_grants.expires_at`, `access_grants.granted_by_id`, `access_grants.granted_at`, `access_grants.revoked_at`, `access_grants.revoked_by_id`, `access_grants.expiry_recorded_at`; `emergency_accesses.id`, `emergency_accesses.folder_id`, `emergency_accesses.opened_by_id`, `emergency_accesses.reason`, `emergency_accesses.opened_at`, `emergency_accesses.expires_at`, `emergency_accesses.end_recorded_at`; `folder_history.id`, `folder_history.folder_id`, `folder_history.file_id`, `folder_history.action`, `folder_history.actor_id`, `folder_history.occurred_at`, `folder_history.details`; `files.folder_id`, `files.access_mode` ⏳ E6
- [ ] T020 [P] Criar `AccessGrant`, `AccessContext` e `AccessEvaluator` em services/files-api/src/files_api/domain/access.py (passa T007)
- [ ] T021 [P] Criar a vigência de 1 hora em services/files-api/src/files_api/domain/emergency_access.py (`data-model.md` `emergency_accesses.expires_at`; passa T009)
- [ ] T022 Criar os modelos SQLAlchemy em services/files-api/src/files_api/infrastructure/database/models/folder.py e as colunas novas em services/files-api/src/files_api/infrastructure/database/models/file.py (depende de T019)
- [ ] T023 [P] Criar as portas em services/files-api/src/files_api/application/ports/: organization_directory.py, user_access_directory.py, folder_repository.py, access_audit_log.py e folder_history.py
- [ ] T024 [P] Implementar o cliente de Usuários em services/files-api/src/files_api/infrastructure/clients/users_api_access.py (passa T010)
- [ ] T025 [P] Implementar o cliente de Estrutura em services/files-api/src/files_api/infrastructure/clients/org_api_managed_units.py (passa T010)
- [ ] T026 Implementar o contexto de acesso em services/files-api/src/files_api/application/access_context_service.py (passa T012; depende de T024 e T025)
- [ ] T027 [P] Implementar a auditoria em services/files-api/src/files_api/infrastructure/audit/structured_log_access_audit_log.py (passa T013)
- [ ] T028 Implementar o repositório de pastas e concessões e o predicado de visibilidade em SQL em services/files-api/src/files_api/infrastructure/repositories/postgres_folder_repository.py e o equivalente em memória em services/files-api/src/files_api/infrastructure/repositories/in_memory_folder_repository.py (depende de T022)
- [ ] T029 Teste de integração da paridade entre o avaliador e o SQL, com os casos de T006, e dos índices únicos (nome sem diferenciar maiúsculas, AJ-11; concessão repetida) em services/files-api/tests/integration/test_visibility_parity.py (depende de T020 e T028)
- [ ] T030 [P] Acrescentar os códigos novos e `ServiceUnavailable` em services/files-api/src/files_api/api/errors.py (passa T015)
- [ ] T031 [P] `users-api`: coluna `included_in_admin` com padrão verdadeiro em services/users-api/alembic/versions/20261210_spec002a_included_in_admin.py; regra em services/users-api/src/users_api/domain/authorization.py; campo em services/users-api/src/users_api/api/routes.py e services/users-api/src/users_api/api/schemas.py; invalidação do cache em services/users-api/src/users_api/application/permission_catalog_service.py (passa T014)
- [ ] T032 [P] `users-api`: `arquivos` como consumidor de `getUserOfficialLink` e de `getUserAuthorization` em services/users-api/src/users_api/api/internal_auth.py, com o teste em services/users-api/tests/contract/test_internal_service_auth_contract.py
- [ ] T033 [P] `org-api`: `arquivos` como consumidor de `lookupPropertiesByIds` em services/org-api/src/org_api/api/internal_auth.py, com o teste em services/org-api/tests/contract/ (arquivo de contrato das rotas internas)

**Ponto de verificação**: base pronta; o avaliador e o SQL concordam em todos os casos de T006

---

## Fase 3: História de usuário 1 - Criar pastas e subpastas da unidade e enxergar só o que é permitido (Prioridade: P1) 🎯 MVP

**Objetivo**: os responsáveis criam pastas e subpastas da unidade; a regra de pasta vale em listar, buscar, abrir e enviar; entram "Arquivos fora de pastas", renomear e a pasta de destino no envio (AJ-02, AJ-03, AJ-04, AJ-07, AJ-08, AJ-10, AJ-11). ⏳ E1

**Teste independente**: com dois colaboradores de unidades diferentes, o responsável de uma cria uma pasta e envia um arquivo; o outro não a vê na lista nem na busca e não abre o arquivo.

### Testes da história de usuário 1

- [ ] T034 [P] [US1] Testes de contrato de `listFolders` (com `sharedWithoutParent`, `ownerUnit`, `canCreateFolder` e o filtro `search`), `createFolder` (403 `unitManager` e `ownerUnit`, 409 `FOLDER_NAME_ALREADY_EXISTS`, 400 `parentId`, 503), `getFolder` e `renameFolder` em services/files-api/tests/contract/test_folders_contract.py
- [ ] T035 [P] [US1] Testes unitários da criação e da renomeação: US1-c1 (responsável da propriedade de hotel cria; a pasta é da propriedade), US1-c2 (responsável do Financeiro na sede cria pasta e subpasta; ambas do setor), US1-D (quem tem `files.files.create` sem ser responsável é negado com `unitManager`; `canCreateFolder` falso), US1-E (subpasta com a unidade dona da pasta-mãe), US1-G (nome repetido no mesmo nível, sem diferenciar maiúsculas), US1-B (renomear grava o histórico e "Alterações de cadastro"), sem vínculo oficial na raiz com `ownerUnit`, em services/files-api/tests/unit/test_FolderService.py
- [ ] T036 [P] [US1] Testes de contrato da regra de pasta nas operações da SPEC-001: `searchFiles` com `folderId` e `withoutFolder` (juntos, 400; pasta inexistente, 404; sem acesso, 403), `getFile`, `getFilePreviewUrl`, `getFileReadUrls`, `getFileUploaderOptions` e `createFile` com `folderId` (403 `FOLDER_ACCESS_DENIED`; outra finalidade, 400 com `field: folderId`; 503), em services/files-api/tests/contract/test_search_files_contract.py, test_get_file_contract.py, test_get_file_preview_url_contract.py, test_create_file_contract.py e nos testes de contrato de `getFileReadUrls` e `getFileUploaderOptions` da SPEC-001 ⏳ E6
- [ ] T037 [P] [US1] Testes unitários da leitura por pasta: US1-c3 (subpasta não concedida não aparece nem abre), US1-c4 (sem acesso, o arquivo não aparece na lista nem na busca e a abertura direta é negada com `FOLDER_ACCESS_DENIED`; SC-001), US1-c5 (acesso à pasta sem `files.files.create`: o envio na pasta é negado com `FORBIDDEN`), US1-c6 (`profilePhoto`, `propertyPhoto` e `chatAttachment` nunca entram em pasta nem em `withoutFolder`), US1-A (`withoutFolder` lista o `general` sem pasta para quem tem `files.files.read`), US1-C (o envio com `folderId` nasce na pasta com `access_mode = folder`), o arquivo em verificação dentro da pasta (não abre nem baixa, além do acesso à pasta) em services/files-api/tests/unit/test_FileQueryService.py, test_FileSearchService.py, test_FileReadUrlService.py e test_FileServiceCreate.py
- [ ] T038 [P] [US1] Testes de integração da visibilidade no PostgreSQL: `listFolders` na raiz com as subpastas `sharedWithoutParent` (US1-F), paginação de `searchFiles` com o predicado, e *fail closed* (fonte fora: a lista esconde só o que dependia dela; a abertura direta responde 503), em services/files-api/tests/integration/test_FolderVisibilityIntegration.py
- [ ] T039 [P] [US1] Testes do aplicativo (Jest e RNTL) do início e do conteúdo da pasta: ARQ 02.01 (pastas e "Arquivos fora de pastas", US1-A), 02.02, 02.03, 02.04, 02.05, 02.06, 02.07 (sem acesso, pelo `FOLDER_ACCESS_DENIED` com `folderAccess`), a criação só com `canCreateFolder` (US1-D), 02.10, 02.11, 02.16, 02.09 e 02.12 (renomear, US1-B), 02.15 (sem permissão para organizar) e o envio com a pasta de destino (US1-C), em apps/mobile/src/features/files/__tests__/folder-screens.test.js e apps/mobile/src/features/files/__tests__/folder-models.test.js

### Implementação da história de usuário 1

- [ ] T040 [US1] Aplicar o predicado único de leitura por pasta em services/files-api/src/files_api/application/file_query_service.py (`getFile` e `getFilePreviewUrl`) e services/files-api/src/files_api/application/file_read_url_service.py (`getFileReadUrls`) (ADR-054, item 9) ⏳ E6
- [ ] T041 [US1] Acrescentar `folderId` e `withoutFolder` e a regra de pasta em services/files-api/src/files_api/application/file_search_service.py, com o predicado SQL de T028 ⏳ E6
- [ ] T042 [US1] Aplicar a regra de pasta em services/files-api/src/files_api/application/file_uploader_options.py ⏳ E6
- [ ] T043 [US1] `createFile` com `folderId` só com `general`, acesso à pasta e `access_mode = folder` em services/files-api/src/files_api/application/file_service.py e services/files-api/src/files_api/api/schemas/file.py (`data-model.md` `files.folder_id`) ⏳ E6
- [ ] T044 [US1] Implementar listar, criar (só responsável da unidade dona, AJ-07; unidade dona da subpasta, AJ-08), consultar e renomear em services/files-api/src/files_api/application/folder_service.py, com `canCreateFolder` e o histórico em `folder_history` na mesma transação (`data-model.md` `folder_history.action`, `folder_history.details`)
- [ ] T045 [US1] Criar os schemas em services/files-api/src/files_api/api/schemas/folder.py e as rotas `listFolders`, `createFolder`, `getFolder` e `renameFolder` em services/files-api/src/files_api/api/routes/folders.py, registradas em services/files-api/src/files_api/main.py
- [ ] T046 [US1] Logs JSON com a correlação nas operações de pasta, sem nome de pessoa, em services/files-api/src/files_api/api/routes/folders.py
- [ ] T047 [P] [US1] Implementar o cliente real das operações de pasta em apps/mobile/src/services/files/folders-service.api.js, com o teste em apps/mobile/src/services/__tests__/folders-service.api.test.js
- [ ] T048 [P] [US1] Estados das telas de pasta em apps/mobile/src/features/files/folder-model.js
- [ ] T049 [US1] Início de Arquivos com as pastas e "Arquivos fora de pastas" (ARQ 02.01 a 02.07) em apps/mobile/src/app/files/index.jsx e conteúdo da pasta em apps/mobile/src/app/files/folders/[id]/index.jsx, com `FolderCard` em apps/mobile/src/features/files/components/FolderCard/; ao `admin` negado, a tela segue para a da emergência (ARQ 02.35, US5), pelo `isAdmin` de apps/mobile/src/services/permissions/permissions-service.js
- [ ] T050 [US1] Criar e renomear pasta (ARQ 02.09 a 02.12, 02.15 e 02.16), com a criação só quando `canCreateFolder` (AJ-07), em apps/mobile/src/features/files/components/FolderForm/
- [ ] T051 [US1] Mostrar a pasta com `sharedWithoutParent` no início, sem caminho e com o nome da unidade dona (AJ-10), pelo frame da UX/UI, em apps/mobile/src/app/files/index.jsx e FolderCard ⏳ E5
- [ ] T052 [US1] Pasta de destino no envio (AJ-04, FR-021): o envio iniciado dentro de uma pasta manda o `folderId` dela, o iniciado na raiz não manda `folderId`, e a etapa Detalhes mostra o nome da pasta de destino, sem escolha de pasta, em apps/mobile/src/app/files/upload.jsx e apps/mobile/src/features/files/file-upload-model.js, pelo frame da UX/UI ⏳ E7.
- [ ] T053 [US1] Rota do `files-api` para `/api/v1/folders` conferida pelo gateway local (T004) e cenários 1, 2, 3, 5, 13, 14, 15, 16 e 18 do [quickstart](quickstart.md) rodados, com o resultado na descrição do PR
- [ ] T054 [US1] **Conferência com o Figma (manual)**: abrir pelo MCP do Figma os frames ARQ 02.01 a 02.16 citados no `spec.md` antes de escrever as telas e conferir as telas prontas contra eles; o resultado, tela por tela, vai na descrição do PR. A divergência com regra ou decisão vai como pedido à UX/UI. Sem frame: a pasta `sharedWithoutParent` (E5) e o ponto de partida do envio com a pasta de destino (E7)

**Ponto de verificação**: a história 1 funciona e pode ser testada sozinha

---

## Fase 4: História de usuário 2 - Responsáveis da unidade concedem e retiram o acesso à pasta (Prioridade: P1)

**Objetivo**: conceder e retirar por perfil e por unidade, opções e nomes pela D1, acesso próprio do arquivo com a cópia das concessões (FR-014, AJ-05, AJ-09, AJ-12). ⏳ E1

**Teste independente**: um responsável concede a uma unidade o acesso a uma pasta e o colaborador dessa unidade passa a vê-la; ao retirar, ela some.

### Testes da história de usuário 2

- [ ] T055 [P] [US2] Testes de contrato de `getFolderAccess` (`canManageAccess`), `createFolderGrant` (409 repetida; 400 ao perfil `admin`, a usuário ou propriedade desconhecidos), `deleteFolderGrant` (204 idempotente) e `getFolderGrantOptions` (sem o `admin`; 503) em services/files-api/tests/contract/test_folder_access_contract.py
- [ ] T056 [P] [US2] Testes de contrato de `getFileAccess`, `setFileAccessMode` (o modo atual responde 200 sem registro), `createFileGrant` (só em `own`) e `deleteFileGrant`, e 404 `FILE_NOT_FOUND` para o arquivo fora da pasta do caminho, em services/files-api/tests/contract/test_file_access_contract.py
- [ ] T057 [P] [US2] Testes unitários das concessões: US2-c1 (concessão a perfil e a unidade dá acesso conforme as `files.*` de cada um, com histórico e "Alterações de cadastro"), US2-c2 (a retirada tira o acesso de quem só o tinha por ela; quem tem outro caminho continua), US2-c3 (quem não é responsável é negado com `unitManager` e recebe `canManageAccess` falso), US2-c4 (responsável do RH negado na pasta do Financeiro), US2-c5 (responsável da propriedade-sede negado na pasta de setor), US2-c6 (a concessão na pasta não dá a subpasta), recusa da concessão ao `admin`, a concessão feita por quem deixou de ser responsável continua valendo e a pessoa que sai da unidade ou perde o perfil deixa de ter o acesso concedido a eles (casos de borda do `spec.md`), em services/files-api/tests/unit/test_AccessGrantService.py
- [ ] T058 [P] [US2] Testes unitários do acesso próprio do arquivo: US2-A (a troca para `own` copia as concessões vigentes, inclusive a individual com o mesmo motivo e a mesma validade, sem a vencida nem a retirada; ninguém perde o acesso; a mudança seguinte na pasta não vale para o arquivo), a volta a `folder` retira as concessões próprias, responsáveis, Diretoria e emergência valem nos dois modos, e a troca grava histórico e "Alterações de cadastro", em services/files-api/tests/unit/test_FileAccessModeService.py
- [ ] T059 [P] [US2] Testes unitários das opções da concessão (US2-B): perfis sem o `admin`, propriedades e setores ativos com os nomes, 503 com Usuários ou Estrutura fora, em services/files-api/tests/unit/test_FolderGrantOptionsService.py
- [ ] T060 [P] [US2] Teste de integração do SC-002: a concessão e a retirada valem na consulta seguinte, sem cache, com os mocks de Usuários e de Estrutura, em services/files-api/tests/integration/test_FolderGrantsIntegration.py
- [ ] T061 [P] [US2] `users-api`: testes de contrato de `listRoleDirectory` (token de serviço, consumidor `arquivos`, sem o `admin`, ordenado pelo nome) em services/users-api/tests/contract/test_role_directory_contract.py
- [ ] T062 [P] [US2] Testes do aplicativo das telas de acesso: ARQ 02.17 (preenchido, sem contagem de pessoas, AJ-05), 02.18, 02.19, 02.20, 02.21 (somente leitura, US2-c3), 02.22 (opções de `getFolderGrantOptions`, US2-B), 02.23 (confirmação da retirada, sem contagem, AJ-05), 02.24 (salvando, sem contagem), 02.25, 02.26, e do acesso do arquivo, 02.27 e 02.28 (sem contagem; com as concessões copiadas, US2-A), em apps/mobile/src/features/files/__tests__/folder-access-screens.test.js

### Implementação da história de usuário 2

- [ ] T063 [US2] Implementar conceder e retirar na pasta em services/files-api/src/files_api/application/access_grant_service.py ([pesquisa, R9](research.md#r9-concessões-numa-tabela-só); `data-model.md` `access_grants.grant_type`, `access_grants.role_code`, `access_grants.property_id`, `access_grants.sector_id`, `access_grants.revoked_at`), com usuário e propriedade conferidos por `lookupUsersByIds` e `lookupPropertiesByIds`
- [ ] T064 [US2] Implementar a troca de modo, com a cópia das concessões vigentes na mesma transação (AJ-09, decisão M2 do plano), e conceder e retirar no arquivo, em services/files-api/src/files_api/application/access_grant_service.py (`data-model.md` `files.access_mode`, `access_grants.file_id`)
- [ ] T065 [P] [US2] Implementar as opções da concessão em services/files-api/src/files_api/application/folder_grant_options_service.py, com os nomes de `listRoleDirectory` e `listPropertyDirectory` também em `getFolderAccess`
- [ ] T066 [US2] Rotas `getFolderAccess`, `createFolderGrant`, `deleteFolderGrant`, `getFolderGrantOptions`, `getFileAccess`, `setFileAccessMode`, `createFileGrant` e `deleteFileGrant` em services/files-api/src/files_api/api/routes/folders.py e services/files-api/src/files_api/api/schemas/folder.py
- [ ] T067 [P] [US2] `users-api`: teste de integração de `listRoleDirectory` contra o PostgreSQL e da migração `20261210_spec002a_included_in_admin` em services/users-api/tests/integration/test_RoleDirectoryIntegration.py e services/users-api/tests/unit/test_AlembicMigrations.py (princípio VI)
- [ ] T068 [P] [US2] `users-api`: implementar `listRoleDirectory` (`GET /roles/directory`, interna) em services/users-api/src/users_api/api/routes.py, services/users-api/src/users_api/api/internal_auth.py e services/users-api/src/users_api/application/role_service.py (passa T061)
- [ ] T069 [P] [US2] Estados das telas de acesso em apps/mobile/src/features/files/folder-access-model.js
- [ ] T070 [US2] Telas de acesso da pasta (ARQ 02.17 a 02.26, sem a contagem de pessoas) em apps/mobile/src/app/files/folders/[id]/access.jsx, com `FolderAccessList` e `GrantForm` em apps/mobile/src/features/files/components/
- [ ] T071 [US2] Tela de acesso do arquivo (ARQ 02.27 e 02.28) em apps/mobile/src/app/files/folders/[id]/files/[fileId]/access.jsx, com `FileAccessToggle` em apps/mobile/src/features/files/components/FileAccessToggle/
- [ ] T072 [US2] Cenários 4, 5, 7 e 11 do [quickstart](quickstart.md) rodados, com o resultado na descrição do PR; SC-006 (conceder a uma unidade em até 1 minuto) medido à mão e registrado no PR
- [ ] T073 [US2] **Conferência com o Figma (manual)**: frames ARQ 02.17 a 02.28, como em T054. A contagem de pessoas dos ARQ 02.17, 02.23, 02.24 e 02.28 não é implementada (`DEC-066` q2) e vai no PR como divergência resolvida pela decisão

**Ponto de verificação**: as histórias 1 e 2 funcionam de forma independente

---

## Fase 5: História de usuário 3 - Acesso individual excepcional, com motivo e validade (Prioridade: P2)

**Objetivo**: concessão a uma pessoa com motivo e validade, vencimento sem ação manual e registro do vencimento na auditoria. ⏳ E1

**Teste independente**: conceder a uma pessoa um acesso válido até uma data e conferir que ele deixa de valer depois dela, sem intervenção.

### Testes da história de usuário 3

- [ ] T074 [P] [US3] Testes de contrato de `createFolderGrant` do tipo `user` (400 sem `reason`, sem `expiresAt` ou com `expiresAt` no passado; `expired` em `getFolderAccess`) em services/files-api/tests/contract/test_folder_access_contract.py
- [ ] T075 [P] [US3] Testes unitários: US3-c1 (acesso até a data e auditoria "Acesso excepcional a arquivos" com o motivo), US3-c2 (sem motivo ou sem validade, nada é criado e a resposta diz o campo), US3-c3 (depois da validade, negado e fora da lista, sem ação de ninguém, e `expired: true` na tela de acesso; SC-003), US3-c4 (retirada antes do vencimento encerra na hora), em services/files-api/tests/unit/test_IndividualGrant.py
- [ ] T076 [P] [US3] Testes unitários da rotina do fim e do vencimento (grava uma vez cada vencimento e cada fim de emergência, marca `expiry_recorded_at` e `end_recorded_at`, nunca muda acesso; T11) em services/files-api/tests/unit/test_RecordAccessExpirationsJob.py
- [ ] T077 [P] [US3] Testes do aplicativo: ARQ 02.29, 02.30 (campos que faltam), 02.31, 02.32, 02.33 e 02.34 (vencido) em apps/mobile/src/features/files/__tests__/individual-grant-screens.test.js

### Implementação da história de usuário 3

- [ ] T078 [US3] Concessão `user` com motivo e validade no futuro e auditoria "Acesso excepcional a arquivos" na concessão e na retirada, em services/files-api/src/files_api/application/access_grant_service.py (`data-model.md` `access_grants.user_id`, `access_grants.reason`, `access_grants.expires_at`)
- [ ] T079 [US3] Rotina de uma passagem em services/files-api/src/files_api/application/access_expiration_audit.py e services/files-api/src/files_api/jobs/record_access_expirations.py (`data-model.md` `access_grants.expiry_recorded_at`, `emergency_accesses.end_recorded_at`)
- [ ] T080 [US3] Rodar `record_access_expirations` depois da `verify_quarantine` no laço da `files-quarantine` em infra/compose/docker-compose.yml ([pesquisa, R5](research.md#r5-validade-e-registro-do-fim-t11))
- [ ] T081 [US3] Formulário de acesso individual (ARQ 02.29 a 02.34) em apps/mobile/src/features/files/components/IndividualGrantForm/ e em apps/mobile/src/app/files/folders/[id]/access.jsx
- [ ] T082 [US3] Cenário 6 do [quickstart](quickstart.md) rodado, com o resultado na descrição do PR
- [ ] T083 [US3] **Conferência com o Figma (manual)**: frames ARQ 02.29 a 02.34, como em T054

**Ponto de verificação**: o acesso individual vence sozinho e o vencimento chega à auditoria

---

## Fase 6: História de usuário 4 - Diretoria acessa as pastas de todas as unidades (Prioridade: P2)

**Objetivo**: `files.folders.readAll` dá acesso a todas as pastas e não vem no acesso implícito do `admin`. ⏳ E1

**Teste independente**: um usuário com a permissão da Diretoria vê pastas de setores e propriedades diferentes; um `admin` sem ela não as vê.

### Testes da história de usuário 4

- [ ] T084 [P] [US4] Testes unitários e de contrato: US4-c1 (com `files.folders.readAll`, `listFolders`, `getFolder` e `searchFiles` trazem as pastas de todas as unidades, e as ações seguem as `files.*` da pessoa; nenhuma consulta a Usuários nem a Estrutura) em services/files-api/tests/unit/test_DirectorateAccess.py e services/files-api/tests/contract/test_folders_contract.py
- [ ] T085 [P] [US4] US4-c2 (o `admin` não recebe `files.folders.readAll` nem acesso ao conteúdo; SC-005) em services/users-api/tests/contract/test_authorization_contract.py (de T014) e services/files-api/tests/unit/test_AccessEvaluator.py
- [ ] T086 [P] [US4] Teste do aplicativo da visão da Diretoria (ARQ 02.08, com o nome da unidade dona) em apps/mobile/src/features/files/__tests__/folder-screens.test.js

### Implementação da história de usuário 4

- [ ] T087 [US4] Atalho do contexto de acesso para quem tem `files.folders.readAll` em services/files-api/src/files_api/application/access_context_service.py e no predicado de services/files-api/src/files_api/infrastructure/repositories/postgres_folder_repository.py
- [ ] T088 [US4] Visão da Diretoria (ARQ 02.08) em apps/mobile/src/app/files/index.jsx
- [ ] T089 [US4] Cenários 8 e 9 do [quickstart](quickstart.md) rodados, com o resultado na descrição do PR, e **conferência com o Figma (manual)** do ARQ 02.08, como em T054

**Ponto de verificação**: a Diretoria vê tudo, e o `admin` não

---

## Fase 7: História de usuário 5 - Acesso de emergência do admin para manutenção (Prioridade: P2)

**Objetivo**: o `admin` abre o acesso de emergência com motivo, por 1 hora, com auditoria; o aviso aos responsáveis espera a SPEC-040. ⏳ E1

**Teste independente**: o `admin` tenta abrir uma pasta e é negado; abre a emergência com motivo e passa a abrir a pasta até o prazo; a auditoria registra.

### Testes da história de usuário 5

- [ ] T090 [P] [US5] Testes de contrato de `openFolderEmergencyAccess` (403 `adminOnly`; 400 com `field: reason`; 409 `EMERGENCY_ACCESS_ALREADY_OPEN`) e `getFolderEmergencyAccess` (403 `unitManager` para outra pessoa; 404) em services/files-api/tests/contract/test_emergency_access_contract.py
- [ ] T091 [P] [US5] Testes unitários: US5-c1 (o `admin` sem emergência é negado com `folderAccess`), US5-c2 (abre na hora; abertura na auditoria com motivo, quem e quando; SC-004 em parte até E4), US5-c3 (sem motivo, não abre), US5-c4 (depois de 1 hora, negado de novo e sem prorrogação; o fim vai à auditoria pela rotina de T079), US5-c5 (cada arquivo acessado durante a emergência, em `getFile`, `getFilePreviewUrl`, `getFileReadUrls` e nas URLs de `searchFiles`, vai à auditoria), em services/files-api/tests/unit/test_EmergencyAccessService.py
- [ ] T092 [P] [US5] Testes do aplicativo: ARQ 02.35 (negado ao `admin`, com a opção de emergência), 02.36, 02.37, 02.38, 02.39, 02.40 (com o tempo restante), 02.41 e 02.42 em apps/mobile/src/features/files/__tests__/emergency-access-screens.test.js

### Implementação da história de usuário 5

- [ ] T093 [US5] Implementar abrir e consultar em services/files-api/src/files_api/application/emergency_access_service.py ([pesquisa, R10](research.md#r10-acesso-de-emergência); `data-model.md` `emergency_accesses.reason`, `emergency_accesses.opened_at`, `emergency_accesses.expires_at`)
- [ ] T094 [US5] Auditoria de cada arquivo acessado durante a emergência em services/files-api/src/files_api/application/file_query_service.py, file_read_url_service.py e file_search_service.py
- [ ] T095 [US5] Rotas `openFolderEmergencyAccess` e `getFolderEmergencyAccess` em services/files-api/src/files_api/api/routes/folders.py
- [ ] T096 [US5] Formulário e estados da emergência (ARQ 02.35 a 02.42) em apps/mobile/src/app/files/folders/[id]/emergency.jsx e apps/mobile/src/features/files/components/EmergencyAccessForm/
- [ ] T097 [US5] Cenário 10 do [quickstart](quickstart.md) rodado, com o resultado na descrição do PR
- [ ] T098 [US5] **Conferência com o Figma (manual)**: frames ARQ 02.35 a 02.42, como em T054

### Aviso aos responsáveis (FR-018) ⏳ E4

- [ ] T099 [US5] Registrar na descrição do PR que o aviso não é entregue até a SPEC-040 e que o SC-004 fica cumprido em parte (ADR-054, Consequências)
- [ ] T100 [US5] Teste unitário do envio do aviso aos responsáveis da unidade dona na abertura (e da unidade sem responsável, sem destinatário) em services/files-api/tests/unit/test_EmergencyAccessService.py ⏳ E4
- [ ] T101 [US5] Enviar o aviso pela notificação da SPEC-040 em services/files-api/src/files_api/application/emergency_access_service.py, com o contrato da SPEC-040 ⏳ E4
- [ ] T102 [US5] Aviso e detalhe do acesso de emergência (ARQ 02.43 e 02.44, `getFolderEmergencyAccess`) no aplicativo, com os testes e a conferência com o Figma desses frames ⏳ E4

**Ponto de verificação**: a emergência abre, vence e fica na auditoria; o aviso espera E4

---

## Fase 8: História de usuário 6 - Excluir uma pasta (Prioridade: P3)

**Objetivo**: só a pasta vazia é excluída. ⏳ E1

**Teste independente**: tentar excluir uma pasta com um arquivo e outra vazia, e conferir que só a vazia é excluída.

### Testes da história de usuário 6

- [ ] T103 [P] [US6] Testes de contrato de `deleteFolder` (409 `FOLDER_NOT_EMPTY` com `hasFiles` e `hasSubfolders`; 204) em services/files-api/tests/contract/test_folders_contract.py
- [ ] T104 [P] [US6] Testes unitários: US6-c1 (com arquivo, inclusive em verificação, ou com subpasta, recusa sem remover nada), US6-c2 (vazia: excluída, fora da lista, histórico e "Alterações de cadastro" com responsável e data), em services/files-api/tests/unit/test_FolderService.py
- [ ] T105 [P] [US6] Teste de integração da corrida entre a exclusão e um envio para a pasta (`SELECT … FOR UPDATE`, [pesquisa, R8](research.md#r8-exclusão-da-pasta-vazia)) em services/files-api/tests/integration/test_FolderVisibilityIntegration.py
- [ ] T106 [P] [US6] Testes do aplicativo: ARQ 02.13 (confirmação) e 02.14 (recusada) em apps/mobile/src/features/files/__tests__/folder-screens.test.js

### Implementação da história de usuário 6

- [ ] T107 [US6] Exclusão lógica da pasta vazia em services/files-api/src/files_api/application/folder_service.py (`data-model.md` `folders.deleted_at`, `folders.deleted_by_id`) e rota `deleteFolder` em services/files-api/src/files_api/api/routes/folders.py
- [ ] T108 [US6] Confirmação e recusa (ARQ 02.13 e 02.14) em apps/mobile/src/features/files/components/FolderForm/ e apps/mobile/src/app/files/folders/[id]/index.jsx
- [ ] T109 [US6] Cenário 12 do [quickstart](quickstart.md) rodado e **conferência com o Figma (manual)** dos ARQ 02.13 e 02.14, como em T054, com o resultado na descrição do PR

**Ponto de verificação**: todas as histórias funcionam de forma independente

---

## Fase 9: Rotas internas de Estrutura Organizacional (dependentes)

**Objetivo**: trocar os mocks do `files-api` pelas rotas reais do `org-api`. ⏳ E1

- [ ] T110 [P] Testes de contrato de `getUserManagedUnits` (token de serviço, consumidor `arquivos`, listas vazias para pessoa desconhecida) em services/org-api/tests/contract/test_managed_units_contract.py ⏳ E2
- [ ] T111 [P] Testes de contrato de `listPropertyDirectory` (só propriedades e setores ativos, com nomes e tipo) em services/org-api/tests/contract/test_property_directory_contract.py ⏳ E3
- [ ] T112 [P] Testes de integração das consultas de `getUserManagedUnits` e de `listPropertyDirectory` contra o PostgreSQL do `org-api` em services/org-api/tests/integration/test_ManagedUnitsIntegration.py (princípio VI) ⏳ E2 ⏳ E3
- [ ] T113 Ler o contrato da SPEC-013 e da SPEC-009 na `dev` depois do merge e confirmar que `property_managers` e `property_sector_managers` respondem ao que `getUserManagedUnits` pede, sem copiar nada delas ⏳ E2
- [ ] T114 Implementar `getUserManagedUnits` em services/org-api/src/org_api/api/routes/managed_units.py e o caso de uso em services/org-api/src/org_api/application/ (passa T110) ⏳ E2
- [ ] T115 `arquivos` como consumidor de `getUserManagedUnits` e de `listPropertyDirectory` em services/org-api/src/org_api/api/internal_auth.py ⏳ E2
- [ ] T116 Teste de integração do cliente do `files-api` contra o `org-api` real em services/files-api/tests/integration/test_OrgApiManagedUnitsIntegration.py ⏳ E2
- [ ] T117 Implementar `listPropertyDirectory` em services/org-api/src/org_api/api/routes/property_directory.py (passa T111) ⏳ E3
- [ ] T118 Apontar `ORG_API_BASE_URL` do `files-api` para o `org-api` em infra/compose/docker-compose.yml quando E2 e E3 estiverem cumpridas e repetir os cenários 1, 2, 4 e 15 do [quickstart](quickstart.md) ⏳ E2 ⏳ E3

---

## Fase 10: Acabamento e assuntos transversais

- [ ] T119 [P] Atualizar `x-sura-status` das operações implementadas (`APROVADO_NAO_IMPLEMENTADO` → `IMPLEMENTADO`; as da SPEC-001 alteradas, conforme o código) em docs/04-contratos/openapi/arquivos.openapi.yaml, usuarios.openapi.yaml e estrutura-organizacional.openapi.yaml, com o Redocly sem erro
- [ ] T120 [P] Atualizar o README do serviço (variáveis novas, rotina do fim e do vencimento) em services/files-api/README.md
- [ ] T121 Medir as metas de desempenho do plano (contexto de acesso p95 < 250 ms; `listFolders`, `searchFiles`, `getFile` e `getFolder` p95 < 600 ms; conceder e retirar p95 < 500 ms) com os mocks e registrar na descrição do PR
- [ ] T122 Revisão de segurança: nenhum nome de pessoa, motivo de concessão ou de emergência nos logs técnicos; *fail closed* em todas as operações de pasta; concessão ao `admin` recusada; rotas internas sem `location` no gateway
- [ ] T123 Rodar as verificações do [quickstart](quickstart.md) (ruff, pytest do `files-api`, do `users-api` e do `org-api`, Jest e lint do aplicativo, Redocly) e registrar na descrição do PR
- [ ] T124 Juntar na descrição do PR a conferência com o Figma tela por tela (T054, T073, T083, T089, T098, T102 e T109) e as verificações manuais

---

## Matriz de cobertura

| Cenário | Testes automatizados | Verificação manual |
| --- | --- | --- |
| US1-c1, US1-c2 (ajustados por AJ-07) | T035, T034 | T053 |
| US1-c3 | T037, T007 | T053 |
| US1-c4 (SC-001) | T037, T036, T038, T039 | — |
| US1-c5 | T037, T036 | — |
| US1-c6 | T037 | — |
| US1-c8 (AJ-02, FR-020) | T037, T036, T039 | T053 |
| US1-c9 (AJ-03, FR-019) | T035, T034, T039 | T053 |
| US1-c7 (AJ-04, FR-021) | T037, T036, T039 | T053 |
| US1-D (AJ-07) | T035, T034, T039 | T053 |
| US1-E (AJ-08) | T035, T008 | — |
| US1-F (AJ-10) | T038, T034 | T054 (espera E5) |
| US1-G (AJ-11) | T035, T029, T039 | T053 |
| US2-c1 | T057, T055, T062 | T072 |
| US2-c2 (ajustado por AJ-05) | T057, T060, T062 | T072 |
| US2-c3 | T057, T055, T062 | — |
| US2-c4 | T057, T007 | — |
| US2-c5 | T057, T007 | — |
| US2-c6 | T057, T007 | T053 |
| US2-A (AJ-09) | T058, T056, T062 | T072 |
| US2-B (AJ-12) | T059, T055, T061, T067, T062; rotas reais: T111, T112 | — |
| US3-c1 | T075, T074, T077 | T082 |
| US3-c2 | T075, T074, T077 | — |
| US3-c3 (SC-003) | T075, T076, T077 | T082 |
| US3-c4 | T075 | — |
| US4-c1 | T084, T086 | T089 |
| US4-c2 (SC-005) | T085, T014 | T089 |
| US5-c1 | T091, T092 | T097 |
| US5-c2 (SC-004 em parte) | T091, T092; aviso: T100 (E4) | T097 |
| US5-c3 | T091, T090, T092 | — |
| US5-c4 | T091, T076, T092 | T097 |
| US5-c5 | T091 | T097 |
| US6-c1 | T104, T103, T105, T106 | T109 |
| US6-c2 | T104, T103, T106 | T109 |
| SC-002 | T060, T012 | — |
| SC-006 | — | T072 |

---

## Dependências e ordem de execução

### Dependências entre fases

- **Tudo espera E1** (`DEC-066` q1). O planejamento e esta lista não esperam.
- **Preparação (Fase 1)**: começa assim que E1 estiver cumprida.
- **Base (Fase 2)**: depende da Preparação e bloqueia as histórias. T011, T018 e T019 esperam E6.
- **Histórias (Fases 3 a 8)**: dependem da Base. A US1 vem primeiro, porque cria as rotas de pasta que as outras usam; depois dela, US2, US3, US4, US5 e US6 podem seguir em paralelo.
  - US3 usa a tabela e o serviço de concessões da US2 (T063).
  - US5-c4 e US3-c3 dividem a rotina de T079.
- **Rotas internas (Fase 9)**: independentes das histórias, cada uma quando a sua dependência (E2 ou E3) estiver cumprida. Até lá, o mock.
- **Acabamento (Fase 10)**: depois das histórias desejadas.

### Dentro de cada história

- Os testes são escritos e FALHAM antes da implementação.
- Domínio antes dos casos de uso, casos de uso antes das rotas, rotas antes das telas.
- A conferência com o Figma abre o frame antes da tela e confere a tela pronta antes do pedido de revisão do PR.

### Oportunidades de paralelismo

- Fase 1: T002 a T005.
- Fase 2: T006 a T015 (testes) e T016, T017, T020, T021, T023 a T025, T027, T030 a T033.
- Em cada história, os testes marcados com [P] e o aplicativo (sobre o mock de T005) em paralelo com o backend.

---

## Exemplo de paralelismo: história de usuário 1

```bash
Tarefa: "T034 Testes de contrato de listFolders, createFolder, getFolder e renameFolder"
Tarefa: "T035 Testes unitários da criação e da renomeação"
Tarefa: "T037 Testes unitários da leitura por pasta"
Tarefa: "T039 Testes do aplicativo do início e do conteúdo da pasta"
```

---

## Estratégia de implementação

### MVP primeiro (só a história de usuário 1)

1. Conferir E1 (e E6 para o que toca o código da SPEC-001).
2. Fase 1 e Fase 2.
3. Fase 3 (US1): pastas, regra de leitura por pasta, "Arquivos fora de pastas", renomear e pasta de destino.
4. **Parar e validar** pelo teste independente da US1.

### Entrega incremental

1. US2 (conceder e retirar, acesso próprio do arquivo): sem ela, a pasta só é vista pelos responsáveis.
2. US3, US4 e US5 em paralelo; US6.
3. Fase 9 quando E2 e E3 estiverem cumpridas; o aviso de emergência quando E4 estiver cumprida.

## Observações

- Tarefas [P] = arquivos diferentes, sem dependências.
- Dúvida durante a implementação vai ao Tech Lead como proposta de ajuste do `plan.md` (ADR-039, item 4).
- Commit a cada tarefa ou grupo lógico, pelo gancho `sura.commit` no `/speckit-implement`.
