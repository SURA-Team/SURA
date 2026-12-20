---
tipo: feature
status: aprovado
identificador: FEAT-AUTH-007
modulo: autenticacao-e-acessos
area: produto
atualizado_em: 2026-12-16
tags:
  - tipo/feature
  - status/aprovado
  - modulo/autenticacao-e-acessos
  - area/produto
---

# FEAT-AUTH-007 — Limite de requisições nas rotas de autenticação

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-23 |
| Situação da implementação | Implementada |
| Fonte da implementação | `services/auth-api` no repositório `SURA`, rotas de login, senha e renovação |
| Fonte do comportamento esperado | [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), respostas `RateLimitExceeded` e `RateLimiterUnavailable` |

## Objetivo

Proteger as operações sensíveis de autenticação contra tentativas automatizadas, limitando a quantidade de requisições por origem e por identificador da operação, e impedindo a operação quando o limitador estiver indisponível.

## Atores

- Qualquer cliente que acesse as rotas de autenticação, autenticado ou não.
- Serviço de Autenticação e Acessos.
- Limitador de requisições compartilhado entre instâncias.

## Pré-condições

- O limitador de requisições está configurado e acessível.

## Fluxo principal

1. O cliente envia a requisição a uma rota protegida por limite.
2. O sistema avalia o limite **antes** de qualquer verificação de credencial ou alteração de estado.
3. Quando existir mais de uma chave para a rota, o sistema avalia primeiro a chave mais ampla, por origem, e depois a chave específica da operação.
4. Dentro do limite, a requisição segue o fluxo normal da operação.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Limite excedido em qualquer das chaves | A operação é recusada, com indicação do tempo de espera, e nenhum efeito é produzido |
| Limitador indisponível ou com erro | A operação é impedida (*fail closed*), sem verificar credencial nem alterar estado |

Nenhum token, senha ou e-mail deve ser usado em claro na composição das chaves.

## Regras relacionadas

- `RN-AUTH-14` e `RN-AUTH-15` — Bloqueio por tentativas inválidas, capacidade distinta deste limite por rota; ver [FEAT-AUTH-001](feat-auth-001-login-por-email-e-senha.md) e o [ADR-041 — Bloqueio de login por tentativas inválidas](../../../02-arquitetura/adrs/ADR-041-bloqueio-de-login-por-tentativas-invalidas.md).

Requisitos não funcionais: `RNF-SEG-08` e `RNF-SEG-10`.

## Estados e validações

| Rota | Chaves avaliadas | Limite implementado |
| --- | --- | --- |
| Login | Origem e impressão digital do e-mail | 5 requisições em 60 segundos |
| Solicitação de redefinição de senha | Origem; depois impressão digital do e-mail | 5 requisições em 900 segundos por chave |
| Verificação do código de recuperação | Origem; depois impressão digital do e-mail | 10 requisições em 900 segundos por chave |
| Conclusão da redefinição de senha | Origem; depois origem e comprovação | 5 requisições em 300 segundos por chave |
| Renovação do acesso | Origem; depois origem e refresh token | 30 em 60 segundos por origem; 10 em 60 segundos por token |

Esses valores são os aprovados pelo FR-011 da [SPEC-003 — Limite de requisições entre gateway e Auth API](../../../../specs/003-limite-de-requisicoes/spec.md).

A origem é o endereço da conexão. Quando a conexão vem de um proxy confiável (`TRUSTED_PROXY_CIDRS`), como o gateway de API, a origem é o endereço do cliente informado por ele no `X-Forwarded-For`; um cabeçalho enviado por quem não é proxy confiável é ignorado.

As rotas de identidade do usuário autenticado, de logout e de verificação de disponibilidade não possuem limite.

## Critérios de aceite

- [ ] Ao exceder o limite de uma rota, a resposta é HTTP 429 com o código `AUTH_RATE_LIMIT_EXCEEDED` e o header `Retry-After`.
- [ ] Uma requisição recusada por limite não altera sessão, token, senha nem estado de comprovação.
- [ ] Com o limitador indisponível, a resposta é HTTP 503 com o código `AUTH_RATE_LIMIT_UNAVAILABLE` e a operação não é executada.
- [ ] A verificação do limite ocorre antes da verificação de credencial em todas as rotas protegidas.
- [ ] Nenhuma chave do limitador contém token, senha ou e-mail em claro.
- [ ] Os limites de cada rota são configuráveis por ambiente, sem alteração de código.

## Ajustes necessários

Nenhum. A chave do login com o e-mail em claro e a origem sem considerar o gateway foram corrigidas pela história 2 da SPEC-003.

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml)
- [HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md), seções 8 e 11
- [Requisitos não funcionais de Autenticação e Acessos](../../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md)
- [ADR-009 — Redis para limite de requisições e cache](../../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) (status: Aceito)
- [ADR-041 — Bloqueio de login por tentativas inválidas](../../../02-arquitetura/adrs/ADR-041-bloqueio-de-login-por-tentativas-invalidas.md) (status: Aceito)
- [SPEC-003 — Limite de requisições entre gateway e Auth API](../../../../specs/003-limite-de-requisicoes/spec.md)

## Pendências

O [ADR-009](../../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) determina modo *fail closed* quando o Redis estiver indisponível: a operação protegida é impedida com HTTP 503 e `AUTH_RATE_LIMIT_UNAVAILABLE`.

Os limites e as janelas por rota foram aprovados pelo FR-011 da [SPEC-003 — Limite de requisições entre gateway e Auth API](../../../../specs/003-limite-de-requisicoes/spec.md) e continuam configuráveis por ambiente.

O limite fica nos dois lugares, como o ADR-009 determina: o gateway de API limita o volume bruto por endereço IP, antes de alcançar a Auth API, e a Auth API limita por identidade e por operação sensível, com os valores acima. A regra do gateway é a da decisão R9 da pesquisa da SPEC-003, é entregue pela SPEC-041, spec de continuação da SPEC-003 ([DEC-120](https://suricatotask.lovable.app/decisoes)), e depende da TASK-INFRA-009.

---

**Área:** [Produto](../../../00-governanca/areas/area-produto.md) · **Módulo:** [Autenticação e Acessos](../../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
