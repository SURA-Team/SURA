# Pesquisa: Conversas — 1 pra 1, grupos e canais

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-01

As decisões de produto estão na spec e na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): DEC-003, DEC-007 q2, DEC-015, DEC-017 q2 e q3. As de mão única ficam no [ADR-042 — Canais automáticos e participação nas conversas do Chat](../../docs/02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md), escrito nesta branch. Aqui ficam só as decisões técnicas do plano. Não restou nenhum `NEEDS CLARIFICATION`. Os pontos que a spec não cobria, já decididos, estão em [R15](#r15-pontos-que-a-spec-não-cobria-decididos-em-2026-12-01).

## R1. Serviço novo `chat-api`

- **Decisão:** um serviço novo em `services/chat-api`, pacote `chat_api`, com o padrão interno dos serviços Python (`api`, `application`, `domain`, `infrastructure`), banco lógico próprio `sura_chat` (ADR-001), migrações com Alembic e as mesmas dependências do `org-api`: FastAPI, SQLAlchemy 2, psycopg 3, httpx, uvicorn e `sura-common`. No ambiente local, porta interna `8040`, acesso pelo gateway, como o `org-api` e o `files-api`.
- **Motivo:** o Serviço de Chat está previsto no [HLD geral do SURA, seção 5.3](../../docs/02-arquitetura/hld/hld-geral-sura.md#53-microsserviços), dono de conversas, participantes, mensagens e histórico. As SPEC-023 a SPEC-034 crescem sobre ele.
- **Alternativas:** pôr as conversas no `users-api`, recusado porque o HLD separa os domínios, e o Chat terá WebSocket, volume e escala próprios.

## R2. Participação guardada no Chat, com períodos

- **Decisão:** toda participação, inclusive nos canais automáticos, é uma linha de `conversation_participants`, com `joined_at` e `left_at`. Uma pessoa que sai e volta ganha um período novo. A participação vigente é a de `left_at` nulo, no máximo uma por pessoa e conversa (índice único parcial).
- **Motivo:** a DEC-017 q3 (quem entra só vê dali em diante) e a q2 (quem sai lê até a data de saída) dependem da data de entrada e de saída em cada conversa. Com a participação guardada, a lista de conversas, a autorização e a distribuição das mensagens (SPEC-024) leem só o banco do Chat, sem consultar o Serviço de Usuários a cada mensagem.
- **Alternativas:** calcular a participação nos canais automáticos a partir da lotação no Serviço de Usuários, a cada consulta. Recusado porque exigiria o histórico de lotações de Usuários para a DEC-017, poria o Serviço de Usuários no caminho de cada mensagem e não dá a lista de destinatários para distribuir uma mensagem do canal geral.

## R3. Sincronização da participação com a lotação

A lotação, a transferência e a inativação são do Serviço de Usuários (ADR-016). Sem mensageria na arquitetura inicial ([HLD, seção 5.4](../../docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços)), o Chat fica sabendo das mudanças de três formas complementares:

1. **Aviso do Serviço de Usuários.** Operação interna `syncChatMember` (`PUT /chat/members/{userId}`) no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), com o **estado atual** do colaborador (`status` `active` ou `inactive`, `propertyId` e `effectiveAt`), e não com o evento. O `users-api` chama depois do commit de `completeMyRegistration` (o colaborador passa a `active`), `transferUser` (troca de propriedade) e `inactivateUser` (depois de confirmada a revogação das sessões). Fica fora a reativação, que ainda não existe no `users-api`: a operação de reativação, quando for implementada (ADR-034), também chama `syncChatMember`.
2. **Correção no acesso.** Em `listConversations`, o Chat confere a situação e a lotação do próprio colaborador em `lookupUserDirectory` e corrige a participação dele, se o aviso não tiver chegado. É o que garante o SC-002 ("antes do próximo acesso").
3. **Rotina de reconciliação.** `chat-member-reconciliation`, um processo em laço como o `files-quarantine`, percorre `listUserDirectory` (todos os ativos) e o cadastro de membros do Chat a cada `CHAT_RECONCILIATION_INTERVAL_SECONDS` (padrão 900) e corrige as diferenças. Ela também faz a carga inicial, quando o Chat entra no ar com colaboradores já cadastrados.

- **Idempotência e ordem:** `syncChatMember` aplica o estado, e não um delta. Repetir a chamada não muda nada. Um aviso com `effectiveAt` mais antigo que o último aplicado ao colaborador é ignorado, para que uma retentativa atrasada não desfaça uma transferência mais nova.
- **Falha do Chat:** o `users-api` não falha a operação dele se o Chat não responder. Ele tenta até 3 vezes, com timeout de 2 segundos e circuit breaker (HLD, seção 5.4), registra `chat_member_sync_failed` no log, com a correlação, e segue. A correção no acesso e a reconciliação fecham a diferença. A lotação é do Serviço de Usuários, e o Chat não deve impedir uma inativação nem uma transferência.
- **Prazo da atualização (FR-005 e SC-002):** com o aviso entregue, a participação muda na hora, como pede o FR-005. Se o aviso falhar, o próprio colaborador já vê a participação certa no próximo acesso (SC-002), e os demais participantes a veem corrigida em até um intervalo da reconciliação, 15 minutos por padrão. A descrição do PR registra esse limite (T084).
- **Por que não antes do commit, como a invalidação do cache de autorização na transferência:** se o commit falhar depois do aviso, o Chat ficaria com uma lotação que não aconteceu. Com o estado atual enviado depois do commit, o pior caso é um atraso, corrigido pela reconciliação.
- **Alternativas:** fila (SQS ou EventBridge), recusada porque mensageria exige ADR novo (HLD, seção 5.4) e o volume não pede; tabela de saída (*outbox*) no `users-api`, recusada por exigir um processo novo no `users-api` para o mesmo resultado da reconciliação; só a reconciliação periódica, recusada porque o colaborador transferido continuaria no canal da propriedade antiga por até 15 minutos.

## R4. Nome, foto, cargo e propriedade resolvidos na consulta

- **Decisão:** o Chat não guarda nome, foto, cargo nem propriedade dos colegas. A cada resposta que mostra um colaborador, monta o perfil (`ChatProfile`) com:
  - `listUserDirectory` e `lookupUserDirectory`, operações internas novas no [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), que devolvem `id`, `name`, `status`, `photoFileId`, `propertyId` e `jobTitleId`, sem e-mail, telefone nem CPF;
  - `lookupPropertiesByIds` e `lookupJobTitlesByIds`, operações internas novas no [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), para os nomes da propriedade e do cargo e a situação da propriedade;
  - `issueFileReadUrl` do [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml), que passa a ter o `chat` como consumidor, para a URL assinada da foto (ADR-015).
- **Cache:** em memória, por processo, com validade de 60 segundos para perfis e nomes e de 10 minutos para a URL da foto, que vale 15 minutos (ADR-015). Sem Redis nesta spec.
- **Efeito do cache:** uma mudança no Serviço de Usuários, como a inativação de um colega, pode levar até 60 segundos para aparecer no perfil exibido, no `readOnly` e no `viewer.canPublish` da conversa 1 pra 1. Duas regras evitam que o atraso vire erro:
  - a correção da participação (no acesso e na reconciliação) usa como `effectiveAt` o momento em que o cadastro foi lido no Serviço de Usuários, e não o de agora. Assim, um cadastro guardado no cache nunca desfaz um aviso `syncChatMember` mais novo;
  - o envio de mensagens (SPEC-024) confere no servidor a situação do colega na hora do envio, sem o cache.
- **Indisponibilidade:** sem Estrutura Organizacional ou sem Arquivos, o perfil volta sem cargo, propriedade ou foto, como a foto da propriedade no ADR-015. Sem o Serviço de Usuários, as operações que mostram ou validam colaboradores respondem HTTP 503 `SERVICE_UNAVAILABLE`.
- **Motivo:** segue a decisão do Tech Lead de 2026-10-06, registrada em `OfficialLinkDetail` do contrato de Usuários ("Nada é replicado"). Os nomes mudam em outros serviços (edição do perfil, propriedade e cargo renomeados), e uma réplica no Chat pediria um aviso a cada mudança dessas.
- **Por que Estrutura Organizacional, e não o `users-api`, resolve os nomes:** o `users-api` resolve os nomes do vínculo chamando Estrutura com o token do usuário e a permissão dele. Numa chamada entre serviços não há token de usuário, e o colaborador comum não tem `structures.properties.read`. As consultas internas novas seguem o padrão de `lookupUsersByIds` (até 100 identificadores, inexistentes fora da lista).
- **Alternativas:** réplica dos perfis no Chat, recusada pelo motivo acima; ampliar `lookupUsersByIds`, recusado porque o item exige `managerCandidate`, calculado pelas permissões, que o Chat não usa.

## R5. Canal geral e canal da propriedade

- **Canal geral:** criado pela primeira migração do `chat-api`, uma linha só (índice único parcial em `channel_kind = 'general'`). Participam todos os membros com situação `active`.
- **Canal da propriedade:** criado pelo Chat na primeira sincronização de um colaborador lotado na propriedade (índice único em `property_id`). Antes disso, ninguém o veria. O cenário 2 da história 2 ("propriedade nova ativa passa a ter canal, com os lotados nela") se cumpre quando o primeiro colaborador é lotado.
- **Nome e situação:** o nome é o da propriedade, e o canal fica só leitura com a propriedade inativa. Os dois vêm de `lookupPropertiesByIds` na consulta (R4), sem aviso de Estrutura Organizacional ao Chat. A propriedade só é inativada sem colaboradores vinculados (`PROPERTY_HAS_LINKED_USERS`), então o canal de uma propriedade inativa já está sem participantes quando ela é inativada. Reativada a propriedade, o canal volta a receber os lotados, com o histórico preservado.
- **Sem canal por setor** (DEC-003 q1, FR-006).
- **Alternativas:** aviso de Estrutura Organizacional ao Chat na criação, edição e inativação da propriedade, recusado porque o canal sem participantes não precisa existir e a situação pode ser lida na consulta.

## R6. Conversa 1 pra 1

- **Decisão:** `openDirectConversation` (`POST /chat/direct-conversations`) devolve a conversa existente com o colega (HTTP 200) ou a cria (HTTP 201). A unicidade do par (FR-002) é garantida no banco por `direct_key`, os dois identificadores em ordem, com índice único. A criação concorrente cai na conversa já existente.
- **Visibilidade:** a conversa aparece para quem a abriu desde a abertura e, para o outro colaborador, só depois da primeira mensagem, quando `last_message_at` é preenchido pela SPEC-024. É o que o cenário 2 da história 1 descreve ("a primeira mensagem cria a conversa").
- **Recusas:** consigo mesmo, HTTP 400 `VALIDATION_ERROR`; colega inativo, inexistente ou ainda não ativo, sem conversa existente, HTTP 409 `CONVERSATION_USER_UNAVAILABLE` (DEC-007 q2). Com conversa existente, ela é devolvida mesmo com o colega inativo, só leitura.
- **Perfil restrito:** a recusa e o envio para Solicitações são da SPEC-023 (DEC-015). Esta spec não cria a coluna nem a regra.

## R7. Grupos e canais manuais

- **Grupo:** `createGroup` (`POST /chat/groups`), sem permissão (DEC-003 q4). Quem cria é o dono (`role = owner`). Só o dono adiciona e remove. O índice único parcial garante um dono vigente por conversa.
- **Canal manual:** `createChannel` (`POST /chat/channels`), com `chat.channels.create`. Quem cria é o dono e gerencia o canal: adiciona e remove participantes e libera quem publica (`can_publish`). Quem tem `chat.channels.manage` também gerencia qualquer canal manual. O dono sempre publica.
- **Saída do dono (FR-010b):** `leaveConversation` exige `newOwnerId`, um participante vigente, quando restam outros participantes. Sem ele, HTTP 409 `CONVERSATION_OWNER_SUCCESSOR_REQUIRED`. O último participante sai sem sucessor, e o grupo deixa de aparecer para todos.
- **Inativação do dono:** vira dono o participante vigente com a entrada mais antiga no período atual (`joined_at`), na mesma transação da saída do inativado. No canal manual, o novo dono passa a publicar.
- **Nome:** de 1 a 80 caracteres, sem espaços nas pontas; nomes repetidos são aceitos.
- **Participantes por chamada:** de 1 a 100 identificadores, sem repetição, para limitar o tamanho da requisição e a consulta a `lookupUserDirectory`. Não é limite de tamanho do grupo, que a spec não define.

## R8. Permissões

Registradas pelo `chat-api` no Serviço de Usuários na implantação (`registerPermissionCatalog` com o prefixo `chat`), conforme o ADR-007 e o ADR-030, todas sem escopo:

| Código | Concede | Escopos aceitos |
| --- | --- | --- |
| `chat.generalChannel.publish` | Publicar no canal geral (DEC-003 q2). Usada pela SPEC-024 no envio; nesta spec, define `viewer.canPublish` | nenhum |
| `chat.channels.create` | Criar canal manual (DEC-003 q4) | nenhum |
| `chat.channels.manage` | Gerenciar qualquer canal manual: participantes e quem publica, mesmo sem ser o dono | nenhum |

As permissões do perfil restrito (DEC-015 q2) ficam com a SPEC-023.

## R9. Respostas e códigos de erro

- **HTTP 403 `FORBIDDEN`** só quando falta permissão, com `details.requiredPermission` (ADR-019): `chat.channels.create` na criação do canal e `chat.channels.manage` ao gerenciar um canal manual de que a pessoa não é dona.
- **HTTP 404 `CONVERSATION_NOT_FOUND`** para conversa inexistente **ou** de que a pessoa não participa hoje. Participar de uma conversa não é uma permissão do ADR-007, e não há `requiredPermission` a informar. Responder 404 também evita revelar que um grupo privado existe. A exceção à regra do 403 está registrada na revisão de 2026-12-01 do ADR-019.
- **HTTP 409** para a ação que a conversa não admite, que o aplicativo já esconde:
  - `CONVERSATION_ACTION_NOT_ALLOWED`: sair de canal automático ou de conversa 1 pra 1; adicionar, remover ou liberar publicação em conversa 1 pra 1 ou canal automático; quem não é dono do grupo gerenciando o grupo; colaborador que não está ativo criando conversa;
  - `CONVERSATION_USER_UNAVAILABLE`: colega inexistente, inativo ou ainda não ativo, com os identificadores em `details.unavailableUserIds`;
  - `CONVERSATION_OWNER_SUCCESSOR_REQUIRED`: dono sai sem indicar um novo dono válido.
- **Idempotência:** adicionar quem já participa e remover quem não participa respondem com sucesso, sem mudança.
- **Alternativa:** HTTP 403 sem `requiredPermission` para o não participante e para quem não é dono, recusado porque o ADR-019 reserva o 403 para permissão ausente, e o aplicativo precisa tratar os dois casos de outra forma.

## R10. Paginação

- **Cursor** na lista de conversas e no histórico da conversa: a ordem muda a cada mensagem (SPEC-024), e a página numerada repetiria ou pularia conversas. O cursor é opaco, codifica `(last_activity_at, id)`, e `limit` vai de 1 a 100, com padrão 30.
- **Página numerada** (`page` e `pageSize`, padrão 20 e máximo 100) no diretório de colegas e na lista de participantes, como em `listUsers`. A ordem delas não muda com o uso.

## R11. Histórico funcional e auditoria

- **Histórico (FR-013, ADR-029):** tabela `conversation_history`, só inclusão e leitura para o usuário de banco da aplicação, gravada na mesma transação da alteração. Ações: `conversationCreated`, `participantAdded`, `participantRemoved`, `participantLeft`, `participantJoined` e `participantDeparted` (entrada e saída automáticas, com o motivo `activation`, `transfer`, `inactivation` ou `reactivation`), `ownerChanged`, `publisherGranted` e `publisherRevoked`.
- **Leitura:** `listConversationHistory`, só com os itens dentro dos períodos de participação de quem consulta (DEC-017 q3). É o "aviso de que ele saiu" do cenário 5 da história 3 até as mensagens da SPEC-024 existirem. Depois, a SPEC-026 decide se os avisos aparecem intercalados com as mensagens.
- **Auditoria (ADR-008):** cada alteração de grupo, canal ou participação também emite o evento da categoria "Alterações de cadastro" no log estruturado, com a correlação, independente do histórico. As entradas e saídas automáticas do canal geral e do canal da propriedade entram no histórico, mas não na auditoria: a auditoria já registra a transferência e a inativação no Serviço de Usuários.
- **Retenção:** a do histórico segue a DEC-007 q1 (5 anos), aplicada pela SPEC-026 com a das mensagens.

## R12. Autenticação e autorização

- **Usuário:** o access token é verificado pelo JWK Set da Auth API (ADR-005), e as permissões vêm de `getCurrentUserPermissions`, com timeout, retentativa, circuit breaker e *fail closed* em HTTP 503, como no `org-api` (`infrastructure/clients/auth_api_permission_resolver.py`). `AUTH_PASSWORD_CHANGE_REQUIRED` segue o ADR-026.
- **Entre serviços (ADR-031):** `syncChatMember` aceita só o token de serviço do `usuarios`. O `chat-api` pede token de serviço para chamar o `users-api`, o `org-api` e o `files-api`. A emissão é da SPEC-004, ainda em PR: até lá, `local` e `test` dispensam o token, como nas demais rotas internas, e a branch que entrar depois acrescenta `chat` ao `ServiceIdentifier` e ao cadastro da Auth API.
- **Gateway:** expõe só as rotas públicas de `/api/v1/chat/` e não expõe `/api/v1/chat/members/`, nem as consultas internas novas `/api/v1/users/directory`, `/api/v1/properties/lookup` e `/api/v1/job-titles/lookup` (ADR-031).

## R13. Aplicativo

- **Estrutura:** rotas em `apps/mobile/src/app/chat/`, telas e modelos em `apps/mobile/src/features/chat/`, cliente HTTP e mock de cliente em `apps/mobile/src/services/chat/` (ADR-021, mock de cliente), no padrão de `features/users` e `services/users`.
- **Frames:** os frames do Chat no Figma (CHAT 22.01 a 22.29) estão ligados na tabela de estados da spec, com os componentes do Design System e do Chat citados pelo nome (constituição, princípio VII). O cliente HTTP, os modelos e o mock vêm antes das telas.
- **Regras no servidor:** o aplicativo esconde o campo de escrever, a criação de canal e as ações de dono por `viewer.canPublish`, `viewer.canManageParticipants` e `viewer.canLeave`, mas a regra vale no servidor (princípio VIII).
- **Sem guardar no aparelho:** nada do Chat é guardado no aparelho (DEC-017 q4).

## R14. Fronteiras com as outras specs do Chat

| Assunto | Fica com |
| --- | --- |
| Mensagens, `last_message_at`, contrato WebSocket, quem escreve no envio | SPEC-024, sobre o contrato REST desta spec |
| Solicitações, perfil restrito, permissões da DEC-015 | SPEC-023 |
| Leitura das conversas de que saiu, até a data de saída (DEC-017 q2), e retenção (DEC-007 q1) | SPEC-026 |
| Silenciar conversa e notificações | SPEC-028 |

## R15. Pontos que a spec não cobria, decididos em 2026-12-01

O `/speckit-analyze` apontou estes pontos, decididos em 2026-12-01 no PR #159 e já levados ao `spec.md` nesta branch:

1. **Teste independente da história 1:** quem abre vê a conversa na lista, e o colega a vê depois da primeira mensagem (SPEC-024).
2. **Quem escreve no canal da propriedade:** todos os lotados (FR-007a e cenário 2.8). Restringir depois exige só uma permissão nova, sem mudar o modelo.
3. **Dono do canal manual que sai ou é inativado:** a mesma regra do grupo, e quem tem `chat.channels.manage` gerencia qualquer canal manual (FR-010b e cenário 4.6).
