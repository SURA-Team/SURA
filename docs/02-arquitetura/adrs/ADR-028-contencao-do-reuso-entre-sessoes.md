---
tipo: adr
status: aprovado
identificador: ADR-028
decisao: proposto
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-10-06
aprovado_por: João Emanuel
aprovado_em: 2026-10-06
tags:
  - tipo/adr
  - status/aprovado
  - decisao/proposto
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# ADR-028 — Contenção do reuso de refresh token entre sessões

| Campo | Valor |
| --- | --- |
| Status | Proposto |
| Data | 2026-10-06 |
| Decisores | PENDENTE |

## Contexto

O [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) define duas regras que, juntas, deixam um caso sem resposta:

- **reuso:** o uso de um refresh token já substituído revoga "a cadeia de tokens da sessão" e marca a sessão como comprometida (seção "Refresh token e dispositivo");
- **renovação:** a renovação sobre uma sessão encerrada por inatividade ou pelo teto cria uma **nova sessão**, e o refresh token é rotacionado (seção "Renovação").

Pela segunda regra, o token sucessor pertence à sessão nova. A cadeia de substituição (`replacedByTokenId`) passa, então, a atravessar sessões: o token R0 da sessão S0 é substituído por R1, que já pertence à sessão S1.

Se a contenção parar no limite da sessão do token reutilizado, quem roubou R0 e o reutiliza deixa R1 ativo em S1, e a proteção contra reuso deixa de funcionar justamente depois de uma renovação.

A [TASK-AUTH-015 — Implementar a sessão deslizante e remover a confirmação de atividade](../../09-tasks/backend/task-auth-015-sessao-deslizante.md) introduziu a criação da sessão nova e, com ela, esse caso. A implementação, na PR #45 do repositório SURA, segue a cadeia inteira. O revisor da PR apontou que a regra não tem registro, e este ADR a propõe.

## Decisão

A contenção do reuso segue a **cadeia de substituição inteira**, a partir do token reutilizado, inclusive quando ela atravessa sessões:

- o token reutilizado é marcado como reutilizado;
- todo descendente ainda ativo na cadeia é revogado;
- toda sessão alcançada pela cadeia é marcada como comprometida, com um evento de segurança por sessão.

A contenção **não** alcança sessões fora da cadeia, mesmo que sejam do mesmo usuário ou do mesmo dispositivo.

Este ADR especifica a regra de reuso do ADR-005 para o caso em que a cadeia atravessa sessões; as demais regras do ADR-005 não mudam.

> **PENDENTE:** aprovar a decisão proposta acima.

## Consequências

- Depois de um reuso, nenhum token descendente do token reutilizado continua renovando, em nenhuma sessão.
- Cada sessão da cadeia volta a exigir a senha, conforme a seção "Retorno sem digitar a senha" do ADR-005.
- Outras sessões do mesmo usuário e do mesmo dispositivo continuam ativas: um reuso não derruba o uso legítimo em outro aparelho nem em outra sessão do mesmo aparelho.
- A contenção percorre os descendentes um a um, travando cada token. O custo cresce com o número de renovações feitas desde o token reutilizado.
- A redação da TASK-AUTH-016, que fala em "cadeia da sessão", passa a ser lida conforme este ADR.

## Alternativas consideradas

- **Conter apenas a sessão do token reutilizado:** é a leitura literal do ADR-005 e da [TASK-AUTH-016 — Vincular o refresh token ao dispositivo](../../09-tasks/backend/task-auth-016-refresh-token-por-dispositivo.md). Rejeitada porque deixa ativo o token sucessor na sessão nova, que é exatamente o token que um atacante usaria.
- **Revogar todas as sessões do usuário ou do dispositivo:** rejeitada por derrubar acessos legítimos sem relação com a cadeia comprometida.

## Referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), seções "Refresh token e dispositivo", "Renovação" e "Retorno sem digitar a senha";
- [TASK-AUTH-015 — Implementar a sessão deslizante e remover a confirmação de atividade](../../09-tasks/backend/task-auth-015-sessao-deslizante.md);
- [TASK-AUTH-016 — Vincular o refresh token ao dispositivo](../../09-tasks/backend/task-auth-016-refresh-token-por-dispositivo.md);
- PR #45 do repositório SURA, comentário de revisão sobre a contenção entre sessões.
