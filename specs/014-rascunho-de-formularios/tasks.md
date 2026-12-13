---

description: "Lista de tarefas da SPEC-014 — Rascunho dos formulários"
---

# Tarefas: Rascunho dos formulários

**Entrada**: documentos de desenho em `specs/014-rascunho-de-formularios/`

**Tarefa no Suricato**: SPEC-014. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md) e [contracts/use-form-draft.md](contracts/use-form-draft.md). Nenhum contrato de `docs/04-contratos/` muda (FR-001).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada entre parênteses (por exemplo, "cenário 1.3"). A [DEC-071](https://suricatotask.lovable.app/decisoes) q1 e q2 estão no `spec.md` (FR-017 e FR-018), e a T13 do mapa G2 está no FR-016; os testes citam a origem.

**Organização**: as tarefas são agrupadas por história de usuário. As histórias 1, 2 e 3 são P1; a 4 é P2.

> **⛔ Parecer de LGPD (FR-013):** as tarefas desta lista **não esperam** o parecer do Jurídico (PENDENTE, DOC-056 q5); dependem só da resposta da DEC-104 q1. O que espera o parecer é ligar o rascunho a um cadastro real: nenhuma tarefa daqui acrescenta um tipo a `enabledFormTypes` (D12).

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US4)

## Convenções de caminho

- **Aplicativo**: código em `apps/mobile/src/`; testes em `__tests__/` ao lado do código, rodados com `npm test` em `apps/mobile/`.
- **Formulário de teste**: `apps/mobile/src/features/drafts/__fixtures__/DraftTestForm.jsx`, fora de `__tests__/` para o Jest não o tratar como teste.
- `expo-secure-store` e `expo-file-system` são simulados nos testes, como em `apps/mobile/src/services/__tests__/device-unlock-and-renewal.test.js`.

## Dependências externas a esta lista

- **DEC-104 q1**: a resposta libera o código, da T003 em diante.
- **Parecer de LGPD do Jurídico** (FR-013): não bloqueia esta lista; bloqueia ligar o rascunho a qualquer cadastro.
- **Frames da UX/UI**: PROP 14.11 e ARQ 14.02 (arquivo que sumiu do aparelho, DEC-071 q2) estão na página do Figma e no `spec.md` (FR-018). O ARQ 14.01 já foi corrigido e abre sem o selo. O componente do selo "Rascunho salvo" no Design System é pedido à UX/UI, não tarefa desta lista.
- **Quem liga o mecanismo**: nenhuma spec atual, e nada disso bloqueia esta lista. No envio de arquivo, uma spec de continuação da SPEC-001, depois do merge desta spec e do parecer do Jurídico (DEC-095 q1). Na propriedade, no setor, no cargo e no convite, o rascunho saiu das SPEC-005, 006, 007 e 015 e só volta depois do merge desta, com o parecer (DEC-099 q1). Quem ligar desenha o aviso e o selo e troca o "Cancelar" do cadastro.

---

## Fase 1: Preparação

**Objetivo**: confirmar a DEC-104 e a API do Expo antes do código.

- [ ] T001 Conferir que a DEC-104 q1 foi respondida com "sim" e registrar na descrição do PR a situação do parecer de LGPD do Jurídico (FR-013, DOC-056 q5). Se o parecer chegar antes do merge e pedir mudança, levar ao Tech Lead a proposta de ajuste de `DRAFT_CONFIG` (D12) ou do `plan.md`, e à PO a do `spec.md`, em specs/014-rascunho-de-formularios/plan.md
- [X] T002 Ler a documentação versionada do Expo 58 de `expo-secure-store` (limite de tamanho do valor, opções de `keychainAccessible`) e de `expo-file-system` (`Paths.cache`, `File.copy`, `File.exists`, `Directory.delete`) e registrar no `research.md` qualquer diferença em relação à R1 e à R2, em specs/014-rascunho-de-formularios/research.md
- [X] T003 Criar as pastas apps/mobile/src/services/drafts/, apps/mobile/src/features/drafts/, apps/mobile/src/features/drafts/__tests__/ e apps/mobile/src/features/drafts/__fixtures__/

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: regras puras, armazenamento dos valores e cópia de arquivos, sem gancho.

