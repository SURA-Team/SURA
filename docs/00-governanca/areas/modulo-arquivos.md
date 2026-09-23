---
tipo: indice
aliases:
  - Módulo — Arquivos
  - Mapa de Arquivos
status: em-revisao
modulo: arquivos
area: governanca
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/em-revisao
  - area/governanca
  - modulo/arquivos
---

# Módulo — Arquivos

Reúne todos os documentos do módulo de Arquivos, responsável por metadados, autorização, envio, consulta e ciclo de vida dos arquivos armazenados.

Este mapa nasce quase vazio: o módulo ainda **não possui documentação própria**. O que existe são decisões arquiteturais que definem seu comportamento e uma task que decorre delas.

Busca sempre atualizada: `tag:#modulo/arquivos`

## Situação

> **PENDENTE:** o módulo não possui Overview (`README.md`), HLD do módulo, requisitos funcionais, regras de negócio nem contrato OpenAPI. As rotas concretas do serviço ainda não existem em lugar nenhum do acervo.

## Decisões que definem este módulo

| ADR | O que define |
| --- | --- |
| [ADR-003 — Armazenamento de arquivos no Amazon S3](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md) | Buckets privados, URLs assinadas, criptografia e responsabilidade pela autorização |
| [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) | Envio em duas etapas, tipos e tamanho aceitos, conversão de HEIC, validade da URL de leitura e limpeza de órfãos |
| [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) | Propriedade exclusiva dos metadados e vínculos |
| [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) | Quarentena, validação do conteúdo real, reprocessamento da imagem e varredura antes da liberação |

Decisões transversais que o módulo aplicará: [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) e [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Tasks

| Task | Entrega | Situação |
| --- | --- | --- |
| [TASK-ARQ-001 — Envio e ciclo de vida no Serviço de Arquivos](../../09-tasks/backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md) | Envio em duas etapas, conversão de HEIC, URLs assinadas e limpeza de órfãos | `rascunho` |

A `TASK-ARQ-001` inaugura o prefixo `ARQ` e registra como pendência a ausência de contrato do módulo.

## O que ainda não foi decidido

> **PENDENTE:** tipos, tamanhos e retenção dos demais usos de arquivo no SURA. O ADR-015 define apenas o caso da foto de propriedade, e o ADR-023 remete a validação de cada tipo novo ao momento em que ele existir.

## Experiência do usuário

- [Sitemap de gestão de cadastros, acessos e arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), que cobre este módulo junto com Estrutura Organizacional e Usuários

## Arquitetura de referência

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 5.3 e 6.2

## Mapas vizinhos

- [Módulo — Estrutura Organizacional](modulo-estrutura-organizacional.md), primeiro consumidor do serviço
- [Módulo — Usuários](modulo-usuarios.md)
- [Mapa das áreas](README.md)
