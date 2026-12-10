# Pesquisa: Formatação em markdown e prévia de links

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

As decisões de produto estão na spec e na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): a decisão da PO de 2026-11-24 (os seis formatos), a de 2026-11-26 (botões e remover a prévia) e a DEC-017 q6 (prévia só no servidor). A decisão de mão única da prévia está no [ADR-051 — Prévia de links no Chat](../../docs/02-arquitetura/adrs/ADR-051-previa-de-links-no-chat.md), que deixa a este plano os valores das proteções, a forma de servir a imagem e o reaproveitamento da prévia. Aqui ficam as decisões técnicas, com as alternativas. Não restou nenhum `NEEDS CLARIFICATION`.

A spec cresce sobre a [SPEC-024 — Envio e recebimento de mensagens em tempo real](../024-mensagens-em-tempo-real/spec.md) (PR #161, sem merge), empilhada nesta branch, e usa a forma de `Message` da [SPEC-031 — Edição e exclusão de mensagens](../031-edicao-e-exclusao-de-mensagens/spec.md) (PR #168, sem merge), que é a dona de `Message`, `SendMessageInput`, `kind`, `deletion` e `message.updated` ([R12](#r12-convivência-com-a-spec-031-e-com-as-outras-specs-do-chat)).

## R1. A marcação é guardada como foi escrita

- **Decisão:** `body` continua sendo o texto como o colaborador escreveu, com a marcação. O servidor não converte para HTML, não guarda uma segunda versão formatada e não valida a marcação: só a regra de texto da SPEC-024 ([pesquisa da SPEC-024, R10](../024-mensagens-em-tempo-real/research.md#r10-validação-do-texto)) vale, e o limite de 4.000 caracteres conta os símbolos. Cada cliente desenha a formatação ([R2](#r2-o-aplicativo-desenha-a-marcação-com-um-leitor-próprio)), e o servidor tira a marcação onde precisa de texto simples ([R3](#r3-strip_markdown-e-first_link-no-domínio-do-chat)).
- **Motivo:** responde à premissa da spec ("a forma de guardar a formatação fica no `plan.md`"). Sem migração de dados, a mensagem antiga é lida igual, e a edição da SPEC-031 troca o mesmo campo. Texto como foi escrito é o que a marcação malformada exige (cenário 1.5): nada se perde.
- **Alternativas:** guardar HTML higienizado, recusado porque traz HTML para um app que não precisa e abre a porta para conteúdo executável (FR-003); guardar uma árvore em JSON, recusado porque obriga a migrar as mensagens da SPEC-024 e a reescrever a edição.

## R2. O aplicativo desenha a marcação com um leitor próprio

- **Dialeto do MVP** (decisão da PO de 2026-11-24). Uma linha nova é sempre quebra de linha, como num chat:

  | Formato | Marcação aceita | Regra |
  | --- | --- | --- |
  | Negrito | `**texto**` | Fecha na mesma linha; sem espaço logo depois da abertura nem logo antes do fechamento |
  | Itálico | `*texto*` ou `_texto_` | A mesma regra; `_` no meio de uma palavra (`nome_do_arquivo`) não formata |
  | Tachado | `~~texto~~` | A mesma regra |
  | Código | `` `texto` `` na linha; bloco entre linhas com ```` ``` ```` | Dentro do código, nenhuma outra marcação vale e nada vira link |
  | Lista | linha começando por `- ` ou `* ` (marcador) ou por número seguido de `. ` ou `) ` | Um nível só; até 3 espaços antes do marcador são aceitos |
  | Link | endereço começando por `http://`, `https://` ou `www.`; ou `[texto](https://…)` | Só `http` e `https`; `www.` vira `https://`. Pontuação no fim (`.,;:!?)` e aspas) fica fora do link. Até 2.048 caracteres |

  - `\` antes de um símbolo o mostra como texto (`\*`).
  - Marcação que não fecha aparece como foi escrita (caso de borda "5 * 3", cenário 1.5).
  - Títulos (`#`), tabelas, citação em bloco (`>`), imagens (`![...](...)`), HTML e listas aninhadas ficam fora: aparecem como foram escritos (FR-002, cenário 1.4).
- **Decisão:** o aplicativo tem um leitor próprio e pequeno, em `apps/mobile/src/features/chat/markdown/`, que transforma o texto numa lista de blocos (parágrafo, item de lista, bloco de código) e trechos (texto, negrito, itálico, tachado, código, link). O balão desenha os trechos com `Text` aninhados do React Native, sem `WebView` e sem HTML. O toque no link abre o navegador do sistema pelo `expo-web-browser`, já instalado, só para `http` e `https`.
- **Conteúdo executável (FR-003, cenário 1.6):** o `Text` do React Native não interpreta nada: `<script>`, `javascript:` e HTML aparecem como texto. `javascript:`, `data:` e qualquer esquema diferente de `http` e `https` não viram link, nem na forma `[texto](...)`.
- **Leitor de tela:** o `accessibilityLabel` do balão usa o texto sem marcação, tirado da mesma lista de trechos, para o leitor não ler os símbolos.
- **Motivo:** as bibliotecas de markdown para React Native desenham muito mais que os seis formatos (títulos, tabelas, imagens, às vezes HTML) e teriam de ser podadas, com risco de abrir de novo o que a PO deixou fora. Um leitor de cerca de 300 linhas, sem dependência, cabe no princípio IX e é testado inteiro pelos casos de [R4](#r4-um-arquivo-de-casos-para-o-servidor-e-o-aplicativo).
- **Alternativas:** `react-native-markdown-display` ou `marked` com higienização, recusados pelo motivo acima e por trazerem dependência nova; desenhar no servidor, recusado em [R1](#r1-a-marcação-é-guardada-como-foi-escrita).

## R3. `strip_markdown` e `first_link` no domínio do Chat

Decisão do Tech Lead T18 (mapa do Chat, seção 9), registrada no [plano](plan.md#decisões-do-tech-lead).

- **Decisão:** um módulo só, `services/chat-api/src/chat_api/domain/markdown.py`, sem banco, sem HTTP e sem dependência, com o mesmo dialeto de [R2](#r2-o-aplicativo-desenha-a-marcação-com-um-leitor-próprio):

  ```python
  def strip_markdown(text: str) -> str: ...
  def first_link(text: str) -> str | None: ...
  ```

  - `strip_markdown` devolve o texto sem os símbolos dos seis formatos: tira `**`, `*`, `_`, `~~`, as crases e as cercas do bloco de código que fecham; troca `[texto](endereço)` por `texto`; tira o marcador `- ` ou `* ` do começo do item e mantém o número da lista numerada; tira a `\` de escape. O que não é marcação do MVP e a marcação que não fecha ficam como foram escritos. Mantém as quebras de linha, não corta e não muda espaços: cortar (os 200 caracteres de `MessagePreview`) e juntar linhas (o push) é de quem chama. É pura e determinística.
  - `first_link` devolve o endereço do primeiro link do texto, na ordem em que aparece, já com `https://` no lugar de `www.`, ou `None`. Ignora o que está dentro de código. É a mesma regra com que o aplicativo escolhe o link da prévia (ADR-051, item 3; cenário 2.6).
- **Quem usa:** `MessagePreview.body` nesta spec (cenário 1.7); o push da SPEC-028, o trecho citado da SPEC-030 e o índice de busca da SPEC-033 importam `from chat_api.domain.markdown import strip_markdown`, sem uma segunda limpeza.
- **Alternativas:** uma função em `packages/python/sura-common`, recusada porque é regra do Chat e o princípio III não deixa regra de serviço em `packages/`; uma função por spec, recusada pela T18 (três versões da limpeza divergiriam).

## R4. Um arquivo de casos para o servidor e o aplicativo

- **Decisão:** os casos do dialeto ficam num arquivo só, `services/chat-api/tests/fixtures/markdown_cases.json`, com o texto de entrada, o texto sem marcação esperado, o primeiro link esperado e os trechos esperados. O teste do `chat-api` confere `strip_markdown` e `first_link` contra ele, e o teste do aplicativo (Jest) lê o mesmo arquivo pelo caminho relativo e confere o leitor de [R2](#r2-o-aplicativo-desenha-a-marcação-com-um-leitor-próprio). Um caso novo vale para os dois lados.
- **Motivo:** o servidor tira a marcação e escolhe o primeiro link, e o aplicativo desenha e também escolhe o primeiro link. Se os dois divergirem, a lista de conversas mostra um texto e o balão outro, ou a prévia é recusada no envio ([R9](#r9-o-envio-leva-só-o-identificador)). Um arquivo de casos comum pega a divergência no CI.
- **Alternativas:** casos copiados nos dois lados, recusado porque divergem com o tempo; pôr os casos em `packages/`, recusado porque `packages/` guarda código comum Python, e o arquivo é dado de teste do Chat.

## R5. A prévia é pedida antes do envio e guardada no servidor

Decisão do Tech Lead T18 (mapa do Chat, seção 9) e ADR-051, item 1.

- **Decisão:** operação nova `createLinkPreview` (`POST /chat/link-previews`, corpo `{ "url": "…" }`). O aplicativo a chama quando o texto do campo de escrever passa a ter um primeiro link, ou quando o primeiro link muda, 600 ms depois da última tecla, e só com conexão (CHAT 32.09). O `chat-api` busca a página ([R6](#r6-proteções-da-busca), [R7](#r7-dados-da-página)) e responde HTTP 200 com:
  - `status: ready`, a prévia (`id`, `url`, `title`, `description`, `siteName`, `hasImage`) e `expiresAt`, quando a página oferece título, descrição ou imagem; ou
  - `status: unavailable`, sem prévia, em qualquer outro caso: endereço bloqueado, tempo esgotado, resposta grande demais, página sem os dados, erro da página, prévia desligada ou limite de pedidos atingido. O motivo não é devolvido, para que a operação não sirva de sonda da rede interna. O aplicativo mostra só o link (CHAT 32.08).
- **O identificador:** `id` é um UUID gerado pelo servidor, opaco para o aplicativo. A prévia guardada (título, descrição, nome do site e o endereço da imagem na origem) fica na tabela `link_previews` ([modelo de dados](data-model.md)). O endereço da imagem na origem nunca sai do servidor.
- **Quem usa:** só quem pediu. O envio de outra pessoa com esse `id` não leva prévia ([R9](#r9-o-envio-leva-só-o-identificador)).
- **Validade:** 60 minutos depois do pedido (`expiresAt`). Vencida, o envio sai sem prévia, sem erro (ADR-051, item 4). O aplicativo, antes de enviar, pede a prévia de novo se `expiresAt` já passou ou passa nos próximos 60 segundos; esse pedido acontece no toque em enviar, que é interação do colaborador.
- **Uma prévia, uma mensagem:** a prévia usada num envio passa a ser da mensagem e não serve para outro envio. Um segundo envio com o mesmo `id` sai sem prévia, exceto a repetição do mesmo envio (mesmo `clientMessageId`), que devolve a mensagem já gravada, com a prévia dela ([pesquisa da SPEC-024, R4](../024-mensagens-em-tempo-real/research.md#r4-uma-gravação-por-mensagem-clientmessageid)).
- **Sem reaproveitamento entre pessoas nem entre envios:** cada pedido busca a página de novo. O ADR-051 deixou a escolha a este plano. Com o volume de um chat interno, a busca repetida custa pouco, e um cache compartilhado traria a pergunta de quanto tempo uma prévia antiga vale e de quem pode vê-la.
- **Limite de pedidos:** até 20 pedidos por colaborador por minuto (`CHAT_LINK_PREVIEW_MAX_PER_MINUTE`), contados na tabela `link_previews` (inclusive os indisponíveis), o que vale entre instâncias sem Redis. Acima dele, a resposta é `status: unavailable`, sem buscar, e um log de aviso. O limite impede que o `chat-api` vire um buscador de páginas a pedido de uma conta.
- **Quem pode pedir:** qualquer colaborador autenticado e ativo no Chat, como o ticket da SPEC-024. Não ativo: HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED`. O pedido não é ligado a uma conversa: a prévia só vira visível aos outros quando entra numa mensagem, pela regra de quem envia da SPEC-024.
- **Validação:** `url` com esquema `http` ou `https`, com nome de servidor, até 2.048 caracteres; fora disso, HTTP 400 `VALIDATION_ERROR` com `details.field` igual a `url` (ADR-011). Endereço com esquema válido mas bloqueado (IP interno, porta fora de 80 e 443, servidor do SURA) não é 400: é `unavailable`, sem buscar.
- **Alternativas:**
  - o aplicativo mandar título, descrição e imagem no envio: recusado pela T18 e pelo ADR-051, item 1 (o cliente forjaria a prévia);
  - o servidor buscar a prévia depois do envio e avisar por `message.updated`: recusado porque o autor não veria a prévia antes de enviar nem poderia removê-la (CHAT 32.06, FR-002a), e cada envio com link geraria um segundo evento;
  - devolver o motivo da indisponibilidade: recusado porque diria quais endereços internos existem.

## R6. Proteções da busca

ADR-051, item 2. Os valores ficam aqui, como o ADR pede, e são configuráveis por variável de ambiente.

| Proteção | Valor | Variável |
| --- | --- | --- |
| Esquemas | `http` e `https` | — |
| Portas | 80 e 443 | — |
| Endereços de destino | Só endereços globais (`ipaddress.ip_address(...).is_global` verdadeiro e fora de `100.64.0.0/10`), conferidos em **todos** os endereços que o nome resolve, IPv4 e IPv6, inclusive o IPv4 dentro de IPv6 (`::ffff:a.b.c.d`). Bloqueia rede privada, local, de enlace (inclusive `169.254.169.254`, dos metadados da nuvem), *multicast* e reservados | — |
| Servidores do SURA | Bloqueados pelo nome, com os subdomínios: a lista de `CHAT_LINK_PREVIEW_BLOCKED_HOSTS` (os domínios públicos do SURA e do gateway de cada ambiente) mais os nomes dos serviços internos lidos das URLs-base da configuração (`AUTH_API_BASE_URL`, `USERS_API_BASE_URL` e as demais) | `CHAT_LINK_PREVIEW_BLOCKED_HOSTS` |
| Redirecionamentos | Até 3, seguidos à mão; cada salto passa de novo por todas as conferências | `CHAT_LINK_PREVIEW_MAX_REDIRECTS` |
| Tempo da página | 2,5 segundos no total (conexão, redirecionamentos e leitura), para a prévia aparecer em até 3 segundos (SC-003) | `CHAT_LINK_PREVIEW_PAGE_TIMEOUT_SECONDS` |
| Tamanho da página | Lê até 512 KB e para; os dados ficam no começo do HTML | `CHAT_LINK_PREVIEW_PAGE_MAX_BYTES` |
| Tipo da página | `text/html` ou `application/xhtml+xml`; outro tipo é `unavailable` | — |
| Tempo e tamanho da imagem | 3 segundos e 5 MB ([R8](#r8-a-imagem-passa-pelo-chat-api)) | `CHAT_LINK_PREVIEW_IMAGE_TIMEOUT_SECONDS`, `CHAT_LINK_PREVIEW_IMAGE_MAX_BYTES` |

- **Sem dados do colaborador (FR-007):** o cliente HTTP da busca é próprio, separado do cliente das chamadas internas: sem cookies (nenhum guardado nem enviado), sem `Authorization`, sem `Referer`, sem o identificador de correlação, sem proxy das variáveis de ambiente (`trust_env=False`), com `User-Agent` fixo e genérico (`SURA-Previa-de-Link/1.0`) e `Accept-Language: pt-BR`. A busca não leva nada de quem pediu.
- **Conexão ao endereço conferido:** a resolução do nome e a conferência do endereço acontecem dentro da abertura da conexão, num *backend* de rede próprio do `httpcore` (que o `httpx`, já dependência do serviço, usa). A conexão vai ao endereço já conferido, sem segunda resolução, e o nome original segue no `Host` e no SNI do TLS. Assim, um nome que resolve para um endereço público na conferência e para um interno na conexão (*DNS rebinding*) não passa.
- **Certificado:** o TLS confere o certificado normalmente; certificado inválido é `unavailable`.
- **Desligar:** `CHAT_LINK_PREVIEW_ENABLED=false` desliga a busca: `createLinkPreview` responde `unavailable` sem buscar e a rota da imagem responde 404. É o "desfazer" do ADR-051. As mensagens já enviadas continuam com o link, e as prévias já guardadas continuam aparecendo sem a imagem.
- **Teste local:** os testes de integração sobem um servidor HTTP local, que é endereço interno. `CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS` libera nomes para a busca e só é aceita com `SURA_ENV` igual a `local` ou `test`; fora deles, a carga da configuração recusa, como o token de serviço da SPEC-022.
- **Saída para a internet na nuvem:** o `chat-api` passa a precisar de saída para a internet nas portas 80 e 443. Fica registrado para a infraestrutura, que ainda não tem Terraform (ADR-024). A rede do contêiner não deve alcançar os metadados da nuvem; o bloqueio de [R6](#r6-proteções-da-busca) não depende disso, mas é uma segunda barreira.
- **Risco aceito:** o tempo de resposta mostra se um nome resolveu para um endereço bloqueado (resposta imediata) ou se houve busca (mais lenta). Não revela conteúdo, e o limite de pedidos dificulta a varredura.
- **Alternativas:** lista de bloqueio só por faixas conhecidas, recusada porque `is_global` cobre as faixas reservadas que a lista esqueceria; um *proxy* de saída dedicado, recusado por ser infraestrutura nova (princípio IX); a biblioteca de terceiros contra SSRF, recusada porque cobre menos que a conferência na abertura da conexão e traz dependência nova.

## R7. Dados da página

- **Decisão:** a página é lida com o `html.parser` da biblioteca padrão do Python, só até o fim do `<head>`. Ordem de preferência:
  - título: `og:title`, `twitter:title`, `<title>`;
  - descrição: `og:description`, `twitter:description`, `<meta name="description">`;
  - imagem: `og:image` (ou `og:image:secure_url`), `twitter:image`, resolvida contra o endereço final; só `http` e `https`;
  - nome do site: `og:site_name`; sem ele, o nome do servidor do endereço final.
- **Limpeza:** entidades HTML decodificadas, caracteres de controle e de direção do texto removidos, espaços juntados; título até 200 caracteres, descrição até 300, nome do site até 100. O texto é tratado como texto simples: o aplicativo o mostra sem formatação.
- **Codificação:** a do `Content-Type`; sem ela, a do `<meta charset>`; sem as duas, UTF-8 com substituição dos bytes inválidos.
- **Prévia pronta:** com título, descrição ou imagem. Sem os três, `unavailable` (cenário 2.2).
- **Alternativas:** BeautifulSoup ou lxml, recusados por trazerem dependência nova para ler meia dúzia de `meta`.

## R8. A imagem passa pelo `chat-api`

Decisão do Tech Lead T19 (mapa do Chat, seção 9), sem ADR novo.

- **Decisão:** operação nova `getLinkPreviewImage` (`GET /chat/link-previews/{linkPreviewId}/image`). A cada pedido, o `chat-api` busca a imagem na origem com as proteções de [R6](#r6-proteções-da-busca), confere e recodifica, e devolve `image/jpeg`. Nada é gravado no Serviço de Arquivos nem no banco.
  - **Tipos aceitos na origem:** JPEG, PNG, GIF (só o primeiro quadro) e WebP, reconhecidos pelo conteúdo, e não pelo `Content-Type`. SVG e qualquer outro tipo: 404.
  - **Recodificação:** com o Pillow, limite de 40 milhões de pixels antes de abrir (contra a imagem que explode na memória), corrigida pela orientação, reduzida até 800 pixels no maior lado, transparência sobre fundo branco, JPEG com qualidade 80, sem metadados.
  - **Cache curto:** `Cache-Control: private, max-age=600` e `X-Content-Type-Options: nosniff`. No aplicativo, a imagem fica só na memória (`cachePolicy: memory` do `expo-image`), sem disco (DEC-017 q4). No servidor, cada instância guarda as imagens já recodificadas na memória por 10 minutos, até 32 MB, para que o canal geral não busque a mesma imagem uma vez por participante.
  - **Quem vê:** a prévia ainda não enviada, só quem a pediu; a prévia de uma mensagem, quem vê a mensagem: participante com período vigente que entrou até o envio dela (DEC-017 q3), e, depois do merge da SPEC-031, só se a mensagem não foi excluída. Os demais, a prévia sem imagem, a origem que não responde ou não serve uma imagem válida e a prévia desligada recebem HTTP 404 `LINK_PREVIEW_NOT_FOUND`, a mesma resposta para todos, sem revelar a prévia (ADR-019). O aplicativo mostra a prévia sem a imagem.
  - **Autenticação:** a mesma das outras rotas (JWT do ADR-005 e Auth API). Como cada pedido autenticado renova a janela de inatividade da sessão, o aplicativo segue a regra do ADR-043, item 4: só carrega a imagem de uma mensagem que chegou pelo tempo real se houve interação do colaborador dentro da janela de inatividade; sem interação, a carga espera a próxima. No campo de escrever, a carga vem da digitação, que é interação. No web, onde a imagem não aceita cabeçalho, o aplicativo a busca com o cliente HTTP autenticado e a mostra por um endereço local (`URL.createObjectURL`), liberado quando o balão sai da tela.
- **Dependência nova:** o Pillow no `chat-api`, o mesmo que o `files-api` já usa (`pillow>=12.0.0,<13.0.0`). Justificado no [Acompanhamento de complexidade](plan.md#acompanhamento-de-complexidade).
- **Alternativas:**
  - guardar a imagem no Serviço de Arquivos com uma finalidade nova: recusado pela T19 (o Arquivos não ganha finalidade, mapa do Chat C12);
  - devolver o endereço da imagem na origem para o aplicativo: recusado pelo ADR-051, item 1 (o aparelho acessaria o site);
  - URL assinada sem o token, para não renovar a sessão: recusada porque seria um mecanismo de autenticação novo, assunto de mão única; a regra de interação do ADR-043 resolve o mesmo problema sem ele;
  - buscar e recodificar a imagem já no pedido da prévia: recusado porque somaria até 3 segundos ao pedido e guardaria a imagem.

## R9. O envio leva só o identificador

- **Decisão:** `SendMessageInput` ganha `linkPreviewId`, opcional. No envio, dentro da transação da mensagem, o `chat-api` liga a prévia à mensagem só se ela:
  - foi pedida por quem envia;
  - está pronta, não venceu e não foi usada em outro envio;
  - é do primeiro link do texto enviado: `first_link(body)` igual ao `url` da prévia ([R3](#r3-strip_markdown-e-first_link-no-domínio-do-chat)).

  Se qualquer conferência falhar, a mensagem é gravada sem prévia, sem erro e sem dizer qual falhou (ADR-051, item 4; FR-006). O `id` com formato inválido (não UUID) é HTTP 400 `VALIDATION_ERROR` no campo `linkPreviewId`, pela regra de entrada do ADR-011.
- **Sem `linkPreviewId`, sem prévia:** o servidor nunca busca a prévia no envio. É o que faz "remover a prévia" (cenário 2.4, CHAT 32.06): o aplicativo só deixa de mandar o `id`.
- **`Message.linkPreview`:** a prévia ligada aparece na mensagem para todos os participantes, na resposta do envio, em `listConversationMessages` e no evento `message.created` (o evento usa o esquema `Message` do contrato REST, então o Contrato WebSocket do Chat não muda).
- **Repetição do envio:** a conferência de "mesma mensagem" da SPEC-024 (texto e conversa; com a SPEC-031, também `kind`) não olha `linkPreviewId`. A repetição devolve a mensagem gravada como está, com ou sem prévia.
- **Alternativas:** responder 409 quando a prévia não confere, recusado porque impediria o envio (FR-006); ligar a prévia depois, num segundo pedido, recusado porque o envio e a prévia chegariam aos participantes em dois eventos.

## R10. Edição e exclusão (SPEC-031)

- **Exclusão:** a mensagem excluída é montada pela lista fechada de campos da SPEC-031, e `linkPreview` não está na lista: a prévia some junto com o texto, sem mudança na 031 ([plano da SPEC-031, R1](../031-edicao-e-exclusao-de-mensagens/research.md#r1-o-formato-da-mensagem-kind-body-opcional-e-o-aviso-de-excluída)). A rota da imagem passa a responder 404 para ela. A linha da prévia fica no banco até o expurgo da mensagem (ADR-059, itens 3 e 5), por `ON DELETE CASCADE`.
- **Edição** (caso de borda "a formatação e a prévia valem para o texto novo"): a formatação já vale, porque é o mesmo `body`. A prévia segue esta regra, aplicada em `editMessage` da SPEC-031:
  - `linkPreviewId` ausente no pedido: se o primeiro link do texto novo é o mesmo da prévia ligada, a prévia fica; se mudou ou sumiu, a prévia sai;
  - `linkPreviewId: null`: a prévia sai (o autor a removeu);
  - `linkPreviewId` com um `id`: as mesmas conferências de [R9](#r9-o-envio-leva-só-o-identificador); falhando, a prévia sai.

  A mudança chega aos participantes pelo `message.updated` da SPEC-031, com a `Message` completa, sem evento novo.
- **Por que espera a SPEC-031:** `editMessage`, `EditMessageInput` e o `message.updated` só existem na branch da SPEC-031. O campo `linkPreviewId` em `EditMessageInput` e o código da edição entram depois do merge do #168, nesta branch ou numa spec empilhada, com a alteração do contrato antes do código (princípio II). As tarefas ficam marcadas "espera o merge do #168".
- **Alternativa:** a edição sempre tirar a prévia, recusada porque contraria o caso de borda da spec.

## R11. Migração

Decisão do Tech Lead T3 (mapa do Chat, seção 9).

- **Decisão:** migração `20261210_chat032_previas_de_link`, sobre a `20261202_chat002` da SPEC-024, ponta desta base, com a tabela `link_previews` ([modelo de dados](data-model.md)). A SPEC-023 (`chat003`) e a SPEC-031 (`20261210_chat031`) também partem da `chat002`: quem fizer o segundo merge refaz o `down_revision`, sem migração de junção.
- A chave estrangeira `link_previews.message_id → messages.id` não depende das colunas da SPEC-031.

## R12. Convivência com a SPEC-031 e com as outras specs do Chat

- **Forma da mensagem:** a SPEC-031 (PR #168, sem merge) é dona de `Message` e `SendMessageInput` (T1). Nesta branch, o contrato ainda está na forma da SPEC-024 (`body` obrigatório, sem `kind`). Esta spec acrescenta só campos opcionais, `Message.linkPreview` e `SendMessageInput.linkPreviewId`, que convivem com `kind`, `deletion`, `editedAt` e `editableUntil` da SPEC-031. O merge da 031 e da 032 junta os dois acréscimos nos mesmos esquemas: as propriedades se somam, e o `required` fica o da 031.
- **Sem campo nem evento da 031 aqui:** `kind`, `deletion`, `EditMessageInput` e `message.updated` são usados por referência, depois do merge do #168.
- **Arquivo de contrato disputado:** o `chat.openapi.yaml` é editado também pela 031 (0.3.0) e pela 034, e por 025, 026, 028, 029, 030 e 033 nas etapas seguintes. Esta branch sobe para 0.3.0; quem entrar depois sobe de novo e junta o cabeçalho "Origem da alteração".
- **Alternativa:** empilhar esta spec na branch da 031, recusado porque a 031 também está empilhada na 024 e o ADR-039 permite só um nível sem merge.

## R13. Logs e dados pessoais

- **Decisão:** nenhum log leva o endereço pedido, o título, a descrição nem o texto da mensagem: o endereço pode carregar dados pessoais ou chaves na consulta. O log `chat_link_preview_fetch` leva o resultado (`ready`, `unavailable`), a categoria da falha (`blocked`, `timeout`, `tooLarge`, `notHtml`, `httpError`, `noData`, `rateLimited`, `disabled`), a duração, o número de redirecionamentos e o identificador de correlação. O bloqueio leva também a categoria (`privateAddress`, `suraHost`, `scheme`, `port`), sem o endereço.
- **Prévias não usadas:** a prévia que não entrou em mensagem é apagada depois de vencer, por um passo novo da rotina `chat-member-reconciliation` (como os tickets da SPEC-024). O endereço que a pessoa digitou e não enviou fica guardado no máximo a validade mais o intervalo da rotina (cerca de 75 minutos).
- **Auditoria:** pedir uma prévia não é evento do ADR-008. A prévia de uma mensagem segue a retenção da mensagem (ADR-059).

## R14. Aplicativo

- **Botões de formatação (FR-001a, CHAT 32.02):** uma barra no `Composer` aplica a marcação de [R2](#r2-o-aplicativo-desenha-a-marcação-com-um-leitor-próprio) ao texto selecionado: `**`, `_`, `~~`, `` ` `` em volta da seleção; `- ` no começo de cada linha da seleção; `[seleção](https://)` no link. O texto final é o mesmo que a marcação digitada (CHAT 32.03). Quando os botões aparecem e o que fazem sem seleção segue o frame.
- **Prévia no campo de escrever (CHAT 32.05 e 32.06):** o aplicativo escolhe o primeiro link com o leitor de [R2](#r2-o-aplicativo-desenha-a-marcação-com-um-leitor-próprio), chama `createLinkPreview` 600 ms depois da última tecla e mostra "carregando", depois a prévia com a opção de remover. Removida, a prévia daquele link não volta enquanto o link for o mesmo. Sem conexão, não chama (CHAT 32.09).
- **No balão (CHAT 32.07 e 32.08):** a prévia de `Message.linkPreview`, com a imagem pela rota de [R8](#r8-a-imagem-passa-pelo-chat-api) quando `hasImage`. Sem `linkPreview`, só o link.
- **Lista de conversas (CHAT 32.04):** o `ConversationRow` já mostra `lastMessage.body`, que passa a vir sem marcação do servidor; o aplicativo não tira a marcação de novo.
- **Mock de cliente (ADR-021):** o mock do Chat ganha `createLinkPreview`, com respostas `ready` e `unavailable` conforme o endereço, e uma imagem de exemplo, para as telas funcionarem sem backend.
- **O aparelho nunca busca o site:** o aplicativo só chama o `chat-api`. Um teste confere que nenhuma chamada sai para o endereço do link (cenário 2.5).
