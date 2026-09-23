---
tipo: adr
status: em-revisao
identificador: ADR-009
decisao: proposto
area: arquitetura
atualizado_em: 2026-09-22
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - area/arquitetura
---

# ADR-009 — Redis para limite de requisições e cache

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-21 |
| Decisores | PENDENTE |

> **PENDENTE:** definir os responsáveis pela decisão.

## Contexto

A Auth API não mantém estado local e pode executar em várias instâncias. O bloqueio por tentativas inválidas e o limite de requisições precisam ser aplicados de forma consistente entre essas instâncias, e a verificação de autorização precisa de baixa latência.

O documento legado `Protótipo de Alto Nível` (HLD do módulo, versão 1.0 de 05/03/2026) adota Redis para cache e limite de requisições. O HLD geral não prevê esse componente e atribui ao API Gateway limites de requisição genéricos.

## Decisão

### Decisão proposta

Utilizar Redis como armazenamento compartilhado da Auth API para:

- contadores de limite de requisições, incluindo o limite da renovação de tokens (`RNF-SEG-08`);
- cache de dados de autorização, conforme o [ADR-007](ADR-007-modelo-de-autorizacao.md).

O Redis não é fonte de verdade: sessões, tokens, bloqueios e auditoria permanecem persistidos no PostgreSQL.

### Itens ainda não decididos

> **PENDENTE:** aprovar a adoção do Redis.

> **PENDENTE:** definir o serviço gerenciado, a topologia e o isolamento por ambiente, considerando o [ADR-004](ADR-004-isolamento-dos-ambientes-aws.md).

> **PENDENTE:** confirmar, para o login e a renovação, o comportamento já registrado no [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml): modo *fail closed*, com a operação impedida e resposta HTTP 503 e código `AUTH_RATE_LIMIT_UNAVAILABLE`.

> **PENDENTE:** definir a divisão de responsabilidades entre os limites do API Gateway e os limites aplicados pela Auth API.

## Consequências

- Adiciona uma dependência crítica à Auth API, que precisa de monitoramento e alta disponibilidade compatíveis.
- Permite limites consistentes entre instâncias sem estado local.
- Exige estratégia de invalidação do cache de autorização quando perfis ou permissões mudarem.

## Alternativas consideradas

> **PENDENTE:** registrar somente as alternativas efetivamente avaliadas. A fonte legada não apresenta comparação.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md)
- [Requisitos não funcionais de Autenticação e Acessos](../requisitos-nao-funcionais/autenticacao-e-acessos.md)
- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md)