**⚠️ CRÍTICO**: nenhuma história começa antes de esta fase terminar.

- [X] T004 [P] Criar `DRAFT_FORM_TYPES` congelado com `property`, `sector`, `jobTitle`, `fileUpload` e `invitation` (data-model.md, Tipo de cadastro; FR-004 e FR-015), em apps/mobile/src/features/drafts/draft-form-types.js, e `DRAFT_CONFIG` congelado com `validityDays: 7`, `keepFileCopies: true` e `enabledFormTypes: []`, com um comentário que cita o FR-013 e a DEC-104 (D12), em apps/mobile/src/services/drafts/draft-config.js
- [X] T005 [P] Criar os textos `OFFER_TITLE`, `OFFER_BODY` (um modelo por tipo de cadastro, com nome, data e hora, ou quantidade de arquivos no envio), `OFFER_ACTION`, `OFFER_FOOTER` (com o número de dias de `DRAFT_CONFIG.validityDays`, D12), `SAVED_BADGE`, `DISCARDED` (DEC-071 q1), `MISSING_FILE` (DEC-071 q2, marcado como proposta), `MISSING_FILES_ONE` e `MISSING_FILES_MANY` (parte dos arquivos voltou, com o número dos que sumiram, FR-018), `SAVE_FAILED` (PROP 14.09, marcado como proposta), `FILE_SAVE_FAILED_PHOTO` e `FILE_SAVE_FAILED_FILES` (FR-019, marcados como proposta), `SUBMIT_FAILED` (PROP 14.08) e `OFFLINE` (PROP 14.10), copiados dos frames conforme contracts/use-form-draft.md, em apps/mobile/src/features/drafts/draft-messages.js
- [X] T006 [P] Escrever os testes unitários de `isEmptyValue`, da montagem das chaves, da divisão do JSON em partes de até 2.000 bytes em UTF-8 e de `isExpired` (`validityDays` × 24 horas, com 7 e com outro valor, e relógio mais de 24 horas no futuro, D10 e D12), conforme data-model.md (Rascunho.updatedAt, Rascunho.values e Chaves), em apps/mobile/src/services/__tests__/draft-policy.test.js
- [X] T007 Implementar `isEmptyValue` (data-model.md, Rascunho.values), `draftKey` (data-model.md, Chaves), `splitIntoParts`, `joinParts` e `isExpired` (data-model.md, Rascunho.updatedAt; D1, D10), em apps/mobile/src/services/drafts/draft-policy.js
- [X] T008 [P] Escrever os testes do armazenamento nativo: grava em partes com `WHEN_UNLOCKED_THIS_DEVICE_ONLY`, atualiza o índice só depois das partes, lê de volta, trata como inexistente e apaga o rascunho com parte faltando, JSON inválido, `version` desconhecida ou `userId`/`formType` diferente da chave (data-model.md, Rascunho.version, Rascunho.userId, Rascunho.formType e Índice), e não registra valores em log, em apps/mobile/src/services/__tests__/draft-store.test.js
- [X] T009 Implementar `readDraft`, `writeDraft`, `deleteDraft` e `listDrafts` sobre o SecureStore, com o índice e a validação na leitura de data-model.md (Índice; Rascunho.version, Rascunho.userId e Rascunho.formType; D1), em apps/mobile/src/services/drafts/draft-store.js
- [X] T010 [P] Escrever os testes do armazenamento da web sobre `sessionStorage`, com a mesma interface e `attachments` só com os metadados, com `localUri` nulo (D3), em apps/mobile/src/services/__tests__/draft-store.web.test.js
- [X] T011 Implementar o armazenamento da web (D3), em apps/mobile/src/services/drafts/draft-store.web.js
- [X] T012 [P] Escrever os testes da cópia de arquivo: copia para `Paths.cache/sura-drafts/<userId>/<tipo>/<uuid>.<ext>`, guarda o nome original só nos metadados, confere se a cópia existe, apaga a pasta do tipo e a do usuário, transforma a falha da cópia (por exemplo, sem espaço) em erro próprio sem conteúdo do arquivo e, com `keepFileCopies` em `false`, não copia e devolve os metadados com `localUri` nulo, sem erro (D12) (data-model.md, Cópia de arquivo: attachments.localUri, attachments.fileName, attachments.contentType e attachments.sizeBytes; D2), em apps/mobile/src/services/__tests__/draft-files.test.js
- [X] T013 Implementar `copyAttachment`, `attachmentExists`, `deleteDraftFiles` e `deleteAllDraftFiles` com as classes `File` e `Directory` do `expo-file-system`, gerando os metadados de data-model.md (Cópia de arquivo: attachments.field, attachments.localUri, attachments.fileName, attachments.contentType e attachments.sizeBytes; D2) e respeitando `keepFileCopies` (D12), em apps/mobile/src/services/drafts/draft-files.js
- [X] T014 [P] Implementar a versão da web, que não copia, devolve os metadados com `localUri` nulo, sem erro, e responde que a cópia não existe, para o aviso do FR-018 aparecer ao restaurar (D3; DEC-103 q6), com o teste em apps/mobile/src/services/__tests__/draft-files.web.test.js, em apps/mobile/src/services/drafts/draft-files.web.js
- [X] T015 Criar o gancho `useFormDraft` com a assinatura e a saída de contracts/use-form-draft.md, ainda inerte (status `active`, nada lido nem gravado), e o formulário de teste com dois campos de texto, um campo de arquivo, "Enviar" e "Cancelar", que liga o gancho e mostra como texto o aviso, o selo e os avisos, em apps/mobile/src/features/drafts/useFormDraft.js e apps/mobile/src/features/drafts/__fixtures__/DraftTestForm.jsx

