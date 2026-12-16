# Plano de implementação: Formatação em markdown e prévia de links

**Branch da spec**: `feat/SPEC-032-formatacao-e-previa-de-links` | **Data**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/032-formatacao-e-previa-de-links/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste. Planejado no modo direto do Tech Lead, com as respostas às brechas do Chat aceitas de antemão em 2026-12-10.

## Resumo

O colaborador formata a mensagem com negrito, itálico, tachado, código, listas e links, digitando a marcação ou pelos botões do campo de escrever, e os participantes a veem formatada. Quando a mensagem tem um link, a conversa mostra a prévia do primeiro link, buscada só pelo servidor (ADR-051).

- **Formatação sem mudar o dado.** `body` continua sendo o texto como foi escrito, com a marcação. O aplicativo desenha os seis formatos com um leitor próprio, sem HTML e sem `WebView`. O servidor tira a marcação onde precisa de texto simples, por uma função única, `strip_markdown`, que a 028, a 030 e a 033 também vão usar.
- **Prévia pedida antes do envio.** A operação nova `createLinkPreview` busca a página com as proteções do ADR-051 e guarda a prévia com um identificador opaco. O envio leva só o identificador (`linkPreviewId`); a prévia que não confere é ignorada, e a mensagem sai sem ela.
- **Imagem pelo `chat-api`.** A operação nova `getLinkPreviewImage` busca a imagem na origem a cada pedido, recodifica e devolve com cache curto, sem gravar no Serviço de Arquivos.
- **Aplicativo:** balão formatado, botões de formatação, prévia no campo de escrever e no balão, pelos frames CHAT 32.01 a 32.09.

As decisões técnicas, com as alternativas, estão na [pesquisa](research.md).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no backend; JavaScript (React Native com Expo 58) no aplicativo.

**Dependências principais**:

