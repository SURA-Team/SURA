---
tipo: adr
status: aprovado
identificador: ADR-064
decisao: aceito
modulo:
  - chat
area: arquitetura
atualizado_em: 2026-12-15
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/chat
  - area/arquitetura
---

# ADR-064 — Perfil restrito no canal manual

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-15 |
| Decisores | Tech Lead |
| Decisão no Suricato | `DEC-121` (q1, decidida em 2026-12-15), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |
| Revisão | Estende o item 4 do [ADR-045 — Perfil restrito e Solicitações no Chat](ADR-045-perfil-restrito-e-solicitacoes-no-chat.md) |

## Contexto

O item 4 do [ADR-045](ADR-045-perfil-restrito-e-solicitacoes-no-chat.md) (DEC-015 q4) diz que só quem tem `chat.restrictedProfiles.contact` cria grupo com uma pessoa de perfil restrito ou a adiciona a um grupo. Assim, ninguém contorna o bloqueio criando um grupo. O ADR-045 deixou o canal manual de fora, à espera de decisão. Por isso, quem tem `chat.channels.create` cria um canal manual com uma pessoa restrita, e quem gerencia o canal a adiciona depois. É a mesma brecha que a DEC-015 q4 fecha nos grupos.

A regra mexe em permissões e passa no teste de mão única do [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md). Por isso, precisa de ADR antes do código.

## Decisão

1. **Canal manual segue a regra do grupo (DEC-121 q1).** Só quem tem `chat.restrictedProfiles.contact` cria um canal manual com uma pessoa de perfil restrito ou a adiciona a um canal manual. Vale também para quem gerencia o canal, inclusive pela sucessão ou por `chat.channels.manage` ([ADR-042](ADR-042-canais-automaticos-e-participacao-no-chat.md)).
2. **Mesma aplicação do ADR-045.** O servidor recusa a tentativa em `createChannel` e em `addConversationParticipants` com HTTP 403 `FORBIDDEN` e `details.requiredPermission` ([ADR-019](ADR-019-respostas-autorizacao.md)), também na chamada direta à API. A busca de participantes do canal manual não mostra a pessoa restrita a quem não tem a permissão, como na do grupo. A permissão é a mesma, sem permissão nova.
3. **Canais automáticos fora da regra.** O canal geral e o canal da propriedade não mudam: neles, ninguém escolhe quem entra, e a participação segue a lotação ([ADR-042](ADR-042-canais-automaticos-e-participacao-no-chat.md)).
4. **Quem já está num canal manual continua.** A regra vale para a criação e as adições a partir da implementação. A pessoa restrita que já participa de um canal manual não é retirada.

## Consequências

- O Chat aplica no canal manual a mesma verificação do grupo, com a permissão do ADR-045 e o diretório do item 6 dele. Não há permissão, tabela nem migração nova.
- Os contratos não mudam de formato. `createChannel` e `addConversationParticipants` passam a documentar o 403 também para o canal manual.
- A tela de participantes do canal manual usa a mesma legenda da do grupo (CHAT 23.19): "Algumas pessoas só podem ser adicionadas a grupos e canais por quem tem permissão da liderança."
- O FR-009 e a história 4 da SPEC-023 passam a citar o canal manual.
- Para desfazer, basta tirar a verificação do canal manual, sem migrar dados. Quem tiver sido recusado nesse meio-tempo pode tentar de novo.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Manter o canal manual livre, porque quem cria canais já tem `chat.channels.create` | Criar canais não é o mesmo que poder falar com perfis restritos. O canal manual viraria o atalho que a DEC-015 q4 fecha nos grupos |
| Permissão própria para adicionar pessoa restrita a canal | Duplica `chat.restrictedProfiles.contact` sem diferença de uso e exige configurar os perfis de novo |
| Retirar dos canais manuais as pessoas restritas que já participam | Exige migração e corta conversas em andamento; a DEC-121 trata de quem adiciona, não de quem já está |

## Referências

- [SPEC-023 — Solicitações de conversa e perfil restrito](../../../specs/023-solicitacoes-e-perfil-restrito/spec.md), FR-009 e história 4;
- [Contrato OpenAPI de Chat](../../04-contratos/openapi/chat.openapi.yaml), `createChannel` e `addConversationParticipants`;
- [ADR-045 — Perfil restrito e Solicitações no Chat](ADR-045-perfil-restrito-e-solicitacoes-no-chat.md);
- [ADR-042 — Canais automáticos e participação nas conversas do Chat](ADR-042-canais-automaticos-e-participacao-no-chat.md).
