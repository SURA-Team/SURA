---
tipo: feature
status: em-revisao
identificador: FEAT-AUTH-007
modulo: autenticacao-e-acessos
area: produto
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/feature
  - status/em-revisao
  - modulo/autenticacao-e-acessos
  - area/produto
---

# FEAT-AUTH-007 — Limite de requisições nas rotas de autenticação

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-23 |
| Situação da implementação | Implementada com ajustes pendentes |
| Fonte da implementação | `services/auth-api` no repositório `SURA`, rotas de login, senha, renovação e confirmação de atividade |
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

- `RN-AUTH-14` e `RN-AUTH-15` — Bloqueio por tentativas inválidas, capacidade distinta e ainda não implementada; ver [FEAT-AUTH-001](feat-auth-001-login-por-email-e-senha.md).

Requisitos não funcionais: `RNF-SEG-08` e `RNF-SEG-10`.

## Estados e validações

| Rota | Chaves avaliadas | Limite implementado |
| --- | --- | --- |
| Login | Origem e e-mail informado | 5 requisições em 60 segundos |
| Solicitação de redefinição de senha | Origem; depois e-mail | 5 requisições em 300 segundos por chave |
| Conclusão da redefinição de senha | Origem; depois origem e comprovação | 5 requisições em 300 segundos por chave |
| Renovação do acesso | Origem; depois origem e refresh token | 30 em 60 segundos por origem; 10 em 60 segundos por token |
| Confirmação de atividade | Origem; depois origem e refresh token | 30 em 60 segundos por origem; 10 em 60 segundos por token |

As rotas de identidade do usuário autenticado, de logout e de verificação de disponibilidade não possuem limite.

## Critérios de aceite

- [ ] Ao exceder o limite de uma rota, a resposta é HTTP 429 com o código `AUTH_RATE_LIMIT_EXCEEDED` e o header `Retry-After`.
- [ ] Uma requisição recusada por limite não altera sessão, token, senha nem estado de comprovação.
- [ ] Com o limitador indisponível, a resposta é HTTP 503 com o código `AUTH_RATE_LIMIT_UNAVAILABLE` e a operação não é executada.
- [ ] A verificação do limite ocorre antes da verificação de credencial em todas as rotas protegidas.
- [ ] Nenhuma chave do limitador contém token, senha ou e-mail em claro.
- [ ] Os limites de cada rota são configuráveis por ambiente, sem alteração de código.

## Ajustes necessários

| # | Ajuste | Motivo | Task |
| --- | --- | --- | --- |
| 1 | A chave do limite de login contém o e-mail em claro, enquanto a solicitação de redefinição usa uma impressão digital do e-mail | Grava dado pessoal em claro no armazenamento compartilhado do limitador (`RNF-LGPD-01`) | Não registrada |
| 2 | A origem é obtida apenas do endereço observado pela camada de aplicação, sem considerar cabeçalhos de proxy | Atrás de balanceador ou gateway, todas as requisições compartilham a mesma chave e o limite por origem passa a ser global | Não registrada |

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml)
- [HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md), seções 8 e 11
- [Requisitos não funcionais de Autenticação e Acessos](../../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md)
- [ADR-009 — Redis para limite de requisições e cache](../../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) (status: Proposto)

## Pendências

> **PENDENTE:** registrar no [ADR-009](../../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) a decisão de *fail closed* quando o limitador estiver indisponível, hoje implementada e descrita no contrato, mas mantida como item não decidido no ADR.

> **PENDENTE:** validar os limites e as janelas por rota. Os valores atuais são padrões da implementação e não constam de requisito, regra ou ADR aprovado.

> **PENDENTE:** confirmar se o limite de requisições deve ser aplicado no serviço, no API Gateway ou em ambos, conforme a arquitetura de entrada ainda pendente na [seção 3.1 do HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md#31-visão-lógica).

---

**Área:** [Produto](../../../00-governanca/areas/area-produto.md) · **Módulo:** [Autenticação e Acessos](../../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
