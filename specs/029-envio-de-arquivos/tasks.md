---

description: "Lista de tarefas da SPEC-029 — Envio de arquivos no Chat"
---

# Tarefas: Envio de arquivos no Chat

**Entrada**: documentos de desenho em `specs/029-envio-de-arquivos/`

**Tarefa no Suricato**: SPEC-029. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md) e os contratos oficiais de Chat e de Arquivos, já alterados nesta branch.

**Testes**: cada cenário de aceite do `spec.md` tem ao menos uma tarefa de teste automatizado, citada pelo número (`1.4` é o cenário 4 da história 1). O que não pode ser automatizado (gravação com microfone real, abertura em tela cheia) tem verificação manual descrita, e o resultado vai na descrição do PR (princípio VI da constituição).

**Organização**: tarefas agrupadas por história de usuário. Escreva em português do Brasil e cite os identificadores do acervo.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo; **[História]**: US1 a US3, como no `spec.md`
- Citações de campo: `data-model.md` seguido de `tabela.coluna` apontam a definição canônica do campo.

## Convenções de caminho

- **chat-api**: `services/chat-api/src/chat_api/` e `services/chat-api/tests/`
- **files-api**: `services/files-api/src/files_api/` e `services/files-api/tests/`
- **Aplicativo**: `apps/mobile/src/`; **Contratos**: `docs/04-contratos/`

---

## Fase 1: Preparação

- [X] T001 Conferir `alembic heads` do `chat-api` e usar a ponta como `down_revision` de `services/chat-api/alembic/versions/20261217_chat029_anexos.py` (T3 do mapa de contrato; refazer se outra spec entrar antes)
- [X] T002 [P] Regenerar os mocks de contrato do Chat e do Serviço de Arquivos a partir dos contratos alterados (ADR-021) em `infra/compose/mocks/`
- [X] T003 [P] Acrescentar os tipos e o mock de anexos do aplicativo no formato do contrato em `apps/mobile/src/services/chat/chat-types.js` e `chat-service.mock.js`
- [X] T004 [P] Adicionar a dependência `expo-audio` (A8), com as permissões de microfone, em `apps/mobile/package.json` e `apps/mobile/app.json`, conforme a documentação versionada do Expo (`apps/mobile/AGENTS.md`)

---

## Fase 2: Base (bloqueia todas as histórias)

**⚠️ CRÍTICO**: nenhuma história começa antes de esta fase terminar

- [X] T005 Implementar no `files-api` (confirmar aqui que a conversão de HEIC do FR-001 já é do Serviço de Arquivos, ADR-023) o parâmetro `authorUserId` de `linkFile`, o consumidor `chat` de `linkFile` e `unlinkFile` e a operação interna `getFileSummary` (token de serviço, ADR-031) em `services/files-api/src/files_api/api/routes/files.py` e na camada de aplicação correspondente
- [X] T006 [P] Teste de contrato de `getFileSummary`, `linkFile` com `authorUserId` e do consumidor `chat` contra `docs/04-contratos/openapi/arquivos.openapi.yaml` em `services/files-api/tests/contract/test_chat_attachments_contract.py`
- [X] T007 Criar a migração `20261217_chat029_anexos` com `message_attachments` (`data-model.md` `message_attachments.id`, `message_attachments.message_id` (com `ON DELETE CASCADE`), `message_attachments.status_changed_at`, `message_attachments.created_at`, `message_attachments.type`, `message_attachments.status`, `message_attachments.duration_seconds`, `message_attachments.size_bytes`, `message_attachments.position` e `message_attachments.name`) e `pending_file_unlinks` (`data-model.md` `pending_file_unlinks.file_id`, `pending_file_unlinks.message_id` sem chave estrangeira, `pending_file_unlinks.created_at`, `pending_file_unlinks.attempts` e `pending_file_unlinks.last_attempt_at`), com descida, em `services/chat-api/alembic/versions/20261217_chat029_anexos.py`
- [X] T008 Teste de migração (subida, descida, `CHECK`, `ON DELETE CASCADE` do expurgo e ausência de chave estrangeira em `pending_file_unlinks`) em `services/chat-api/tests/integration/test_migration_chat029.py`
- [X] T009 [P] Acrescentar os modelos `MessageAttachmentModel` e `PendingFileUnlinkModel` em `services/chat-api/src/chat_api/infrastructure/database/models.py`
- [X] T010 [P] Criar o domínio dos anexos (`validate_attachments`, estados, quem vê cada estado) em `services/chat-api/src/chat_api/domain/attachment.py`
- [X] T011 [P] Criar os clientes `getFileSummary`, `linkFile`, `unlinkFile` e o status de `issueFileReadUrl` em `services/chat-api/src/chat_api/infrastructure/clients/files_api_summary.py` e `files_api_link.py`, com as portas em `services/chat-api/src/chat_api/application/ports/file_links.py`
- [X] T012 Estender a montagem de `Message` com `attachments` (sem URL; `rejected` só para o autor; `fileId` nunca devolvido) e `kind` `image`, `document` e `audio` em `services/chat-api/src/chat_api/api/schemas/message_presenter.py` e `application/message_service.py`
- [X] T013 Teste de segurança de leitura (SC-004): participante, ex-participante só até a saída, quem entrou depois e quem nunca participou; mensagem excluída sem anexo; `rejected` só ao autor, em `services/chat-api/tests/integration/test_attachment_visibility.py`
- [X] T014 [P] Logs técnicos em JSON das operações novas, sem nome de arquivo, em `services/chat-api/src/chat_api/infrastructure/json_logging.py`

