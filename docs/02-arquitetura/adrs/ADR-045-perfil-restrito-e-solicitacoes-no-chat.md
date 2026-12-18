---
tipo: adr
status: aprovado
identificador: ADR-045
decisao: aceito
modulo:
  - chat
  - usuarios
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/chat
  - modulo/usuarios
  - area/arquitetura
---

# ADR-045 — Perfil restrito e Solicitações no Chat

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-04 |
| Decisores | Tech Lead |
| Decisão no Suricato | `DEC-015` (q1 a q7, confirmada em reunião em 2026-11-27), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |
| Revisão | Abre uma exceção ao [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md), item 6 abaixo |

## Contexto

Quem atende muita gente, como o RH, recebe no Chat mensagens de toda a operação, o que polui a caixa de entrada e pula o processo certo: o colaborador fala com o gerente, e o gerente fala com o RH. A DEC-015 resolve com duas regras: toda conversa 1 pra 1 nova chega primeiro em Solicitações, e algumas pessoas têm perfil restrito, que só recebe conversa nova de quem tem permissão. Ela ajusta a DEC-003 q3, registrada no item 3 do [ADR-042 — Canais automáticos e participação nas conversas do Chat](ADR-042-canais-automaticos-e-participacao-no-chat.md), e a DEC-006 q2 para as solicitações.

A decisão mexe em permissões e passa no teste de mão única do [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md). Pela DEC-001 e pelo princípio IV da [constituição do SURA](../../../.specify/memory/constitution.md), precisa de ADR antes do código. A funcionalidade é a [SPEC-023 — Solicitações de conversa e perfil restrito](../../../specs/023-solicitacoes-e-perfil-restrito/spec.md).

Para aplicar a regra, o Chat precisa saber as permissões de **outro** colaborador — se o colega é restrito, se quem é adicionado a um grupo é restrito. O ADR-007 manda os serviços de domínio resolverem autorização pela Auth API, e a Auth API só resolve as do usuário autenticado.

## Decisão

1. **Duas permissões do Chat, sem escopo (DEC-015 q2).** `chat.restrictedProfile.apply` marca o perfil de acesso como restrito no Chat. `chat.restrictedProfiles.contact` permite iniciar conversa com quem tem perfil restrito, escrever a ele e adicioná-lo a grupos. O admin as vincula aos perfis em Vínculos → Perfis ([ADR-030](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)). Ninguém é autorizado pela lotação, nem quem está na Sede. O `admin`, que recebe todas as permissões registradas, tem as duas e, portanto, tem perfil restrito.
2. **Quem inicia conversa com quem (DEC-015 q1).** Ninguém sem `chat.restrictedProfiles.contact` inicia conversa 1 pra 1 nem escreve a quem tem perfil restrito. Vale a restrição de quem recebe, inclusive entre duas pessoas restritas. A pessoa restrita inicia conversa com quem não é restrito, e o outro lado responde. O servidor recusa com HTTP 403 `FORBIDDEN` e `details.requiredPermission` ([ADR-019](ADR-019-respostas-autorizacao.md)), também na chamada direta à API.
3. **Solicitações (DEC-015 q3).** Toda conversa 1 pra 1 nova chega a quem recebe em Solicitações, inclusive quando quem envia tem a permissão. Grupos e canais entram direto. Quem recebe aceita, exclui ou arquiva; responder também aceita. Excluir tira a conversa só da caixa de quem recebe, sem aviso a quem enviou e sem apagar nada (DEC-007 q1); a mensagem nova seguinte volta a cair em Solicitações. Arquivar manda as mensagens futuras daquele colega para Solicitações Arquivadas, sem notificação. O estado é guardado pelo Chat, por participante da conversa 1 pra 1.
4. **Grupos (DEC-015 q4).** Só quem tem `chat.restrictedProfiles.contact` cria grupo com uma pessoa restrita ou a adiciona a um grupo.
5. **Conversas que já existiam (DEC-015 q5).** Na conversa 1 pra 1 com uma pessoa restrita, quem não tem a permissão só escreve se a pessoa restrita autorizou a continuação naquela conversa. A autorização é registrada quando a pessoa, já com perfil restrito, autoriza explicitamente, aceita a solicitação ou escreve na conversa. Por isso, as conversas que já existiam ficam só leitura para o outro lado assim que a pessoa passa a ter perfil restrito, sem aviso entre serviços. A autorização dada não é desfeita, nem se a pessoa deixar de ser restrita e voltar a ser.
6. **Permissões de terceiros pelo diretório do Chat (exceção ao ADR-007).** As operações internas `listUserDirectory` e `lookupUserDirectory` do Serviço de Usuários, consumidas só pelo Chat, devolvem as permissões `chat.*` de cada colaborador, calculadas na hora pela mesma regra da resolução de permissões, e filtram a busca por elas. O Chat usa esse dado só para aplicar as regras dos itens 2, 4 e 5 a outros colaboradores; as permissões de quem faz a requisição continuam vindo da Auth API. As ações que o Chat recusa consultam sem cache; as telas podem mostrar a regra com até 1 minuto de atraso.
7. **Notificação e leitura (DEC-015 q6).** Enquanto a conversa está em Solicitações, quem recebe tem um push só, na mensagem que abre a solicitação, sem o texto, e nenhum em Solicitações Arquivadas; quem enviou vê só "entregue" até o aceite. O Chat calcula o estado e o efeito de cada mensagem; o push e os recibos são aplicados pelas specs de notificação (SPEC-028) e de entrega e leitura (SPEC-025).

