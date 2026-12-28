---
tipo: adr
status: aprovado
identificador: ADR-050
decisao: aceito
modulo: chat
area: arquitetura
atualizado_em: 2026-12-14
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/chat
  - area/arquitetura
---

# ADR-050 — Presença, notificações e mensagens fixadas no Chat

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-04 |
| Decisores | Tech Lead |
| Decisão no Suricato | `DEC-017` (q1 e q5, confirmada em reunião em 2026-11-27) e `DEC-018` (q1 a q3, confirmada em reunião em 2026-11-27), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |

## Contexto

As specs do Chat deixaram pontos que tocam em LGPD e em permissões: o que a presença revela da rotina de cada pessoa, o que o push mostra na tela bloqueada e quem vê a presença de quem tem perfil restrito. A DEC-017 e a DEC-018 trazem as decisões de produto da PO de 2026-11-24 e de 2026-11-26, confirmadas pelo Tech Lead. As demais perguntas da DEC-017 estão no ADR-042 (q2 e q3), no ADR-043 (q4) e no [ADR-051 — Prévia de links no Chat](ADR-051-previa-de-links-no-chat.md) (q6).

As specs afetadas são a SPEC-027 (indicadores de presença, PR #164), a SPEC-028 (notificações, PR #165) e a SPEC-034 (mensagens fixadas, PR #171). O perfil restrito e a permissão `chat.restrictedProfiles.contact` vêm do [ADR-045 — Perfil restrito e Solicitações no Chat](ADR-045-perfil-restrito-e-solicitacoes-no-chat.md).

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md), porque toca em LGPD e em permissões.

## Decisão

1. **Presença só online e ausente (DEC-017 q1).** Online quer dizer ao menos um aparelho conectado ao Chat; fora disso, ausente. O Chat não guarda nem mostra a última vez em que a pessoa esteve online. O colaborador inativado não tem presença.
2. **Presença de quem tem perfil restrito (DEC-018 q2).** Ela só chega a quem tem `chat.restrictedProfiles.contact`; para os demais, não há indicador. O servidor aplica a regra e não envia a presença a quem não tem a permissão. Quando e por quanto tempo a permissão de quem recebe é conferida estão no [ADR-062 — Mensagens do aparelho na conexão em tempo real e permissão de quem vê a presença](ADR-062-mensagens-do-aparelho-na-conexao-e-permissao-da-presenca.md) (2026-12-10).
3. **Push de grupo e de canal (DEC-017 q5).** Mostra "Remetente em Nome da conversa", sem o texto da mensagem nem o nome de anexo.
4. **@todos na conversa silenciada (DEC-018 q1).** O @todos gera push mesmo com a conversa silenciada, como a menção direta @pessoa (DEC-006 q3). Nos canais, só quem pode publicar usa o @todos (DEC-008 q1).
5. **Prazo da mensagem fixada (DEC-018 q3).** Quem fixa escolhe 24 horas, 7 dias ou sempre, e a mensagem sai do topo sozinha quando o prazo acaba. Continua o limite de até 3 fixadas por conversa.

## Consequências

- Como o "visto por último" não é guardado, não há histórico de presença para recuperar se a decisão mudar.
- O evento de presença é filtrado por destinatário, pela permissão de quem recebe, e não só por conversa.
- A mensagem fixada ganha um dado novo: até quando fica fixada. O Tech Lead o considera no `plan.md` da SPEC-034.
- O envio do push por FCM e APNs, pedido pela DEC-006 q2, está no [ADR-060 — Push do aplicativo por FCM e APNs e central de avisos, no Serviço de Notificações](ADR-060-push-do-aplicativo-por-fcm-e-apns.md). Este ADR define só o conteúdo do push e o que fura o silêncio. O `chat-api` decide quem recebe, pelo silêncio e pela menção, e o Serviço de Notificações envia.
- O @todos alcança quem silenciou a conversa. O alcance é limitado pela DEC-008 q1, que nos canais só deixa publicar quem tem a permissão.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Mostrar o "visto por último" | Expõe a rotina de trabalho das pessoas (DEC-017 q1) |
| Presença de quem tem perfil restrito visível a todos | Revela a disponibilidade de quem a regra do perfil restrito protege (DEC-018 q2) |
| Push só com o remetente, sem o nome da conversa | A pessoa não sabe de onde veio o aviso; o nome da conversa não é conteúdo da mensagem (DEC-017 q5) |
| Só a menção direta furar o silêncio | A PO escolheu incluir o @todos, cujo alcance é limitado pela DEC-008 q1 (DEC-018 q1) |

## Referências

- [ADR-045 — Perfil restrito e Solicitações no Chat](ADR-045-perfil-restrito-e-solicitacoes-no-chat.md);
- [ADR-051 — Prévia de links no Chat](ADR-051-previa-de-links-no-chat.md);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- SPEC-027 (indicadores de presença), SPEC-028 (notificações e silenciar conversa) e SPEC-034 (mensagens fixadas, favoritas e categorias), nos PRs #164, #165 e #171.
