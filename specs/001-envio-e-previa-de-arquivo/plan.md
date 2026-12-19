# Plano de implementação: Envio e pré-visualização de arquivo

**Branch da spec**: `feat/SPEC-001-envio-e-previa-de-arquivo` | **Data**: 2026-12-09 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/001-envio-e-previa-de-arquivo/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

O Serviço de Arquivos (`services/files-api`) já existe, com envio em duas etapas, quarentena, varredura simulada e pré-visualização. Esta spec completa o envio e a pré-visualização da biblioteca de arquivos no aplicativo e o que o Chat (SPEC-029) e as listas de pessoas (DEC-025) precisam do contrato:

- **envio em três chamadas:** `createFile`, o `PUT` na URL assinada com progresso e a confirmação `completeFileUpload`, que inicia a verificação na hora; a rotina de 15 minutos vira contingência (T1). A nova tentativa reaproveita o registro, com `renewFileUploadUrl` quando a URL de 10 minutos vence (T2);
- **tipos por finalidade e por ambiente:** documentos (PDF, DOCX, XLSX, PPTX, TXT, CSV) na biblioteca e no anexo do Chat, áudio no anexo do Chat, com a validação própria do ADR-053 e aceitos só onde há varredura configurada (`getFileUploadPolicy`);
- **finalidade `chatAttachment`** com a permissão `files.chatAttachments.create` e o recurso `chatMessage` (ADR-054, C1 e C2);
- **nome de quem enviou** resolvido em Usuários por `lookupUsersByIds`, e as opções do filtro "Responsável pelo envio" (`getFileUploaderOptions`, T3);
- **URLs de leitura em lote** (`getFileReadUrls`, DEC-065 q5);
- **aplicativo:** as três etapas, vários arquivos (até 10), andamento, falha e nova tentativa, resultado da verificação e os estados da pré-visualização, com PDF pelo PDF.js.

