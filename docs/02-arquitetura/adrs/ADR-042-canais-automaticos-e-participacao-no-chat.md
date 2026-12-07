---
tipo: adr
status: aprovado
identificador: ADR-042
decisao: aceito
modulo: chat
area: arquitetura
atualizado_em: 2026-12-01
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/chat
  - area/arquitetura
---

# ADR-042 — Canais automáticos e participação nas conversas do Chat

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-01 |
| Decisores | Tech Lead |
| Decisão no Suricato | `DEC-003` (q1 a q4, confirmada em reunião em 2026-11-27), `DEC-007` (q2, confirmada em 2026-11-13) e `DEC-017` (q2 e q3, confirmada em 2026-11-27), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |

## Contexto

O Chat do SURA terá conversas 1 pra 1, grupos e canais ([SPEC-022 — Conversas: 1 pra 1, grupos e canais](../../../specs/022-conversas/spec.md)). Faltava dizer quem conversa com quem, quem participa de cada canal, quem publica e o que acontece com o colaborador transferido ou inativado. As respostas da DEC-003, da DEC-007 q2 e da DEC-017 q2 e q3 tocam em permissões e no acesso a dados pessoais de colaboradores. Por isso passam no teste de mão única do [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md) e, pela DEC-001 e pelo princípio IV da [constituição do SURA](../../../.specify/memory/constitution.md), precisam de ADR antes do código.

A lotação, a transferência e a inativação são do Serviço de Usuários ([ADR-016](ADR-016-mutacoes-colaboradores-servico-usuarios.md)), e a arquitetura inicial não tem mensageria ([HLD geral do SURA, seção 5.4](../hld/hld-geral-sura.md#54-comunicação-entre-serviços)).

O perfil restrito e as Solicitações (DEC-015) ficam num ADR próprio, com a SPEC-023. A retenção das mensagens (DEC-007 q1), com a SPEC-026.

## Decisão

1. **Canais automáticos (DEC-003 q1).** Existem o canal geral, um só, com todos os colaboradores ativos, e um canal por propriedade, com os colaboradores lotados nela. Não há canal automático por setor. Os demais canais são criados manualmente.
2. **Publicação no canal geral (DEC-003 q2).** Publicar exige a permissão `chat.generalChannel.publish`, sem escopo. Os demais participantes leem e reagem.
3. **Quem conversa com quem (DEC-003 q3, ajustada pela DEC-015).** Qualquer colaborador ativo inicia conversa 1 pra 1 com outro colaborador ativo, salvo o perfil restrito da DEC-015. O Chat mostra de cada colega só nome, foto, cargo e propriedade, nunca telefone nem e-mail.
4. **Grupos e canais manuais (DEC-003 q4).** Qualquer colaborador cria grupo e fica como dono; só o dono adiciona e remove participantes, e qualquer participante sai. Criar canal manual exige `chat.channels.create`; gerenciar qualquer canal manual sem ser o dono exige `chat.channels.manage`. As duas são sem escopo.
5. **Inativação e reativação (DEC-007 q2).** O colaborador inativado sai do canal geral, do canal da propriedade, dos grupos e dos canais manuais, e ninguém inicia conversa nova com ele. As conversas 1 pra 1 continuam, com o nome marcado "(inativo)". Se for reativado, volta só aos canais automáticos.
6. **O que cada participante lê (DEC-017 q2 e q3).** Quem entra numa conversa vê só o que acontece a partir da entrada. Quem sai ou é retirado continua lendo o que aconteceu até a data de saída. Quem nunca participou não vê nada. O servidor aplica a regra.
7. **Participação guardada no Chat.** Para cumprir os itens 5 e 6, o Serviço de Chat guarda cada participação com a data de entrada e de saída, inclusive nos canais automáticos. A participação nos canais automáticos acompanha o estado do colaborador no Serviço de Usuários, informado pela operação interna `syncChatMember` depois de cada mudança e conferido pelo Chat no acesso do colaborador e numa reconciliação periódica. O Chat não guarda nome, foto, cargo nem propriedade: resolve-os na consulta.

## Consequências

- O Serviço de Chat nasce com banco próprio ([ADR-001](ADR-001-persistencia-por-microsservico.md)) e registra as três permissões no catálogo do Serviço de Usuários ([ADR-007](ADR-007-modelo-de-autorizacao.md) e [ADR-030](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)). Quem publica no canal geral, quem cria e quem gerencia canais passam a ser configurados pelo admin em Vínculos → Perfis.
- O `users-api` passa a avisar o Chat depois do autocadastro, da transferência e da inativação. A reativação, quando existir ([ADR-034](ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md)), também. Uma falha do Chat não impede essas operações; a reconciliação fecha a diferença.
- Usuários, Estrutura Organizacional e Arquivos ganham operações internas de consulta para o Chat, no contrato de cada um ([ADR-031](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md)).
- Os períodos de participação também servem à SPEC-024 (quem recebe e quem escreve), à SPEC-026 (histórico) e à SPEC-033 (busca), sem consulta ao Serviço de Usuários a cada mensagem.
- Para desfazer depois da implementação, seria preciso migrar as participações gravadas e mudar o que colaboradores já leram ou deixaram de ler, além de mudar as permissões configuradas nos perfis.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Canal automático também por setor | O setor está ligado ao tipo de propriedade; canais por setor multiplicariam canais e ruído (DEC-003 q1) |
| Qualquer colaborador publica no canal geral | O canal geral é o canal de avisos da rede (DEC-003 q2) |
| Conversa só com colegas da mesma propriedade ou setor | Impede a comunicação entre propriedades, que é o objetivo do Chat; a restrição necessária ficou no perfil restrito (DEC-015) |
| Calcular a participação nos canais automáticos pela lotação, a cada consulta | Exigiria o histórico de lotações de Usuários para o item 6 e poria o Serviço de Usuários no caminho de cada mensagem |
| Fila ou barramento de eventos entre Usuários e Chat | Mensageria exige ADR próprio (HLD, seção 5.4), e o volume não pede |

## Referências

- [SPEC-022 — Conversas: 1 pra 1, grupos e canais](../../../specs/022-conversas/spec.md), com o [plano](../../../specs/022-conversas/plan.md) e a [pesquisa](../../../specs/022-conversas/research.md);
- [Contrato OpenAPI de Chat](../../04-contratos/openapi/chat.openapi.yaml), `syncChatMember`;
- [HLD geral do SURA](../hld/hld-geral-sura.md), seções 5.3 e 5.4;
- [ADR-016 — Mutações de colaboradores pelo Serviço de Usuários](ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-029 — Histórico funcional separado da auditoria](ADR-029-historico-funcional-separado-da-auditoria.md).
