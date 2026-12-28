# Pesquisa: Busca no histórico

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-17

Cada item abaixo resolve uma dúvida técnica do [plano](plan.md). O que já está decidido no acervo é citado pelo identificador, sem copiar.

## R1. Texto buscável: coluna `messages.search_text` e índice de texto do PostgreSQL

- **Decisão:** o texto da busca fica numa coluna nova de `messages`, `search_text`, calculada no envio e na edição por uma função de domínio (`search_document`): `strip_markdown(body)` (SPEC-032), depois `normalize_search_text` (sem acento e sem caixa, a mesma de `domain/search_text.py`), depois tudo o que não é letra nem número vira um espaço, e os espaços repetidos viram um. Sobre ela, um índice GIN de texto completo com a configuração `simple`: `to_tsvector('simple', search_text)`, **parcial** em `deleted_at IS NULL AND search_text IS NOT NULL`.
- **Consulta:** o texto buscado passa pela mesma função, as palavras viram `palavra:*` ligadas por `<->` (frase, na mesma ordem e lado a lado), e a condição é `to_tsvector('simple', search_text) @@ to_tsquery('simple', :consulta)`. As palavras só têm letras e números, então nada do que a pessoa digita vira operador da consulta, e o valor vai por parâmetro.
- **Motivo:**
  - T20 do mapa de contrato do Chat (já aceita): índice de texto do PostgreSQL, sem OpenSearch (princípio IX), filtrado pelos períodos.
  - Sem `unaccent` e sem `pg_trgm`: as duas são extensões que o provedor ainda não confirmou (ADR-044), e a SPEC-034 (R10) já recusou `unaccent` pelo mesmo motivo. A normalização em Python é a mesma que a SPEC-023 e o Serviço de Usuários usam.
  - Trocar símbolo por espaço antes de indexar evita que o analisador do PostgreSQL junte endereço, e-mail e número num só termo: "www.exemplo.com" vira "www exemplo com", e "10,50" vira "10 50". Quem busca "exemplo" encontra a mensagem.
  - O índice parcial deixa a mensagem excluída fora do índice assim que `deleted_at` é gravado, como pede a consequência do ADR-059 ("o texto excluído fica fora do índice"). Coluna e índice ficam na própria linha: o `DELETE` do expurgo (ADR-059, item 3) leva os dois, sem passo novo.
