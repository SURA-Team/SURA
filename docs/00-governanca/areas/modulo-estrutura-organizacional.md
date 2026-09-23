---
tipo: indice
aliases:
  - Módulo — Estrutura Organizacional
  - Mapa de Estrutura Organizacional
status: em-revisao
modulo: estrutura-organizacional
area: governanca
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/em-revisao
  - area/governanca
  - modulo/estrutura-organizacional
---

# Módulo — Estrutura Organizacional

Reúne todos os documentos do módulo, incluindo os que vivem fora de `docs/03-modulos/`: decisões arquiteturais, contratos e experiência do usuário.

Este mapa diz **onde está cada coisa**. O que o módulo é, quais são seus limites, conceitos e integrações ainda não está registrado: o módulo não possui Overview.

Busca sempre atualizada: `tag:#modulo/estrutura-organizacional`

## Por onde começar

| Se você precisa | Abra |
| --- | --- |
| Conhecer as regras do módulo | [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) |
| Entender quem faz o quê | [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) |
| Ver as operações esperadas | [Casos de uso de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/casos-de-uso.md) |
| Integrar um cliente | [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) |

## Documentos do módulo

| Documento | Para que serve | Quando consultar |
| --- | --- | --- |
| [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) | Condições e invariáveis de propriedades, setores, cargos e vínculos | Ao implementar comportamento condicionado por regra |
| [Casos de uso de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/casos-de-uso.md) | Operações esperadas e seus atores | Ao desenhar ou revisar uma operação |
| [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) | Quem pode executar cada ação e em que escopo | Ao definir autorização de uma rota |

> **PENDENTE:** o módulo não possui Overview (`README.md`), HLD do módulo, requisitos funcionais nem Feature Specs, embora já tenha regras, casos de uso, matriz de permissões e contrato publicado.

## Decisões arquiteturais

Decisões tomadas para este módulo. Todas estão com situação `Proposto`: nenhuma foi aceita formalmente.

| ADR | Assunto |
| --- | --- |
| [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) | Origem e resolução das fotos exibidas pelo módulo |
| [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) | Divisão de responsabilidade sobre movimentação e inativação |
| [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) | Presença do setor e vínculo com propriedades |
| [ADR-018 — Exportação CSV direta e localizada](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) | Formato e entrega da exportação |
| [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) | Propriedade e exposição do catálogo de cargos |

Decisões transversais do SURA que este módulo aplica:

| ADR | Efeito sobre o módulo |
| --- | --- |
| [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) | Propriedade dos dados do serviço |
| [ADR-010 — camelCase nos contratos públicos](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) | Convenção de nomes dos campos expostos |
| [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) | Tratamento de erros de validação |
| [ADR-012 — Versionamento público em `/api/v1`](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) | Prefixo das rotas públicas |
| [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) | Respostas de falta de autorização nas rotas do módulo |

## Contratos

- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml)
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md)

## Experiência do usuário

- [Fluxos principais do usuário de Estrutura Organizacional](../../05-experiencia-do-usuario/userflows/fluxos-principais-do-usuario-estrutura-organizacional.md)
- [Sitemap de gestão de cadastros, acessos e arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), que cobre este módulo junto com Usuários e Arquivos

## Tasks

> **PENDENTE:** nenhuma Task do módulo está registrada em [Tasks do SURA](../../09-tasks/README.md).

## Arquitetura de referência

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md)
- [Modelo de Dados Conceitual Inicial](../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md)

## Mapas vizinhos

- [Módulo — Autenticação e Acessos](modulo-autenticacao-e-acessos.md), que autoriza as operações deste módulo
- [Área — Produto](area-produto.md), [Área — Arquitetura](area-arquitetura.md) e [Área — Contratos](area-contratos.md)
- [Mapa das áreas](README.md)
