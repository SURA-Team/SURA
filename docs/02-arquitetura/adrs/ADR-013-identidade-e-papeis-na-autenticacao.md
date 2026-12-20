---
tipo: adr
status: aprovado
identificador: ADR-013
decisao: aceito
modulo:
  - autenticacao-e-acessos
  - usuarios
area: arquitetura
atualizado_em: 2026-11-26
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/autenticacao-e-acessos
  - modulo/usuarios
  - area/arquitetura
---

# ADR-013 — Identidade e papéis na autenticação

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-10-02 |
| Decisores | Tech Lead |
| Revisão | Substitui a versão aceita em 2026-09-23 quanto ao vocabulário de papéis |

## Contexto

O login retornava identificador e e-mail, enquanto `GET /auth/me` retornava identificador e papéis. O aplicativo precisa de um modelo previsível do usuário autenticado e já reconhece `admin`, `hr`, `manager` e `employee`.

A versão de 2026-09-23 deste ADR fixou uma enumeração fechada de sete códigos de papel. Em 2026-10-02, a revisão do [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md) tornou o Serviço de Usuários, por meio do braço de Perfis e Permissões, proprietário dos perfis de acesso, e decidiu que perfis são cadastráveis, sem quantidade limitada. Uma enumeração fechada no contrato impediria esse cadastro.

O [ADR-005](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) define que o access token carrega `roles` e que mudanças de papel passam a valer na renovação do token.

## Decisão

### Objeto do usuário autenticado

`POST /auth/login` e `GET /auth/me` retornam o **mesmo** objeto `User`, com `id`, `email` e `roles`.

`roles` é sempre uma lista, nunca nula e nunca vazia: `RN-AUTH-12` exige que todo usuário tenha ao menos um perfil válido, e um usuário sem papel não consegue autenticar.

### Raiz do recurso

O usuário autenticado vive sob `/auth/me`:

| Recurso | Caminho |
|---|---|
| Identidade | `GET /auth/me` |
| Permissões | `GET /auth/me/permissions` |

Sob o prefixo do [ADR-012](ADR-012-versionamento-publico-api-v1.md), os caminhos completos são `/api/v1/auth/me` e `/api/v1/auth/me/permissions`.

### Vocabulário de papéis

`roles` contém os **códigos dos perfis** do usuário, em **lista aberta**:

- cada perfil cadastrado no Serviço de Usuários tem um código estável, em minúsculas, que é o valor levado em `roles`;
- criar um perfil é operação de cadastro, conforme o ADR-007, e não exige alteração de contrato nem novo ADR;
- o perfil `admin`, com código `admin`, existe desde a instalação do Serviço de Usuários, sem depender de cadastro;
- o contrato não enumera os valores possíveis de `roles`, e o aplicativo não trata um código desconhecido como erro.

Os perfis avaliados pela versão anterior da [matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) — Recursos Humanos, Gestor, Usuário, Suporte, Coordenação e Direção — deixam de ser códigos fixos do contrato e passam a ser perfis a cadastrar, se necessários. A matriz atual descreve as permissões de cada ação, e não perfis (TASK-DOC-051). O ator "Sistema" da matriz representa ação automática, não é perfil humano e não recebe código.

O termo `role` fica reservado ao perfil de autorização em todo o SURA; cargo organizacional usa `jobTitle`, conforme o [ADR-020](ADR-020-catalogo-cargos-rota-propria.md).

### Origem de `roles`

`roles` é lido do access token, onde o ADR-005 o coloca, e não consultado a cada requisição. Uma mudança de papel passa a valer na renovação seguinte, com defasagem máxima de 15 minutos. Permissões, essas sim, são resolvidas a cada requisição.

## Consequências

- O aplicativo passa a ter um único modelo do usuário autenticado, o que simplifica cache e restauração de sessão;
- a normalização de caixa desaparece do cliente, já que os códigos são sempre minúsculos;
- criar um perfil passa a ser operação de cadastro, sem mudança de contrato nem implantação;
- em contrapartida, o aplicativo perde a capacidade de validar `roles` contra uma lista conhecida. A interface deve ser montada a partir de `GET /auth/me/permissions`, e não da comparação com códigos de perfil fixos no cliente, com exceção de `admin`, que é o único código garantido;
- a emissão do token no login depende de obter `roles` no Serviço de Usuários, conforme o ADR-007;
- a defasagem de até 15 minutos vale apenas para papéis. Rebaixamento de permissão tem efeito imediato, e a inativação do usuário revoga sessões na hora;
- `GET /auth/me` precisa ser registrado na [seção 7 do HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md#7-interfaces), onde hoje não consta;
- a entidade `Role` da seção 4 do mesmo HLD mantém o significado de perfil de autorização, mas deixa de ser propriedade da Auth API;
- o esquema `User` do [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), a [FEAT-AUTH-005](../../03-modulos/autenticacao-e-acessos/features/feat-auth-005-identidade-do-usuario-autenticado.md) e a [TASK-AUTH-026](../../09-tasks/backend/task-auth-026-unificar-usuario-autenticado-e-papeis.md), que validam `roles` contra a enumeração fechada, precisam ser revistos.

## Alternativas consideradas

Sobre o objeto:

- **Preservar respostas diferentes para login e `/auth/me`:** rejeitada pela complexidade no consumidor;
- **Papéis livres, em maiúsculas:** rejeitada por não oferecer códigos estáveis nem caixa previsível.

Sobre o vocabulário:

- **Enumeração fechada de sete códigos:** decisão da versão de 2026-09-23, substituída porque impede o cadastro de perfis decidido no ADR-007;
- **Somente os quatro códigos do aplicativo:** rejeitada pelo mesmo motivo;
- **Lista aberta sem nenhum perfil garantido:** rejeitada porque o primeiro acesso ao sistema dependeria de um perfil que ninguém conseguiria cadastrar sem já ter acesso.

Sobre a raiz:

- **`/me` e `/me/permissions`:** rejeitada por exigir definir qual serviço responde por uma raiz sem domínio;
- **`/users/me`:** rejeitada por criar dependência do login em outro serviço;
- **Manter `/auth/me` e `/me/permissions` divergentes:** rejeitada por manter duas raízes para o mesmo sujeito.

Sobre a origem de `roles`:

- **Consultar a cada requisição:** rejeitada por acrescentar consulta a algo que o aplicativo usa apenas para montar a interface;
- **Revogar a sessão a cada mudança de papel:** rejeitada por derrubar quem está trabalhando a cada correção de cadastro.

## Critérios de revisão

Reavaliar a leitura a partir do token se a defasagem de 15 minutos mostrar-se inaceitável para algum perfil específico.

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), esquema `User`;
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-12`;
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md), seções 4 e 7;
- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-012 — Versionamento em /api/v1](ADR-012-versionamento-publico-api-v1.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md);
- [ADR-020 — Catálogo de cargos em rota própria](ADR-020-catalogo-cargos-rota-propria.md).
