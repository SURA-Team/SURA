---
tipo: adr
status: aprovado
identificador: ADR-063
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

# ADR-063 — Moderação e fixação de mensagens no Chat

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-10 |
| Decisores | Tech Lead |
| Decisão no Suricato | `DEC-004` (q4) e `DEC-008` (q2), decisões de produto da PO, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |

## Contexto

Duas specs do Chat dão a algumas pessoas poder sobre mensagens de outras:

- a [SPEC-031 — Edição e exclusão de mensagens](../../../specs/031-edicao-e-exclusao-de-mensagens/spec.md) (PR #168), FR-004: em grupos e canais, o dono e quem tem a permissão de moderação removem mensagens de outros a qualquer tempo (DEC-004 q4);
- a [SPEC-034 — Mensagens fixadas, favoritas e categorias](../../../specs/034-mensagens-categorizadas/spec.md) (PR #171), FR-001: fixa o dono do grupo, nos canais quem gerencia o canal e, na conversa 1 pra 1, qualquer um dos dois (DEC-008 q2).

As regras de produto já estão decididas. Falta dizer qual permissão autoriza cada ação e onde ela vale, inclusive nos canais automáticos, que não têm dono ([ADR-042](ADR-042-canais-automaticos-e-participacao-no-chat.md), item 1). No mapa de contrato do Chat, essas escolhas ficaram como de mão dupla, mas, na conferência do planejamento das duas specs (2026-12-10), o Tech Lead as reclassificou: criar uma permissão e ampliar o alcance de outra tocam em permissões, o que é mão única pelo [ADR-032](ADR-032-quem-decide-e-como-se-aprova.md) e pede ADR pelo princípio IV da [constituição do SURA](../../../.specify/memory/constitution.md).

## Decisão

1. **Permissão nova `chat.messages.moderate`**, sem escopo, no catálogo do Chat: remover mensagens de outras pessoas em grupos e canais, a qualquer tempo, com o aviso "removida pela moderação". Como toda permissão registrada, o `admin` a recebe implicitamente ([ADR-030](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)); os demais perfis, quando ela é vinculada a eles. `chat.channels.manage` não vale como moderação.
2. **Quem remove mensagem de outra pessoa:**
   - grupo e canal manual: o dono vigente ou quem tem `chat.messages.moderate`;
   - canal geral e canal da propriedade: só quem tem `chat.messages.moderate`;
   - conversa 1 pra 1: ninguém. Só o autor exclui a própria mensagem.
3. **A própria mensagem segue a regra do autor**, com o prazo de 15 minutos (DEC-004 q1), também para o dono e para quem tem `chat.messages.moderate`.
4. **Quem fixa e desafixa:**
   - grupo: o dono vigente;
   - canal manual: o dono vigente ou quem tem `chat.channels.manage`, porque o dono já gerencia o próprio canal (ADR-042, item 4);
   - canal geral e canal da propriedade: quem tem `chat.channels.manage`. Com isso, a permissão passa a valer, só para fixar, também nos canais automáticos;
   - conversa 1 pra 1: qualquer um dos dois.
5. **Participação.** As duas ações exigem participação vigente na conversa e só alcançam as mensagens que a pessoa pode ler (ADR-042, item 6). Nenhuma das duas permissões dá acesso a uma conversa de que a pessoa não participa.
6. **Recusa.** Seguem o [ADR-019](ADR-019-respostas-autorizacao.md): a conversa de que a pessoa não participa responde 404 `CONVERSATION_NOT_FOUND`. Quando a permissão liberaria a ação, a resposta é 403 `FORBIDDEN`, com `details.requiredPermission`; nos demais casos, como o grupo de outro dono ou a conversa 1 pra 1, é 409 `CONVERSATION_ACTION_NOT_ALLOWED`.
7. **O servidor decide.** O aplicativo recebe `canModerateMessages` e `canPinMessages` em `ConversationViewer` e não recalcula a regra.

## Consequências

- O catálogo do Chat em [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) recebe `chat.messages.moderate`, e a descrição de `chat.channels.manage` passa a incluir a fixação. As duas mudanças entram nas branches da SPEC-031 e da SPEC-034.
- A remoção pela moderação é registrada na auditoria sem o texto da mensagem ([ADR-059](ADR-059-retencao-e-exclusao-de-mensagens-do-chat.md), item 7, no PR #206).
- O código da SPEC-031 que autoriza a remoção e o da SPEC-034 que autoriza a fixação esperam o merge deste ADR.
- Quem tem `chat.channels.manage` passa a poder fixar no canal geral, que todos os colaboradores leem. A vinculação dessa permissão a um perfil precisa levar isso em conta.

## Alternativas consideradas

- **Usar `chat.channels.manage` como permissão de moderação:** recusada, porque ela é de gerenciar participantes e não alcança grupos, e a DEC-004 q4 trata de grupos e canais.
- **Uma permissão própria para fixar:** recusada, porque a DEC-008 q2 liga a fixação a quem gerencia o canal, e uma permissão a mais teria que ser vinculada aos mesmos perfis.
- **Só quem tem `chat.channels.manage` fixa no canal manual, sem o dono:** recusada, porque o estado vazio do CHAT 34.07 diz "Quem gerencia o canal", e o dono gerencia o próprio canal (ADR-042, item 4).

## Referências

- [ADR-042 — Canais automáticos e participação nas conversas do Chat](ADR-042-canais-automaticos-e-participacao-no-chat.md)
- [ADR-050 — Presença, notificações e mensagens fixadas no Chat](ADR-050-presenca-notificacoes-e-fixadas-no-chat.md), item 5 (prazo e limite das fixadas)
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md)
- [ADR-030 — Perfis por cargo e hierarquia de cargos](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md)
