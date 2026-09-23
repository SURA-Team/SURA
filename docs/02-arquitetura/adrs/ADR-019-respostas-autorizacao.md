---
tipo: adr
status: em-revisao
identificador: ADR-019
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

# ADR-019 — Respostas e erros de autorização

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-22 |
| Decisores | Tech Lead, backend e frontend |

## Contexto

O contrato proposto possuía códigos de proibição específicos por operação e uma lista direta em `/me/permissions`. Isso amplia o vocabulário de erros e diverge do envelope comum.

## Decisão

`GET /me/permissions` retornará o envelope padrão com `data.permissions`. Falta de permissão retornará HTTP 403, código `FORBIDDEN` e `details.requiredPermission`. A autorização sempre será validada no servidor.

Cada item de `data.permissions` é um objeto com `code` e `scope` opcional, e não um código simples: a [matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) distingue permissão irrestrita de permissão condicional a escopo, conforme o [ADR-007](ADR-007-modelo-de-autorizacao.md).

### Itens ainda não decididos

> **PENDENTE:** aprovar a decisão proposta acima.

> **PENDENTE:** definir o vocabulário de `scope`, ainda não fechado pelo ADR-007 nem pela matriz de permissões.

> **PENDENTE:** definir a raiz do recurso do usuário autenticado. O [ADR-013](ADR-013-identidade-e-papeis-na-autenticacao.md) utiliza `/auth/me` e este ADR utiliza `/me/permissions`.

> **PENDENTE:** definir a distinção entre HTTP 401 e HTTP 403 e sua relação com `RN-AUTH-29`, que exige separar falha de autenticação de falta de autorização na auditoria.

> **PENDENTE:** avaliar o risco de expor `details.requiredPermission` a chamadores não autorizados e definir se o vocabulário de permissões pode ser público.

> **PENDENTE:** definir o catálogo de códigos de erro do envelope, incluindo o código das falhas de validação do [ADR-011](ADR-011-validacao-http-400-segura-e-estrita.md).

## Consequências

### Positivas

- Reduz códigos redundantes;
- permite tratamento genérico no cliente;
- informa de forma estável qual permissão bloqueou a operação.

### Negativas e riscos

- Consumidores que esperam códigos específicos precisam ser alterados;
- a permissão exigida passa a fazer parte do contrato público.

## Alternativas consideradas

- **Código por operação:** rejeitada pelo crescimento desnecessário do catálogo;
- **403 sem detalhes:** rejeitada por dificultar diagnóstico e UX.

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `getCurrentUserPermissions`, e [convenções de erro](../../04-contratos/openapi/README.md) (contrato de API do SURA 1.0.0, seções 2.5 e 5);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-013 — Identidade e papéis na autenticação](ADR-013-identidade-e-papeis-na-autenticacao.md);
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), `RF-AUTH-09` e `RF-AUTH-21`;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-13` e `RN-AUTH-29`.

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
