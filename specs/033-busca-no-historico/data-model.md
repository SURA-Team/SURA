# Modelo de dados: Busca no histórico

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-17

Banco lógico `sura_chat`, do `chat-api` (ADR-001). Esta spec não cria tabela: acrescenta uma coluna e um índice a `messages` (SPEC-024), numa migração Alembic nova, `20261217_chat033_busca`, sobre a ponta atual das migrações do `chat-api` (T3 do mapa de contrato do Chat: conferir `alembic heads` ao implementar e ajustar o `down_revision`).

Nada aqui é cópia de outro serviço. A busca lê, sem alterar, `conversation_participants` (SPEC-022 e SPEC-026), `message_category_marks` e `message_categories` (SPEC-034).

## `messages` (SPEC-024) — coluna e índice novos

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `search_text` | text, nulo | Texto buscável da mensagem: o `body` sem os símbolos de formatação (SPEC-032), sem acento e sem caixa, com tudo o que não é letra nem número trocado por um espaço e sem espaços repetidos ([pesquisa, R1](research.md#r1-texto-buscável-coluna-messagessearch_text-e-índice-de-texto-do-postgresql)). Nulo quando `body` é nulo e nas mensagens ainda não preenchidas pela rotina de preenchimento |

Restrição: `CHECK (search_text IS NULL OR search_text = btrim(search_text))`. O limite de 4000 caracteres do `body` já limita o `search_text`, que nunca é maior que ele.

Índice (GIN, de texto completo):

```sql
CREATE INDEX ix_messages_search_text
    ON messages USING gin (to_tsvector('simple', search_text))
    WHERE deleted_at IS NULL AND search_text IS NOT NULL;
```

A consulta repete a condição do índice (`deleted_at IS NULL AND search_text IS NOT NULL`) para o planejador usá-lo. A mensagem excluída pelo autor ou pela moderação (SPEC-031) sai do índice na mesma transação em que `deleted_at` é gravado, sem passo próprio, e o texto dela continua só no banco até o expurgo (ADR-059, item 5).

Quando a coluna é gravada:

| Momento | O que acontece |
| --- | --- |
| Envio (`sendMessage`) | `search_text` calculado do `body` e gravado na mesma instrução da mensagem |
| Edição (`editMessage`) | `search_text` recalculado do novo `body`, na mesma transação do `save_edit`. A versão anterior não entra em coluna nem em índice: fica só em `message_versions`, que nenhuma consulta lê (ADR-059, item 6) |
| Exclusão lógica | Nada a gravar: o índice parcial já a ignora |
| Expurgo (ADR-059) | O `DELETE` leva a linha, a coluna e a entrada do índice; nenhuma extensão de expurgo é necessária |
| Mensagens já gravadas | Rotina `backfill_search_text`, em lotes e idempotente, depois do deploy |

## O que a busca lê, sem alterar

| Tabela | Uso |
| --- | --- |
| `conversation_participants` | Os períodos de quem busca (`joined_seq`, `left_seq`) e o estado da solicitação (`request_status`), para o recorte de [R3](research.md#r3-quem-a-busca-alcança-os-mesmos-períodos-da-leitura); e, em `listSearchPeople`, os períodos dos outros participantes ([R5](research.md#r5-pessoas-do-filtro-cenário-36)) |
| `message_category_marks` e `message_categories` | O filtro por categoria, pelo índice `(owner_user_id, category_id, message_id)` e pela dona da categoria (SPEC-034, R11) |
| `conversations` | Tipo, nome, tipo do canal e propriedade, para o cabeçalho de cada resultado, como em `listFavoriteMessages` |
| `favorite_messages` e `message_category_marks` | O `viewerMarks` de cada resultado, pelo `MarksReader` da SPEC-034 |

**Mensagem encontrável por uma pessoa:** está em `messages` com `deleted_at IS NULL` e `search_text IS NOT NULL`, dentro de pelo menos um período dela (`seq > joined_seq AND (left_seq IS NULL OR seq <= left_seq)`), numa conversa em que o estado dela não é `deleted`.

## Estado e transições

A busca não guarda estado. Uma mensagem passa de "encontrável" para "não encontrável" quando é excluída (índice parcial), quando é expurgada (linha apagada) e quando a pessoa deixa de ter período que a cubra. Ao ser editada, passa a ser encontrada pelo texto novo e deixa de ser pelo antigo, na mesma transação.

## Identificadores citados

`RN-` e `RF-` do Chat: o módulo ainda não tem requisitos nem regras numeradas (contrato OpenAPI de Chat). As decisões são `DEC-017 q2` e `q3` (quem lê o quê), `DEC-015 q3` (Solicitações), `DEC-007 q1` e `DEC-004` (retenção e exclusão), e o ADR-042 (item 6), o ADR-059 e o ADR-019.
