---
tipo: indice
status: em-revisao
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/em-revisao
  - area/arquitetura
---

# Área — Arquitetura

Reúne as decisões arquiteturais, os desenhos de alto nível, os requisitos não funcionais e os diagramas do SURA.

Busca sempre atualizada: `tag:#area/arquitetura`

## Decisões arquiteturais

Todas as decisões estão com situação `Proposto`. Nenhuma foi aceita formalmente.

| ADR | Assunto |
| --- | --- |
| [ADR-001](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) | Persistência por microsserviço |
| [ADR-002](../../../rascunhos/02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md) | Execução dos microsserviços no ECS com Fargate |
| [ADR-003](../../../rascunhos/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md) | Armazenamento de arquivos no Amazon S3 |
| [ADR-004](../../../rascunhos/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md) | Isolamento dos ambientes AWS |
| [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) | Ciclo de vida dos tokens e sessões |
| [ADR-006](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) | Proteção e armazenamento de senhas |
| [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) | Modelo de autorização |
| [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) | Retenção e integridade da auditoria |
| [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) | Redis para limite de requisições e cache |
| [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) | camelCase nos contratos públicos |
| [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) | Validação HTTP 400 segura e estrita |
| [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) | Versionamento público em `/api/v1` |
| [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) | Identidade e papéis na autenticação |
| [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) | Recuperação de senha com código de seis dígitos |
| [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) | Fotos pelo Serviço de Arquivos |
| [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) | Mutações de colaboradores no Serviço de Usuários |
| [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) | Presença multivalorada e vínculo atômico de setores |
| [ADR-018](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) | Exportação CSV direta e localizada |
| [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) | Respostas e erros de autorização |
| [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) | Catálogo de cargos em rota própria |

## Desenho de alto nível

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md)
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md)

O HLD de um módulo fica na pasta do módulo, mas pertence a esta área. Quem o agrupa com os demais documentos do módulo é a sub-área, em [Módulo — Autenticação e Acessos](modulo-autenticacao-e-acessos.md).

## Requisitos não funcionais

- [Requisitos não funcionais de Autenticação e Acessos](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md)

## Diagramas e referências

- [Modelo de Dados Conceitual Inicial](../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md)

## Por módulo

As decisões acima que pertencem a um módulo específico aparecem agrupadas no mapa do módulo:

- [Módulo — Autenticação e Acessos](modulo-autenticacao-e-acessos.md): `ADR-005`, `ADR-006`, `ADR-007`, `ADR-013`, `ADR-014` e `ADR-019`
- [Módulo — Estrutura Organizacional](modulo-estrutura-organizacional.md): `ADR-015`, `ADR-016`, `ADR-017`, `ADR-018` e `ADR-020`

Os demais ADRs valem para todo o SURA e não pertencem a nenhuma sub-área.

## Áreas vizinhas

- [Área — Contratos](area-contratos.md), que materializa as decisões em interfaces
- [Área — Backend](area-backend.md), que as executa
- [Mapa das áreas](README.md)

## Pendências

> **PENDENTE:** levar os ADRs à decisão. Enquanto todos permanecerem `Proposto`, esta área não sustenta nenhuma decisão firme.