**Ponto de verificação**: `npm test -- draft` passa nas regras, no armazenamento e nas cópias.

---

## Fase 3: História de usuário 1 - Retomar um cadastro de onde parou (Prioridade: P1) 🎯 MVP

**Objetivo**: guardar ao sair do campo, oferecer o rascunho ao reabrir e restaurar os campos e os arquivos.

**Teste independente**: no formulário de teste, preencher dois campos e um arquivo, desmontar, montar de novo e aceitar o aviso devolve tudo.

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

> Escreva estes testes primeiro e confirme que eles falham antes da implementação. Os testes do gancho simulam `draft-config` com os cinco tipos ligados, porque a lista real começa vazia (D12).

- [X] T016 [P] [US1] Testar que sair de um campo preenchido grava o valor e liga o selo (cenário 1.1; FR-002, FR-003; PROP 14.06) e que tocar e sair de campos vazios não grava nada nem liga o selo (cenário 1.2; PROP 14.05); e que um valor que o servidor recusaria (por exemplo, CNPJ incompleto) é guardado como está, sem validação (FR-014), em apps/mobile/src/features/drafts/__tests__/draft-save.test.js
- [X] T017 [P] [US1] Testar, para cada um dos cinco tipos, que reabrir com rascunho de até 7 dias abre o formulário vazio com `status = "offer"`, o `offerLabel` do campo indicado, o `offerSavedAt` da última gravação, o `offerFileCount` dos arquivos guardados (envio de arquivo) e o selo desligado (cenário 1.3; FR-006; PROP 14.01, SET 14.01, CARG 14.01, ARQ 14.01 e USR 14.01); que aceitar devolve os campos e os arquivos escolhidos e liga o selo (cenário 1.4; D11; PROP 14.03); e que, no tipo `property`, a foto volta junto com os campos (cenário 1.6), em apps/mobile/src/features/drafts/__tests__/draft-resume.test.js
- [X] T018 [P] [US1] Testar que, ao aceitar, a cópia que não existe mais deixa o campo do arquivo vazio, mantém os demais campos e liga o aviso `missingFile` com o texto da DEC-071 q2, e que no envio de vários arquivos só os que sumiram saem, com `count` igual ao número de arquivos que sumiram e o texto `MISSING_FILES_ONE` (1 sumiu) ou `MISSING_FILES_MANY` (2 ou mais sumiram) quando outros voltaram (D8; FR-018; PROP 14.11 e ARQ 14.02); e que o aviso some quando `attachFiles` recebe arquivos para o mesmo campo (FR-020); que, no envio de arquivo em que sumiu parte dos arquivos ou todos eles, o selo fica desligado ao restaurar e liga na próxima alteração, e que no tipo `property` com a foto perdida o selo liga ao restaurar (FR-018, FR-003; ARQ 14.02 e PROP 14.11), em apps/mobile/src/features/drafts/__tests__/draft-missing-file.test.js
- [X] T019 [P] [US1] Testar que "Cancelar" no formulário de teste sai sem pedir confirmação e que o rascunho continua no armazenamento e é oferecido de novo (cenário 1.5; FR-008), em apps/mobile/src/features/drafts/__tests__/draft-cancel.test.js
- [X] T020 [P] [US1] Testar os estados: `status = "loading"` sem aviso enquanto a leitura não termina (PROP 14.02); gravação e restauração sem nenhuma chamada de rede, com o aparelho sem conexão (PROP 14.10); falha na gravação dos valores liga `saveFailed`, mantém os valores em memória e tenta de novo na próxima saída de campo (D9; PROP 14.09); falha só na cópia da foto ou do arquivo mantém os campos guardados, mantém o selo e liga `fileSaveFailed` com `FILE_SAVE_FAILED_PHOTO` ou `FILE_SAVE_FAILED_FILES` (FR-019; D9; T13); `saveFailed` some na próxima gravação bem-sucedida; `fileSaveFailed` continua quando outro campo é gravado e a cópia falha de novo, e some quando a cópia dá certo ou o arquivo sai do campo (FR-020; D9), em apps/mobile/src/features/drafts/__tests__/draft-states.test.js

