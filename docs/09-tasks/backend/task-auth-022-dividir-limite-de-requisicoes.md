---
tipo: task
status: obsoleto
identificador: TASK-AUTH-022
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-11-23
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-022 — Dividir o limite de requisições entre gateway e Auth API

Substituída pela spec specs/003-limite-de-requisicoes/ (ADR-039).

## Objetivo

Aplicar o limite por identidade e por operação sensível na Auth API, com contadores em Redis, deixando ao API Gateway o limite por origem.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) divide a responsabilidade: o gateway limita volume por endereço IP e por cliente, e a Auth API limita por identidade nas operações sensíveis.

A divisão existe porque o gateway não enxerga a identidade nem o e-mail tentado, e portanto não pode aplicar o bloqueio por tentativa inválida exigido por `RNF-SEG-08`.

## Escopo

- Contadores em Redis para login, renovação e recuperação de senha;
- bloqueio por tentativas inválidas por identidade;
- modo *fail closed*: HTTP 503 com `AUTH_RATE_LIMIT_UNAVAILABLE` quando o Redis não responder;
- HTTP 429 com `AUTH_RATE_LIMIT_EXCEEDED` quando o limite for atingido;
- configuração dos limites do API Gateway por origem.

## Fora do escopo

- Cache de autorização, tratado na [TASK-AUTH-018](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md);
- provisionamento do Redis, tratado na [TASK-INFRA-002](../infraestrutura/task-infra-002-provisionar-elasticache-serverless.md);
- limites das rotas de recuperação de senha quanto a reenvio, já fixados pelo [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md).

## Regras e referências

- [ADR-009 — Redis para limite de requisições e cache](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), quanto ao limite da renovação;
- [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), quanto a tentativas e reenvios;
- [Requisitos não funcionais de Autenticação e Acessos](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md), `RNF-SEG-08` e `RNF-SEG-10`;
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml).

## Dependências

Bloqueada por:

- [TASK-INFRA-002 — Provisionar o ElastiCache Serverless por ambiente](../infraestrutura/task-infra-002-provisionar-elasticache-serverless.md), para os contadores nos ambientes AWS;
- [TASK-INFRA-009 — Provisionar o API Gateway e o WAF por ambiente](../infraestrutura/task-infra-009-provisionar-api-gateway-e-waf.md), onde o limite por origem é configurado;
- [TASK-INFRA-003 — Compor o ambiente de desenvolvimento local](../infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md), para o Redis na máquina local.

## Requisitos técnicos

- Os contadores vivem apenas no Redis; nenhuma instância da Auth API mantém contador local;
- a indisponibilidade do Redis nunca resulta em operação permitida sem contagem;
- o esgotamento de tentativas de um código de recuperação e o excesso de requisições à rota são erros distintos, conforme o ADR-014;
- os limites do gateway são por origem e não conhecem identidade.

## Critérios de aceite

- [ ] Tentativas de login sucessivas com a mesma identidade são bloqueadas conforme `RNF-SEG-08`, independentemente da instância da Auth API que atender.
- [ ] Com duas instâncias em execução, o contador é compartilhado e não reinicia ao alternar de instância.
- [ ] Atingido o limite, a resposta é HTTP 429 com `AUTH_RATE_LIMIT_EXCEEDED`.
- [ ] Com o Redis indisponível, a operação é impedida com HTTP 503 e `AUTH_RATE_LIMIT_UNAVAILABLE`, e nunca permitida.
- [ ] O limite por origem configurado no gateway recusa volume excessivo antes de alcançar a Auth API.
- [ ] O esgotamento de tentativas do código de recuperação retorna HTTP 400 com `PASSWORD_CODE_ATTEMPTS_EXCEEDED`, distinto do HTTP 429 da rota.

## Pendências

Nenhuma.
