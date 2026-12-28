# Pesquisa: Indicadores de presença

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

As decisões de produto estão na spec e na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): DEC-017 q1 e DEC-018 q2, que o [ADR-050 — Presença, notificações e mensagens fixadas no Chat](../../docs/02-arquitetura/adrs/ADR-050-presenca-notificacoes-e-fixadas-no-chat.md), itens 1 e 2, registra. A conexão em tempo real é a da [SPEC-024](../024-mensagens-em-tempo-real/plan.md) e do [ADR-043 — Conexão em tempo real do Chat](../../docs/02-arquitetura/adrs/ADR-043-conexao-em-tempo-real-do-chat.md), empilhada nesta branch. O perfil restrito é o do [ADR-045 — Perfil restrito e Solicitações no Chat](../../docs/02-arquitetura/adrs/ADR-045-perfil-restrito-e-solicitacoes-no-chat.md), implementado pela [SPEC-023](../023-solicitacoes-e-perfil-restrito/plan.md).

Aqui ficam as decisões técnicas, com as alternativas. O ponto de mão única do [R6](#r6-quando-a-permissão-de-quem-recebe-é-conferida) foi decidido no [ADR-062](../../docs/02-arquitetura/adrs/ADR-062-mensagens-do-aparelho-na-conexao-e-permissao-da-presenca.md) (PR #209).

## R1. Presença numa tabela `UNLOGGED` do `sura_chat`, uma linha por conexão

- **Decisão (T9 do mapa do G4, aceita pelo Tech Lead):** a presença é derivada das conexões abertas, gravadas numa tabela `UNLOGGED` do banco `sura_chat`, `chat_presence_connections`, com uma linha por conexão WebSocket: o identificador da conexão, o colaborador, a instância do `chat-api` que a mantém, se ela está aberta e até quando a linha vale ([modelo de dados](data-model.md)). O colaborador está **online** quando tem ao menos uma linha não vencida, e **ausente** nos demais casos (FR-001, ADR-050 item 1). Não há coluna de data de conexão nem de saída: a única data é a validade da linha, que é sempre futura enquanto a linha existe, e a linha vencida é apagada ([R4](#r4-varredura-e-aviso-da-mudança)). Assim nada guarda o "visto por último" (FR-002, SC-002).
- **Motivo:**
  - o registro de conexões da SPEC-024 é em memória, por instância ([pesquisa da SPEC-024, R12](../024-mensagens-em-tempo-real/research.md#r12-registro-das-conexões-na-memória-da-instância)), e o colega pode estar conectado a outra instância. A presença precisa de um lugar comum;
  - o banco do Chat já existe (ADR-001) e já leva o aviso entre instâncias ([pesquisa da SPEC-024, R2](../024-mensagens-em-tempo-real/research.md#r2-websocket-no-chat-api-com-aviso-entre-instâncias-pelo-postgresql)). Sem Redis no Chat: o Redis do ADR-009 é da Auth API, e um Redis novo seria infraestrutura nova (princípio IX);
  - `UNLOGGED` não grava o log de transações: as escritas frequentes do batimento ficam baratas, e o dado é descartável. Se o PostgreSQL cair, a tabela volta vazia, e o batimento a refaz ([R2](#r2-batimento-por-instância-e-autocorreção)). Tabelas `UNLOGGED` existem no PostgreSQL gerenciado dos provedores em avaliação (ADR-044); elas não vão para réplicas de leitura, que a presença não usa.
- **Por conexão, e não por colaborador:** com dois aparelhos, cada conexão tem a sua linha, e a pessoa continua online enquanto qualquer uma valer (caso de borda). A queda de uma instância só afeta as linhas dela.
- **Alternativas:**
  - **Redis com expiração por chave:** recusado pelo princípio IX e porque exigiria ADR de infraestrutura;
  - **tabela comum (com log):** funciona, mas grava no log de transações a cada batimento sem ganho, já que o dado não precisa sobreviver a uma queda do banco;
  - **contar as conexões perguntando a cada instância:** não há canal de pergunta e resposta entre instâncias; o `NOTIFY` é só de ida.

## R2. Batimento por instância e autocorreção

- **Decisão:** cada instância do `chat-api` tem um identificador gerado na partida e, a cada `CHAT_PRESENCE_HEARTBEAT_SECONDS` (padrão 10 s), grava de uma vez as linhas de todas as conexões abertas que mantém, com `INSERT ... ON CONFLICT (connection_id) DO UPDATE` e validade de agora mais `CHAT_PRESENCE_TTL_SECONDS` (padrão 30 s). A abertura da conexão grava a linha na hora ([R3](#r3-abertura-fechamento-e-carência)).
- **Motivo:**
  - se a instância cair sem fechar nada, as linhas dela vencem sozinhas em até 30 s e são apagadas pela varredura das outras instâncias ([R4](#r4-varredura-e-aviso-da-mudança));
  - como o batimento regrava as linhas (e não só atualiza a validade), a tabela se refaz sozinha depois de uma queda do PostgreSQL, que esvazia as tabelas `UNLOGGED`. No intervalo, até um batimento, as pessoas conectadas aparecem como ausentes só para quem assinar nesse intervalo;
  - uma gravação por instância a cada 10 s, e não uma por conexão.
- **Falha do banco no batimento:** a instância registra a falha no log e tenta no batimento seguinte. As linhas podem vencer e as pessoas aparecer como ausentes até o banco voltar; a conexão e as mensagens não são afetadas.
- **Alternativas:** batimento por conexão, pelo `ping` do aparelho, recusado porque o `ping` é a cada 5 minutos e não pode ficar mais frequente sem gastar bateria; atualizar só a validade (`UPDATE ... WHERE instance_id`), recusado porque não se refaz depois da queda do banco.

## R3. Abertura, fechamento e carência

- **Abertura:** depois de aceitar a conexão (SPEC-024), a instância grava a linha, aberta, na mesma transação em que confere se o colaborador já tinha outra linha válida. Se não tinha, ele passou a online, e a transação envia o aviso de presença ([R4](#r4-varredura-e-aviso-da-mudança)).
- **Fechamento comum** (aparelho fechou, rede caiu, prazo da conexão venceu, falha no envio, segundo plano): a linha passa a fechada, com validade de agora mais `CHAT_PRESENCE_GRACE_SECONDS` (padrão 15 s), a **carência**. Ela não é renovada pelo batimento. Se o colaborador reconectar dentro da carência, por qualquer instância, a linha nova o mantém online, e ninguém vê a troca (FR-006). Isso cobre a troca de conexão a cada 15 minutos do ADR-043, item 3 (três chamadas REST), a reconexão depois de uma queda curta (espera de 1 a 2 s da SPEC-024) e a reimplantação de uma instância.
- **Desligamento ordenado da instância** (reimplantação): antes de fechar as conexões, a instância passa todas as suas linhas para a carência, numa gravação só. Os aparelhos reconectam em outra instância sem piscar.
- **Inativação:** o `syncChatMember` com `status: inactive`, que já fecha as conexões (SPEC-024, FR-008), apaga na mesma transação todas as linhas do colaborador, sem carência, e envia o aviso de presença. A reativação (`status: active`) também envia o aviso, para que quem assina passe de "sem indicador" a "ausente".
- **Tempo até ausente (cenário 1.3 e SC-001, até 1 minuto):**

  | Situação | Como o servidor percebe | Pior caso até "ausente" |
  | --- | --- | --- |
  | Aplicativo fechado ou no segundo plano | O aparelho fecha a conexão ([R7](#r7-segundo-plano-o-aparelho-fecha-a-conexão)) | 15 s de carência + 5 s de varredura = 20 s |
  | Aparelho sem rede, sem fechar a conexão | *Ping* do protocolo WebSocket do `uvicorn` sem resposta (20 s de intervalo + 20 s de espera, o padrão que a SPEC-024 usa) | 40 + 15 + 5 = 60 s |
  | Instância caiu | Linhas vencem sem batimento | 30 + 5 = 35 s |

  Os tempos são configuráveis. A medição vai no PR ([quickstart](quickstart.md)).
- **Alternativas:**
  - **sem carência, apagando a linha no fechamento:** a troca de conexão a cada 15 minutos faria todo mundo piscar para ausente (contra o FR-006);
  - **carência no aparelho que mostra a presença:** cada tela teria de adivinhar; e o aparelho que assina não sabe por que o colega caiu.

## R4. Varredura e aviso da mudança

- **Varredura:** cada instância, a cada `CHAT_PRESENCE_SWEEP_SECONDS` (padrão 5 s), apaga as linhas vencidas com `DELETE ... WHERE connection_id IN (SELECT ... WHERE expires_at < now() FOR UPDATE SKIP LOCKED LIMIT 1000) RETURNING user_id`. Para cada colaborador que perdeu uma linha e ficou sem nenhuma válida, envia o aviso de presença na mesma transação. `SKIP LOCKED` evita que duas instâncias disputem as mesmas linhas.
- **Aviso:** `pg_notify('chat_realtime', ...)` com `{"type": "presence", "userId": ..., "correlationId": ...}`, no mesmo canal das mensagens da SPEC-024, que a escuta de cada instância já ouve. O PostgreSQL só entrega depois do commit. O aviso leva só o identificador, e não o estado: cada instância que recebe relê o estado atual na hora de entregar ([R5](#r5-assinatura-e-entrega-pelo-websocket)). Avisos repetidos ou fora de ordem (duas instâncias concluindo a mesma mudança, abertura e varredura quase juntas) não deixam estado errado, porque o que vale é a releitura.
- **Motivo:** o desenho é o da SPEC-024 para as mensagens: uma conexão de escuta por instância, sem mensageria (HLD, seção 5.4).
- **Alternativa:** varredura por uma rotina agendada à parte, recusada porque acrescentaria um processo; cada instância já tem as tarefas em segundo plano da SPEC-024.

## R5. Assinatura e entrega pelo WebSocket

- **Decisão:**
  - o aparelho envia pela conexão `{"action": "presence.subscribe", "userIds": [...]}`, com até 100 identificadores, os colegas que a tela em foco mostra: o colega da conversa 1 pra 1, a página da busca de colegas ou a página de participantes do grupo. Cada assinatura substitui a anterior; a lista vazia cancela. O aparelho assina de novo a cada conexão nova;
  - o servidor responde com `presence.updated` com o estado de todos os assinados e, depois, envia `presence.updated` a cada mudança, só com os que mudaram para aquela conexão. Cada conexão guarda, em memória, o último estado enviado de cada assinado, e o servidor só envia quando ele muda;
  - três estados: `online`, `away` e `hidden`. `hidden` é "sem indicador": colaborador inativado ou que o Chat não conhece (FR-005), perfil restrito para quem não tem `chat.restrictedProfiles.contact` (FR-005a, [R6](#r6-quando-a-permissão-de-quem-recebe-é-conferida)), ou presença que o servidor não conseguiu conferir (falha do Serviço de Usuários: *fail closed*, princípio IV);
  - a instância que recebe o aviso `presence` de um colaborador que nenhuma conexão dela assina não lê nada no banco.
- **Formato:** no [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml), operações `receberAssinaturaDePresenca` e `enviarPresenca`. `occurredAt` é a hora do envio, nunca a da conexão ou da saída do colega.
- **Sem campo de presença nas respostas REST nem consulta pontual** (decisão nova, para veto): a busca (`searchChatDirectory`), o detalhe e os participantes continuam como estão, e a presença chega só pela conexão.
  - **Motivo:** sem a conexão, a presença não é mostrada (CHAT 27.07), então uma presença vinda do REST não teria uso; o filtro do ADR-050 fica num caminho só; e `ChatProfile` e `Participant`, disputados por outras specs no mesmo arquivo, não mudam.
  - **Como desfazer:** acrescentar um campo opcional de presença em `ChatProfile` ou `Participant`, aditivo.
- **Motivo da assinatura explícita:** a busca mostra colegas com quem a pessoa não tem conversa, e o detalhe de um grupo mostra pessoas fora das conversas 1 pra 1. Enviar a presença de todos os colegas a todos seria caro e exporia mais do que a tela mostra.
- **Limite de 100:** é o `pageSize` máximo do contrato REST, e só a tela em foco assina. Canais não assinam (FR-005b, CHAT 27.05).
- **Alternativas:** presença das pessoas das conversas da lista, empurrada pelo servidor, recusada porque não cobre a busca; operação REST de assinatura, recusada porque precisaria identificar a conexão e renovaria a sessão a cada mudança de tela.
- **ADR-043, item 1:** o item diz que a conexão leva do aparelho ao servidor "só o `ping`". A assinatura é uma segunda mensagem do aparelho, como a confirmação de entrega da SPEC-025 (T4 do mapa do G4). Não muda autenticação, prazo nem sessão. O ADR-062 (PR #209), item 1, revisa o item: a conexão aceita o `ping`, o `confirmDelivery` da SPEC-025 e o `presence.subscribe`, que valem só para o dono da conexão, são conferidos pelo servidor, não consultam a Auth API e não renovam a sessão. A assinatura cumpre as quatro condições: só muda o que a própria conexão recebe, o servidor valida o formato e aplica o filtro, e nada é pedido à Auth API.

## R6. Quando a permissão de quem recebe é conferida

**Decidido pelo Tech Lead no ADR-062 (PR #209, sem merge), como recomendado abaixo. O código dependente espera o merge.**

- **O que já está decidido:** a presença de quem tem `chat.restrictedProfile.apply` só chega a quem tem `chat.restrictedProfiles.contact`, aplicada no servidor (ADR-050, item 2; DEC-018 q2). A marcação de restrito **do colega observado** vem do diretório do Chat, `chatPermissions` em `lookupUserDirectory`, com o cache de perfis de 60 s (ADR-045, item 6: "as telas podem mostrar a regra com até 1 minuto de atraso").
- **O que falta:** a permissão **de quem recebe** tem de vir da Auth API (ADR-045, item 6; ADR-007). A conexão WebSocket não carrega o access token (ADR-043, item 2), e a assinatura chega pela conexão, sem token.
- **Recomendação (para o ADR):** a Auth API resolve as permissões em `createRealtimeTicket`, chamada com o access token. O ticket guarda se quem pediu tem `chat.restrictedProfiles.contact`, e a conexão aberta com ele usa esse valor até o prazo dela, no máximo 15 minutos, como o próprio vínculo com a sessão (ADR-043, item 3, e a consequência sobre a sessão revogada). Perder a permissão vale na conexão seguinte, em até 15 minutos.
- **Por que é mão única:** fixa por quanto tempo uma permissão retirada continua valendo para uma informação pessoal, o que o ADR-007 e o ADR-009 tratam como invalidação imediata no cache de autorização.
- **Alternativas para o ADR:** consultar as permissões de quem recebe no diretório (`chatPermissions` de si mesmo), recusada porque contraria o ADR-045, item 6; guardar o access token com a conexão, recusada pelo ADR-043, item 2; mandar `hidden` a todos para quem tem perfil restrito, recusada porque contraria a DEC-018 q2 para quem tem a permissão.
- **O que depende:** só a parte de quem recebe do filtro (coluna no ticket e uso na entrega, marcadas no `tasks.md`). O resto da spec segue.

## R7. Segundo plano: o aparelho fecha a conexão

- **Decisão (nova, para veto):** quando o aplicativo vai para o segundo plano (`AppState` `background`), o cliente em tempo real da SPEC-024 fecha a conexão por conta própria, sem agendar reconexão e sem armar o aviso de sem conexão. Ao voltar ao primeiro plano, que a SPEC-024 já trata como interação, reconecta com ticket novo, recupera as mensagens e assina a presença de novo. O estado `inactive` do iOS (central de notificações, troca rápida) não fecha.
- **Motivo:** a PO decidiu que o aplicativo em segundo plano conta como ausente (cenário 1.3, decisão de 2026-11-26). No Android, a conexão pode continuar viva no segundo plano por minutos; no iOS, o sistema suspende o aplicativo e o servidor só percebe pelo *ping* do protocolo, em até 40 s. Fechar a conexão é o caminho mais simples e não acrescenta mensagem ao contrato. Com o aplicativo no segundo plano, o aviso de mensagem nova já é o push da SPEC-028 (ADR-043, consequências).
- **Como desfazer:** manter a conexão no segundo plano e acrescentar uma mensagem do aparelho que marca a conexão como ausente.
- **Impacto em outras specs:** com a conexão fechada no segundo plano, a confirmação de entrega pela conexão da SPEC-025 (T4) só acontece ao voltar, ou pela entrega implícita ao buscar as mensagens. A supressão do push da conversa aberta na SPEC-028 (T12) é no aplicativo em primeiro plano e não muda.

## R8. Aplicativo

- **Estado da presença:** um armazenamento em memória no aplicativo (`presence-store`), alimentado pelos eventos `presence.updated` do cliente em tempo real, e um gancho `usePresence(userIds)` que as telas usam. Só a tela em foco assina (`useFocusEffect` do Expo Router); ao perder o foco, a assinatura passa à tela que ganhou o foco. A assinatura é refeita a cada abertura da conexão.
- **Sem conexão (CHAT 27.07):** com o cliente fora do estado `open`, o gancho devolve "sem indicador" para todos, e o armazenamento é limpo. A presença volta com o estado inicial da assinatura seguinte.
- **Telas:**
  - cabeçalho da conversa 1 pra 1: "Online" ou "Ausente" (CHAT 27.01 e 27.02); colega inativado, só "(inativo)" e "Colaborador inativado" (CHAT 27.06, DEC-007 q2); sem conexão, "Sem internet" e o aviso (CHAT 27.07);
  - busca de colegas: presença em cada resultado e o aviso para quem não pode conversar com pessoas de perfil restrito, quando a página tem alguma com `contactRestricted` (CHAT 27.03);
  - detalhe do grupo: presença por participante, inclusive "Você" (CHAT 27.04). A contagem "· N online" do resumo espera a decisão de tela e escopo ([plano, decisões pendentes](plan.md#decisões-pendentes-de-tela-e-escopo));
  - detalhe do canal: sem indicador e com o texto do frame (CHAT 27.05).
- **Mock (ADR-021):** o mock da conexão em tempo real responde a `presence.subscribe` com estados fixos dos usuários do mock e permite trocar o estado nos testes.
- Nada é guardado no aparelho (DEC-017 q4).

## R9. Logs e o "visto por último"

- **Decisão:** os logs de presença levam só quantidades (assinantes, entregas, linhas varridas) e a correlação, nunca o identificador do colaborador nem a hora de entrada ou saída dele. Os logs da SPEC-024 já não levam o usuário na abertura e no fechamento.
- **Motivo:** um log com o colaborador e a hora em que caiu seria um "visto por último" guardado (FR-002, SC-002).