### Implementação da história de usuário 1

- [X] T021 [US1] Implementar no `useFormDraft` a leitura ao montar (inerte sem `userId` ou com o tipo fora de `enabledFormTypes`, D12), os estados `loading`, `offer` e `active` e o `offerLabel` (data-model.md, Rascunho.label; FR-006), em apps/mobile/src/features/drafts/useFormDraft.js
- [X] T022 [US1] Implementar `fieldLeft`: grava só valores não vazios, atualiza `Rascunho.updatedAt` e `Rascunho.values` (data-model.md), liga o selo, trata a falha com `saveFailed` e tenta de novo a cópia que falhou antes (FR-002, FR-003, D9), em apps/mobile/src/features/drafts/useFormDraft.js
- [X] T023 [US1] Implementar `attachFiles`: copia cada arquivo com `copyAttachment`, troca as cópias anteriores do mesmo campo e grava `Rascunho.attachments` (data-model.md); a falha da cópia não apaga os campos, mantém o selo e liga `fileSaveFailed` (FR-005, FR-019, D2, D9), em apps/mobile/src/features/drafts/useFormDraft.js
- [X] T024 [US1] Implementar `accept`: confere cada cópia com `attachmentExists`, devolve `{ values, files }`, tira do rascunho as cópias que sumiram, liga `missingFile` (DEC-071 q2, D8) e o selo (D11), salvo no envio de arquivo em que sumiu algum arquivo, em que o selo só liga na próxima alteração (FR-018), em apps/mobile/src/features/drafts/useFormDraft.js
- [X] T025 [US1] Implementar `cancel` e `dismissNotice` sem apagar nada (FR-008), com o fechamento automático de cada aviso (FR-020: `discarded` em 5 segundos, `missingFile` em `attachFiles`, `saveFailed` na próxima gravação bem-sucedida e `fileSaveFailed` quando a cópia dá certo ou o arquivo sai do campo) e ligar o formulário de teste a todas as ações, em apps/mobile/src/features/drafts/useFormDraft.js e apps/mobile/src/features/drafts/__fixtures__/DraftTestForm.jsx
- [ ] T026 [US1] Conferir pelo MCP do Figma os frames PROP 14.01, 14.02, 14.03, 14.05, 14.06, 14.09 e 14.10, SET 14.01, CARG 14.01, ARQ 14.01, ARQ 14.03 (selo no envio de arquivo) e USR 14.01 contra os estados e os textos expostos pelo gancho (cada estado desenhado tem um estado ou aviso correspondente, e os textos de `draft-messages.js` batem com os frames) e registrar o resultado, frame a frame, na descrição do PR; o desenho das telas é conferido por quem ligar o mecanismo, em apps/mobile/src/features/drafts/draft-messages.js
- [ ] T027 [US1] Conferir pelo MCP do Figma os frames PROP 14.11 e ARQ 14.02 (aviso do arquivo que sumiu, DEC-071 q2) contra o aviso `missingFile` e o texto `MISSING_FILE`, e registrar o resultado na descrição do PR, em apps/mobile/src/features/drafts/draft-messages.js

