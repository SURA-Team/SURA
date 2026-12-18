# Contratos desta spec

Esta pasta não substitui o contrato oficial (princípio II da constituição). As alterações estão no próprio [Contrato OpenAPI de Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), nesta branch.

## O que muda no contrato oficial

Nenhuma rota, nenhum campo e nenhum código de erro novo. Só mudam descrições (FR-012):

| Operação | Mudança |
| --- | --- |
| `POST /api/v1/auth/login` (`login`) | A resposta 429 passa a descrever também o bloqueio por identidade: 5 tentativas inválidas consecutivas bloqueiam por 5 minutos, mesmo com a senha correta, e o `Retry-After` traz os segundos que faltam. A resposta é idêntica para conta existente e inexistente. |
| `POST /api/v1/auth/password/reset` (`resetPassword`) | A descrição da resposta de sucesso registra que a redefinição concluída encerra o bloqueio de login da conta (FR-015). |

## Respostas do gateway

A resposta 429 da regra do WAF (R9 da [pesquisa](../research.md)) reproduz o componente `RateLimitExceeded` do contrato, com o mesmo corpo e um `Retry-After` fixo de 300 segundos. Ela não acrescenta resposta nova ao contrato. A regra é implementada pela SPEC-041, spec de continuação desta ([DEC-120](https://suricatotask.lovable.app/decisoes) q1).

## Eventos de auditoria

Os eventos `loginBlocked` e `loginUnblocked` estão no [modelo de dados](../data-model.md#eventos-de-auditoria-novos). O SURA ainda não tem contrato de eventos de auditoria: a lista vigente está na [seção 10 do HLD do módulo de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md#10-auditoria-e-observabilidade), atualizada na implementação.
