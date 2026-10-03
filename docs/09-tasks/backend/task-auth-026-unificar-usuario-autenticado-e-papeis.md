---
tipo: task
status: aprovado
identificador: TASK-AUTH-026
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-02
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-026 — Unificar o objeto do usuário autenticado e o vocabulário de papéis

## Objetivo

Fazer `POST /auth/login` e `GET /auth/me` devolverem o mesmo objeto `User`, com `roles` contendo os códigos dos perfis do usuário em lista aberta, e expor `GET /auth/me/permissions` como raiz única do usuário autenticado.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) unifica o modelo: hoje o login devolve identificador e e-mail, e `GET /auth/me` devolve identificador e papéis.

O ADR-013 também resolveu a divergência de raiz: as permissões saem de `/me/permissions` e passam a `/auth/me/permissions`.

A revisão de 2026-10-02 do ADR-013 trocou a enumeração fechada de sete papéis por códigos de perfil em lista aberta, porque perfis passaram a ser cadastráveis no Serviço de Usuários, conforme a revisão do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) da mesma data. O perfil `admin` é o único código garantido.

## Escopo

- `POST /auth/login` e `GET /auth/me` devolvem `id`, `email` e `roles`;
- `roles` sempre presente, como lista não vazia;
- `roles` com os códigos dos perfis do usuário, sem validação contra lista fixa;
- mover a rota de permissões para `/auth/me/permissions`;
- obter `roles` no Serviço de Usuários no login, para compor o token.

## Fora do escopo

- Resolução e cache das permissões, tratados na [TASK-AUTH-018](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md);
- claims e assinatura do token, tratadas na [TASK-AUTH-014](task-auth-014-migrar-assinatura-para-rs256.md);
- prefixo `/api/v1`, tratado na [TASK-AUTH-023](task-auth-023-migrar-para-camelcase-e-api-v1.md).

## Regras e referências

- [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), revisão de 2026-10-02 (aguarda aprovação);
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), revisão de 2026-10-02 (aguarda aprovação), quanto à propriedade dos perfis;
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), quanto à leitura de `roles` a partir do token;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-12`;
- [FEAT-AUTH-005 — Identidade do usuário autenticado](../../03-modulos/autenticacao-e-acessos/features/feat-auth-005-identidade-do-usuario-autenticado.md).

## Requisitos técnicos

- Vocabulário: códigos dos perfis cadastrados no Serviço de Usuários, sempre em minúsculas, em lista aberta;
- um código de perfil não conhecido pela Auth API é devolvido normalmente, e não tratado como erro;
- `roles` vem do access token nas requisições autenticadas, e não de consulta por requisição;
- o ator "Sistema" da matriz de permissões não é papel e não recebe código.

## Critérios de aceite

- [ ] O corpo devolvido por `POST /auth/login` e o devolvido por `GET /auth/me` têm exatamente os mesmos campos.
- [ ] `roles` é uma lista com ao menos um elemento em toda resposta de usuário autenticado.
- [ ] Todo código de papel devolvido está em minúsculas.
- [ ] Um usuário com um perfil cadastrado depois da implantação da Auth API recebe o código desse perfil em `roles`, sem alteração na Auth API.
- [ ] Um usuário sem papel válido não conclui o login, conforme `RN-AUTH-12`.
- [ ] `GET /auth/me/permissions` responde, e `GET /me/permissions` retorna HTTP 404.
- [ ] `GET /auth/me` com token expirado retorna HTTP 401.
- [ ] Os `roles` devolvidos coincidem com os do access token apresentado.

## Pendências

Nenhuma.

---

**Área:** [Backend](../../00-governanca/areas/area-backend.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
