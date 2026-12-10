---
tipo: adr
status: aprovado
identificador: ADR-062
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

# ADR-062 — Mensagens do aparelho na conexão em tempo real e permissão de quem vê a presença

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-10 |
| Decisores | Tech Lead |
| Decisão no Suricato | Sem decisão de produto própria; aplica a `DEC-018` (q2) e a `DEC-006` (q1) da aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |

## Contexto

O ADR-043 (Conexão em tempo real do Chat, da SPEC-024, PR #161) diz, no item 1, que a conexão WebSocket leva só eventos do servidor ao aparelho, além do `ping`. Duas specs do Chat precisam que o aparelho mande mais pela conexão:

- a SPEC-025 (status de entrega e leitura, PR #162) confirma a entrega pela conexão, e não por uma chamada REST, porque uma chamada disparada por mensagem que chega renovaria a janela de inatividade da sessão do [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (T4 do mapa do Chat);
- a SPEC-027 (indicadores de presença, PR #164) assina, pela conexão, a presença dos colegas que a tela em foco mostra.

O item 2 do [ADR-050 — Presença, notificações e mensagens fixadas no Chat](ADR-050-presenca-notificacoes-e-fixadas-no-chat.md) manda a presença de quem tem perfil restrito só a quem tem `chat.restrictedProfiles.contact`, aplicada no servidor. A permissão de quem recebe vem da Auth API ([ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md)), mas a conexão não carrega o access token (ADR-043, item 2). Falta dizer quando essa permissão é conferida e por quanto tempo uma permissão retirada continua valendo.

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md), porque toca em permissões e em LGPD.

## Decisão

1. **O aparelho manda pela conexão só o que não cria conteúdo.** Além do `ping`, a conexão aceita a confirmação de entrega (`confirmDelivery`, SPEC-025) e a assinatura de presença (`presence.subscribe`, SPEC-027), descritas no Contrato WebSocket do Chat (`docs/04-contratos/websocket/chat.asyncapi.yaml`, criado pela SPEC-024 no PR #161). Toda mensagem nova do aparelho segue as mesmas regras: vale só para o colaborador dono da conexão, é conferida pelo servidor (participação, período e permissão), não consulta a Auth API e não renova a sessão. Enviar, editar ou apagar mensagem continua pelo REST, como diz o item 1 do ADR-043. Uma mensagem do aparelho que crie ou altere conteúdo visível a outros exige revisão deste ADR.
2. **A permissão de quem vê a presença é resolvida no ticket.** Em `createRealtimeTicket`, chamada com o access token, o Serviço de Chat resolve pela Auth API se quem pede tem `chat.restrictedProfiles.contact` e guarda o resultado com o ticket. A conexão aberta com ele usa esse valor até o prazo dela, no máximo 15 minutos (ADR-043, item 3). A permissão retirada vale a partir da conexão seguinte, em até 15 minutos, o mesmo atraso que a sessão revogada já tem na conexão aberta.
3. **Falha fecha.** Se a Auth API não responder ao pedido do ticket, o ticket nasce sem a permissão, e a presença de quem tem perfil restrito não é enviada pela conexão (*fail closed*, princípio IV da constituição).
4. **A marcação de quem é observado vem do diretório.** Se o colega tem perfil restrito é lido do diretório do Chat, com o cache de perfis que o ADR-045 (perfil restrito e Solicitações no Chat, da SPEC-023) já admite, de até 1 minuto.

## Consequências

- O item 1 do ADR-043 e o item 2 do ADR-050 passam a ser lidos com este ADR. O ADR-050 recebe a nota no item 2. O ADR-043 recebe a linha de revisão depois do merge do #161, que é onde ele existe hoje.
- O ticket do `chat-api` ganha um campo: se quem pediu pode ver perfis restritos. Nenhum outro dado de permissão vai para o ticket.
- Quem perde `chat.restrictedProfiles.contact` ainda vê a presença de quem tem perfil restrito por até 15 minutos. Quem ganha a permissão passa a ver na conexão seguinte.
- Cada pedido de ticket passa a consultar a Auth API, que já resolve as permissões com cache ([ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md)).

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Confirmar a entrega e assinar a presença pelo REST | Cada chamada renovaria a sessão de 30 minutos do ADR-005, e o aparelho aberto sem interação nunca sairia |
| Ler a permissão de quem recebe no diretório do Chat | O diretório guarda a marcação de quem é observado; a permissão de quem vê é da Auth API (ADR-007) |
| Guardar o access token com a conexão e consultar a Auth API a cada evento | Contraria o item 2 do ADR-043, e uma consulta por evento de presença seria cara |
| Não mandar a presença de quem tem perfil restrito a ninguém | Contraria a DEC-018 q2 para quem tem a permissão |

## Referências

- [ADR-050 — Presença, notificações e mensagens fixadas no Chat](ADR-050-presenca-notificacoes-e-fixadas-no-chat.md);
- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) e [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- ADR-043 (Conexão em tempo real do Chat) no PR #161 e ADR-045 (Perfil restrito e Solicitações no Chat) no PR #160;
- Contrato WebSocket do Chat (`docs/04-contratos/websocket/chat.asyncapi.yaml`), no PR #161;
- SPEC-025 (PR #162) e SPEC-027 (PR #164).
