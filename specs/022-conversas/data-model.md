# Modelo de dados: Conversas — 1 pra 1, grupos e canais

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-01

Banco lógico `sura_chat`, do `chat-api` (ADR-001), com migrações em Alembic. Identificadores são UUID gerados pelo serviço e expostos como texto opaco. Datas em `timestamptz`, UTC. As decisões estão na [pesquisa](research.md).

O Chat **não guarda** nome, foto, cargo, propriedade, e-mail nem telefone de colaborador: eles são resolvidos na consulta (pesquisa, R4). O único dado copiado de outro serviço é a situação e a lotação do colaborador em `chat_members`, com a origem e a atualização descritas abaixo (constituição, princípio III).

## `chat_members` — situação do colaborador no Chat

Cópia mínima do Serviço de Usuários, usada para decidir a participação nos canais automáticos.

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `user_id` | texto, PK | Identificador do usuário no Serviço de Usuários |
| `status` | texto | `active` ou `inactive` |
| `property_id` | texto, nulo | Propriedade da lotação vigente; nulo sem lotação (por exemplo, o `admin` inicial) ou inativo |
| `effective_at` | timestamptz | Momento da mudança no Serviço de Usuários (`effectiveAt` de `syncChatMember`) ou da leitura, na correção no acesso e na reconciliação |
| `updated_at` | timestamptz | Última gravação |

- **Origem:** Serviço de Usuários, pelo aviso `syncChatMember`, pela correção no acesso (`lookupUserDirectory`) e pela rotina de reconciliação (`listUserDirectory`).
- **Atualização:** só aplica o estado recebido se `effective_at` for igual ou mais novo que o gravado. Colaborador sem linha é tratado como não ativo.
- Situações de Usuários diferentes de `active` e `inactive` (convite, autocadastro pendente, bloqueado) não são enviadas pelo `users-api`, e o colaborador nessas situações não tem linha ou fica como estava (contrato de Chat, `x-sura-pendencias`).

## `conversations` — conversa

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `id` | uuid, PK | |
| `type` | texto | `direct`, `group` ou `channel` |
| `channel_kind` | texto, nulo | `general`, `property` ou `manual` quando `type = channel`; nulo nos outros tipos |
| `property_id` | texto, nulo | Só quando `channel_kind = property` |
| `name` | texto, nulo | Só em `group` e `channel_kind = manual`: de 1 a 80 caracteres, sem espaços nas pontas; repetição permitida |
| `direct_key` | texto, nulo | Só em `direct`: os dois `user_id` em ordem crescente, separados por `:` |
| `created_by` | texto, nulo | Quem criou; nulo nos canais automáticos |
| `created_at` | timestamptz | |
| `last_activity_at` | timestamptz | Ordem da lista de conversas. Começa em `created_at`; a SPEC-024 atualiza a cada mensagem |
| `last_message_at` | timestamptz, nulo | Preenchida pela SPEC-024. Na conversa 1 pra 1, a conversa só aparece para quem não a criou quando não é nula |

Restrições:

- `CHECK` de coerência entre `type`, `channel_kind`, `property_id`, `name` e `direct_key`;
- índice único parcial em `channel_kind` onde `channel_kind = 'general'`: um canal geral só (FR-004);
- índice único parcial em `property_id` onde `channel_kind = 'property'`: um canal por propriedade (FR-005);
- índice único parcial em `direct_key` onde `type = 'direct'`: uma conversa por par (FR-002);
- índice em `(last_activity_at DESC, id DESC)` para a paginação por cursor.

A primeira migração cria a linha do canal geral.

## `conversation_participants` — período de participação

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `id` | uuid, PK | |
| `conversation_id` | uuid, FK `conversations` | |
| `user_id` | texto | |
| `role` | texto | `owner` ou `member`. `owner` só em `group` e `channel_kind = manual` |
| `can_publish` | booleano | Só tem efeito no canal manual: verdadeiro para o dono e para quem ele liberou. Nas demais conversas, a regra de quem escreve é a da [pesquisa, R7 e R15](research.md) |
| `joined_at` | timestamptz | Início do período |
| `left_at` | timestamptz, nulo | Fim do período; nulo no período vigente |
| `left_reason` | texto, nulo | `left`, `removed`, `transferred` ou `inactivated` |
| `removed_by` | texto, nulo | Quem removeu, quando `left_reason = removed` |