**Ponto de verificação**: a história 1 funciona sozinha no formulário de teste.

---

## Fase 4: História de usuário 2 - Começar de novo descarta o rascunho (Prioridade: P1)

**Objetivo**: descartar ao começar de novo, apagar ao concluir no servidor e apagar tudo no fim da sessão e na troca de usuário.

**Teste independente**: com rascunho guardado, escrever num campo do formulário vazio sem aceitar o aviso apaga o rascunho anterior e as cópias.

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

- [X] T028 [P] [US2] Testar que, com o aviso aberto, a primeira mudança com valor apaga o rascunho anterior e as cópias, fecha o aviso, liga o aviso `discarded` com "O rascunho anterior foi descartado.", que some sozinho depois de 5 segundos com o relógio simulado (FR-020), e que o novo rascunho se forma, e o selo liga, só na saída do campo, e não durante a digitação (FR-002, FR-003; divergência do PROP 14.04); tocar sem escrever não descarta (cenário 2.1; FR-007, D7; DEC-071 q1; PROP 14.04), em apps/mobile/src/features/drafts/__tests__/draft-discard.test.js
- [X] T029 [P] [US2] Testar que `clearAfterSuccess` apaga o rascunho e as cópias e que reabrir não oferece nada (cenário 2.2; FR-010); que um envio que falha, sem `clearAfterSuccess`, mantém o rascunho e o oferece de novo (cenário 2.3; PROP 14.08); e que o selo continua ligado durante o envio (PROP 14.07), em apps/mobile/src/features/drafts/__tests__/draft-submit.test.js
- [X] T030 [P] [US2] Testar, com o `AuthProvider` e os serviços de autenticação simulados, que todos os rascunhos dos cinco tipos e as cópias são apagados no `signOut` (cenário 2.4; FR-016), no HTTP 401 depois da renovação e na renovação recusada pelo servidor (expiração da sessão, T13, D5), na sessão restrita descartada sem a senha temporária, e que o login de outro usuário apaga só os rascunhos que não são dele (troca de usuário, T13); e que desbloqueio cancelado, falta de conexão e falha de rede na renovação não apagam (D5), em apps/mobile/src/services/__tests__/auth-draft-cleanup.test.js
- [X] T031 [P] [US2] Testar que `ensureFreshInstallState`, sem o arquivo marcador, apaga todos os rascunhos e as cópias junto com os tokens (D5), em apps/mobile/src/services/__tests__/fresh-install-drafts.test.js

