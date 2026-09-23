---
tipo: indice
status: em-revisao
area: infraestrutura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/em-revisao
  - area/infraestrutura
---

# Área — Infraestrutura

Reúne as tasks de ambientes, entrega, monitoramento e operação.

Busca sempre atualizada: `tag:#area/infraestrutura`

## Tasks

| Task | Entrega | Situação |
| --- | --- | --- |
| [TASK-INFRA-001 — Arquivar a auditoria no S3 com Object Lock](../../09-tasks/infraestrutura/task-infra-001-arquivar-auditoria-em-s3-com-object-lock.md) | Buckets de auditoria, imutabilidade e rotina de exportação | `rascunho` |
| [TASK-INFRA-002 — Provisionar o ElastiCache Serverless por ambiente](../../09-tasks/infraestrutura/task-infra-002-provisionar-elasticache-serverless.md) | Redis gerenciado, isolado por ambiente e monitorado | `rascunho` |
| [TASK-INFRA-003 — Compor o ambiente de desenvolvimento local](../../09-tasks/infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md) | Contêineres locais, mocks com Prism e falhas com Toxiproxy | `rascunho` |
| [TASK-INFRA-004 — Estruturar a infraestrutura em Terraform](../../09-tasks/infraestrutura/task-infra-004-estruturar-a-infraestrutura-em-terraform.md) | Estado remoto, organização por ambiente e revisão do plano | `rascunho` |

A `TASK-INFRA-004` vem **antes** das demais: sem infraestrutura reproduzível, a validação prévia exigida pela `TASK-INFRA-001` não é confiável.

As Tasks estão em elaboração em `rascunhos/` e não valem como requisito até validação humana. O prefixo `INFRA` foi inaugurado pela `TASK-INFRA-001`.

## O que a infraestrutura precisa saber

A `TASK-INFRA-001` contém uma operação **irreversível**: o Object Lock em modo *compliance* do [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) só pode ser habilitado na criação do bucket e impede a exclusão de objetos antes do prazo, inclusive pela conta raiz. Um prazo configurado errado não tem correção.

A `TASK-INFRA-002` provisiona um componente que, pelo modo *fail closed* do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e do [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md), interrompe o login e toda operação autorizada do SURA quando indisponível.

## Decisões que governam esta área

| ADR | Efeito |
| --- | --- |
| [ADR-002 — Execução dos microsserviços no ECS com Fargate](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md) | Plataforma de execução dos serviços |
| [ADR-003 — Armazenamento de arquivos no Amazon S3](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md) | Armazenamento de objetos |
| [ADR-004 — Isolamento dos ambientes AWS](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md) | Separação entre contas e ambientes |
| [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) | Retenção, arquivamento e imutabilidade |
| [ADR-009 — Redis para limite de requisições e cache](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) | Serviço, topologia e isolamento do Redis |
| [ADR-022 — Ambiente de desenvolvimento local](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md) | Dependências em contêiner na máquina, sem credencial da AWS |
| [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md) | Ferramenta, estado remoto e regras para recursos irreversíveis |

## Onde estão as fontes

- Decisões técnicas: [Área — Arquitetura](area-arquitetura.md)
- Arquitetura de implantação: [HLD geral do SURA, seção 8](../../02-arquitetura/hld/hld-geral-sura.md#8-arquitetura-de-implantação)
- Índice completo das tasks: [Tasks do SURA](../../09-tasks/README.md)
- [Mapa das áreas](README.md)

## Pendências

> **PENDENTE:** o HLD geral registra como evolução a definição de infraestrutura como código e da estratégia completa de CI/CD, das quais as duas tasks desta área dependem para serem reproduzíveis.
