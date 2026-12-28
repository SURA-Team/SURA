# Pesquisa: Menções, reações, citações, threads, figurinhas e criar tarefa pelo Chat

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md)

Cada item traz a decisão, o motivo e as alternativas. A numeração das decisões novas (N1 a N14) está em [plan.md](plan.md#decisões-técnicas).

## R1. Reações: tabela, regras e validação do emoji

- **Decisão (N1, N12):** tabela `message_reactions` com chave `(message_id, user_id)` e a coluna `emoji`. `PUT .../reaction` grava ou troca na mesma instrução (`INSERT ... ON CONFLICT (message_id, user_id) DO UPDATE`); o mesmo emoji de novo não muda nada e não gera evento. `DELETE` retira; sem reação, 204 sem evento.
- **Quem reage:** participante vigente, com a mensagem visível pelo período dele (`visible_ranges`, DEC-017 q3), a mensagem não excluída e a conversa que aceita ação: na conversa só leitura (`readOnly`) ou na 1 pra 1 com a restrição de `viewer.publishRestriction`, 409 `CONVERSATION_ACTION_NOT_ALLOWED`. Quem só lê o canal geral reage, porque a regra **não** olha `canPublish` (DEC-003 q2). Conversa de que a pessoa não participa hoje: 404 `CONVERSATION_NOT_FOUND`; mensagem inexistente, de antes da entrada ou excluída: 404 `MESSAGE_NOT_FOUND`, como em fixar e favoritar (SPEC-034).
- **Validação do emoji sem dependência:** a biblioteca padrão não tem a propriedade "emoji". Regra: o valor tem de 1 a 16 pontos de código; cada ponto tem categoria Unicode `So` (símbolo, onde ficam os emojis), `Sk` (tom de pele), `Cf` só se for a junção `U+200D`, `Mn` só se for o seletor de variação `U+FE0F` ou o `U+20E3` (teclado), ou for um dos indicadores regionais (bandeiras, `U+1F1E6` a `U+1F1FF`) e um dígito, `#` ou `*` seguido de `U+FE0F`/`U+20E3`. Letra, número solto, espaço e controle são recusados com 400. A regra deixa passar um símbolo que não é emoji (por exemplo `©`): é aceitável, porque nada executa o valor e o aparelho só o desenha. A função fica em `domain/reaction.py`, com teste de tabela.
- **Contagem e ordem:** `reactions` na mensagem é a soma por emoji, ordenada por contagem decrescente e, em empate, pela primeira reação mais antiga. A contagem de uma página de mensagens vem de uma consulta agregada por `message_id IN (...)`, sem uma consulta por mensagem (índice em `message_id`).
- **Quem reagiu:** `listMessageReactions` devolve `summary` (todos os emojis, para as abas do CHAT 30.04) e `items` (da reação mais recente para a mais antiga), com cursor `(reacted_at, user_id)` e o perfil pelo cache de `lookupUserDirectory`. Reação de quem saiu continua visível (N13).
- **Alternativas:** tabela `(message_id, emoji, user_id)` com restrição de unicidade só por pessoa, que exigiria um índice único parcial (mais frágil); biblioteca `emoji`/`regex` para validar (dependência nova sem necessidade, princípio IX); aceitar qualquer texto curto (o aparelho mostraria lixo).

## R2. Evento de reação e o SC-001

- **Decisão (N2):** novo evento `message.reactionsUpdated` com `conversationId`, `messageId`, `reactions` (emoji e contagem, sem `reactedByMe`) e `actor` (`userId` e o emoji que ficou, ou nulo ao retirar). O aparelho que reagiu acerta `reactedByMe` pelo `actor`; os outros só trocam as contagens. Enviado depois do commit, pelo mesmo caminho dos avisos do `chat_realtime` (aviso `reactionsUpdated` ao lado de `messageUpdated`), às conexões abertas dos participantes que podem ler a mensagem (`joined_at <= created_at`), inclusive as do autor da reação. Sem conexão local aberta, nada é lido no banco.
- **Motivo:** o T2 manda reusar `message.updated` para o que todos veem. Mas o `message.updated` monta uma `Message` por destinatário (perfil do autor, marcas, prévia de link, recibos), e o canal geral é o caso em que a maioria só reage. O evento leve evita esse custo e cabe com folga no SC-001 (2 s).
- **Garantias:** o aviso chega depois do commit e na ordem dos commits (SPEC-024, R2), então as mudanças da mesma mensagem chegam em ordem. A entrega é de no máximo uma vez; a recuperação é a mesma da edição: ao reconectar, o aparelho busca de novo a página mais recente da conversa aberta, que traz `reactions`.
- **Medida do SC-001:** o teste de integração mede o tempo entre a resposta do `PUT` e a chegada do evento a 3 conexões; a meta de projeto é p95 abaixo de 500 ms.
- **Alternativas:** `message.updated` (descartado acima; é o caminho de volta se o Tech Lead vetar); consulta periódica das contagens pelo aparelho (atraso e custo).

## R3. Menções

- **Decisão (N3, N4):** `SendMessageInput.mentions` é uma lista de até 50 itens `{type: user | everyone, userId?, offset, length}`; o servidor guarda a lista em `messages.mentions` (JSONB) e a devolve em `Message.mentions`. `offset` e `length` contam pontos de código Unicode do `body`, o que o aparelho já sabe calcular (a SPEC-032 usa a mesma contagem).
- **Validação, em `domain/mention.py`:** o trecho `body[offset:offset+length]` começa com `@`; os trechos não se sobrepõem e cabem no `body`; `type: user` exige `userId` de participante vigente da conversa que não seja o autor (senão 400 com `details.reason = mention_not_participant`, sem dizer se a pessoa existe); `type: everyone` não leva `userId`. `@todos` só em grupo e canal; na 1 pra 1, 403 `MENTION_NOT_ALLOWED` com `details.reason = everyone_not_allowed`, como no contrato oficial. **Em canal, `@todos` só de quem publica**: a regra do envio (`canPublish`) já recusa quem não publica antes de a mensagem existir, e a validação confere de novo, com 403 `MENTION_NOT_ALLOWED` e `details.reason = everyone_not_allowed`, caso a regra do envio mude (SC-003). Texto com `@` e sem item em `mentions` é texto comum, e a pessoa fora da conversa não vira menção (cenário 2.5).
- **Pessoa de perfil restrito, que saiu ou ainda não entrou:** a de perfil restrito que participa vale como qualquer uma (caso de borda); quem saiu depois fica no texto, sem aviso novo, porque o aviso é decidido no envio, só entre os participantes vigentes.
- **Entrega à SPEC-028 (R12 dela):** o resultado do envio ganha `mentioned_user_ids` (os `type: user`, só participantes vigentes) e `mentions_everyone`. `decide_message_push` já os recebe; a 030 os preenche e testa de ponta a ponta com conversa silenciada (SC-002). A menção fura o silêncio na regra da 028; esta spec não decide push.
- **Edição:** `EditMessageInput.mentions` reenvia a lista do texto novo, com a mesma validação; ausente, as menções saem. A edição não gera aviso (a edição não gera push em nenhuma spec) e não avisa quem entrou na menção só pela edição (pendência 5 da PO).
- **Busca e prévias:** o `body` guarda o texto como escrito, com o `@nome`; a busca da SPEC-033 o trata como texto comum e a prévia da lista também.
- **Alternativas:** marcador no corpo (`@[id]`), que suja o texto, a busca e o push; derivar a menção do nome digitado, que erra com nomes repetidos; tabela própria de menções, sem consulta que a peça hoje.

## R4. Citação

- **Decisão (N5):** coluna `messages.reply_to_message_id`, sem chave estrangeira (a mensagem citada pode ser expurgada, e a citação passa a `unavailable`). O envio confere que a citada existe na mesma conversa, é visível ao autor pelo período dele e não está excluída; senão 404 `MESSAGE_NOT_FOUND`.
- **Leitura:** `replyTo` é montado na hora, com um lote por página (uma consulta `WHERE id IN (...)` das citadas): `messageId`, `seq`, `author`, `kind` e `excerpt` (120 caracteres, sem marcação, pelo `strip_markdown` da SPEC-032; sem excerto em figurinha e aviso). Citada excluída: só `deletion` (cenário 3.3). Citada de antes da entrada de quem lê, ou expurgada: só `unavailable: true`, sem autor nem trecho (DEC-017 q3). O salto usa o `seq` e o `aroundSeq` da SPEC-026.
- **Alternativa:** copiar o trecho no envio (vazaria texto apagado, contra o ADR-059).

## R5. Thread

- **Decisão (N6, N7):** `messages.thread_root_id`, um nível: a raiz não pode ser ela mesma uma resposta em thread, e citar e responder em thread são excludentes (400 se vierem juntos). A resposta usa o `seq` da conversa e sai por `message.created`; quem só lê o canal geral recebe 403, como no envio comum; raiz excluída, invisível ao autor ou inexistente: 404 `MESSAGE_NOT_FOUND`.
- **Fora da lista principal:** `listConversationMessages` (inclusive `aroundSeq`, `beforeSeq` e `afterSeq`) filtra `thread_root_id IS NULL`, e o `seq` continua sem lacunas na sequência real; o aparelho, ao ver um salto de `seq` por causa de thread, não busca a lacuna, porque `message.created` de resposta em thread chega mesmo assim e é guardado no armazém da thread. A recuperação ao reconectar, por `afterSeq`, não traz respostas em thread; o aparelho as recarrega quando a thread é aberta.
- **Contagem:** `thread.replyCount` na raiz é uma agregação em lote (`GROUP BY thread_root_id`) por página, só das respostas não excluídas e visíveis pelo período de quem lê. Cada resposta nova reenvia a raiz por `message.updated` (a contagem é a mesma para todos, então não há nada por destinatário além do que o `message.updated` já faz).
- **Rota:** `GET .../messages/{id}/thread` devolve a raiz e as respostas da mais antiga para a mais recente, por cursor `(seq)`. A raiz excluída abre a thread com o aviso de exclusão, e as respostas continuam (a spec não pede o contrário); não aceita resposta nova.
- **Plateia do aviso:** o resultado do envio ganha `thread_audience_user_ids`: o autor da raiz, os autores das respostas anteriores e os mencionados, todos vigentes, menos o autor da resposta. A SPEC-028 recebe a entrada e, para resposta em thread, só avisa essa plateia (N7). Conversa silenciada continua silenciando, salvo a menção.
- **Fora do contador:** a resposta em thread sai da prévia da última mensagem, do `hasUnread` e do contador da SPEC-028 (`last_seq − last_read_seq` passa a contar só `thread_root_id IS NULL`), para não aparecer como não lida uma mensagem que a pessoa nunca vê na lista. O recibo de leitura da SPEC-025 não muda.
- **Canal geral:** quem não publica não envia mensagem, então também não responde em thread (FR-005).
- **Alternativas:** segunda numeração por thread (quebra a recuperação por `seq`); contar a resposta no contador (avisa quem não está na thread); thread de vários níveis (a spec descreve um).

## R6. Figurinhas

- **Decisão (N8):** `kind: sticker`, `stickerId` de uma lista fechada de 8 ids em `domain/sticker.py` (`sura-01` a `sura-08`, provisórios até a UX/UI exportar os PNG, DEC-089 q2), sem `body`. Id fora da lista: 400. O PNG é ativo do aplicativo; o servidor não guarda nem serve imagem, então não há bucket, quarentena nem URL assinada. Acrescentar uma figurinha é acrescentar um id e um PNG.
- **Efeitos:** não é editável (409 `KIND_NOT_EDITABLE`, o mesmo código da SPEC-029), pode ser excluída, favoritada, fixada e usada como citação, e não entra na busca (`search_text` nulo). A prévia e o texto do push (o push nunca leva conteúdo) são tema da SPEC-028 e da pendência 6 da PO.
- **Alternativa:** servir os PNG pelo Serviço de Arquivos (complexidade sem ganho para um pacote fixo).

## R7. Criar tarefa pelo Chat: aviso e link da origem

- **O que já existe (SPEC-035):** o formulário `/tasks/new` recebe o texto e a origem (`conversationId` e `messageId`), a criação grava `source` e o aparelho volta à conversa depois de salvar. Esta spec não mexe nisso; acrescenta a ação na mensagem, o `/tarefa`, o aviso e o link.
- **Aviso (N9):** depois de `createTask`, o aparelho chama `publishTaskNotice` na conversa. O Chat chama `getTaskSummary` no `tasks-api` com o token de serviço (ADR-031) e confere: a tarefa existe e não é lembrete, que só quem criou pode ver (ADR-047, item 4), e o `tasks-api` responde 404 nos dois casos; `createdById` é quem pede; `createdAt` é de no máximo 10 minutos; havendo `source`, o `conversationId` é desta conversa. Falha de qualquer um: 404 `TASK_NOT_FOUND`, sem dizer qual. Passou, grava a mensagem `kind: taskCreated`, de autoria de quem criou, com `task_id` e o título naquele momento, e a entrega por `message.created`. A tabela `task_notices` guarda `(conversation_id, task_id)` único, o que torna a repetição idempotente (200 com o aviso já gravado).
- **Dado replicado (princípio III):** o título da tarefa é copiado uma vez, na criação do aviso, de `getTaskSummary`, e nunca mais atualizado: o aviso conta um fato ("criou a tarefa X"), e renomear a tarefa não reescreve a conversa. Quem abre o aviso vai à tarefa, que mostra o título atual, sob a regra de acesso do Gerenciamento de Tarefas. Se a tarefa for excluída, o aviso permanece com o título da época.
- **Quem pode avisar:** conversa em que a pessoa participa e pode publicar; conversa só leitura ou canal sem permissão: 409. O aviso não é "mensagem do usuário": não é editável, pode ser excluído por quem tem a regra de exclusão da SPEC-031 e não entra no contador de não lidas como mensagem de texto (entra como mensagem comum, porque é um fato novo na conversa).
- **Link da origem (N10):** `GET .../messages/{id}/reference` devolve `seq` e a situação (`available`, `deleted`, `removed`), sem conteúdo. O `TaskSourceLink` da SPEC-035 chama essa rota: 200, mostra o link (e o aviso da SPEC-031 quando apagada ou removida); 404, mostra só "Mensagem do Chat" (TAR 35.17). O 404 é igual para conversa que a pessoa não integra, mensagem de antes da entrada e mensagem inexistente (ADR-019). Quem saiu da conversa abre a mensagem que viu no período (ADR-042, item 6).
- **Permissão de criar tarefa (FR-008):** é do `tasks-api` (`tasks.tasks.create`); o aparelho esconde a ação sem a permissão e trata o 403 (CHAT 30.19). O Chat não duplica a regra.
- **Alternativas:** o `tasks-api` chamar o Chat para publicar o aviso (acoplaria o serviço de tarefas ao Chat); o aparelho enviar o título (qualquer um avisaria o que quisesse).

## R8. O comando `/tarefa`

- **Decisão (N11):** o campo de mensagem lê, no aparelho, o texto que começa com `/` e uma palavra. `/tarefa texto` abre `/tasks/new` com o texto e sem origem de mensagem (não há mensagem de origem), e nada é enviado até concluir ou cancelar (cenário 5.2). Qualquer outra palavra depois da barra, como `/tarefas`, mostra o aviso de comando inexistente, não envia e mantém o texto (cenário 5.5). A lista de comandos é uma constante do aplicativo (`command-model.js`).
- **Sem origem de mensagem:** a tarefa do `/tarefa` não tem `source`; o aviso `publishTaskNotice` ainda vale (a conferência da conversa só se aplica quando há `source`), e o aviso leva ao `taskId`.
- **Motivo:** é atalho de tela, sem regra de negócio no servidor (princípio VIII). Quem mandar um texto com barra direto pela API envia texto comum.
- **Alternativa:** o servidor recusar mensagens que começam com `/` e não são comandos (quebraria texto legítimo, como caminhos de arquivo).

## R9. Excluir, expurgar e quem entrou depois

- **Exclusão (SPEC-031):** a mensagem excluída devolve só o aviso e `threadRootId`; nenhuma reação, menção, citação, figurinha nem título. As linhas de `message_reactions` ficam até o expurgo, e a contagem deixa de ser devolvida; reação nova: 404 `MESSAGE_NOT_FOUND`. O evento `message.reactionsUpdated` não sai para mensagem excluída.
- **Expurgo (ADR-059):** `message_reactions.message_id` tem `ON DELETE CASCADE`, então o `MessagePurgeExtension.before_delete` não precisa de código novo; um teste confere. `reply_to_message_id` e `thread_root_id` não têm chave estrangeira: a citação passa a `unavailable`, e as respostas de uma raiz expurgada saem de todas as listas (a thread responde 404).
- **Quem entrou depois (DEC-017 q3):** as reações de uma mensagem que a pessoa vê são todas visíveis; a citação de mensagem anterior à entrada vira `unavailable`; a contagem da thread conta só as respostas que ela vê; `getMessageReference` responde 404 para mensagem de antes da entrada.

## R10. Logs, auditoria e privacidade

- **Logs (princípio V):** `chat_reaction` (ação: `set`, `change`, `remove`; sem o emoji), `chat_mention_check` só em recusa (motivo), `chat_thread_open`, `chat_task_notice` (resultado: `created`, `repeated`, `rejected`, `unavailable`) e `chat_message_reference` (resultado), todos em JSON, com a correlação, o identificador da conversa e da mensagem, e nunca o texto, o excerto, o emoji nem o título da tarefa.
- **Auditoria:** reagir, mencionar, responder e avisar tarefa não são eventos do ADR-008. A recusa de `getTaskSummary` por serviço não permitido já cai no evento de segurança do `tasks-api`.
- **LGPD:** a reação liga uma pessoa a um emoji numa mensagem e é visível aos participantes por desenho da spec (FR-001). O título no aviso é texto de trabalho que o autor já tornou visível a todos ao pedir o aviso.

## R11. Aplicativo

- **Ações da mensagem (CHAT 30.01):** reagir, responder, responder em tópico, criar tarefa e copiar texto, mais as ações já existentes; o que o servidor recusaria não aparece (sem `canPublish`, sem resposta e sem thread; sem `@todos` para quem não publica no canal; CHAT 30.09). Sem conexão, reagir, mencionar e criar tarefa ficam indisponíveis (CHAT 30.21).
- **Menção no campo:** ao digitar `@`, a lista vem dos participantes da conversa (`listConversationParticipants`, que já pagina), filtrada no aparelho; `@todos` aparece só em grupo e canal onde a pessoa publica. Ao escolher, o aparelho insere `@Nome` e guarda `{userId, offset, length}`; ao editar o texto, os itens cujo trecho foi alterado saem da lista.
- **Citação e thread:** a citação mostra autor e excerto e leva à original pelo `aroundSeq`; a thread tem tela própria (CHAT 30.12 a 30.14) com `listThreadMessages` e o campo de resposta; a contagem aparece na mensagem de origem (CHAT 30.15).
- **Tempo real:** `message.reactionsUpdated` troca as contagens da mensagem na tela; `message.created` de resposta em thread vai ao armazém da thread e não à lista principal.
- **Origem da tarefa:** o `TaskSourceLink` passa a consultar `getMessageReference` antes de mostrar o link.
