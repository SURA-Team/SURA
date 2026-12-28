# Pesquisa: Notificações do SURA

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-14

As decisões D1 a D20 são técnicas, do Tech Lead (ADR-039, item 4). A D1 foi decidida por ele em 2026-12-14. As demais são **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14)**: cada uma traz o motivo e como desfazer, e pode ser vetada no PR. As de mão única estão no [ADR-060](../../docs/02-arquitetura/adrs/ADR-060-push-do-aplicativo-por-fcm-e-apns.md), revisto num PR próprio, com a consequência para Tarefas no [ADR-061](../../docs/02-arquitetura/adrs/ADR-061-avisos-de-tarefa-e-painel-da-equipe.md).

## Situação atual do código (`dev`, 2026-12-14)

| Parte | O que existe | Lacuna |
| --- | --- | --- |
| Envio e registro do aparelho | Nada. O ADR-060 (#206) os punha no `chat-api`, e a SPEC-028 (#165) os planejou lá, sem código | Serviço, banco, contrato, emissores e registro |
| Central e sino | Nada. O cabeçalho comum é `apps/mobile/src/components/layout/AppHeader/index.jsx`, usado nos `_layout.jsx` dos módulos e em `home.jsx` | Sino, central e rotas |
| `expo-notifications` | Não instalado. O projeto já usa `expo-dev-client` e `expo-updates` | Dependência, canais, registro e toque |
| Convite cancelado | Na `dev`, só o cancelamento individual. O cancelamento em lote, com motivo e origem, é a operação interna `cancelPendingInvitations` do `users-api`, chamada pelo `org-api`, na SPEC-010 (#189) | Ninguém avisa quem convidou. O convite guarda o e-mail, e não o nome, do convidado |
| Arquivo verificado | `services/files-api/src/files_api/application/quarantine.py`: `apply_scan_result`, `expire_pending_scans` e `_reject_invalid` decidem dentro de `repository.transition`, com a linha bloqueada. A SPEC-001 (#191) reescreve o arquivo e separa as finalidades | Ninguém avisa quem enviou. Não há identificador do envio de vários arquivos |
| Foto de perfil recusada | A SPEC-017 (#197) vincula a foto na conclusão (`linkFile`) e mostra o pop-up em `RejectedPhotoNoticeHost` | O aviso; o plano dela o deixava para a SPEC-028 |
| Chamada interna | `sura_common.service_auth` emite e confere o token do ADR-031. Cada serviço tem uma cópia de `clients/internal_http.py`, só com GET | Publicação por POST |
| Situação e nome de uma pessoa | `lookupUserDirectory`, do `users-api`, até 100 por chamada, com os consumidores `chat` e `gerenciamento-de-tarefas` | O consumidor `notificacoes` |
| Serviço novo de referência | `services/tasks-api/`, com Dockerfile, Compose, gateway e mock. **Ele não tem filtro nem job em `.github/workflows/ci.yml`**; o `chat-api` tem | O job do serviço novo segue o do `chat-api`. A falta do job do `tasks-api` fica registrada no plano, fora desta spec |

## D1. Serviço próprio de notificações

**Decisão** (Tech Lead, 2026-12-14): o registro do aparelho, o envio do push e a central ficam em `services/notifications-api/`, pacote `notifications_api`, porta interna 8060, banco `sura_notificacoes` e identificador `notificacoes`.

**Motivo:** a central recebe avisos de cinco módulos, e nenhum deles é o dono natural dela. A SPEC-028 ainda não tem código, e mudar agora custa só replanejar. A SPEC-040 deixa de depender da SPEC-028, que passa a consumir a SPEC-040, como a SPEC-037.

**Como desfazer:** levar as tabelas e as rotas para outro serviço. Quem publica troca o endereço e o destino do token, e o contrato da operação não muda.

**Alternativas descartadas:** `chat-api` (decisão de 2026-12-10, repetida na primeira resposta da DEC-113 q1) e só o envio no `chat-api`. Os motivos estão no ADR-060.

## D2. Contrato próprio, sem permissão nova

**Decisão:** o contrato é [`notificacoes.openapi.yaml`](../../docs/04-contratos/openapi/notificacoes.openapi.yaml), com sete operações públicas e uma interna. As públicas exigem só a autenticação, e cada uma atua só sobre o que é de quem pede. Não há código de erro novo nem catálogo de permissões.

**Motivo:** todo colaborador recebe avisos e não há um que possa ver os de outro. O precedente é a lista de conversas do Chat (SPEC-022). O aviso inexistente, vencido ou de outra pessoa é ignorado ao marcar como lido, sem revelar se existe.

**Como desfazer:** acrescentar `notifications.*.read` ao catálogo e conceder a todos os perfis, como o `tasks-api` fez.

**Alternativas descartadas:** uma permissão concedida a todos os perfis, que não separa ninguém e pode ser retirada por engano.

## D3. Publicar sem perder o aviso e sem fila

**Decisão:**

- Cada módulo emissor grava o **pedido de envio** em `notification_outbox`, no próprio banco e na **mesma transação** do fato.
- Depois do commit, o emissor tenta publicar na hora. O que não foi aceito é repetido por uma rotina em laço, a cada 30 segundos, até o 202. Aceito, o pedido é apagado.
- A publicação é `publishNotifications`, idempotente por módulo e `eventKey`. Repetir devolve `duplicate`, sem novo aviso nem novo push.
- O cliente HTTP comum fica em `sura_common.notifications` (monta o corpo, pede o token, envia com tempo limite de 3 segundos e interpreta a resposta). A chamada HTTP em si é injetada pelo serviço, como em `sura_common.service_auth`. **A tabela e o repositório ficam em cada serviço**, porque `packages/` não acessa banco (constituição, III).
- O contrato é tudo ou nada: um evento inválido recusa o lote inteiro com 400. Nesse caso, o emissor reenvia os pedidos um a um, para o inválido não prender os outros.
- O pedido recusado com 400 ou 403 é erro de programação: fica na tabela, com `attempts` e `last_error`, passa a repetir uma vez por hora e gera log de erro. Assim, uma correção na versão seguinte ainda o entrega. Os demais erros repetem com espera de 5 segundos a 5 minutos.
- O pedido com mais de 30 dias é apagado, porque o aviso já não entraria na central.

**Motivo:** o HLD, seção 5.4, não tem mensageria. Sem o pedido gravado na transação, uma queda entre o commit e a chamada perderia o aviso de convite ou de arquivo, que não aparece em outro lugar.

**Como desfazer:** chamar `publishNotifications` direto depois do commit e apagar a tabela.

**Alternativas descartadas:** publicar dentro da transação, que prende a operação do usuário ao Serviço de Notificações; uma reconciliação que compara os bancos, que precisaria de uma rota de consulta por módulo; mensageria (ADR-060).

## D4. Processar o evento

**Decisão:** `publishNotifications` valida, grava `notification_events` e responde 202. O despacho começa logo depois da resposta, em segundo plano no próprio processo. O laço `python -m notifications_api.jobs.dispatch_pending`, a cada 30 segundos, pega o que sobrou.

Passos do despacho, por lote de eventos:

1. Reserva os eventos com `FOR UPDATE SKIP LOCKED` e `lease_until` de 60 segundos. Assim, dois processos não pegam o mesmo.
2. Consulta `lookupUserDirectory`, em lotes de 100, para a situação dos destinatários e o nome de quem fez a ação. Com Usuários fora, o evento volta para a espera (5 segundos a 5 minutos, sem desistir), e nada se perde.
3. Descarta o destinatário inexistente ou `inactive` (FR-005) e o próprio autor (FR-006). Apaga os aparelhos do inativado.
4. Na mesma transação: grava os avisos em `notifications`, com título e resumo já montados pelo catálogo, apaga os dados do evento (`payload`) e preenche `processed_at`. A unicidade de destinatário e evento impede o aviso dobrado.
5. Depois do commit, monta um push por destinatário e grupo e o envia (D8).

O push sai no máximo uma vez por evento. Se o processo cair entre o passo 4 e o 5, o push se perde, e o aviso está na central. Se o evento for processado mais de 15 minutos depois de `occurredAt`, o push não sai, e o aviso entra na central.

**Motivo:** o SC-002 pede 10 segundos em 95% dos casos, e o laço de 30 segundos sozinho não atende. A spec já aceita a perda do push com o aviso na central ("Aviso perdido por falha no push"). Um push muito atrasado confunde mais do que informa.

**Como desfazer:** o prazo, os intervalos e o limite de 15 minutos são variáveis de ambiente.

**Alternativas descartadas:** processar dentro do pedido, que prende o emissor ao Serviço de Usuários, ao FCM e ao APNs; repetir o push até ser aceito, com risco de alerta dobrado.

## D5. Inativado, transferido e sessão encerrada

**Decisão:** a situação é conferida no despacho (D4, passo 2), e não guardada no Serviço de Notificações. Só `inactive` deixa de receber; as outras situações seguem a regra de quem publicou. O aparelho deixa de receber nos casos do ADR-060, item 5: logout, token recusado, vencimento de 7 dias, outra pessoa no aparelho e inativação.

O transferido continua com os avisos que já tem. O toque segue a regra de quem vê do módulo, aplicada pelo próprio módulo.

**Motivo:** replicar a situação exigiria uma sincronização nova. A consulta custa uma chamada por lote.

**Como desfazer:** guardar uma cópia da situação, sincronizada como em `chat_members`.

**Risco residual aceito no ADR-060:** depois da troca de senha ou da revogação do dispositivo, o aparelho pode receber push por até 7 dias, com o conteúdo mínimo.

## D6. Catálogo de tipos em código

**Decisão:** o catálogo é `services/notifications-api/src/notifications_api/domain/catalog.py`: uma lista imutável de entradas, uma por tipo, com estes campos:

| Campo | Uso |
| --- | --- |
| `type` e `module` | Identidade e módulo de origem. O consumidor só publica tipos dos módulos dele |
| `in_center` | Se entra na central |
| `title`, `summary` | Textos da central, a partir de `params`, do autor e da data |
| `push`, `push_grouped` | Título e texto do push de um aviso e do grupo |
| `target` | Tela e parâmetros do toque, só identificadores |
| `required_params`, `optional_params` | Dados aceitos na publicação; o resto é recusado com 400 |
| `push_params` | Dados que os textos do push podem ler. Vazio nos quatro tipos desta spec |
| `sound` | `always` ou `first_of_group` (D7) |

As funções do push recebem **só** os dados de `push_params` e o autor. Por isso, o conteúdo não vaza por descuido de quem escreve o texto (FR-007).

Um teste parametrizado percorre o catálogo inteiro. Ele confere que cada tipo está no contrato, que o push não traz nenhum valor de `params` fora de `push_params` e que o destino só tem identificadores (SC-003). Um tipo de teste, registrado só nos testes, prova que um tipo novo entra sem mudar envio, central nem regras (SC-005).

| Consumidor | Módulos que pode publicar |
| --- | --- |
| `usuarios` | `users` |
| `arquivos` | `files` e `profile` |
| `chat` | `chat` |
| `gerenciamento-de-tarefas` | `tasks` |

**Motivo:** os textos mudam com o código e passam pela revisão do PR. Uma tabela pediria tela ou migração a cada texto.

**Como desfazer:** levar as entradas para uma tabela lida na subida do serviço.

**Alternativas descartadas:** cada módulo mandar o texto pronto, que espalha a regra do conteúdo mínimo por cinco serviços e contraria o FR-003.

## D7. Agrupamento

**Decisão:** o grupo é destinatário, módulo e `groupKey`. Sem `groupKey`, a chave é o tipo com o item. O grupo ocupa **um cartão só** no celular: `tag` no Android; `apns-collapse-id` e `thread-id` no iPhone, com um resumo de até 64 bytes da chave. O aviso seguinte do grupo substitui o cartão, com a quantidade contada pelo servidor nos avisos do grupo. Só o primeiro toca o som: no Android, os seguintes vão por um canal sem som; no iPhone, sem o campo `sound`.

- **Convites da mesma operação:** chegam juntos numa publicação e viram um push, já com a quantidade (cenário 3.4).
- **Arquivos do mesmo envio:** as verificações terminam em momentos diferentes. O cartão é substituído a cada término ("Arquivo liberado", depois "2 arquivos verificados" e assim por diante), com um som só. É como o cenário 4.5 ("um push só") é atendido.
- **Tipo que não entra na central** (mensagem comum do Chat): quem conta é o módulo, em `recipients[].pendingCount`.

**Motivo:** segurar o push até a última verificação atrasaria o aviso em até 15 minutos (ADR-023) e exigiria saber quantos arquivos o envio tem.

**Como desfazer:** trocar a chave ou o som por tipo, no catálogo.

## D8. Emissores FCM e APNs

**Decisão:** `httpx` com o extra `http2` (pacote `h2`), porque o APNs só aceita HTTP/2, e JWT assinados com `cryptography`, que já vem do `sura-common`. Sem SDK do Firebase. Regras:

- `local` e `test` usam o emissor simulado, que guarda os pushes em memória e registra só o tipo e um resumo do token;
- fora deles, a plataforma sem credencial fica desligada, com aviso no log na subida do serviço;
- 429, 5xx e tempo esgotado repetem até 2 vezes na hora; depois, o push se perde;
- `UNREGISTERED` (FCM), `410` e `BadDeviceToken` (APNs) apagam o registro do aparelho;
- o push expira em 24 horas no fornecedor (`ttl` e `apns-expiration`). Assim, o aparelho desligado por dias não recebe uma fila antiga, e o aviso está na central.

**Motivo:** é o desenho que a SPEC-028 já tinha revisado (D8 e R5 dela), trazido para o serviço novo.

**Como desfazer:** trocar o emissor atrás da porta `PushSender`.

**Alternativas descartadas:** SDK do Firebase e `google-auth`, dependências maiores para assinar um JWT.

## D9. Registro do aparelho

**Decisão:** `registerPushDevice` grava um registro por aparelho, com o SHA-256 do `deviceIdentifier` (ADR-005) e o token nativo. O mesmo aparelho com outra pessoa, ou o mesmo token em outro aparelho, substitui o anterior. O prazo é de 7 dias e se renova a cada registro. O aplicativo registra depois do login, a cada volta ao primeiro plano e quando o token muda. Antes do logout, chama `removePushDevice`, sem bloquear o logout se falhar.

**Motivo:** ADR-060, itens 4 e 5.

**Como desfazer:** o prazo é variável de ambiente. Apagar a tabela só exige novo registro na próxima abertura.

## D10. Central e contador

**Decisão:** a lista é paginada por cursor (`occurredAt` e `id`), com 30 por página. O contador vem de `getNotificationUnreadSummary`, com o total e a contagem por módulo, calculados na leitura por índice parcial dos não lidos. O resumo traz também quantos **itens** têm aviso não lido, que é o número de Minhas tarefas (SPEC-037). `listUnreadNotificationItems` devolve os identificadores dos itens de um módulo com aviso não lido, para a marca de novo.

**Motivo:** contar na leitura dispensa um contador gravado, que pode divergir. Uma pessoa tem poucas centenas de avisos em 30 dias.

**Como desfazer:** gravar o contador por pessoa na mesma transação do aviso.

## D11. Lido, num lugar só

**Decisão:** o estado de lido mora só em `notifications.read_at`. Nenhum módulo guarda outro.

- **Pela central ou pelo push:** o aplicativo chama `markNotificationsAsRead` com o `notificationId`.
- **Pela tela do módulo:** a tela do item usa o gancho `useOpenNotificationItem(module, itemIds)`, que marca como lidos todos os avisos daquele item.
- **O módulo mostra "novo" e o contador dele** a partir da central (D10). Por isso, o FR-012 vale sem sincronização.

**Motivo:** dois lugares para o mesmo estado divergem. Os módulos já têm a tela que abre o item, e o gancho é uma linha nela.

**Como desfazer:** o módulo volta a guardar a marca e a avisar a central.

**Alternativas descartadas:** cada servidor de módulo avisar a central quando o item é lido, o que transforma um GET em escrita e acrescenta uma chamada entre serviços; guardar "visto" no `tasks-api` (T5 da SPEC-037).

## D12. Aplicativo aberto na tela do item

**Decisão:** o servidor não sabe qual tela está aberta e envia o push. O aplicativo em primeiro plano decide, pelo `setNotificationHandler`: se o item do push é o da tela aberta, não mostra nada e marca o aviso como lido; se não é, mostra. O gancho de D11 informa ao tratador qual é o item aberto.

O resultado da verificação pode aparecer na tela antes de o aviso existir na central. Por isso, o gancho marca de novo quando o push chega e quando a tela sai. Assim o aviso fica lido mesmo sem permissão de notificação (cenários 4.4 e 2.3).

**Abrir o item pelo aviso:** cada tela de destino tem uma entrada em `notification-targets.js`, que confere o item no serviço do módulo antes de navegar. Resposta 404 ou 403 abre o NOTIF 40.10. Sem conexão, abre a tela do item, que já trata esse estado. Assim, a regra de quem vê continua no servidor do módulo (FR-008). O arquivo recusado é a exceção: ele já foi removido, e a tela do ARQ 01.21 abre sem consulta.

**Motivo:** é o comportamento da conversa aberta na SPEC-028 (cenário 2.4 dela). Saber a tela no servidor pediria uma conexão permanente.

**Como desfazer:** o aplicativo informa a tela aberta ao servidor, que deixa de enviar.

**Limite conhecido:** se a pessoa fecha o aplicativo antes de a saída da tela ser marcada, o aviso fica não lido.

## D13. Atualizar o sino com o aplicativo aberto

**Decisão:** sem WebSocket e sem consulta por temporizador. O resumo é pedido ao entrar, ao voltar ao primeiro plano, ao reconectar, quando um push chega em primeiro plano, quando a pessoa abre a tela principal de um módulo (no máximo uma vez a cada 30 segundos) e depois de marcar como lido, pela própria resposta.

**Motivo:** toda requisição autenticada renova a inatividade de 30 minutos do ADR-005. Um temporizador manteria a sessão viva com o celular parado na mesa. O WebSocket do SURA é do Chat (HLD, 5.5).

**Como desfazer:** criar um evento de notificação na conexão do Chat ou um temporizador que não conte como atividade.

**Limite conhecido:** sem permissão de notificação e parado na mesma tela, o contador só muda na próxima navegação. Outro aparelho vê o lido na próxima atualização dele, e não na hora.

## D14. Permissão negada

**Decisão:** com a permissão negada, o aplicativo não registra o aparelho e apaga o registro que existia. O estado é lido do sistema a cada volta ao primeiro plano. O aviso do NOTIF 40.11 aparece onde o frame o desenha: na tela principal do Chat, entre as abas e a lista, com "Abrir ajustes do celular" (`Linking.openSettings`). A permissão é pedida uma vez, depois do primeiro login com o acesso liberado. Na web não há push nem esse aviso.

**Ponto em aberto:** [NEEDS CLARIFICATION: onde o NOTIF 40.11 aparece para quem abre o aplicativo na Tela Inicial; ver D19, item C].

**Como desfazer:** é só do aplicativo.

## D15. Guarda e LGPD

**Decisão:**

| Dado | Onde | Quando sai |
| --- | --- | --- |
| Aviso (tipo, item, autor, resumo, lido) | `notifications` | 30 dias depois de `occurred_at`, pela rotina diária; a leitura já filtra por esse prazo |
| Dados do evento (`payload`) | `notification_events` | Quando o evento é processado |
| Chave do evento | `notification_events` | 30 dias, para a idempotência |
| Aparelho e token | `push_devices` | Logout, recusa do fornecedor, inativação ou 7 dias sem renovar |
| Pedido de envio | `notification_outbox` de cada módulo | Quando é aceito, ou em 30 dias |

O resumo pode trazer o e-mail do convidado ou o nome do arquivo, que o destinatário já conhecia (ADR-060, item 9). Os logs trazem só identificadores, contagens e um resumo do token. Nenhum evento de auditoria é gerado, porque nenhuma regra manda auditar aviso, e a ação de origem já é auditada pelo módulo.

**Motivo:** DEC-110 q3, com o mínimo de dado pessoal.

**Como desfazer:** o prazo é variável de ambiente. O que foi apagado não volta.

## D16. Aviso de convite cancelado: quem emite é o `users-api`

**Decisão:** o `users-api` grava o pedido de envio na transação que passa o convite a `invitation_cancelled` (passo 3 do ciclo da SPEC-010). O `org-api` não emite: ele só chama `cancelPendingInvitations`.

- **Destinatário:** `users.invited_by`. Sem esse dado, não há aviso.
- **Autor:** quem fez a operação (`requested_by`). Se for quem convidou, não há aviso (FR-006).
- **`eventKey`:** o `id` do registro em `invitation_cancellations`. **`groupKey`:** a `operation_key` sem o sufixo `:<n>` que a SPEC-010 põe nos blocos acima de 100 alvos, para a operação inteira ser um grupo só.
- **`params`:** `invitedEmail`, `reason`, `propertyName` e `resourceName`. O nome da propriedade vem de `lookupPropertiesByIds`, que o `users-api` já usa. O do setor ou do cargo não tem consulta, e o `org-api` passa a mandá-lo em `origin.resourceName`, campo opcional novo de `cancelPendingInvitations`.
- **Cancelamento individual:** não gera aviso. A spec só cita inativação, retirada de vínculo e transferência.

Os nomes são buscados **antes** da transação. Se a consulta falhar, o aviso sai sem o nome da propriedade, porque o campo é opcional.

**Estrutura Organizacional conta como emissor pelo `users-api`:** os cinco módulos da spec passam pelo caminho único, e só um dos dois serviços precisa do pedido de envio.

**Transferência:** hoje nenhuma transferência cancela convite. A DOC-069 q2 mantém o convite da propriedade quando a pessoa que convidou é transferida. Se uma spec criar esse cancelamento, ele entra com um `reason` novo. Fica na lista de ajustes da spec.

**Textos das confirmações (cenário 3.6):** volta o trecho "e quem enviou cada um será avisado", retirado pela DEC-031 q4 e pela DEC-033 q4 até o aviso existir. Nas cinco confirmações da SPEC-010, a linha passa de "{n} convites pendentes serão cancelados." a "{n} convites pendentes serão cancelados, e quem enviou cada um será avisado.". No singular, "1 convite pendente será cancelado, e quem o enviou será avisado.".

**Motivo:** a situação do convite, quem convidou e o motivo estão no banco do `users-api`.

**Como desfazer:** apagar a chamada e a tabela.

**Pontos em aberto:** [NEEDS CLARIFICATION: o que o toque nesse aviso abre; ver D19, item A] e [NEEDS CLARIFICATION: os textos dos outros quatro motivos; ver D19, item E].

## D17. Aviso de arquivo: quem emite é o `files-api`

**Decisão:** o pedido é gravado na transação de `repository.transition`, quando o arquivo passa a `released` ou a `removed` por recusa, por prazo vencido ou por conteúdo inválido.

- **Só a biblioteca** (`general`) gera `files.fileReleased` e `files.fileRejected`. A foto da propriedade (`propertyPhoto`) e o anexo do Chat (`chatAttachment`) ficam fora, porque a pessoa não os encontra em "Ver arquivos", e os textos dos frames falam dela.
- **Destinatário:** quem enviou. Sem autor, porque quem decide é a verificação.
- **`eventKey`:** o arquivo e o resultado. **`groupKey`:** o envio, em `uploadBatchId`, campo opcional novo de `CreateFileInput` que o aplicativo gera quando a pessoa confirma o envio. Sem ele, cada arquivo é um grupo.
- **Exclusão pelo usuário e limpeza de órfãos** não geram aviso.

**Motivo:** `transition` é o ponto único por onde as três saídas passam.

**Como desfazer:** apagar a chamada e a tabela; `uploadBatchId` é opcional.

**Alternativas descartadas:** agrupar por janela de tempo, que junta dois envios diferentes.

## D18. Aviso de foto de perfil recusada

**Decisão:** o mesmo ponto do `files-api`, para `profilePhoto` **já vinculada** (`file_links`). O vínculo só existe depois da conclusão do autocadastro (SPEC-017). Por isso, a foto recusada durante o preenchimento não gera aviso. O tipo é `profile.photoRejected`, e o item é o arquivo.

O toque abre o envio de nova foto que a SPEC-017 criou em `RejectedPhotoNotice`. A marca de "visto" do pop-up continua só da SPEC-017: abrir pela central não a altera, e o pop-up aparece uma vez por foto, como no cenário 5.2.

**Motivo:** é o único serviço que sabe da recusa.

**Como desfazer:** retirar o tipo do catálogo e a chamada.

## D19. O que não está decidido

Nenhuma resposta foi encontrada na aba Decisões do Suricato em 2026-12-14 (buscas por "notifica" e "SPEC-040"). Os cinco foram para a Bianca, que responde por PO e UX/UI, na DEC-115: A é a q1, B a q2, C a q3, D a q4 e E a q5.

**Respondidos em 2026-12-14 na DEC-115, todos com a recomendação abaixo:** A, a pessoa fica na central e o aviso fica lido; B, a central com os avisos do grupo no topo, pelo `groupId`; C, o 40.11 também na Tela Inicial, com o mesmo componente; D, fora desta spec; E, os textos da recomendação. As perguntas ficam abaixo como registro.

| Item | Pergunta | Recomendação |
| --- | --- | --- |
| A | [NEEDS CLARIFICATION: o que o toque no aviso de convite cancelado abre? Não há frame de detalhe] | Ficar na central, com o aviso marcado como lido. A linha já mostra o convidado, o destino e o motivo, que é o que o cenário 3.3 pede |
| B | [NEEDS CLARIFICATION: o que o toque no push agrupado (40.09) abre?] | A central, com os avisos do grupo no topo |
| C | [NEEDS CLARIFICATION: o NOTIF 40.11 aparece em que telas além do Chat?] | Também na Tela Inicial, que é a primeira ao abrir o aplicativo. O frame só o desenha no Chat |
| D | [NEEDS CLARIFICATION: o uso do acesso de emergência às pastas (ADR-054) gera aviso nesta spec?] | Não nesta spec: entra como tipo novo do catálogo pela spec de pastas |
| E | [NEEDS CLARIFICATION: o resumo do convite cancelado por propriedade inativada, cargo inativado, setor retirado do tipo de propriedade e cargo retirado do setor] | Repetir a frase do frame: "…porque {autor} inativou a propriedade", "…inativou o cargo {nome}", "…retirou o setor {nome} do tipo de propriedade" e "…retirou o cargo {nome} do setor". O NOTIF 10.01, proposta na página da SPEC-010 anterior ao 40.03, dizia "porque a Sede Curitiba foi inativada", sem o autor |

Com as respostas de A e B, o destino do convite cancelado continua `notificationCenter`, e o push agrupado de itens diferentes leva `groupId` em `params`.

**Divergências entre frame e regra, resolvidas pela regra** (`AGENTS.md`, Spec-Driven Development, regra 8) e levadas à UX/UI:

- o frame 40.03 mostra o nome do convidado, "Marina Souza"; o convite só tem o e-mail, e o resumo mostra o e-mail;
- o frame 40.03 diz "Toque para ver o motivo" no arquivo recusado; o cenário 4.2 e a DEC-065 q2 dizem sem o motivo, e o resumo fica sem essa frase;
- os frames 10.x da SPEC-010 (confirmações) estão sem "e quem enviou cada um será avisado", de propósito, até esta spec; a UX/UI repõe o trecho;
- o frame 40.09 só tem o texto com liberados e recusados; quando um dos dois é zero, o texto mostra só a outra quantidade.

## D20. Silêncio do Chat e o que cada spec passa a fazer

**Decisão:** o Serviço de Notificações **não conhece** o silêncio. O `chat-api` decide quem recebe cada aviso e deixa de fora quem silenciou a conversa, com as exceções da SPEC-028. Os avisos dos outros módulos não passam pelo `chat-api`, e por isso o silêncio não os afeta (FR-017).

| Continua no `chat-api` (SPEC-028) | Passa ao `notifications-api` |
| --- | --- |
| Quem recebe cada push, com silêncio, menção, @todos e solicitação | Registro e remoção do aparelho |
| Contador por conversa e total do Chat | Emissores, tokens e credenciais |
| `notificationState.updated`, o evento aos aparelhos da pessoa | Texto, som, cartão e destino de cada tipo |
| `pendingCount` de cada destinatário | Descarte do inativado e do próprio autor |
| Aviso dentro do Chat (DEC-087) | Central, lido e guarda |

Tipos que as outras specs acrescentam, cada um com a linha no contrato e a entrada no catálogo:

| Spec | Tipos | Central |
| --- | --- | --- |
| SPEC-028 (#165) | Mensagem comum do Chat | Não |
| SPEC-030 (#167) | Menção direta e @todos | Sim |
| SPEC-023 (#160) | Solicitação de conversa | Sim |
| SPEC-037 (#179) | Os de tarefa do TAR 37.10 | Sim |

**Motivo:** o FR-002 mantém em cada spec quando avisar, quem recebe e o texto. O silêncio é regra de conversa.

**Como desfazer:** não se aplica; é a divisão do ADR-060, item 3.
