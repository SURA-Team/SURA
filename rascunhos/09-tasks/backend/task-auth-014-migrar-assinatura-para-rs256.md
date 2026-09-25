---
tipo: task
status: rascunho
identificador: TASK-AUTH-014
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-09-25
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-014 — Migrar a assinatura do access token para RS256

## Objetivo

Substituir a assinatura simétrica HS256 do access token por RS256, de modo que apenas a Auth API emita tokens e qualquer serviço possa verificá-los com a chave pública.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), aprovado em 2026-09-23, define RS256. O `auth-api` implementado usa HS256, o que obrigaria a compartilhar o segredo com todo serviço que precisasse verificar o token — e um segredo compartilhado permite que qualquer detentor **emita** tokens válidos, não apenas verifique.

A chave privada nos ambientes AWS depende da [TASK-INFRA-005](../infraestrutura/task-infra-005-contratar-a-aws-e-configurar-as-contas.md), que cria as contas onde fica o Secrets Manager.

## Escopo

- Gerar o par de chaves e armazenar a chave privada no AWS Secrets Manager;
- assinar o access token em RS256;
- expor a chave pública para consumo dos demais serviços;
- aceitar mais de uma chave pública válida durante a janela de rotação;
- incluir `sessionId` entre as claims, conforme o ADR-005.

## Fora do escopo

- Rotação automatizada de chaves, que é operação e não código de aplicação;
- alteração das validades e do comportamento da sessão, tratados na [TASK-AUTH-015](../../../docs/09-tasks/backend/task-auth-015-sessao-deslizante.md);
- alteração do refresh token, tratada na [TASK-AUTH-016](../../../docs/09-tasks/backend/task-auth-016-refresh-token-por-dispositivo.md).

## Regras e referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), seções "Assinatura e chaves" e "Access token";
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), quanto ao conteúdo das claims;
- [HLD geral do SURA, seção 7](../../../docs/02-arquitetura/hld/hld-geral-sura.md#7-segurança-e-lgpd), quanto a segredos no Secrets Manager;
- [TASK-DOC-017](../../../docs/09-tasks/documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md), que atualiza o contrato.

## Requisitos técnicos

- Algoritmo `RS256`, com chave privada de no mínimo 2048 bits;
- a chave privada não pode ser lida de variável de ambiente em texto claro nem ser versionada;
- a verificação deve aceitar um conjunto de chaves públicas, identificadas pelo `kid` do cabeçalho do JWT;
- claims emitidas: `sub`, `sessionId`, `roles`, `iat`, `exp`, `iss` e `aud`;
- permissões não podem constar do token.

## Critérios de aceite

- [ ] Um access token emitido apresenta `alg: RS256` e um `kid` no cabeçalho.
- [ ] Um token assinado com a chave privada vigente é aceito em requisição protegida.
- [ ] Um token assinado com chave diferente das publicadas retorna HTTP 401.
- [ ] Com duas chaves públicas publicadas, tokens assinados por qualquer uma delas são aceitos.
- [ ] O payload decodificado contém `sub`, `sessionId`, `roles`, `iat`, `exp`, `iss` e `aud`, e nenhuma claim de permissão.
- [ ] A chave privada não aparece em log, em resposta de erro nem no repositório.

## Pendências

Nenhuma.

---

**Área:** [Backend](../../../docs/00-governanca/areas/area-backend.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
