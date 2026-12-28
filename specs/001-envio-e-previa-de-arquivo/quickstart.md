# Guia de validação: Envio e pré-visualização de arquivo

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-09

Roteiro para provar a spec de ponta a ponta no ambiente local (ADR-022). Os detalhes das operações estão no [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml) e no [modelo de dados](data-model.md); este guia não os repete.

## Pré-requisitos

- Docker Compose do repositório no ar (`infra/compose`), com `files-api`, `files-quarantine`, o armazenamento de objetos local, `auth-api`, `users-api` e o mock de Usuários. Até a SPEC-009 implementar `lookupUsersByIds`, o `files-api` aponta `USERS_API_BASE_URL` para o mock de Usuários.
- `files-api` com `SURA_ENV=local`, `FILES_SCAN_BACKEND=simulated` e `FILES_SCAN_SIMULATED_RESULT` em `approve` (troque para `reject`, `no_response` ou `unavailable` nos cenários de recusa).
- Um usuário `admin` com sessão válida no aplicativo (o `admin` recebe `files.files.create`, `files.files.read` e `files.chatAttachments.create`).
- Arquivos de teste: uma imagem JPEG e uma HEIC, um PDF, um XLSX, um TXT, um PDF com JavaScript, um XLSM renomeado para `.xlsx` e um arquivo de 26 MB.
- Aplicativo em *development build* para o PDF e o envio com progresso; o modo mock (`apps/mobile/docs/mocks.md`) cobre as telas sem backend.

## Verificações automatizadas

```bash
python -m ruff check services/files-api/src services/files-api/tests
python -m pytest services/files-api
npm --prefix apps/mobile test
npm --prefix apps/mobile run lint
npx --yes @redocly/cli lint arquivos usuarios
```

Os testes de contrato do `files-api` conferem cada operação nova e alterada contra o contrato oficial.

## Cenários

| # | Cenário | Como | Resultado esperado |
| --- | --- | --- | --- |
| 1 | Política do ambiente | `GET /api/v1/files/upload-policy` com o token | `general` com imagens e documentos; `chatAttachment` com áudio de até 300 s. Com `FILES_SCAN_BACKEND` vazio, só imagens |
| 2 | Envio de um PDF (História 1) | No app: Arquivo → Detalhes → Revisão → Enviar | Etapas "Etapa X de 3 · cerca de 1 min"; barra com porcentagem e "x de y MB"; ARQ 01.19 sem promessa de aviso, dizendo que o arquivo aparece em "Ver arquivos" quando for liberado (DEC-065 q1 e `DEC-079` q3), e depois ARQ 01.20 |
| 3 | Verificação imediata (FR-010) | Pare o `files-quarantine` e envie | O arquivo passa a `released` sem a rotina, pela `completeFileUpload` |
| 4 | Contingência | Envie pela API sem chamar `completeFileUpload` e ligue o `files-quarantine` | O arquivo é verificado na execução seguinte |
| 5 | Recusas antes do envio (FR-005) | Escolha um ZIP, o arquivo de 26 MB e deixe o nome vazio | ARQ 01.08, 01.09 e 01.10; `createFile` direto pela API responde 400 com o campo |
| 6 | Recusa na quarentena (FR-012) | Envie o PDF com JavaScript e o XLSM renomeado | `removed`; ARQ 01.21 com o texto genérico, sem motivo |
| 7 | Sem resultado no prazo | `FILES_SCAN_SIMULATED_RESULT=no_response` e avance o relógio do teste 15 min | `removed`, nunca `released` |
| 8 | Falha e nova tentativa (História 3) | No mock do app, ligue a falha no meio do envio; ou derrube a rede durante o `PUT` | ARQ 01.15 com o arquivo e o nome mantidos; "Tentar de novo" reusa o `fileId` (confira no log do `files-api` que não houve novo `createFile`) |
| 9 | URL vencida | `FILES_UPLOAD_URL_TTL_SECONDS=5`, falhe o envio e espere | A nova tentativa chama `renewFileUploadUrl`; depois da verificação, a mesma chamada responde 409 `FILE_UPLOAD_CLOSED` |
| 10 | Vários arquivos (FR-003) | Escolha 3 arquivos, um deles com tipo não aceito | ARQ 01.12; os outros dois seguem, cada um com andamento e resultado (ARQ 01.14 e 01.22) |
| 10a | Limite de 10 (`DEC-079` q1) | Escolha 12 documentos | Ficam os 10 primeiros, com o aviso "Você pode enviar até 10 arquivos por vez" (ARQ 01.34); a etapa Arquivo mostra "Você pode escolher até 10 arquivos de uma vez" (ARQ 01.01) |
| 10b | "Cancelar" (FR-014) | Em cada etapa, toque em "Cancelar" e reabra o envio | Volta sem pop-up; ao reabrir, o envio começa vazio, sem "Continuar de onde parou?" (ARQ 14.01, da SPEC-014) |
| 11 | Pré-visualização (História 4) | Abra uma imagem, um PDF, um XLSX, um arquivo em verificação, um inexistente | ARQ 01.23, 01.24, 01.25, 01.27 e 01.30; sem ação de baixar |
| 12 | Acesso expirado (FR-016) | Mock com acesso de 10 s | Ao vencer, o conteúdo some e aparece ARQ 01.29 |
| 13 | Quem enviou (História 5) | Arquivos de dois usuários; `GET /files/uploaders` | Nomes no "Enviado por" e no filtro; com o mock de Usuários parado, a lista e o detalhe continuam, sem o nome |
| 14 | URLs em lote | `POST /files/read-urls` com 3 ids: um liberado, um em verificação e um inexistente | Só o liberado volta, com validade de 15 min; 101 ids → 400 |
| 15 | Anexo do Chat | `createFile` com `purpose: chatAttachment` por um usuário sem `files.chatAttachments.create` | 403 com `requiredPermission: files.chatAttachments.create` |
| 16 | Sem permissão de envio (FR-013) | Usuário sem `files.files.create` | ARQ 01.17; a API responde 403 |
| 17 | Tempo de validação de 25 MB | Teste de integração com PDF, XLSX e áudio de 25 MB | Tempo registrado na descrição do PR (critério de revisão do ADR-023) |

A conferência das telas contra os frames ARQ 01.01 a 01.34 (sem o ARQ 01.18) e o trecho do ARQ 14.01 que cabe a esta spec, tela por tela, vai na descrição do PR (AGENTS.md, Spec-Driven Development, regra 8).