**Ponto de verificação**: base e leitura segura prontas; o envio começa na história 1

---

## Fase 3: História 1 — Enviar imagem numa conversa (P1) 🎯 MVP

**Objetivo**: enviar uma imagem ou um álbum de até 10, com legenda, verificação em quarentena e abertura em tela cheia

**Teste independente**: enviar uma foto de 5 MB com legenda e conferir que os participantes a veem depois de aprovada

### Testes da história 1

- [X] T015 [P] [US1] Teste unitário de `validate_attachments` (tipos de imagem, teto do ADR-015, 1 a 10 imagens, legenda só em imagem) em `services/chat-api/tests/unit/test_attachment_rules.py`
- [X] T016 [P] [US1] Teste de contrato de `sendMessage` com anexos e de `getMessageAttachmentUrl` (404 igual para "não é seu" e "não existe", 409 `FILE_IN_QUARANTINE`) em `services/chat-api/tests/contract/test_attachments_contract.py`
- [X] T017 [US1] Testes de integração dos cenários 1.1 (imagem aparece aos participantes) e 1.2 (legenda junto da imagem), com vínculo antes da gravação, idempotência por `clientMessageId` e compensação por `unlinkFile` em `services/chat-api/tests/integration/test_send_image.py`
- [X] T018 [US1] Testes de integração dos cenários 1.3 (acima do teto recusado), 1.8 (álbum numa só mensagem) e 1.9 (mais de 10 recusado) em `services/chat-api/tests/integration/test_send_album.py`
- [X] T019 [US1] Testes de integração dos cenários 1.4 (em verificação, os participantes veem "processando" e a imagem só aparece depois de aprovada, SC-002) e 1.5 (reprovada: indisponível, e o autor vê o aviso) com a rotina de verificação em `services/chat-api/tests/integration/test_verify_attachments.py`
- [X] T020 [US1] Teste de integração do cenário 1.7 e do SC-004: quem não participa não abre o arquivo (404) em `services/chat-api/tests/integration/test_attachment_url_access.py`
- [ ] T021 [US1] Verificação manual do cenário 1.6 (abrir em tela cheia) e do SC-001 (foto de 5 MB em até 10 s em 4G), com o resultado na descrição do PR
- [X] T052 [US1] Teste de integração do FR-007 (mesmas regras de quem escreve da SPEC-024): anexo recusado no canal geral sem `chat.generalChannel.publish`, na conversa 1 pra 1 com a restrição de perfil restrito e na conversa só leitura, e nada é vinculado nem gravado, em `services/chat-api/tests/integration/test_attachment_publish_rules.py`
- [X] T053 [US1] Teste de integração da legenda não editável (A6): `editMessage` de mensagem com anexo responde 409 `KIND_NOT_EDITABLE`, em `services/chat-api/tests/integration/test_attachment_caption_not_editable.py`
- [X] T022 [P] [US1] Teste de integração: falha do `unlinkFile` grava `pending_file_unlinks`, e o expurgo da mensagem leva os anexos (ADR-059, item 3), em `services/chat-api/tests/integration/test_attachment_purge.py`

### Implementação da história 1

