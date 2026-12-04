# Modelo de dados: Envio e recebimento de mensagens em tempo real

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-02

Banco lógico `sura_chat`, do `chat-api` (ADR-001), criado pela SPEC-022. Esta spec acrescenta duas tabelas e colunas em duas tabelas da SPEC-022, numa migração Alembic nova, depois da `chat001` da SPEC-022. Identificadores são UUID gerados pelo serviço e expostos como texto opaco; datas em `timestamptz`, UTC. As decisões estão na [pesquisa](research.md).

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
| `used_at` | timestamptz, nulo | Preenchido na abertura da conexão; ticket usado não serve de novo |

O uso é atômico: `UPDATE ... SET used_at = now() WHERE ticket_hash = ? AND used_at IS NULL AND expires_at > now() RETURNING ...`.

## Conexão aberta — na memória da instância, não persistida

Cada instância do `chat-api` guarda as conexões que aceitou num registro em memória, por usuário ([pesquisa, R12](research.md#r12-registro-das-conexões-na-memória-da-instância)). Nada disso vai ao banco.

| Campo | Regras |
| --- | --- |
| `connection_id` | UUID gerado pela instância na abertura; só aparece truncado nos logs |
| `user_id` | Do ticket |
| `session_id` | Do ticket |
| `expires_at` | `connection_expires_at` do ticket. Depois dele, a conexão não recebe nada e é fechada |
| socket | A conexão WebSocket aberta |

### Transições da conexão

```text
  ticket válido na abertura          socket fechado · falha no envio · prazo vencido · inativação
 ──────────────────────────▶ aberta ──────────────────────────────────────────────────────────▶ fora do registro
```

| Evento | Efeito |
| --- | --- |
| Abertura com ticket válido de colaborador ativo | Aceita a conexão e a registra na instância |
| Socket fechado pelo aparelho ou pela rede | Sai do registro |
| Falha no envio do evento | Fecha a conexão e a tira do registro |
| `expires_at` vencido, encontrado na verificação a cada 30 segundos ou na distribuição | `connection.closing` com `expired`, fecha e tira do registro |
| Aviso `closeUser`, enviado por `syncChatMember` com `status: inactive` | Em cada instância, `connection.closing` com `userInactivated` a todas as conexões do colaborador, fecha e tira do registro (FR-008) |

## Aviso entre instâncias — canal `chat_realtime`, não persistido

Enviado com `pg_notify('chat_realtime', ...)` na transação que o origina. O PostgreSQL só o entrega às escutas depois do commit ([pesquisa, R2](research.md#r2-websocket-no-chat-api-com-aviso-entre-instâncias-pelo-postgresql)). O conteúdo é JSON, com até 8.000 bytes, e leva só identificadores:

| Tipo | Campos | Origem |
| --- | --- | --- |
| `message` | `conversationId`, `messageId`, `correlationId` | Gravação de uma mensagem |
| `closeUser` | `userId`, `reason` (`userInactivated`), `correlationId` | `syncChatMember` com `status: inactive` |

## Destinatários de uma mensagem — consulta, não tabela

Em cada instância que recebe o aviso `message`: os participantes com período vigente (`left_at IS NULL`) na conversa, entre os usuários que têm conexão aberta e não vencida no registro dela, inclusive o autor. A instância sem nenhuma conexão não consulta o banco.

## Mensagem exibida (`Message`) — não persistida

| Campo | Origem |
| --- | --- |
| `id`, `conversationId`, `seq`, `clientMessageId`, `body`, `createdAt` | `messages` |
| `author` | `ChatProfile` da SPEC-022, resolvido pelo `author_user_id` com o cache de perfis |

O `clientMessageId` só é devolvido ao próprio autor, para casar a resposta e o evento com a mensagem mostrada como "enviando". Para os demais, o campo fica ausente.