- `chat-api`: as da SPEC-024, mais o **Pillow** (`pillow>=12.0.0,<13.0.0`, a mesma faixa do `files-api`), para conferir e recodificar a imagem da prévia ([pesquisa, R8](research.md#r8-a-imagem-passa-pelo-chat-api)). A busca usa o `httpx` e o `httpcore`, já dependências; a leitura da página usa o `html.parser` da biblioteca padrão.
- Aplicativo: nenhuma dependência nova. O leitor de marcação é próprio; o link abre pelo `expo-web-browser`, e a imagem aparece pelo `expo-image`, já instalados.

**Armazenamento**: PostgreSQL, banco `sura_chat` (ADR-001). Migração nova `20261210_chat032_previas_de_link`, sobre a `20261202_chat002` da SPEC-024, com a tabela `link_previews` ([modelo de dados](data-model.md)). Nenhuma coluna nova em `messages`: a marcação fica em `body`.

**Testes**:

- `chat-api`, em `tests/unit`: `strip_markdown` e `first_link` contra o arquivo comum de casos; conferência de endereço (faixas bloqueadas, IPv6, IPv4 dentro de IPv6, servidores do SURA, portas, esquemas); redirecionamentos; leitura da página; limpeza dos textos; recodificação da imagem; regras de uso da prévia no envio; limite de pedidos; configuração.
- `chat-api`, em `tests/contract`: `createLinkPreview`, `getLinkPreviewImage`, `sendMessage` com `linkPreviewId`, `Message.linkPreview`, `MessagePreview.body` sem marcação e o `message.created` com a prévia contra o AsyncAPI.
- `chat-api`, em `tests/integration`: busca contra um servidor HTTP local (página com dados, sem dados, lenta, grande, redirecionando para endereço interno, imagem válida, SVG, imagem gigante), *DNS rebinding* por um resolvedor de teste, ligação da prévia na transação do envio, limpeza das prévias vencidas e nenhum dado do colaborador nos cabeçalhos recebidos pelo servidor local.
- Aplicativo: Jest e React Native Testing Library, com o mock de cliente; o leitor de marcação contra o mesmo arquivo de casos do `chat-api`.

**Plataforma alvo**: `chat-api` em contêineres gerenciados (ADR-002), agora com saída para a internet nas portas 80 e 443; aplicativo Android, iOS e web.

**Partes afetadas**:

- `services/chat-api`: domínio da marcação e da prévia, busca segura, caso de uso da prévia, envio, montagem da mensagem, rotas, configuração, migração e a rotina de reconciliação (limpeza);
- `apps/mobile`: leitor de marcação, balão, botões no campo de escrever, prévia no campo de escrever e no balão, cliente REST e mock;
- no acervo: o Contrato OpenAPI de Chat, já alterado nesta branch ([contracts/README.md](contracts/README.md));
- o `README.md` do `chat-api`, com as variáveis novas, e o `.env.example`.

A infraestrutura na nuvem fica fora: o repositório ainda não tem Terraform. O que ela precisa está em [Dependências e o que espera merge](#dependências-e-o-que-espera-merge).

**Metas de desempenho**:

- SC-003: prévia em até 3 segundos para páginas públicas que respondem. A busca da página tem 2,5 segundos no total; o pedido sai 600 ms depois da última tecla, fora da medição. Medição manual no [guia de validação](quickstart.md), cenário 8.
- `sendMessage` mantém o p95 abaixo de 300 ms da SPEC-024: a ligação da prévia é um `UPDATE` na mesma transação, sem chamada externa.
- `getLinkPreviewImage`: até 3 segundos na primeira busca; as seguintes, da memória da instância.

**Restrições**:

- só o servidor busca a página e a imagem (ADR-051, item 1; DEC-017 q6);
- a busca nunca leva dados do colaborador (FR-007) e nunca alcança endereço interno nem o próprio SURA (FR-006, SC-004);
- a falha da prévia nunca impede o envio (ADR-051, item 4);
- nada é executado a partir do texto (FR-003, SC-002);
- endereço pedido, título, descrição e texto da mensagem nunca vão a log (princípio IV);
- nada do Chat fica guardado no aparelho (DEC-017 q4): a imagem fica só na memória.

**Escala e escopo**: as mesmas da SPEC-024. A prévia custa uma busca externa por pedido, limitada a 20 por colaborador por minuto. São 2 operações REST novas, 1 alterada, 3 esquemas novos e 3 alterados, 1 tabela e os frames CHAT 32.01 a 32.09.

## Verificação da constituição

*Conferida antes da Fase 0, de novo depois do desenho da Fase 1 e depois do `/speckit-analyze`. Sem violação de princípio; uma dependência nova justificada em [Acompanhamento de complexidade](#acompanhamento-de-complexidade).*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` na branch; plano e contrato antes do código. As decisões de como guardar a marcação e servir a imagem, que a spec e o ADR-051 deixaram ao plano, estão aqui |
| II. Contrato primeiro | Atende | Contrato OpenAPI alterado nesta branch, antes do código, só com acréscimos: duas operações, campos opcionais em `Message` e `SendMessageInput`, três esquemas. ADR-010 (`camelCase`), ADR-011 (400 estrito, `additionalProperties: false` nos esquemas novos), ADR-012 (`/api/v1`) e ADR-019 (404 sem revelar). Os campos convivem com a forma de `Message` da SPEC-031 (T1). Mock de cliente pelo ADR-021 |
| III. Dados por serviço | Atende | `link_previews` no `sura_chat`; nenhum dado de outro serviço. `strip_markdown` fica no domínio do Chat, e não em `packages/`. A imagem não vai ao Serviço de Arquivos (T19) |
| IV. Segurança e LGPD | Atende | Mão única no ADR-051, já na `dev`; os valores que ele delega estão na [pesquisa, R6](research.md#r6-proteções-da-busca). Conferência do endereço na abertura da conexão (contra *DNS rebinding*), redirecionamentos conferidos, sem dados do colaborador, motivo da indisponibilidade não revelado, limite de pedidos, imagem recodificada sem metadados, nada executado do texto, endereço fora dos logs, prévia não usada apagada |
| V. Auditoria e logs | Atende | Pedir prévia não é evento do ADR-008. Log `chat_link_preview_fetch` JSON com resultado, categoria, duração e correlação, sem endereço. Histórico funcional sem mudança |
| VI. Testes em camadas | Atende | Unitários, de contrato e de integração com servidor HTTP local; cada cenário de aceite com teste no `tasks.md`; SC-003 com medição manual no PR |
| VII. Telas e estados | Atende | A spec liga os estados aos frames CHAT 32.01 a 32.09. Os dois pontos sem frame foram decididos pela UX/UI na DEC-101 ([Pendências](#pendências-de-tela-e-escopo)) |
| VIII. Clientes sem regra | Atende | O aplicativo escolhe o primeiro link para pedir a prévia, mas o servidor confere de novo no envio. O aparelho nunca acessa o site |
| IX. Simplicidade | Atende, com justificativa | Sem serviço, fila, Redis nem *proxy* de saída; leitor de marcação próprio no lugar de biblioteca. Uma dependência nova, o Pillow, justificada abaixo |

## Contratos e decisões do acervo

- **Contratos** (alterados nesta branch; resumo em [contracts/README.md](contracts/README.md)):
  - [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), 0.3.0: `createLinkPreview`, `getLinkPreviewImage`, `LinkPreview`, `LinkPreviewInput`, `LinkPreviewResult`, `LinkPreviewNotFound` (`LINK_PREVIEW_NOT_FOUND`), `Message.linkPreview`, `SendMessageInput.linkPreviewId` e as descrições de `Message.body` e `MessagePreview.body`;
  - [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml): sem mudança; `message.created` leva `linkPreview` pelo esquema `Message`.
- **ADRs seguidos**: ADR-001, ADR-005, ADR-007, ADR-010, ADR-011, ADR-012, ADR-019, ADR-021, ADR-024, ADR-051 e, nas branches, ADR-043 (#161) e ADR-059 (#206).
- **Sem ADR novo**: a decisão de mão única da prévia está no ADR-051, e a forma de servir a imagem é a T19, que o ADR-051 deixou a este plano.
- **Decisões do Suricato**: DEC-017 q3, q4 e q6; DEC-101 q1 e q2 (tela, decidida em 2026-12-11); decisões da PO de 2026-11-24 e 2026-11-26, registradas na spec. Nenhuma DEC pendente desta spec.

## Decisões do Tech Lead

As respostas às brechas do Chat que esta spec leva (mapa do Chat, seção 9).

**T18 — `strip_markdown` compartilhada.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): uma função `strip_markdown` no domínio do Chat, usada por `MessagePreview`, 028, 030 e 033. Forma aplicada: módulo `services/chat-api/src/chat_api/domain/markdown.py`, importado como `from chat_api.domain.markdown import strip_markdown, first_link`, com as assinaturas `strip_markdown(text: str) -> str` e `first_link(text: str) -> str | None`. Pura, sem corte e sem juntar linhas; o dialeto e o que cada função tira estão na [pesquisa, R2 e R3](research.md#r3-strip_markdown-e-first_link-no-domínio-do-chat).
Motivo: evita três versões da limpeza e impede que o cliente forje o conteúdo da prévia.
Como desfazer: aceitar a prévia do cliente, o que contraria o ADR-051, item 1.

**T18 / ADR-051, item 1 — prévia guardada no servidor com identificador opaco.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): a prévia antes do envio fica guardada no servidor com um identificador opaco, e o envio só aceita esse identificador, nunca título ou imagem vindos do app. Forma aplicada ([pesquisa, R5 e R9](research.md#r5-a-prévia-é-pedida-antes-do-envio-e-guardada-no-servidor)):

- rota `POST /api/v1/chat/link-previews` (`createLinkPreview`), resposta 200 com `status: ready` ou `unavailable`, sem o motivo;
- validade de 60 minutos (`expiresAt`), uso único;
- só quem pediu usa a prévia num envio;
- vencida, de outra pessoa, já usada ou de outro link que não o primeiro do texto: a mensagem sai sem prévia, sem erro.

Motivo: evita três versões da limpeza e impede que o cliente forje o conteúdo da prévia.
Como desfazer: aceitar a prévia do cliente, o que contraria o ADR-051, item 1.

**T19 — imagem pelo `chat-api`, sem ADR novo.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): a imagem da prévia é servida por uma rota do `chat-api`, que a busca na origem com as proteções do ADR-051, recodifica e devolve com cache curto no cliente, sem gravar no Serviço de Arquivos. Título e descrição ficam guardados com a prévia. Forma aplicada: `GET /api/v1/chat/link-previews/{linkPreviewId}/image` (`getLinkPreviewImage`), JPEG até 800 pixels, `Cache-Control: private, max-age=600`, 404 `LINK_PREVIEW_NOT_FOUND` em todos os casos sem imagem ([pesquisa, R8](research.md#r8-a-imagem-passa-pelo-chat-api)).
Motivo: o aparelho nunca acessa o site (ADR-051, item 1), e o Arquivos não ganha finalidade nova.
Como desfazer: lançar a prévia sem imagem (`hasImage` sempre falso e a rota respondendo 404).

**T1 e T2 — forma de `Message` e evento.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10), consumida aqui: a SPEC-031 é dona de `Message`, `SendMessageInput` e `message.updated`. Esta spec só acrescenta os campos opcionais `Message.linkPreview` e `SendMessageInput.linkPreviewId`, e não cria `kind`, `deletion` nem evento. Quando a prévia de uma mensagem muda depois do envio (só na edição, [pesquisa, R10](research.md#r10-edição-e-exclusão-spec-031)), o aviso aos participantes é o `message.updated` da SPEC-031. A prévia fica fora da lista fechada de campos da mensagem excluída.
Motivo: o app do Chat ainda não está nas lojas, então tornar `body` opcional é mão dupla. Com um dono só, cinco specs não disputam o mesmo schema.
Como desfazer: voltar `body` a obrigatório antes da primeira publicação do app, com mensagens sem corpo recebendo um texto padrão.

**T3 — migração.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): cada spec cria a migração Alembic sobre a ponta da própria base. Quem faz o segundo merge refaz o `down_revision`, sem migração de junção de cabeças. Aqui: `20261210_chat032_previas_de_link`, sobre a `20261202_chat002` ([pesquisa, R11](research.md#r11-migração)).
Motivo: evita reservar números para specs que podem mudar de ordem.
Como desfazer: nenhuma ação: é só ordem de arquivo.

**Edição só da prévia, com o texto igual (T075 e T077).** Decisão (Tech Lead, Bianca Volpato, 2026-12-16): vale a N8 da SPEC-031. A edição com o mesmo texto não grava nada e não olha `linkPreviewId`, e no app o botão de salvar fica desabilitado. Para tirar ou trocar a prévia, o autor muda o texto.
Motivo: coerência com a N8; uma edição sem mudança de texto não vira "editada" nem gera aviso ou auditoria.
Como desfazer: na edição, tratar `linkPreviewId` mesmo com o texto igual, gravando só a prévia e emitindo o `message.updated`; e habilitar o salvar no app quando a prévia mudar.

## Decisões técnicas novas (mão dupla, para veto do Tech Lead)

Aplicadas neste plano pela recomendação; o Tech Lead pode vetar no relatório da etapa.

| Id | Decisão | Motivo | Como desfazer |
| --- | --- | --- | --- |
| N1 | `body` guarda a marcação como foi escrita; o servidor não converte nem valida ([R1](research.md#r1-a-marcação-é-guardada-como-foi-escrita)) | Sem migração; a edição troca o mesmo campo; a marcação malformada não se perde | Guardar uma segunda forma numa coluna nova, preenchida a partir de `body` |
| N2 | Dialeto do MVP: `**`, `*` e `_`, `~~`, crase e bloco de três crases, listas `- `, `* ` e numeradas, links `http`, `https`, `www.` e `[texto](endereço)`; uma linha nova é quebra de linha; `\` escapa ([R2](research.md#r2-o-aplicativo-desenha-a-marcação-com-um-leitor-próprio)) | É o markdown que as pessoas já digitam em outros chats, sem o que a PO deixou fora | Mudar o leitor e o arquivo de casos |
| N3 | Leitor de marcação próprio no aplicativo, sem biblioteca nem `WebView` | As bibliotecas desenham mais do que o MVP e teriam de ser podadas; sem dependência nova | Trocar por uma biblioteca, mantendo os testes de segurança |
| N4 | Um arquivo de casos do dialeto, `services/chat-api/tests/fixtures/markdown_cases.json`, lido pelos testes do servidor e do aplicativo ([R4](research.md#r4-um-arquivo-de-casos-para-o-servidor-e-o-aplicativo)) | O servidor e o aplicativo não podem divergir no primeiro link nem no texto limpo | Copiar os casos nos dois lados |
| N5 | `createLinkPreview` sempre responde 200; `unavailable` não diz o motivo ([R5](research.md#r5-a-prévia-é-pedida-antes-do-envio-e-guardada-no-servidor)) | A operação não vira sonda da rede interna; o aplicativo trata todos os casos igual (CHAT 32.08) | Devolver uma categoria do motivo |
| N6 | Limite de 20 pedidos de prévia por colaborador por minuto, contado no banco; acima dele, `unavailable` | Impede o uso do `chat-api` como buscador de páginas; vale entre instâncias sem Redis | Ajustar `CHAT_LINK_PREVIEW_MAX_PER_MINUTE` |
| N7 | Valores das proteções: só portas 80 e 443, só endereços globais, 3 redirecionamentos, 2,5 s e 512 KB na página, 3 s e 5 MB na imagem, conexão ao endereço conferido ([R6](research.md#r6-proteções-da-busca)) | O ADR-051 deixou os valores ao plano; 2,5 s cabe no SC-003 | Ajustar as variáveis de ambiente |
| N8 | Sem reaproveitamento da prévia entre pessoas nem entre envios | O ADR-051 deixou ao plano; com o volume do chat interno, a busca repetida custa pouco e evita decidir a validade de uma prévia compartilhada | Acrescentar cache por endereço com prazo |
| N9 | Imagem em JPEG até 800 pixels, cache de 10 minutos e 32 MB na memória de cada instância, `cachePolicy: memory` no aplicativo ([R8](research.md#r8-a-imagem-passa-pelo-chat-api)) | O canal geral não busca a mesma imagem uma vez por participante; nada fica no disco do aparelho (DEC-017 q4) | Tirar o cache do servidor |
| N10 | A rota da imagem usa a autenticação comum, e o aplicativo só carrega a imagem de mensagem recebida em tempo real depois de interação (ADR-043, item 4) | Evita um mecanismo de autenticação novo (URL assinada, que seria mão única) e não mantém a sessão viva sem interação | URL assinada, com ADR |
| N11 | `CHAT_LINK_PREVIEW_ENABLED` desliga a busca e a imagem | É o "desfazer" do ADR-051, sem migração | Não se aplica |
| N12 | Edição (SPEC-031): `linkPreviewId` ausente mantém a prévia se o primeiro link não mudou; `null` remove; um `id` troca pelas conferências do envio ([R10](research.md#r10-edição-e-exclusão-spec-031)) | O caso de borda pede que a prévia valha para o texto novo; corrigir um erro de digitação não deve tirar a prévia | A edição sempre tirar a prévia |
| N13 | Prévia não usada apagada pela rotina `chat-member-reconciliation` depois de vencer; endereço e textos fora dos logs ([R13](research.md#r13-logs-e-dados-pessoais)) | O endereço digitado e não enviado é dado do colaborador | Prazo maior ou rotina própria |
| N14 | `CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS` só em `local` e `test`; fora deles, a carga recusa | Os testes de integração usam um servidor local, que é endereço interno | Não se aplica: é proteção |
| N15 | O aplicativo pede a prévia 600 ms depois da última tecla e de novo, no toque em enviar, se ela vence em menos de 60 segundos | Menos pedidos ao digitar; a prévia não vence entre o pedido e o envio | Ajustar os tempos no aplicativo |

**N16 — o pedido em andamento no envio (DEC-101 q1).** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): no toque em enviar enquanto a prévia carrega, o aplicativo envia sem `linkPreviewId` e descarta a resposta que chegar depois, sem cancelar o pedido HTTP; a linha criada no servidor fica sem mensagem e sai pela limpeza da N13.
Motivo: a DEC-101 q1 manda a mensagem sair na hora; o descarte já existe no gancho para o link antigo (T064), e o servidor já apaga a prévia não usada.
Como desfazer: cancelar o pedido com `AbortController` no envio, só no aplicativo.

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): variáveis da prévia no `.env.example` do serviço.** A T007 citava o `.env.example` da raiz, mas ele mesmo diz que variáveis de serviço ficam no `.env.example` de cada serviço. As `CHAT_LINK_PREVIEW_*` ficaram em `services/chat-api/.env.example` e em `infra/compose/.env.example`; a raiz não mudou.
- **Motivo:** segue a regra escrita no próprio arquivo da raiz e evita duplicar variáveis.
- **Como desfazer:** copiar o bloco das `CHAT_LINK_PREVIEW_*` para o `.env.example` da raiz.

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): formato comum do leitor de markdown (T009, T011, T013).** O arquivo `services/chat-api/tests/fixtures/markdown_cases.json` é `{"cases":[...]}`, com `name` opcional, `input`, `plainText`, `firstLink` e `segments`, que é a saída de `parse` do app: blocos `paragraph` (`segments`), `listItem` (`ordered`, `marker`, `segments`) e `codeBlock` (`text`); cada trecho é `{text, marks?, href?}`, com `marks` de fora para dentro. Bordas seguidas igual nos dois lados: link com esquema que não é `http(s)`, imagem `![..](..)` e endereço acima de 2.048 caracteres ficam como texto; o esquema não diferencia maiúsculas; a linha de abertura do bloco de código cai inteira; no texto plano, o item com marcador perde marcador e recuo, e o numerado fica `1. texto`. O limite de 2.048 mede o `href` final, com o `https://` acrescentado ao `www.`. Ficam como estão: `****` vira itálico de `**`; duas crases não abrem código; em `[texto](www.…)` só o `www.` vira link; o app conta comprimento em UTF-16 e o servidor em pontos de código (só difere com emoji perto do limite).
- **Motivo:** nenhum documento definia o formato, e servidor e app precisam dar o mesmo resultado; 20.000 textos aleatórios não mostraram diferença.
- **Como desfazer:** mudar o formato no arquivo de casos e nos dois testes, ou mudar a regra de borda nos dois leitores (`domain/markdown.py` e `features/chat/markdown/index.js`).

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): `applyFormat` provisório até o CHAT 32.02.** Sem seleção, `applyFormat` não muda o texto; depois de aplicar, o texto continua selecionado (na lista, as linhas marcadas; no link, o cursor fica depois de `https://`). A T027 confere as duas coisas no frame.
- **Motivo:** a pesquisa diz que o caso sem seleção "segue o frame", e o MCP do Figma não estava disponível na Fase 3.
- **Como desfazer:** mudar `apps/mobile/src/features/chat/markdown/apply-format.js` e o teste dele ao abrir o frame.

**Decisão (Tech Lead, 2026-12-14): T086 acrescentada.** A prévia da mensagem em tempo real (`previewFromMessage`) não limpava a marcação. **Motivo:** cenário 1.7. **Como desfazer:** remover a T086 e o `plainText` em `previewFromMessage`.

**Decisões da Fase 4 (Tech Lead, aceitas de antemão no modo direto, 2026-12-14).** Cada uma com Motivo e Como desfazer:
- **Nomes de `CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS` liberam também a porta** (a variável só vale em `local` e `test`). Motivo: a T040 usa servidor local em porta alta. Desfazer: voltar a exigir 80/443 em `domain/outbound_address.py`.
- **Página acima de 512 KB segue o R6:** lê até 512 KB, para e usa o que veio; o ADR-051 não decide. Motivo: as marcas `og:*` ficam no começo. Desfazer: tratar o corte como `unavailable` (R5) e ajustar a T040.
- **Bloqueios mais estritos que o texto:** *multicast* à parte (no Python 3.12 `224.0.0.1` sai `is_global`), IPv4 dentro de IPv6 (6to4, NAT64, compatível), o servidor de `CHAT_REALTIME_PUBLIC_URL` entre os servidores do SURA e o quarto redirecionamento registrado como `httpError`. Motivo: fechar furos de SSRF. Desfazer: tirar a regra correspondente.
- **Porta extra `LinkPreviewImageCache`.** Motivo: o caso de uso consulta o cache antes de buscar a imagem. Desfazer: embutir o cache no `ImageFetcher`.
- **Pedido acima do limite e prévia desligada não gravam linha**, só log. Motivo: gravar deixaria uma conta inserir linhas sem limite. Desfazer: gravar com estado próprio.
- **`linkPreviewId: null` no envio responde 400** (o contrato não declara `nullable`), e **`linkPreviewId` inválido na rota da imagem responde 404** (a operação não tem 400). Desfazer: declarar no contrato.
- **App:** a fonte da imagem no nativo chama `markAuthenticatedActivity` (o pedido renova a sessão no servidor). Para a N10, `useConversationMessages` ainda não marca a mensagem vinda do tempo real; a ligação da T067 marca em `applyIncoming`. As partes de tela (T045, T046, T065–T067, T069) esperam o Figma.
- **Loggers `httpx` e `httpcore` em WARNING ao subir o app** (`silence_http_client_logs()` em `create_app`). Motivo: com o raiz em INFO, o `httpx` gravava o endereço pedido, com o token da consulta (achado da T078). Desfazer: tirar a chamada; o teste de logs com o raiz em INFO volta a falhar.
- **Para a PO:** o texto de `getLinkPreviewImage` diz "buscada na origem a cada pedido", mas há o cache de 10 minutos da N9; e o 404 da mensagem excluída só aparece com a SPEC-031 (T076).
- **Decisão (Tech Lead, 2026-12-14): a N15 fica.** O toque em enviar com a prévia vencendo em menos de 60 s faz a nova busca e o envio a espera, com teto no tempo da busca; se ela falhar ou passar do teto, a mensagem sai só com o link. Assim a falha nunca impede o envio (ADR-051, item 4).
  - **Motivo:** o caso é raro (prévia com mais de 59 minutos), e sem a espera a prévia venceria entre o pedido e o envio.
  - **Como desfazer:** no toque em enviar, mandar sem prévia quando ela vence em menos de 60 s, sem nova busca.
  - **Teto (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** `LINK_PREVIEW_SEND_WAIT_MS = 3000` em `useLinkPreviewDraft.js`, os 2,5 s da busca no servidor (N7) mais folga de rede; a resposta tardia é descartada. Antes, a espera ia até o tempo limite do cliente HTTP (15 s). Desfazer: mudar a constante.
- **Decisão (Tech Lead, 2026-12-14): limite na rota da imagem.** `getLinkPreviewImage` passa a ter limite por colaborador de 60 imagens buscadas na origem por minuto, pelo mesmo mecanismo do limite de `createLinkPreview` (contagem no Postgres sob trava por colaborador). Acima disso, HTTP 404 `LINK_PREVIEW_NOT_FOUND`, a resposta de todos os casos sem imagem, sem buscar a origem; o app mostra a prévia sem imagem.
  - **Motivo:** a revisão de código achou que cada pedido fora do cache buscava a origem de novo, sem limite.
  - **Como desfazer:** tirar a contagem da rota e a configuração do limite.
  - **Como ficou (aceito de antemão no modo direto, 2026-12-14):** tabela `link_preview_image_fetches` na migração `20261210_chat032`, contagem do último minuto sob a mesma trava por colaborador de `createLinkPreview` (os dois se serializam numa transação curta), linha gravada antes da busca; imagem do cache não conta; `CHAT_LINK_PREVIEW_IMAGE_MAX_PER_MINUTE` (padrão 60); a rotina `chat-member-reconciliation` apaga as linhas com mais de 1 minuto. Desfazer a trava única: dar à imagem uma chave de trava própria.

**Respostas da UX/UI de 2026-12-15 (tarefa do Suricato 7d5927e6, concluída em 2026-12-15).** Vieram da tarefa UX/UI do Suricato e substituem as decisões provisórias que havia sobre estes pontos, inclusive o "`applyFormat` provisório até o CHAT 32.02" e o cartão do balão recebido "sem frame próprio":
- **032-1:** os símbolos de marcação continuam visíveis no campo de escrever (CHAT 32.03). Confirmado como está.
- **032-2:** tocar de novo num botão de formato ativo tira o formato da seleção (os símbolos em volta, ou o `- ` das linhas da lista), e o texto continua selecionado. O botão de link não tem estado ativo, então não entra.
- **032-3:** o campo de escrever mostra a dica do CHAT 32.03, com `~~tachado~~` (dois tis): "Use \*\*negrito\*\*, \_itálico\_, \~\~tachado\~\~, \`código\`, listas com - e links.". Aparece com o campo em foco e texto escrito, sem seleção e sem a prévia de link, como nos frames 32.02, 32.03, 32.05 e 32.06.
- **032-4:** cores dos balões pelo CHAT 32.10 (nó 6001:648). Recebido: código vermelho 700, link primário 600 sublinhado, cartão marrom 100 com borda cinza 200, título cinza 900, descrição e site cinza 600; enviado: código branco na fonte monoespaçada, cartão primário 700. O link do balão recebido passou a primário 600; o resto já conferia. O balão recebido com prévia mantém o espaço de 12 pontos do balão, como no frame.
- **032-5:** fonte monoespaçada do sistema para o código. Confirmado como está.
- **032-6:** com leitor de tela, o balão que tem link ganha a ação "Abrir link", que abre o primeiro link pelo mesmo caminho do toque (`openLink`).
- **032-7:** a mensagem enviada com a prévia indisponível ganha, abaixo do balão, a nota do CHAT 32.08: "Sem prévia. A mensagem foi enviada normalmente.", sem o motivo (N5, cenário 2.2). A marca fica só na memória da conversa aberta (DEC-017 q4) e vale para o envio em que a prévia já estava indisponível.
- **032-8:** tocar no cartão da prévia no balão abre o link, como tocar no link.
- **032-9:** na prévia, antes do envio e no balão, o título e a descrição vão até 2 linhas e o site até 1, com reticências.
- **Como desfazer:** reverter as mudanças em `apply-format.js`, `Composer`, `MessageBubble`, `MessageArea`, `LinkPreviewCard`, `FormattedText` e `useConversationMessages.js`, com os testes delas.

## Pendências de tela e escopo

Nenhuma pendente. Os dois pontos sem frame foram decididos pela UX/UI na **DEC-101**, em 2026-12-11, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), com a resposta recomendada:

- **DEC-101 q1 — o toque em enviar enquanto a prévia carrega** (CHAT 32.05): a mensagem sai na hora, só com o link, sem a prévia; o envio nunca espera a prévia (ADR-051, item 4). Como o aplicativo trata o pedido em andamento está na N16. Tarefa: T068.
- **DEC-101 q2 — a prévia sem imagem** (página com título ou descrição e sem imagem, ou imagem que não carrega): o cartão dos CHAT 32.06 e 32.07, sem a área da imagem, com título, descrição e nome do site. Tarefa: T069.

## Dependências e o que espera merge

- **Empilhada na SPEC-024** (PR #161, sem merge), conforme o ADR-039, item 3: o planejamento da 024 está concluído, a base foi trazida por `git merge` e é o único nível sem merge. O PR da 032 fica em rascunho até o merge do #161. Antes do código, trazer de novo a `feat/SPEC-024-mensagens-em-tempo-real` e a `dev`.
- **SPEC-031** (PR #168, sem merge), dona de `Message`, `SendMessageInput`, `EditMessageInput` e `message.updated`. Esta branch **não** traz a branch da 031: o contrato aqui está na forma da 024, e os campos novos são opcionais. O merge da 031 e da 032 junta os dois acréscimos ([contracts/README.md](contracts/README.md#junção-com-a-spec-031-pr-168)). As tarefas da edição, da prévia fora da mensagem excluída e da imagem da mensagem excluída ficam marcadas "espera o merge do #168"; o resto da spec não depende da 031.
- **ADR-059** (PR #206, sem merge): só a retenção da prévia junto com a mensagem; nenhuma tarefa desta spec espera o merge dele, porque o `ON DELETE CASCADE` já atende.
- **SPEC-028, SPEC-030 e SPEC-033:** usam `strip_markdown` e `first_link`; esta spec é a dona. O push sem marcação (028) e o trecho citado sem marcação (030), do cenário 1.7, são testados nelas.
- **Infraestrutura na nuvem** (sem Terraform ainda, ADR-024): saída do `chat-api` para a internet nas portas 80 e 443, sem acesso aos metadados da nuvem; a lista `CHAT_LINK_PREVIEW_BLOCKED_HOSTS` de cada ambiente com os domínios públicos do SURA.

## Análise (`/speckit-analyze`, 2026-12-10)

Sem violação de MUST da constituição. Todos os FR, SC e cenários de aceite têm tarefa; os campos de `link_previews` e de `Message.linkPreview` estão citados nas tarefas que os implementam (T049, T059). Ajustes feitos no `tasks.md`: o caminho relativo do arquivo de casos no teste do aplicativo (T011) e a prévia em `MessageView`, para chegar à listagem e ao `message.created` (T058).

Ficam para o `spec.md`, como sugestão à PO (o plano não o altera):

- cenário 1.7: o push (SPEC-028) e o trecho citado (SPEC-030) dependem de outras specs; pela regra de critérios de aceite do `AGENTS.md`, viram dependência, e o cenário fica com a lista de conversas (T030 registra no PR);
- premissas: "até o merge do ADR, a prévia fica fora" está superada pelo ADR-051, já na `dev`; e a imagem não é guardada pelo SURA (T19), então a premissa do ADR-023 e do Serviço de Arquivos não se aplica;
- "Dependências entre specs": acrescentar a SPEC-031 (edição e mensagem excluída) e tirar o "confirmar na trilha" da SPEC-024, já confirmada;
- SC-003: dizer de onde se contam os 3 segundos (do pedido da prévia, como mede o T085).

### Nova análise (`/speckit-analyze`, 2026-12-14)

Depois do merge dos PRs #204, #205, #207, #208 e #209 na `dev` e da DEC-101 decidida. Sem violação de MUST da constituição e sem `[NEEDS CLARIFICATION]`. Ajustes:

- DEC-101 q1 e q2 escritas em [Pendências](#pendências-de-tela-e-escopo); T068 e T069 deixam de esperar; a N16 cobre o pedido em andamento no envio;
- T045 ganha o teste da DEC-101 q1 (enviar durante "carregando" sai sem `linkPreviewId`, e a resposta tardia não volta ao campo); T046 ganha o cartão sem a área da imagem (DEC-101 q2); T048 e T084 deixam de citar pedidos à UX/UI;
- o risco do ADR-019 passa a dizer que o #208 já está na `dev`.

Continuam esperando: a Fase 5 (T071 a T077), o merge do #168 (SPEC-031); o PR, o merge do #161 (SPEC-024); a entrada de `LINK_PREVIEW_NOT_FOUND` no catálogo, o #210; a migração, a ordem com o #160 (SPEC-023, `chat003`).

**Decisão (Tech Lead, 2026-12-14): quem saiu vê a prévia sem imagem.** O ADR-019 revisto pelo #208 limita a leitura por períodos de quem saiu a `getConversation`, `listConversationMessages` e `listConversationHistory`; as demais operações exigem participação vigente. `getLinkPreviewImage` responde 404 a quem saiu, como dizem o contrato e a T043, e o app mostra o cartão sem imagem (DEC-101 q2). A SPEC-026 não estende a imagem.
- **Motivo:** mantém o contrato e o ADR-019 como estão.
- **Como desfazer:** revisar o ADR-019 (no #210) para incluir `getLinkPreviewImage` na leitura por períodos e mudar a conferência da rota da imagem.

## Riscos com as outras specs do Chat

| Spec | Risco | Como se evita |
| --- | --- | --- |
| 023 | `chat003` e `chat032` sobre a `chat002`: duas cabeças | T3: quem fizer o segundo merge refaz o `down_revision` |
| ADR-019 | `LINK_PREVIEW_NOT_FOUND` é código novo da classe Chat | Entra no catálogo do ADR-019 pelo PR #210, ainda aberto (revisão junto com o ADR-063). A revisão do #208 (`MESSAGE_NOT_FOUND` e leitura por períodos) já está na `dev`: o #210 traz a `dev` e junta as entradas antes do merge |
| 024 | `MessagePreview.body` passa a vir sem marcação; testes da 024 que comparam o começo do texto | Tarefa de base ajusta os testes da 024 nesta branch |
| 026 | O acesso de ex-participante por períodos (T7) não vale para a imagem da prévia | Decisão da Tech Lead de 2026-12-14: a rota da imagem exige participação vigente (ADR-019); quem saiu vê o cartão sem imagem (DEC-101 q2) |
| 028 | O push precisa do texto sem marcação | Importa `strip_markdown`; o teste do push é da 028 |
| 030 | Citação e resposta mostram o trecho sem marcação; a mensagem citada com prévia | Importa `strip_markdown`; o trecho citado não leva a prévia |
| 031 | Mesmos esquemas (`Message`, `SendMessageInput`, `MessagePreview`), mesma versão 0.3.0, mesma montagem da mensagem (`present_message` por lista fechada), mesma `chat002` | Campos só opcionais; junção descrita em [contracts/README.md](contracts/README.md#junção-com-a-spec-031-pr-168); `linkPreview` fora da lista fechada; quem entrar depois sobe a versão e refaz o `down_revision` |
| 033 | A busca precisa procurar o texto sem marcação | Importa `strip_markdown` no índice |
| 034 | Mesmo arquivo de contrato (`ConversationSummary`) na mesma etapa | Mudanças em esquemas diferentes; `git merge` da base e cabeçalho juntado |
| Todas | Arquivo único de OpenAPI e a versão | Merge com `git merge` da base; quem entrar depois sobe a versão de novo |

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/032-formatacao-e-previa-de-links/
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

Caminhos sobre a estrutura do `chat-api` da SPEC-022 e da SPEC-024.

```text
services/chat-api/
├── pyproject.toml                                  # + pillow
├── alembic/versions/20261210_chat032_previas_de_link.py   # novo: link_previews
├── src/chat_api/
│   ├── settings.py                                 # + CHAT_LINK_PREVIEW_*
│   ├── domain/
│   │   ├── markdown.py                             # novo: strip_markdown, first_link (T18)
│   │   ├── link_preview.py                         # novo: prévia, validade, conferências do envio, limpeza dos textos
│   │   └── outbound_address.py                     # novo: conferência de endereço, porta, esquema e servidores do SURA
│   ├── application/
│   │   ├── link_preview_service.py                 # novo: createLinkPreview, getLinkPreviewImage, limite de pedidos
│   │   ├── message_service.py                      # + linkPreviewId no envio
│   │   ├── conversation_queries.py                 # + MessagePreview.body com strip_markdown
│   │   ├── member_reconciliation.py                # + limpeza das prévias vencidas
│   │   └── ports/                                  # + LinkPreviewRepository, PageFetcher, ImageFetcher, ImageRecoder
│   ├── api/
│   │   ├── routes/link_previews.py                 # novo
│   │   └── schemas/messages.py                     # + linkPreview na mensagem, linkPreviewId no envio
│   └── infrastructure/
│       ├── postgres_link_preview_repository.py     # novo
│       └── link_preview/
│           ├── safe_network_backend.py             # novo: resolve e confere na abertura da conexão (R6)
│           ├── safe_fetcher.py                     # novo: cliente HTTP sem dados do colaborador, redirecionamentos, limites
│           ├── page_metadata_parser.py             # novo: html.parser (R7)
│           ├── pillow_image_recoder.py             # novo: confere e recodifica (R8)
│           └── image_memory_cache.py               # novo: 10 min, 32 MB
└── tests/
    ├── fixtures/markdown_cases.json                # novo: casos comuns com o aplicativo (R4)
    ├── unit/                                       # marcação, endereço, prévia, leitura, recodificação, envio
    ├── contract/                                   # operações novas, sendMessage, Message, MessagePreview, evento
    └── integration/                                # servidor HTTP local, rebinding, transação do envio, limpeza

apps/mobile/src/
├── services/chat/
│   └── chat-service*.js                            # + createLinkPreview, linkPreviewId no envio, imagem (API e mock)
├── features/chat/
│   ├── markdown/                                   # novo: parse, firstLink, plainText (R2)
│   ├── useLinkPreviewDraft.js                      # novo: prévia no campo de escrever (R14)
│   └── components/
│       ├── FormattedText/                          # novo: desenha os trechos com Text aninhados
│       ├── LinkPreviewCard/                        # novo: prévia no balão e no campo de escrever
│       ├── MessageBubble/                          # + FormattedText e LinkPreviewCard
│       └── Composer/                               # + barra de formatação e prévia antes do envio
└── app/chat/[id]/index.jsx                         # sem rota nova
```

**Decisão de estrutura**: a marcação é regra pura do domínio (`domain/markdown.py`), sem banco nem HTTP, para as outras specs importarem. A conferência de endereço também é pura (`domain/outbound_address.py`), testável sem rede. A busca fica na infraestrutura, atrás das portas `PageFetcher` e `ImageFetcher`, com o *backend* de rede que confere o endereço na abertura da conexão. O caso de uso da prévia (`link_preview_service`) é separado do envio; o envio só chama o repositório para ligar a prévia na mesma transação. No aplicativo, o leitor de marcação não conhece componentes, e os componentes só desenham o que ele devolve.

### Ordem de implementação sugerida

1. Trazer de novo a base (024 e `dev`) e conferir os testes do `chat-api` e do aplicativo.
2. Base: `domain/markdown.py` e o arquivo de casos; `MessagePreview.body` sem marcação; o leitor do aplicativo contra os mesmos casos.
3. História 1: balão formatado, botões de formatação, testes de segurança da exibição.
4. Base da história 2: migração, configuração, conferência de endereço, busca segura, leitura da página, recodificação, repositório.
5. História 2: `createLinkPreview`, `getLinkPreviewImage`, `linkPreviewId` no envio, `Message.linkPreview`, limpeza; o mock de cliente sai junto, para o aplicativo andar em paralelo.
6. Aplicativo da história 2, pelos frames da spec.
7. Depois do merge do #168: `linkPreviewId` em `EditMessageInput` (contrato antes do código), a regra da edição e os testes da mensagem excluída.
8. Medição do SC-003 no ambiente local, com o resultado no PR.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| Dependência nova no `chat-api`: Pillow (princípio IX) | A T19 manda recodificar a imagem da prévia, e conferir o tipo pelo conteúdo e limitar os pixels antes de abrir exige uma biblioteca de imagem. O `files-api` já usa o Pillow, na mesma faixa de versão, então o time já mantém essa dependência ([pesquisa, R8](research.md#r8-a-imagem-passa-pelo-chat-api)) | Repassar a imagem sem recodificar: entregaria ao aparelho bytes de terceiros sem conferência, com metadados. Pedir a recodificação ao Serviço de Arquivos: o Arquivos não tem essa operação e não deve ganhar finalidade nova (T19) |
