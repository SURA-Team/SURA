# Pesquisa: Envio e recebimento de mensagens em tempo real

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-02

As decisões de produto estão na spec e na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): DEC-003 q2, DEC-007 q2, DEC-015 q1 e DEC-017 q3 e q4. As de mão única desta spec ficam no [ADR-043 — Conexão em tempo real do Chat](../../docs/02-arquitetura/adrs/ADR-043-conexao-em-tempo-real-do-chat.md), escrito nesta branch. Aqui ficam as decisões técnicas do plano, com as alternativas. Não restou nenhum `NEEDS CLARIFICATION`.

A spec cresce sobre a [SPEC-022 — Conversas: 1 pra 1, grupos e canais](../022-conversas/spec.md), ainda em PR (#159): o `chat-api`, o banco `sura_chat`, os períodos de participação, o perfil exibido (`ChatProfile`), as permissões do Chat e o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) nascem lá. Os nomes de tabelas, operações e regras daquela spec citados aqui são os do PR #159 e só valem depois do merge dele (ver [R14](#r14-dependência-da-spec-022-e-ordem-do-trabalho)).

## R1. Envio pelo REST, recebimento pelo WebSocket

- **Decisão:** o aplicativo **envia** a mensagem por uma operação REST nova, `sendMessage` (`POST /chat/conversations/{conversationId}/messages`), e **recebe** as mensagens novas pela conexão WebSocket, que só leva eventos do servidor para o aparelho. A resposta HTTP 201 do envio é a confirmação do servidor: traz a mensagem gravada, com a data e hora e a posição (`seq`) definidas pelo servidor.
- **Motivo:**
  - o envio reaproveita tudo o que o Chat já tem no REST: autenticação e permissões pela Auth API (ADR-005 e ADR-007), validação HTTP 400 (ADR-011), respostas de autorização (ADR-019), testes de contrato contra o OpenAPI e o mock de cliente;
  - no API Gateway, uma mensagem enviada pelo WebSocket chegaria ao `chat-api` como uma chamada HTTP de integração, sem o access token do usuário (ele só existe no `$connect`). O servidor teria de confiar na conexão para autorizar cada envio;
  - o envio sem conexão em tempo real continua funcionando (história 3): o aparelho que perdeu o WebSocket ainda envia pelo REST;
  - a confirmação e o erro do envio vêm na mesma resposta, com o status HTTP, sem correlacionar mensagens assíncronas.
- **Alternativas:** enviar pelo WebSocket (rota `sendMessage` do API Gateway), recusado pelos motivos acima; os dois caminhos, recusado por duplicar regra e testes sem ganho para o usuário.

## R2. API WebSocket do API Gateway com a API de conexões

- **Decisão:** a conexão em tempo real é a API WebSocket do Amazon API Gateway, como já dizem o [HLD geral do SURA, seção 5.5](../../docs/02-arquitetura/hld/hld-geral-sura.md#55-comunicação-em-tempo-real), e as restrições técnicas da constituição. O API Gateway mantém os sockets abertos; o `chat-api` não guarda socket nenhum:
  - `$connect` e `$disconnect` viram chamadas HTTP do API Gateway a duas rotas de integração do `chat-api`, pela integração privada (VPC Link);
  - para entregar um evento, o `chat-api` chama a API de gerenciamento de conexões do API Gateway (`PostToConnection`, e `DeleteConnection` para fechar), com o `boto3`, que o `files-api` e o `auth-api` já usam;
  - a rota `ping` do aparelho é respondida pelo próprio API Gateway (integração `MOCK`), sem chamar o `chat-api`.
- **Motivo:** com o socket no API Gateway, qualquer tarefa do `chat-api` no ECS entrega a qualquer conexão. O serviço escala no Fargate sem afinidade de sessão e sem um barramento entre as tarefas (HLD, seção 5.4: sem mensageria). É serviço gerenciado (constituição, princípio IX).
- **Limites do API Gateway que o desenho respeita:** a conexão dura no máximo 2 horas e cai depois de 10 minutos sem tráfego. O aparelho manda `ping` a cada 5 minutos, e a conexão vence antes das 2 horas, junto com o access token ([R6](#r6-vínculo-da-conexão-com-a-sessão-e-com-a-inatividade)). O `ping` não chega ao `chat-api` e não renova a sessão: não é a operação de ping que o ADR-005 exclui.
- **Alternativas:** o `chat-api` manter os sockets (WebSocket do FastAPI atrás de um ALB), recusado porque contraria o HLD, exige afinidade ou um barramento entre as tarefas para entregar a quem está conectado em outra tarefa, e mensageria exige ADR; AWS AppSync ou IoT Core, recusados por serem outro produto, fora do HLD, e um contrato de terceiros no aplicativo.

## R3. Ordem e posição das mensagens: `seq` por conversa

- **Decisão:** cada mensagem recebe um número de sequência (`seq`) por conversa, crescente, sem lacunas, gravado na mesma transação da mensagem. O `chat-api` trava a linha da conversa (`UPDATE conversations SET last_seq = last_seq + 1 ... RETURNING`), grava a mensagem com `created_at = clock_timestamp()` depois da trava e atualiza `last_message_at` e `last_activity_at`. A ordem exibida é a do `seq`.
- **Motivo:**
  - todos veem a mesma ordem (FR-005 e o caso de borda das duas mensagens no mesmo instante), e ela é a do servidor, não a do relógio do aparelho (cenário 1.3);
  - com `clock_timestamp()` lido depois da trava, a data e hora acompanha o `seq`;
  - a lacuna no `seq` mostra ao aparelho que ele perdeu um evento ([R5](#r5-entrega-em-tempo-real-sem-perder-mensagem-confirmada)).
- **Custo:** os envios numa mesma conversa são serializados pela trava da linha. Para o volume de uma conversa de chat, inclusive o canal geral, que só recebe de quem tem `chat.generalChannel.publish`, a espera é de milissegundos. Conversas diferentes não disputam a trava.
- **Alternativas:** ordenar por `created_at` e `id`, recusado porque duas transações concorrentes podem gravar fora de ordem e o aparelho não detecta a perda; sequência global do banco, recusada porque tem lacunas e não serve para detectar perda por conversa.

## R4. Uma gravação por mensagem: `clientMessageId`

- **Decisão:** o aplicativo gera um UUID (`clientMessageId`, com o `expo-crypto`, já instalado) quando o colaborador toca em enviar e manda o mesmo valor em toda nova tentativa daquela mensagem. O banco tem índice único em `(author_user_id, client_message_id)`. Se a mensagem já existe, `sendMessage` responde HTTP 200 com a mensagem gravada, sem gravar de novo nem reenviar o evento; a primeira gravação responde HTTP 201.
- **Mesmo `clientMessageId` com texto ou conversa diferente:** HTTP 409 `MESSAGE_CLIENT_ID_CONFLICT`, sem gravar. Só acontece por erro do cliente.
- **Motivo:** cumpre o FR-004, o SC-003, o cenário 3.3 e o toque duplo, mesmo quando a resposta do primeiro envio se perdeu na rede.
- **Alternativas:** cabeçalho `Idempotency-Key` com tabela própria de chaves, recusado porque o identificador faz parte da mensagem e serve também para o aparelho casar o evento recebido com a mensagem que ele mostrou como "enviando"; deduplicar por texto e horário, recusado por recusar mensagens repetidas de propósito.

## R5. Entrega em tempo real sem perder mensagem confirmada

A entrega pelo API Gateway é de **no máximo uma vez**: um `PostToConnection` pode falhar, a tarefa pode cair no meio da distribuição e o aparelho pode estar trocando de conexão. O SC-002 ("nenhuma mensagem confirmada deixa de aparecer") é cumprido pela recuperação, e não pela entrega:

1. **Distribuição depois do commit.** Gravada a mensagem, o `chat-api` responde ao autor e, numa tarefa em segundo plano do mesmo processo, envia o evento `message.created` a todas as conexões abertas dos participantes vigentes da conversa, inclusive as outras conexões do autor (FR-009). As chamadas vão em paralelo, até `CHAT_REALTIME_FANOUT_CONCURRENCY` (padrão 50) ao mesmo tempo, com timeout de 2 segundos cada. Conexão que responde `410 Gone` é apagada do registro.
2. **Lacuna detectada pelo `seq`.** O aparelho guarda, por conversa carregada na tela, o último `seq` que conhece. Recebido um evento com `seq` maior que o último mais 1, ele busca o intervalo com `listConversationMessages` e `afterSeq`.
3. **Ao reconectar e ao voltar ao primeiro plano** (`AppState`), o aparelho busca de novo a lista de conversas (`listConversations`, que passa a trazer a última mensagem e a indicação de não lida, [R9](#r9-indicação-de-não-lida-na-lista)) e, na conversa aberta, as mensagens depois do último `seq` conhecido (FR-007, cenário 3.4, SC-004).

As buscas do passo 2, disparadas por uma mensagem que chega, só acontecem se houve interação do colaborador dentro da janela de inatividade da sessão; sem interação, ficam para a próxima ([R6](#r6-vínculo-da-conexão-com-a-sessão-e-com-a-inatividade)). O passo 3 já acontece numa interação: a reconexão depois do prazo e a volta ao primeiro plano.

- **Por que não confirmar a entrega pelo aparelho e reenviar:** o recibo por destinatário é da [SPEC-025](../025-status-de-entrega-e-leitura/spec.md), e reenviar exigiria fila e estado por conexão. A recuperação por `seq` dá a mesma garantia com uma consulta.
- **Por que em segundo plano no processo, e não numa fila:** sem mensageria na arquitetura inicial (HLD, seção 5.4). Se o processo cair depois do commit e antes de distribuir, os aparelhos recuperam pelo passo 3 ou pelo passo 2 na mensagem seguinte. A perda é de tempo real, nunca da mensagem.
- **Meta do SC-001 (2 segundos em 95% dos envios):** o caminho é o commit, a resposta ao autor e um `PostToConnection` por conexão, em paralelo. Com 50 chamadas simultâneas de cerca de 50 ms, mil conexões abertas num canal se resolvem em cerca de 1 segundo. O acervo não registra o número de colaboradores ([plano, escala](plan.md#contexto-técnico)); o paralelismo é configurável.

## R6. Vínculo da conexão com a sessão e com a inatividade

- **Decisão (ADR-043, itens 3 a 5):**
  - a conexão vale até o `exp` do access token usado para pedir o ticket ([R7](#r7-autenticação-da-conexão-ticket-de-uso-único)), no máximo 15 minutos (ADR-005). Vencida, o `chat-api` envia `connection.closing` com `expired`, deixa de entregar a ela e a fecha (`DeleteConnection`) na próxima distribuição ou na rotina de limpeza;
  - o aparelho **não** renova o access token antes do `exp`: o ADR-005 só permite a renovação depois da expiração ou de um HTTP 401, "nunca por temporizador". Com a conexão vencida, o aparelho pede o ticket, recebe o 401, renova o token pelo fluxo do ADR-005, pede o ticket de novo e reconecta. O intervalo sem conexão é o dessas três chamadas, e as mensagens dele voltam pela recuperação ([R5](#r5-entrega-em-tempo-real-sem-perder-mensagem-confirmada), passo 3);
  - o ticket pedido com o token perto do `exp` gera uma conexão curta, de segundos. É o comportamento esperado: quando ela vence, o aparelho segue o mesmo fluxo. O aparelho não espera o token vencer para pedir o ticket, porque a espera seria um intervalo maior sem conexão;
  - o aparelho só reconecta depois do prazo, e só faz as chamadas REST disparadas por mensagens que chegam (a marca de leitura de [R9](#r9-indicação-de-não-lida-na-lista) e a busca da lacuna de [R5](#r5-entrega-em-tempo-real-sem-perder-mensagem-confirmada), passo 2), se houve interação do colaborador dentro da janela de inatividade da sessão (`sessionInactivityTimeout`, 30 minutos, ADR-005). Sem interação, deixa a conexão vencer e adia essas chamadas. Na próxima interação, o fluxo normal de sessão do ADR-005 (renovação ou desbloqueio local) volta a abrir a conexão e recuperar as mensagens;
  - a inativação fecha na hora todas as conexões do colaborador: o `syncChatMember` com `status: inactive`, da SPEC-022, passa também a fechar as conexões (FR-008, cenário 2.4);
  - o logout fecha a conexão no aparelho. A sessão revogada em outro aparelho ou encerrada por inatividade deixa de receber ticket novo, e a conexão aberta acaba no `exp`, em até 15 minutos (FR-008).
- **Motivo:** o ADR-005 diz que "não existe confirmação de atividade, nem operação de ping": cada requisição autenticada renova a janela de 30 minutos. Uma conexão que se renovasse sozinha, por temporizador, manteria a sessão viva até o teto de 12 horas num aparelho largado com o Chat aberto. O mesmo vale para as chamadas REST disparadas por mensagens que chegam. Com a reconexão e essas chamadas condicionadas à interação, a conexão em tempo real dura o mesmo que a sessão duraria sem ela. Com o aplicativo parado, o aviso de mensagem nova é o push da [SPEC-028](../028-notificacoes/spec.md).
- **Limite registrado no ADR-043:** a sessão revogada (não a inativação) continua recebendo eventos pela conexão já aberta por até 15 minutos, o mesmo prazo em que o próprio access token ainda é aceito por assinatura. A Auth API não avisa os outros serviços da revogação, e acrescentar esse aviso fica fora desta spec.
- **Alternativas:** conexão sem prazo até o limite de 2 horas do API Gateway, recusada porque a sessão revogada ou vencida por inatividade continuaria recebendo mensagens; renovar a conexão por temporizador, recusado pelo ADR-005; uma mensagem `renew` pelo próprio WebSocket, recusada porque precisa de outra rota de integração e tem o mesmo efeito na sessão que o ticket novo.

## R7. Autenticação da conexão: ticket de uso único

- **Decisão (ADR-043, item 2):** o aparelho pede um ticket com `createRealtimeTicket` (`POST /chat/realtime/tickets`), operação REST autenticada como as demais (JWT do ADR-005 e Auth API, o que confere a sessão e o colaborador ativo), e abre a conexão em `wss://<host>/api/v1/chat/realtime?ticket=<valor>`. O ticket:
  - é um valor aleatório de 32 bytes (`secrets.token_urlsafe`), devolvido uma vez; o banco guarda só o SHA-256;
  - vale 60 segundos e um uso só;
  - guarda o usuário, o `sessionId` e o `exp` do access token que o pediu, que viram o prazo da conexão.
- **Motivo:** o aplicativo web não consegue mandar cabeçalho `Authorization` na abertura do WebSocket, e o access token na URL ficaria em logs de acesso por 15 minutos válidos (constituição, princípio IV: token completo não vai a log). O ticket na URL não serve para mais nada depois do primeiro uso nem depois de 60 segundos.
- **Recusa no `$connect`:** ticket ausente, vencido, já usado ou de colaborador que não está ativo no Chat. O `chat-api` responde HTTP 401 ao API Gateway, que recusa o *handshake*; o aparelho pede um ticket novo, e, se o próprio pedido do ticket falhar com 401, segue o fluxo de sessão do ADR-005.
- **Alternativas:** access token na URL, recusado pelos logs; access token no subprotocolo (`Sec-WebSocket-Protocol`), recusado porque também é registrado por proxies e o API Gateway exige ecoar o valor na resposta; autorizador Lambda no `$connect`, recusado por trazer outro componente para fazer o que a rota de integração já faz.

## R8. Rotas de integração do API Gateway

- **Decisão (ADR-043, item 6):** `$connect` e `$disconnect` chegam ao `chat-api` em duas rotas de integração, `POST /chat/realtime/connections/{connectionId}` e `DELETE /chat/realtime/connections/{connectionId}`, que:
  - nunca são expostas no API Gateway como rotas REST públicas (ADR-031);
  - recebem o ticket do `$connect` no corpo, mapeado pelo API Gateway a partir da *query string*;
  - fora de `local` e `test`, exigem o cabeçalho `X-Sura-Realtime-Gateway-Secret`, com um segredo do AWS Secrets Manager que o API Gateway injeta na integração. Comparação em tempo constante; o valor nunca vai a log.
- **Motivo:** quem chama é o API Gateway, que não obtém token de serviço da Auth API (ADR-031). A integração privada já isola a rede; o segredo impede que outra origem dentro da rede registre conexões em nome de alguém. É uma exceção ao ADR-031, registrada no ADR-043.
- **Contrato:** as duas rotas ficam no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), com a tag `Interno` e `x-sura-consumidor: [api-gateway]`, para que o mock e os testes de contrato as cubram como as demais.
- **Alternativas:** token de serviço do ADR-031, impossível para o API Gateway; mTLS entre o API Gateway e o balanceador interno, recusado por exigir certificados próprios para o mesmo efeito.

## R9. Indicação de não lida na lista

- **Decisão:** cada período de participação ganha `last_read_seq`, o último `seq` que o colaborador viu naquela conversa. Ele começa no `last_seq` da conversa na entrada (DEC-017 q3: quem entra só vê dali em diante) e avança:
  - quando o colaborador envia (a própria mensagem conta como lida);
  - quando o aplicativo chama `markConversationRead` (`POST /chat/conversations/{conversationId}/read`, com `lastReadSeq`), ao abrir a conversa e quando aparece nela uma mensagem nova, se houve interação dentro da janela de inatividade da sessão ([R6](#r6-vínculo-da-conexão-com-a-sessão-e-com-a-inatividade)). Sem interação, a marca é enviada na próxima, com o último `seq` visível. O valor só avança, nunca volta, e é limitado ao `last_seq` da conversa.
- A lista de conversas passa a trazer `lastMessage` (prévia da última mensagem) e `hasUnread` (`last_seq` maior que `last_read_seq`). O aparelho que recebe `message.created` de uma conversa que não está aberta sobe a conversa e marca não lida na hora, sem consultar o servidor (cenário 1.2).
- **Fronteira com as outras specs:** o recibo de leitura por destinatário e o momento exato da leitura são da [SPEC-025](../025-status-de-entrega-e-leitura/spec.md); o contador de não lidas e a sincronização dele entre aparelhos, da [SPEC-028](../028-notificacoes/spec.md). As duas crescem sobre `last_read_seq` sem mudar o que esta spec entrega: o contador é a quantidade de mensagens de outros autores com `seq` acima dele.
- **Alternativas:** marcar não lida só no aparelho, em memória, recusado porque a marca some ao reabrir o aplicativo e não volta na recuperação depois de ficar sem conexão (DEC-017 q4: nada fica guardado no aparelho); antecipar o contador da SPEC-028, recusado por ampliar o escopo.

## R10. Validação do texto

- **Decisão:** `body` é texto de 1 a 4.000 caracteres, contados como pontos de código Unicode (o `len` do Python e o `Array.from(texto).length` no aplicativo), gravado como foi escrito, com quebras de linha e emoji. Texto vazio ou só com espaços em branco (`str.strip()` vazio) é recusado. As duas recusas respondem HTTP 400 `VALIDATION_ERROR`, com o campo `body` em `details` (ADR-011). Caracteres de controle diferentes de quebra de linha e tabulação são recusados da mesma forma.
- **Motivo:** cumpre o FR-006 e os cenários 1.5 e 1.6 com a contagem que o aplicativo consegue reproduzir para avisar antes do envio (princípio VIII: o aplicativo valida para dar resposta rápida, e a regra vale no servidor).
- **Alternativa:** contar grafemas, recusado porque exige biblioteca nos dois lados e o limite de 4.000 é folgado; um emoji composto conta mais de um, o que só aproxima o limite.

## R11. Quem envia: a mesma regra de `viewer.canPublish`

- **Decisão:** `sendMessage` aplica a mesma função de domínio que calcula `viewer.canPublish` na SPEC-022, sem regra nova:
  - sem participação vigente na conversa, ou conversa inexistente: HTTP 404 `CONVERSATION_NOT_FOUND` (revisão de 2026-12-01 do ADR-019). Cobre quem nunca participou, quem foi removido e quem saiu (cenários 2.1 e 2.3);
  - canal geral sem `chat.generalChannel.publish`: HTTP 403 `FORBIDDEN`, com `details.requiredPermission` (DEC-003 q2, ADR-019, cenário 2.2);
  - conversa só leitura (1 pra 1 com colega inativo, canal de propriedade inativa), canal manual sem `can_publish` ou colaborador que não está ativo no Chat: HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED`, como na SPEC-022 (cenário 2.4, DEC-007 q2);
  - a conversa 1 pra 1 passa a aparecer para o colega a partir da primeira mensagem (`last_message_at` preenchido), como a SPEC-022 já prevê.
- **Situação do colega na conversa 1 pra 1, sem o cache:** o cache de perfis da SPEC-022 pode estar até 60 segundos atrasado, e a [pesquisa da SPEC-022, R4](../022-conversas/research.md#r4-nome-foto-cargo-e-propriedade-resolvidos-na-consulta) deixa para o envio a conferência da situação do colega. Por isso, na conversa 1 pra 1, `sendMessage` consulta o colega em `lookupUserDirectory` sem passar pelo cache, antes da gravação, e usa o `status` lido nessa consulta na decisão de `canPublish`:
  - colega inativo: HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED`, como a conversa só leitura, mesmo que o cache ainda o mostre ativo (DEC-007 q2);
  - Serviço de Usuários sem resposta: HTTP 503 `SERVICE_UNAVAILABLE`, sem gravar (*fail closed*, como na SPEC-022). O aplicativo marca a mensagem como não enviada (cenário 3.5);
  - nas outras conversas, a regra não muda: grupos e canais não ficam só leitura pela situação de um participante.

  O custo é uma chamada interna a mais, só no envio 1 pra 1, dentro da meta de p95 de 300 ms de `sendMessage`.
- **Perfil restrito (DEC-015 q1):** a regra e os dados são da [SPEC-023](../023-solicitacoes-e-perfil-restrito/spec.md), ainda em PR. Ela entra na mesma função de `canPublish`, e o envio a herda sem mudança no `sendMessage`. A spec que receber merge depois liga as duas: se a SPEC-023 entrar antes, esta branch aplica a regra dela no envio; se entrar depois, a SPEC-023 a aplica.
- **Sessão vencida durante o uso:** o envio recebe HTTP 401 `AUTH_ACCESS_TOKEN_FAILED`, e o aplicativo segue o fluxo do ADR-005 (caso de borda da spec). A mensagem fica como não enviada se a renovação falhar.

## R12. Registro das conexões no banco do Chat

- **Decisão:** as conexões abertas ficam na tabela `realtime_connections` do banco `sura_chat` ([modelo de dados](data-model.md)), e os tickets em `realtime_tickets`. Sem Redis.
- **Limpeza:** a cada distribuição, conexão vencida ou que respondeu `410 Gone` é apagada. A rotina `chat-member-reconciliation` da SPEC-022 ganha um passo: apagar tickets vencidos e fechar e apagar conexões vencidas, a cada volta.
- **Motivo:** o volume é o de colaboradores conectados ao mesmo tempo, e a consulta de distribuição junta participantes vigentes e conexões num índice só. O Redis do ADR-009 é da Auth API, e acrescentar um Redis ao Chat é infraestrutura nova sem necessidade (princípio IX).
- **Alternativas:** Redis, recusado pelo motivo acima; DynamoDB, recusado por ser outro banco, fora das restrições técnicas.

## R13. Ambiente local: emulador do API Gateway WebSocket

- **Decisão:** o ambiente local ganha o contêiner `realtime-gateway`, um emulador pequeno em Python (Starlette e `httpx`, com `uvicorn`) em `infra/compose/realtime-gateway/`, que faz no Compose o papel do API Gateway:
  - aceita a conexão WebSocket em `/api/v1/chat/realtime`, chama a rota de integração do `$connect` do `chat-api` com um `connectionId` gerado e recusa o *handshake* se o `chat-api` recusar;
  - responde o `ping` sem chamar o `chat-api` e chama a rota do `$disconnect` quando o socket fecha;
  - expõe `POST` e `DELETE /@connections/{connectionId}`, no formato da API de gerenciamento de conexões, para o `chat-api` entregar e fechar;
  - derruba a conexão depois de 10 minutos sem tráfego e de 2 horas abertas, como o API Gateway.
- O `chat-api` usa o mesmo adaptador do `boto3` nos dois casos, com `CHAT_REALTIME_MANAGEMENT_ENDPOINT` apontando para o emulador no Compose. O gateway `nginx` local encaminha `/api/v1/chat/realtime` com *upgrade* para o emulador.
- **Fora de homologação e produção:** a imagem do emulador só existe no `docker-compose.yml`, como os mocks de dependência (HLD, seção 5.4), e nenhum arquivo de infraestrutura da AWS a referencia.
- **Motivo:** não há emulador gratuito do API Gateway WebSocket. Sem ele, o tempo real só seria testado na AWS, e o ADR-022 põe o backend na máquina de quem desenvolve.
- **Alternativas:** LocalStack, recusado porque a API WebSocket do API Gateway é da versão paga; `serverless-offline`, recusado por trazer o Serverless Framework, que o SURA não usa; o `chat-api` aceitar o socket direto no ambiente local, recusado porque o caminho local seria diferente do da AWS e os testes não cobririam as rotas de integração.

## R14. Dependência da SPEC-022 e ordem do trabalho

- **Situação em 2026-12-02:** a SPEC-022 está implementada e em PR (#159), sem merge. O `chat-api`, o banco `sura_chat` e o `chat.openapi.yaml` não existem na `dev`. A SPEC-023 também está em PR (#160).
- **Decisão:** esta branch **não** recebe a branch da SPEC-022 antes do merge dela. Nesta etapa entram o plano, o contrato WebSocket novo em `docs/04-contratos/websocket/`, que não depende do arquivo da SPEC-022, e o ADR-043. As alterações do `chat.openapi.yaml` estão descritas operação por operação em [contracts/README.md](contracts/README.md) e entram no contrato oficial como primeira tarefa do `tasks.md`, depois do merge da SPEC-022 e da `dev` nesta branch, antes de qualquer código.
- **Motivo:** branch e PR aberto são propostas (AGENTS.md, "Fonte de verdade"), e a premissa da spec diz que ela espera o merge da SPEC-022. Trazer a branch da SPEC-022 para cá misturaria os dois PRs e obrigaria a refazer o merge a cada ajuste da revisão dela.
- **Consequência:** o `/speckit-tasks` pode rodar sobre este plano, mas o `/speckit-implement` só começa depois do merge da SPEC-022 e da aplicação do contrato REST nesta branch.

## R15. Aplicativo

- **Cliente em tempo real:** `apps/mobile/src/services/chat/realtime/`, com o `WebSocket` do React Native, sem biblioteca nova. Cuida do ticket, da conexão, do `ping` a cada 5 minutos, da reconexão depois do `exp` com a renovação do token pelo 401 e da regra de interação ([R6](#r6-vínculo-da-conexão-com-a-sessão-e-com-a-inatividade)) e da reconexão depois de uma queda, com espera crescente e aleatória (1, 2, 4, 8, 16 e no máximo 30 segundos). Expõe o estado (`connecting`, `open`, `offline`) e os eventos às telas.
- **Sem conexão (cenários 3.1 e 3.2):** o aviso aparece quando o `expo-network`, já instalado, diz que o aparelho está sem rede, ou quando a conexão em tempo real está fechada há mais de 5 segundos. Some quando a conexão reabre.
- **Mensagem não enviada (cenários 3.2, 3.3 e 3.5):** fica numa lista em memória por conversa, com o `clientMessageId`, só enquanto o aplicativo está aberto (DEC-017 q4). "Tentar de novo" reenvia com o mesmo `clientMessageId`. O aplicativo não reenvia sozinho.
- **Mock de cliente (ADR-021):** o mock do Chat ganha `sendMessage`, `listConversationMessages`, `markConversationRead` e `createRealtimeTicket`, e um mock da conexão em tempo real que emite os eventos no próprio processo, para as telas e os testes funcionarem sem backend.
- **Telas:** pelos frames CHAT 24.01 a 24.11 da tabela de estados da spec, sobre os componentes da SPEC-022 (`Composer`, `MessageArea`, `ConversationRow`). O aplicativo esconde o campo de escrever por `viewer.canPublish` e `readOnly`; a regra vale no servidor (princípio VIII).
