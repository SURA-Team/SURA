# Pesquisa: Envio de arquivos — imagens, documentos e áudio

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-17

Cada item resolve uma dúvida técnica do [plano](plan.md). O que já está decidido no acervo é citado pelo identificador, sem copiar. O Serviço de Arquivos já entrega, desde a SPEC-001 (na `dev`), a finalidade `chatAttachment`, a permissão `files.chatAttachments.create`, o tipo de recurso `chatMessage`, `createFile`, `completeFileUpload`, `getFileUploadPolicy`, `issueFileReadUrl`, `linkFile` e `unlinkFile`; esta spec só acrescenta o que o Chat precisa.

## R1. Forma do anexo na mensagem

- **Decisão:** três valores novos de `kind`: `image` (uma imagem ou um álbum de 2 a 10), `document` e `audio` (um arquivo cada). A mensagem ganha `attachments`, uma lista de `MessageAttachment` na ordem do envio, com `id` próprio do Chat (não o `fileId`), `type`, `status` (`verifying`, `available` ou `rejected`), `contentType`, `sizeBytes`, e `name` (documento) e `durationSeconds` (áudio). **Nenhuma URL** vai na mensagem. A legenda é o `body` da mensagem de `kind: image`, texto comum com as regras da SPEC-024 e a formatação da SPEC-032.
- **Motivo:** T1 do mapa de contrato do Chat: as specs só acrescentam valores de `kind` e campos opcionais a `Message`. Um `kind` por tipo deixa o aplicativo que não o conhece mostrar "mensagem não suportada nesta versão". Sem URL na mensagem, a lista não depende do Serviço de Arquivos e não guarda URL que vence em 15 minutos (ADR-015, ADR-003).
- **Alternativas:** `kind: attachment` com `type` dentro de cada anexo, recusado porque um álbum e um documento têm regras diferentes de quantidade e de legenda, e o `kind` já é o discriminador; um anexo por mensagem, recusado porque o cenário 1.8 da spec manda o álbum numa mensagem só.
- **Como desfazer:** campos opcionais saem do contrato antes da primeira publicação do aplicativo.

## R2. Fluxo de envio

