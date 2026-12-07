---
tipo: task
status: obsoleto
identificador: TASK-AUTH-044
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-12-06
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-044 — Emitir o token de serviço e proteger as rotas internas da Auth API

Substituída pela [SPEC-004 — Token de serviço nas rotas internas da Auth API](../../../specs/004-token-de-servico/spec.md), conforme o [ADR-039 — Spec-Driven Development com o Spec Kit](../../02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md).

## Objetivo

Implementar no `auth-api` a parte do [ADR-031 — Autenticação entre serviços e exposição das rotas internas](../../02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md) que cabe à Auth API: emitir o token de serviço e exigir esse token nas rotas internas da própria Auth API, que deixam de responder HTTP 404 fora de `local` e `test`.

## Contexto

Categoria: backend. Módulo: Autenticação e Acessos.

O ADR-031 define que um serviço prova a sua identidade a outro com um token de serviço curto, emitido pela Auth API pelo fluxo de *client credentials*. A [TASK-USER-034 — Proteger as rotas internas com a autenticação entre serviços](task-user-034-autenticacao-entre-servicos-e-rotas-internas.md) implementa o ADR-031 só no `users-api` e no `files-api`. O `SURA-Team/docs-sura#252` registrou que nenhuma Task cobria o `auth-api`, e esta Task fecha essa lacuna.

A primeira parte da TASK-USER-034 entrou na `dev` pelo `SURA-Team/SURA#126`. Ela pôs no `sura-common` o verificador do token de serviço (`ServiceTokenVerifier`, em `packages/python/sura-common/src/sura_common/service_auth/verifier.py`), que o `users-api` e o `files-api` já usam nas rotas internas. O verificador recusa o token que não traz `iss` igual ao do access token (`jwt_issuer`, `sura-auth-api`), `sub` com o identificador do serviço chamador, `aud` do serviço de destino e `tokenUse: service`. Essa última claim é a decisão 1 do #126: impede que um access token de usuário com o `aud` certo passe por token de serviço, já que as duas chaves ficam no mesmo JWK Set. A decisão 3 do #126 deixou a emissão do token para uma tarefa de continuação, que é esta.

Na `dev` do `SURA` (commit `e200ef9`, de 2026-11-17):

