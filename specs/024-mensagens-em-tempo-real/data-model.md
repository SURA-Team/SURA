# Modelo de dados: Envio e recebimento de mensagens em tempo real

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-02

Banco lógico `sura_chat`, do `chat-api` (ADR-001), criado pela SPEC-022. Esta spec acrescenta três tabelas e colunas em duas tabelas da SPEC-022, numa migração Alembic nova, depois da `chat001` da SPEC-022. Identificadores são UUID gerados pelo serviço e expostos como texto opaco; datas em `timestamptz`, UTC. As decisões estão na [pesquisa](research.md).

Nada aqui é cópia de outro serviço: autor e destinatários são identificadores de usuário, e o nome e a foto vêm do `ChatProfile` da SPEC-022, resolvido na consulta.

## `messages` — mensagem

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `id` | uuid, PK | Gerado pelo servidor |
| `conversation_id` | uuid, FK `conversations` | |
| `seq` | bigint | Posição na conversa, de 1 em diante, sem lacunas ([pesquisa, R3](research.md#r3-ordem-e-posição-das-mensagens-seq-por-conversa)) |
| `author_user_id` | texto | Quem enviou |
| `client_message_id` | uuid | Gerado pelo aparelho; o mesmo em toda tentativa da mesma mensagem ([pesquisa, R4](research.md#r4-uma-gravação-por-mensagem-clientmessageid)) |
| `body` | texto | De 1 a 4.000 pontos de código, não só espaços, gravado como foi escrito ([pesquisa, R10](research.md#r10-validação-do-texto)) |
| `created_at` | timestamptz | `clock_timestamp()` lido depois da trava da conversa |

Restrições:

- índice único em `(conversation_id, seq)`;
- índice único em `(author_user_id, client_message_id)`;
- `CHECK (char_length(body) BETWEEN 1 AND 4000)`, como última barreira; a validação de espaços e caracteres de controle fica no domínio.

A tabela permite `DELETE`: a retenção de 5 anos (DEC-007 q1) é aplicada pela SPEC-026, e a edição e a exclusão de mensagem, pela SPEC-031.

## Colunas novas em `conversations` (SPEC-022)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `last_seq` | bigint, padrão 0 | Último `seq` usado. Atualizado com trava da linha a cada mensagem |

`last_message_at` e `last_activity_at`, que a SPEC-022 já criou, passam a ser atualizados na mesma transação, com o `created_at` da mensagem.

## Colunas novas em `conversation_participants` (SPEC-022)

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `last_read_seq` | bigint, padrão 0 | Último `seq` visto no período. Na entrada, recebe o `last_seq` da conversa naquele momento (DEC-017 q3). Só avança, limitado ao `last_seq` ([pesquisa, R9](research.md#r9-indicação-de-não-lida-na-lista)) |

A migração preenche `last_read_seq` dos períodos que já existem com o `last_seq` da conversa, que é 0 antes desta spec.

## `realtime_tickets` — ticket de conexão

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `ticket_hash` | texto, PK | SHA-256 do ticket; o valor bruto nunca é gravado |
| `user_id` | texto | Quem pediu |
| `session_id` | texto | `sessionId` do access token (ADR-005) |
| `connection_expires_at` | timestamptz | `exp` do access token que pediu o ticket; vira o prazo da conexão |
| `expires_at` | timestamptz | Emissão mais 60 segundos |
| `used_at` | timestamptz, nulo | Preenchido no `$connect`; ticket usado não serve de novo |

O uso é atômico: `UPDATE ... SET used_at = now() WHERE ticket_hash = ? AND used_at IS NULL AND expires_at > now() RETURNING ...`.

## `realtime_connections` — conexão aberta

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `connection_id` | texto, PK | Identificador dado pelo API Gateway (ou pelo emulador local) |
| `user_id` | texto | |
| `session_id` | texto | Do ticket |
| `connected_at` | timestamptz | |
| `expires_at` | timestamptz | `connection_expires_at` do ticket. Depois dele, a conexão não recebe nada e é fechada |

Índice em `(user_id, expires_at)`.

### Transições da conexão

```text
  ticket válido no $connect                distribuição, limpeza ou inativação
 ────────────────────────────▶ aberta ──────────────────────────────────────────▶ apagada
                                 │                                                  ▲
                                 └──── $disconnect · 410 Gone · expires_at vencido ─┘
```

| Evento | Efeito |
| --- | --- |
| `$connect` com ticket válido de colaborador ativo | Grava a conexão |
| `$disconnect` | Apaga a conexão |
| `PostToConnection` responde `410 Gone` | Apaga a conexão |
| `expires_at` vencido, encontrado na distribuição ou na limpeza | `DeleteConnection` e apaga |
| `syncChatMember` com `status: inactive` | `DeleteConnection` de todas as conexões do colaborador e apaga (FR-008) |

## Destinatários de uma mensagem — consulta, não tabela

Conexões abertas e não vencidas cujo `user_id` tem período vigente (`left_at IS NULL`) na conversa, inclusive as do autor. A consulta junta `conversation_participants` e `realtime_connections` pelo `user_id`.

## Mensagem exibida (`Message`) — não persistida

| Campo | Origem |
| --- | --- |
| `id`, `conversationId`, `seq`, `clientMessageId`, `body`, `createdAt` | `messages` |
| `author` | `ChatProfile` da SPEC-022, resolvido pelo `author_user_id` com o cache de perfis |

O `clientMessageId` só é devolvido ao próprio autor, para casar a resposta e o evento com a mensagem mostrada como "enviando". Para os demais, o campo fica ausente.
