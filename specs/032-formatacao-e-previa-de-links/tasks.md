---

description: "Lista de tarefas da SPEC-032 — Formatação em markdown e prévia de links"
---

# Tarefas: Formatação em markdown e prévia de links

**Entrada**: documentos de desenho em `specs/032-formatacao-e-previa-de-links/`

**Tarefa no Suricato**: SPEC-032. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md), o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e o [ADR-051 — Prévia de links no Chat](../../docs/02-arquitetura/adrs/ADR-051-previa-de-links-no-chat.md).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado, indicada entre parênteses (por exemplo, "cenário 2.3"), e os casos de borda também. O SC-003 tem verificação manual medida (T085), com o resultado na descrição do PR. A conferência de cada tela com o Figma também vai na descrição do PR.

**Organização**: as tarefas são agrupadas por história de usuário. A história 1 (P1) não depende da história 2 (P3) e pode ir para homologação sozinha. A Fase 5 junta esta spec com a SPEC-031 e espera o merge do #168.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1, US2)

## Convenções de caminho

- **Chat**: código em `services/chat-api/src/chat_api/`; testes em `services/chat-api/tests/{unit,contract,integration}/`. A estrutura é a da SPEC-022 e da SPEC-024.
- **Aplicativo**: `apps/mobile/src/`.
- Rode tudo a partir da raiz do repositório.

## Dependências externas a esta lista