### Implementação da história de usuário 2

- [X] T032 [US2] Implementar `fieldChanged`: com `status = "offer"` e valor não vazio, apaga o rascunho e as cópias, passa a `active` e liga `discarded` (FR-007, D7, DEC-071 q1), em apps/mobile/src/features/drafts/useFormDraft.js
- [X] T033 [US2] Implementar `clearAfterSuccess` (FR-010), em apps/mobile/src/features/drafts/useFormDraft.js
- [X] T034 [US2] Implementar `clearAllDrafts` e `clearDraftsExceptUser(userId)` sobre `listDrafts`, `deleteDraft` e `deleteAllDraftFiles`, sem lançar erro para quem chama (data-model.md, Índice; D5), em apps/mobile/src/services/drafts/draft-cleanup.js
- [X] T035 [US2] Fazer `attemptSessionResume` devolver `sessionEnded: true` quando apaga os tokens porque a renovação foi recusada sem ser por rede (D5), em apps/mobile/src/services/auth/session-resume.js
- [X] T036 [US2] Chamar `clearAllDrafts` no `signOut`, no `setSessionEndedHandler`, na retomada com `sessionEnded` e na sessão restrita descartada, e `clearDraftsExceptUser` no `signIn` (D5, T13), em apps/mobile/src/providers/AuthProvider.jsx
- [X] T037 [US2] Chamar `clearAllDrafts` em `ensureFreshInstallState`, antes de gravar o marcador (D5), em apps/mobile/src/services/storage/install-marker.js
- [ ] T038 [US2] Conferir pelo MCP do Figma os frames PROP 14.04, 14.07 e 14.08 contra os estados e o aviso `discarded` (no PROP 14.04, o selo com o campo em foco é divergência conhecida do frame; vale o FR-003, e o selo só liga na saída do campo) e registrar o resultado na descrição do PR, em apps/mobile/src/features/drafts/draft-messages.js

**Ponto de verificação**: as histórias 1 e 2 funcionam no formulário de teste, e o fim da sessão apaga os rascunhos.

---

## Fase 5: História de usuário 3 - Rascunho que vence é apagado (Prioridade: P1)

**Objetivo**: não oferecer e apagar o rascunho com mais de 7 dias, inclusive dos tipos que não foram abertos.

**Teste independente**: com um rascunho de 8 dias, abrir o formulário de teste não mostra o aviso, e o armazenamento e a pasta das cópias ficam vazios.

### Testes da história de usuário 3 (ao menos um por cenário de aceite) ⚠️

- [ ] T039 [P] [US3] Testar que um rascunho sem alteração há mais de 7 dias não é oferecido e o formulário abre vazio (cenário 3.1; FR-009); que, ao ser encontrado, os valores e as cópias são apagados (cenário 3.2; FR-009, FR-011); e que cada gravação recomeça a contagem dos 7 dias (caso de borda; FR-009), com o relógio simulado, em apps/mobile/src/features/drafts/__tests__/draft-expiry.test.js
- [ ] T040 [P] [US3] Testar que a varredura apaga os rascunhos vencidos de todos os tipos e mantém os válidos, e que ela roda na abertura do app e quando o `AppState` volta a `active` (D4), em apps/mobile/src/services/__tests__/draft-sweep.test.js

### Implementação da história de usuário 3

- [ ] T041 [US3] Na leitura do `useFormDraft`, apagar o rascunho vencido (Rascunho.updatedAt, data-model.md; D10) e seguir sem aviso, em apps/mobile/src/features/drafts/useFormDraft.js
- [ ] T042 [US3] Implementar `sweepExpiredDrafts(now)` (D4, D10), em apps/mobile/src/services/drafts/draft-cleanup.js
- [ ] T043 [US3] Rodar `sweepExpiredDrafts` depois de `ensureFreshInstallState` na abertura e num ouvinte de `AppState` ao voltar a `active` (D4), em apps/mobile/src/providers/AuthProvider.jsx

