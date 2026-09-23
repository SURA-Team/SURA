---
tipo: indice
aliases:
  - Módulo — Usuários
  - Mapa de Usuários
status: em-revisao
modulo: usuarios
area: governanca
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/em-revisao
  - area/governanca
  - modulo/usuarios
---

# Módulo — Usuários

Reúne todos os documentos do módulo de Usuários, incluindo os que vivem fora de `docs/03-modulos/`.

Este mapa nasce quase vazio: o módulo ainda **não possui documentação própria**. O que existe hoje são decisões arquiteturais tomadas em outros módulos que atribuem responsabilidades a este, e uma task que depende dele.

Busca sempre atualizada: `tag:#modulo/usuarios`

## Situação

> **PENDENTE:** o módulo não possui Overview (`README.md`), HLD do módulo, requisitos funcionais, regras de negócio, casos de uso, matriz de permissões nem contrato OpenAPI. Enquanto isso, os limites do módulo estão definidos apenas por decisões tomadas fora dele.

## Decisões que atribuem responsabilidade a este módulo

| ADR | O que atribui |
| --- | --- |
| [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) | Movimentação e inativação de colaboradores, por `POST /users/{id}/transfer` e `POST /users/{id}/inactivate`; consulta de vínculos e contagens por Estrutura Organizacional |
| [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) | Propriedade exclusiva dos dados de usuário |
| [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) | Papéis e permissões pertencem a Estrutura Organizacional, e não a este módulo |
| [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) | A inativação do usuário revoga imediatamente suas sessões e refresh tokens |

Decisões transversais que o módulo aplicará: [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) e [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Tasks que dependem deste módulo

| Task | Dependência |
| --- | --- |
| [TASK-AUTH-018 — Resolver permissões em Estrutura Organizacional com cache e fail closed](../../09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) | Não se aplica a este módulo, mas ilustra o padrão: uma task bloqueada por contrato inexistente |

> **PENDENTE:** nenhuma Task do módulo de Usuários está registrada em [Tasks do SURA](../../09-tasks/README.md). As rotas atribuídas pelo ADR-016 ainda não têm task de implementação, porque o módulo não tem contrato.

## Experiência do usuário

- [Sitemap de gestão de cadastros, acessos e arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), que cobre este módulo junto com Estrutura Organizacional e Arquivos

## Arquitetura de referência

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seção 5.3
- [Modelo de Dados Conceitual Inicial](../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md)

## Mapas vizinhos

- [Módulo — Estrutura Organizacional](modulo-estrutura-organizacional.md), que consulta os vínculos mantidos por este módulo
- [Módulo — Autenticação e Acessos](modulo-autenticacao-e-acessos.md), cujas sessões são revogadas pela inativação
- [Mapa das áreas](README.md)