1. O aplicativo cria o registro de cada arquivo no Serviço de Arquivos (`createFile`, `purpose: chatAttachment`, com `files.chatAttachments.create`), envia o binário pela URL assinada e confirma (`completeFileUpload`). É o fluxo da SPEC-001; o Chat não vê o binário.
2. O aplicativo chama `sendMessage` com `clientMessageId`, `kind`, `attachments: [{fileId, durationSeconds?}]` e a legenda.
3. O Chat, sem lock aberto: se o `clientMessageId` já tem mensagem, devolve a gravada (idempotência da SPEC-024, R4) e termina. Senão, para cada `fileId`, chama `getFileSummary` (operação interna nova, [R10](#r10-alterações-no-contrato-de-arquivos)) e confere finalidade, tipo e situação (R3).
4. Gera o `messageId` e chama `linkFile` com `resourceType: chatMessage`, `resourceId: messageId` e `authorUserId`, para cada arquivo. O Serviço de Arquivos recusa com 404 o que não é `chatAttachment` ou não foi enviado pelo autor (ADR-054, item 11).
5. Grava a mensagem e os anexos na mesma transação da SPEC-024 (trava da conversa, `seq`, `message_attachments`, `search_text` da SPEC-033 se houver legenda), e distribui `message.created` e o push da SPEC-028, sem conteúdo.
6. **Se a gravação falhar,** o Chat desfaz os vínculos já feitos (`unlinkFile`); o que não conseguir desfazer entra em `pending_file_unlinks` ([R6](#r6-exclusão-expurgo-e-desvínculo)). Se outra requisição gravar o mesmo `clientMessageId` no meio do caminho, o Chat devolve a gravada e desfaz os vínculos do `messageId` que gerou.
7. Sem o Serviço de Arquivos (timeout, circuit breaker, 5xx): HTTP 503 `SERVICE_UNAVAILABLE`, e o aplicativo mostra "não enviada" com tentar de novo, como na SPEC-024. O arquivo já enviado ao armazenamento é reaproveitado na nova tentativa (mesmo `fileId`).
- **Motivo:** o vínculo antes da gravação garante que nenhuma mensagem aponte para arquivo que a rotina de órfãos (24 horas sem vínculo, ADR-015) possa apagar; a compensação cobre o caminho contrário. `linkFile` e `unlinkFile` são idempotentes (contrato de Arquivos), então a nova tentativa é segura.
- **Alternativas:** vincular depois da gravação, recusado porque uma falha deixaria mensagem sem vínculo e o arquivo sumiria em 24 horas; o aplicativo enviar o arquivo pelo Chat, recusado pela constituição (princípio VIII e ADR-003: o binário vai direto ao armazenamento, por URL assinada de Arquivos).

## R3. O que o Chat confere antes de aceitar

- **Por tipo de mensagem:**

  | `kind` | Anexos | Tipo do conteúdo (de `getFileSummary`) | Legenda | Duração |
  | --- | --- | --- | --- | --- |
  | `image` | 1 a 10 | `image/jpeg`, `image/png`, `image/heic`, `image/webp` | opcional, texto comum | proibida |
  | `document` | 1 | PDF, DOCX, XLSX, PPTX, TXT, CSV | proibida | proibida |
  | `audio` | 1 | o formato que o aplicativo grava (ADR-053) | proibida | obrigatória, de 1 a 300 s |

- **Falhas:** o que contraria a tabela, mais arquivo `removed`, de outra finalidade ou de outra pessoa: HTTP 400 `VALIDATION_ERROR` com `details.field: attachments`, sem dizer qual caso (não revela arquivo alheio). Mais de 10 imagens, ou `kind` diferente do tipo dos arquivos: o mesmo 400. A duração é só para exibir; o limite de 5 minutos é conferido pelo Serviço de Arquivos nos bytes (ADR-053, item 3).
- **Quem pode escrever:** as regras da SPEC-024, 023 e 022 (FR-007), conferidas antes de qualquer chamada ao Serviço de Arquivos.
- **Documento e áudio onde o ambiente não os aceita (cenários 2.1 e 3.1):** o `createFile` já recusa o tipo, então nenhum arquivo desses existe para ser anexado, e o `sendMessage` com `kind` `document` ou `audio` falha em R2, passo 3. O aplicativo sabe quais tipos o ambiente aceita pelo `getFileUploadPolicy` e mostra "Em breve" no CHAT 29.01. Sem configuração nova no Chat.
- **Tamanho:** de `getFileSummary`; o Arquivos já recusou acima de 10 MB (imagem) e 25 MB (documento e áudio) na criação.
- **Sem escolha em silêncio:** legenda em `document` e `audio` não é descrita na spec; o plano a proíbe, e a [pendência 2 da PO](plan.md#pendências-de-escopo-para-a-po) pergunta.

## R4. Verificação e disponibilidade (ADR-023)

- **Estados do anexo:** `verifying` (o arquivo está em quarentena), `available` (liberado) e `rejected` (removido pelo Serviço de Arquivos). A mensagem nasce com o estado que `getFileSummary` informou: `quarantined` vira `verifying`, `released` vira `available`.
- **Acompanhamento:** uma rotina do Chat, `verify_attachments`, lê os anexos `verifying` (índice parcial) em lotes, com `FOR UPDATE SKIP LOCKED`, e consulta `issueFileReadUrl` descartando a URL, como o Serviço de Usuários faz com a foto de perfil (SPEC-017): 200 é `available`, 404 é `rejected`, 409 continua `verifying`. Quando muda, o estado é gravado e a mensagem é redistribuída por `message.updated` (T2, SPEC-031), com os anexos no estado novo. Sem resposta da verificação em 30 minutos (o dobro da janela do ADR-023), o anexo vai a `rejected` com um alerta no log.
- **Sem depender da rotina para estar correto:** quem lê uma mensagem com anexo `verifying` já passa pela mesma consulta, limitada a uma por anexo por 5 segundos; a rotina serve para o evento chegar sem que ninguém precise abrir a conversa. Se a rotina parar, a leitura continua certa, só mais lenta para avisar.
- **Quem vê o quê:** `verifying` para todos os participantes, como indicação de processamento (CHAT 29.05); `available` para todos; `rejected` só para o autor, com o aviso do CHAT 29.07, e os demais não recebem o anexo (cenários 1.5 e 1.10).
- **Tela dos outros participantes quando todos os anexos foram reprovados:** não está na spec nem no Figma; vira [pendência da PO e da UX/UI](plan.md#pendências-de-escopo-para-a-po).
- **Motivo:** o Serviço de Arquivos não avisa quem consome (e criar um aviso seria outro contrato e outro serviço); a consulta de estado pelo `issueFileReadUrl` já tem precedente e não exige operação nova.
- **Alternativas:** webhook do Arquivos para o Chat, recusado por exigir contrato novo nos dois lados e fila; o aplicativo de cada participante consultar o Arquivos, recusado porque `getFile` só serve a quem enviou (ADR-054, item 6).
- **Como desfazer:** a rotina sai; a leitura continua conferindo o estado.

## R5. Ler o anexo: `getMessageAttachmentUrl`

- **Decisão:** `GET /chat/conversations/{conversationId}/messages/{messageId}/attachments/{attachmentId}/url`. O Chat confere, nesta ordem: a pessoa lê a mensagem (os períodos da SPEC-026); a mensagem existe e não foi excluída (404 `MESSAGE_NOT_FOUND`, como as demais, D-031-1); o anexo é dela e, se `rejected`, só o autor o recebe (404 para os outros); se `verifying`, 409 `FILE_IN_QUARANTINE`. Então chama `issueFileReadUrl`, com o token de serviço do Chat (ADR-031), e devolve `url` e `expiresAt`.
- **Link vencido:** o aplicativo guarda a URL só em memória até 30 segundos antes de `expiresAt` e pede outra quando precisa mostrar de novo, sem aviso (spec, casos de borda). Pede só o que está na tela (a lista usa a posição visível).
- **Segurança:** nenhuma URL de leitura é emitida antes de `released` (SC-002); o 404 igual para "não é seu" e "não existe" mantém SC-004. A URL de quem saiu do grupo só é emitida para mensagens até a saída (cenário de histórico).
- **Imagem em tela cheia e documento:** a mesma operação, com o `contentType` do anexo para o aplicativo escolher a visualização. Abrir e baixar documento: [conflito apontado ao PO](plan.md#pendências-de-escopo-para-a-po) com a SPEC-001.
- **Alternativa:** `getFilePreviewUrl` do Serviço de Arquivos, recusada: só serve a quem enviou o arquivo (contrato de Arquivos, ADR-054 item 6), e o Chat é quem sabe quem lê a conversa.

## R6. Exclusão, expurgo e desvínculo

- **Exclusão pelo autor ou pela moderação (SPEC-031):** exclusão lógica; a resposta deixa de trazer `attachments` (lista fechada da mensagem excluída, ADR-059, item 6), `getMessageAttachmentUrl` responde 404, e a linha e o vínculo continuam até o expurgo (ADR-059, item 5). A SPEC-031 já acrescentou `deletion` à lista fechada; esta spec confere que `attachments` fica fora dela.
- **Expurgo aos 5 anos (SPEC-026, ADR-059, itens 3 e 4):** `message_attachments` tem chave estrangeira para `messages` com `ON DELETE CASCADE`. Uma extensão do expurgo, `AttachmentPurgeExtension.before_delete`, grava os `fileId` e o `messageId` do lote em `pending_file_unlinks`, na mesma transação do `DELETE`. Depois do lote, a rotina do expurgo (e a próxima execução, se falhar) chama `unlinkFile` para cada linha e a apaga em 204 ou 404; a rotina de órfãos do Serviço de Arquivos remove o arquivo 24 horas depois (ADR-059, item 4). Nenhum `unlinkFile` dentro da transação do banco.
- **Desvínculo das compensações do envio (R2, passo 6):** usam a mesma tabela.
- **Edição:** a legenda do anexo **não é editável** no MVP (`EditRefusal.KIND_NOT_EDITABLE`, 409 `CONVERSATION_ACTION_NOT_ALLOWED`). A spec não pede e a SPEC-031 deixou a 029 dizer ([plano da 031, tabela de pontos compartilhados](../031-edicao-e-exclusao-de-mensagens/plan.md)). Está na [pendência 3 da PO](plan.md#pendências-de-escopo-para-a-po).

## R7. O que os anexos mudam nas outras specs do Chat

- **Busca (SPEC-033):** só a legenda entra em `search_text` (`search_document(body)`, no mesmo ponto de gravação do envio). O nome do arquivo e o conteúdo ficam fora (spec 033, casos de borda).
- **Push (SPEC-028):** o push não leva texto, nome de anexo nem prévia (FR-003 da 028; ADR-060, item 6); a mensagem com anexo segue a decisão do push como qualquer mensagem, sem mudança nesta spec.
- **Última mensagem na lista (`MessagePreview`):** a prévia de `image`, `document` e `audio` não tem `body` (ou tem a legenda, em `image`) e carrega o `kind`; o texto que o aplicativo mostra ("Foto", "Documento", "Áudio") é de UX e vira [pendência](plan.md#pendências-de-escopo-para-a-po).
- **Fixadas e favoritas (SPEC-034):** usam `Message` inteira; `attachments` aparece onde a mensagem aparece, e a URL é pedida por `getMessageAttachmentUrl` com a conversa da mensagem (`SavedMessageConversation`).
- **Recibos e leitura (SPEC-025):** sem mudança; a mensagem de anexo é uma mensagem.
- **Contrato WebSocket:** sem mudança de estrutura; `message.created` e `message.updated` usam o esquema `Message` e passam a levar `attachments`.

## R8. Aplicativo

- **Anexar (CHAT 29.01):** opções de galeria e câmera por `expo-image-picker` (já instalado); documentos por `expo-document-picker` (já instalado); áudio por gravação no aparelho. O aplicativo consulta `getFileUploadPolicy` para `chatAttachment`: tipo ausente da lista é "Em breve".
- **Gravação de áudio:** **dependência nova**, `expo-audio`, na versão do SDK 58 (documentação do Expo v58, `apps/mobile/AGENTS.md`). Necessária porque o gravador do aparelho é o único formato aceito pelo ADR-053 (AAC em MPEG-4) e nenhum pacote já instalado grava. Justificativa também no [Acompanhamento de complexidade](plan.md#acompanhamento-de-complexidade). Para na marca de 5 minutos (CHAT 29.11).
- **Envio:** reaproveita `services/files` (`upload-binary`, `file-rules`, `local-file`, `safe-file-name`) e `features/files` (`file-upload-model`, `useFileVerification`) da SPEC-001. A prévia e o álbum (CHAT 29.02 e 29.03) são da tela do Chat; o progresso (CHAT 29.04) vem do `upload-binary`. O álbum envia os arquivos em paralelo (no máximo 3 ao mesmo tempo) e chama `sendMessage` uma vez, depois que todos terminaram o envio ao armazenamento.
- **Falhas:** recusa de tipo e de tamanho pelas regras locais de `file-rules` antes de enviar (resposta rápida; a regra vale no servidor, princípio VIII), e pelo 400 do servidor; "não enviada" com tentar de novo na queda de conexão (CHAT 29.07), reaproveitando o `clientMessageId` e os `fileId` já criados.
- **Sem permissão e sem conexão (CHAT 29.12 a 29.14):** o aplicativo pede a permissão do sistema na hora de usar a câmera, a galeria ou o microfone, e mostra o caminho para conceder quando negada. Sem conexão, anexar fica indisponível, e os anexos já carregados continuam visíveis, enquanto a URL em memória valer; depois, a imagem some até voltar a conexão (nada do Chat fica guardado no aparelho, DEC-017 q4).
- **Mostrar:** imagem na bolha, em tela cheia ao tocar (CHAT 29.08); documento com nome, tipo e tamanho; áudio com reprodução e duração; "Em verificação" quando `verifying`. A reprodução do áudio usa a mesma `expo-audio`.
- **Conferência com o Figma:** quem implementa abre os frames antes do código; o que o frame não desenha (recusa acima do teto, álbum na conversa, mais de 10 imagens, álbum com imagem reprovada) é pedido à UX/UI, não preenchido (`AGENTS.md`, regra 8).

## R9. Segurança, privacidade e logs

- **Permissões:** `files.chatAttachments.create` para criar o arquivo (ADR-054, item 4); ler o anexo é poder ler a mensagem. Quem não tem a permissão de anexar não vê a opção, e o `createFile` recusa com 403.
- **Metadados:** a reconversão da imagem (ADR-023) descarta EXIF e geolocalização; documento e áudio são servidos como foram enviados (ADR-053, item 4), e os metadados deles ficam no arquivo.
- **Logs:** uma linha técnica por envio e por mudança de estado, com `action`, `correlationId`, `conversationId`, `messageId`, tipo, quantidade e `outcome`. **Nunca** o nome do arquivo, o `fileId` de outra pessoa, a legenda nem a URL.
- **Auditoria:** enviar anexo não é evento do ADR-008; a reprovação na verificação é evento de segurança do Serviço de Arquivos (ADR-023), não do Chat.
- **Limite de envios:** o acervo não define limite por pessoa; fica na [pendência do Tech Lead](plan.md#pendências-para-o-tech-lead).

## R10. Alterações no contrato de Arquivos

- `linkFile` ganha o parâmetro de consulta `authorUserId`, obrigatório só com `resourceType: chatMessage` (nome pedido pelo ADR-054, item 11). Os consumidores atuais não mudam.
- `chat` entra em `x-sura-consumidor` de `linkFile` e `unlinkFile`.
- Operação interna nova, `getFileSummary` (`GET /files/{fileId}/summary`, consumidor `chat`, token de serviço do ADR-031): devolve `id`, `name`, `purpose`, `contentType`, `sizeBytes`, `status` e `uploadedById`, sem conteúdo nem URL. **Motivo:** o Chat não deve confiar no tipo que o aplicativo diz ter enviado, e `getFile` exige permissão de usuário e só mostra o anexo a quem o enviou. **Alternativa:** aceitar o tipo e o nome declarados pelo aplicativo, recusada porque um cliente adulterado poderia anexar como imagem um arquivo de outro tipo, quebrando a tela de quem recebe; fica como saída se o Tech Lead vetar a operação, com o risco descrito. Acréscimo de operação, sem mudança nas existentes.
