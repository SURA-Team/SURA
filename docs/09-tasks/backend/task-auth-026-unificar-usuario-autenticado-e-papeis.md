---
tipo: task
status: rascunho
identificador: TASK-AUTH-026
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-026 — Unificar o objeto do usuário autenticado e o vocabulário de papéis

## Objetivo

Fazer `POST /auth/login` e `GET /auth/me` devolverem o mesmo objeto `User`, com o vocabulário fechado de sete papéis, e expor `GET /auth/me/permissions` como raiz única do usuário autenticado.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-013](../../../docs/02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) unifica o modelo: hoje o login devolve identificador e e-mail, e `GET /auth/me` devolve identificador e papéis.

O ADR-013 também resolveu a divergência de raiz: as permissões saem de `/me/permissions` e passam a `/auth/me/permissions`.

## Escopo

- `POST /auth/login` e `GET /auth/me` devolvem `id`, `email` e `roles`;
- `roles` sempre presente, como lista não vazia;
- validar os códigos de papel contra a enumeração fechada de sete valores;
- mover a rota de permissões para `/auth/me/permissions`;
- obter `roles` em Estrutura Organizacional no login, para compor o token.

## Fora do escopo

- Resolução e cache das permissões, tratados na [TASK-AUTH-018](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md);
- claims e assinatura do token, tratadas na [TASK-AUTH-014](task-auth-014-migrar-assinatura-para-rs256.md);
- prefixo `/api/v1`, tratado na [TASK-AUTH-023](task-auth-023-migrar-para-camelcase-e-api-v1.md).

## Regras e referências

- [ADR-013 — Identidade e papéis na autenticação](../../../docs/02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), quanto à propriedade dos papéis;
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), quanto à leitura de `roles` a partir do token;
- [Regras de negócio de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-12`;
- [FEAT-AUTH-005 — Identidade do usuário autenticado](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-005-identidade-do-usuario-autenticado.md).

## Requisitos técnicos

- Vocabulário: `admin`, `hr`, `manager`, `employee`, `support`, `coordination`, `direction`, sempre em minúsculas;
- um papel fora da enumeração é erro de integração e não deve ser propagado ao cliente;
- `roles` vem do access token nas requisições autenticadas, e não de consulta por requisição;
- o ator "Sistema" da matriz de permissões não é papel e não recebe código.

## Critérios de aceite

- [ ] O corpo devolvido por `POST /auth/login` e o devolvido por `GET /auth/me` têm exatamente os mesmos campos.
- [ ] `roles` é uma lista com ao menos um elemento em toda resposta de usuário autenticado.
- [ ] Todo código de papel devolvido pertence ao conjunto de sete valores e está em minúsculas.
- [ ] Um usuário sem papel válido não conclui o login, conforme `RN-AUTH-12`.
- [ ] `GET /auth/me/permissions` responde, e `GET /me/permissions` retorna HTTP 404.
- [ ] `GET /auth/me` com token expirado retorna HTTP 401.
- [ ] Os `roles` devolvidos coincidem com os do access token apresentado.

## Pendências

Nenhuma.

---

**Área:** [Backend](../../../docs/00-governanca/areas/area-backend.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
