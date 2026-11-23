---
tipo: task
status: aprovado
identificador: TASK-AUTH-026
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-19
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-19
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
execucao: concluida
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

- [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), revisão de 2026-10-02, aprovada em 2026-10-03;
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), revisão de 2026-10-02, aprovada em 2026-10-03, quanto à propriedade dos perfis;
- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), quanto à origem do e-mail devolvido por `GET /auth/me`;
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), quanto à leitura de `roles` a partir do token;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-12`;
- [FEAT-AUTH-005 — Identidade do usuário autenticado](../../03-modulos/autenticacao-e-acessos/features/feat-auth-005-identidade-do-usuario-autenticado.md).

## Requisitos técnicos

- Vocabulário: códigos dos perfis cadastrados no Serviço de Usuários, sempre em minúsculas, em lista aberta;
- um código de perfil não conhecido pela Auth API é devolvido normalmente, e não tratado como erro;
- `roles` vem do access token nas requisições autenticadas, e não de consulta por requisição;
- o ator "Sistema" da matriz de permissões não é papel e não recebe código.

## Critérios de aceite

- [x] O corpo devolvido por `POST /auth/login` e o devolvido por `GET /auth/me` têm exatamente os mesmos campos.
- [x] `roles` é uma lista com ao menos um elemento em toda resposta de usuário autenticado.
- [x] Todo código de papel devolvido está em minúsculas.
- [x] Um usuário com um perfil cadastrado depois da implantação da Auth API recebe o código desse perfil em `roles`, sem alteração na Auth API.
- [x] Um usuário sem papel válido não conclui o login, conforme `RN-AUTH-12`.
- [x] `GET /auth/me/permissions` responde, e `GET /me/permissions` retorna HTTP 404.
- [x] `GET /auth/me` com token expirado retorna HTTP 401.
- [x] Os `roles` devolvidos coincidem com os do access token apresentado.

## Pendências

- **Registro — entrega.** O código está no [SURA-Team/SURA#76](https://github.com/SURA-Team/SURA/pull/76), aberto contra a `dev` a partir da branch da [TASK-AUTH-018](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) ([SURA-Team/SURA#72](https://github.com/SURA-Team/SURA/pull/72)), que entrega a obtenção de `roles` no Serviço de Usuários no login e precisa receber merge antes. Evidências dos critérios marcados, todas em `services/auth-api/tests/contract/test_auth_user_identity_contract.py`, com 820 testes do `auth-api` passando e o CI do #76 verde:
  - critério 1: `test_LoginEMeDevolvemOMesmoObjetoUser`; os dois corpos têm exatamente `id`, `email` e `roles`, com os mesmos valores;
  - critério 2: `test_RolesSaoListaNaoVaziaNoLoginENoMe`;
  - critério 3: `test_RolesSaoDevolvidosEmMinusculasNoLoginNoTokenENoMe`; os códigos são normalizados para minúsculas, sem vazios e sem repetição, ao compor o token;
  - critério 4: `test_PerfilCadastradoDepoisDaImplantacaoEDevolvidoSemErro`; nenhum código é validado contra lista fixa;
  - critério 5: `test_UsuarioSemPerfilValidoNaoConcluiOLogin` (lista vazia, código vazio e só espaços) e `test_UsuarioSemAutorizacaoNoServicoDeUsuariosNaoConcluiOLogin`, com HTTP 401 e nenhum token emitido;
  - critério 6: `test_PermissoesRespondemEmAuthMePermissions` e `test_MePermissionsForaDeAuthRetorna404`, para `/api/v1/me/permissions` e `/me/permissions`;
  - critério 7: `test_MeComAccessTokenExpiradoRetorna401`;
  - critério 8: `test_RolesDoLoginEDoMeCoincidemComOsDoAccessToken` e `test_MeLeRolesDoTokenSemConsultarPerfisAPorRequisicao`.

  Em 2026-10-19, na composição local com o ponto de entrada da TASK-INFRA-018 e o Serviço de Usuários real, `POST /api/v1/auth/login` devolveu `user.roles` igual à claim `roles` do access token, `GET /api/v1/auth/me` devolveu o mesmo objeto, `GET /api/v1/auth/me/permissions` respondeu HTTP 200 e `GET /api/v1/me/permissions`, HTTP 404.

> **Registro — origem do e-mail em `GET /auth/me`.** Nenhum documento aprovado definia de onde vem o e-mail devolvido por `GET /auth/me`: o ADR-005 não inclui `email` entre as claims, e o ADR-025 lista a consulta síncrona ao Serviço de Usuários apenas no login, na renovação e na solicitação de redefinição de senha. Por decisão de Eduardo Kipper em 2026-10-19, o e-mail vem de `getUserIdentity`, a cada consulta e sem cache, com HTTP 503 `SERVICE_UNAVAILABLE` quando o Serviço de Usuários não responde. A revisão correspondente do ADR-025 está proposta neste mesmo pull request e só vale depois de aprovada.

---

**Área:** [Backend](../../00-governanca/areas/area-backend.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
