---
tipo: task
status: aprovado
identificador: TASK-INFRA-008
area: infraestrutura
atualizado_em: 2026-09-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-29
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
---

# TASK-INFRA-008 — Provisionar a rede dos ambientes AWS

## Objetivo

Provisionar, por código, a rede de cada ambiente AWS do SURA: VPC própria, sub-redes privadas para serviços, bancos e cache, e componentes públicos limitados à borda.

## Contexto

Área de Infraestrutura. A [seção 8.1 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#81-organização-na-aws) define "componentes públicos limitados à borda; microsserviços e bancos em sub-redes privadas", e o [ADR-004](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md) exige VPCs separadas por ambiente. O [ADR-002](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md) coloca os serviços ECS em sub-redes privadas.

Nenhuma task provisiona essa rede. A [TASK-INFRA-002](task-infra-002-provisionar-elasticache-serverless.md) restringe o Redis "às sub-redes privadas onde executam as tarefas do ECS", e a [TASK-INFRA-009](task-infra-009-provisionar-api-gateway-e-waf.md) precisa de rede privada para a integração do API Gateway.

## Escopo

- Uma VPC por ambiente: desenvolvimento, homologação e produção;
- sub-redes privadas em mais de uma zona de disponibilidade, para serviços, bancos e cache;
- sub-redes públicas apenas para o que for borda;
- saída controlada das sub-redes privadas para os serviços AWS de que os microsserviços dependem;
- registro de fluxo da VPC para investigação.

## Fora do escopo

- Estado remoto e organização do Terraform, tratados na [TASK-INFRA-004](task-infra-004-estruturar-a-infraestrutura-em-terraform.md);
- API Gateway e WAF, tratados na TASK-INFRA-009;
- RDS, ECS, ElastiCache e demais recursos que usam a rede.

## Regras e referências

- [ADR-004 — Isolamento dos ambientes AWS](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md);
- [ADR-002 — Execução dos microsserviços no ECS com Fargate](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md);
- [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md);
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 8.1 e 10.

## Dependências

Bloqueada por:

- [TASK-INFRA-005 — Contratar a AWS e configurar as contas do SURA](task-infra-005-contratar-a-aws-e-configurar-as-contas.md);
- [TASK-INFRA-004 — Estruturar a infraestrutura em Terraform](task-infra-004-estruturar-a-infraestrutura-em-terraform.md).

Desbloqueia:

- [TASK-INFRA-002 — Provisionar o ElastiCache Serverless por ambiente](task-infra-002-provisionar-elasticache-serverless.md);
- [TASK-INFRA-009 — Provisionar o API Gateway e o WAF por ambiente](task-infra-009-provisionar-api-gateway-e-waf.md).

## Requisitos técnicos

- A VPC de produção fica na conta de produção; as de desenvolvimento e homologação ficam na conta de não produção, separadas entre si;
- VPCs de ambientes distintos não têm rota entre si;
- as sub-redes privadas estão em pelo menos duas zonas de disponibilidade, conforme a seção 10 do HLD geral;
- a infraestrutura é reproduzível por código, conforme o ADR-024.

## Critérios de aceite

- [ ] Existe uma VPC por ambiente, e a de produção está na conta de produção.
- [ ] Não há rota entre VPCs de ambientes distintos, verificado por teste de conectividade.
- [ ] Cada VPC tem sub-redes privadas em pelo menos duas zonas de disponibilidade.
- [ ] Um recurso em sub-rede privada não recebe endereço público.
- [ ] O registro de fluxo da VPC está ativo em cada ambiente.
- [ ] A rede está descrita em código e reproduz o ambiente do zero.

## Pendências

> **PENDENTE:** definir a faixa de endereços de cada VPC e a forma de saída das sub-redes privadas (NAT ou endpoints de VPC). Nenhum documento aprovado define esses valores, que afetam custo e integração futura com a rede da Rede Andrade.