- [X] T023 [US1] Implementar o envio com anexo: resumo do arquivo, vínculo, gravação e compensação, com o `messageId` gerado antes, em `services/chat-api/src/chat_api/application/message_service.py` (A2)
- [X] T024 [P] [US1] Criar o repositório de anexos (`data-model.md` `message_attachments.file_id` e `message_attachments.content_type`) em `services/chat-api/src/chat_api/infrastructure/postgres_attachment_repository.py`
- [X] T054 [US1] Recusar a edição da legenda de mensagem com anexo com `KIND_NOT_EDITABLE` em `services/chat-api/src/chat_api/application/message_change_service.py` (A6)
- [X] T025 [US1] Implementar `getMessageAttachmentUrl` (leitura pelos períodos, URL assinada de validade curta) em `services/chat-api/src/chat_api/application/attachment_service.py` e na rota de `services/chat-api/src/chat_api/api/routes/messages.py`
- [X] T026 [US1] Implementar a rotina `verify_attachments` (200 disponível, 404 reprovado, 409 em verificação, 30 minutos sem resposta reprova) com o `message.updated` em `services/chat-api/src/chat_api/jobs/verify_attachments.py` e a rotina no Compose local
- [X] T027 [US1] Implementar a extensão do expurgo e o reprocessamento de `pending_file_unlinks` (`data-model.md` `pending_file_unlinks.attempts` e `pending_file_unlinks.last_attempt_at`, atualizados a cada tentativa) em `services/chat-api/src/chat_api/application/attachment_purge.py`
- [X] T028 [P] [US1] Aplicativo: regras locais, estados e álbum em `apps/mobile/src/features/chat/attachment-model.js` e o envio com até 3 arquivos em paralelo em `useAttachmentUpload.js`
- [X] T029 [US1] Aplicativo: menu de anexos (CHAT 29.01), prévia e álbum (29.02 e 29.03), indicador de verificação e reprovação (29.04, 29.05 e 29.07), bolha da imagem (29.06) e tela cheia (29.08) em `apps/mobile/src/features/chat/components/{AttachMenu,AttachmentPreview,AlbumPreview,AttachmentBubble,ImageViewer}/`, com `useAttachmentUrl.js` renovando a URL vencida
- [X] T030 [US1] Aplicativo: estado "não enviada" com tentar de novo na queda de conexão (caso de borda) e o texto da última mensagem de imagem na lista de conversas em `apps/mobile/src/features/chat/components/ConversationRow/` (texto definitivo depende da PO)
- [X] T031 [US1] Conferir tela por tela com os frames CHAT 29.01 a 29.08 e registrar o resultado na descrição do PR (`AGENTS.md`, regra 8)

**Ponto de verificação**: a história 1 funciona sozinha e já pode ir para qualquer ambiente

---

## Fase 4: História 2 — Enviar documento (P2)

**Objetivo**: enviar documento de tipo aceito, até 25 MB, onde o antivírus estiver liberado (ADR-053)

**Teste independente**: com o antivírus do ambiente ligado, enviar um PDF e conferir nome, tipo e tamanho

### Testes da história 2

- [X] T032 [P] [US2] Teste unitário da lista de tipos (PDF, DOCX, XLSX, PPTX, TXT, CSV), do teto de 25 MB e da conferência do conteúdo contra a extensão em `services/chat-api/tests/unit/test_document_rules.py`
- [X] T033 [US2] Testes de integração do cenário 2.1: sem antivírus liberado no ambiente, o servidor recusa o documento, direto na API, em `services/chat-api/tests/integration/test_document_antivirus_gate.py`
- [X] T034 [US2] Testes de integração dos cenários 2.2 (documento aparece com nome, tipo e tamanho depois da verificação), 2.3 (acima de 25 MB recusado) e 2.4 (ZIP e executável recusados, com arquivos renomeados: SC-003) em `services/chat-api/tests/integration/test_send_document.py`
- [X] T035 [US2] Testes de integração dos cenários 2.5 (conteúdo que não corresponde à extensão recusado) e 2.6 (reprovado pelo antivírus: indisponível e o autor avisado) em `services/chat-api/tests/integration/test_document_rejected.py`
- [X] T036 [US2] Teste do aplicativo do cenário 2.1: a opção aparece como "Em breve" sem o antivírus (CHAT 29.01), em `apps/mobile/src/features/chat/__tests__/attach-menu-gate.test.js`

### Implementação da história 2

- [X] T037 [US2] Aceitar `kind: document` no envio, com o nome vindo de `getFileSummary` e a porta de liberação por ambiente do antivírus (ADR-053), em `services/chat-api/src/chat_api/application/message_service.py` e `domain/attachment.py`
- [X] T038 [US2] Aplicativo: seleção de documento, bolha do documento com nome, tipo e tamanho, e abrir ou baixar (CHAT 29.06 e 29.07) em `apps/mobile/src/features/chat/components/{AttachMenu,AttachmentBubble}/`; abrir ou baixar depende da PO (pendência registrada no plano)
- [X] T039 [US2] Conferir tela por tela com os frames CHAT 29.01, 29.06 e 29.07 e registrar o resultado na descrição do PR

