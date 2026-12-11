# Pesquisa: Envio e pré-visualização de arquivo

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-09

As decisões de produto estão na spec e na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): DOC-076, DOC-056 q5, DEC-005, DEC-011, DEC-025, DEC-065 e DEC-066. As de mão única já têm ADR: [ADR-049 — Foto nas listas de pessoas](../../docs/02-arquitetura/adrs/ADR-049-foto-nas-listas-de-pessoas.md), [ADR-053 — Validação de documento e de áudio no Serviço de Arquivos](../../docs/02-arquitetura/adrs/ADR-053-validacao-de-documento-e-de-audio.md) e [ADR-054 — Modelo de acesso às pastas de Arquivos](../../docs/02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md). As respostas do Tech Lead de 2026-12-09 às brechas técnicas (C1, C2, T1 a T4, T6 e T12) estão aplicadas abaixo. Aqui ficam só as decisões técnicas do plano.

Dos quatro pontos com rascunho de decisão no [plano](plan.md#decisões-pendentes), R3 (finalidade da foto da propriedade e órfãos da biblioteca, D1) e R9 (foto de perfil de outra pessoa nas URLs em lote, D2) foram decididos pelo Tech Lead em 2026-12-09; R12 (rascunho do envio) e o aviso de limite de arquivos de R11 foram decididos na `DEC-079` (q2 e q1). Não há ponto em aberto.

## R1. Confirmação do fim do envio (T1)

- **Decisão:** operação nova `completeFileUpload` (`POST /files/{fileId}/upload-completion`), chamada pelo aplicativo depois do `PUT` na URL assinada. O `files-api` confere, com uma consulta de existência do objeto no bucket de quarentena, que o conteúdo chegou; responde HTTP 202 com o arquivo na situação atual e roda `QuarantineVerification.verify` depois da resposta, numa tarefa em segundo plano do FastAPI (`BackgroundTasks`), no mesmo processo. Sem o objeto, HTTP 409 `FILE_CONTENT_NOT_RECEIVED`. A operação é idempotente: `verify` já ignora o arquivo que não aguarda verificação, com o registro bloqueado em `transition`.
- **Contingência:** a rotina `files-quarantine` (`files_api.jobs.verify_quarantine`) continua igual e pega o envio não confirmado (aplicativo fechado, tarefa perdida num reinício). O prazo de 15 minutos do ADR-023 e o *fail closed* não mudam. A docstring de `quarantine.py` e de `verify_quarantine.py` deixa de dizer que o gatilho é `PENDENTE`.
- **Quem confirma:** só quem criou o registro, com a permissão de `createFile` para a finalidade dele. Outra pessoa recebe 403 (`UploadForbidden`).
- **Motivo:** independe do provedor de nuvem (ADR-044), ao contrário do evento do bucket, e não põe a varredura no caminho do envio (ADR-023, alternativa recusada). A tarefa em segundo plano tira da resposta a leitura de até 25 MB e a conversão da imagem.
- **Alternativas:** evento do armazenamento de objetos, recusado pelo Tech Lead (T1) por depender do provedor; verificação síncrona dentro da confirmação, recusada pela latência; fila gerenciada, recusada porque mensageria exige ADR (HLD, seção 5.4).

## R2. URL de escrita e nova tentativa (T2)

- **Decisão:** a validade continua 10 minutos (`FILES_UPLOAD_URL_TTL_SECONDS`, padrão 600), agora no contrato. Operação nova `renewFileUploadUrl` (`POST /files/{fileId}/upload-url`) emite outra URL para o mesmo `fileId`, sem novo registro, enquanto o arquivo está `quarantined` e a verificação não começou (`awaiting_verification`). Depois disso, ou com o arquivo `removed`, HTTP 409 `FILE_UPLOAD_CLOSED`. Tipo e tamanho continuam os do registro.
- **Forma do envio:** `PUT`, sem access token, com `Content-Type` igual ao declarado e o corpo com exatamente `sizeBytes` bytes, que a assinatura fixa. O contrato passa a dizer isso, e sai a pendência.
- **Nova tentativa no aplicativo (FR-009):** se a URL ainda vale, o aplicativo reenvia por ela; se venceu, pede outra. Antes de reenviar, tenta `completeFileUpload`: se o `PUT` anterior chegou e só a resposta se perdeu, a confirmação basta.
- **Motivo:** DOC-076 q6 (reaproveitar o registro) e T2. O registro novo a cada tentativa deixaria registros sem conteúdo.
- **Alternativas:** URL de validade longa, recusada pelo ADR-003 (validade curta); envio em partes (*multipart*), recusado: 25 MB não pede, e o envio em partes depende da API do provedor.

## R3. Finalidades, biblioteca e rotina de órfãos — decidida (D1)

- **Problema encontrado no planejamento:** a rotina de órfãos do ADR-015 remove todo arquivo sem vínculo há mais de 24 horas, inclusive o `general` (FEAT-ARQ-001, "Arquivo enviado e não vinculado"). Mas o arquivo da biblioteca nunca é vinculado a um recurso: hoje, o arquivo enviado pela tela de arquivos some 24 horas depois. A foto da propriedade também usa `general`, e por isso a biblioteca não pode ter regra própria de tipos (a foto da propriedade aceitaria PDF), nem de nome obrigatório (T4: a foto da propriedade é enviada sem nome quando a galeria não informa o nome do arquivo, `PropertyPhotoStep`), nem sair da rotina de órfãos.
- **Decisão (D1 do plano, Tech Lead, 2026-12-09):** a finalidade nova `propertyPhoto` para a foto da propriedade; `general` passa a ser só a biblioteca. A rotina de órfãos vale para `propertyPhoto`, `profilePhoto` e `chatAttachment`; na biblioteca, só remove o registro cujo conteúdo nunca chegou em 24 horas. Uma migração de dados troca para `propertyPhoto` a finalidade dos arquivos `general` com vínculo `property`. O aplicativo passa a enviar `propertyPhoto` no cadastro da propriedade.
- **Contrato e ADR:** escrito com a decisão, que está na revisão de 2026-12-09 do ADR-015, com merge na `dev` (PR #202). A entrada de `x-sura-pendencias` saiu do contrato.

## R4. Tipos, tamanhos e política por ambiente (ADR-053, item 2)

- **Decisão:** a tabela de tipos por finalidade fica num módulo de domínio (`files_api/domain/upload_policy.py`), lida pela validação de `createFile` e pela operação nova `getFileUploadPolicy` (`GET /files/upload-policy`). Documento e áudio entram na política só quando `FILES_SCAN_BACKEND` não está vazio. Como a varredura simulada é recusada fora de `local` e `test` (`settings.py`), isso dá exatamente a regra do ADR-053: aceitos em `local` e `test` com a simulada e, nos demais, só com um antivírus real configurado.
- **Como o aplicativo sabe:** chama `getFileUploadPolicy` ao abrir o envio e guarda a resposta na sessão. A etapa Arquivo mostra os formatos e o limite que vieram dela (FR-002), e a validação local usa os mesmos números (FR-005). Sem resposta, o aplicativo usa a lista só de imagens, que todo ambiente aceita, e o servidor confere de novo.
- **Tamanho:** o esquema passa o máximo de `sizeBytes` para 25 MB, e o limite do tipo (10 MB imagem, 25 MB documento e áudio) é conferido na validação, com `VALIDATION_ERROR` e `details.field: sizeBytes`.
- **Banco:** `files.content_type` é `VARCHAR(32)`, e o tipo do DOCX tem 71 caracteres. Uma migração aumenta a coluna para 128. É só alargamento, sem conversão de dados; desfazer exige que nenhum valor longo tenha sido gravado.
- **Alternativas:** devolver a lista no erro 400, recusado porque o aplicativo precisa mostrar os formatos antes da escolha (ARQ 01.01); fixar a lista no aplicativo, recusado porque ela muda por ambiente.

## R5. Validação própria de documento e de áudio (ADR-053, item 3)

A quarentena ganha um validador por família de tipo, atrás de uma porta única (`ContentValidator`), no lugar do par inspetor e conversor só de imagem. A imagem continua com Pillow (inspeção, limite de 8000 px e conversão para JPEG). Documento e áudio não são reescritos (ADR-053, item 4): os bytes aprovados são copiados para a chave do conteúdo verificado, que a URL de escrita não alcança, e é essa cópia que vai à varredura e é publicada. Assim, um `PUT` tardio na URL de escrita não troca o que foi verificado.

| Tipo | Biblioteca | Conferência |
| --- | --- | --- |
| PDF | `pypdf` (licença BSD), dependência nova | Assinatura `%PDF-`; recusa `is_encrypted`; percorre o catálogo, as páginas e as anotações e recusa `/JavaScript`, `/JS`, `/Launch` e `/EmbeddedFiles` ou `/EmbeddedFile`. PDF que o `pypdf` não abre é recusado. Até 5.000 páginas e 5 s de análise ([plano, M7](plan.md#m7--limite-de-páginas-e-prazo-da-análise-do-pdf)); fluxos descompactados até 8 MB cada e 50 MB juntos, e também recusa `/EF`, XFA, `/RichMedia`, `/GoToE`, `/ImportData` e `/SubmitForm` ([plano, M8](plan.md#m8--correções-da-revisão-de-código-back-end-e-aplicativo)) |
| DOCX, XLSX, PPTX | `zipfile` e `xml.etree.ElementTree` da biblioteca padrão | ZIP válido com `[Content_Types].xml` e a parte principal do tipo declarado (`word/document.xml`, `xl/workbook.xml` ou `ppt/presentation.xml`, conforme o tipo de conteúdo do Override); recusa `vbaProject.bin` e tipos de conteúdo de macro (`macroEnabled`, `vbaProject`). O arquivo com senha é um contêiner OLE, não ZIP, e cai na recusa do formato. Limites de descompactação: soma dos tamanhos descompactados até 300 MB, até 10.000 entradas e razão de compressão de até 200 por entrada, lidos do diretório central antes de abrir qualquer parte |
| TXT, CSV | Biblioteca padrão | Decodificação UTF-8 estrita (com ou sem BOM) e nenhum byte nulo |
| Áudio | Leitor de caixas MPEG-4 próprio, pequeno, em `infrastructure/media/` | `ftyp` com marca `M4A `, `mp42` ou `isom`; uma única trilha de áudio com amostra `mp4a`; duração de `mvhd` (escala de tempo e duração) até 300 segundos |

- **Por que sem `mutagen`:** é GPL. **Por que sem `defusedxml`:** o expat do Python 3.12 já recusa a expansão de entidades em massa, e o `[Content_Types].xml` é lido com limite de tamanho; não vale uma dependência nova.
- **Tempo de verificação de 25 MB (critério de revisão do ADR-023):** o teste de integração mede a validação de um PDF, um XLSX e um áudio de 25 MB no ambiente local, e o resultado vai na descrição do PR. O tempo do antivírus real só pode ser medido quando ele for contratado (TASK-INFRA-006, `PENDENTE`).
- **Motivo da recusa:** continua só no registro interno (`RejectionReason`), com valores novos `document_not_allowed` e `audio_not_allowed`; o cliente vê só `removed` (FR-012, DEC-065 q2).

## R6. Nome de quem enviou (T3)

- **Decisão:** o `files-api` chama `lookupUsersByIds` do `users-api` com o token de serviço (`arquivos`, audiência `usuarios`), copiando de `chat-api` o provedor do token (`infrastructure/clients/service_token.py`) e o cliente HTTP interno, e do próprio `files-api` o circuit breaker. Timeout de 2 s, uma retentativa, circuit breaker com 5 falhas e 30 s. Sem cache e sem réplica (ADR-001).
- **Onde:** `getFile` (1 identificador), `searchFiles` (uma chamada por página, até 100 identificadores distintos), `getFileUploaderOptions` (uma por página) e `completeFileUpload` não chamam, para não atrasar o envio.
- **Falha:** sem resposta, os itens vêm sem `uploadedByName` e a operação responde normalmente; o log registra `users_lookup_failed` com a correlação. O nome é dado de apoio (spec, História 5).
- **Contrato de Usuários:** só `arquivos` entra no `x-sura-consumidor` de `lookupUsersByIds`. No código do `users-api`, `arquivos` entra na lista de consumidores dessa operação, que ainda não está implementada: a implementação é da SPEC-009 (mapa G1). Até lá, o `files-api` usa o mock de Usuários do Compose (ADR-021).
- **Alternativas:** o aplicativo chamar Usuários, recusado porque a consulta é interna; guardar o nome no registro, recusado pelo ADR-001 e porque o nome muda.

## R7. Opções do filtro "Responsável pelo envio" (FR-020)

- **Decisão:** `getFileUploaderOptions` (`GET /files/uploaders`) agrupa por `uploaded_by_id` os arquivos que `searchFiles` devolveria (`released`, `general`), ordena pelo envio mais recente de cada pessoa e pagina (padrão 20, máximo 100). Os nomes vêm de uma chamada a `lookupUsersByIds` por página. Um índice novo em `(status, purpose, uploaded_by_id, uploaded_at)` atende o agrupamento.
- **Motivo da ordenação:** ordenar pelo nome exigiria resolver todos os nomes antes de paginar, numa chamada a outro serviço por bloco de 100 pessoas.
- **SPEC-002:** quando a regra de pasta entrar, a operação passa a considerar só os arquivos que a pessoa pode ver, como o `searchFiles`.

## R8. Situação do arquivo depois do envio (T6)

- **Decisão:** o aplicativo acompanha cada arquivo enviado por `getFile` (o `useFileVerification` já faz isso a cada 5 s). `quarantined` mostra ARQ 01.19, `released` ARQ 01.20, `removed` ARQ 01.21 e HTTP 404 ARQ 01.30. Sem campo de motivo (FR-012). A consulta para quando a tela sai, como hoje; não há aviso até a SPEC-040 (DEC-065 q1), e o ARQ 01.19 diz que o arquivo aparece em "Ver arquivos" quando for liberado (`DEC-079` q3).
- **Visibilidade:** `getFile`, `getFilePreviewUrl` e `getFileReadUrls` passam a entregar foto de perfil, foto da propriedade e anexo do Chat só a quem os enviou (ADR-054, item 6). `FileRecord.is_visible_to` vira a regra por finalidade.

## R9. URLs de leitura em lote (DEC-025 q2 e q3, ADR-049, DEC-065 q5)

- **Decisão:** `getFileReadUrls` (`POST /files/read-urls`), pública, com até 100 identificadores no corpo. `POST` porque 100 identificadores de até 64 caracteres passam de 6 KB numa URL. A resposta traz só os arquivos servidos, sem erro por item, para não revelar a situação do arquivo. Cada URL vale 15 minutos e é assinada localmente, sem chamada de rede por item. Uma consulta ao banco por lote (`WHERE id IN (...)`).
- **Quem recebe:** `general`, quem tem `files.files.read` (como `getFilePreviewUrl`); `propertyPhoto` e `chatAttachment`, só quem enviou; `profilePhoto` de outra pessoa: qualquer pessoa autenticada com sessão ativa, se a foto está `released` e com vínculo `userProfile` vigente (D2 do plano, decidida pelo Tech Lead em 2026-12-09). Como mexe em quem vê dado pessoal (LGPD), a regra está na revisão de 2026-12-09 do ADR-049, item 3, com merge na `dev` (PR #202).
- **Uso no aplicativo:** um gancho `useFileReadUrls(fileIds)` para as listas, que pede de novo as URLs perto de `expiresAt` e mostra as iniciais enquanto a foto não chega (ADR-049). A troca das listas de pessoas para a foto não é desta spec.

## R10. Pré-visualização de PDF no aplicativo (FR-015 e FR-018)

- **Decisão:** PDF.js (`pdfjs-dist`, Apache 2.0). No Android e no iOS, dentro de `react-native-webview` (dependência nova, da lista de bibliotecas do Expo SDK 58), com uma página HTML local que recebe os bytes do aplicativo; na web, o mesmo PDF.js direto num componente. O aplicativo baixa o PDF pela URL assinada para a memória (`fetch` → `ArrayBuffer`), sem gravar no aparelho, e entrega os bytes à página. A WebView roda com cache desligado e sem navegação externa. Imagem continua no `expo-image` com `cachePolicy="none"`, como já está.
- **Sem "baixar":** o PDF.js mostra só as páginas, sem a barra de ferramentas; não há ação de baixar (FR-019, DEC-065 q4). Expirado o acesso, o componente descarta os bytes e mostra ARQ 01.29 (FR-016).
- **Risco:** passar até 25 MB à WebView pode ser lento em aparelho fraco. A primeira tarefa do aplicativo é uma prova no *development build* com um PDF de 25 MB no Android e no iOS. Se falhar, a alternativa é `react-native-pdf` com `react-native-blob-util`, que grava um arquivo temporário no aparelho e por isso exige a mesma conferência de LGPD da cópia do arquivo (premissa da spec, L250).
- **Alternativas:** abrir a URL no navegador do sistema (`expo-web-browser`), recusado porque no Android o PDF é baixado, e não exibido; visualizador externo (Google Docs), recusado por mandar a URL do arquivo a terceiros.

## R11. Vários arquivos e falha parcial (FR-003)

- **Decisão:** até **10 arquivos por envio**. Cada arquivo tem o próprio registro, a própria URL e a própria confirmação; não há operação em lote no servidor. O aplicativo envia um arquivo por vez, na ordem da seleção, e mostra o andamento de cada um (ARQ 01.14). A falha de um não interrompe os seguintes nem desfaz os já enviados (ARQ 01.16). "Tentar de novo" repete só os que falharam, com o mesmo `fileId` (R2). O resultado de cada um vem do acompanhamento de R8 (ARQ 01.22).
- **Motivo:** um por vez mantém o uso da rede previsível no celular e a barra de cada arquivo fiel; 10 cobre o envio de um conjunto de documentos sem deixar a tela de andamento longa.
- **Aviso de limite:** os frames não mostram o que acontece ao escolher mais de 10. Decidido pela UX/UI na `DEC-079` q1: Alert no padrão do ARQ 01.12, que mantém os 10 primeiros, desenhado no ARQ 01.34. O seletor de imagens limita a seleção às vagas que restam (`selectionLimit` do `expo-image-picker`); a seleção do seletor de documentos é cortada nos 10 primeiros, com o aviso do ARQ 01.34, e o limite conta o envio inteiro ([plano, M6](plan.md#m6--limite-de-10-contado-sobre-o-envio-inteiro)).
- **Escolha de documentos:** `expo-document-picker` (dependência nova do Expo SDK 58), com vários arquivos e os tipos da política. Imagens continuam pelo `expo-image-picker`.

## R12. Rascunho do envio e "Cancelar" (FR-014) — decidida (`DEC-079` q2)

- **Situação:** o aplicativo não tem mecanismo de rascunho. Ele é da TASK-ORG-064, ainda sem responsável, e a cópia do arquivo no aparelho depende do Jurídico (premissa da spec, L250; J1). A spec diz que "só usa o rascunho quando ele existir".
- **Decisão (`DEC-079` q2, PO, 2026-12-09):** esta spec entrega "Cancelar" sem pop-up e sem rascunho; o "Continuar de onde parou?" (ARQ 01.18, hoje ARQ 14.01, da SPEC-014) e o cenário 3 da História 3 saem da 001 e entram com o mecanismo de rascunho. Critério que depende de outra tarefa é dependência, e não critério (AGENTS.md).

## R13. Progresso do envio (FR-008)

- **Decisão:** no Android e no iOS, `createUploadTask` do `expo-file-system` (já instalado), com `PUT`, envio binário a partir do arquivo e o retorno de progresso, sem carregar 25 MB na memória; na web, `XMLHttpRequest` com `upload.onprogress`. O tamanho vem do arquivo (`File.size`), e não da leitura inteira. O mock do aplicativo simula o progresso e a falha no meio (FR-008, ADR-021).
- **Conferência:** a tarefa confere na documentação versionada do Expo SDK 58 (`apps/mobile/AGENTS.md`) qual API de envio com progresso está disponível; se `createUploadTask` só existir no módulo `legacy`, ele é usado por esse caminho.
- **Alternativa:** `fetch`, recusado porque não informa o progresso do envio.

## R14. Permissão do anexo do Chat (C1 e C2)

- **Decisão:** `files.chatAttachments.create` entra em `PERMISSION_CATALOG` do `files-api`, sem escopo, registrada por `register_permission_catalog`. `createFile` com `purpose: chatAttachment` exige essa permissão; as demais finalidades, `files.files.create`. `chatMessage` entra no `ResourceType` (literal da rota de `linkFile` e `unlinkFile`). O `chat` como consumidor de `linkFile` e `unlinkFile`, o identificador do recurso e a tela do anexo ficam com a SPEC-029.
- **Motivo:** ADR-054, item 4, e respostas C1 e C2 do Tech Lead.

## R15. Retenção (T12)

- **Decisão:** nenhuma exclusão automática por prazo nesta spec e nenhuma configuração nova. Quando o Jurídico definir o prazo (J1), um ADR fixa os prazos por finalidade e liga a rotina de expurgo. A DEC-007 q1 (5 anos para anexos) fica preservada, porque nada é apagado antes disso. A rotina de órfãos não é retenção e continua (R3).
