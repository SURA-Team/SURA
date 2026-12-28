# Plano de implementação: Envio de arquivos — imagens, documentos e áudio

**Branch da spec**: `feat/SPEC-029-envio-de-arquivos` | **Data**: 2026-12-17 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/029-envio-de-arquivos/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste. Plano feito no modo direto: as decisões técnicas novas estão em [Decisões técnicas](#decisões-técnicas), para veto, e o que depende da PO, da UX/UI ou do Tech Lead está em [Pendências](#pendências-de-escopo-para-a-po).

## Resumo

O colaborador anexa imagens (uma ou um álbum de até 10), documentos e áudio a uma mensagem do Chat. O arquivo vai direto ao Serviço de Arquivos, que o verifica e libera (ADR-023); o Chat guarda o vínculo, mostra o estado ("em verificação", disponível, recusado) e entrega o conteúdo só a quem pode ler a mensagem. A spec cresce sobre o que já está em `dev`: as mensagens, os períodos de leitura, a exclusão e a edição das SPEC-024, 026 e 031, e o Serviço de Arquivos da [SPEC-001](../001-envio-e-previa-de-arquivo/spec.md), que já traz a finalidade `chatAttachment`, a permissão `files.chatAttachments.create`, o tipo de recurso `chatMessage` e o ADR-053 (documento e áudio, antivírus por ambiente).

- **Mensagem com anexo.** Três valores novos de `kind` (`image`, `document`, `audio`) e `attachments` em `Message`, sem URL na mensagem ([pesquisa, R1](research.md#r1-forma-do-anexo-na-mensagem)).
- **Envio em duas pontas.** O aplicativo envia o arquivo ao Serviço de Arquivos (fluxo da SPEC-001) e depois chama `sendMessage` com os `fileId`; o Chat confere o arquivo, o vincula (`linkFile`) antes de gravar e desfaz o vínculo se a gravação falhar ([R2](research.md#r2-fluxo-de-envio) e [R3](research.md#r3-o-que-o-chat-confere-antes-de-aceitar)).
- **Verificação.** Uma rotina do Chat acompanha os anexos em verificação pelo estado do Serviço de Arquivos e redistribui a mensagem quando muda ([R4](research.md#r4-verificação-e-disponibilidade-adr-023)).
- **Leitura.** Operação nova `getMessageAttachmentUrl`: confere os períodos de quem pede e devolve a URL assinada de 15 minutos ([R5](research.md#r5-ler-o-anexo-getmessageattachmenturl)).
- **Expurgo.** Os anexos saem com a mensagem aos 5 anos; o desvínculo vai ao Serviço de Arquivos por uma lista de pendências ([R6](research.md#r6-exclusão-expurgo-e-desvínculo)).
- **Aplicativo.** Anexar, prévia e álbum, progresso, gravação de áudio (dependência nova `expo-audio`), imagem em tela cheia, e os estados dos CHAT 29.01 a 29.14 ([R8](research.md#r8-aplicativo)).

Documento e áudio não ficam bloqueados pelo ADR: o ADR-053 já liberou os dois, com a varredura simulada em `local` e `test` e o antivírus real por configuração nos demais ambientes. O que decide se a opção aparece é o `getFileUploadPolicy` ([R3](research.md#r3-o-que-o-chat-confere-antes-de-aceitar)).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no `chat-api` e no `files-api`; JavaScript (React Native 0.88 com Expo 58) no aplicativo.

**Dependências principais**: as do `chat-api` (o cliente HTTP interno de Arquivos já existe e ganha `PUT` e `DELETE`) e as do aplicativo, **com uma nova**: `expo-audio`, para gravar e tocar áudio ([R8](research.md#r8-aplicativo)). `expo-image-picker`, `expo-document-picker` e `expo-file-system` já estão instalados.

**Armazenamento**: PostgreSQL, banco `sura_chat` (ADR-001): duas tabelas novas, `message_attachments` e `pending_file_unlinks`, conforme o [modelo de dados](data-model.md). O arquivo fica no bucket privado do Serviço de Arquivos (ADR-003), que a spec não toca.

**Testes**:

- `tests/unit`: `validate_attachments` (quantidade, tipo do conteúdo × `kind`, legenda, duração), máquina de estados do anexo, montagem do `MessageAttachment` por quem lê (autor, participante e quem saiu), a decisão de compensação do envio.
- `tests/contract`: `sendMessage` com anexo, `getMessageAttachmentUrl` e as três operações de Arquivos contra os contratos oficiais, com arquivos renomeados (SC-003).
- `tests/integration`: envio de ponta a ponta com o Serviço de Arquivos de teste (liberado, em verificação e recusado); álbum com uma reprovada; **nenhuma URL antes de `released`** (SC-002); **teste de segurança de leitura** (SC-004: nunca participou, saiu, removido, mensagem excluída, anexo de outra mensagem, `rejected` só para o autor); compensação do vínculo; idempotência do `clientMessageId`; expurgo com `pending_file_unlinks`; rotina de verificação.
- Aplicativo: Jest e React Native Testing Library, com o mock do serviço de Arquivos e do Chat no formato dos contratos.

**Plataforma alvo**: `chat-api` e `files-api` em contêineres gerenciados (ADR-002); aplicativo Android, iOS e web (a gravação de áudio só onde o aparelho a oferece; na web, a opção não aparece, [pendência da PO](#pendências-de-escopo-para-a-po)).

**Partes afetadas**:

- `services/chat-api`: migração, modelos e domínio dos anexos, caso de uso de envio (`message_service`), leitura (`message_presenter`, `conversation_queries`), nova operação `getMessageAttachmentUrl`, clientes `FilesApiLinkClient` e `FilesApiSummaryClient`, rotinas `verify_attachments` e a extensão do expurgo, log técnico;
- `services/files-api`: o parâmetro `authorUserId` de `linkFile`, `chat` como consumidor e a operação interna `getFileSummary`;
- `apps/mobile`: anexar, prévia, álbum, progresso, gravação, imagem em tela cheia, documento e áudio na bolha, estados, e o serviço e o mock do Chat;
- `infra/compose`: a rotina `verify_attachments` em laço, como a reconciliação;
- acervo: os contratos de Chat e de Arquivos ([contracts/README.md](contracts/README.md)).

**Metas de desempenho**: SC-001: foto de até 5 MB visível aos participantes em até 10 s no 4G. O Chat acrescenta ao tempo de `sendMessage` uma chamada de resumo e uma de vínculo por arquivo (em paralelo), e à liberação, no pior caso, o intervalo da rotina de verificação (5 s); o resto é a verificação do Serviço de Arquivos, medida no [guia de validação](quickstart.md). O envio do álbum paraleliza até 3 arquivos.

**Restrições**:

- nenhuma URL de leitura antes de o arquivo ser `released` (SC-002; ADR-023); nenhum anexo lido por quem não lê a mensagem (SC-004);
- o servidor não confia no tipo declarado pelo aplicativo: o Chat usa o resumo do Serviço de Arquivos (SC-003);
- o nome do arquivo, a legenda e a URL nunca vão a log nem ao push (ADR-060, item 6; SPEC-028, FR-003);
- nada do Chat fica guardado no aparelho (DEC-017 q4): a URL vive só em memória até vencer;
- o expurgo apaga o anexo com a mensagem e pede o desvínculo, sem transação aberta sobre chamada remota (ADR-059, itens 3 e 4).

**Escala e escopo**: o acervo não registra volume de anexos. O custo por mensagem é de 1 a 10 anexos; a rotina de verificação lê só os `verifying`, por índice parcial, e a leitura pede uma URL por anexo visível. São 1 operação REST nova no Chat, 1 interna no Arquivos e 2 esquemas novos; as telas dos CHAT 29.01 a 29.14.

## Verificação da constituição

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. Sem violação.*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` da PO na branch; plano e contratos antes do código. As [pendências e ajustes](#ajustes-sugeridos-ao-specmd) vão à PO como proposta |
| II. Contrato primeiro | Atende | Contratos de Chat e de Arquivos alterados nesta branch, só com acréscimos, lint do Redocly sem erro; segue o ADR-010, o ADR-011, o ADR-012 e o ADR-019. Nenhuma rota ou campo existente muda |
| III. Dados por serviço | Atende | O Chat guarda `fileId` e metadados no `sura_chat`; o arquivo e a verificação são do Serviço de Arquivos, que o Chat consulta por API (`getFileSummary`, `issueFileReadUrl`, `linkFile`), nunca pelo banco |
| IV. Segurança e LGPD | Atende, com ADR já aceito | Antivírus obrigatório pelo ADR-053 (aceito); quarentena e URL assinada curta (ADR-003, ADR-023); vínculo só do arquivo do autor (ADR-054, item 11); leitura por período (ADR-042, item 6); retenção e exclusão (ADR-059). Nenhuma decisão de mão única nova |
| V. Auditoria e logs | Atende | Log técnico sem nome, legenda nem URL; a reprovação na verificação é evento de segurança do Arquivos; o aviso de anexo não é auditoria (ADR-008) |
| VI. Testes em camadas | Atende | Descrito acima; cada cenário de aceite ganha teste no `tasks.md`; o que é visual vai para verificação manual na descrição do PR |
| VII. Telas e estados | Atende, com conferência pendente | Estados dos CHAT 29.01 a 29.14 na tabela do `spec.md`; **os frames não foram abertos** nesta etapa ([Conferência com o Figma](#conferência-com-o-figma)); o que o spec marca como "a desenhar" vira pedido à UX/UI |
| VIII. Clientes sem regra | Atende | O aplicativo só valida o que dá resposta rápida (tipo, tamanho, quantidade); o servidor decide tipo, estado e acesso. O binário vai por URL assinada |
| IX. Simplicidade | Atende, com uma dependência | Sem serviço novo e sem extensão de banco; uma operação interna no Arquivos, duas tabelas e uma rotina. A única dependência nova, `expo-audio`, está justificada no [acompanhamento de complexidade](#acompanhamento-de-complexidade) |

## Contratos e decisões do acervo

- **Contratos**: o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) (versão `0.6.0`: `kind` novos, `attachments`, `MessageAttachment`, `getMessageAttachmentUrl`) e o [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml) (`authorUserId` em `linkFile`, `chat` como consumidor, `getFileSummary`). O Contrato WebSocket não muda. Resumo em [contracts/README.md](contracts/README.md).
- **ADRs seguidos**: ADR-001, ADR-002, ADR-003, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-015, [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), ADR-021, [ADR-023](../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md), ADR-031, [ADR-042](../../docs/02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md) (item 6), [ADR-053](../../docs/02-arquitetura/adrs/ADR-053-validacao-de-documento-e-de-audio.md), [ADR-054](../../docs/02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md) (itens 4, 6 e 11) e [ADR-059](../../docs/02-arquitetura/adrs/ADR-059-retencao-e-exclusao-de-mensagens-do-chat.md) (itens 3 a 6).
- **ADR novo desta branch**: nenhum. A condição da DEC-005 q1 (documento e áudio só com antivírus obrigatório) já foi cumprida pelo ADR-053, aceito e na `dev`.
- **Decisões do Suricato**: DEC-005 q1 a q3, DEC-007 q1, DEC-004 q2 e DEC-017 q2 a q4, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), e a resposta da PO de 2026-11-26 sobre o álbum, registrada no `spec.md`.

## Decisões técnicas

### Já decididas no acervo

| Id | Decisão | Nesta spec |
| --- | --- | --- |
| ADR-054, item 4 | `files.chatAttachments.create` cria o anexo do Chat | Usa: o aplicativo cria o arquivo com a permissão do usuário |
| ADR-054, item 11 | `linkFile` com `chatMessage` só vincula o arquivo `chatAttachment` enviado pelo autor da mensagem; o nome do parâmetro fica neste plano | Leva: `authorUserId` ([R10](research.md#r10-alterações-no-contrato-de-arquivos)) |
| ADR-053 | Documento e áudio com antivírus obrigatório; varredura simulada só em `local` e `test` | Usa: `getFileUploadPolicy` diz o que o ambiente aceita |
| ADR-059, itens 3 a 6 | O expurgo apaga o anexo e pede `unlinkFile`; a exclusão lógica guarda o vínculo; nenhuma rota lê o excluído | Leva: [R6](research.md#r6-exclusão-expurgo-e-desvínculo) |
| T1 e T2 do mapa | Valores novos de `kind` e campos opcionais em `Message`; `message.updated` genérico | Usa |

### Novas desta spec (para veto)

Mão dupla pelo teste do `AGENTS.md`: nenhuma remove rota ou campo, todas se desfazem por migração de descida ou por mudança de código, e as que tocam em segurança só aplicam o que os ADRs acima já decidem.

| Id | Decisão | Motivo | Como desfazer |
| --- | --- | --- | --- |
| A1 | `kind` `image` (1 a 10), `document` e `audio`, `attachments` em `Message`, sem URL; `rejected` só para o autor ([R1](research.md#r1-forma-do-anexo-na-mensagem), [R4](research.md#r4-verificação-e-disponibilidade-adr-023)) | O `kind` já é o discriminador (T1); sem URL na lista, a mensagem não depende do Arquivos nem guarda URL que vence | Campos opcionais saem do contrato antes da primeira publicação do app |
| A2 | Vínculo (`linkFile`) **antes** de gravar a mensagem, com o `messageId` gerado antes, e compensação por `unlinkFile` e `pending_file_unlinks` ([R2](research.md#r2-fluxo-de-envio)) | O arquivo sem vínculo some em 24 horas (ADR-015); a compensação cobre o caminho contrário | Vincular depois da gravação, aceitando o risco de anexo que some |
| A3 | Operação interna nova `getFileSummary` no Serviço de Arquivos ([R10](research.md#r10-alterações-no-contrato-de-arquivos)) | O Chat não confia no tipo declarado pelo aplicativo; `getFile` é de usuário e só serve a quem enviou | Aceitar o tipo declarado, com o risco do cliente adulterado quebrar a tela de quem recebe |
| A4 | Rotina `verify_attachments` consulta `issueFileReadUrl` (200, 404, 409), redistribui por `message.updated` e dá por reprovado o anexo sem resposta em 30 minutos; a leitura confere o estado por conta própria ([R4](research.md#r4-verificação-e-disponibilidade-adr-023)) | Sem webhook do Arquivos, e com precedente no `photoStatus` da SPEC-017; a leitura não depende da rotina | Webhook do Arquivos para o Chat, com contrato novo |
| A5 | `getMessageAttachmentUrl` (leitura pelos períodos, 404 igual para "não é seu" e "não existe", 409 `FILE_IN_QUARANTINE`) ([R5](research.md#r5-ler-o-anexo-getmessageattachmenturl)) | `getFilePreviewUrl` só serve a quem enviou; o Chat sabe quem lê a conversa | Trocar por URL na mensagem, com expiração |
| A6 | Legenda só em `image`; documento e áudio sem legenda; legenda **não editável** no MVP; áudio com `durationSeconds` obrigatório ([R3](research.md#r3-o-que-o-chat-confere-antes-de-aceitar), [R6](research.md#r6-exclusão-expurgo-e-desvínculo)) | A spec só descreve a legenda da imagem e a 031 deixou a edição para este plano | Aceitar legenda nos outros dois e a edição, com `EditRefusal` ajustado |
| A7 | Duas tabelas novas com `ON DELETE CASCADE` e `pending_file_unlinks` sem chave estrangeira ([data-model.md](data-model.md)) | Expurgo, ADR-059, item 3, sem passo extra; a pendência sobrevive à mensagem | Migração de descida |
| A8 | Dependência nova `expo-audio` para gravar e tocar áudio; álbum enviado com até 3 arquivos em paralelo ([R8](research.md#r8-aplicativo)) | Nenhum pacote instalado grava; o formato aceito é só o do gravador (ADR-053) | Tirar o áudio do MVP; ajustar o paralelismo |

## Pendências de escopo para a PO

Não bloqueiam o plano nem o servidor. Cada uma vai à PO como proposta, com a resposta recomendada (`AGENTS.md`, "Como agir", itens 3 e 4); nenhuma foi preenchida por suposição.

1. **Abrir ou baixar o documento.** A spec diz "abri-lo ou baixá-lo" (história 2, cenário 2). A SPEC-001 decidiu, para a biblioteca, que o documento só tem pré-visualização de PDF, sem baixar (FR-019 e DEC-065 q4). *Recomendo* seguir a 029 no Chat (abrir e baixar), porque a decisão da 001 é da biblioteca e o Chat entrega o arquivo por URL de qualquer jeito; vale a PO confirmar para não haver duas regras.
2. **Legenda em documento e áudio.** Não há cenário. *Recomendo* sem legenda no MVP (A6).
3. **Editar a legenda da imagem.** Não há cenário. *Recomendo* não editar no MVP; o autor apaga e envia de novo (A6).
4. **Mensagem cujos anexos foram todos reprovados.** Os outros participantes não recebem o anexo, e a mensagem fica sem conteúdo (sem legenda). O que eles veem não está na spec nem no Figma (é tela). *Recomendo* um aviso "Anexo indisponível" no lugar, para a conversa não parecer ter perdido uma mensagem; pedido à UX/UI.
5. **Texto da última mensagem na lista de conversas** para imagem, documento e áudio ("Foto", "Documento", "Áudio"). É texto de tela; pedido à UX/UI.
6. **Áudio na web.** A gravação depende do aparelho. *Recomendo* a opção de gravar só no Android e no iOS, e a web só reproduz.
7. **Frames que a spec marca como "a desenhar"** (recusa de imagem acima do teto, álbum já enviado na conversa, mais de 10 imagens, álbum com imagem reprovada) e **o CHAT 29.10** (ouvir antes de enviar, sem requisito): pedido à UX/UI e decisão da PO, como já aponta o `spec.md`.

## Pendências para o Tech Lead

1. **Rotina de verificação em produção.** `verify_attachments` precisa rodar em laço contínuo ou a cada poucos segundos. Sem agendador na nuvem ainda (como o expurgo da SPEC-026), fica no Compose local e descrita no README do `chat-api`. *Recomendo* um contêiner próprio de trabalho quando a nuvem existir; até lá a leitura confere o estado (A4) e nada fica errado, só mais lento para avisar.
2. **Limite de envios por pessoa.** O acervo não define. O Serviço de Arquivos limita tipo e tamanho, não a quantidade de arquivos por hora. *Recomendo* nenhum limite no MVP e a decisão ficar com a SPEC-003 (limite de requisições) se houver abuso.
3. **Duas branches mexem no mesmo contrato de Chat.** A SPEC-033 e esta alteram `chat.openapi.yaml` (versão, `Tasks` e cabeçalho); o conflito é de linhas do cabeçalho, e quem fizer o segundo merge o resolve (C3 do mapa).

## Dependências e o que espera merge

| Dependência | Situação | Efeito |
| --- | --- | --- |
| SPEC-024, SPEC-026, SPEC-031 | Merge na `dev` | Mensagem, períodos de leitura, exclusão lógica e `message.updated` |
| SPEC-001 e ADR-053, ADR-054 | Merge na `dev` | Arquivos, `chatAttachment`, `files.chatAttachments.create`, `chatMessage` e o antivírus por ambiente |
| SPEC-028 — Notificações | Plano pronto, sem merge | O push sem conteúdo é regra dela; esta spec não muda o envio do push. Quem fizer o segundo merge confere que a mensagem com anexo passa pela mesma decisão |
| SPEC-033 — Busca | Plano pronto, sem merge | A legenda do anexo entra em `search_text` pelo `search_document` dela; se a 033 não tiver merge antes, a gravação da legenda entra com a 033 |
| SPEC-034, SPEC-032 | Merge na `dev` | `Message` inteira em fixadas e favoritas; markdown na legenda |

Esta spec não empilha em branch de outra: as bases já têm merge, e a branch trouxe a `dev` por `git merge`.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/029-envio-de-arquivos/
├── spec.md
├── plan.md              # Este arquivo
├── research.md          # R1 a R10
├── data-model.md        # message_attachments e pending_file_unlinks
├── quickstart.md        # guia de validação
├── contracts/
│   └── README.md        # resumo do que muda nos contratos oficiais
└── tasks.md             # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/chat-api/
├── alembic/versions/20261217_chat029_anexos.py
├── src/chat_api/
│   ├── api/
│   │   ├── routes/messages.py                       # sendMessage com anexos e getMessageAttachmentUrl
│   │   └── schemas/{messages,message_presenter}.py  # MessageAttachment e attachments
│   ├── application/
│   │   ├── message_service.py                       # envio: resumo, vínculo, gravação, compensação
│   │   ├── attachment_service.py                    # URL do anexo e estado
│   │   ├── attachment_purge.py                      # extensão do expurgo e desvínculos pendentes
│   │   └── ports/{repositories,file_links}.py
│   ├── domain/attachment.py                         # validate_attachments, estados, visibilidade
│   ├── infrastructure/
│   │   ├── clients/files_api_{summary,link}.py      # getFileSummary, linkFile, unlinkFile e status
│   │   ├── postgres_attachment_repository.py
│   │   └── database/models.py
│   └── jobs/verify_attachments.py
└── tests/{unit,contract,integration}/

services/files-api/src/files_api/                    # parâmetro authorUserId, consumidor e getFileSummary
└── api/routes/files.py (e a camada de aplicação correspondente)

apps/mobile/src/
├── features/chat/
│   ├── attachment-model.js                          # regras locais, estados, álbum
│   ├── useAttachmentUpload.js, useAttachmentUrl.js, useVoiceRecorder.js
│   └── components/{AttachMenu,AttachmentPreview,AlbumPreview,AttachmentBubble,VoiceRecorder,ImageViewer}/
└── services/chat/                                   # attachments no cliente e no mock
```

Os pontos existentes que mudam: `Composer`, `MessageBubble`, `ConversationRow` (texto da última mensagem), `MessageArea` e o cliente `chat-service*`. `infra/compose` ganha a rotina `verify_attachments`. `apps/mobile/package.json` ganha `expo-audio`. O `.env.example` ganha o intervalo da rotina (`CHAT_ATTACHMENT_VERIFY_INTERVAL_SECONDS`, padrão 5) e o prazo de 30 minutos.

**Decisão de estrutura**: o domínio dos anexos (validação, estados, quem vê) é puro, sem banco nem HTTP, e fica separado do cliente do Serviço de Arquivos, que só traduz chamadas. O envio chama o Serviço de Arquivos **fora** da transação da conversa, para a trava de `seq` da SPEC-024 não esperar a rede.

### Ordem de implementação sugerida

1. Contratos sincronizados com os mocks do aplicativo (já alterados), e o `getFileSummary` e o `authorUserId` no `files-api`, que o Chat consome.
2. Migração, domínio e leitura de `Message` com `attachments` (sem envio), com o teste de segurança de leitura (SC-004) **antes** do envio.
3. Envio com anexo de imagem, vínculo, compensação e idempotência; depois `getMessageAttachmentUrl`.
4. Rotina de verificação, `message.updated` e a extensão do expurgo.
5. Aplicativo: imagem e álbum primeiro (única história liberada em qualquer ambiente), depois documento e áudio, com a conferência com o Figma tela por tela.
6. Medida de SC-001, sincronia final do contrato (`x-sura-status`) e descrição do PR.

## Conferência com o Figma

Os frames estão apontados no `spec.md` (CHAT 29.01 a 29.14, página SPEC 029 do arquivo WIREFRAME). **Nesta etapa os frames não foram abertos** por quem planejou; o plano usa só o que o `spec.md` descreve. O `tasks.md` terá, em cada história que cria ou altera tela, uma tarefa de conferência: quem implementa abre o frame pelo MCP do Figma antes do código e confere a tela pronta antes de pedir a revisão do PR, e o resultado, tela por tela, vai na descrição do PR (`AGENTS.md`, regra 8). O que o frame não desenha não é preenchido por quem implementa ([pendências 4, 5 e 7 da PO](#pendências-de-escopo-para-a-po)).

## Ajustes sugeridos ao `spec.md`

São da PO; o plano não os aplica.

1. **Dependências entre specs:** a SPEC-024, 026 e 031 já têm merge; a SPEC-028 ainda não. A seção diz que nenhuma tem merge.
2. **Premissas:** o ADR do antivírus obrigatório já existe e foi aceito (ADR-053); as histórias 2 e 3 deixam de ficar "bloqueadas" e passam a depender só do ambiente. Os cenários 1 das histórias 2 e 3 ("enquanto o ADR não tiver merge") ficam obsoletos: a opção aparece onde há varredura e "Em breve" onde não há.
3. **Premissas:** a SPEC-001 já tem merge; a conferência contra ela, que a spec pedia, pode sair (a pendência 1 da PO é o único ponto que ficou).
4. **História 1, cenário 5 e 10:** dizer o que os outros participantes veem de uma imagem reprovada (pendência 4 da PO).
5. **Casos de borda:** acrescentar a legenda não editável e o áudio na web (pendências 3 e 6).

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
| --- | --- | --- |
| Dependência nova no aplicativo (`expo-audio`) | O DEC-005 e o ADR-053 exigem áudio gravado no aparelho, no formato AAC em MPEG-4; nenhum pacote instalado grava nem toca | Aceitar áudio da galeria, que o ADR-053 recusa; deixar o áudio fora do MVP, que contraria a spec (história 3) |
| Operação interna nova no Serviço de Arquivos (`getFileSummary`) | O Chat precisa do tipo, do tamanho e da situação verdadeiros; nenhuma operação existente os entrega a um serviço | Confiar no tipo declarado pelo aplicativo, que deixa um cliente adulterado quebrar a tela de quem recebe |
| Rotina nova (`verify_attachments`) | Sem aviso do Arquivos, é o jeito de o evento chegar aos participantes sem que alguém abra a conversa | Verificar só na leitura, que deixa o "em verificação" na tela até alguém reabrir a conversa |
