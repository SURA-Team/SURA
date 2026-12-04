---
tipo: adr
status: aprovado
identificador: ADR-043
decisao: aceito
modulo: chat
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/chat
  - area/arquitetura
---

# ADR-043 — Conexão em tempo real do Chat

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-02 |
| Decisores | Tech Lead |
| Decisão no Suricato | Sem decisão de produto própria; aplica a `DEC-007` (q2) e a `DEC-017` (q4) da aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |

## Contexto

A [SPEC-024 — Envio e recebimento de mensagens em tempo real](../../../specs/024-mensagens-em-tempo-real/spec.md) faz a mensagem chegar aos participantes sem atualizar a tela. O [HLD geral do SURA, seção 5.5](../hld/hld-geral-sura.md#55-comunicação-em-tempo-real), diz que o Chat usa WebSocket por meio do gateway de API e que o Serviço de Chat autoriza a conexão, mantém o vínculo entre usuário e sessão e distribui as mensagens novas. Ele deixa ao contrato a autenticação da conexão, a confirmação de entrega, a reconexão e as mensagens não entregues. O [ADR-012](ADR-012-versionamento-publico-api-v1.md) põe a conexão sob `/api/v1`.

Dois pontos tocam em autenticação e sessão e passam no teste de mão única do [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md), além do formato que o aplicativo publicado nas lojas passa a usar:

- o aplicativo web não manda o cabeçalho `Authorization` na abertura de um WebSocket, e o access token na URL ficaria em logs de acesso;
- o [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) encerra a sessão depois de 30 minutos sem requisição e diz que não existe operação de ping. Uma conexão que se renovasse sozinha manteria a sessão viva;

As alternativas técnicas estão na [pesquisa da SPEC-024](../../../specs/024-mensagens-em-tempo-real/research.md).

## Decisão

1. **Envio pelo REST, recebimento pelo WebSocket.** O aplicativo envia a mensagem pela operação REST `sendMessage`, autenticada e autorizada como as demais (ADR-005 e [ADR-007](ADR-007-modelo-de-autorizacao.md)), com um identificador gerado pelo aparelho que o servidor grava uma vez só. A conexão WebSocket leva só eventos do servidor ao aparelho, além do `ping`. O `ping` só mantém tráfego na conexão, para o gateway de API e os balanceadores não a fecharem por ociosidade: o Serviço de Chat responde com `pong` sem consultar a Auth API, e a resposta não renova a sessão, por isso não é a operação de ping que o ADR-005 exclui. A resposta do envio é a confirmação do servidor.
2. **Ticket de uso único.** Para abrir a conexão, o aparelho pede um ticket pela operação REST `createRealtimeTicket`. O ticket é aleatório, vale 60 segundos e um uso, e o servidor guarda só o hash. A conexão é aberta com o ticket na URL; o access token nunca vai na conexão.
3. **Conexão com prazo do access token.** A conexão vale até o `exp` do access token usado para pedir o ticket, no máximo 15 minutos, e pode durar menos quando o token já está perto de vencer. Vencida, o servidor deixa de entregar a ela e a fecha. O aparelho não renova o access token antes do `exp`, que o ADR-005 só permite depois da expiração ou de um HTTP 401: com a conexão vencida, ele pede o ticket novo, recebe o 401, renova o token pelo fluxo do ADR-005, pede o ticket de novo e reconecta. As mensagens desse intervalo curto são recuperadas pelo item 7.
4. **Renovação só com interação.** O aparelho só reconecta depois do prazo, e só faz chamadas REST disparadas por mensagens que chegam (marca de leitura e recuperação do item 7), se houve interação do colaborador dentro da janela de inatividade da sessão (ADR-005). Sem interação, a conexão vence e essas chamadas ficam para a próxima interação, que segue o fluxo de sessão do ADR-005 antes de reconectar. Assim, a conexão em tempo real não estende a sessão.
5. **Inativação fecha na hora.** A inativação do colaborador, recebida pelo Chat em `syncChatMember` ([ADR-042](ADR-042-canais-automaticos-e-participacao-no-chat.md)), fecha todas as conexões dele (DEC-007 q2).
6. **Conexão terminada no Serviço de Chat.** O `chat-api` aceita a conexão WebSocket e confere o ticket ele mesmo, antes de aceitá-la. O gateway de API e o balanceador só repassam a conexão. Não há rota de integração nem segredo de gateway, e o [ADR-031 — Autenticação entre serviços e rotas internas](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md) vale sem exceção.
7. **Entrega de no máximo uma vez, com recuperação.** O servidor não guarda fila por conexão nem reenvia eventos. Cada mensagem tem uma posição por conversa, crescente e sem lacunas, e o aparelho recupera pelo REST o que não recebeu: ao notar a lacuna, ao reconectar e ao voltar ao primeiro plano. Nada fica guardado no aparelho (DEC-017 q4).

Revisto em 2026-12-04, por decisão de Eduardo Kipper: a conexão passa a terminar no Serviço de Chat (item 6), e não numa API WebSocket gerenciada do provedor de nuvem, para não depender do provedor, que ainda está em avaliação ([ADR-044 — Provedor de nuvem em avaliação](ADR-044-provedor-de-nuvem-em-avaliacao.md)). As rotas de integração e o segredo próprio deixam de existir.

## Consequências

- O `chat-api` guarda os tickets no próprio banco ([ADR-001](ADR-001-persistencia-por-microsservico.md)), e cada instância mantém na memória as conexões que aceitou. A mensagem gravada é avisada a todas as instâncias pelo `NOTIFY` do PostgreSQL do Chat, e cada uma entrega às conexões que mantém, sem mensageria nem infraestrutura nova.
- O desenho não depende de um provedor de nuvem: basta que o gateway de API ou o balanceador repasse o WebSocket, o que os provedores em avaliação fazem ([ADR-044 — Provedor de nuvem em avaliação](ADR-044-provedor-de-nuvem-em-avaliacao.md)).
- O aparelho reconecta a cada 15 minutos enquanto o colaborador interage, com um intervalo curto sem conexão a cada troca (o tempo da renovação do token e do ticket), coberto pela recuperação do item 7.
- Com o aplicativo aberto e sem interação por mais de 15 a 30 minutos, as mensagens deixam de chegar em tempo real até a próxima interação, quando são recuperadas. O aviso nesse intervalo é o push da SPEC-028.
- Uma sessão revogada (logout em outro aparelho, troca de senha, aparelho revogado) continua recebendo eventos na conexão já aberta por até 15 minutos, o mesmo prazo em que o access token dela ainda é aceito por assinatura. A inativação não tem esse atraso (item 5). Fechar na hora também na revogação exigiria um aviso da Auth API ao Chat, fora desta decisão.
- A infraestrutura na nuvem precisa que o gateway de API ou o balanceador repasse o WebSocket até o `chat-api`, com conexão de pelo menos 15 minutos, e que cada instância tenha uma conexão direta ao PostgreSQL para o `LISTEN`, sem *pooler* em modo de transação. O ambiente local usa o mesmo caminho, pelo gateway local, sem emulador ([ADR-022](ADR-022-ambiente-de-desenvolvimento-local.md)).
- A reimplantação ou a queda de uma instância fecha as conexões dela. O aparelho reconecta e recupera as mensagens pelo item 7.
- Para desfazer depois da publicação do aplicativo, seria preciso manter o formato atual enquanto houver versões antigas nas lojas, e mudar a autenticação da conexão exigiria outro ADR.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Enviar as mensagens pelo próprio WebSocket | A mensagem chegaria ao `chat-api` sem o access token do usuário, e o servidor teria de autorizar cada envio pela conexão, fora do modelo do ADR-007 |
| Access token na URL ou no subprotocolo da conexão | Token válido por 15 minutos em logs de acesso e de proxies (constituição, princípio IV) |
| Conexão sem prazo, até o limite do gateway ou do balanceador | A sessão revogada ou encerrada por inatividade continuaria recebendo mensagens |
| Renovar a conexão por temporizador | Mantém a sessão viva sem o colaborador, contra o ADR-005 |
| Fila por conexão com reenvio até a confirmação do aparelho | Exige mensageria (HLD, seção 5.4) e estado por conexão; a recuperação pela posição da mensagem dá a mesma garantia com uma consulta |
| API WebSocket gerenciada do provedor, com rotas de integração na abertura e no fechamento e API de gerenciamento de conexões | Era a decisão de 2026-12-02. Só existe em parte dos provedores em avaliação (ADR-044), exigia um emulador local, um adaptador por provedor e duas rotas de integração com um segredo próprio, que abria exceção ao ADR-031 |
