---
tipo: adr
status: em-revisao
identificador: ADR-013
decisao: proposto
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-09-22
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# ADR-013 — Identidade e papéis na autenticação

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-22 |
| Decisores | Tech Lead, produto, backend e frontend |

## Contexto

O login atual retorna identificador e e-mail, enquanto `/auth/me` retorna identificador e papéis. O frontend precisa de um modelo previsível e já reconhece `admin`, `hr`, `manager` e `employee`.

## Decisão

`POST /auth/login` e `GET /auth/me` retornarão o mesmo objeto de usuário com `id`, `email` e `roles`. Os códigos de papel serão estáveis e em minúsculas. `roles` sempre será uma lista.

O vocabulário cobre os perfis avaliados pela [matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md):

| Perfil na matriz | Código |
|---|---|
| Recursos Humanos | `hr` |
| Administrador | `admin` |
| Gestor | `manager` |
| Usuário | `employee` |
| Suporte | `support` |
| Coordenação | `coordination` |
| Direção | `direction` |

O ator "Sistema" da matriz representa ação automática, não é perfil humano e não recebe código.

### Itens ainda não decididos

> **PENDENTE:** aprovar a decisão proposta acima. O [ADR-007](ADR-007-modelo-de-autorizacao.md) mantém pendentes o modelo de autorização, o módulo proprietário dos perfis e os dados de autorização incluídos no access token; enquanto essa decisão não existir, `roles` não deve ser tratado como contrato.

A colisão de vocabulário com o catálogo de cargos foi resolvida pelo [ADR-020](ADR-020-catalogo-cargos-rota-propria.md): o termo `role` fica reservado ao papel de autorização em todo o SURA, e o catálogo de cargos passa a usar `jobTitle`. A entidade `Role` da [seção 4 do HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md#4-dados-em-alto-nível) mantém o significado de papel de autorização.

> **PENDENTE:** definir se `roles` é lido do access token ou consultado a cada requisição e qual o comportamento quando os papéis mudarem durante a sessão, conforme as pendências do ADR-007 e do [ADR-005](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md).

> **PENDENTE:** confirmar que `support`, `coordination` e `direction` são papéis de autorização, e não cargos. Os quatro primeiros códigos vieram do frontend; os três últimos foram acrescentados a partir da matriz de permissões, que segue em elaboração.

> **PENDENTE:** registrar a relação entre o vocabulário e `RN-AUTH-12`, que exige ao menos um perfil válido por usuário.

> **PENDENTE:** registrar `GET /auth/me` na [seção 7 do HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md#7-interfaces) e definir a raiz do recurso do usuário autenticado em conjunto com o [ADR-019](ADR-019-respostas-autorizacao.md), que utiliza `/me/permissions`.

## Consequências

### Positivas

- Evita modelos diferentes para o usuário autenticado;
- remove normalização de caixa no frontend;
- facilita cache e restauração de sessão.

### Negativas e riscos

- Exige alterar claims, schemas e testes atuais;
- novos papéis precisarão de governança de vocabulário.

## Alternativas consideradas

- **Preservar respostas diferentes:** rejeitada pela complexidade no consumidor;
- **Papéis livres em maiúsculas:** rejeitada por não oferecer vocabulário estável.

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), esquema `User` (contrato de API do SURA 1.0.0, seções 2.5 e 4.1);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md);
- [ADR-020 — Catálogo de cargos em rota própria](ADR-020-catalogo-cargos-rota-propria.md);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-12`.

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