- as quatro rotas internas do `auth-api` (`invalidateAuthorizationCache`, `revokeUserSessions`, `issueTemporaryPassword` e `revokeTemporaryPassword`) dependem de `_require_internal_operation_environment` (`services/auth-api/src/auth_api/api/routes/auth.py`), que responde HTTP 404 quando `SURA_ENV` não é `local` nem `test`. O [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) registra essa restrição em `x-sura-pendencia` "até a implementação do ADR-031 no `auth-api`";
- a Auth API já assina o access token em RS256 e publica a chave pública em `getJwks` (`GET /.well-known/jwks.json`), escolhida pelo `kid` (`application/signing_keys.py`), conforme o [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- não há operação de emissão do token de serviço, nem no código nem no contrato;
- `invalidateAuthorizationCache` já tem rota no `auth-api`, mas o contrato ainda a marca como `APROVADO_NAO_IMPLEMENTADO`, e o `x-sura-consumidor` dela é texto (`usuarios`), enquanto o das outras três rotas internas é lista (`[usuarios]`). O teste do critério 5 precisa aceitar as duas formas, ou o PR do contrato desta Task deixa as quatro em lista.

Sem a emissão, os serviços chamadores não têm como obter a credencial que o `users-api` e o `files-api` já exigem, e os critérios 2 e 3 da TASK-USER-034 não fecham fora de `local` e `test`.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/auth-api`
- **Branch de trabalho:** `feat/TASK-AUTH-044-token-de-servico-e-rotas-internas`
- **Branch base:** `dev`
- **Responsável:** definido na tarefa do Suricato

## O que deve ser feito (escopo)

- Descrever no Contrato OpenAPI de Autenticação e Acessos, por PR no `docs-sura`, a operação de emissão do token de serviço e o cadastro dos serviços com os seus segredos, como o ADR-031 prevê em "Negativas e custos";
- implementar a emissão do token de serviço pelo fluxo de *client credentials*: o serviço apresenta o seu identificador e o seu segredo e recebe um token com as claims que o `ServiceTokenVerifier` do `sura-common` exige: `iss` igual ao do access token, `sub` com o identificador do serviço chamador (o mesmo de `x-sura-consumidor`), `aud` do serviço de destino, `tokenUse: service` e validade de 15 minutos;
- assinar o token de serviço com um par de chaves próprio, diferente do par do access token, e publicar a chave pública no mesmo JWK Set de `getJwks`, com `kid` diferente;
- exigir o token de serviço em `Authorization` nas quatro rotas internas do `auth-api`, conferido pelo mesmo `ServiceTokenVerifier` do `sura-common`, e não por uma implementação própria, aceitando só os serviços listados em `x-sura-consumidor` de cada operação, e retirar a resposta HTTP 404 de `_require_internal_operation_environment`;
- dispensar o token em `local` e `test`, por configuração, conforme a exposição por ambiente do ADR-031;
- atualizar os testes unitários e de contrato das rotas internas e da emissão.

## O que não deve ser feito (fora do escopo)

- A proteção das rotas internas do `users-api` e do `files-api`, já entregue na primeira parte da [TASK-USER-034](task-user-034-autenticacao-entre-servicos-e-rotas-internas.md), e o envio do token pelos serviços chamadores, inclusive quando o chamador é o `auth-api`, que fica no que falta dela;
- o `getJwks`, que continua sem token de serviço (ver Requisitos técnicos);
- a regra de negócio de `invalidateAuthorizationCache`, tratada na [TASK-AUTH-018 — Resolver permissões no Serviço de Usuários com cache e fail closed](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md); aqui entra só a proteção da rota;
- a criação dos segredos no gerenciador de segredos e a conta na nuvem, que dependem da [TASK-INFRA-005 — Contratar o provedor de nuvem e configurar as contas do SURA](../infraestrutura/task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md);
- a exposição de rotas no gateway de API: pelo ADR-031, as rotas internas nunca são expostas nele.

## Regras e referências

- [ADR-031 — Autenticação entre serviços e exposição das rotas internas](../../02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md), seções "Token de serviço", "Chave de assinatura", "Credenciais na chamada", "Serviços autorizados por rota", "Respostas de erro" e "Exposição por ambiente";
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), para a escolha da chave pelo `kid` e a rotação;
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), para os códigos `AUTH_ACCESS_TOKEN_FAILED` e `FORBIDDEN`;
- [ADR-022 — Ambiente de desenvolvimento local](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operações `getJwks`, `invalidateAuthorizationCache`, `revokeUserSessions`, `issueTemporaryPassword` e `revokeTemporaryPassword`;
- [README dos contratos OpenAPI](../../04-contratos/openapi/README.md), seção "Responsabilidades entre serviços".

## Requisitos técnicos

- A decisão é de mão única, porque toca em autenticação. O PR de código só recebe merge depois do merge do PR do contrato no `docs-sura`.
- A rotação do par de chaves de serviço segue a regra do ADR-005: o par novo é publicado, e as duas chaves públicas valem até que todo token assinado com a anterior tenha expirado. Girar a chave de serviço não afeta o access token.
- As quatro rotas internas não conferem permissão de usuário: o contrato registra em `x-sura-permissao` que o Serviço de Usuários faz essa conferência antes de chamar. Por isso, elas não leem `X-Forwarded-Authorization`.
- Segredos e chaves privadas nunca aparecem em logs nem em respostas. Os logs estruturados registram o serviço chamador e o motivo da recusa, sem o token completo.
- `getJwks` continua sem token de serviço, embora tenha a tag `Interno`: o `ServiceTokenVerifier` busca o JWK Set para validar o token de serviço, e exigir token para buscar a chave que valida o token criaria uma dependência circular. A rota publica só chaves públicas e continua fora do gateway de API, como as demais rotas internas. Decisão do autor desta Task em 2026-11-18, registrada no `SURA-Team/docs-sura#261`.

## Dependências

Bloqueada por: nenhuma para o desenvolvimento em `local` e `test`. A implantação fora deles depende da TASK-INFRA-005, para os segredos no gerenciador de segredos.

Desbloqueia: os critérios 2 e 3 da [TASK-USER-034](task-user-034-autenticacao-entre-servicos-e-rotas-internas.md), que ficaram abertos no `SURA-Team/SURA#126` porque os serviços chamadores precisam obter o token de serviço na Auth API.

## Critérios de aceite

- [ ] Dado um serviço cadastrado, quando ele pede o token de serviço com o segredo correto e um serviço de destino, então recebe um token RS256 com `iss` igual ao do access token, `sub` com o seu identificador, o `aud` do destino, `tokenUse: service` e validade de 15 minutos, assinado com uma chave cujo `kid` aparece em `getJwks` e é diferente do `kid` do access token, e o `ServiceTokenVerifier` do `sura-common` aceita esse token.
- [ ] Dado um serviço com segredo incorreto ou não cadastrado, quando pede o token de serviço, então a Auth API recusa a emissão com a resposta de erro registrada no contrato.
- [ ] Dado `SURA_ENV` fora de `local` e `test`, quando uma rota interna do `auth-api` recebe uma chamada sem token de serviço, com token inválido, expirado, com `aud` de outro serviço ou sem `tokenUse: service` (um access token de usuário, por exemplo), então responde HTTP 401 `AUTH_ACCESS_TOKEN_FAILED`, e não mais HTTP 404.
- [ ] Dado `SURA_ENV` fora de `local` e `test`, quando uma rota interna recebe um token de serviço válido, então responde normalmente se o serviço está em `x-sura-consumidor` da operação e responde HTTP 403 `FORBIDDEN` se não está.
- [ ] Um teste de contrato confere que a lista de serviços aceita em cada rota interna do `auth-api` é igual à de `x-sura-consumidor` no contrato.

## Pendências

Nenhuma pendência registrada para esta Task.
