---
tipo: adr
status: aprovado
identificador: ADR-060
decisao: aceito
modulo: chat
area: arquitetura
atualizado_em: 2026-12-10
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/chat
  - area/arquitetura
---

# ADR-060 — Push do aplicativo por FCM e APNs, com o registro do aparelho no Serviço de Chat

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-10 |
| Decisores | Tech Lead (Eduardo Kipper) |
| Decisão no Suricato | `DEC-006` q2 (push com o app fechado, sem o texto, "deve virar ADR"), `DEC-017` q5 e `DEC-060` q2 (um mecanismo de push só no SURA), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes). O fornecedor, o lugar do registro e a rota de envio são resposta do Tech Lead de 2026-12-10 às brechas T10 e T11 do planejamento do Chat e T4 do planejamento de Tarefas |

## Contexto

A `DEC-006` q2 decidiu que o Chat manda push ao celular também com o aplicativo fechado, sem o texto da mensagem, e que o envio por FCM e APNs vira ADR. O [ADR-050 — Presença, notificações e mensagens fixadas no Chat](ADR-050-presenca-notificacoes-e-fixadas-no-chat.md) definiu o conteúdo do push e registrou que este ADR ainda faltava. A SPEC-028 — Notificações e silenciar conversa (PR #165) depende dele antes do código.

A `DEC-060` mandou os avisos que não são do Chat (convite cancelado, arquivo liberado) para a SPEC-040 — Notificações do SURA, depois da SPEC-028, com um mecanismo de push só. A SPEC-037 — Prazos e avisos (PR #179) também manda push de tarefas. O HLD geral não tem serviço de notificações, e a mensageria não faz parte da arquitetura inicial (seção 5.4).

O aplicativo é feito com Expo. O [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) liga o refresh token a usuário, sessão e dispositivo, com um identificador de dispositivo aleatório gerado pelo app. A sessão termina depois de 30 minutos sem uso, e o refresh token vale 7 dias.

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): cria dependência de fornecedor e toca em segurança e em LGPD.

## Decisão

1. **FCM e APNs direto.** O servidor envia o push pelo Firebase Cloud Messaging (API HTTP v1) aos aparelhos Android e pelo Apple Push Notification service (autenticação por chave) aos iPhones. O aplicativo obtém o token nativo de cada plataforma pelo módulo de notificações do Expo. Não há serviço intermediário de push.
2. **Registro e envio no Serviço de Chat.** O registro do aparelho para push e o envio ficam no `chat-api`, no banco dele ([ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md)). Não se cria serviço novo nesta entrega. A SPEC-040 pode mover o registro e o envio para um serviço próprio, com ADR e atualização do HLD.
3. **Um envio para todo o SURA.** Os outros serviços pedem push por uma operação interna do `chat-api`, com o token de serviço do [ADR-031 — Autenticação entre serviços e rotas internas](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md) e a lista de consumidores em `x-sura-consumidor`. Quem chama informa o destinatário, o tipo do aviso, o título, o texto e os identificadores para abrir a tela certa. O nome e o formato da operação ficam no `plan.md` da SPEC-028. A primeira consumidora prevista é a SPEC-037.
4. **O registro segue o aparelho, não a sessão.** O registro liga o token de push ao usuário e ao identificador de dispositivo do ADR-005. O aplicativo registra o aparelho depois do login e renova o registro a cada abertura. O registro vence 7 dias depois da última renovação, o mesmo prazo do refresh token. O fim da sessão por inatividade ou pelo teto de 12 horas não interrompe o push, porque o push existe para o aplicativo fechado (`DEC-006` q2).
5. **Quando o aparelho deixa de receber.** O registro é apagado quando a pessoa sai do aplicativo (logout), quando o FCM ou o APNs informam que o token não vale mais e quando vence (item 4). Outra pessoa que entra no mesmo aparelho substitui o registro anterior. O envio confere a situação do destinatário e não manda push a colaborador inativado.
6. **Conteúdo mínimo.** O push nunca leva o texto da mensagem, o nome de anexo, o título ou a descrição de tarefa, nem dado pessoal além do nome de quem fez a ação e do nome da conversa ([ADR-050](ADR-050-presenca-notificacoes-e-fixadas-no-chat.md), item 3). Os dados do push trazem só identificadores. Ao tocar no push, o aplicativo abre a tela certa, depois do login ou do desbloqueio, se a sessão tiver terminado.
7. **Credenciais e ambientes.** A conta de serviço do FCM e a chave do APNs ficam no gerenciador de segredos de cada ambiente, separadas entre produção e não produção ([ADR-004 — Isolamento dos ambientes na nuvem](ADR-004-isolamento-dos-ambientes-na-nuvem.md)), e nunca no repositório. Nos ambientes `local` e `test`, o envio usa um emissor simulado, sem chamada ao fornecedor.
8. **Falha não bloqueia.** O envio acontece depois de gravada a mensagem ou o aviso e nunca desfaz a operação que o originou. O `chat-api` não repete o push de mensagem que falhou. Quem precisa de nova tentativa, como os avisos da SPEC-037, guarda o próprio aviso e chama a operação de novo. Logs e erros não trazem o token de push completo.

## Consequências

- O SURA passa a depender do Google (FCM) e da Apple (APNs) para o push. Os dois não cobram por mensagem. O APNs exige a conta de desenvolvedor da Apple, que já é necessária para publicar o app na App Store. A criação do projeto no Firebase, das chaves e o aceite dos termos dos dois fornecedores ficam `PENDENTE`, com a conta da empresa. Sem eles, o push não sai fora de `local` e `test`, e o resto do Chat funciona.
- O token de push é dado pessoal, porque identifica o aparelho de uma pessoa. Ele fica só no registro do item 4, sem histórico, e sai com ele.
- **Risco residual.** Na revogação do dispositivo e na troca de senha, previstas no ADR-005, o `chat-api` não é avisado, e o aparelho pode continuar recebendo push por até 7 dias, com o conteúdo mínimo do item 6. Se isso não bastar, a Auth API passa a chamar uma operação interna de remoção do registro, com revisão deste ADR.
- O `chat-api` passa a ser chamado por outros serviços para enviar push. A SPEC-040 decide se isso continua ou se o envio vai para um serviço próprio, com a troca transparente para quem chama, se o contrato da operação for mantido.
- O FR-007 da SPEC-028 ("aparelho cuja sessão terminou") passa a valer como "aparelho cujo registro foi apagado ou venceu", conforme os itens 4 e 5.
- Para desfazer a escolha de fornecedor, trocar o FCM e o APNs por um serviço intermediário muda só o emissor no `chat-api` e o token que o app registra. Os registros antigos são descartados, e o app registra de novo na abertura seguinte.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Serviço de push do Expo, intermediário entre o SURA e o FCM e o APNs | Põe mais um operador entre o SURA e os aparelhos, com o nome de quem enviou e o da conversa passando por ele, e mais um contrato. O FCM e o APNs continuam necessários por baixo dele |
| FCM também para o iPhone, sem chamar o APNs direto | Exige o SDK do Firebase no app iOS e a mesma chave do APNs no Firebase. Chamar o APNs direto dispensa esse SDK |
| Serviço de notificações próprio já nesta entrega | Um serviço novo a mais para operar, sem necessidade descrita na SPEC-028 (constituição, princípios III e IX). A SPEC-040 pode criá-lo |
| Registro ligado à sessão do ADR-005 | A sessão termina depois de 30 minutos sem uso, e o push deixaria de chegar justamente com o app fechado, contrariando a `DEC-006` q2 |
| Cada serviço enviar o próprio push | Espalharia as credenciais do FCM e do APNs por vários serviços e contraria a `DEC-060` q2 |

## Referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-031 — Autenticação entre serviços e rotas internas](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md);
- [ADR-050 — Presença, notificações e mensagens fixadas no Chat](ADR-050-presenca-notificacoes-e-fixadas-no-chat.md);
- [ADR-004 — Isolamento dos ambientes na nuvem](ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-044 — Provedor de nuvem em avaliação](ADR-044-provedor-de-nuvem-em-avaliacao.md);
- [HLD geral do SURA](../hld/hld-geral-sura.md), seção 5.4;
- SPEC-028 — Notificações e silenciar conversa (PR #165) e SPEC-037 — Prazos e avisos (PR #179).