- **O que a PO precisa saber:** a busca encontra o **começo das palavras**: "depo" e "deposito" encontram "Depósito"; "posito" não. A spec fala em "palavra ou frase" e o único exemplo (cenário 3 da história 1) funciona; está nos [ajustes sugeridos ao `spec.md`](plan.md#ajustes-sugeridos-ao-specmd).
- **Alternativas:**
  - `LIKE '%texto%'` sobre `search_text`: acha no meio da palavra, mas sem índice. Com 100 mil mensagens acessíveis ainda caberia em 2 s, mas cresce em linha reta com o histórico.
  - Índice de trigramas (`pg_trgm`): acha no meio da palavra e acelera o `LIKE`, mas pede a extensão. Fica como saída se a PO quiser a busca no meio da palavra: é uma migração e um ADR de infraestrutura.
  - `unaccent` no banco: recusado, ver acima.
  - Tabela separada de índice: recusada, o expurgo e a exclusão teriam de apagá-la (ADR-059, item 3); a coluna some com a linha.
- **Como desfazer:** a migração de descida remove o índice e a coluna; a operação deixa de existir no contrato.

## R2. Gravação e preenchimento do que já existe

- **Decisão:** `search_text` é gravado na mesma instrução do envio (`PostgresMessageRepository.append`) e da edição (`save_edit`), calculado na camada de aplicação e passado ao repositório. Mensagem sem texto (`body` nulo) fica com `search_text` nulo. A exclusão lógica não mexe na coluna: o índice parcial já a ignora (R1).
- **Mensagens já gravadas:** a migração só cria a coluna e o índice. Uma rotina nova, `jobs/backfill_search_text.py`, no molde de `purge_expired_messages`, preenche em lotes (`WHERE search_text IS NULL AND body IS NOT NULL AND deleted_at IS NULL`, `FOR UPDATE SKIP LOCKED`), é idempotente e roda uma vez depois do deploy. Até terminar, a mensagem sem `search_text` não é encontrada.
- **Motivo:** a normalização depende do código Python (`strip_markdown`, `unicodedata`); repeti-la dentro de uma migração criaria uma segunda cópia da regra, que divergiria na primeira mudança. O Chat ainda não tem volume de produção (o aplicativo não está nas lojas), então a janela de "ainda não indexada" é curta.
- **Quem envia mensagem com texto no futuro:** a SPEC-029 (legenda de anexo) e a SPEC-030 (menções) passam pelo mesmo ponto de gravação; o plano de cada uma deve chamar `search_document`. Está em [Dependências](plan.md#dependências-e-o-que-espera-merge).
- **Alternativas:** coluna gerada pelo banco, recusada porque o `strip_markdown` não existe em SQL; calcular a cada consulta, recusado por impedir o índice.
- **Como desfazer:** apagar a rotina e a coluna.

## R3. Quem a busca alcança: os mesmos períodos da leitura

- **Decisão:** a consulta junta `messages` a `conversation_participants` do próprio colaborador por `conversation_id` e aplica, por linha de período, `seq > joined_seq AND (left_seq IS NULL OR seq <= left_seq)`: a regra de `visible_ranges` (SPEC-026), em SQL, sem consulta em duas etapas. Os períodos de uma pessoa não se sobrepõem (índice único do período vigente e `left_seq` do anterior no máximo igual ao `joined_seq` do seguinte), então a junção não repete mensagem.
- **Solicitações (DEC-015 q3, cenários 2.5 e 2.6):** o estado de `conversation_participants.request_status` da própria pessoa decide: `deleted` tira a conversa da busca; `pending` e `archived` entram, com `requestStatus` no resultado; nulo e `accepted` entram sem marca. Sem outro recorte: a leitura de `listConversationMessages` também não usa `request_first_seq`, e a busca devolve o que a leitura devolveria.
- **Consistência:** um teste de integração confere, para cada situação (nunca participou, um período, dois períodos, saiu, removido, solicitação em cada estado), que **tudo o que a busca devolve a leitura da conversa também devolve**, e o inverso para uma palavra presente em todas as mensagens. É o teste de segurança por período (SC-002; T7 do mapa).
- **Fora da busca, no SQL:** `deleted_at IS NULL` (cenário 2.3), a versão anterior (nunca está em `messages`, só em `message_versions`, que nenhuma consulta lê, cenário 2.4) e a mensagem expurgada (a linha não existe mais).
- **Conversa que a pessoa não pode ler** em `conversationId`: a junção devolve zero linhas, e a resposta é uma página vazia, igual à de uma conversa sem resultado. O 404 não é usado, para a página não distinguir "não existe" de "não é sua" (ADR-019).
- **Alternativas:** carregar as faixas de cada conversa e montar um `OR` enorme, recusado por escalar mal com muitas conversas (o canal geral e os das propriedades somam dezenas); a junção usa o índice `(conversation_id, seq)`.

## R4. Filtros e ordenação

- **Pessoa** (`senderId`): `author_user_id = :id`.
- **Período** (`createdFrom`, `createdTo`): `created_at >= from AND created_at < to`; o aparelho envia os limites do dia local em UTC. Os dois são opcionais; com os dois, `createdTo` tem de ser depois de `createdFrom` (400 no campo `createdTo`).
- **Conversa** (`conversationId`): `conversation_id = :id` (R3 para a que a pessoa não lê).
- **Categoria** (`categoryId`): `EXISTS` em `message_category_marks` com `owner_user_id` igual ao de quem busca e o `category_id`, pelo índice `(owner_user_id, category_id, message_id)` da SPEC-034 (R11 dela). A categoria é conferida antes, no mesmo caso de uso das categorias: de outra pessoa ou inexistente, 404 `MESSAGE_CATEGORY_NOT_FOUND`. A regra de períodos (R3) vale também com a categoria: a mensagem marcada dentro de um período continua achável depois da saída, até a data de saída, e nunca aparece o que veio depois (cenário 2.7). A marcação só pôde ser feita enquanto a pessoa participava (SPEC-034), então o recorte da busca não esconde marcação legítima.
- **Texto** (`q`): R1. Com `q`, de 2 a 100 caracteres; sem `q`, ao menos um filtro; nada disso, 400 `VALIDATION_ERROR` no campo `q`. Uma letra só, ou só símbolos que a normalização apaga, também é 400 no campo `q`.
- **Ordem e cursor:** `created_at DESC, id DESC`, cursor `(created_at, id)` codificado como o de `listFavoriteMessages` (`encode_cursor`/`decode_cursor` de `conversation_queries`), uma linha a mais para saber se há mais. Sem `totalCount`: contar tudo a cada página custaria uma segunda consulta pesada, e o CHAT 33.03 não pede total (conferir no frame, [Conferência com o Figma](plan.md#conferência-com-o-figma)).

## R5. Pessoas do filtro (cenário 3.6)

- **Decisão:** `listSearchPeople` devolve quem **esteve na conversa enquanto a pessoa podia lê-la**: os participantes cujo período se sobrepõe, em `seq`, a uma faixa visível de quem pergunta, em qualquer conversa dela (menos as `deleted` de Solicitações), mais a própria pessoa. A consulta é só em `conversation_participants` (a tabela é pequena); não olha `messages`.
- **Por que não "os participantes de hoje":** um grupo de que a pessoa saiu ganha participantes depois da saída; listá-los revelaria quem entrou depois (DEC-017 q2, ADR-042 item 6). A sobreposição de períodos mostra só quem estava presente nas mensagens que ela lê.
- **Nomes e filtro:** o Chat não guarda nome (SPEC-022, R4). Como a SPEC-023 (R10), a rotina resolve os perfis em lotes de 100 por `lookupUserDirectory`, com o cache de perfis, filtra pelo trecho (`normalize_search_text`), ordena pelo nome, e corta a página com um cursor `(nome normalizado, id)`. Sem o Serviço de Usuários: 503.
- **Alternativa:** reaproveitar `searchChatDirectory`, recusada porque lista qualquer colega ativo, inclusive quem a pessoa nunca encontrou numa conversa; o cenário 3.6 pede só as pessoas das conversas dela.

## R6. Trecho do resultado

- **Decisão:** `excerpt` é montado no servidor a partir de `strip_markdown(body)` (texto atual, nunca versão anterior): até 160 caracteres em torno da primeira palavra encontrada, com reticências nas pontas cortadas, e o começo da mensagem quando não há `q`. Não marca a ocorrência.
- **Como achar a posição:** a mesma normalização, aplicada letra a letra com um mapa de posições, para o índice achado no texto normalizado voltar à posição no texto original, onde o acento e a caixa continuam como foram escritos.
- **Motivo:** o aparelho não deve receber 4 mil caracteres por resultado nem repetir a regra de normalização (princípio VIII). Se o CHAT 33.03 mostrar a palavra em destaque, o pedido à UX/UI e o campo opcional `matches` ficam para o fim da spec; hoje o contrato não promete destaque.
- **Como desfazer:** o campo `excerpt` pode voltar a derivar de `message.body` no aparelho, sem mudar a rota.

## R7. Desempenho (SC-001)

- **Meta:** primeira página em até 2 s para quem acessa até 100 mil mensagens; o plano mira p95 abaixo de 500 ms no banco, medido no [guia de validação](quickstart.md).
- **Caminho:** com `q`, o índice GIN parcial (R1) escolhe as linhas e a junção com os períodos as filtra; sem `q`, vale o índice `(conversation_id, seq)` mais a ordem por `created_at`. Como o recorte por período vem da junção, o custo depende de quantas mensagens a pessoa pode ler, e não do tamanho da tabela.
- **Teste:** integração com 100 mil mensagens legíveis em 40 conversas e 2 milhões na tabela, palavra rara, palavra comum, só filtro e filtros combinados. Se a medida passar de 2 s, o primeiro ajuste é um índice composto; a troca do motor exigiria ADR (T20).
- **Limite de requisições:** a busca é a leitura mais cara do Chat. Esta spec não cria limite próprio; a pergunta de entrar ou não no limite por rota está em [Pendências para o Tech Lead](plan.md#pendências-para-o-tech-lead).

## R8. Logs, auditoria e privacidade

- **Decisão:** a busca grava só uma linha de log técnico por chamada, em JSON: `action: "searchMessages"`, `correlationId`, se há texto, quais filtros vieram (booleanos), `resultCount` e `elapsedMs`. **Nunca** o texto buscado, o trecho, o nome da categoria nem o identificador da pessoa filtrada. Sem evento de auditoria: ler e rolar mensagens não é evento do ADR-008, e a busca é leitura do que a pessoa já podia ler.
- **Motivo:** o texto buscado pode ser um nome, um documento ou um assunto sensível, e o log tem retenção própria, que não a do Chat (princípio IV; R12 da SPEC-034 e ADR-059, item 7).

## R9. Contrato WebSocket

- **Decisão:** sem mudança. A busca é só REST; nada chega por evento. A mensagem editada ou excluída muda `search_text` e o índice na mesma transação, sem evento próprio.

## R10. Aplicativo

- **Decisão:** a busca é uma tela do Chat com os estados dos CHAT 33.01 a 33.09. Camadas, como o resto do Chat: `search-model.js` (regras puras: mínimo de 2 caracteres, filtros ativos, "Limpar filtros", período do dia local em UTC), `useMessageSearch.js` (paginação por cursor, com a requisição antiga descartada quando o texto muda) e `useSearchPeople.js`; serviço e mock em `services/chat/search-service*.js`, no formato de `saved-messages-service*.js`.
- **Abrir um resultado:** `open-conversation.js` com `aroundSeq = message.seq` (SPEC-026, R2); se `requestStatus` vier, abre a solicitação (SPEC-023) no mesmo ponto, sem aceitá-la.
- **Filtro "Conversa":** escolhe entre as conversas de `listConversations`; a solicitação ainda não aceita aparece nos resultados, mas não como opção do filtro (sem consulta nova, [pontos para a PO](plan.md#pendências-de-escopo-para-a-po)).
- **Filtro "Categoria":** `GET /chat/categories` (SPEC-034).
- **Offline:** sem conexão, a busca fica indisponível (CHAT 33.09); nada do Chat fica guardado no aparelho (DEC-017 q4), então não há busca local.
- **Digitação:** o aparelho espera 400 ms sem digitar antes de chamar, descarta a resposta de um texto que já mudou e não chama com menos de 2 caracteres.
