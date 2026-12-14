# Contratos da SPEC-040

Esta pasta não substitui os contratos oficiais de [`docs/04-contratos/`](../../../docs/04-contratos/openapi/) (constituição, II). Ela resume o que muda em cada um e lista os casos de teste por cenário de aceite.

## Contrato novo, já nesta branch

[Contrato OpenAPI de Notificações](../../../docs/04-contratos/openapi/notificacoes.openapi.yaml), versão 0.1.0, registrado no `redocly.yaml` e no [README dos contratos](../../../docs/04-contratos/openapi/README.md):

| Operação | Rota | Para quê |
| --- | --- | --- |
| `listNotifications` | `GET /notifications` | Central, por cursor (D10) |
| `getNotificationUnreadSummary` | `GET /notifications/unread-summary` | Sino e contador de cada módulo (D10 e D13) |
| `listUnreadNotificationItems` | `GET /notifications/unread-items` | Marca de novo na lista do módulo (D11) |
| `markNotificationsAsRead` | `POST /notifications/read` | Lido pelo aviso ou pelo item (D11) |
| `markAllNotificationsAsRead` | `POST /notifications/read-all` | "Marcar todos como lidos" |
| `registerPushDevice` | `PUT /notifications/push-device` | Registro do aparelho (D9) |
| `removePushDevice` | `POST /notifications/push-device/remove` | Logout e permissão retirada (D9) |
| `publishNotifications` (interna) | `POST /notifications/events` | Caminho único dos módulos (D3) |

## Acréscimos já nesta branch

| Contrato | Onde | Acréscimo | Código que muda junto |
| --- | --- | --- | --- |
| [Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) | `ServiceIdentifier` | `notificacoes` | `REGISTERED_SERVICES`, no `auth-api` |
| [Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) | `lookupUserDirectory` | `notificacoes` em `x-sura-consumidor` | `INTERNAL_OPERATION_CONSUMERS`, no `users-api` |

Os testes dos dois serviços conferem essas listas contra uma cópia escrita no próprio teste, e não contra o arquivo do contrato. Por isso, eles não acusam a diferença sozinhos: o código e a cópia do teste mudam juntos, nas primeiras tarefas da Base.

## Acréscimos que esperam outro PR

São opcionais e não precisam de ADR. Alteram operações que só existem, ou mudam muito, na branch de outra spec, e entram nesta branch logo depois do merge dela, antes do código correspondente:

| Contrato | Operação | Acréscimo | Espera |
| --- | --- | --- | --- |
| Arquivos | `createFile`, em `CreateFileInput` | `uploadBatchId`, UUID opcional: o mesmo em todos os arquivos de um envio. Só agrupa o aviso (D17) | #191 |
| Usuários | `cancelPendingInvitations`, em `origin` | `resourceName`, texto opcional de 1 a 255: o nome do setor ou do cargo da operação. Só aparece no aviso (D16) | #189 |

## Uso por outras specs

A spec dona do aviso acrescenta o valor a `NotificationType` e, se precisar, a `NotificationScreen`, com a linha da tabela e a entrada no catálogo do `notifications-api` (D20). Nenhuma outra parte do contrato muda.

## Casos de teste por cenário

`U` é teste unitário, `C` de contrato, `I` de integração e `A` do aplicativo (Jest). "Espera" indica o PR sem o qual o caso não fecha de ponta a ponta.