A história 3 não tem frame próprio (o rascunho vencido só não mostra o aviso); não há tarefa de conferência com o Figma.

**Ponto de verificação**: nenhum rascunho vencido é oferecido nem fica no aparelho depois da abertura do app.

---

## Fase 6: História de usuário 4 - Um mecanismo único para todos os formulários de cadastro (Prioridade: P2)

**Objetivo**: os cinco cadastros se comportam igual, sem interferência, e as edições e o autocadastro não têm rascunho.

**Teste independente**: a mesma bateria de testes roda para os cinco tipos.

### Testes da história de usuário 4 (ao menos um por cenário de aceite) ⚠️

- [ ] T044 [P] [US4] Testar, para os cinco tipos com a mesma bateria parametrizada (SC-005), que há um rascunho por tipo e que gravar, oferecer, descartar e apagar um não afeta os outros (cenário 4.1; FR-004, FR-012); que `DRAFT_FORM_TYPES` tem só os cinco tipos e que o gancho recusa outro tipo, inclusive o do autocadastro (FR-015; DEC-074 q4); e que, com a configuração real, `enabledFormTypes` está vazia e nenhum tipo lê, grava nem oferece rascunho, mas a limpeza e a varredura continuam rodando (FR-013; D12; DEC-104 q1), em apps/mobile/src/features/drafts/__tests__/draft-form-types.test.js
- [ ] T045 [P] [US4] Testar que as edições de propriedade, setor e cargo continuam com "Descartar alterações?" no "Cancelar" e não leem nem gravam rascunho, e que o autocadastro não lê nem grava rascunho, com `draft-store` simulado (cenário 4.2; FR-008, FR-015), em apps/mobile/src/features/drafts/__tests__/no-draft-screens.test.js

### Implementação da história de usuário 4

- [ ] T046 [US4] Garantir no `useFormDraft` o erro para tipo fora de `DRAFT_FORM_TYPES` e o isolamento pela chave `sura.draft.<userId>.<formType>` (data-model.md, Chaves; FR-004), em apps/mobile/src/features/drafts/useFormDraft.js

A história 4 não tem tela própria; não há tarefa de conferência com o Figma.

**Ponto de verificação**: os quatro conjuntos de testes passam para os cinco tipos.

---

## Fase 7: Acabamento e assuntos transversais

**Objetivo**: documentação do app, segurança e validação final.

- [ ] T047 [P] Documentar o rascunho (onde fica, chaves, cópias, validade, pontos de apagamento, web sem cópia, `DRAFT_CONFIG` e o parecer de LGPD como condição para ligar um cadastro) na seção de dados tratados e numa seção "Rascunho dos formulários", em apps/mobile/docs/security-and-data.md
- [ ] T048 [P] Documentar `services/drafts/` e `features/drafts/` e como um formulário liga o gancho, inclusive o tipo em `enabledFormTypes` só depois do parecer (D12), citando contracts/use-form-draft.md, em apps/mobile/docs/architecture.md
- [ ] T049 [P] Registrar os testes do rascunho e a verificação manual do quickstart, em apps/mobile/docs/testing.md
- [ ] T050 [P] Registrar o mecanismo como implementado e ainda não ligado aos cadastros, em apps/mobile/docs/product-status.md
- [ ] T051 Conferir que nenhum módulo de `services/drafts/` e `features/drafts/` registra valores, nomes de arquivo ou caminhos em `console` nem em mensagens de erro (princípio IV), em apps/mobile/src/services/drafts/
- [ ] T052 Rodar `npm test`, `npm run lint` e `npx tsc --noEmit` em apps/mobile/ e registrar o resultado na descrição do PR
- [ ] T053 Fazer a verificação manual do specs/014-rascunho-de-formularios/quickstart.md em Android e iOS, com a medição das metas de desempenho do plano (gravação ao sair do campo abaixo de 100 ms e leitura ao abrir abaixo de 300 ms), e registrar o resultado na descrição do PR
- [ ] T054 Registrar na descrição do PR as decisões D1 a D12 do plano no formato Decisão / Motivo / Como desfazer, a situação do parecer de LGPD (T001) e os resultados das conferências T026, T027 e T038, em specs/014-rascunho-de-formularios/plan.md

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: a T001 depende da resposta da DEC-104 q1, e não do parecer de LGPD; a T003 em diante esperam a T001.
- **Base (Fase 2)**: depende da Preparação; bloqueia todas as histórias.
- **História 1 (Fase 3)**: depende da Base.
- **História 2 (Fase 4)**: depende da Base e do gancho da história 1 (T021 a T025) para os testes do formulário; a limpeza da sessão (T030, T031, T034 a T037) depende só da Base.
- **História 3 (Fase 5)**: depende da Base; a T043 depende da T036 (mesmo arquivo).
- **História 4 (Fase 6)**: depende das histórias 1 e 2 (a bateria parametrizada usa salvar, oferecer, descartar e apagar).
- **Acabamento (Fase 7)**: depende das histórias.