As decisões técnicas, com as alternativas, estão na [pesquisa](research.md). Os quatro pontos que dependiam de decisão foram decididos e estão em [Decisões pendentes](#decisões-pendentes); as decisões tomadas no `/speckit-tasks` e no `/speckit-analyze` estão em [Decisões do modo direto](#decisões-do-modo-direto).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no backend; JavaScript (React Native 0.88 com Expo SDK 58) no aplicativo.

**Dependências principais**: as do `files-api` (FastAPI, SQLAlchemy 2, Alembic, psycopg 3, httpx, Pillow, cliente S3 e `sura-common`). Novas: `pypdf` no `files-api`; `expo-document-picker`, `react-native-webview` e `pdfjs-dist` no aplicativo ([pesquisa, R5, R10 e R11](research.md)).

**Armazenamento**: PostgreSQL do `files-api` (ADR-001), com uma migração que alarga `content_type` e cria um índice ([modelo de dados](data-model.md)); buckets privados de quarentena e de arquivos liberados (ADR-003), descritos pela capacidade (ADR-044).

**Testes**: pytest em `services/files-api/tests/unit`, `tests/contract` (cada operação contra o contrato oficial) e `tests/integration` (banco, armazenamento local e validação de 25 MB). No `users-api`, teste de contrato do consumidor `arquivos` em `lookupUsersByIds`, quando a operação existir. No aplicativo, Jest e React Native Testing Library em `features/files/__tests__` e `services/__tests__`.

**Plataforma alvo**: `files-api` e `files-quarantine` em contêineres gerenciados (ADR-002); aplicativo Android e iOS (*development build*) e web.

**Partes afetadas**:

- `services/files-api`: domínio, validação, operações novas, cliente de Usuários e token de serviço;
- `services/users-api`: `arquivos` entre os consumidores de `lookupUsersByIds`, quando a SPEC-009 a implementar;
- `infra/compose` e `.env.example`: `SERVICE_CLIENT_SECRET` e `USERS_API_BASE_URL` do `files-api`;
- `apps/mobile`: serviço de arquivos, mock, envio, resultado e pré-visualização; cadastro da propriedade com `propertyPhoto` (D1);
- no acervo: o [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml), o [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), a [Matriz de Permissões — Arquivos](../../docs/03-modulos/arquivos/matriz-de-permissoes.md), o [README dos contratos](../../docs/04-contratos/openapi/README.md) e o [ADR-019 — Respostas e erros de autorização](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

**Metas de desempenho**: a spec pede o envio de um arquivo em até 2 minutos (SC-001) e a decisão da verificação em até 15 minutos (SC-004). Metas técnicas, com as dependências respondendo:

- `createFile`, `renewFileUploadUrl` e `completeFileUpload`: p95 abaixo de 300 ms (a verificação roda depois da resposta);
- `getFile` e `searchFiles`, com o nome: p95 abaixo de 500 ms, uma chamada a Usuários por resposta;
- `getFileReadUrls` com 100 identificadores: p95 abaixo de 500 ms, uma consulta ao banco e assinatura local;
- validação na quarentena de um documento de 25 MB: medida no teste de integração e registrada no PR (ADR-053).

**Restrições**:

- nenhum arquivo é liberado sem varredura, e documento e áudio só são aceitos onde há varredura configurada (ADR-023 e ADR-053);
- o cliente nunca vê o motivo da recusa (FR-012) e não ganha ação de baixar (FR-019);
- a URL de leitura não é guardada além de 15 minutos, e o PDF não é gravado no aparelho (FR-016, [pesquisa, R10](research.md#r10-pré-visualização-de-pdf-no-aplicativo-fr-015-e-fr-018));
- logs JSON com correlação, sem dado sensível; o nome de quem enviou não vai para o log;
- a falha de Usuários não impede envio, consulta nem busca ([pesquisa, R6](research.md#r6-nome-de-quem-enviou-t3)).

**Escala e escopo**: até 10 arquivos por envio, de até 25 MB; até 100 identificadores por chamada a Usuários e por lote de URLs. São 33 frames (ARQ 01.01 a 01.34, sem o ARQ 01.18, apagado do Figma: o "Continuar de onde parou?" do envio virou o ARQ 14.01, da SPEC-014, fora desta spec pela `DEC-079` q2), com o ARQ 01.34 do aviso de limite (`DEC-079` q1); 5 operações novas e 4 alteradas no contrato de Arquivos.

## Verificação da constituição

*Conferida antes da Fase 0, de novo depois do desenho da Fase 1 e no `/speckit-analyze`. Sem violação. As quatro decisões de [Decisões pendentes](#decisões-pendentes) foram tomadas, e as revisões do ADR-015 e do ADR-049 já têm merge na `dev`. Reconferida em 2026-12-10, depois dos commits `66acb98c`, `e6cdbd7f` e `23f04787` da PO: nenhuma tarefa espera frame.*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` esclarecido; plano, contrato e revisão do ADR-019 nesta branch, antes do código. A História 6 e o FR-021 ficam fora (DEC-065 q3). A D1 e a D2 foram decididas pelo Tech Lead em 2026-12-09, e a revisão do ADR-015 e a do ADR-049 têm merge na `dev` (PR #202); D3 e D4 foram decididas pela UX/UI e pela PO na `DEC-079` (q1 e q2), em 2026-12-09. A PO aplicou no `spec.md` os ajustes da `DEC-065` e da `DEC-079` (`675b5e15`, `66acb98c`, `e6cdbd7f` e `23f04787`), e o `tasks.md` usa os números definitivos dela |
| II. Contrato primeiro | Atende | Contrato de Arquivos alterado só com acréscimos e validado com o Redocly; `issueFileReadUrl`, `linkFile` e `unlinkFile` sem mudança de assinatura. Segue ADR-010 (`camelCase`), ADR-011 (400 estrito, sem eco do valor), ADR-012 (`/api/v1`) e ADR-019 (códigos novos no catálogo). Mocks: o de cliente no aplicativo e o Prism de Arquivos e de Usuários no Compose (ADR-021) |
| III. Dados por serviço | Atende | Tudo no banco do `files-api`. O nome de quem enviou vem de Usuários por API a cada resposta, sem réplica (R6). Nada vai para `packages/` |
| IV. Segurança e LGPD | Atende, com pendências | Permissões pela Auth API em *fail closed* (ADR-007); `files.chatAttachments.create` do ADR-054; token de serviço do ADR-031 para chamar Usuários; documento e áudio pelo ADR-053; arquivos das outras finalidades só para quem os enviou (ADR-054, item 6); URL de leitura de 15 minutos (ADR-015). A foto de perfil de outra pessoa no lote (D2) e a mudança da finalidade da foto da propriedade (D1) são de mão única e estão nas revisões de 2026-12-09 do ADR-049 (item 3) e do ADR-015, com merge na `dev` (PR #202) |
| V. Auditoria e logs | Atende | O arquivo reprovado na varredura continua como evento de segurança (ADR-023 e ADR-008). Nenhum evento de auditoria ou de histórico novo: a spec não cria ação que o ADR-008 ou o ADR-029 mandem registrar. Logs `users_lookup_failed` e `file_upload_completed`, com a correlação |
| VI. Testes em camadas | Atende | Unitários (política por finalidade, validadores de documento e de áudio, visibilidade, modelos do envio), de contrato (cada operação nova e alterada) e de integração (migração, existência do objeto, validação de 25 MB, cliente de Usuários contra o mock). Cada cenário de aceite ganha teste ou verificação manual no `tasks.md` |
| VII. Telas e estados | Atende | A spec liga cada estado a um frame (ARQ 01.01 a 01.34, sem o ARQ 01.18). O aviso de limite de arquivos (`DEC-079` q1) é o ARQ 01.34. O "Continuar de onde parou?" do envio (ARQ 14.01) é da SPEC-014 e não é mostrado por esta spec; a conferência com o Figma da História 1 só confere o trecho dele que cabe aqui (T045) |
| VIII. Clientes sem regra | Atende | Tipos e tamanhos vêm de `getFileUploadPolicy`; o aplicativo só antecipa a validação, e o servidor confere de novo (FR-005 e FR-013) |
| IX. Simplicidade | Atende, com justificativa | Nenhum serviço, fila ou infraestrutura nova; a verificação imediata roda no próprio processo. Quatro dependências novas, justificadas em [Acompanhamento de complexidade](#acompanhamento-de-complexidade) |

## Contratos e decisões do acervo

- **Contratos**: [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml), com 5 operações novas e 4 alteradas, e [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), só com `arquivos` no `x-sura-consumidor` de `lookupUsersByIds`. O resumo está em [contracts/README.md](contracts/README.md).
- **ADR revisado nesta branch**: [ADR-019 — Respostas e erros de autorização](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), com `FILE_UPLOAD_CLOSED` e `FILE_CONTENT_NOT_RECEIVED` (409).
- **ADRs revisados na `dev`**: [ADR-015 — Fotos pelo Serviço de Arquivos](../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) (D1) e [ADR-049 — Foto nas listas de pessoas](../../docs/02-arquitetura/adrs/ADR-049-foto-nas-listas-de-pessoas.md), item 3 (D2), revisões de 2026-12-09 com merge no PR #202 (`30f86dd1`). A revisão de 2026-12-09 do [ADR-054 — Modelo de acesso às pastas de Arquivos](../../docs/02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md) (PR #203, `3ea02e65`, `DEC-080`) muda só as pastas, da SPEC-002, e não altera esta spec.
- **ADRs seguidos**: ADR-001, ADR-002, ADR-003, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-015, ADR-019, ADR-021, ADR-022, ADR-023, ADR-031, ADR-044, ADR-049, ADR-053 e ADR-054.
- **Decisões do Suricato aplicadas**: DOC-076 q1 a q6, DOC-056 q5 (só "Cancelar volta sem pop-up", pela `DEC-079` q2), DEC-005, DEC-011, DEC-025 q2 e q3 (a q3, para a foto de perfil, com a revisão do ADR-049), DEC-065 q1 a q5 (a q1 corrigida pela `DEC-079` q3), DEC-066 q3 (o `folderId` é da SPEC-002) e DEC-079 q1 a q3. Respostas do Tech Lead de 2026-12-09: C1, C2, T1 a T4, T6 e T12.
- **Dependências de outras specs**:
  - **SPEC-009** (planejamento do G1): implementa `lookupUsersByIds` no `users-api`. Até o merge dela, o `files-api` usa o mock de Usuários; depois, esta spec acrescenta `arquivos` aos consumidores da operação no `users-api` (uma linha em `internal_auth.py`).
  - **TASK-ORG-064 e SPEC-014**: deixaram de ser dependência. O rascunho do envio e o "Continuar de onde parou?" (ARQ 14.01, da SPEC-014; antes ARQ 01.18) saíram desta spec (`DEC-079` q2, D4). Quem liga o mecanismo da SPEC-014 ao envio de arquivo, depois do merge dela, ainda não está decidido: ver [Conflito com a SPEC-014](#conflito-com-a-spec-014).
  - **SPEC-029**: consome `chatAttachment`, `files.chatAttachments.create`, `chatMessage`, o áudio e `completeFileUpload`. Ela registra no `plan.md` dela o `chat` como consumidor de `linkFile` e `unlinkFile` (C2).
  - **SPEC-002**: empilha nesta branch depois do planejamento concluído (ver [Para a SPEC-002](#para-a-spec-002)).
  - **SPEC-040**: aviso de liberação; até ela, a tela não promete aviso, mostra a situação enquanto está aberta e diz que o arquivo aparece em "Ver arquivos" quando for liberado (DEC-065 q1 e `DEC-079` q3).

## Decisões pendentes

Rascunhos para a aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes). Todas foram decididas: a D1 e a D2 pelo Tech Lead, com as revisões do ADR-015 e do ADR-049 já na `dev`, e a D3 e a D4 na `DEC-079`. Não há decisão em aberto, e o frame do aviso de limite (D3) já existe (ARQ 01.34).

### D1 — Finalidade da foto da propriedade e arquivos da biblioteca fora da rotina de órfãos — decidida

- **Decisão (Tech Lead, Eduardo Kipper, 2026-12-09):** aceita a recomendação abaixo. **Motivo:** o do item "Motivo". **Como desfazer:** o do item "Como desfazer".
- **Tipo:** técnico, de mão única (altera dados gravados e a regra de remoção do ADR-015). Por ser de mão única, a decisão entrou como revisão de 2026-12-09 do ADR-015, com merge na `dev` pelo PR #202 (`30f86dd1`).
- **Contexto:** a rotina de órfãos remove todo arquivo sem vínculo há mais de 24 horas (ADR-015; FEAT-ARQ-001). O arquivo da biblioteca nunca é vinculado, então hoje ele some 24 horas depois do envio. A foto da propriedade usa a mesma finalidade `general` da biblioteca. Com isso, a biblioteca não consegue ter regra própria: a foto da propriedade aceitaria PDF; o `name` obrigatório do T4 recusaria a foto da propriedade enviada sem nome (`PropertyPhotoStep` manda `asset.fileName ?? undefined`); e tirar a biblioteca da rotina de órfãos deixaria para sempre a foto de propriedade abandonada.
- **Pergunta:** a foto da propriedade ganha a finalidade própria `propertyPhoto`, e o arquivo liberado da biblioteca (`general`) sai da rotina de órfãos?
- **Recomendação:** sim. `propertyPhoto` só aceita imagem, fica fora da busca e das pastas e segue a autorização de Estrutura Organizacional (ADR-054, item 6). A rotina de órfãos continua para `propertyPhoto`, `profilePhoto` e `chatAttachment` e, na biblioteca, remove só o registro cujo conteúdo nunca chegou em 24 horas. Uma migração troca para `propertyPhoto` os arquivos `general` com vínculo `property`. O aplicativo passa a enviar `propertyPhoto` no cadastro da propriedade, nesta spec.
- **Motivo:** sem isso, a biblioteca perde os arquivos em 24 horas, e as regras por finalidade que a spec, o T4 e o ADR-053 pedem não se aplicam. O provedor de nuvem ainda está em avaliação (ADR-044), então a migração alcança só dados de ambientes de desenvolvimento.
- **Alternativas:** (a) vincular o arquivo da biblioteca a um recurso fictício, recusado por esconder a regra; (b) manter `general` e exigir nome também na foto da propriedade, que não resolve os órfãos nem os tipos; (c) esperar a pasta da SPEC-002 servir de vínculo, que deixa a biblioteca quebrada até lá e não cobre "Arquivos fora de pastas" (ADR-054, item 6).
- **Como desfazer:** a finalidade nova fica sem uso, a migração inversa volta `propertyPhoto` a `general`, e a rotina de órfãos volta a valer para todos.
- **Contrato:** escrito com a decisão; a entrada de `x-sura-pendencias` saiu na etapa do `/speckit-tasks`, depois do merge da revisão do ADR-015.
- **Ordem no código:** a obrigatoriedade de `name` no servidor (T4) entra junto ou depois de o aplicativo enviar `propertyPhoto` no cadastro da propriedade, porque recusaria a foto da propriedade sem nome enviada como `general`.

### D2 — Foto de perfil de outra pessoa nas URLs de leitura em lote — decidida

- **Decisão (Tech Lead, Eduardo Kipper, 2026-12-09):** aceita a recomendação abaixo. **Motivo:** o do item "Motivo". **Como desfazer:** o do item "Como desfazer". Nesse ponto, a regra substitui a conferência por lista da DEC-025 q3 e do item 3 do ADR-049: para a foto de perfil, "poder ver" passa a ser estar autenticado com sessão ativa.
- **Tipo:** técnico, de mão única (permissões e LGPD). A regra entrou como revisão de 2026-12-09 do ADR-049, item 3, que cita a DEC-025 q3 como substituída nesse ponto, com merge na `dev` pelo PR #202 (`30f86dd1`).
- **Contexto:** o ADR-049 (item 3) diz que quem vê o nome e o cargo da pessoa numa lista também vê a foto, e que o Serviço de Arquivos confere a permissão de quem pede. Mas o Serviço de Arquivos não sabe em que lista o pedido nasceu, e cada lista tem a própria regra de quem vê quem (Usuários, com escopo; Estrutura Organizacional; o Chat, em que todo colaborador vê os colegas, DEC-003 q3).
- **Pergunta:** como `getFileReadUrls` decide se entrega a foto de perfil de outra pessoa?
- **Recomendação:** entregar a foto de perfil `released` com vínculo `userProfile` vigente a qualquer pessoa autenticada com sessão ativa, sem permissão `files.*`. A foto sem vínculo vigente (trocada) não é entregue.
- **Motivo:** o Chat já mostra a foto de todos os colegas a todo colaborador (DEC-003 q3), então restringir nas listas não protege nada; o `photoFileId` só chega ao aplicativo por listas que já conferiram quem vê a pessoa; o identificador é opaco e não adivinhável; e a URL vale 15 minutos (ADR-015).
- **Alternativas:** (a) Arquivos perguntar a Usuários, por uma rota interna nova, se quem pede pode ver cada pessoa: segue o ADR-049 ao pé da letra, mas cria rota no contrato de Usuários, que as specs do G2 também alteram, e uma chamada a mais por página; (b) o aplicativo informar a lista de origem e Arquivos conferir a permissão daquela lista pela Auth API: acopla Arquivos às permissões dos outros serviços.
- **Como desfazer:** voltar a entregar a foto de perfil só a quem a enviou; o aplicativo mostra as iniciais (ADR-049).
- **Contrato:** escrito com a decisão; a entrada de `x-sura-pendencias` saiu na etapa do `/speckit-tasks`, depois do merge da revisão do ADR-049.

### D3 — Aviso ao escolher mais arquivos que o limite — decidida (`DEC-079` q1)

- **Decisão (UX/UI, `DEC-079` q1, 2026-12-09):** como recomendado abaixo: um frame no padrão do ARQ 01.12 (Alert), que mantém os 10 primeiros e informa "Você pode enviar até 10 arquivos por vez", e o limite escrito junto dos formatos aceitos no ARQ 01.01. O frame é o **ARQ 01.34**, e o texto do ARQ 01.01 é "Você pode escolher até 10 arquivos de uma vez" (FR-002 e FR-003, cenário 10 da História 1; `e6cdbd7f`).

- **Tipo:** tela (UX/UI).
- **Contexto:** o FR-003 deixa o limite ao plano, que fixa 10 arquivos por envio ([pesquisa, R11](research.md#r11-vários-arquivos-e-falha-parcial-fr-003)). O seletor de documentos não deixa limitar a quantidade, e os frames ARQ 01.01 a 01.16 não mostram o que acontece ao escolher 11 ou mais.
- **Pergunta:** o que a etapa Arquivo mostra quando a pessoa escolhe mais de 10 arquivos?
- **Recomendação:** um frame no padrão do ARQ 01.12 (Alert), que mantém os 10 primeiros e informa "Você pode enviar até 10 arquivos por vez", e o limite escrito junto dos formatos aceitos no ARQ 01.01.
- **Motivo:** reaproveita o padrão de erro por arquivo que a UX/UI já desenhou e evita recusar a seleção inteira.
- **Com o frame:** o seletor de imagens limita a seleção às vagas que restam (`selectionLimit`); a seleção do seletor de documentos, que não permite limitar a quantidade, é cortada nos 10 primeiros, com o aviso do ARQ 01.34 (T044 e M6).

### D4 — Rascunho do envio sem o mecanismo da TASK-ORG-064 — decidida (`DEC-079` q2)

- **Decisão (PO, `DEC-079` q2, 2026-12-09, com a concordância do Tech Lead):** como recomendado abaixo. A SPEC-001 entrega "Cancelar" sem pop-up e sem rascunho; o "Continuar de onde parou?" (ARQ 01.18, hoje ARQ 14.01, da SPEC-014) e o cenário 3 da História 3 saem dela até existir o mecanismo de rascunho, com o parecer do Jurídico. O FR-014 fica só com "Cancelar volta sem pop-up", e a PO deu a ele o cenário 11 da História 1 (`66acb98c`).

> **`DEC-079` q3 (UX/UI, 2026-12-09), que corrige a `DEC-065` q1:** até a SPEC-040, a tela de resultado (ARQ 01.19 a 01.22) mostra a situação enquanto está aberta, e o texto do ARQ 01.19 diz que o arquivo aparece em "Ver arquivos" quando for liberado. A busca continua devolvendo só os liberados (`DEC-011` q1), sem rota nova.

- **Tipo:** escopo (PO).
- **Contexto:** o FR-014 e o cenário 3 da História 3 pedem que "Cancelar" guarde o rascunho no aparelho e que o envio pergunte "Continuar de onde parou?" (ARQ 01.18, hoje ARQ 14.01, da SPEC-014). O aplicativo não tem mecanismo de rascunho: ele é da TASK-ORG-064, ainda sem responsável, e a cópia do arquivo no aparelho depende do Jurídico (premissa da spec; `PENDENTE` J1). A própria spec diz que "só usa o rascunho quando ele existir".
- **Pergunta:** a SPEC-001 entrega "Cancelar" sem pop-up e sem rascunho, e o "Continuar de onde parou?" sai dela até o mecanismo existir?
- **Recomendação:** sim. O FR-014 fica só com "Cancelar volta sem pop-up"; o "Continuar de onde parou?" e o cenário 3 da História 3 passam para a entrega do mecanismo de rascunho (TASK-ORG-064 ou a spec que a substituir), com o parecer do Jurídico.
- **Motivo:** critério que depende de outra tarefa é dependência, e não critério (AGENTS.md); manter o cenário travaria a homologação da 001 por uma tarefa que nem começou.

## Decisões do modo direto

Decisões técnicas de mão dupla tomadas no `/speckit-tasks` e no `/speckit-analyze`, no modo direto autorizado pelo Tech Lead. Nenhuma é de mão única.

### M1 — Acompanhamento do resultado por quem não tem `files.files.read`

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** o acompanhamento do resultado (R8) usa `getFile`, que exige `files.files.read` ([Matriz de Permissões — Arquivos](../../docs/03-modulos/arquivos/matriz-de-permissoes.md)). Se `getFile` responder HTTP 403 durante o acompanhamento, o aplicativo para de consultar e mantém o estado "Enviado e em verificação" (ARQ 01.19) daquele arquivo, sem tela nova e sem mostrar erro.
- **Motivo:** `files.files.create` e `files.files.read` são permissões separadas; quem só envia não pode ler o arquivo, e o servidor não deve abrir exceção de leitura para o resultado. O caso é raro (os perfis recebem as duas juntas) e não pede frame.
- **Como desfazer:** trocar o tratamento do 403 em `useFileVerification.js`, ou acrescentar ao contrato uma leitura da situação só para quem enviou.

### M2 — Rótulo do cenário novo das URLs em lote

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** no `tasks.md`, o FR e o cenário novos das URLs de leitura em lote (`getFileReadUrls`, `DEC-025` q2 e `DEC-065` q5), com a regra da foto de perfil de outra pessoa (D2), ficam sob a História 5 (US5), com o **FR-022** (o FR-021 sai com a História 6 e não é reaproveitado). A PO confirmou os dois no `spec.md` (`66acb98c`): **FR-022** e **cenário 3 da História 5** (US5-c3).
- **Motivo:** a História 5 já reúne os dados de apoio às listas (P3); o lote não muda o envio nem a pré-visualização.
- **Como desfazer:** se a PO mudar o cenário de história ou o número do FR, só os rótulos das tarefas da Fase 7 mudam.

### M3 — Consumidor `arquivos` no `users-api` sem a SPEC-009

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** a linha que inclui `arquivos` entre os consumidores de `lookupUsersByIds` em `services/users-api/src/users_api/api/internal_auth.py` só entra nesta spec se a SPEC-009 tiver merge antes de a implementação terminar. Se não tiver, a tarefa sai desta spec e vai como pedido no PR da SPEC-009, que já recebe o contrato de Usuários com `arquivos` no `x-sura-consumidor`; até lá o `files-api` usa o mock de Usuários (ADR-021).
- **Motivo:** a operação não existe no `users-api`; esperar por ela travaria a homologação da 001 por outra spec, e o nome de quem enviou já tolera a falta de resposta (R6).
- **Como desfazer:** a linha volta para esta spec, num PR de continuação.
- **Cumprida (2026-12-14):** a operação `lookupUsersByIds` já está implementada no `users-api` da `dev`, sem depender da SPEC-009. A linha entrou nesta spec (T089), e o Compose passou a usar o `users-api` real; o mock continua disponível por `FILES_USERS_API_BASE_URL`.

### M4 — Pré-visualização de PDF: teste automatizado e verificação manual

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** o cenário do PDF (História 4, cenário 1, ARQ 01.24) é coberto por teste do componente com a WebView simulada no Jest (recebe os bytes, descarta ao expirar, sem ação de baixar) e por verificação manual no *development build* Android e iOS e na web, com o resultado na descrição do PR.
- **Motivo:** o Jest não executa a WebView nem o PDF.js; a renderização só se confere no aparelho.
- **Como desfazer:** trocar a verificação manual por um teste de ponta a ponta quando o projeto tiver Maestro ou Detox.

### M5 — "Cancelar" (FR-014) com teste próprio — cumprida pelo cenário 11 da História 1

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** com o cenário 3 da História 3 fora (`DEC-079` q2), o FR-014 ("Cancelar volta sem pop-up") continua com teste próprio no `tasks.md`, e a PO recebe a recomendação de dar a ele um cenário.
- **Situação:** a PO criou o cenário 11 da História 1 (`66acb98c`). O teste e a implementação de "Cancelar" passaram da Fase 5 (História 3) para a Fase 3 (História 1), em T032 e T042.
- **Motivo:** o requisito continua valendo e é barato de testar; sem teste, a homologação não teria como conferi-lo.
- **Como desfazer:** retirar o teste se a PO tirar o FR-014 e o cenário 11 da História 1.

### M6 — Limite de 10 contado sobre o envio inteiro

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** o limite de 10 (FR-003, cenário 10 da História 1, ARQ 01.34) vale para o total de arquivos do envio, na ordem de escolha. Quando uma seleção, sozinha ou somada aos arquivos já escolhidos, passa de 10, o modelo do envio mantém os 10 primeiros e mostra o aviso do ARQ 01.34; o seletor de imagens recebe `selectionLimit` igual às vagas que restam. Se a etapa Arquivo não deixar acrescentar arquivos a uma seleção já feita (ARQ 01.02), vale só a seleção única.
- **Motivo:** o servidor recebe um `createFile` por arquivo e não conhece o lote; o limite é do aplicativo (research R11), e contar sobre o total evita que duas seleções seguidas passem de 10.
- **Como desfazer:** contar só a última seleção em `file-upload-model.js` e voltar o `selectionLimit` a 10.

### M7 — Limite de páginas e prazo da análise do PDF

- **Decisão (Tech Lead, 2026-12-11, durante a implementação):** o validador do PDF (R5) recusa o documento com mais de **5.000 páginas** e a análise que passa de **5 segundos**, com o motivo genérico de documento não aceito (fail closed). O total declarado (`/Count`) é lido antes e recusa logo o caso comum; o percurso dos objetos conta as páginas de verdade, porque o declarado pode mentir, e substitui a lista de páginas do `pypdf`, que montava a árvore inteira antes de responder.
- **Motivo:** a verificação roda no processo da API (R1). Antes, um PDF montado com 100 mil páginas em branco (12,8 MB) levava 10,6 s até a recusa. Com a mudança, o pior caso medido fica em cerca de 1,4 s, e 5.000 páginas são analisadas em 0,2 s. O limite de 25 MB já restringe o documento real: o escaneado tem algumas centenas de páginas, e o digital só com texto, até cerca de 5.000.
- **Como desfazer:** mudar `MAX_PAGES` e `VALIDATION_DEADLINE_SECONDS` em `services/files-api/src/files_api/infrastructure/documents/pdf_validator.py`.

### M8 — Correções da revisão de código (back-end e aplicativo)

- **Decisão (Tech Lead, 2026-12-11, durante a implementação):** a revisão de código da implementação apontou falhas, corrigidas nesta branch:
  - **Conteúdo verificado gravado com o registro bloqueado:** a verificação só grava o conteúdo verificado dentro da transição que pede a varredura. Duas verificações do mesmo arquivo (a da confirmação e a da rotina, ou duas confirmações) podem ler envios diferentes, mas só a que ganha a transição grava, e o que vai à varredura é o que é publicado. Uma confirmação repetida enquanto a verificação ainda roda no processo não agenda outra. Sem coluna nova nem migração.
  - **Limites do PDF, além de M7:** o prazo de 5 s é conferido a cada objeto e a cada fluxo aberto; cada fluxo descompactado tem até 8 MB, e todos juntos, 50 MB. Recusa também o arquivo embutido por especificação de arquivo (`/EF`, `/Type /EmbeddedFile`), a mídia embutida (`/RichMedia`), o formulário XFA (que pode trazer script; o ADR-053 cita o "formulário em JavaScript") e as ações `/GoToE`, `/ImportData` e `/SubmitForm`.
  - **Falha inesperada do validador é recusa:** o pacote Office que não se lê até o fim, ou qualquer validador que falhe sem decidir, remove o arquivo (fail closed), e o prazo do ADR-023 não fica parado.
  - **Log técnico da verificação imediata:** o resultado, com o motivo da recusa, e a verificação que não rodou vão para o log, com a correlação (princípio V).
  - **`completeFileUpload` sem nenhuma permissão de envio:** 403 antes de buscar o registro, sem revelar se o arquivo existe.
  - **Reversão das migrações:** recusa quando há documento, áudio ou anexo do Chat, que o código anterior não lê.
- **Motivo:** liberação de conteúdo que não passou pelo antivírus, PDF pequeno capaz de esgotar a memória do processo da API, conteúdo ativo aceito contra o ADR-053 e arquivo preso em quarentena sem prazo.
- **Como desfazer:** cada item é local: `application/quarantine.py` e `application/upload_completion.py`; os limites e as listas em `infrastructure/documents/pdf_validator.py`; `infrastructure/documents/ooxml_validator.py`; e os `downgrade` das migrações `20261209_spec001a` e `20261209_spec001b`.

### M9 — Uma página local do PDF.js para a WebView e para a web

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** o visualizador de PDF é uma página HTML local única, `apps/mobile/assets/pdf-viewer/viewer.html`, com o PDF.js, os decodificadores JBIG2 e JPEG 2000 e as fontes de símbolos embutidos, gerada por `npm run build:pdf-viewer` (`scripts/build-pdf-viewer.mjs`, a partir do `pdfjs-dist` e de `scripts/pdf-viewer-page.js`). No Android e no iOS ela roda na `react-native-webview` e recebe os bytes em partes de 768 KB, uma a cada pedido da página; na web, roda num `iframe` com `sandbox="allow-scripts"` e recebe os bytes transferidos por `postMessage`. A página não acessa a rede (`default-src 'none'`) e não tem barra nem "baixar". Na web, isso substitui o "PDF.js direto num componente" da [pesquisa, R10](research.md#r10-pré-visualização-de-pdf-no-aplicativo-fr-015-e-fr-018). Um teste confere que a página versionada está em dia com o script.
- **Motivo:** um só código de desenho nas três plataformas, conferido uma vez. Na web, o `iframe` isolado deixa o PDF.js e o conteúdo do documento fora da página do aplicativo, sem acesso à sessão, e dispensa configurar o worker do PDF.js no Metro. As partes evitam passar até 25 MB de uma vez pela ponte da WebView.
- **Como desfazer:** trocar `PdfPreview/index.web.jsx` por um componente com o `pdfjs-dist` direto; o Android e o iOS não mudam. Se a prova no aparelho (T005 e T072) falhar, a reserva continua a da R10 (`react-native-pdf`), e a página e o script saem.

### Nota — frame do aviso de limite (D3)

O frame chegou: é o ARQ 01.34 (`e6cdbd7f`). A T044 deixou de estar bloqueada.

### Conflito com a SPEC-014

A SPEC-014 (branch `feat/SPEC-014-rascunho-de-formularios`, sem merge) entrega o mecanismo de rascunho e diz que cada módulo liga o rascunho ao próprio formulário "nas specs que substituem" as Tasks visuais, entre elas a TASK-ARQ-009, que esta spec substitui. Esta spec, pela `DEC-079` q2, não liga o rascunho ao envio, e o `spec.md` diz que o rascunho e o ARQ 14.01 "voltam com a SPEC-014". Nenhuma das duas fica com a ligação do rascunho ao envio de arquivo. É escopo, da PO: [`DEC-095`](https://suricatotask.lovable.app/decisoes) (pendente, criada em 2026-12-10), com a recomendação de uma spec de continuação da 001 depois do merge da SPEC-014 e do parecer do Jurídico. Nenhuma tarefa desta spec muda.

## Resultado do `/speckit-analyze`

Sem violação de MUST da constituição. Todo FR e todo cenário de aceite têm tarefa, com os ajustes da `DEC-065` e da `DEC-079` (ver a cobertura no fim do [tasks.md](tasks.md#cobertura-dos-cenários-de-aceite)). Brechas resolvidas no `tasks.md`: o FR-007 ganhou teste explícito; a chamada a Usuários propaga a correlação (princípio V); `completeFileUpload` e `renewFileUploadUrl` conferem a permissão da finalidade, além de quem criou; os campos do [modelo de dados](data-model.md) citados nas tarefas que os implementam; o FR-014 ficou com teste próprio (M5). Ficam com a PO, no `spec.md`: o SC-008 e as frases que citam a História 6 e o FR-021, o caso de borda do arquivo nunca vinculado (removido em 24 horas, contra a revisão do ADR-015), os casos de borda que dizem que o arquivo em verificação "pode ser consultado depois" (contra a `DEC-079` q3), o "baixar" no cenário 5 da História 2 e no SC-004, o link do ADR-003 e as decisões antigas superadas nos Esclarecimentos (DOC-076 q2 e DOC-056 q5).

**Reconferência de 2026-12-10** (depois de `66acb98c`, `e6cdbd7f` e `23f04787` da PO): sem violação de MUST da constituição; 21 FR vigentes (FR-001 a FR-022, sem o FR-021) e 29 cenários de aceite, todos com teste no `tasks.md`. A PO resolveu no `spec.md` o caso de borda do arquivo nunca vinculado, o "pode ser consultado depois", o "baixado" do SC-004, o link do ADR-003 e os cenários do FR-022 (US5-c3) e do FR-014 (US1-c11). Brechas resolvidas nesta etapa: rótulos provisórios trocados pelos definitivos; o teste e a implementação de "Cancelar" foram para a História 1 (M5); T044 desbloqueada com o ARQ 01.34 e o texto do ARQ 01.01; o limite contado sobre o envio inteiro (M6); a janela de 24 h do `general` em quarentena conta de `Arquivo.uploaded_at` (criação do registro), como diz o caso de borda; os casos de borda com comportamento ganharam teste citado na cobertura; a conferência com o Figma da História 1 cita o trecho do ARQ 14.01 que cabe a esta spec. Ficam com a PO, no `spec.md`: o "baixá-lo" no cenário 5 da História 2 (FR-019); o "ARQ 01.18" na resposta da `DEC-079` q2 dos Esclarecimentos; e o [Conflito com a SPEC-014](#conflito-com-a-spec-014), que é escopo (`DEC-095`).

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/001-envio-e-previa-de-arquivo/
├── spec.md
├── plan.md              # Este arquivo
├── research.md          # Fase 0
├── data-model.md        # Fase 1
├── quickstart.md        # Fase 1
├── contracts/README.md  # Fase 1; o oficial fica em docs/04-contratos/
├── checklists/requirements.md
└── tasks.md             # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/files-api/
├── pyproject.toml                          # + pypdf
├── alembic/versions/
│   ├── 20261209_spec001a_tipos_e_responsaveis.py              # content_type VARCHAR(128) e ix_files_uploaders
│   └── 20261209_spec001b_finalidade_foto_da_propriedade.py    # D1
├── src/files_api/
│   ├── settings.py                         # SERVICE_CLIENT_SECRET e cliente de Usuários (timeout, retentativa, circuit breaker)
│   ├── register_permission_catalog.py      # catálogo com files.chatAttachments.create
│   ├── domain/
│   │   ├── file.py                         # FileContentType, FilePurpose e RejectionReason novos; is_visible_to por finalidade
│   │   ├── upload_policy.py                # novo: tipos e tamanhos por finalidade e por ambiente
│   │   └── permissions.py                  # FILES_CHAT_ATTACHMENTS_CREATE e permissão por finalidade
│   ├── application/
│   │   ├── file_service.py                 # createFile por finalidade e renewFileUploadUrl
│   │   ├── upload_completion.py            # novo: completeFileUpload
│   │   ├── quarantine.py                   # validadores por família de tipo, cópia do conteúdo verificado
│   │   ├── file_query_service.py           # getFile com o nome
│   │   ├── file_search_service.py          # só general, nomes por página
│   │   ├── file_uploader_options.py        # novo: getFileUploaderOptions
│   │   ├── file_read_url_service.py        # getFileReadUrls
│   │   ├── orphan_cleanup.py               # regra por finalidade (D1)
│   │   └── ports/
│   │       ├── content_validator.py        # novo
│   │       ├── user_directory.py           # novo: nomes por identificador
│   │       └── object_storage.py           # + exists
│   ├── infrastructure/
│   │   ├── images/                         # Pillow, como hoje, atrás do ContentValidator
│   │   ├── documents/                      # novo: pdf_validator.py, ooxml_validator.py, text_validator.py
│   │   ├── media/                          # novo: mp4_audio_validator.py
│   │   ├── clients/users_api_lookup.py     # novo: lookupUsersByIds com circuit breaker
│   │   ├── clients/service_token.py        # novo, como no chat-api
│   │   └── repositories/                   # busca por finalidade, responsáveis pelo envio, leitura em lote
│   ├── api/routes/files.py                 # 5 rotas novas e o literal de ResourceType
│   ├── api/schemas/file.py
│   └── jobs/verify_quarantine.py           # docstring: contingência, sem PENDENTE
└── tests/{unit,contract,integration}/

services/users-api/src/users_api/api/internal_auth.py   # arquivos em lookupUsersByIds, depois da SPEC-009

infra/compose/docker-compose.yml            # SERVICE_CLIENT_SECRET e USERS_API_BASE_URL do files-api

apps/mobile/
├── package.json                            # + expo-document-picker, react-native-webview, pdfjs-dist
└── src/
    ├── app/files/                          # upload.jsx (três etapas, vários arquivos), [id]/index.jsx (estados)
    ├── features/files/
    │   ├── file-upload-model.js            # itens do envio, limite de 10, nova tentativa
    │   ├── useFileVerification.js          # um acompanhamento por arquivo
    │   ├── useFileReadUrls.js              # novo: URLs em lote para as listas
    │   ├── useFileUploaderOptions.js       # getFileUploaderOptions real
    │   └── components/                     # FileUploadFlow, FileUploadProgress, FileUploadResult, PdfPreview
    ├── services/files/
    │   ├── files-service.api.js            # operações novas, envio com progresso
    │   ├── upload-binary.js e .web.js      # novo: envio com progresso no nativo e na web
    │   ├── file-types.js, file-rules.js    # tipos por finalidade, a partir da política
    │   └── files-service.mock.js           # operações novas, progresso e falha simulados
    └── features/properties/components/PropertyPhotoStep/   # purpose propertyPhoto (D1)
```

**Decisão de estrutura**: tudo cabe nos dois lugares que já existem, o `files-api` e `features/files` do aplicativo. No `files-api`, os validadores novos ficam na infraestrutura, atrás de uma porta, e a regra de tipos por finalidade e de visibilidade fica no domínio, sem banco nem HTTP, para teste unitário. O cliente de Usuários e o token de serviço copiam o padrão do `chat-api`, sem mover nada para `packages/` (reorganização fica fora, princípio IX).

### Ordem de implementação sugerida

1. Contrato no Prism e mock do aplicativo, para backend e aplicativo trabalharem em paralelo.
2. `files-api`: política por finalidade, `createFile`, `completeFileUpload`, `renewFileUploadUrl` e permissão do anexo (Histórias 1 a 3 no servidor).
3. Validadores de documento e de áudio e a medição de 25 MB.
4. Nome de quem enviou, `getFileUploaderOptions` e `getFileReadUrls` (História 5 e DEC-025).
5. Aplicativo: prova do PDF na WebView e do envio com progresso; depois as telas, pelos frames, com a conferência com o Figma.
6. A D1 e a D2 não esperam mais nada: as revisões do ADR-015 e do ADR-049 já estão na `dev`; dentro do passo 2, o envio de `propertyPhoto` pelo aplicativo vem antes ou junto da obrigatoriedade de `name` (D1).

## Para a SPEC-002

A SPEC-002 se empilha nesta branch (um nível, por `git merge`) só depois de este planejamento ser concluído. O que ela precisa saber:

- **`folderId`** entra como campo opcional novo em `CreateFileInput` e em `File` e só faz sentido com `purpose: general`. As demais finalidades ficam fora das pastas (ADR-054, item 6).
- **`general` é a biblioteca** (D1, decidida em 2026-12-09): a foto da propriedade passa a `propertyPhoto`, e o `general` liberado sai da rotina de órfãos.
- **Regra de leitura:** a visibilidade fica em `FileRecord.is_visible_to` e no filtro do repositório de `searchFiles`. A regra de pasta entra ali e precisa valer também nas operações novas desta spec que leem a biblioteca: `getFileReadUrls` e `getFileUploaderOptions` (este só lista quem enviou arquivos que a pessoa pode ver).
- **Contrato:** as operações da 001 estão entre `/files` e `/files/{fileId}/preview-url`. As de pastas da 002 podem ficar em caminhos próprios, sem tocar nos trechos desta spec além das descrições de leitura. As duas entradas de `x-sura-pendencias` da D1 e da D2 saíram do contrato nesta branch, na etapa do `/speckit-tasks`; a SPEC-002 traz essa mudança pelo `git merge`.
- **Permissões:** `files.chatAttachments.create` já está no catálogo e na Matriz; a SPEC-002 acrescenta `files.folders.readAll` e a marca de fora do acesso implícito do `admin` (ADR-054, item 5).
- **Usuários:** o `files-api` já terá o token de serviço e o cliente de `lookupUsersByIds`; as rotas internas de Usuários e de Estrutura da SPEC-002 reaproveitam o mesmo provedor de token.
- **Migração:** a próxima migração da 002 encadeia na `20261209_spec001b` (D1).

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| Dependência nova `pypdf` no `files-api` | O ADR-053 exige recusar PDF criptografado, com JavaScript, com ação de abrir programa ou com arquivo embutido, o que pede a leitura da estrutura do PDF, inclusive dos fluxos de objetos compactados | Procurar os marcadores nos bytes crus: não enxerga o que está dentro de fluxos compactados |
| Dependências novas `react-native-webview` e `pdfjs-dist` no aplicativo | A spec pede a pré-visualização de PDF (FR-018), e o React Native não exibe PDF | Abrir no navegador do sistema: no Android o PDF é baixado, contra o FR-019. `react-native-pdf` fica como reserva, porque grava o arquivo no aparelho ([pesquisa, R10](research.md#r10-pré-visualização-de-pdf-no-aplicativo-fr-015-e-fr-018)) |
| Dependência nova `expo-document-picker` no aplicativo | A biblioteca aceita documentos (FR-004), e o `expo-image-picker` só escolhe imagem e vídeo | Nenhuma: é o seletor de documentos do Expo SDK 58 |