| Cenário | Caso | Camada | Espera |
| --- | --- | --- | --- |
| 1.1 | Cada tipo do catálogo, e um tipo de teste de `chat` e de `tasks`, gera um push com título e texto do catálogo, o autor quando houver, e nenhum valor de `params` | U, I | Os tipos reais do Chat e de Tarefas são testados nas specs deles |
| 1.2 | Toque com sessão abre o destino; sem sessão, abre depois do login; com outra pessoa, é descartado; item 404 ou 403 mostra o 40.10 | A | — |
| 1.3 | Destinatário `inactive` não gera aviso nem push e perde os aparelhos; registro vencido ou removido não recebe | I | — |
| 1.4 | O autor entre os destinatários é descartado, e os outros recebem | I | — |
| 1.5 | Sem permissão: não registra, apaga o registro, o aviso aparece na central, e o 40.11 aparece com o botão dos ajustes | A, I | Telas além do Chat: D19, item C |
| 1.6 | Segundo aviso do grupo usa a mesma chave de cartão, sem som e com a quantidade; grupos diferentes não se juntam | U, I | — |
| 2.1 | Resumo com a contagem; sino com número, com "99+" e sem contador | C, A | — |
| 2.2 | Ordem do mais novo para o mais antigo, cursor estável com avisos na mesma hora, campos da linha, grupos HOJE e ONTEM | I, C, A | — |
| 2.3 | Tocar abre o item, marca como lido e diminui o contador; segundo aparelho lê o estado novo; `read_at` não muda na repetição; aviso de outra pessoa é ignorado | I, A | — |
| 2.4 | "Marcar todos" zera o contador e não alcança outra pessoa | I, A | — |
| 2.5 | Marcar por `items` de `tasks` zera o aviso na central e o contador do módulo, e o contrário também | I, A | Tela de Tarefas: SPEC-036 (#178) e SPEC-037 (#179) |
| 2.6 | Sem aviso, mostra o 40.04 | C, A | — |
| 2.7 | Sem conexão com lista carregada, mostra o 40.06 e atualiza ao reconectar; sem nada carregado, mostra o 40.07 | A | — |
| 2.8 | Aviso de item indisponível abre o 40.10 e volta à central | A | — |
| 3.1 | Cada um dos cinco motivos grava um pedido na transação do cancelamento; a transação desfeita não grava; o cancelamento individual não grava | I | #189 |
| 3.2 | O push do convite não traz e-mail, propriedade nem setor | U | — |
| 3.3 | O resumo traz o e-mail, a propriedade e o motivo | U, A | #189; outros quatro motivos: D19, item E; toque: D19, item A |
| 3.4 | Três convites com a mesma chave: um push com a quantidade 3 e três avisos | I | — |
| 3.5 | Quem convidou está `inactive`: nada é guardado nem enviado | I | — |
| 3.6 | As cinco confirmações voltam a dizer que quem convidou será avisado | A | #189 |
| 4.1 | Liberado: pedido na transação, aviso para quem enviou, toque abre o arquivo | I, A | #191 |
| 4.2 | Recusado, inclusive por prazo e conteúdo inválido: aviso sem motivo, toque abre o ARQ 01.21 | I, A | #191 |
| 4.3 | O push não traz o nome do arquivo | U | — |
| 4.4 | Com a tela de resultado aberta, o push não é mostrado, e o aviso fica lido, mesmo quando o resultado aparece antes do aviso | A | #191 |
| 4.5 | Cinco arquivos do mesmo envio: um cartão, que termina em "4 liberados e 1 recusado", um som e cinco avisos | I | #191 para o `uploadBatchId` |
| 5.1 | Foto vinculada recusada gera o aviso; foto sem vínculo não gera; toque abre o envio de nova foto | I, A | #191 e #197 |
| 5.2 | Abrir pela central não altera a marca do pop-up, que aparece uma vez por foto | A | #197 |

Além dos cenários:

| Regra | Caso | Camada |
| --- | --- | --- |
| FR-001 e SC-001 | Nenhum serviço além do `notifications-api` cita FCM, APNs ou token de push (busca no repositório) | U |
| FR-003 e SC-003 | O catálogo e o contrato têm os mesmos tipos, parâmetros e telas | C |
| SC-002 | Publicação aceita é despachada sem esperar o laço; medição manual no quickstart | I |
| SC-005 | Um tipo de teste percorre publicação, central e push sem outra mudança | I |
| FR-017 | Nenhum código do `notifications-api` trata silêncio; tipo de outro módulo não consulta o Chat | U |
| FR-018 | Nenhuma rota nem tela de preferência de avisos | U |
| FR-019 | Aviso de 31 dias não aparece, mesmo antes da rotina; a rotina o apaga | I |
| D3 | Publicação repetida devolve `duplicate`; emissor fora do ar e de volta entrega uma vez só; 400 num lote isola o evento inválido e entrega os outros | I, U |
| D4 | Dois despachantes não processam o mesmo evento; Usuários fora mantém o evento; reserva vencida volta | I |
| D6 | Tipo de módulo que não é de quem chama, `param` desconhecido ou obrigatório ausente: 400, com `details.field`, e nada do pedido é gravado | C |
| ADR-031 | Sem token de serviço, 401; consumidor fora da lista, 403; pelo gateway, 404 | C |