- **SPEC-024** (PR #161): o envio, a mensagem, o tempo real e a regra de interação do ADR-043. Está empilhada nesta branch (ADR-039, item 3): as tarefas não esperam o merge dela, mas começam por T001, e o PR fica em rascunho até esse merge.
- **SPEC-031** (PR #168): dona de `Message`, `SendMessageInput`, `EditMessageInput`, da lista fechada da mensagem excluída e do `message.updated`. Só a Fase 5 espera o merge dela; a branch da 031 **não** é trazida para cá antes disso.
- **SPEC-028 e SPEC-030**: o push e o trecho citado sem marcação do cenário 1.7 são testados nelas, com `strip_markdown` desta spec.
- **Frames do Chat no Figma** (UX/UI): CHAT 32.01 a 32.09, ligados na tabela de telas da spec. Os dois pontos sem frame foram decididos na **DEC-101** (2026-12-11; [plano, Pendências](plan.md#pendências-de-tela-e-escopo)), aplicada em T045, T046, T068 e T069.

---

## Fase 1: Preparação (infraestrutura compartilhada)

**Objetivo**: a branch tem a base atual, o contrato aplicado e a configuração da prévia.

- [ ] T001 Trazer de novo a `feat/SPEC-024-mensagens-em-tempo-real` e a `dev` para esta branch, com merge, e conferir que os testes do `chat-api` e do aplicativo passam (`python -m pytest services/chat-api`, `npm --prefix apps/mobile run test`)
- [x] T002 Aplicar ao Contrato OpenAPI de Chat o que [contracts/README.md](contracts/README.md) descreve (cabeçalho, versão `0.3.0`, `ADR-051`, `createLinkPreview` e `getLinkPreviewImage` com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`, `LinkPreview`, `LinkPreviewInput`, `LinkPreviewResult`, `LinkPreviewId`, `LinkPreviewNotFound`, `Message.linkPreview`, `SendMessageInput.linkPreviewId` e as descrições de `sendMessage`, `Message.body` e `MessagePreview.body`), em docs/04-contratos/openapi/chat.openapi.yaml
- [x] T003 Validar o contrato com `npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml` e conferir que a referência `../openapi/chat.openapi.yaml#/components/schemas/Message` do contrato WebSocket continua resolvendo, em docs/04-contratos/websocket/chat.asyncapi.yaml
- [x] T004 [P] Acrescentar `pillow>=12.0.0,<13.0.0` às dependências, na mesma faixa do `files-api`, em services/chat-api/pyproject.toml
- [x] T005 [P] Acrescentar a `ChatSettings` as variáveis de [data-model.md, Configuração nova](data-model.md#configuração-nova-do-chat-api), com os padrões de lá; `CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS` preenchida fora de `local` e `test` faz a carga recusar, como o `SERVICE_CLIENT_SECRET` (N14), em services/chat-api/src/chat_api/settings.py
- [x] T006 [P] Teste da configuração: padrões, leitura das variáveis e recusa de `CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS` em `homolog` e `prod`, em services/chat-api/tests/unit/test_link_preview_settings.py
- [x] T007 [P] Documentar as variáveis novas em .env.example e infra/compose/.env.example, e passar `CHAT_LINK_PREVIEW_BLOCKED_HOSTS` (com `localhost` e o nome do gateway local) ao `chat-api` em infra/compose/docker-compose.yml
- [x] T008 Acrescentar `createLinkPreview` (`post /chat/link-previews`, `{200, 400, 401, 403, 409, 503}`) e `getLinkPreviewImage` (`get /chat/link-previews/{linkPreviewId}/image`, `{200, 401, 403, 404, 503}`) a `EXPECTED`, em services/chat-api/tests/contract/test_contract_coverage.py (o teste falha até as rotas de T060 existirem)

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: o dialeto do MVP, a mesma regra no servidor e no aplicativo, e o arquivo de casos comum ([pesquisa, R2 a R4](research.md#r2-o-aplicativo-desenha-a-marcação-com-um-leitor-próprio)).

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar

- [x] T009 Escrever o arquivo de casos do dialeto, com, para cada caso, `input`, `plainText` (o esperado de `strip_markdown`), `firstLink` e `segments` (os trechos esperados do leitor do aplicativo): cada um dos seis formatos; lista com `- `, `* `, `1. ` e `1) `; link `http`, `https`, `www.` e `[texto](https://…)`; pontuação no fim do link; dois links (só o primeiro em `firstLink`); link dentro de código (não conta); `javascript:`, `data:` e `ftp:` (não viram link); `<script>` e HTML; título `#`, citação `>`, tabela e imagem `![...](...)` (ficam como escritos); marcação que não fecha; "5 * 3"; `nome_do_arquivo`; `\*` escapado; bloco de código com marcação dentro; lista aninhada; link acima de 2.048 caracteres; texto vazio de marcação. Em services/chat-api/tests/fixtures/markdown_cases.json
- [x] T010 [P] Teste unitário de `strip_markdown` e `first_link` contra todos os casos de T009, mais: as duas funções exportadas pelo módulo (`__all__`), para as specs 028, 030 e 033; nenhuma exceção num corpo de 2.000 textos aleatórios montados com os símbolos do dialeto (cenário 1.5); quebras de linha preservadas e sem corte. Em services/chat-api/tests/unit/test_markdown.py
- [x] T011 [P] Teste do leitor do aplicativo contra os mesmos casos de T009, lidos pelo caminho relativo `../../../../../../../services/chat-api/tests/fixtures/markdown_cases.json` (sete níveis acima de `__tests__`, na raiz do repositório): `parse` (trechos), `plainText` e `firstLink`, mais o corpo aleatório sem exceção. Em apps/mobile/src/features/chat/markdown/__tests__/markdown.test.js
- [x] T012 Implementar `strip_markdown(text: str) -> str` e `first_link(text: str) -> str | None`, puras e sem dependência, com o dialeto de [pesquisa, R2](research.md#r2-o-aplicativo-desenha-a-marcação-com-um-leitor-próprio) e as regras de [R3](research.md#r3-strip_markdown-e-first_link-no-domínio-do-chat), em services/chat-api/src/chat_api/domain/markdown.py
- [x] T013 Implementar o leitor do aplicativo: `parse(text)` (blocos e trechos), `plainText(text)` e `firstLink(text)`, com o mesmo dialeto, só `http` e `https` como link, sem dependência, em apps/mobile/src/features/chat/markdown/index.js

**Ponto de controle**: T010 e T011 verdes com o mesmo arquivo de casos.

---

## Fase 3: História de usuário 1 - Formatar o texto da mensagem (Prioridade: P1) 🎯 MVP

**Objetivo**: os participantes veem negrito, itálico, tachado, código, listas e links formatados; o campo de escrever tem os botões; a lista de conversas mostra o texto sem símbolos.

**Teste independente**: enviar uma mensagem com cada formato e conferir que aparece formatada em outro aparelho ([quickstart.md](quickstart.md), cenários 1 a 7).

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

> **NOTA: escreva estes testes PRIMEIRO e confira que FALHAM antes da implementação**

- [ ] T014 [P] [US1] Teste do balão: negrito, itálico, tachado e código desenhados sem os símbolos (cenário 1.1, SC-001); itens de lista com marcador e numerados (cenário 1.2); título, tabela e citação como foram escritos (cenário 1.4); marcação que não fecha e "5 * 3" como foram escritos (cenário 1.5, casos de borda); `accessibilityLabel` com o texto sem símbolos. Em apps/mobile/src/features/chat/__tests__/formatted-message.test.js
- [ ] T015 [P] [US1] Teste do link no balão: endereço `https`, `www.` e `[texto](https://…)` aparecem como link, e o toque chama `WebBrowser.openBrowserAsync` com o endereço (cenário 1.3); toque em texto que não é link não chama nada. Em apps/mobile/src/features/chat/__tests__/formatted-message-links.test.js
- [ ] T016 [P] [US1] Teste de segurança da exibição: `<script>alert(1)</script>`, `[clique](javascript:alert(1))`, `data:text/html,...` e `<img onerror=...>` aparecem como texto e nenhum vira link nem chama o navegador; e uma verificação estática de que nenhum arquivo de apps/mobile/src/features/chat/ importa `react-native-webview` nem usa `dangerouslySetInnerHTML` (cenário 1.6, FR-003, SC-002). Em apps/mobile/src/features/chat/__tests__/formatted-message-security.test.js
- [ ] T017 [P] [US1] Teste dos botões de formatação: com texto selecionado, cada botão aplica `**`, `_`, `~~`, `` ` ``, `- ` por linha e `[seleção](https://)`, e o texto final é o mesmo da marcação digitada (FR-001a, CHAT 32.02 e 32.03). Em apps/mobile/src/features/chat/markdown/__tests__/apply-format.test.js e apps/mobile/src/features/chat/__tests__/composer-formatting.test.js
- [x] T018 [P] [US1] Teste de contrato: `listConversations` e `getConversation` devolvem `lastMessage.body` sem os símbolos da marcação, conferido contra o esquema `MessagePreview` (cenário 1.7). Em services/chat-api/tests/contract/test_message_preview_markdown_contract.py
- [x] T019 [P] [US1] Teste unitário da prévia da última mensagem: a limpeza vem antes do corte de 200 pontos de código, então um `**` no ponto do corte não aparece (cenário 1.7). Em services/chat-api/tests/unit/test_message_preview_markdown.py
- [x] T020 [P] [US1] Teste da lista de conversas no aplicativo: a linha mostra `lastMessage.body` como veio do servidor (já sem marcação) e, no mock, o texto vem sem os símbolos (cenário 1.7, CHAT 32.04). Em apps/mobile/src/features/chat/__tests__/conversation-list-markdown.test.js

### Implementação da história de usuário 1

- [ ] T021 [US1] Abrir pelo MCP do Figma os frames CHAT 32.01, 32.02, 32.03 e 32.04 antes do código e anotar os estados, os textos e os componentes do Design System citados na spec (`Chat / Campo de escrever`, `Chat / Linha de conversa`, ícones `ic/…`); o que o frame não desenha vira pedido à UX/UI (item 3 de "Como agir" do AGENTS.md), sem preencher por escolha própria
- [x] T022 [US1] Montar `MessagePreview.body` com `preview_body(strip_markdown(body))` (data-model.md, `MessagePreview.body`), em services/chat-api/src/chat_api/application/conversation_queries.py
- [x] T023 [US1] Rodar os testes da SPEC-024 que comparam `lastMessage.body` e ajustar os que esperavam a marcação, sem mudar o que eles conferem além disso, em services/chat-api/tests/
- [ ] T024 [P] [US1] Criar o componente que desenha os trechos de `parse` com `Text` aninhados (negrito, itálico, tachado, código com fonte monoespaçada, listas, links tocáveis que abrem por `WebBrowser.openBrowserAsync` só com `http` e `https`), com os estilos do tema e sem propriedade visual copiada do Figma, em apps/mobile/src/features/chat/components/FormattedText/index.jsx
- [ ] T025 [US1] Trocar o texto simples do balão por `FormattedText` e o `accessibilityLabel` por `plainText`, em apps/mobile/src/features/chat/components/MessageBubble/index.jsx
- [x] T026 [P] [US1] Implementar a aplicação dos formatos ao texto selecionado (`applyFormat(text, selection, format)`, devolvendo o texto e a seleção novos), em apps/mobile/src/features/chat/markdown/apply-format.js
- [ ] T027 [US1] Acrescentar a barra de formatação ao campo de escrever, com os seis botões, a seleção controlada e o comportamento do frame CHAT 32.02, em apps/mobile/src/features/chat/components/Composer/index.jsx
- [x] T028 [P] [US1] Fazer o mock do Chat devolver `lastMessage.body` sem marcação, com `plainText`, como o servidor, e incluir mensagens de exemplo com os seis formatos, em apps/mobile/src/services/chat/chat-service.mock.js
- [ ] T029 [US1] Conferir as telas prontas contra os frames CHAT 32.01 a 32.04 pelo MCP do Figma, tela por tela, e registrar o resultado na descrição do PR; divergência com regra ou contrato vai no PR como pedido à UX/UI
- [ ] T086 [US1] Montar a prévia da mensagem que chega em tempo real com `plainText(message.body)` antes do corte de 200, em `previewFromMessage` de apps/mobile/src/features/chat/useConversationPages.js, com teste (cenário 1.7: a lista não pode mostrar os símbolos até recarregar). Acrescentada pela Tech Lead em 2026-12-14 (lacuna achada na Fase 3).
- [ ] T030 [US1] Registrar na descrição do PR que o push sem marcação (SPEC-028) e o trecho citado sem marcação (SPEC-030), do cenário 1.7, usam `from chat_api.domain.markdown import strip_markdown` e são testados nessas specs; e que a busca (SPEC-033) indexa o texto pela mesma função (caso de borda)

**Ponto de controle**: história 1 testável sozinha ([quickstart.md](quickstart.md), cenários 1 a 7).

---

## Fase 4: História de usuário 2 - Prévia automática de links (Prioridade: P3)

**Objetivo**: a prévia do primeiro link, buscada só pelo servidor com as proteções do ADR-051, aparece antes do envio, pode ser removida e chega aos participantes; a falha nunca impede o envio.

**Teste independente**: enviar um link de página pública e conferir a prévia; enviar um link para um endereço interno e conferir que não há prévia ([quickstart.md](quickstart.md), cenários 8 a 14).

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

> **NOTA: escreva estes testes PRIMEIRO e confira que FALHAM antes da implementação**

- [ ] T031 [P] [US2] Teste unitário da conferência de endereço: recusa `10/8`, `172.16/12`, `192.168/16`, `127/8`, `0.0.0.0`, `169.254.169.254`, `100.64/10`, `224/4`, `::1`, `fc00::/7`, `fe80::/10`, `::ffff:10.0.0.1`, nome que resolve para um endereço público e um privado, porta diferente de 80 e 443, esquema diferente de `http` e `https`, os domínios de `CHAT_LINK_PREVIEW_BLOCKED_HOSTS` com subdomínios e os servidores das URLs-base da configuração; aceita um endereço global (cenários 2.3 e 2.5, SC-004). Em services/chat-api/tests/unit/test_outbound_address.py
- [ ] T032 [P] [US2] Teste unitário da busca segura com transporte simulado: nenhum `Cookie`, `Authorization`, `Referer` nem cabeçalho de correlação na saída, `User-Agent` fixo, `trust_env` desligado (cenário 2.5, FR-007); até 3 redirecionamentos e o quarto vira `unavailable`; redirecionamento para endereço bloqueado vira `unavailable` sem conectar (cenário 2.3, caso de borda do link encurtado); leitura para em 512 KB; tipo diferente de HTML vira `unavailable`; tempo esgotado vira `unavailable` (cenário 2.2). Em services/chat-api/tests/unit/test_safe_fetcher.py
- [ ] T033 [P] [US2] Teste unitário da leitura da página: ordem `og:*`, `twitter:*`, `<title>` e `meta description`; imagem relativa resolvida contra o endereço final e só `http` e `https`; entidades decodificadas, controles e caracteres de direção removidos, cortes em 200, 300 e 100; codificação do cabeçalho, do `meta charset` e UTF-8 com substituição; página sem os três dados sem prévia (cenários 2.1 e 2.2). Em services/chat-api/tests/unit/test_page_metadata_parser.py
- [ ] T034 [P] [US2] Teste unitário da recodificação: JPEG, PNG com transparência, GIF animado (primeiro quadro) e WebP viram JPEG de até 800 pixels no maior lado, sem EXIF; SVG, HTML com extensão de imagem e imagem acima de 40 milhões de pixels são recusados (cenário 2.1, R8). Em services/chat-api/tests/unit/test_image_recoder.py
- [ ] T035 [P] [US2] Teste unitário das regras da prévia no domínio: a prévia só liga ao envio se for de quem envia, `ready`, não vencida, não usada e do primeiro link do texto (cenários 2.4 e 2.6); validade de `CHAT_LINK_PREVIEW_TTL_SECONDS`; decisão do limite de pedidos. Em services/chat-api/tests/unit/test_link_preview_rules.py
- [ ] T036 [P] [US2] Teste unitário do caso de uso da prévia com portas simuladas: endereço bloqueado responde `unavailable` sem chamar a busca (cenário 2.3); prévia desligada responde `unavailable` sem buscar; acima de 20 pedidos por minuto responde `unavailable` sem buscar; o log `chat_link_preview_fetch` tem resultado, categoria e duração e não tem o endereço, o título nem a descrição (R13). Em services/chat-api/tests/unit/test_link_preview_service.py
- [ ] T037 [P] [US2] Teste de contrato de `createLinkPreview`: 200 com `ready` (com `preview` e `expiresAt`) e com `unavailable` (sem `preview`); 400 `VALIDATION_ERROR` no campo `url` para esquema `ftp`, sem servidor e acima de 2.048; 400 para campo desconhecido; 409 para colaborador não ativo; tudo conferido contra o contrato. Em services/chat-api/tests/contract/test_link_preview_contract.py
- [ ] T038 [P] [US2] Teste de contrato de `getLinkPreviewImage`: 200 `image/jpeg` com `Cache-Control: private, max-age=600` e `X-Content-Type-Options: nosniff`; 404 `LINK_PREVIEW_NOT_FOUND` com o corpo de erro do contrato. Em services/chat-api/tests/contract/test_link_preview_image_contract.py
- [ ] T039 [P] [US2] Teste de contrato do envio com prévia: `sendMessage` com `linkPreviewId` válido devolve `Message.linkPreview` conforme o esquema `LinkPreview`; sem `linkPreviewId`, sem `linkPreview` (cenário 2.4); `linkPreviewId` fora do formato UUID responde 400 no campo `linkPreviewId`; `listConversationMessages` devolve a prévia; o evento `message.created` com a prévia valida contra o Contrato WebSocket do Chat (cenário 2.1). Em services/chat-api/tests/contract/test_messages_contract.py e services/chat-api/tests/contract/test_realtime_events_contract.py
- [ ] T040 [P] [US2] Teste de integração da busca contra um servidor HTTP local liberado por `CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS`: página com os dados vira `ready` em menos de 2,5 segundos (cenário 2.1); página lenta, sem dados, com erro 500 e grande demais viram `unavailable` (cenário 2.2); redirecionamento para `127.0.0.1` fora da lista liberada vira `unavailable` (cenário 2.3); o servidor local registra os cabeçalhos recebidos e eles não têm cookie, `Authorization`, `Referer` nem dado do colaborador (cenário 2.5). Em services/chat-api/tests/integration/test_link_preview_fetch.py
- [ ] T041 [P] [US2] Teste de integração contra *DNS rebinding*: um resolvedor de teste devolve um endereço público na primeira consulta e `127.0.0.1` na segunda, e nenhuma conexão chega ao endereço interno, porque a conferência acontece na abertura da conexão (cenário 2.3, SC-004). Em services/chat-api/tests/integration/test_link_preview_rebinding.py
- [ ] T042 [P] [US2] Teste de integração do envio com prévia: a prévia liga na transação da mensagem; um segundo envio com o mesmo `id` sai sem prévia; o `id` de outra pessoa sai sem prévia; a prévia vencida sai sem prévia; a prévia do segundo link do texto sai sem prévia (cenário 2.6); a repetição com o mesmo `clientMessageId` devolve a mensagem como foi gravada; nenhuma dessas recusas impede o envio (FR-006). Em services/chat-api/tests/integration/test_link_preview_send.py
- [ ] T043 [P] [US2] Teste de integração de quem vê a imagem: a prévia pendente só para quem pediu; a da mensagem para o participante que entrou até o envio; 404 para quem entrou depois, para não participante e para quem saiu (DEC-017 q3); a imagem recodificada vem do servidor local, e o segundo pedido sai da memória sem nova busca. Em services/chat-api/tests/integration/test_link_preview_image_access.py
- [ ] T044 [P] [US2] Teste de integração da limpeza: a rotina `chat-member-reconciliation` apaga as prévias vencidas sem mensagem e mantém as ligadas; apagar a mensagem apaga a prévia (`ON DELETE CASCADE`); as restrições de `link_previews` recusam `unavailable` com dados e duas prévias na mesma mensagem. Em services/chat-api/tests/integration/test_link_preview_cleanup.py
- [ ] T045 [P] [US2] Teste da prévia no campo de escrever: um link chama `createLinkPreview` 600 ms depois da última tecla e mostra "carregando" (CHAT 32.05); com `ready`, a prévia aparece com a opção de remover (CHAT 32.06); com `unavailable`, só o link, sem erro (CHAT 32.08, cenário 2.2); sem conexão, nenhum pedido (CHAT 32.09); com dois links, só o primeiro é pedido (cenário 2.6); removida, o envio sai sem `linkPreviewId` e a prévia do mesmo link não volta (cenário 2.4); o toque em enviar durante "carregando" envia na hora, sem `linkPreviewId`, e a resposta que chega depois não volta ao campo (DEC-101 q1, N16); a prévia que vence em menos de 60 segundos é pedida de novo no toque em enviar (N15). Em apps/mobile/src/features/chat/__tests__/composer-link-preview.test.js
- [ ] T046 [P] [US2] Teste da prévia no balão: `Message.linkPreview` com título, descrição, nome do site e imagem (CHAT 32.07, cenário 2.1); sem `hasImage`, o mesmo cartão sem a área da imagem, com título, descrição e nome do site; imagem com 404, o cartão continua sem a área da imagem (DEC-101 q2); a imagem de uma mensagem que chegou pelo tempo real só é pedida depois de interação do colaborador (N10, ADR-043, item 4). Em apps/mobile/src/features/chat/__tests__/message-link-preview.test.js
- [ ] T047 [P] [US2] Teste de que o aparelho nunca busca o site: com `fetch` espionado, nenhuma chamada sai para o endereço do link nem para a imagem na origem, só para o `chat-api` (cenário 2.5, ADR-051, item 1). Em apps/mobile/src/features/chat/__tests__/link-preview-no-device-fetch.test.js

### Implementação da história de usuário 2

- [ ] T048 [US2] Abrir pelo MCP do Figma os frames CHAT 32.05, 32.06, 32.07, 32.08 e 32.09 antes do código e anotar os estados e os textos; o toque em enviar durante "carregando" e a prévia sem imagem seguem a DEC-101 ([plano, Pendências](plan.md#pendências-de-tela-e-escopo)), e o que mais o frame não desenhar vira pedido à UX/UI (item 3 de "Como agir" do AGENTS.md)
- [ ] T049 [US2] Criar a migração `20261210_chat032_previas_de_link`, com `down_revision` igual à `chat002`, e a tabela `link_previews` com `link_previews.id`, `link_previews.requested_by_user_id`, `link_previews.url`, `link_previews.status`, `link_previews.title`, `link_previews.description`, `link_previews.site_name`, `link_previews.image_source_url`, `link_previews.created_at`, `link_previews.expires_at` e `link_previews.message_id`, com as restrições e os índices de data-model.md, e o modelo SQLAlchemy em services/chat-api/src/chat_api/infrastructure/database/models.py, em services/chat-api/alembic/versions/20261210_chat032_previas_de_link.py
- [ ] T050 [P] [US2] Implementar a conferência de endereço (esquema, porta, endereço global em todos os resultados da resolução, IPv4 dentro de IPv6, `100.64/10`, domínios bloqueados e servidores das URLs-base, nomes liberados para teste) sem rede, em services/chat-api/src/chat_api/domain/outbound_address.py
- [ ] T051 [P] [US2] Implementar a prévia no domínio: o resultado `ready` ou `unavailable` com a categoria só para o log; as conferências da ligação ao envio; a validade; a limpeza dos textos (data-model.md, `link_previews.title`, `link_previews.description` e `link_previews.site_name`), em services/chat-api/src/chat_api/domain/link_preview.py
- [ ] T052 [US2] Declarar as portas `LinkPreviewRepository`, `PageFetcher`, `ImageFetcher` e `ImageRecoder`, em services/chat-api/src/chat_api/application/ports/link_preview.py
- [ ] T053 [P] [US2] Implementar a busca segura: o *backend* de rede do `httpcore` que resolve, confere com T050 e conecta ao endereço conferido, mantendo o nome no `Host` e no SNI; o cliente `httpx` sem cookies, sem `trust_env`, com os cabeçalhos fixos, redirecionamentos à mão com nova conferência, tempo total e tamanho máximo ([pesquisa, R6](research.md#r6-proteções-da-busca)), em services/chat-api/src/chat_api/infrastructure/link_preview/safe_network_backend.py e services/chat-api/src/chat_api/infrastructure/link_preview/safe_fetcher.py
- [ ] T054 [P] [US2] Implementar a leitura da página com o `html.parser` até o fim do `<head>` ([pesquisa, R7](research.md#r7-dados-da-página)), em services/chat-api/src/chat_api/infrastructure/link_preview/page_metadata_parser.py
- [ ] T055 [P] [US2] Implementar a recodificação com o Pillow (tipo pelo conteúdo, limite de pixels antes de abrir, orientação, 800 pixels, fundo branco, JPEG 80, sem metadados) e o cache em memória de 10 minutos e 32 MB por `link_previews.id`, em services/chat-api/src/chat_api/infrastructure/link_preview/pillow_image_recoder.py e services/chat-api/src/chat_api/infrastructure/link_preview/image_memory_cache.py
- [ ] T056 [US2] Implementar o repositório: inclusão do pedido, contagem por `link_previews.requested_by_user_id` no último minuto, ligação ao envio pelo `UPDATE` condicional de data-model.md, leitura da prévia de uma lista de mensagens, leitura para a imagem com a conferência de quem vê, e a limpeza das vencidas sem `link_previews.message_id`, em services/chat-api/src/chat_api/infrastructure/postgres_link_preview_repository.py
- [ ] T057 [US2] Implementar o caso de uso: `createLinkPreview` (ativo no Chat, prévia desligada, limite, conferência, busca, leitura, gravação, log `chat_link_preview_fetch` sem o endereço) e `getLinkPreviewImage` (quem vê, cache, busca, recodificação, 404 único), em services/chat-api/src/chat_api/application/link_preview_service.py
- [ ] T058 [US2] Ligar a prévia no envio: `MessageView` ganha a prévia ligada (ou nenhuma), lida com a mensagem no envio, na listagem e no `_load` da distribuição; `linkPreviewId` opcional, ligação na mesma transação depois do `INSERT` da mensagem, sem erro quando não liga, e a repetição pelo `clientMessageId` sem olhar `linkPreviewId`, em services/chat-api/src/chat_api/application/message_service.py
- [ ] T059 [US2] Acrescentar `linkPreviewId` ao esquema de entrada do envio e `linkPreview` (data-model.md, `Message.linkPreview`: `id`, `url`, `title`, `description`, `siteName`, `hasImage`) à montagem da mensagem usada pelo envio, pela listagem e pelo `message.created`, em services/chat-api/src/chat_api/api/schemas/messages.py e services/chat-api/src/chat_api/application/message_fanout.py
- [ ] T060 [US2] Criar as rotas `POST /chat/link-previews` e `GET /chat/link-previews/{linkPreviewId}/image`, com os cabeçalhos da imagem e as respostas de erro do contrato, e registrá-las no aplicativo FastAPI, em services/chat-api/src/chat_api/api/routes/link_previews.py e services/chat-api/src/chat_api/main.py
- [ ] T061 [US2] Acrescentar a limpeza das prévias vencidas à rotina `chat-member-reconciliation`, em services/chat-api/src/chat_api/application/member_reconciliation.py
- [ ] T062 [P] [US2] Acrescentar ao cliente do Chat `createLinkPreview`, `linkPreviewId` em `sendMessage` e a carga da imagem da prévia (cabeçalho `Authorization` no `expo-image` nativo, `cachePolicy: memory`; no web, busca autenticada e `URL.createObjectURL`, liberado ao sair da tela), em apps/mobile/src/services/chat/chat-service.api.js e apps/mobile/src/services/chat/chat-service.js
- [ ] T063 [P] [US2] Acrescentar ao mock do Chat `createLinkPreview` (`ready` para `exemplo.com.br`, `unavailable` para os demais), a prévia nas mensagens enviadas com `linkPreviewId` e uma imagem de exemplo local, em apps/mobile/src/services/chat/chat-service.mock.js
- [ ] T064 [US2] Implementar o gancho da prévia no campo de escrever: primeiro link por `firstLink`, espera de 600 ms, sem pedido sem conexão, descarte das respostas de um link antigo, remoção pelo autor, novo pedido no envio quando a prévia vence em menos de 60 segundos, em apps/mobile/src/features/chat/useLinkPreviewDraft.js
- [ ] T065 [P] [US2] Criar o cartão da prévia, nas variantes do campo de escrever (com "remover") e do balão, pelos frames CHAT 32.05 a 32.08, em apps/mobile/src/features/chat/components/LinkPreviewCard/index.jsx
- [ ] T066 [US2] Mostrar no campo de escrever "carregando", a prévia com "remover" e só o link quando indisponível, e enviar com `linkPreviewId` só da prévia pronta e não removida, em apps/mobile/src/features/chat/components/Composer/index.jsx
- [ ] T067 [US2] Mostrar a prévia no balão quando há `linkPreview`, pedindo a imagem só com interação recente para mensagens que chegaram pelo tempo real (pela regra de apps/mobile/src/services/chat/realtime/user-activity.js), em apps/mobile/src/features/chat/components/MessageBubble/index.jsx
- [ ] T068 [US2] Toque em enviar enquanto a prévia carrega (**DEC-101 q1**, [plano, Pendências](plan.md#pendências-de-tela-e-escopo)): a mensagem sai na hora, só com o link, sem `linkPreviewId`, e a resposta do pedido em andamento é descartada, sem cancelar o pedido (N16). Em apps/mobile/src/features/chat/components/Composer/index.jsx e apps/mobile/src/features/chat/useLinkPreviewDraft.js
- [ ] T069 [US2] Prévia sem imagem (**DEC-101 q2**): sem `hasImage` ou com a imagem que não carrega, o cartão dos CHAT 32.06 e 32.07 sem a área da imagem, com título, descrição e nome do site. Em apps/mobile/src/features/chat/components/LinkPreviewCard/index.jsx
- [ ] T070 [US2] Conferir as telas prontas contra os frames CHAT 32.05 a 32.09 pelo MCP do Figma, tela por tela, e registrar o resultado na descrição do PR

**Ponto de controle**: história 2 testável sozinha, com a história 1 pronta ou não ([quickstart.md](quickstart.md), cenários 8 a 14).

---

## Fase 5: Junção com a SPEC-031 (espera o merge do #168)

**Objetivo**: a prévia e a formatação valem na mensagem editada, e a prévia some da mensagem excluída ([pesquisa, R10](research.md#r10-edição-e-exclusão-spec-031)). Todas as tarefas desta fase esperam o merge do #168 e a `dev` trazida para esta branch.

- [ ] T071 [US2] Trazer a `dev` com a SPEC-031 e resolver a junção dos esquemas conforme [contracts/README.md, Junção com a SPEC-031](contracts/README.md#junção-com-a-spec-031-pr-168) (propriedades somadas, `required` da 031, descrições juntadas, versão seguinte, cabeçalho juntado) e o `down_revision` da migração de T049 (T3), em docs/04-contratos/openapi/chat.openapi.yaml e services/chat-api/alembic/versions/20261210_chat032_previas_de_link.py. Espera o merge do #168
- [ ] T072 [US2] Acrescentar `linkPreviewId` (UUID, `nullable: true`, opcional) a `EditMessageInput` e a regra da edição na descrição de `editMessage`, antes do código, e validar com o Redocly, em docs/04-contratos/openapi/chat.openapi.yaml. Espera o merge do #168
- [ ] T073 [P] [US2] Teste da edição com prévia: ausente mantém a prévia com o mesmo primeiro link e a tira com outro link; `null` tira; um `id` válido troca; inválido tira; a formatação vale no texto novo; o `message.updated` leva a `Message` com a prévia nova (caso de borda "mensagem editada", N12). Em services/chat-api/tests/integration/test_link_preview_edit.py. Espera o merge do #168
- [ ] T074 [P] [US2] Teste da mensagem excluída: a resposta e o `message.updated` não têm `linkPreview` (lista fechada da SPEC-031), e `getLinkPreviewImage` responde 404 para ela. Em services/chat-api/tests/contract/test_link_preview_deleted_message_contract.py. Espera o merge do #168
- [ ] T075 [US2] Aplicar a regra da edição em `editMessage` da SPEC-031 (manter, tirar ou trocar a prévia, devolvendo a linha tirada para a limpeza), em services/chat-api/src/chat_api/application/message_change_service.py. Espera o merge do #168
- [ ] T076 [US2] Conferir que a montagem da mensagem excluída da SPEC-031 (`present_message` por lista fechada) deixa `linkPreview` de fora e que a conferência de quem vê a imagem recusa a mensagem com `deleted_at`, em services/chat-api/src/chat_api/api/schemas/messages.py e services/chat-api/src/chat_api/infrastructure/postgres_link_preview_repository.py. Espera o merge do #168
- [ ] T077 [US2] No modo de edição do campo de escrever, mostrar a prévia atual, pedir a prévia de um link novo e mandar `linkPreviewId` ausente, `null` ou o `id` novo pela regra N12, com teste em apps/mobile/src/features/chat/__tests__/composer-edit-link-preview.test.js, em apps/mobile/src/features/chat/components/Composer/index.jsx. Espera o merge do #168

---

## Fase 6: Acabamento e assuntos transversais

**Objetivo**: metas medidas, contrato sincronizado com o código e documentação técnica em dia.

- [ ] T078 Conferir nos logs do `chat-api` capturados nos testes de integração de T040 a T044 que nenhum endereço pedido, título, descrição, texto de mensagem ou token aparece (princípio IV, R13), com um teste que procura esses valores, em services/chat-api/tests/integration/test_link_preview_no_sensitive_data_in_logs.py
- [ ] T079 [P] Atualizar `x-sura-status` de `createLinkPreview` e `getLinkPreviewImage` para `IMPLEMENTADO`, em docs/04-contratos/openapi/chat.openapi.yaml
- [ ] T080 [P] Atualizar o README do `chat-api` com as variáveis `CHAT_LINK_PREVIEW_*`, a saída para a internet que o serviço passa a precisar e como rodar os testes da busca com o servidor local, sem regras de negócio, em services/chat-api/README.md
- [ ] T081 [P] Atualizar a documentação do aplicativo: formatação e prévia em docs/product-status.md, as operações novas em docs/api-contract.md e o mock em docs/mocks.md, em apps/mobile/docs/
- [ ] T082 [P] Rodar as verificações da área alterada: `python -m ruff check services/chat-api/src services/chat-api/tests`, `python -m pytest services/chat-api` e as do aplicativo em apps/mobile/AGENTS.md (`npm test`, `npm run lint`, `npx tsc --noEmit`)
- [ ] T083 Validar o [quickstart.md](quickstart.md) de ponta a ponta, cenários 1 a 14, e registrar o resultado na descrição do PR
- [ ] T084 Listar na descrição do PR os documentos que citam os arquivos alterados (AGENTS.md, "Documentos", item 6), as dependências com a SPEC-024, a SPEC-031, a SPEC-028, a SPEC-030 e a SPEC-033, a DEC-101 aplicada (T068, T069) e o que a infraestrutura na nuvem precisa (saída para a internet em 80 e 443, sem metadados da nuvem, `CHAT_LINK_PREVIEW_BLOCKED_HOSTS` por ambiente)
- [ ] T085 Medir no ambiente local o SC-003 (tempo entre o pedido e a prévia na tela, em pelo menos 10 páginas públicas que respondem) e registrar os números na descrição do PR

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: começa por T001. T002 e T003, antes de qualquer código (constituição, princípio II), foram feitas no planejamento, em 2026-12-10. T008 deixa o teste de cobertura vermelho até T060
- **Base (Fase 2)**: depende da Preparação; BLOQUEIA as duas histórias
- **História 1 (Fase 3)** e **História 2 (Fase 4)**: dependem da Base, não uma da outra
- **Junção com a SPEC-031 (Fase 5)**: depende da história 2 e do merge do #168
- **Acabamento (Fase 6)**: depende das histórias 1 e 2; a Fase 5 pode entrar depois, num PR que cite este

### Dependências entre histórias de usuário

- **História de usuário 1 (P1)**: começa depois da Base; não depende da história 2
- **História de usuário 2 (P3)**: começa depois da Base. T066 e T067 alteram arquivos que T025 e T027 alteram: no mesmo arquivo, faça depois da história 1, ou combine a ordem. O servidor da história 2 (T049 a T061) não toca arquivos da história 1, exceto `message_fanout.py`, que a história 1 não altera

### Dentro de cada história de usuário

- Os testes DEVEM ser escritos e FALHAR antes da implementação
- Domínio antes dos casos de uso, casos de uso antes das rotas
- Cliente e mock antes das telas
- Frames abertos pelo MCP do Figma antes do código da tela (T021, T048) e conferidos depois (T029, T070)

### Oportunidades de paralelismo

- Preparação: T004 a T007 em paralelo, depois de T001
- Base: T010 e T011 em paralelo, depois de T009; T012 e T013 em paralelo
- História 1: T014 a T020 em paralelo; T024 e T026 em paralelo; servidor (T022, T023) e aplicativo (T024 a T028) em duas frentes
- História 2: T031 a T047 em paralelo; T050, T051, T053, T054 e T055 em paralelo; servidor (T049 a T061) e aplicativo (T062 a T069) em duas frentes, sobre o contrato e o mock de T063
- Fase 5: T073 e T074 em paralelo
- Acabamento: T079 a T082 em paralelo

---

## Exemplo de paralelismo: história de usuário 2

```bash
# Rodar juntos os testes de segurança da busca:
Tarefa: "Conferência de endereço em services/chat-api/tests/unit/test_outbound_address.py"
Tarefa: "Busca segura em services/chat-api/tests/unit/test_safe_fetcher.py"
Tarefa: "DNS rebinding em services/chat-api/tests/integration/test_link_preview_rebinding.py"

# Duas frentes, servidor e aplicativo, sobre o contrato e o mock:
Tarefa: "Busca segura em services/chat-api/src/chat_api/infrastructure/link_preview/safe_fetcher.py"
Tarefa: "Gancho da prévia em apps/mobile/src/features/chat/useLinkPreviewDraft.js"
```

---

## Estratégia de implementação

### MVP primeiro (história 1)

1. Concluir a Fase 1 (o contrato já está aplicado)
2. Concluir a Fase 2: Base (CRÍTICO, bloqueia as duas histórias)
3. Concluir a Fase 3: história 1
4. **PARAR E VALIDAR**: cenários 1 a 7 do quickstart

### Entrega incremental

1. Preparação + Base → dialeto pronto nos dois lados
2. História 1 → testar → demonstrar (MVP)
3. História 2 → testar a segurança da busca → demonstrar
4. Acabamento → medir o SC-003 → PR pronto para revisão do QA
5. Depois do merge do #168: Fase 5, nesta branch se o PR ainda estiver aberto, ou num PR que cite este

## Observações

- Tarefas [P] = arquivos diferentes, sem dependências
- O rótulo [História] liga a tarefa à história de usuário, para rastreabilidade
- Confirme que os testes falham antes de implementar
- O commit de cada etapa é feito pelo gancho `sura.commit` (`/speckit-implement`)
- Não guarde nada do Chat no aparelho (DEC-017 q4): a imagem da prévia fica só na memória
- Nenhum endereço pedido vai a log (R13)
