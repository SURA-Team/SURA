# Modelo de dados: Envio de arquivos — imagens, documentos e áudio

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-17

Banco lógico `sura_chat`, do `chat-api` (ADR-001). Duas tabelas novas, numa migração Alembic, `20261217_chat029_anexos`, sobre a ponta atual das migrações do `chat-api` (T3 do mapa de contrato do Chat: conferir `alembic heads` ao implementar). Nenhuma coluna nova em `messages`: o `kind` já aceita qualquer valor (plano da SPEC-031, N12), e o `body` fica nulo em `document` e `audio`.

O arquivo em si é do Serviço de Arquivos. O Chat guarda só o `fileId` e o que precisa para montar a mensagem, sem cópia do conteúdo.

## `message_attachments` — tabela nova

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `id` | uuid, chave primária | Identificador do anexo no Chat (`MessageAttachment.id`) |
| `message_id` | uuid, não nulo | Chave estrangeira para `messages(id)` com `ON DELETE CASCADE`: o expurgo leva os anexos (ADR-059, item 3) |
| `position` | smallint, não nulo | Ordem no álbum, de 0 a 9 |
| `file_id` | varchar(64), não nulo | `fileId` do Serviço de Arquivos. Nunca é devolvido a quem não é o autor |
| `type` | varchar(16), não nulo | `image`, `document` ou `audio` (`CHECK`) |
| `content_type` | varchar(128), não nulo | Tipo informado por `getFileSummary`, não pelo aplicativo |
| `size_bytes` | bigint, não nulo | Maior que 0 |
| `name` | varchar(255), nulo | Só em `document`, de `getFileSummary`; sem separador de caminho. Nunca vai a log, push nem busca |
| `duration_seconds` | integer, nulo | Só em `audio`, de 1 a 300 (`CHECK`) |
| `status` | varchar(16), não nulo | `verifying`, `available` ou `rejected` (`CHECK`) |
| `status_changed_at` | timestamptz, não nulo | Pelo relógio do banco |
| `created_at` | timestamptz, não nulo | Pelo relógio do banco |

Restrições e índices:

- `UNIQUE (message_id, position)` e `UNIQUE (message_id, file_id)`: um arquivo não aparece duas vezes na mesma mensagem;
- `CHECK` por tipo: `name` só quando `type = 'document'`, `duration_seconds` só e obrigatório quando `type = 'audio'`;
- índice parcial `(status_changed_at)` `WHERE status = 'verifying'`, para a rotina de verificação ([pesquisa, R4](research.md#r4-verificação-e-disponibilidade-adr-023));
- um `kind: image` tem de 1 a 10 anexos `image`; `document` e `audio`, exatamente um do mesmo tipo. A regra é do domínio (`validate_attachments`), conferida também por teste de integração; o banco não tem `CHECK` entre linhas.

## `pending_file_unlinks` — tabela nova

Desvínculos que o Chat ainda precisa pedir ao Serviço de Arquivos (ADR-059, item 4).

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `file_id` | varchar(64), não nulo | |
| `message_id` | uuid, não nulo | O `resourceId` do `unlinkFile`. **Sem** chave estrangeira: a mensagem pode já ter sido expurgada |
| `created_at` | timestamptz, não nulo | |
| `attempts` | integer, não nulo, padrão 0 | Sobe a cada tentativa que falha |
| `last_attempt_at` | timestamptz, nulo | |

Chave primária `(file_id, message_id)`. A linha nasce na mesma transação do expurgo (R6) ou da compensação do envio, e é apagada quando o `unlinkFile` responde 204 ou 404. Não guarda nome, conteúdo nem pessoa.

## O que já existe e muda de uso

| Tabela | Mudança |
| --- | --- |
| `messages` | Sem coluna nova. `kind` passa a aceitar `image`, `document` e `audio`; `body` é a legenda em `image` e nulo nos outros dois (o `CHECK` `kind <> 'text' OR body IS NOT NULL` já permite) |
| `messages.search_text` (SPEC-033) | Preenchido só quando há legenda |

## Estados do anexo

| De | Para | Quando |
| --- | --- | --- |
| (envio) | `verifying` | `getFileSummary` informou `quarantined` |
| (envio) | `available` | `getFileSummary` informou `released` |
| `verifying` | `available` | `issueFileReadUrl` respondeu 200 |
| `verifying` | `rejected` | `issueFileReadUrl` respondeu 404, ou passaram 30 minutos sem resposta |

Não há volta: `rejected` e `available` são finais. Ao mudar o estado, a mensagem é redistribuída por `message.updated`.

**Quem vê:** a mensagem excluída não traz anexos. Fora isso, `verifying` e `available` vão a todos os que leem a mensagem; `rejected`, só ao autor.

## Expurgo

Ao expurgar mensagens (ADR-059), a extensão `AttachmentPurgeExtension.before_delete` copia `(file_id, message_id)` dos anexos do lote para `pending_file_unlinks`, na mesma transação; o `DELETE` leva `message_attachments` por cascata. Depois do lote, o `unlinkFile` é pedido linha a linha, sem segurar transação.