Restrições:

- índice único parcial em `(conversation_id, user_id)` onde `left_at IS NULL`: um período vigente por pessoa e conversa;
- índice único parcial em `conversation_id` onde `role = 'owner' AND left_at IS NULL`: um dono vigente por conversa;
- índice em `(user_id, left_at)` para a lista de conversas e a correção no acesso.

### Transições

```text
          entrar (criação, adição, sincronização)
 (nenhum) ───────────────────────────────────────▶ vigente (left_at nulo)
                                                     │
      sair · ser removido · transferência · inativação
                                                     ▼
                                              encerrado (left_at preenchido)
                                                     │
              voltar (adição, transferência de volta, reativação)
                                                     ▼
                                         novo período vigente (nova linha)
```

| Evento | Efeito |
| --- | --- |
| Colaborador passa a `active` (`syncChatMember`) | Abre período no canal geral e, com `propertyId`, no canal da propriedade (criado se não existir) |
| Troca de `propertyId` | Encerra o período no canal da propriedade antiga (`transferred`) e abre no da nova |
| Colaborador passa a `inactive` | Encerra todos os períodos vigentes em grupos e canais (`inactivated`). Nos grupos e canais manuais em que era dono, o participante vigente com o `joined_at` mais antigo vira dono, na mesma transação. As conversas 1 pra 1 ficam como estão (DEC-007 q2) |
| Reativação (`status` volta a `active`) | Abre período só nos canais automáticos; grupos e canais manuais não voltam (DEC-007 q2) |
| Dono sai com sucessor | Encerra o período do dono (`left`) e muda o `role` do sucessor para `owner`; no canal manual, o sucessor passa a publicar |
| Último participante sai | Encerra o período; sem nenhum período vigente, a conversa não aparece para ninguém |

## `conversation_history` — histórico funcional

Só inclusão e leitura para o usuário de banco da aplicação (ADR-029). Gravado na mesma transação da alteração.

| Coluna | Tipo | Regras |
| --- | --- | --- |
| `id` | uuid, PK | |
| `conversation_id` | uuid, FK `conversations` | |
| `action` | texto | `conversationCreated`, `participantAdded`, `participantRemoved`, `participantLeft`, `participantJoined`, `participantDeparted`, `ownerChanged`, `publisherGranted`, `publisherRevoked` |
| `actor_user_id` | texto, nulo | Quem fez; nulo nas entradas e saídas automáticas |
| `subject_user_id` | texto, nulo | Quem foi afetado; nulo em `conversationCreated` |
| `reason` | texto, nulo | Em `participantJoined` e `participantDeparted`: `activation`, `transfer`, `inactivation` ou `reactivation`; em `ownerChanged`: `ownerLeft` ou `ownerInactivated` |
| `occurred_at` | timestamptz | |
| `correlation_id` | texto, nulo | Identificador de correlação da requisição ou da rotina |

Índice em `(conversation_id, occurred_at DESC, id DESC)`.

Quem consulta vê só os itens com `occurred_at` dentro dos próprios períodos de participação (DEC-017 q3).

## Perfil exibido (`ChatProfile`) — não persistido

Montado na consulta (pesquisa, R4):

| Campo | Origem |
| --- | --- |
| `id`, `name`, `status` | `listUserDirectory` ou `lookupUserDirectory` (Usuários). `status` é `active` ou `inactive`; qualquer situação diferente de `active` aparece como `inactive` |
| `photoUrl` | `issueFileReadUrl` (Arquivos), a partir de `photoFileId`; ausente sem foto ou com Arquivos indisponível |
| `jobTitle` | `lookupJobTitlesByIds` (Estrutura Organizacional), a partir de `jobTitleId` |
| `property` | `lookupPropertiesByIds` (Estrutura Organizacional), a partir de `propertyId` |

Nunca entram: e-mail, telefone, CPF, endereço (FR-003, SC-003).

## Permissões registradas

| Código | Escopos aceitos | Descrição no catálogo |
| --- | --- | --- |
| `chat.generalChannel.publish` | nenhum | Publicar no canal geral do Chat |
| `chat.channels.create` | nenhum | Criar canais com participantes selecionados no Chat |
| `chat.channels.manage` | nenhum | Gerenciar participantes e quem publica em qualquer canal do Chat criado manualmente |