### Dentro de cada história

- Os testes são escritos primeiro e falham antes da implementação.
- As tarefas de `useFormDraft.js` (T021 a T025, T032, T033, T041, T046) mexem no mesmo arquivo e seguem em sequência.
- A conferência com o Figma vem depois da implementação da história.

### Oportunidades de paralelismo

- Base: T004, T005, T006, T008, T010, T012 e T014 em paralelo.
- História 1: T016 a T020 em paralelo (arquivos de teste diferentes).
- História 2: T028 a T031 em paralelo; T034, T035 e T037 em paralelo depois dos testes.
- História 3: T039 e T040 em paralelo.
- História 4: T044 e T045 em paralelo.
- Acabamento: T047 a T050 em paralelo.

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Testes da história 1, juntos:
Tarefa: "Testar salvar e selo (cenários 1.1 e 1.2) em apps/mobile/src/features/drafts/__tests__/draft-save.test.js"
Tarefa: "Testar oferta e restauração (cenários 1.3, 1.4 e 1.6) em apps/mobile/src/features/drafts/__tests__/draft-resume.test.js"
Tarefa: "Testar arquivo que sumiu (DEC-071 q2) em apps/mobile/src/features/drafts/__tests__/draft-missing-file.test.js"
Tarefa: "Testar Cancelar (cenário 1.5) em apps/mobile/src/features/drafts/__tests__/draft-cancel.test.js"
Tarefa: "Testar estados (PROP 14.02, 14.09 e 14.10) em apps/mobile/src/features/drafts/__tests__/draft-states.test.js"
```

---

## Estratégia de implementação

### MVP primeiro (história 1)

1. Fase 1, com a DEC-104 respondida.
2. Fase 2 (bloqueia as histórias).
3. Fase 3: retomar o rascunho.
4. **Parar e validar** no formulário de teste.

### Entrega incremental

1. Base → história 1 (retomar) → história 2 (descartar e limpar na sessão) → história 3 (validade) → história 4 (cinco tipos e sem rascunho nas edições).
2. O PR passa a pronto para revisão só com as quatro histórias e o acabamento: o mecanismo é ligado aos cadastros depois do merge (DEC-095 e DEC-099).

## Observações

- Tarefas [P] = arquivos diferentes, sem dependências.
- Esta spec não liga o mecanismo nos cadastros reais nem desenha o aviso e o selo (fora do escopo da spec); quem o ligar depois (DEC-095 e DEC-099) faz isso e confere as telas com os frames.
- Commit a cada tarefa ou grupo lógico, pelo gancho `sura-commit` na implementação.