**Ponto de verificação**: as histórias 1 e 2 funcionam sozinhas

---

## Fase 5: História 3 — Gravar e enviar áudio (P3)

**Objetivo**: gravar até 5 minutos e enviar

**Teste independente**: gravar 10 segundos, enviar e ouvir

### Testes da história 3

- [X] T040 [P] [US3] Teste unitário de `durationSeconds` (obrigatório, de 1 a 300) e do tipo de áudio aceito em `services/chat-api/tests/unit/test_audio_rules.py`
- [X] T041 [US3] Testes de integração dos cenários 3.1 (sem antivírus, a opção indisponível e o servidor recusa) e 3.2 (áudio enviado aparece com a duração) em `services/chat-api/tests/integration/test_send_audio.py`
- [X] T042 [US3] Testes do aplicativo dos cenários 3.3 (a gravação para aos 5 minutos e permite enviar ou descartar), 3.4 (cancelar não envia) e 3.5 (permissão negada mostra o aviso com o caminho para conceder, CHAT 29.13) em `apps/mobile/src/features/chat/__tests__/voice-recorder.test.js`
- [ ] T043 [US3] Verificação manual da gravação e da reprodução com microfone real em Android e iOS, com o resultado na descrição do PR (FR-003; web conforme a pendência da PO)

### Implementação da história 3

- [X] T044 [US3] Aceitar `kind: audio` com `durationSeconds` no envio em `services/chat-api/src/chat_api/application/message_service.py` e `domain/attachment.py`
- [X] T045 [P] [US3] Aplicativo: gravador (`useVoiceRecorder.js`) com limite de 5 minutos, cancelar e permissão do microfone em `apps/mobile/src/features/chat/useVoiceRecorder.js`
- [X] T046 [US3] Aplicativo: gravador e bolha de áudio com reprodução e duração (CHAT 29.09 a 29.13 e 29.06) em `apps/mobile/src/features/chat/components/{VoiceRecorder,AttachmentBubble}/`
- [X] T047 [US3] Conferir tela por tela com os frames CHAT 29.09 a 29.13 e registrar o resultado na descrição do PR

**Ponto de verificação**: as três histórias funcionam sozinhas

---

## Fase 6: Acabamento e assuntos transversais

- [X] T048 [P] Documentar as rotinas, o mock e o antivírus por ambiente em `services/chat-api/README.md`, `services/files-api/README.md` e `apps/mobile/README.md`
- [X] T049 Passar o `x-sura-status` das operações novas para `IMPLEMENTADO` e conferir a versão dos contratos contra a `dev`; resolver os conflitos de cabeçalho e de `MessageKind` com as SPEC-030 e SPEC-033 no segundo merge
- [X] T050 [P] Rodar `ruff` e `pytest` do `chat-api` e do `files-api` e as verificações do aplicativo (`apps/mobile/AGENTS.md`)
- [ ] T051 Validar o [quickstart.md](quickstart.md) de ponta a ponta

---

## Dependências e ordem de execução

- **Preparação → Base**: a Base bloqueia as histórias; T005 (`files-api`) antes de T011 e T023.
- **US1 (P1)**: depois da Base; é a única que vai a qualquer ambiente.
- **US2 e US3**: dependem da US1 (envio, verificação e bolha) e do antivírus do ambiente (ADR-053).
- **Acabamento**: depois das histórias desejadas.
- Dentro de cada história: testes primeiro (devem falhar), domínio, repositório, casos de uso, rotas, aplicativo, e por fim a conferência com o Figma.

## Paralelismo

- Preparação: T002 a T004. Base: T009, T010, T011 e T014 depois de T007. US1: T015, T016, T022, T024 e T028.

## Estratégia de implementação

**MVP**: Preparação, Base e a história 1 (imagem e álbum). Depois documento (P2) e áudio (P3), na ordem do plano.

## Observações

- O nome do arquivo não aparece no push: a verificação é da SPEC-028, que monta o push sem conteúdo (ADR-060, item 6); aqui o nome fica fora dos logs (T014).
- O Figma é conferido pelo MCP antes de escrever cada tela (T031, T039, T047); o que o frame não desenha não é preenchido por escolha de quem implementa.
- Dúvida durante a implementação vai ao Tech Lead como proposta de ajuste do `plan.md`.
