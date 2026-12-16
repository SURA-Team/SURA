# Pesquisa: Solicitações de conversa e perfil restrito

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-04

As decisões de produto estão na spec e na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): DEC-015 (q1 a q7), DEC-003 q3, DEC-006 q1 e q2 e DEC-007 q1 e q2. As de mão única ficam no [ADR-045 — Perfil restrito e Solicitações no Chat](../../docs/02-arquitetura/adrs/ADR-045-perfil-restrito-e-solicitacoes-no-chat.md), escrito nesta branch. Aqui ficam as decisões técnicas do plano, com as alternativas. Não restou nenhum `NEEDS CLARIFICATION`.

A spec cresce sobre a [SPEC-022 — Conversas: 1 pra 1, grupos e canais](../022-conversas/spec.md), ainda em PR (#159), em que esta branch está empilhada, e depende do envio de mensagens da [SPEC-024 — Envio e recebimento de mensagens em tempo real](../024-mensagens-em-tempo-real/spec.md), também em PR (#161). Os nomes de tabelas, operações e regras dessas specs são os dos PRs delas e só valem depois do merge (ver [R13](#r13-dependências-e-ordem-do-trabalho)).

Três pontos foram decididos pelo Tech Lead em 2026-12-04, na conversa do `/speckit-plan`: o `admin` fica com perfil restrito ([R2](#r2-duas-permissões-do-chat-sem-escopo)), o Chat lê as permissões `chat.*` de outros colaboradores pelo diretório do Serviço de Usuários ([R3](#r3-como-o-chat-sabe-as-permissões-de-outro-colaborador)), e a implementação começa depois da SPEC-024 ([R13](#r13-dependências-e-ordem-do-trabalho)).

## R1. Tudo no `chat-api`, sem serviço novo

- **Decisão:** Solicitações, perfil restrito e autorização de continuação ficam no `chat-api` e no banco `sura_chat` da SPEC-022. O `users-api` ganha só acréscimos nas duas operações internas do diretório do Chat ([R3](#r3-como-o-chat-sabe-as-permissões-de-outro-colaborador)). Nenhuma dependência nova.
- **Motivo:** o estado da solicitação é do Chat (de quem recebe, por conversa), e a regra de quem escreve já mora na função `can_publish` do domínio do Chat (SPEC-022), que o envio da SPEC-024 reaproveita ([pesquisa da SPEC-024, R11](../024-mensagens-em-tempo-real/research.md#r11-quem-envia-a-mesma-regra-de-viewercanpublish)).
- **Alternativas:** guardar o perfil restrito como um campo do colaborador no Serviço de Usuários, recusado porque a DEC-015 q2 define o perfil restrito como permissão do perfil de acesso, configurada em Vínculos → Perfis.

## R2. Duas permissões do Chat, sem escopo

Registradas pelo `chat-api` no catálogo do Serviço de Usuários (`registerPermissionCatalog`, prefixo `chat`), como as três da SPEC-022 (ADR-007 e ADR-030):

| Código | Concede | Escopos aceitos |
| --- | --- | --- |
| `chat.restrictedProfile.apply` | Marca o perfil como restrito no Chat: só recebe conversa nova de quem tem `chat.restrictedProfiles.contact` (DEC-015 q1 e q2) | nenhum |
| `chat.restrictedProfiles.contact` | Iniciar conversa com quem tem perfil restrito, escrever a ele e adicioná-lo a grupos e canais manuais (DEC-015 q1, q2 e q4; DEC-121) | nenhum |

- **Formato:** `<serviço>.<recurso>.<ação>`, com cada parte em camelCase, como exige `registerPermissionCatalog`. A primeira é uma permissão de marcação: quem a tem passa a ter a caixa restrita. É o modelo da DEC-015 q2, e a spec deixa os nomes para o plano.
- **Concessão com escopo:** as duas são registradas sem escopo aceito. Uma concessão condicional, se existisse, não conta (*fail closed*, como `Principal.has_unrestricted` da SPEC-022) — o que, para a marcação, também significa que uma concessão condicional não torna ninguém restrito.
- **`admin` (decisão do Tech Lead, 2026-12-04):** o `admin` recebe todas as permissões registradas (ADR-030) e, por isso, tem as duas. Ele fica com perfil restrito: só quem tem `chat.restrictedProfiles.contact` inicia conversa com ele. Ele também pode iniciar conversa com qualquer pessoa, inclusive outros restritos. O ADR-045 registra a consequência. **Como desfazer:** tirar `chat.restrictedProfile.apply` do "recebe tudo" do `admin`, com revisão do ADR-030, sem migração de dados.
- **Alternativa:** excluir a marcação do conjunto do `admin`, recusado pelo Tech Lead: abriria exceção ao ADR-030 sem necessidade, já que os administradores são poucos e técnicos.

## R3. Como o Chat sabe as permissões de outro colaborador

A regra olha as permissões de duas pessoas: quem age (o usuário autenticado, pela Auth API, como na SPEC-022) e o **outro** colaborador — o colega da conversa 1 pra 1 ou quem é adicionado a um grupo. A Auth API só resolve as permissões do usuário autenticado (`getCurrentUserPermissions`).

- **Decisão (Tech Lead, 2026-12-04; ADR-045):** as operações internas `listUserDirectory` e `lookupUserDirectory` do [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), já consumidas só pelo `chat`, ganham:
  - o campo opcional `chatPermissions` em `UserDirectoryEntry`: os códigos com o prefixo `chat` concedidos sem escopo ao colaborador, pela união dos perfis dele, com a mesma regra de `getUserAuthorization` (o `admin` recebe todas as registradas e não descontinuadas). Lista vazia quando não há nenhuma;
  - o parâmetro opcional `excludeChatPermission` em `listUserDirectory`: tira da busca, antes da paginação, quem tem aquele código `chat.*` sem escopo. Serve à busca de participantes para grupo ([R9](#r9-diretório-aviso-e-busca-para-grupos)).
- **Frescor (FR-013):** o `users-api` calcula na hora, do próprio banco, sem cache. As decisões que impedem uma ação — abrir conversa, enviar mensagem, adicionar a grupo — consultam `lookupUserDirectory` **sem** o cache de perfis da SPEC-022, como o envio da SPEC-024 já faz para a situação do colega. Assim, a mudança vale na requisição seguinte. As telas (`viewer`, `contactRestricted`) usam o cache de 60 segundos e podem mostrar a regra antiga por até 1 minuto; o servidor recusa mesmo assim.
- **Custo:** nenhuma chamada a mais no envio 1 pra 1: a SPEC-024 já chama `lookupUserDirectory` sem cache, e a resposta passa a trazer `chatPermissions`. Na abertura da conversa e na adição a grupo, a chamada de conferência da situação passa a ser sem cache.
- **Motivo:** o diretório já é a fonte do Chat sobre os colegas (SPEC-022, R4), é interno e só tem o Chat como consumidor. Filtrar pelo prefixo `chat` não expõe ao Chat as permissões de outros módulos. O filtro antes da paginação mantém as páginas da busca cheias.
- **Exceção ao ADR-007:** o ADR-007 diz que os serviços de domínio resolvem autorização pela Auth API, nunca pelo Serviço de Usuários. Ler a marcação de **outra** pessoa não é resolver a autorização de quem faz a requisição, mas, para não deixar dúvida, o ADR-045 registra a exceção, limitada às permissões `chat.*` de terceiros no diretório do Chat, e o ADR-007 ganha uma linha de revisão apontando para ele.
- **Alternativas:**
  - **operação nova na Auth API** para as permissões de outros usuários, com o cache do Redis (ADR-009): recusada pelo Tech Lead. Põe mais um serviço no envio e na busca, e não filtra a busca antes da paginação;
  - **réplica no Chat** de quem é restrito, com aviso do `users-api` a cada mudança de perfil ou de vínculo: recusada porque uma mudança no perfil (Vínculos → Perfis) afeta muitos usuários de uma vez, e o aviso perdido deixaria a regra errada até a reconciliação;
  - **`getUserAuthorization`**: devolve todas as permissões de todos os módulos e é exclusiva da Auth API.

## R4. Estado da solicitação na participação da conversa 1 pra 1

- **Decisão:** cada período de participação de uma conversa 1 pra 1 ganha `request_status`, o estado da conversa **para aquele participante**:
  - `accepted` — a conversa está na lista principal dele;
  - `pending` — está em Solicitações;
  - `archived` — está em Solicitações Arquivadas;
  - `deleted` — saiu da caixa dele.
  Na conversa 1 pra 1 nova, quem abre (`openDirectConversation`) fica com `accepted`, e o colega com `pending`, inclusive quando quem abre tem `chat.restrictedProfiles.contact` (DEC-015 q3, FR-001). Grupos e canais não têm o estado (`NULL`) e não passam por Solicitações (FR-002).
- **Remetente arquivado (entidade da spec):** a conversa 1 pra 1 é única por par (SPEC-022, FR-002), então "as mensagens futuras dessa pessoa" são as mensagens futuras dessa mesma conversa. O estado `archived` da participação de quem recebe já é o registro do remetente arquivado, sem tabela própria.
- **Conversas que já existem quando a migração roda:** as duas participações ficam com `accepted`, para nenhuma conversa já aceita sumir da lista principal.
- **Visibilidade:** continua a regra da SPEC-022: para quem não abriu, a conversa 1 pra 1 só aparece depois da primeira mensagem (`last_message_at`). A solicitação só aparece em Solicitações a partir da primeira mensagem.
- **Alternativas:** tabela própria de solicitações, recusada porque teria uma linha por participação e repetiria a chave; estado na conversa, recusado porque o estado é de quem recebe, e os dois lados podem estar em estados diferentes.

## R5. Transições

| De | Evento | Para | Observação |
| --- | --- | --- | --- |
| (nova) | `openDirectConversation` | quem abre `accepted`; o colega `pending` | Invisível ao colega até a primeira mensagem |
| `pending`, `archived` ou `deleted` | quem recebe aceita | `accepted` | Aceitar em Solicitações Arquivadas desfaz o arquivamento (decisão da PO de 2026-11-26) |
| `pending` ou `deleted` | quem recebe arquiva | `archived` | |
| `pending` ou `archived` | quem recebe exclui | `deleted` | Sem aviso a quem enviou; nada é apagado (FR-004, DEC-007 q1) |
| `deleted` | o colega envia mensagem | `pending` | A solicitação reabre (cenário 1.4) |
| `archived` | o colega envia mensagem | `archived` | Sem push nem contador fora de Arquivadas (FR-005) |
| qualquer um diferente de `accepted` | o próprio participante envia mensagem | `accepted` | Responder é aceitar ([R6](#r6-responder-é-aceitar)) |

- **Idempotência:** repetir a ação no estado de destino responde com sucesso, sem mudança. Arquivar ou excluir uma conversa já `accepted` responde HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED`: essas ações só existem para solicitações (DEC-015 q3). Aceitar uma conversa já `accepted` responde com sucesso, sem mudança.
- **Grupo ou canal:** as quatro operações respondem HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED`. Conversa de que a pessoa não participa: HTTP 404 `CONVERSATION_NOT_FOUND` (ADR-019, revisão de 2026-12-01).
- **Remetente inativo:** a solicitação continua visível, com o colega marcado "(inativo)" (DEC-007 q2). Aceitar, arquivar e excluir continuam valendo; escrever não, pela regra de só leitura da SPEC-022.

## R6. Responder é aceitar

- **Decisão:** quando um participante de conversa 1 pra 1 envia uma mensagem, o estado dele passa a `accepted`, qualquer que fosse.
- **Motivo:** cumpre o caso de borda das primeiras mensagens simultâneas ("fica aceita para os dois, porque cada um iniciou"): os dois enviam, e cada envio aceita a conversa para quem enviou. Também cobre quem, depois de excluir a solicitação, procura o colega no diretório e escreve (`openDirectConversation` devolve a conversa existente).
- **Tela:** o aplicativo mostra aceitar, excluir e arquivar no lugar do campo de escrever enquanto a conversa está em Solicitações (frames 23.07 a 23.10). Escrever pela API, nesse estado, aceita a conversa.
- **Alternativa:** recusar o envio de quem tem a conversa em Solicitações até aceitar, recusado porque quebraria o caso das primeiras mensagens simultâneas.

## R7. Quem escreve a uma pessoa de perfil restrito

A regra entra na função de domínio `can_publish` da SPEC-022 e, por ela, em `viewer.canPublish` e no envio da SPEC-024. Na conversa 1 pra 1 entre **A** (quem escreve) e **B**:

- **A escreve** quando B não tem `chat.restrictedProfile.apply`, **ou** A tem `chat.restrictedProfiles.contact`, **ou** B autorizou a continuação nessa conversa ([R8](#r8-autorização-de-continuação)).
- Caso contrário, A não escreve: `viewer.canPublish` é falso, `viewer.publishRestriction` é `restrictedCounterpart`, e o envio responde HTTP 403 `FORBIDDEN` com `details.requiredPermission: chat.restrictedProfiles.contact` (ADR-019: falta uma permissão que liberaria a ação).
- **Conversa nova:** `openDirectConversation` de A para B restrito, sem conversa existente e sem a permissão, responde HTTP 403 `FORBIDDEN` com o mesmo `requiredPermission` e não cria nada (FR-007, cenários 2.1 e 2.2). Com a conversa existente, ela é devolvida, com `canPublish` falso ([R8](#r8-autorização-de-continuação)).
- **Lotação não conta:** a regra não olha propriedade nem tipo de propriedade (DEC-015 q2, cenário 2.4).
- **Entre duas pessoas restritas:** vale a restrição de quem recebe. Uma pessoa restrita sem `chat.restrictedProfiles.contact` não inicia conversa com outra restrita; com a permissão, inicia, como diz o caso de borda da spec. O FR-008 ("pode iniciar conversa com qualquer colaborador ativo") vale para quem não é restrito.
- **Ordem com as outras regras:** a conversa só leitura da SPEC-022 (colega inativo) prevalece e responde 409, como hoje. O 403 do perfil restrito vem depois dela.
- **Alternativas:** HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED`, recusado porque a ação é liberada por uma permissão, e o ADR-019 reserva o 403 com `requiredPermission` para esse caso; esconder a pessoa restrita da busca, recusado pelo cenário 2.1 ("a encontra na busca").

## R8. Autorização de continuação

- **Decisão:** a participação de B (a pessoa restrita) na conversa 1 pra 1 ganha `continuation_authorized_at`. Preenchida, libera o outro lado para escrever, mesmo sem `chat.restrictedProfiles.contact` ([R7](#r7-quem-escreve-a-uma-pessoa-de-perfil-restrito)). É gravada quando B, **com** `chat.restrictedProfile.apply` naquele momento:
  - autoriza a continuação, pela operação `authorizeConversationContinuation` (DEC-015 q5, cenário 4.4);
  - envia uma mensagem na conversa (cenário 4.5, decisão da PO de 2026-11-26). Isso também cobre a conversa iniciada pela pessoa restrita: a primeira mensagem dela já libera a resposta (DEC-015 q1, cenário 2.5);
  - aceita a solicitação. Quem aceita consente em conversar, e a conversa aceita não fica só leitura se quem enviou perder a permissão depois (cenário 4.6, decisão da PO de 2026-12-04).
- **Sem detectar a mudança de perfil:** a DEC-015 q5 ("quando a pessoa passa a ter perfil restrito") se cumpre pela regra, sem aviso do Serviço de Usuários. As conversas que já existiam não têm a autorização, porque B não era restrita quando escreveu ou aceitou. Assim que B passa a ter a marcação, o outro lado sem a permissão deixa de escrever (cenário 4.3). B deixando de ser restrita, a regra deixa de se aplicar (caso de borda).
- **Restrita de novo:** a autorização já dada continua valendo se B deixar de ser restrita e voltar a ser. O Chat não sabe quando a marcação mudou, e a autorização foi dada pela própria pessoa. Fica registrada no ADR-045.
- **Recusas de `authorizeConversationContinuation`:** sem `chat.restrictedProfile.apply`, HTTP 403 `FORBIDDEN` com `requiredPermission`; grupo ou canal, HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED`; não participante, HTTP 404. Repetir responde com sucesso. Autorizar quando o outro lado já tem a permissão grava a autorização do mesmo jeito.
- **`viewer.canAuthorizeContinuation`:** verdadeiro para B quando B tem a marcação, a conversa não tem a autorização e o outro lado não tem `chat.restrictedProfiles.contact` (frame 23.17).
- **Alternativas:** marcar as conversas como só leitura no momento em que o perfil vira restrito, recusado porque exigiria um aviso do Serviço de Usuários a cada mudança de perfil e de vínculo; contar qualquer mensagem antiga de B como autorização, recusado porque contradiz o cenário 4.3.

## R9. Diretório: aviso e busca para grupos

- **Aviso (cenário 2.1):** `searchChatDirectory` passa a trazer, em cada colega, `contactRestricted`: verdadeiro quando o colega tem `chat.restrictedProfile.apply` e quem busca não tem `chat.restrictedProfiles.contact`. O aplicativo mostra o aviso "recebe mensagens pela liderança" e não oferece escrever (frames 23.14 e 23.15). O campo usa o `chatPermissions` do cache de perfis ([R3](#r3-como-o-chat-sabe-as-permissões-de-outro-colaborador)).
- **Busca de participantes para grupo (cenário 4.1):** `searchChatDirectory` ganha o parâmetro `excludeRestricted`. Com ele verdadeiro e sem a permissão, o Chat pede a `listUserDirectory` com `excludeChatPermission=chat.restrictedProfile.apply`, e a pessoa restrita não aparece como opção, com as páginas cheias (frame 23.19). Com a permissão, o parâmetro não muda nada.
- **Servidor:** `createGroup` e `addConversationParticipants` recusam com HTTP 403 `FORBIDDEN` (`requiredPermission: chat.restrictedProfiles.contact`) quando algum colaborador informado tem perfil restrito e quem age não tem a permissão. Nada é criado nem adicionado. A conferência é a mesma consulta sem cache que já confere a situação dos colaboradores (FR-009).
- **Canal manual (DEC-121 q1, [ADR-064](../../docs/02-arquitetura/adrs/ADR-064-perfil-restrito-no-canal-manual.md)):** segue a regra do grupo. `createChannel` e a adição a canal manual fazem a mesma checagem, também para quem gerencia o canal por `chat.channels.manage`, e a busca de participantes usa `excludeRestricted`. Em `createChannel`, a falta de `chat.channels.create` é recusada antes. Quem já participa do canal continua nele, e os canais automáticos não mudam.

## R10. Solicitações: lista, busca e filtro

- **Operação nova:** `listConversationRequests` (`GET /chat/conversation-requests`), com:
  - `folder`: `inbox` (padrão, estado `pending`) ou `archived` (estado `archived`);
  - `search`: trecho do nome de quem enviou, de 2 a 100 caracteres, sem diferença de maiúsculas e acentos (FR-011);
  - `propertyType`: `headquarters` ou `hotel`, os valores de `PropertyType` de Estrutura Organizacional, que o aplicativo mostra como Sede e Hotel (DEC-015 q7, FEAT-ORG-002);
  - `cursor` e `limit`, como `listConversations`.
- **Item:** o colega que enviou (`ChatProfile`), o estado, `requestedAt` (quando a solicitação abriu), `lastActivityAt` e `excerpt`, o começo da primeira mensagem da solicitação, com até 120 caracteres (frame 23.02). O `excerpt` é lido em `messages` (SPEC-024) pelo `request_first_seq` ([modelo de dados](data-model.md)).
- **Ordem:** pela atividade mais recente, como a lista principal.
- **Sem busca nem filtro:** a paginação é feita no banco, por cursor `(last_activity_at, id)`.
- **Com busca ou filtro:** o Chat não guarda nome nem propriedade (SPEC-022, R4). Ele lê todas as solicitações da pasta, resolve os perfis com `lookupUserDirectory` em lotes de 100, usando o cache de perfis, e os tipos de propriedade com `lookupPropertiesByIds`, filtra, ordena e corta a página pelo mesmo cursor. A normalização do texto (minúsculas, sem acento) é a do `users-api` em `listUserDirectory`.
- **Dependência fora do ar:** sem o Serviço de Usuários, HTTP 503, como as demais listas. Com o filtro `propertyType` e Estrutura Organizacional fora do ar, HTTP 503, porque o filtro não pode ser aplicado; sem o filtro, os itens voltam sem a propriedade, como na SPEC-022. Quem enviou sem lotação (por exemplo, o `admin`) não corresponde a nenhum tipo.
- **Contador da lista principal (frame 23.01):** operação `getConversationRequestsSummary` (`GET /chat/conversation-requests/summary`), com `pendingCount`, a quantidade de solicitações em `pending` já visíveis (com mensagem). Solicitações Arquivadas não têm contador (FR-005, DEC-015 q6).
- **Lista principal:** `listConversations` deixa de trazer as conversas 1 pra 1 em que o estado de quem consulta é `pending`, `archived` ou `deleted`.
- **Escala:** o SC-002 fala de 50 solicitações. O caminho com busca lê todas as da pasta; até 500, são 5 consultas a `lookupUserDirectory` sem o cache. A meta está no plano. Se uma pessoa acumular milhares, a decisão de limitar a pasta fica para quando houver medida.
- **Alternativas:** buscar os nomes em `listUserDirectory` com `search` e cruzar com as solicitações, recusado porque percorreria todos os ativos; guardar o nome e a propriedade de quem enviou, recusado pela SPEC-022, R4.

## R11. Push e "entregue" enquanto está em Solicitações

- **Fronteira:** o push é da [SPEC-028 — Notificações e silenciar conversa](../028-notificacoes/spec.md) (FR-006 e história 4 dela), e os recibos de entrega e leitura, da [SPEC-025 — Status de envio, entrega e leitura](../025-status-de-entrega-e-leitura/spec.md) (FR-005 e história 3 dela). As duas leem o estado desta spec e não existem ainda no código.
- **O que esta spec entrega para a SPEC-028:** o efeito do envio sobre quem recebe, calculado no domínio (`request_effect`) e devolvido pelo caso de uso de envio, na mesma transação:
  - `requestOpened` — a mensagem abriu uma solicitação: é a primeira da solicitação (`request_first_seq` vazio) ou reabriu uma solicitação excluída. Vira o push "Nova solicitação de conversa de X", sem o texto (DEC-015 q6, cenário 5.1);
  - `requestQuiet` — a solicitação já estava aberta ou arquivada: sem push (cenários 5.2 e 5.3);
  - `none` — conversa aceita: segue a regra geral da SPEC-028.
  Uma solicitação que reabre depois de excluída é uma solicitação nova e gera um push novo.
- **O que esta spec entrega para a SPEC-025:** o estado de quem recebe, `request_status`. Enquanto não é `accepted`, quem enviou vê só "entregue", e a leitura aparece depois do aceite (cenários 5.4 e 5.5). O `last_read_seq` da SPEC-024 continua avançando quando quem recebe abre a solicitação; a SPEC-025 só não o mostra como leitura antes do aceite.
- **Contador de não lidas (cenário 5.3):** a lista principal não traz as solicitações ([R10](#r10-solicitações-lista-busca-e-filtro)), e o `hasUnread` da SPEC-024 é por conversa. A solicitação arquivada não aparece em lugar nenhum fora de Solicitações Arquivadas.
- **Testes nesta spec:** os cenários 5.1 a 5.5 ganham testes da regra: unitários de `request_effect` e do estado, e de integração do envio gravando o estado e devolvendo o efeito. O push de ponta a ponta e o "entregue" na tela são testados pela SPEC-028 e pela SPEC-025, que consomem a regra.
- **Alternativa:** gravar uma fila de pushes nesta spec, recusado porque a SPEC-028 ainda não definiu o envio de push.

## R12. Histórico, auditoria e logs

- **Histórico funcional (ADR-029):** aceitar, arquivar e excluir não entram em `conversation_history`. São ações da caixa de quem recebe, e quem enviou não é avisado (DEC-015 q3). A autorização de continuação também não, porque a spec não pede aviso.
- **Auditoria (ADR-008):** as ações de Solicitações não são alteração de cadastro. As recusas com HTTP 403 entram na auditoria do acesso negado da SPEC-022 (`access_audit.py`), com o `requiredPermission`. A mudança das permissões nos perfis já é auditada pelo Serviço de Usuários.
- **Logs:** eventos JSON com a correlação (`chat_request_accepted`, `chat_request_archived`, `chat_request_deleted`, `chat_continuation_authorized`), com os identificadores da conversa e de quem age, sem texto de mensagem.

## R13. Dependências e ordem do trabalho

- **Situação em 2026-12-04:**
  - a SPEC-022 está implementada e em PR (#159), sem merge, e esta branch está empilhada nela;
  - a SPEC-024 está planejada, com `tasks.md`, e em PR (#161). O `/speckit-implement` dela espera o merge da SPEC-022;
  - a SPEC-025 e a SPEC-028 têm só o `spec.md`.
- **Decisão (Tech Lead, 2026-12-04):** o plano, o ADR-045 e os contratos entram agora. O `/speckit-implement` da SPEC-023 só começa:
  - depois do merge da SPEC-022 e da SPEC-024, com a `dev` trazida por `git merge`; ou
  - depois do merge da SPEC-022, com esta branch empilhada na SPEC-024 (planejamento concluído, um nível só, conforme o item 3 do ADR-039).
- **Ligação com o envio:** a SPEC-023 liga a regra dela ao `sendMessage` da SPEC-024, como prevê a [pesquisa da SPEC-024, R11](../024-mensagens-em-tempo-real/research.md#r11-quem-envia-a-mesma-regra-de-viewercanpublish): o 403 do perfil restrito, as transições do envio ([R5](#r5-transições)), a autorização pela mensagem de B ([R8](#r8-autorização-de-continuação)) e o efeito para o push ([R11](#r11-push-e-entregue-enquanto-está-em-solicitações)). A descrição de `sendMessage` no Contrato OpenAPI de Chat recebe o 403 quando a operação chegar a esta branch ([contracts/README.md](contracts/README.md)).
- **Motivo:** sem o envio, a conversa 1 pra 1 nunca aparece para quem recebe (SPEC-022, R6), e nenhuma história desta spec poderia ser homologada. A SPEC-024 já fechou o plano e não precisa mudar.
- **Alternativa:** implementar antes da SPEC-024 e deixar a ligação com o envio para ela, recusado pelo Tech Lead: aumentaria um plano já fechado e deixaria esta spec sem homologação.

## R14. Aplicativo

- **Estrutura:** sobre `apps/mobile/src/features/chat/` e `services/chat/` da SPEC-022 e da SPEC-024. Rotas novas em `apps/mobile/src/app/chat/`: Solicitações, Solicitações Arquivadas e a solicitação aberta.
- **Cliente e mock primeiro (ADR-021):** o cliente HTTP e o mock de cliente do Chat ganham as seis operações novas, os campos novos de `viewer` e `contactRestricted`, e o parâmetro `excludeRestricted`, antes das telas.
- **Regras no servidor (princípio VIII):** o aplicativo decide só o que mostrar, por `viewer.requestStatus`, `viewer.publishRestriction`, `viewer.canAuthorizeContinuation` e `contactRestricted`. A confirmação antes de excluir e de arquivar é da tela (frames 23.09 e 23.10).
- **Busca e filtro:** a busca espera 300 ms depois da última tecla antes de chamar o servidor, e o filtro troca a lista na hora. O estado vazio com "limpar" é o frame 23.06.
- **Telas:** pelos frames CHAT 23.01 a 23.21 da tabela de estados da spec.