## Consequências

- O Chat registra as duas permissões no catálogo do Serviço de Usuários, e os perfis passam a ser configurados pelo admin em Vínculos → Perfis.
- Todo administrador tem perfil restrito. Para tirar o `admin` da regra, basta excluir `chat.restrictedProfile.apply` do conjunto que ele recebe, com revisão do ADR-030, sem migração de dados.
- O `users-api` passa a calcular as permissões `chat.*` no diretório do Chat. O Chat não guarda quem é restrito, e uma mudança de perfil vale na requisição seguinte, sem aviso entre serviços.
- O contrato de Chat ganha as operações de Solicitações e de autorização de continuação, e o de Usuários, um campo e um parâmetro opcionais no diretório do Chat. Só acréscimos.
- O canal manual segue a regra do item 4, com a mesma permissão, pelo [ADR-064 — Perfil restrito no canal manual](ADR-064-perfil-restrito-no-canal-manual.md) (DEC-121).
- Para desfazer depois da implementação, seria preciso migrar o estado das solicitações e as autorizações gravadas e reconfigurar os perfis de acesso, além de avisar as pessoas que passaram a receber conversas por Solicitações.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Perfil restrito como campo do colaborador no Serviço de Usuários | A DEC-015 q2 define o perfil restrito como permissão do perfil de acesso, configurada pelo admin |
| Liberar quem está lotado na Sede | A DEC-015 q2 recusa autorização automática pela lotação |
| `admin` fora da marcação de perfil restrito | Abriria exceção ao ADR-030 sem necessidade: os administradores são poucos e técnicos |
| Operação nova na Auth API para as permissões de outros usuários | Põe mais um serviço no envio e na busca e não filtra a busca antes da paginação |
| Réplica no Chat de quem é restrito, com aviso do Serviço de Usuários a cada mudança de perfil | Uma mudança no perfil afeta muitas pessoas de uma vez, e um aviso perdido deixaria a regra errada até a reconciliação |
| Marcar as conversas como só leitura quando o perfil vira restrito | Exige aviso do Serviço de Usuários a cada mudança de perfil e de vínculo; o item 5 chega ao mesmo resultado pela regra |

## Referências

- [SPEC-023 — Solicitações de conversa e perfil restrito](../../../specs/023-solicitacoes-e-perfil-restrito/spec.md), com o [plano](../../../specs/023-solicitacoes-e-perfil-restrito/plan.md) e a [pesquisa](../../../specs/023-solicitacoes-e-perfil-restrito/research.md);
- [Contrato OpenAPI de Chat](../../04-contratos/openapi/chat.openapi.yaml) e [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), `listUserDirectory` e `lookupUserDirectory`;
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [ADR-042 — Canais automáticos e participação nas conversas do Chat](ADR-042-canais-automaticos-e-participacao-no-chat.md).
