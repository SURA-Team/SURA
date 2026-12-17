# Modelo de dados: Formatação em markdown e prévia de links

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Banco lógico `sura_chat`, do `chat-api` (ADR-001). Esta spec acrescenta duas tabelas, `link_previews` e `link_preview_image_fetches`, numa migração Alembic nova (`20261210_chat032_previas_de_link`) sobre a `20261202_chat002` da [SPEC-024](../024-mensagens-em-tempo-real/data-model.md) ([pesquisa, R11](research.md#r11-migração)). Identificadores são UUID gerados pelo serviço e expostos como texto opaco; datas em `timestamptz`, UTC.

A formatação não tem tabela nem coluna: `messages.body` continua sendo o texto como foi escrito, com a marcação ([pesquisa, R1](research.md#r1-a-marcação-é-guardada-como-foi-escrita)). Nada aqui é cópia de outro serviço.

## `link_previews` — prévia de link (nova)

Uma linha por pedido de prévia (`createLinkPreview`). A prévia pronta que entra num envio passa a ser da mensagem (`message_id`).

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `id` | uuid, PK | Gerado pelo servidor; é o `linkPreviewId` do contrato |
| `requested_by_user_id` | texto, não nulo | Quem pediu. Só essa pessoa usa a prévia num envio |
| `url` | texto, não nulo | O endereço pedido, como o aplicativo mandou (o primeiro link do texto, com `https://` no lugar de `www.`), até 2.048 caracteres. É o que o envio compara com `first_link(body)` |
| `status` | texto, não nulo | `ready` ou `unavailable` |
| `title` | texto, nulo | Até 200 caracteres, texto simples |
| `description` | texto, nulo | Até 300 caracteres, texto simples |
| `site_name` | texto, nulo | Até 100 caracteres |
| `image_source_url` | texto, nulo | Endereço da imagem na origem, até 2.048 caracteres. **Nunca sai do servidor**: a API devolve só `hasImage` |
| `created_at` | timestamptz, não nulo | Hora do pedido |
| `expires_at` | timestamptz, não nulo | `created_at` mais `CHAT_LINK_PREVIEW_TTL_SECONDS` (padrão 3.600) |
| `message_id` | uuid, nulo, FK `messages(id)` `ON DELETE CASCADE` | Preenchido no envio que usa a prévia |

Restrições e índices:

- `CHECK (status IN ('ready', 'unavailable'))`;
- `CHECK (status <> 'ready' OR title IS NOT NULL OR description IS NOT NULL OR image_source_url IS NOT NULL)`;
- `CHECK (status = 'ready' OR (title IS NULL AND description IS NULL AND site_name IS NULL AND image_source_url IS NULL AND message_id IS NULL))` — a indisponível não guarda dados e nunca entra em mensagem;
- índice único em `message_id` onde não é nulo — uma prévia por mensagem;
- índice em `(requested_by_user_id, created_at)` — limite de pedidos por minuto;
- índice em `expires_at` onde `message_id` é nulo — limpeza das não usadas.

### Transições

```text
 createLinkPreview                    envio com o id, conferências de R9        expurgo da mensagem (SPEC-026)
 ─────────────────▶ ready (pendente) ─────────────────────────────────────▶ ready (da mensagem) ─────────────────▶ (linha apagada, CASCADE)
                     │
                     │ venceu sem uso
                     ▼
                  (apagada pela rotina)

 createLinkPreview, sem dados, bloqueado, limite ou desligada
 ─────────────────▶ unavailable ── venceu ──▶ (apagada pela rotina)
```

| Evento | Efeito |
| --- | --- |
| `createLinkPreview` com prévia pronta | Linha `ready`, `message_id` nulo |
| `createLinkPreview` sem prévia | Linha `unavailable`, sem dados; conta no limite de pedidos |
| `sendMessage` com `linkPreviewId` válido ([pesquisa, R9](research.md#r9-o-envio-leva-só-o-identificador)) | `UPDATE link_previews SET message_id = :mensagem WHERE id = :id AND requested_by_user_id = :autor AND status = 'ready' AND message_id IS NULL AND expires_at > now() AND url = :primeiro_link`, na transação da mensagem, depois do `INSERT` dela. Nenhuma linha atualizada: a mensagem fica sem prévia |
| Edição pela SPEC-031 ([pesquisa, R10](research.md#r10-edição-e-exclusão-spec-031)) | O link mudou ou o autor removeu: `message_id` volta a nulo e `expires_at` recebe `now()`, para a rotina apagar a linha. Prévia nova: liga a nova pela mesma conferência do envio. Espera o merge do #168 |
| Exclusão pela SPEC-031 | Nada muda na linha; a API deixa de devolver a prévia (lista fechada) e a rota da imagem responde 404 |
| Rotina `chat-member-reconciliation` | `DELETE FROM link_previews WHERE message_id IS NULL AND expires_at < now()` |
| Expurgo da mensagem (SPEC-026, ADR-059) | A linha sai com a mensagem (`ON DELETE CASCADE`) |

## `link_preview_image_fetches` — imagens buscadas na origem (nova)

Uma linha por imagem que `getLinkPreviewImage` busca na origem, só para o limite por colaborador de imagens por minuto (decisão da Tech Lead de 2026-12-14). A imagem servida da memória da instância não grava linha. Não guarda endereço, imagem nem prévia.

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `id` | uuid, PK | Gerado pelo servidor |
| `requested_by_user_id` | texto, não nulo | Quem pediu a imagem |
| `fetched_at` | timestamptz, não nulo | Hora do pedido, gravada antes da busca |

Índices:

- índice em `(requested_by_user_id, fetched_at)` — contagem do limite;
- índice em `fetched_at` — limpeza.

Contagem e gravação seguem o limite de `createLinkPreview`: na mesma transação, sob a trava `pg_advisory_xact_lock` do colaborador (a mesma chave), contam-se as linhas dele no último minuto; abaixo de `CHAT_LINK_PREVIEW_IMAGE_MAX_PER_MINUTE`, grava-se a linha e a busca acontece depois, fora da transação; no limite, nada é gravado e a resposta é o 404 `LINK_PREVIEW_NOT_FOUND`, sem buscar. A rotina `chat-member-reconciliation` faz `DELETE FROM link_preview_image_fetches WHERE fetched_at < now() - interval '1 minute'`.

## Prévia na mensagem (`Message.linkPreview`) — não persistida

Montada com a mensagem, pela junção de `messages` com `link_previews` por `message_id`, em `sendMessage`, `listConversationMessages` e `message.created` (e, depois do merge da SPEC-031, em `editMessage`, `deleteMessage` e `message.updated`).

| Campo | Origem |
| --- | --- |
| `id` | `link_previews.id` |
| `url` | `link_previews.url` |
| `title`, `description`, `siteName` | As colunas, quando preenchidas |
| `hasImage` | `image_source_url` não nulo |

Ausente quando a mensagem não tem prévia e, depois do merge da SPEC-031, na mensagem excluída (lista fechada de campos).

## Prévia da última mensagem (`MessagePreview.body`) — alterado

`MessagePreview.body` passa a ser `strip_markdown(body)` cortado em 200 pontos de código, e não mais o começo do texto com a marcação ([pesquisa, R3](research.md#r3-strip_markdown-e-first_link-no-domínio-do-chat)). O corte vem depois da limpeza, para que um símbolo cortado ao meio não apareça.

## Imagem da prévia — não persistida

Buscada na origem a cada pedido de `getLinkPreviewImage`, recodificada e devolvida ([pesquisa, R8](research.md#r8-a-imagem-passa-pelo-chat-api)). Cada instância guarda na memória as imagens recodificadas por 10 minutos, até 32 MB, pela chave `link_previews.id`. A imagem não vai ao banco nem ao Serviço de Arquivos; o banco guarda só a hora de cada busca, para o limite (`link_preview_image_fetches`).

## Quem vê a prévia e a imagem — consulta, não tabela

| Prévia | Quem vê |
| --- | --- |
| Pendente (`message_id` nulo) | Só `requested_by_user_id`, e só a imagem (a prévia em si volta na resposta do pedido) |
| De uma mensagem | Participante com período vigente na conversa e `joined_at <= messages.created_at` (DEC-017 q3); depois do merge da SPEC-031, só com a mensagem não excluída. A leitura por períodos da SPEC-026 não vale para a imagem: quem saiu recebe 404 e vê o cartão sem imagem (decisão da Tech Lead de 2026-12-14, ADR-019) |

Os demais recebem 404 `LINK_PREVIEW_NOT_FOUND`.

## Configuração nova do `chat-api`

| Variável | Padrão | Uso |
| --- | --- | --- |
| `CHAT_LINK_PREVIEW_ENABLED` | `true` | Desliga a busca e a imagem ([pesquisa, R6](research.md#r6-proteções-da-busca)) |
| `CHAT_LINK_PREVIEW_TTL_SECONDS` | 3600 | Validade da prévia pendente |
| `CHAT_LINK_PREVIEW_MAX_PER_MINUTE` | 20 | Pedidos por colaborador por minuto |
| `CHAT_LINK_PREVIEW_IMAGE_MAX_PER_MINUTE` | 60 | Imagens buscadas na origem por colaborador por minuto (`getLinkPreviewImage`) |
| `CHAT_LINK_PREVIEW_PAGE_TIMEOUT_SECONDS` | 2.5 | Tempo total da busca da página |
| `CHAT_LINK_PREVIEW_PAGE_MAX_BYTES` | 524288 | Bytes lidos da página |
| `CHAT_LINK_PREVIEW_IMAGE_TIMEOUT_SECONDS` | 3.0 | Tempo total da busca da imagem |
| `CHAT_LINK_PREVIEW_IMAGE_MAX_BYTES` | 5242880 | Bytes da imagem na origem |
| `CHAT_LINK_PREVIEW_MAX_REDIRECTS` | 3 | Redirecionamentos por busca |
| `CHAT_LINK_PREVIEW_BLOCKED_HOSTS` | vazio | Domínios do SURA, separados por vírgula, com os subdomínios |
| `CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS` | vazio | Só em `local` e `test`; fora deles, a carga recusa |
