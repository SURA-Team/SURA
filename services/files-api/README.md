# files-api — Arquivos

Serviço de Arquivos do SURA. Nesta versão, ele implementa o envio em duas etapas e o ciclo de vida da [TASK-ARQ-001](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md), a quarentena com verificação de conteúdo da [TASK-ARQ-002](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-arq-002-quarentena-e-verificacao-de-conteudo.md), o detalhe e a pré-visualização da [TASK-ARQ-003](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-arq-003-registrar-detalhes-e-liberar-pre-visualizacao.md), a busca da [TASK-ARQ-004](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-arq-004-implementar-busca-de-arquivos.md) e o registro do catálogo de permissões da [TASK-ARQ-006](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-arq-006-registrar-catalogo-de-permissoes-de-arquivos.md) ([ADR-023](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md)), conforme o [ADR-015](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), o [ADR-003](../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md) e o [contrato OpenAPI de Arquivos](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/arquivos.openapi.yaml).

## Rotas

| Operação | Rota | Situação no contrato |
| --- | --- | --- |
| `searchFiles` | `GET /api/v1/files` | Aprovada |
| `createFile` | `POST /api/v1/files` | Aprovada |
| `getFile` | `GET /api/v1/files/{fileId}` | Aprovada |
| `getFilePreviewUrl` | `GET /api/v1/files/{fileId}/preview-url` | Aprovada |
| `getFileUploadPolicy` | `GET /api/v1/files/upload-policy` | Aprovada (SPEC-001) |
| `completeFileUpload` | `POST /api/v1/files/{fileId}/upload-completion` | Aprovada (SPEC-001) |
| `renewFileUploadUrl` | `POST /api/v1/files/{fileId}/upload-url` | Aprovada (SPEC-001) |
| `getFileUploaderOptions` | `GET /api/v1/files/uploaders` | Aprovada (SPEC-001) |
| `getFileReadUrls` | `POST /api/v1/files/read-urls` | Aprovada (SPEC-001) |
| `issueFileReadUrl` (interna) | `GET /api/v1/files/{fileId}/read-url` | Aprovada |
| `linkFile` (interna) | `PUT /api/v1/files/{fileId}/links/{resourceType}/{resourceId}` | Aprovada na revisão técnica (docs-sura#62), aguardando a promoção do contrato |
| `unlinkFile` (interna) | `DELETE /api/v1/files/{fileId}/links/{resourceType}/{resourceId}` | Aprovada na revisão técnica (docs-sura#62), aguardando a promoção do contrato |
| `getFileSummary` (interna) | `GET /api/v1/files/{fileId}/summary` | Implementada (SPEC-029) |
| `listFolders` | `GET /api/v1/folders` | Implementada (SPEC-002) |
| `createFolder` | `POST /api/v1/folders` | Implementada (SPEC-002) |
| `getFolder` | `GET /api/v1/folders/{folderId}` | Implementada (SPEC-002) |
| `renameFolder` | `PATCH /api/v1/folders/{folderId}` | Implementada (SPEC-002) |
| `deleteFolder` | `DELETE /api/v1/folders/{folderId}` | Implementada (SPEC-002) |
| `getFolderAccess` | `GET /api/v1/folders/{folderId}/grants` | Implementada (SPEC-002) |
| `createFolderGrant` | `POST /api/v1/folders/{folderId}/grants` | Implementada (SPEC-002) |
| `deleteFolderGrant` | `DELETE /api/v1/folders/{folderId}/grants/{grantId}` | Implementada (SPEC-002) |
| `getFolderGrantOptions` | `GET /api/v1/folders/{folderId}/grant-options` | Implementada (SPEC-002) |
| `openFolderEmergencyAccess` | `POST /api/v1/folders/{folderId}/emergency-accesses` | Implementada (SPEC-002) |
| `getFolderEmergencyAccess` | `GET /api/v1/folders/{folderId}/emergency-accesses/{emergencyAccessId}` | Implementada (SPEC-002) |
| `getFileAccess` | `GET /api/v1/folders/{folderId}/files/{fileId}/access` | Implementada (SPEC-002) |
| `setFileAccessMode` | `PUT /api/v1/folders/{folderId}/files/{fileId}/access` | Implementada (SPEC-002) |
| `createFileGrant` | `POST /api/v1/folders/{folderId}/files/{fileId}/access/grants` | Implementada (SPEC-002) |
| `deleteFileGrant` | `DELETE /api/v1/folders/{folderId}/files/{fileId}/access/grants/{grantId}` | Implementada (SPEC-002) |
| Health check | `GET /health` | — |

`createFile` exige a permissão da finalidade (`files.files.create`; no anexo do Chat, `files.chatAttachments.create`), valida `contentType` e `sizeBytes` pela política de envio da finalidade e responde HTTP 400 com `VALIDATION_ERROR` para tipo, tamanho, campo ausente, inválido ou desconhecido (ADR-011). O registro nasce `quarantined`, com o usuário autenticado como responsável, e a resposta traz o `fileId` e a URL assinada de escrita. O `uploadBatchId` opcional (UUID, SPEC-040) é gravado em `files.upload_batch_id`, não volta nas respostas e só agrupa os [avisos do resultado da verificação](#avisos-do-resultado-da-verificação).

`getFile` devolve o detalhe do arquivo (`File`): nome, quando informado, tipo, finalidade, situação (`quarantined`, `released` ou `removed`), responsável pelo envio e data de envio. Ele responde em qualquer situação, inclusive em quarentena e removido, para o cliente mostrar que o arquivo está em verificação ou foi removido, e nunca entrega conteúdo nem URL. Arquivo inexistente recebe HTTP 404 com `FILE_NOT_FOUND`.

`getFile` e `getFilePreviewUrl` exigem `files.files.read`, resolvida pela Auth API. Sem ela, ou com ela só condicional a escopo (a avaliação de escopo do ADR-007 ainda não existe aqui, e o serviço falha fechado), a resposta é HTTP 403 com `FORBIDDEN` e `details.requiredPermission`. A permissão é verificada antes da busca, e o 403 não revela se o arquivo existe nem a situação dele. Enquanto as permissões por pasta (FEAT-ARQ-005, recorte `posterior`) não existem, quem tem `files.files.read` sem escopo visualiza qualquer arquivo, exceto a foto de perfil de outra pessoa: a foto de perfil só é visualizada por quem a enviou, e os demais recebem HTTP 403, inclusive com a foto em quarentena (TASK-ARQ-003).

`searchFiles` busca nos metadados do serviço (ADR-001), com paginação: `search` procura no nome sem diferenciar maiúsculas de minúsculas; `contentType`, `uploadedById` e o período `uploadedFrom` (inclusivo) e `uploadedTo` (exclusivo), em ISO 8601 com fuso, se combinam; `pageSize` vai de 1 a 100, com padrão 20; a ordenação é por `name` ou `uploadedAt`, com padrão `uploadedAt` decrescente, e arquivos sem nome ficam por último na ordenação por nome. Só arquivos `released` aparecem, e fotos de perfil nunca aparecem, nem para quem as enviou. Página além da última devolve a última, e sem resultados a resposta traz `items` vazio e `totalPages` 0. Exige `files.files.read` sem escopo, como o `getFile`; parâmetro desconhecido ou inválido, data sem fuso ou `uploadedFrom` igual ou posterior a `uploadedTo` respondem HTTP 400 com `VALIDATION_ERROR`.

As operações internas são chamadas por outros serviços, como Estrutura Organizacional para a foto da propriedade. Elas exigem um access token aceito pela Auth API, mas nenhuma permissão de usuário: o consumidor autoriza o próprio recurso antes de chamar. A autenticação entre serviços ainda é PENDENTE no `docs-sura`; até ela existir, como na TASK-AUTH-031, as operações internas só respondem com `SURA_ENV` `local` ou `test`, e nos demais ambientes respondem HTTP 404, como rota inexistente.

## Pastas e acesso

As rotas de pasta seguem o [ADR-054 — Modelo de acesso às pastas de Arquivos](../../docs/02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md) e a [SPEC-002](../../specs/002-acesso-por-pastas/spec.md); as regras ficam lá e no contrato. No código:

- O avaliador de acesso fica em `domain/access.py`, e o mesmo predicado existe em SQL no repositório de pastas, para a lista e a busca. Os casos compartilhados de `tests/support/access_cases.py` conferem que os dois concordam (`tests/integration/test_visibility_parity.py`).
- A cada pedido, `application/access_context_service.py` busca em paralelo os perfis e o vínculo oficial em Usuários e as unidades de que a pessoa é responsável em Estrutura Organizacional, sem cache. Quem tem `files.folders.readAll` não dispara essas consultas, nem o arquivo fora de pastas.
- O acesso de emergência vale para a árvore da pasta: o avaliador recebe as subpastas por `list_subfolder_ids`, e o SQL usa uma CTE recursiva (`with_subfolders`).
- Com Usuários ou Estrutura fora do ar, o serviço falha fechado: a resposta é HTTP 503 quando a negação dependia da fonte que faltou.
- A concessão individual, o acesso de emergência e cada arquivo aberto durante ele vão para a auditoria, na categoria "Acesso excepcional a arquivos" (ADR-008). Os demais eventos vão para o histórico da pasta e para "Alterações de cadastro" (ADR-029). O log técnico não leva nome de pessoa nem motivo.

## Envio do binário

O binário não passa pelo serviço (ADR-015). O cliente envia o conteúdo direto ao bucket de quarentena (`S3_BUCKET_QUARENTENA`):

```http
PUT {uploadUrl}
Content-Type: <contentType informado na criação>
Content-Length: <sizeBytes informado na criação>
```

A URL assina `Content-Type` e `Content-Length`. Um envio com outro tipo ou com tamanho diferente do declarado é recusado pelo próprio armazenamento, o que mantém o limite do tipo também no envio. A validade padrão é de 10 minutos (`FILES_UPLOAD_URL_TTL_SECONDS`).

### Política de envio

A política (`domain/upload_policy.py`) é a mesma no `createFile` e em `getFileUploadPolicy`, que o aplicativo usa para mostrar os formatos aceitos e conferir antes de enviar (SPEC-001, FR-002 e FR-005). Ela segue a seção "Finalidades, tipos e tamanhos" do contrato de Arquivos: imagem até 10 MB em todas as finalidades; documento até 25 MB na biblioteca (`general`) e no anexo do Chat; áudio até 25 MB e 5 minutos, só no anexo do Chat. Documento e áudio só são aceitos com varredura antimalware configurada (ADR-053, item 2), então fora de `local` e `test` dependem do antivírus real.

### Nova tentativa

Quando o envio do binário falha, o cliente reaproveita o registro (SPEC-001, FR-009): confirma com `completeFileUpload`, porque o conteúdo pode ter chegado sem a resposta, e, se ele não chegou, reenvia pela mesma URL ou pede outra com `renewFileUploadUrl`. A renovação só vale para quem criou o registro e enquanto a verificação não foi pedida; depois disso, ou com o arquivo `removed`, a resposta é HTTP 409 com `FILE_UPLOAD_CLOSED`.

## Confirmação do envio e verificação imediata

`completeFileUpload` confirma que o binário terminou de chegar. Só quem criou o registro pode confirmar. O serviço confere que o conteúdo está no bucket de quarentena (sem ele, HTTP 409 com `FILE_CONTENT_NOT_RECEIVED`), responde na hora com o arquivo ainda `quarantined` e roda a verificação do ADR-023 e do ADR-053 depois da resposta, no mesmo processo (SPEC-001, pesquisa R1). Confirmar de novo devolve a situação atual, sem pedir outra verificação. Uma falha na verificação imediata não muda o arquivo: ele continua em quarentena, e a rotina da quarentena o verifica na execução seguinte. O log técnico (`upload_event_log.py`) registra a confirmação e o resultado com o identificador, a finalidade e o tipo, nunca o nome do arquivo; o motivo da recusa fica só nele, e o cliente vê `removed` (FR-012).

## Leitura do conteúdo

`getFilePreviewUrl`, pedida pelo próprio usuário para a pré-visualização (FEAT-ARQ-002), e `issueFileReadUrl`, de consumo interno, devolvem o mesmo `ReadUrl`: uma URL assinada de `GET` que vale 15 minutos (ADR-015), só para arquivo `released`, e sempre no bucket de liberados (`S3_BUCKET_ARQUIVOS`). Arquivo em quarentena recebe HTTP 409 com `FILE_IN_QUARANTINE`; arquivo inexistente ou removido, HTTP 404 com `FILE_NOT_FOUND`. As duas diferem só em quem é autorizado: a pré-visualização exige `files.files.read` do usuário e responde em qualquer ambiente; a interna não exige permissão de usuário e só responde em `local` e `test`.

## Vínculos e rotina de órfãos

O consumidor informa que passou a usar o arquivo com `linkFile` e que deixou de usar com `unlinkFile`. As duas operações respondem HTTP 204 e são idempotentes, para permitir retentativa. Arquivo inexistente responde 404; vincular arquivo removido também.

O Serviço de Chat também consome as duas operações, para o anexo da mensagem (`resourceType: chatMessage`, SPEC-029). Nesse tipo, `linkFile` exige o parâmetro de consulta `authorUserId`, com o autor da mensagem: sem ele, HTTP 400 `VALIDATION_ERROR` com `details.field: authorUserId`. Só é vinculado o arquivo `chatAttachment` enviado por essa pessoa (`uploadedById`); o de outra finalidade ou de outra pessoa recebe a mesma resposta do arquivo inexistente, HTTP 404 `FILE_NOT_FOUND`, sem revelar que ele existe (ADR-054, item 11). Nos demais tipos, `authorUserId` é ignorado, e `unlinkFile` não o usa.

## Resumo do arquivo para o Chat

`getFileSummary` (`GET /api/v1/files/{fileId}/summary`) é de consumo interno, só para o Serviço de Chat (`x-sura-consumidor: [chat]`; outro serviço recebe HTTP 403). Devolve `id`, `name` (quando informado), `purpose`, `contentType`, `sizeBytes`, `status` e `uploadedById`, sem conteúdo nem URL, para o Chat conferir o anexo sem confiar no tipo declarado pelo aplicativo (SPEC-029, R10). Atende o arquivo em qualquer situação, inclusive `quarantined` e `removed`; arquivo inexistente responde HTTP 404 `FILE_NOT_FOUND`. A autenticação é a das demais operações internas (ADR-031): token de serviço fora de `local` e `test`.

A rotina de órfãos remove dos dois buckets e marca como `removed` o arquivo que estiver sem vínculo há mais de 24 horas (ADR-015), em qualquer situação, inclusive em quarentena. A janela começa na criação do registro e recomeça a cada desvínculo. Cada execução faz uma passagem e termina; de dentro de `services/files-api`, com as mesmas variáveis do serviço:

```bash
python -m files_api.jobs.remove_orphan_files
```

Cada remoção bloqueia a linha do arquivo (`SELECT ... FOR UPDATE`), confere de novo se ele continua órfão, apaga o objeto e só então marca o registro `removed`. Vincular e desvincular bloqueiam a mesma linha, então um vínculo que chega durante a rotina espera e encontra o arquivo já removido (404), ou a rotina encontra o vínculo e não apaga. Desvincular remove o vínculo e recomeça a janela de 24 horas na mesma transação, gravando só `unlinked_at` e `updated_at`.

A saída é uma linha JSON por arquivo removido ou com falha e um resumo (`orphan_cleanup_finished`). O código de saída é 1 quando algum arquivo não pôde ser removido; ele volta na execução seguinte. O agendamento diário fica com o ambiente que executa o serviço.

## Quarentena e verificação de conteúdo

Todo arquivo nasce `quarantined` e só passa a `released` depois da verificação do ADR-023. O conteúdo fica em dois buckets:

| Bucket | Conteúdo | Quem lê |
| --- | --- | --- |
| `S3_BUCKET_QUARENTENA` | O envio do cliente (chave `<fileId>`) e o JPEG reprocessado (`<fileId>.reprocessado`) | Só as rotinas do serviço e a varredura |
| `S3_BUCKET_ARQUIVOS` | Só o JPEG aprovado (chave `<fileId>`) | URLs assinadas de leitura |

A separação em dois buckets é proposta da TASK-ARQ-002 e ainda não está registrada em documento aprovado do `docs-sura`. A URL de escrita só alcança a chave do envio: gravar de novo com ela, enquanto válida, não altera o que foi varrido nem o que é servido.

A verificação segue a ordem do ADR-023:

1. **Conteúdo real:** o tipo é identificado pelos bytes (Pillow) e precisa ser o declarado na criação.
2. **Limites:** até 10.485.760 bytes e até 8000 px de largura e de altura (contrato de Arquivos). As dimensões vêm do cabeçalho, antes de decodificar os pixels.
3. **Reprocessamento:** toda imagem vira JPEG (qualidade 90), sem EXIF, geolocalização nem perfil ICC, com a orientação aplicada e as cores em sRGB. O registro passa a `image/jpeg` com o novo tamanho, e o original não é preservado.
4. **Varredura:** o JPEG reprocessado vai à varredura antimalware pela interface `MalwareScanner`.
5. **Liberação:** só com aprovação explícita em até 15 minutos o JPEG é copiado para o bucket de liberados e o arquivo passa a `released`.

| Situação | Resultado |
| --- | --- |
| Tipo diferente do declarado, acima dos limites ou não convertível | `removed`, com o motivo no log técnico |
| Reprovado na varredura | `removed`, com evento de segurança |
| Sem resultado em 15 minutos (inclusive varredura indisponível ou não configurada) | `removed`, com evento de segurança |

O evento de segurança sai como uma linha JSON na saída padrão, na categoria `security` do ADR-008, com o arquivo, o usuário e o motivo, e nunca com o conteúdo, o nome ou a chave do objeto.

### Varredura antimalware

`FILES_SCAN_BACKEND` escolhe a implementação, sem mudança no fluxo:

- vazio: nenhuma varredura configurada. Todo pedido falha como indisponível, e nenhum arquivo é liberado;
- `simulated`: varredura simulada do ADR-021, só aceita com `SURA_ENV` `local` ou `test`. Em qualquer outro ambiente, o serviço não sobe. O resultado vem de `FILES_SCAN_SIMULATED_RESULT`: `approve`, `reject`, `no_response` ou `unavailable`.

A varredura simulada não analisa nada. O serviço real é escolhido na TASK-INFRA-006, e a integração com ele é outra Task.

### Rotina da quarentena

A rotina abaixo é a contingência da verificação imediata: a cada execução, ela verifica o envio cujo conteúdo chegou sem a confirmação e o que a verificação imediata não terminou, e remove os arquivos sem resultado da varredura em 15 minutos (*fail closed*). De dentro de `services/files-api`, com as mesmas variáveis do serviço:

```bash
python -m files_api.jobs.verify_quarantine
```

Cada execução faz uma passagem e termina. O agendamento fica com o ambiente que executa o serviço, com intervalo bem menor que 15 minutos. No Docker Compose local, o contêiner `files-quarantine` repete a rotina a cada `FILES_QUARANTINE_INTERVAL_SECONDS` segundos (padrão `30`, TASK-INFRA-016), e um envio pela URL assinada chega a `released` sem execução manual; veja [Serviço de Arquivos e rotina da quarentena](../../README.md#serviço-de-arquivos-e-rotina-da-quarentena). Fora do Docker, rode o comando acima à mão ou em laço. A rotina precisa de `FILES_REPOSITORY_BACKEND=postgres`: com `memory`, cada processo tem os próprios registros, e a rotina não vê os arquivos criados pela API. A saída é uma linha JSON por arquivo tratado ou com falha e um resumo (`quarantine_pass_finished`); o código de saída é 1 quando algum arquivo falhou.

## Avisos do resultado da verificação

Quando um arquivo sai da quarentena, o serviço avisa quem o enviou pelo Serviço de Notificações (`publishNotifications`, [Contrato OpenAPI de Notificações](../../docs/04-contratos/openapi/notificacoes.openapi.yaml); [SPEC-040](../../specs/040-notificacoes-do-sura/plan.md), D3, D17 e D18; [ADR-060](../../docs/02-arquitetura/adrs/ADR-060-push-do-aplicativo-por-fcm-e-apns.md)). Quais arquivos geram aviso está em `application/file_notifications.py`: o da biblioteca liberado ou recusado, agrupado pelo `uploadBatchId` de `createFile`, e a foto de perfil recusada já vinculada. O motivo da recusa nunca vai no evento.

- O evento é gravado na tabela `notification_outbox` dentro de `transition`, na transação da mudança do arquivo, por qualquer um dos caminhos (verificação imediata, rotina da quarentena, prazo vencido).
- Depois do commit, o serviço tenta publicar na hora (`publish_now`); o que não foi aceito fica para a rotina `python -m files_api.jobs.publish_notifications`, que faz uma passagem e termina. No Compose, o laço `files-notifications` a repete a cada `FILES_NOTIFICATIONS_INTERVAL_SECONDS` (padrão `30`). O aceito é apagado; os outros voltam com espera crescente, de 5 segundos a 5 minutos, ou de uma hora quando o Serviço de Notificações os recusa com 400 ou 403; e o pedido com mais de 30 dias é apagado sem publicar.
- A tabela vem da migração `20261214_spec040a_notification_outbox`, e a coluna `files.upload_batch_id`, da `20261214_spec040b_upload_batch_id`.
- O acesso de emergência aberto numa pasta avisa os responsáveis da unidade dona (`files.emergencyAccessOpened`): o pedido é gravado na transação da abertura e segue o mesmo caminho. Os horários do aviso saem no fuso `FILES_TIME_ZONE` (padrão `America/Sao_Paulo`).
- Variáveis `NOTIFICATIONS_API_BASE_URL` (no Compose, `http://notifications-api:8060/api/v1`) e `NOTIFICATIONS_API_TIMEOUT_SECONDS` (padrão `3`). O token de serviço é o de `arquivos`, com `SERVICE_CLIENT_SECRET`. Os avisos só saem com `FILES_REPOSITORY_BACKEND=postgres`.

`tests/integration/test_FileNotifications.py` confere o pedido contra um PostgreSQL de verdade e é pulado sem `FILES_TEST_POSTGRES_URL`, apontando para um banco descartável (cada teste recria o esquema `public`):

```bash
FILES_TEST_POSTGRES_URL=postgresql+psycopg://postgres:SENHA@127.0.0.1:5432/files_test \
    python -m pytest services/files-api/tests/integration/test_FileNotifications.py
```

## Como rodar

Da raiz do monorepo:

```bash
python -m pip install -e "packages/python/sura-common[dev]" -e "services/files-api[dev]"
python -m ruff check services/files-api/src services/files-api/tests services/files-api/alembic
python -m pytest services/files-api
uvicorn files_api.main:app --port 8030
```

Com PostgreSQL, defina `FILES_REPOSITORY_BACKEND=postgres` e `DATABASE_URL`, e aplique as migrations de dentro de `services/files-api`:

```bash
alembic upgrade head
```

As variáveis estão em [`.env.example`](.env.example). A SPEC-001 acrescentou:

| Variável | Uso | Padrão |
| --- | --- | --- |
| `USERS_API_BASE_URL` | Também a consulta do nome de quem enviou (`lookupUsersByIds`). Até a SPEC-009, aponta para o mock de Usuários do Compose (ADR-021) | — |
| `USERS_API_CIRCUIT_FAILURE_THRESHOLD` | Falhas seguidas do Serviço de Usuários que abrem o circuit breaker da consulta de nomes | `5` |
| `USERS_API_CIRCUIT_RESET_SECONDS` | Tempo com o circuito aberto antes de tentar de novo | `30` |
| `SERVICE_CLIENT_SECRET` | Segredo de `arquivos` para pedir o token de serviço à Auth API (ADR-031). Vazio, o token não é enviado, o que só `local` e `test` aceitam; nos demais ambientes, o serviço não sobe | vazio | As do armazenamento (`S3_*`) têm os mesmos nomes do `infra/compose/.env.example`. As URLs de escrita e de leitura são assinadas com `S3_PUBLIC_ENDPOINT_URL`, o endereço que o navegador ou o aplicativo abre; as rotinas do serviço usam `S3_ENDPOINT_URL`.

### Registro do catálogo de permissões

O catálogo `PERMISSION_CATALOG` (`domain/permissions.py`) é registrado no Serviço de Usuários pelo comando de implantação abaixo ([ADR-007](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)), no modelo do comando do `org-api` ([TASK-ORG-020](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/backend/task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md)). Ele envia `PUT /permission-catalogs/files` (`registerPermissionCatalog`) com `files.files.create` e `files.files.read`, a descrição de cada uma (`PERMISSION_DESCRIPTIONS`) e os escopos aceitos (`PERMISSION_ALLOWED_SCOPES`), hoje `allowedScopes: []` nas duas. Sem esse registro, o perfil `admin` não recebe nenhuma permissão `files.*`, e todas as operações respondem HTTP 403.

```bash
USERS_API_BASE_URL=http://localhost:8020/api/v1 python -m files_api.register_permission_catalog
```

A chamada tem timeout (`USERS_API_TIMEOUT_SECONDS`, padrão 2 segundos) e repete uma vez (`USERS_API_MAX_RETRIES`) depois de falha de rede ou de erro 5xx, porque o `PUT` é idempotente; uma recusa 4xx não é repetida. O comando escreve uma linha JSON no logger `files_api.permission_catalog`, com `registered` e `discontinued` no sucesso e `reason` (e `statusCode`, quando houver) na falha, e termina com código de saída 1 quando o registro falha (Serviço de Usuários fora do ar, recusa ou resposta fora do contrato). Rodar de novo devolve o mesmo `registered` e `discontinued` vazio. Uma permissão retirada do catálogo é descontinuada no Serviço de Usuários, sai dos perfis e não volta.

No Docker Compose, o serviço `files-api-catalogo` roda o comando a cada subida, contra o `users-api` real, depois que ele fica saudável. A falha não impede o `files-api` de subir; confira com `docker compose logs files-api-catalogo`. A carga inicial do `users-api` (`users-api-carga`) só roda depois que os registros dos catálogos terminam com sucesso (TASK-INFRA-019). Se o registro falhar, corrija e suba de novo, o que não duplica nada:

```bash
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml up -d files-api-catalogo users-api-carga
```

#### Limpeza manual do cache de autorização no ambiente local

O registro só invalida o cache de autorização da Auth API quando descontinua uma permissão, e a entrada do cache não expira ([ADR-030](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), seção "Invalidação do cache de autorização"). Por isso, numa base em que o administrador já consultou as permissões antes do registro, `files.files.*` só chega a ele depois de limpar o cache à mão. A invalidação ao incluir permissões depende da revisão do ADR-030, ainda em rascunho (pendência da TASK-ARQ-006).

No ambiente local, com o cache no Redis do Compose (`AUTHORIZATION_CACHE_BACKEND=redis`), suba a versão global do cache, o que descarta as entradas de todos os usuários:

```bash
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec redis redis-cli INCR auth-api:authorization:global-version
```

Para descartar só a entrada do administrador de desenvolvimento (`dev-user-local`), apague a chave dele:

```bash
docker compose --env-file infra/compose/.env -f infra/compose/docker-compose.yml exec redis redis-cli DEL "auth-api:authorization:{dev-user-local}:entry"
```

Com `AUTHORIZATION_CACHE_BACKEND=memory`, reiniciar a `auth-api` tem o mesmo efeito. A próxima requisição do administrador consulta o Serviço de Usuários de novo e recebe as permissões registradas.

### Testes de integração

`tests/integration` verifica, contra o armazenamento local da TASK-INFRA-003, o bloqueio de acesso sem assinatura, a validade de 15 minutos da URL de leitura, também quando emitida pela pré-visualização, a recusa de envio diferente do declarado, a separação entre os buckets de quarentena e de liberados, a liberação de HEIC como JPEG, a reprovação, o reenvio pela mesma URL e a rotina de órfãos. Os testes são pulados sem `FILES_S3_INTEGRATION=1`. Com o S3 local de pé (`docker compose up -d s3 s3-init`, em `infra/compose`) e as variáveis `S3_*` do `infra/compose/.env` exportadas, com `S3_ENDPOINT_URL=http://localhost:9000`:

```bash
FILES_S3_INTEGRATION=1 python -m pytest services/files-api/tests/integration
```

Sem Docker, os mesmos testes rodam contra o binário do SeaweedFS na versão do Compose (`windows_amd64.zip` ou equivalente da [release 4.48](https://github.com/seaweedfs/seaweedfs/releases/tag/4.48)), com um arquivo de identidades igual ao gerado por `infra/compose/s3/iniciar-s3.sh`:

```bash
weed server -dir=<pasta-de-dados> -ip=localhost -ip.bind=127.0.0.1 -master.volumeSizeLimitMB=128 -s3 -s3.port=9000 -s3.config=<identidades.json>
echo "s3.bucket.create -name sura-arquivos-local" | weed shell -master=localhost:9333
```

No PowerShell, passe cada argumento entre aspas (`"-ip=localhost"`): sem elas, `-ip=127.0.0.1` chega ao `weed` cortado. Antes dos testes, `python infra/compose/s3/verificar_url_assinada.py` confirma que o armazenamento recusa assinatura adulterada e URL expirada.

`tests/integration/test_PostgresIntegration.py` roda as migrations e o repositório contra um PostgreSQL de verdade, incluindo o bloqueio da linha do arquivo com duas conexões ao mesmo tempo (vínculo × rotina de órfãos), que o SQLite dos testes de unidade ignora. Os testes são pulados sem `FILES_POSTGRES_URL`, que precisa de um usuário com permissão para criar bancos; cada teste cria e apaga o próprio banco:

```bash
FILES_POSTGRES_URL=postgresql://<usuario>:<senha>@localhost:5432/postgres python -m pytest services/files-api/tests/integration/test_PostgresIntegration.py
```

Com a mesma variável rodam também, no PostgreSQL, os testes das pastas (SPEC-002): `test_visibility_parity.py` (o avaliador e o predicado SQL dão a mesma resposta), `test_FolderVisibilityIntegration.py` (raiz com a subpasta sem a pasta-mãe, página da busca contada depois do predicado, fonte fora do ar e a corrida entre a exclusão da pasta e um envio para ela) e `test_FolderGrantsIntegration.py` (a concessão e a retirada valem na consulta seguinte). Sem a variável, os três rodam só em SQLite, e a corrida é pulada, porque o SQLite ignora o `SELECT ... FOR UPDATE`.

### Rotina do fim e do vencimento

O acesso individual e o de emergência deixam de valer sozinhos, pela data de fim na consulta. A rotina abaixo só grava na auditoria o fim de cada acesso de emergência e o vencimento de cada acesso individual que ainda não foram registrados, uma vez cada, e não muda acesso:

```bash
python -m files_api.jobs.record_access_expirations
```

Cada execução faz uma passagem e termina, com um resumo JSON sem nome de pessoa nem motivo. No Docker Compose local, o contêiner `files-quarantine` a roda depois da `verify_quarantine`, no mesmo intervalo. Precisa de `FILES_REPOSITORY_BACKEND=postgres`.

## Dependências de outros serviços

| Dependência | Uso | Situação |
| --- | --- | --- |
| Auth API | `GET /auth/me/permissions` (`getCurrentUserPermissions`), com o access token recebido, para resolver as permissões (ADR-007). Variáveis `AUTH_API_*` | Mesmo cliente do `org-api`: timeout, uma retentativa, circuit breaker e `X-Correlation-ID` (HLD geral, seção 5.4). Indisponível, a operação responde HTTP 503 com `SERVICE_UNAVAILABLE` (fail closed) |
| Serviço de Usuários | `PUT /permission-catalogs/files` (`registerPermissionCatalog`), no comando de registro do catálogo, sem access token; e `lookupUsersByIds`, com o token de serviço, para o nome de quem enviou (`uploadedByName`) em `getFile`, `searchFiles` e `getFileUploaderOptions` (SPEC-001, FR-020). Variáveis `USERS_API_*` | Implementadas no `users-api`: o registro do catálogo pela TASK-USER-004 e a consulta de nomes pela SPEC-009, com `arquivos` entre os consumidores. Com o Serviço de Usuários fora do ar, o circuito abre e as respostas saem sem `uploadedByName`, sem falhar |
| Serviço de Usuários, no acesso às pastas | `getUserAuthorization` (perfis), `getUserOfficialLink` (unidade), `listRoleDirectory` e `lookupUsersByIds`, com o token de serviço (SPEC-002) | Fora do ar, o que dependia deles não é concedido (ADR-054) |
| Estrutura Organizacional | `getUserManagedUnits` (unidades de que a pessoa é responsável), `getUnitManagers` (responsáveis da unidade dona, para o aviso de emergência), `lookupPropertiesByIds` (tipo e nome da propriedade) e `listPropertyDirectory` (propriedades e setores ativos da concessão), com o token de serviço. Variáveis `ORG_API_*` | As quatro estão no `org-api`. Sem `getUnitManagers`, a abertura do acesso de emergência responde 503 e nada é gravado. Mesmas garantias do cliente de Usuários |
| Serviço de Notificações | `publishNotifications`, com o token de serviço, para os avisos do resultado da verificação (SPEC-040) e do acesso de emergência (SPEC-002). Variáveis `NOTIFICATIONS_API_*` | Fora do ar, o pedido fica no banco e é repetido pela rotina `files_api.jobs.publish_notifications`, sem afetar a verificação |
| Auth API, token de serviço | `issueServiceToken`, com o identificador `arquivos` e `SERVICE_CLIENT_SECRET` (ADR-031) | O token fica guardado até pouco antes de vencer; sem ele, a consulta de nomes fica indisponível e as respostas saem sem o nome |
| Armazenamento compatível com S3 | Assinatura das URLs de escrita e de leitura, calculada localmente, sem chamada de rede; leitura, gravação e remoção de objetos pelas rotinas da quarentena e de órfãos | No ambiente local, o S3 da TASK-INFRA-003, com os buckets de quarentena e de liberados |
| Varredura antimalware | Pedido de varredura do JPEG reprocessado e recebimento do resultado (ADR-023), pela interface `MalwareScanner` | Serviço externo ainda não escolhido (TASK-INFRA-006). No ambiente local, a varredura simulada do ADR-021 (`FILES_SCAN_BACKEND=simulated`); fora dele, nenhuma, e nenhum arquivo é liberado |

## Limites desta versão

- Fora de `local` e `test`, nenhum arquivo é liberado até a integração com o serviço de varredura real.
- O motivo da remoção na quarentena não chega ao consumidor: o contrato de Arquivos ainda não define como, porque a reprovação acontece depois do envio. Ele fica no log técnico.
- PNG e WebP também são reprocessados para JPEG, e a transparência se perde: o "formato padronizado" do ADR-023 não está definido para esses tipos.
- A política de ciclo de vida do bucket de quarentena (expirar objetos com mais de 24 horas) é da infraestrutura da AWS; o S3 local não reproduz ciclo de vida.
- As operações internas não respondem fora de `local` e `test` até a autenticação entre serviços.
- `resourceType` é uma lista fechada do contrato (`property` e `userProfile`); um tipo novo entra por mudança no contrato. Fora da lista, a resposta é HTTP 400 com `VALIDATION_ERROR`.
- O aviso do acesso de emergência aos responsáveis da unidade dona não é enviado até a notificação do aplicativo (SPEC-040, `DEC-060`); até lá, a abertura fica só na auditoria.
- O contrato de Arquivos não declara HTTP 503; o serviço responde 503 quando a Auth API está indisponível, como o `org-api`.
- Um token aceito pela Auth API sem a claim `sub` é recusado com HTTP 401 no `createFile`, porque o registro exige o responsável pelo envio (`uploadedById`).
- Uma permissão condicional a escopo (`scope`) ainda não autoriza a operação: só a permissão irrestrita autoriza.
- No Docker Compose local (`infra/docker/files-api.Dockerfile`, TASK-INFRA-016), o serviço fica atrás do gateway, em `http://localhost:8080/api/v1/files`, e a rotina de órfãos ainda não é agendada.
