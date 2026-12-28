# Plano de implementação: Busca no histórico

**Branch da spec**: `feat/SPEC-033-busca-no-historico` | **Data**: 2026-12-17 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/033-busca-no-historico/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste. Plano feito no modo direto: as decisões técnicas novas estão listadas em [Decisões técnicas](#decisões-técnicas), para veto, e o que depende da PO, da UX/UI ou do Tech Lead está em [Pendências](#pendências-de-escopo-para-a-po).

## Resumo

O colaborador busca uma palavra ou frase no histórico das conversas em que participa ou participou, refina por pessoa, período, conversa e categoria, e abre a conversa na mensagem encontrada. A spec cresce sobre o `chat-api` já em `dev`: as conversas e os períodos de participação da [SPEC-022](../022-conversas/spec.md) e da [SPEC-026](../026-historico-de-mensagens/spec.md), as mensagens da [SPEC-024](../024-mensagens-em-tempo-real/spec.md), a exclusão e a edição da [SPEC-031](../031-edicao-e-exclusao-de-mensagens/spec.md), o markdown da [SPEC-032](../032-formatacao-e-previa-de-links/spec.md), as Solicitações da [SPEC-023](../023-solicitacoes-e-perfil-restrito/spec.md) e as categorias da [SPEC-034](../034-mensagens-categorizadas/spec.md). Todas já têm merge.

- **Índice de texto do PostgreSQL (T20).** Coluna nova `messages.search_text` (texto sem formatação, sem acento e sem caixa) e índice GIN parcial de texto completo, sem extensão nova e sem serviço novo ([pesquisa, R1](research.md#r1-texto-buscável-coluna-messagessearch_text-e-índice-de-texto-do-postgresql)).
- **Duas operações REST novas,** no contrato oficial já alterado: `searchMessages` (`GET /chat/search/messages`) e `listSearchPeople` (`GET /chat/search/people`), com a página por cursor, como as favoritas.
- **O servidor decide o que a pessoa lê.** A busca junta as mensagens aos períodos da própria pessoa, em SQL, com a mesma regra da leitura da conversa; um teste confere que nada que a busca devolve escapa da leitura ([R3](research.md#r3-quem-a-busca-alcança-os-mesmos-períodos-da-leitura)).
- **Aplicativo.** Uma tela de busca com os estados dos CHAT 33.01 a 33.09, que abre o resultado pelo `aroundSeq` da SPEC-026 ([R10](research.md#r10-aplicativo)).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no `chat-api`; JavaScript (React Native 0.88 com Expo 58) no aplicativo.

**Dependências principais**: as do `chat-api` e do aplicativo, sem dependência nova. A busca usa só recursos nativos do PostgreSQL (texto completo, configuração `simple`).

**Armazenamento**: PostgreSQL, banco `sura_chat` (ADR-001). Migração `20261217_chat033_busca`: uma coluna e um índice em `messages`, sem tabela nova, conforme o [modelo de dados](data-model.md).

**Testes**:

- `tests/unit`: `search_document` (markdown, acento, caixa, símbolos, URL, número), montagem da consulta de texto (só letras e números, frase, prefixo), validação dos parâmetros (mínimo de 2, só filtros, período invertido, texto só de símbolos), `build_excerpt` (corte, reticências, acento preservado), cursor e a regra das pessoas do filtro por sobreposição de períodos.
- `tests/contract`: as duas operações contra o contrato oficial, com resultado de solicitação, página vazia, cursor, 400 e 404 de categoria.
- `tests/integration`: o **teste de segurança por período** (T7), com `conversationId` de conversa alheia, sem filtro e com cada filtro; mensagem excluída, editada e expurgada; Solicitações nos três estados; coluna e índice gravados no envio e na edição; a rotina de preenchimento; migração; e SC-001 com 100 mil mensagens legíveis ([guia](quickstart.md)).
- Aplicativo: Jest e React Native Testing Library, com o mock de cliente no formato do contrato.

**Plataforma alvo**: `chat-api` em contêineres gerenciados (ADR-002); aplicativo Android, iOS e web.

**Partes afetadas**:

- `services/chat-api`: migração, modelo `MessageModel`, domínio da busca, repositório de busca, casos de uso, rotas e esquemas novos, os pontos de gravação do envio e da edição (`message_service`, `message_change_service`, `PostgresMessageRepository.append` e `save_edit`), log técnico e a rotina `backfill_search_text`;
- `apps/mobile`: serviço e mock da busca, hooks, modelo e tela, e o ponto de entrada na lista de conversas (depende do frame, [pendências](#pendências-de-escopo-para-a-po));
- acervo: o Contrato OpenAPI de Chat ([contracts/README.md](contracts/README.md)).

**Metas de desempenho**: SC-001: primeira página em até 2 s com até 100 mil mensagens legíveis; o plano mira p95 abaixo de 500 ms no banco ([R7](research.md#r7-desempenho-sc-001)). SC-002: nenhum resultado fora do alcance, verificado nos testes de contrato e de integração. SC-003 é de uso e se confere na homologação.

**Restrições**:

- a regra de quem lê o quê é aplicada no servidor, em toda chamada (princípio IV; ADR-042, item 6); nenhuma resposta revela conversa, mensagem ou pessoa fora dos períodos;
- o texto buscado, o trecho e o nome da categoria nunca vão a log nem à auditoria ([R8](research.md#r8-logs-auditoria-e-privacidade));
- nada do Chat fica guardado no aparelho (DEC-017 q4): não há busca local nem histórico de buscas;
- a versão anterior de mensagem editada e o texto de mensagem excluída ficam fora do índice (ADR-059, item 6).

**Escala e escopo**: o acervo não registra o número de colaboradores nem de mensagens; o desenho depende de quantas mensagens a pessoa pode ler, e não do tamanho da tabela ([R7](research.md#r7-desempenho-sc-001)). São 2 operações REST novas, nenhuma alterada, e as telas dos CHAT 33.01 a 33.09.

## Verificação da constituição

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. Sem violação.*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` da PO na branch; plano e contrato antes do código. Os ajustes que o plano pede ao `spec.md` estão [listados](#ajustes-sugeridos-ao-specmd) |
| II. Contrato primeiro | Atende | Contrato OpenAPI de Chat alterado nesta branch, só com acréscimos, antes do código; segue o ADR-010 (`camelCase`), o ADR-011 (400 com `details.field`), o ADR-012 (`/api/v1`) e o ADR-019. Nenhuma rota ou esquema existente muda. `contracts/` da spec só resume |
| III. Dados por serviço | Atende | Tudo no `sura_chat`. A busca lê só tabelas do próprio Chat; nomes e fotos vêm de `lookupUserDirectory`, no cache de perfis, e as propriedades de `lookupPropertiesByIds`, como nas favoritas |
| IV. Segurança e LGPD | Atende | Aplica o ADR-042, item 6 (DEC-017 q2 e q3), o ADR-019 e o ADR-059, que já cobrem a regra de alcance e o que fica fora do índice; **nenhuma decisão de mão única nova**, então sem ADR nesta branch. Teste de segurança por período antes do merge; log sem texto |
| V. Auditoria e logs | Atende | Ler e buscar não são eventos do ADR-008; uma linha de log técnico por chamada, em JSON, com correlação e sem o texto buscado |
| VI. Testes em camadas | Atende | Unitários, de contrato e de integração descritos acima; cada cenário de aceite ganha teste no `tasks.md`; SC-001 medido pelo [guia de validação](quickstart.md) |
| VII. Telas e estados | Atende, com conferência pendente | Estados dos CHAT 33.01 a 33.09 mapeados na tabela do `spec.md`; a conferência tela por tela com o Figma é tarefa de cada história no `tasks.md`, e nesta etapa **os frames não foram abertos** ([Conferência com o Figma](#conferência-com-o-figma)) |
| VIII. Clientes sem regra | Atende | O aparelho manda texto e filtros e mostra o que vem; mínimo de 2 caracteres, normalização, alcance e trecho são do servidor. O aparelho só impede a chamada com menos de 2 caracteres, para dar resposta rápida |
| IX. Simplicidade | Atende | Sem serviço novo, sem tabela nova, sem extensão do PostgreSQL, sem dependência nova; uma coluna e um índice |

## Contratos e decisões do acervo

- **Contratos**: o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), com as operações `searchMessages` e `listSearchPeople`, os esquemas `MessageSearchResult` e `MessageSearchPage` e a tag `Busca`, versão `0.6.0`. O [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml) não muda. Resumo em [contracts/README.md](contracts/README.md).
- **ADRs seguidos**: ADR-001, ADR-002, ADR-005, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), ADR-021, ADR-022, ADR-029, ADR-031, [ADR-042](../../docs/02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md) (item 6 e a menção à SPEC-033), [ADR-059](../../docs/02-arquitetura/adrs/ADR-059-retencao-e-exclusao-de-mensagens-do-chat.md) (itens 3, 5 e 6) e ADR-044 (provedor de nuvem em avaliação, motivo de não depender de extensão).
- **ADR novo desta branch**: nenhum. A regra "participa ou participou" que o `spec.md` diz precisar de ADR (premissas) já está no ADR-042, item 6, e foi aplicada pela SPEC-026.
- **Decisões do Suricato**: DEC-017 q2 e q3, DEC-015 q3, DEC-007 q1, DEC-004 q2, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), e as respostas da PO de 2026-11-24 e 2026-11-26 registradas no `spec.md`.

## Decisões técnicas

### Do mapa de contrato do Chat

| Id | Decisão (Tech Lead, 2026-12-10) | Nesta spec |
| --- | --- | --- |
| T20 | Busca pelo índice de texto do PostgreSQL, filtrada pelos períodos; o salto até a mensagem usa `aroundSeq` (T6); sem OpenSearch (princípio IX) | Leva: [R1](research.md#r1-texto-buscável-coluna-messagessearch_text-e-índice-de-texto-do-postgresql) e [R3](research.md#r3-quem-a-busca-alcança-os-mesmos-períodos-da-leitura) |
| T7 | Quem saiu lê só os períodos em que participou, conferido no servidor, com teste de segurança por período | Usa, na busca: o teste de [R3](research.md#r3-quem-a-busca-alcança-os-mesmos-períodos-da-leitura) |
| T3 | Cada spec cria a migração sobre a ponta da própria base; quem faz o segundo merge refaz o `down_revision` | Usa: `20261217_chat033_busca` sobre a ponta atual (`alembic heads`) |

### Novas desta spec (para veto)

Mão dupla pelo teste do `AGENTS.md`: nenhuma remove rota ou campo, todas se desfazem por migração de descida ou mudança de código, e a regra de quem lê o quê só repete o ADR-042, item 6.

| Id | Decisão | Motivo | Como desfazer |
| --- | --- | --- | --- |
| N1 | `messages.search_text` (nulável) e índice GIN parcial `to_tsvector('simple', search_text)` em `deleted_at IS NULL AND search_text IS NOT NULL`; a busca encontra o **começo das palavras** ([R1](research.md#r1-texto-buscável-coluna-messagessearch_text-e-índice-de-texto-do-postgresql)) | Cumpre o T20 sem extensão que o provedor ainda não confirmou (ADR-044); o índice parcial e o `DELETE` do expurgo já tiram do índice o excluído e o expurgado (ADR-059) | Migração de descida remove coluna e índice; as operações saem do contrato |
| N2 | `search_text` calculado em Python, no envio e na edição, pela função `search_document` (markdown fora, sem acento, sem caixa, símbolo vira espaço), e nas mensagens antigas pela rotina `backfill_search_text` depois do deploy ([R2](research.md#r2-gravação-e-preenchimento-do-que-já-existe)) | Uma só cópia da regra de normalização, a do código; a migração não repete regra do domínio | Apagar a rotina e a coluna |
| N3 | Alcance por junção com os períodos da própria pessoa, em SQL; Solicitações: `deleted` fora, `pending` e `archived` dentro, com `requestStatus`; conversa que a pessoa não lê em `conversationId` devolve página vazia, não 404 ([R3](research.md#r3-quem-a-busca-alcança-os-mesmos-períodos-da-leitura)) | Mesma regra de `visible_ranges` sem consulta em duas etapas; a página vazia não revela a conversa (ADR-019) | Voltar à consulta por faixas; trocar a página vazia por 404 |
| N4 | `listSearchPeople` devolve quem esteve na conversa enquanto a pessoa podia lê-la (sobreposição de períodos), inclusive a própria pessoa, com perfis do cache de `lookupUserDirectory` ([R5](research.md#r5-pessoas-do-filtro-cenário-36)) | Cenário 3.6; listar os participantes de hoje revelaria quem entrou depois da saída | Trocar por `searchChatDirectory`, que lista qualquer colega ativo |
| N5 | Página por cursor `(created_at, id)`, sem `totalCount`; `limit` padrão 30, máximo 100, como as favoritas ([R4](research.md#r4-filtros-e-ordenação)) | O total seria uma segunda consulta pesada por página, e a spec não o pede | Acrescentar `totalCount` como campo opcional |
| N6 | `excerpt` de até 160 caracteres montado no servidor, sem destaque da ocorrência ([R6](research.md#r6-trecho-do-resultado)) | O aparelho não recebe 4 mil caracteres por resultado nem repete a normalização (princípio VIII) | Derivar do `message.body` no aparelho |
| N7 | Log técnico por chamada sem o texto, o trecho, o nome da categoria nem a pessoa filtrada; sem evento de auditoria ([R8](research.md#r8-logs-auditoria-e-privacidade)) | O texto buscado pode ser sensível; leitura do que a pessoa já podia ler não é evento do ADR-008 | Acrescentar o campo ao log, se um parecer jurídico pedir |
| N8 | Período em UTC: o aparelho envia os limites do dia local; `createdTo` exclusivo; `categoryId` de outra pessoa: 404 `MESSAGE_CATEGORY_NOT_FOUND`; sem `q` nem filtro, ou `q` de uma letra: 400 `VALIDATION_ERROR` no campo `q` ([R4](research.md#r4-filtros-e-ordenação)) | O servidor não conhece o fuso do aparelho; os códigos de erro já existem no ADR-019 | Aceitar datas sem hora e fixar um fuso na rotina |
| N9 | Aplicativo: espera de 400 ms sem digitar, resposta de texto antigo descartada, filtro "Categoria" por `GET /chat/categories`, filtro "Conversa" por `listConversations` ([R10](research.md#r10-aplicativo)) | Reaproveita rotas existentes; nenhuma rota extra só para os filtros | Trocar a espera; criar rota própria dos filtros |

## Pendências de escopo para a PO

Não bloqueiam o plano nem o código do servidor. Cada uma vai à PO como proposta, com a resposta recomendada (`AGENTS.md`, "Como agir", itens 3 e 4); nenhuma foi preenchida por suposição.

1. **Busca no meio da palavra.** O índice de texto encontra o começo das palavras ("depo" acha "Depósito"; "posito", não). *Recomendo aceitar:* é o que a spec descreve ("palavra ou frase") e o exemplo dela funciona. Achar no meio da palavra exige a extensão `pg_trgm`, que é decisão de infraestrutura com ADR.
2. **Filtro "Categoria" com fixadas e favoritas.** O cenário 3.4 diz "uma das suas categorias, fixadas ou favoritas". Favorita e fixada não são categorias (SPEC-034). *Recomendo:* o filtro lista só as categorias pessoais; fixadas e favoritas ficam fora do MVP da busca, salvo se o frame CHAT 33.05 mostrar essas opções.
3. **Solicitação ainda não aceita como opção do filtro "Conversa".** Os resultados da solicitação aparecem (cenário 2.5), mas ela não é uma conversa da lista. *Recomendo:* fora do filtro, porque o aparelho só lista as conversas aceitas.
4. **Destaque da palavra no trecho (CHAT 33.03).** Se o frame destaca a palavra, o contrato ganha um campo opcional `matches`; se não, nada muda. Depende da conferência com o Figma.
5. **Porta de entrada da busca.** O `spec.md` descreve a tela, mas não o botão que a abre (lista de conversas, cabeçalho de uma conversa?). É layout: pedido à UX/UI, e a tarefa da entrada no aplicativo espera a resposta.

## Pendências para o Tech Lead

1. **Limite de requisições.** A busca é a leitura mais cara do Chat. Esta spec não cria limite próprio. *Recomendo:* conferir com a SPEC-003 se a busca entra num limite por rota antes de liberar o aplicativo.
2. **Rotina de preenchimento.** `backfill_search_text` roda uma vez depois do deploy. Sem agendador na nuvem ainda (como o expurgo da SPEC-026), fica descrita no README do `chat-api` e no Compose local. *Recomendo:* rodar à mão na implantação, já que o aplicativo não está nas lojas.

## Dependências e o que espera merge

| Dependência | Situação | Efeito |
| --- | --- | --- |
| SPEC-026 — Histórico persistente e rolagem | Merge na `dev` | Os períodos (`joined_seq`, `left_seq`) e o `aroundSeq` |
| SPEC-034 — Mensagens fixadas, favoritas e categorias | Merge na `dev` | `message_category_marks`, `MarksReader` e `GET /chat/categories` |
| SPEC-023, SPEC-031 e SPEC-032 | Merge na `dev` | Solicitações, exclusão lógica e `strip_markdown` |
| ADR-042 (item 6), ADR-019 (revisão), ADR-059 | Aceitos, na `dev` | Regra de alcance, códigos de erro e o que fica fora do índice |
| SPEC-029 — Envio de arquivos | Sem merge, plano pendente | A legenda do anexo é texto de mensagem: o plano dela deve gravar `search_text` pelo mesmo `search_document` |
| SPEC-030 — Menções e reações | Sem merge, plano pendente | Se a menção entrar no `body`, o plano dela confere se `search_document` a trata; o nome do anexo fica fora da busca (spec, casos de borda) |
| SPEC-039 — Busca de tarefas | Sem merge | Depende das regras de texto desta spec (2 caracteres, sem acento e sem caixa), que `search_document` e `validate_search_query` concentram |

Esta spec não empilha em branch de outra: as bases já têm merge, e a branch trouxe a `dev` por `git merge`.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/033-busca-no-historico/
├── spec.md
├── plan.md              # Este arquivo
├── research.md          # R1 a R10
├── data-model.md        # coluna, índice e o que a busca lê
├── quickstart.md        # guia de validação
├── contracts/
│   └── README.md        # resumo do que muda no contrato oficial
└── tasks.md             # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/chat-api/
├── alembic/versions/
│   └── 20261217_chat033_busca.py               # coluna search_text e índice GIN parcial
├── src/chat_api/
│   ├── api/
│   │   ├── routes/search.py                    # searchMessages e listSearchPeople
│   │   └── schemas/search.py                   # MessageSearchResult, MessageSearchPage
│   ├── application/
│   │   ├── message_search_service.py           # casos de uso das duas operações
│   │   └── ports/repositories.py               # porta de busca (MessageSearchRepository)
│   ├── domain/
│   │   └── message_search.py                   # search_document, consulta de texto, excerpt, validação
│   ├── infrastructure/
│   │   ├── postgres_message_search_repository.py
│   │   ├── search_log.py                       # log técnico sem o texto
│   │   └── database/models.py                  # search_text e Index em MessageModel
│   └── jobs/backfill_search_text.py
└── tests/{unit,contract,integration}/

apps/mobile/src/
├── app/chat/search.jsx                         # tela da busca (rota)
├── features/chat/
│   ├── search-model.js                         # regras puras, filtros, período do dia local
│   ├── useMessageSearch.js
│   ├── useSearchPeople.js
│   └── components/{SearchResultRow,SearchFilterSheet}/
└── services/chat/search-service{,.api,.mock}.js
```

Os pontos existentes que mudam: `application/message_service.py` (envio), `application/message_change_service.py` (edição), `infrastructure/postgres_message_repository.py` (`append` e `save_edit`), `api/__init__`/`main.py` (registro das rotas) e `infra/compose` (a rotina de preenchimento, uma vez). O `.env.example` não muda.

**Decisão de estrutura**: o domínio da busca (texto, consulta, trecho, validação) é puro, sem banco nem HTTP, e fica separado do repositório, que só traduz em SQL. A busca de mensagens e a das pessoas compartilham o caso de uso e o repositório, mas têm consultas separadas, porque uma lê `messages` e a outra só `conversation_participants`.

### Ordem de implementação sugerida

1. Contrato sincronizado com os mocks do aplicativo (já alterado; o mock do aplicativo e o de contrato saem primeiro, para a tela andar em paralelo).
2. Migração, `search_document` e a gravação no envio e na edição, com a rotina de preenchimento.
3. Consulta de `searchMessages` com o teste de segurança por período (T7) **antes** de qualquer filtro.
4. Filtros, o trecho e o cursor; depois `listSearchPeople`.
5. Aplicativo: modelo, hooks, tela, filtros, estados e a conferência com o Figma; a porta de entrada depende da UX/UI.
6. Medida de SC-001, sincronia final do contrato (`x-sura-status` das duas operações para `IMPLEMENTADO`) e descrição do PR.

## Conferência com o Figma

Os frames estão apontados no `spec.md` (CHAT 33.01 a 33.09, página SPEC 033 do arquivo WIREFRAME). **Nesta etapa os frames não foram abertos** por quem planejou; o plano usa só o que o `spec.md` descreve. O `tasks.md` terá, em cada história que cria ou altera tela, uma tarefa de conferência: quem implementa abre o frame pelo MCP do Figma antes do código e confere a tela pronta antes de pedir a revisão do PR, e o resultado, tela por tela, vai na descrição do PR (`AGENTS.md`, regra 8). As dúvidas que dependem do frame estão nas [pendências 4 e 5 da PO](#pendências-de-escopo-para-a-po).

## Ajustes sugeridos ao `spec.md`

São da PO; o plano não os aplica.

1. **Premissas, primeiro item:** a regra "participa ou participou" já tem ADR (ADR-042, item 6, aplicado pela SPEC-026); tirar "que precisa de ADR antes do código".
2. **Dependências entre specs:** a SPEC-026 e a SPEC-034 já têm merge; a seção fala de "specs que ainda não têm merge" e deveria sair ou dizer que não há dependência pendente.
3. **Casos de borda:** acrescentar que a busca encontra o começo das palavras (pendência 1 da PO).
4. **Cenário 3.4 da história 3:** trocar "categorias, fixadas ou favoritas" pela resposta da pendência 2.
5. **Tabela de telas:** acrescentar a porta de entrada da busca quando a UX/UI responder (pendência 5).

## Acompanhamento de complexidade

Sem violação da constituição a justificar. A única escolha que merece o registro é não usar `unaccent` nem `pg_trgm`: custa a busca no meio da palavra (pendência 1 da PO) e evita depender de extensão que o provedor de nuvem ainda não confirmou (ADR-044).
