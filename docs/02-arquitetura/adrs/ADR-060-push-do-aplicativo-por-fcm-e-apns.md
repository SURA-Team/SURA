---
tipo: adr
status: aprovado
identificador: ADR-060
decisao: aceito
area: arquitetura
atualizado_em: 2026-12-14
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - area/arquitetura
---

# ADR-060 — Push do aplicativo por FCM e APNs e central de avisos, no Serviço de Notificações

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-10 |
| Decisores | Tech Lead (Eduardo Kipper) |
| Decisão no Suricato | `DEC-006` q2 (push com o app fechado, sem o texto, "deve virar ADR"), `DEC-017` q5 e `DEC-060` q2 (um mecanismo de push só no SURA), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes). O fornecedor, o lugar do registro e a rota de envio são resposta do Tech Lead de 2026-12-10 às brechas T10 e T11 do planejamento do Chat e T4 do planejamento de Tarefas |
| Revisão | Em 2026-12-14, pela SPEC-040 — Notificações do SURA (PR #212), decisão do Tech Lead: o registro do aparelho, o envio do push e a central de avisos ficam num serviço próprio, o Serviço de Notificações, e não no `chat-api`. Mudam os itens 2, 3, 5 e 8, entram os itens 9 e 10, e as consequências e as alternativas acompanham. A revisão se apoia na `DEC-110` (caminho único de envio, avisos do Chat na central e guarda de 30 dias) e na `DEC-113` q1 a q3, cuja primeira resposta, do mesmo dia, mantinha a operação de envio na SPEC-028. Nada disso tinha código. Os itens 1, 4, 6 e 7 permanecem, só com o nome do serviço trocado onde citavam o `chat-api` |

## Contexto

A `DEC-006` q2 decidiu que o Chat manda push ao celular também com o aplicativo fechado, sem o texto da mensagem, e que o envio por FCM e APNs vira ADR. O [ADR-050 — Presença, notificações e mensagens fixadas no Chat](ADR-050-presenca-notificacoes-e-fixadas-no-chat.md) definiu o conteúdo do push e registrou que este ADR ainda faltava. A SPEC-028 — Notificações e silenciar conversa (PR #165) depende dele antes do código.

A `DEC-060` mandou os avisos que não são do Chat (convite cancelado, arquivo liberado) para a SPEC-040 — Notificações do SURA, com um mecanismo de push só. A SPEC-037 — Prazos e avisos (PR #179) também manda push de tarefas. A mensageria não faz parte da arquitetura inicial (HLD, seção 5.4).

A versão de 2026-12-10 pôs o registro e o envio no `chat-api`, porque a SPEC-028 era a única spec planejada e não pedia um serviço novo. A `DEC-110` mudou isso: a SPEC-040 é o caminho único de todos os avisos, inclusive os do Chat e de Tarefas, e tem uma central que guarda avisos de cinco módulos. Manter a central no `chat-api` faria o Serviço de Chat guardar dados de convite, arquivo, foto e tarefa, que não são dele (constituição, princípio III).

O aplicativo é feito com Expo. O [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) liga o refresh token a usuário, sessão e dispositivo, com um identificador de dispositivo aleatório gerado pelo app. A sessão termina depois de 30 minutos sem uso, e o refresh token vale 7 dias.

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): cria dependência de fornecedor e toca em segurança e em LGPD.

## Decisão

1. **FCM e APNs direto.** O servidor envia o push pelo Firebase Cloud Messaging (API HTTP v1) aos aparelhos Android e pelo Apple Push Notification service (autenticação por chave) aos iPhones. O aplicativo obtém o token nativo de cada plataforma pelo módulo de notificações do Expo. Não há serviço intermediário de push.
2. **Serviço de Notificações.** O registro do aparelho para push, o envio e a central de avisos ficam num serviço próprio, o Serviço de Notificações (`notifications-api`, identificador `notificacoes`), com banco lógico próprio ([ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md)). Nenhum outro serviço fala com o FCM ou o APNs nem guarda token de push.
3. **Um caminho para todos os avisos.** Os outros serviços publicam o aviso por uma operação interna do Serviço de Notificações, com o token de serviço do [ADR-031 — Autenticação entre serviços e rotas internas](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md) e a lista de consumidores em `x-sura-consumidor`. Quem chama decide **quando** avisar e **quem** recebe, e informa o tipo do aviso, o item, quem fez a ação e os dados que o tipo permite. O texto, o destino do toque, o agrupamento e a entrada na central vêm do catálogo de tipos do Serviço de Notificações. O nome e o formato da operação ficam no contrato dele, escrito pela SPEC-040.
4. **O registro segue o aparelho, não a sessão.** O registro liga o token de push ao usuário e ao identificador de dispositivo do ADR-005. O aplicativo registra o aparelho depois do login e renova o registro a cada abertura. O registro vence 7 dias depois da última renovação, o mesmo prazo do refresh token. O fim da sessão por inatividade ou pelo teto de 12 horas não interrompe o push, porque o push existe para o aplicativo fechado (`DEC-006` q2).
5. **Quando o aparelho deixa de receber.** O registro é apagado quando a pessoa sai do aplicativo (logout), quando o FCM ou o APNs informam que o token não vale mais e quando vence (item 4). Outra pessoa que entra no mesmo aparelho substitui o registro anterior. O Serviço de Notificações confere a situação do destinatário no Serviço de Usuários antes de guardar o aviso e de enviar o push: o colaborador inativado não recebe nenhum dos dois, e os registros dos aparelhos dele são apagados.
6. **Conteúdo mínimo.** O push nunca leva o texto da mensagem, o nome de anexo, o título ou a descrição de tarefa, nem dado pessoal além do nome de quem fez a ação e do nome da conversa ([ADR-050](ADR-050-presenca-notificacoes-e-fixadas-no-chat.md), item 3). Os dados do push trazem só identificadores. Ao tocar no push, o aplicativo abre a tela certa, depois do login ou do desbloqueio, se a sessão tiver terminado.
7. **Credenciais e ambientes.** A conta de serviço do FCM e a chave do APNs ficam no gerenciador de segredos de cada ambiente, separadas entre produção e não produção ([ADR-004 — Isolamento dos ambientes na nuvem](ADR-004-isolamento-dos-ambientes-na-nuvem.md)), e nunca no repositório. Nos ambientes `local` e `test`, o envio usa um emissor simulado, sem chamada ao fornecedor.
8. **Falha não bloqueia.** O envio acontece depois de confirmada a operação que originou o aviso e nunca a desfaz. Como não há mensageria, o serviço que não pode perder o aviso grava o pedido de envio no próprio banco, na transação da operação, e o repete até o Serviço de Notificações aceitar; aceito, o pedido é apagado. A publicação é idempotente. O push de mensagem comum do Chat não tem essa garantia: se a publicação falhar, ele se perde, e o contador da lista de conversas continua certo. Um push que o FCM ou o APNs não entregou não é reenviado depois. Logs e erros não trazem o token de push completo.
9. **O que a central guarda.** A central guarda, por destinatário, o tipo, o item, quem fez a ação, a data, se foi lido e o resumo mostrado na lista. O resumo pode ter dado que o push não mostra, como o nome do arquivo ou o e-mail de quem foi convidado, porque só aparece ao próprio destinatário, autenticado, e ele já tinha acesso a esse dado. Nunca entra no resumo o texto de mensagem nem o título ou a descrição de tarefa. O estado de lido mora só na central; nenhum módulo guarda outro.
10. **Guarda.** O aviso é apagado do banco 30 dias depois da data dele, lido ou não (`DEC-110` q3), por uma rotina diária. Os dados que o módulo enviou com o aviso são apagados assim que ele é processado.

## Consequências

- O SURA passa a depender do Google (FCM) e da Apple (APNs) para o push. Os dois não cobram por mensagem. O APNs exige a conta de desenvolvedor da Apple, que já é necessária para publicar o app na App Store. A criação do projeto no Firebase, das chaves e o aceite dos termos dos dois fornecedores ficam `PENDENTE`, com a conta da empresa. Sem eles, o push não sai fora de `local` e `test`, e a central e o resto do SURA funcionam.
- O SURA ganha um sétimo serviço, com banco, credenciais, contêiner e rotinas próprios. É o custo de não pôr dados de cinco módulos num deles.
- O Serviço de Notificações depende do Serviço de Usuários para conferir a situação e o nome das pessoas. Com ele fora, o aviso fica aceito e espera; nada se perde.
- O token de push é dado pessoal, porque identifica o aparelho de uma pessoa. Ele fica só no registro do item 4, sem histórico, e sai com ele.
- **Risco residual.** Na revogação do dispositivo e na troca de senha, previstas no ADR-005, o Serviço de Notificações não é avisado, e o aparelho pode continuar recebendo push por até 7 dias, com o conteúdo mínimo do item 6. Se isso não bastar, a Auth API passa a chamar uma operação interna de remoção do registro, com revisão deste ADR.
- O `chat-api` deixa de ter registro de aparelho, emissores e operação de envio. Continuam nele a decisão de quem recebe o push de mensagem, o silêncio da conversa e os contadores de não lidas. A SPEC-028 e a SPEC-037 são replanejadas para chamar o Serviço de Notificações.
- O [ADR-061 — Avisos de tarefa e painel da equipe](ADR-061-avisos-de-tarefa-e-painel-da-equipe.md) muda nos itens 5 e 6: o aviso de tarefa e a situação de visto passam para a central.
- O FR-007 da SPEC-028 e o FR-005 da SPEC-040 ("aparelho cuja sessão terminou") passam a valer como "aparelho cujo registro foi apagado ou venceu", conforme os itens 4 e 5.
- Para desfazer a escolha de fornecedor, trocar o FCM e o APNs por um serviço intermediário muda só o emissor no Serviço de Notificações e o token que o app registra. Os registros antigos são descartados, e o app registra de novo na abertura seguinte.
- Para desfazer o serviço próprio, as tabelas e as rotas dele passam para outro serviço, e quem publica troca só o endereço e o destino do token, se o contrato da operação for mantido. Os avisos da central são descartáveis depois de 30 dias.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Serviço de push do Expo, intermediário entre o SURA e o FCM e o APNs | Põe mais um operador entre o SURA e os aparelhos, com o nome de quem enviou e o da conversa passando por ele, e mais um contrato. O FCM e o APNs continuam necessários por baixo dele |
| FCM também para o iPhone, sem chamar o APNs direto | Exige o SDK do Firebase no app iOS e a mesma chave do APNs no Firebase. Chamar o APNs direto dispensa esse SDK |
| Registro, envio e central no `chat-api` (a decisão de 2026-12-10, mantida pela primeira resposta da `DEC-113`) | O Chat guardaria avisos de convite, arquivo, foto e tarefa, que são de outros domínios, e uma parada dele tiraria todos os avisos do SURA. A SPEC-040 ainda dependeria da SPEC-028. Como a SPEC-028 não tem código, mudar agora custa só replanejar |
| Só o envio no `chat-api`, com a central em outro serviço | Dois serviços para um aviso, com a situação do destinatário, o agrupamento e a nova tentativa repartidos entre eles |
| Mensageria para publicar os avisos | Infraestrutura nova para operar (HLD, seção 5.4, e constituição, princípio IX). O pedido gravado na transação e repetido dá a mesma garantia no volume do SURA |
| O módulo guardar o aviso e a situação de visto | Dois lugares para a mesma resposta, que divergem quando a pessoa lê o aviso por um lado só. Contraria o FR-001 da SPEC-040 |
| Registro ligado à sessão do ADR-005 | A sessão termina depois de 30 minutos sem uso, e o push deixaria de chegar justamente com o app fechado, contrariando a `DEC-006` q2 |
| Cada serviço enviar o próprio push | Espalharia as credenciais do FCM e do APNs por vários serviços e contraria a `DEC-060` q2 |

## Referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-031 — Autenticação entre serviços e rotas internas](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md);
- [ADR-050 — Presença, notificações e mensagens fixadas no Chat](ADR-050-presenca-notificacoes-e-fixadas-no-chat.md);
- [ADR-004 — Isolamento dos ambientes na nuvem](ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-044 — Provedor de nuvem em avaliação](ADR-044-provedor-de-nuvem-em-avaliacao.md);
- [ADR-061 — Avisos de tarefa e painel da equipe](ADR-061-avisos-de-tarefa-e-painel-da-equipe.md);
- [HLD geral do SURA](../hld/hld-geral-sura.md), seções 5.3 e 5.4;
- `DEC-110` e `DEC-113`, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes);
- SPEC-040 — Notificações do SURA (PR #212), SPEC-028 — Notificações e silenciar conversa (PR #165) e SPEC-037 — Prazos e avisos (PR #179).
