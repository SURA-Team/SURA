---
tipo: task
status: aprovado
identificador: TASK-INFRA-008
area: infraestrutura
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
---

# TASK-INFRA-008 — Provisionar a rede dos ambientes na nuvem

## Objetivo

Provisionar, por código, a rede de cada ambiente do SURA na nuvem: rede privada própria, sub-redes privadas para serviços, bancos e cache, e componentes públicos limitados à borda.

## Contexto

Área de Infraestrutura. A [seção 8.1 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#81-organização-na-nuvem) define "componentes públicos limitados à borda; microsserviços e bancos em sub-redes privadas", e o [ADR-004](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md) exige redes privadas separadas por ambiente. O [ADR-002](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md) coloca os serviços em contêineres gerenciados em sub-redes privadas.

Nenhuma task provisiona essa rede. A [TASK-INFRA-002](task-infra-002-provisionar-redis-gerenciado.md) restringe o Redis "às sub-redes privadas onde executam as instâncias dos serviços", e a [TASK-INFRA-009](task-infra-009-provisionar-gateway-de-api-e-waf.md) precisa de rede privada para a integração do gateway de API.

## Escopo

- Uma rede privada por ambiente: desenvolvimento, homologação e produção;
- sub-redes privadas em mais de uma zona de disponibilidade, para serviços, bancos e cache;
- sub-redes públicas apenas para o que for borda;
- saída controlada das sub-redes privadas para os serviços do provedor de nuvem de que os microsserviços dependem;
- registro de fluxo da rede privada para investigação.

## Fora do escopo

- Estado remoto e organização do Terraform, tratados na [TASK-INFRA-004](task-infra-004-estruturar-a-infraestrutura-em-terraform.md);
- Gateway de API e WAF, tratados na TASK-INFRA-009;
- PostgreSQL gerenciado, contêineres gerenciados, Redis gerenciado e demais recursos que usam a rede.

## Regras e referências

- [ADR-004 — Isolamento dos ambientes na nuvem](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-002 — Execução dos microsserviços em contêineres gerenciados](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md);
- [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md);
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 8.1 e 10.

## Dependências

Bloqueada por:

- [TASK-INFRA-005 — Contratar o provedor de nuvem e configurar as contas do SURA](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md);
- [TASK-INFRA-004 — Estruturar a infraestrutura em Terraform](task-infra-004-estruturar-a-infraestrutura-em-terraform.md).

Desbloqueia:

- [TASK-INFRA-002 — Provisionar o Redis gerenciado por ambiente](task-infra-002-provisionar-redis-gerenciado.md);
- [TASK-INFRA-009 — Provisionar o gateway de API e o WAF por ambiente](task-infra-009-provisionar-gateway-de-api-e-waf.md).

## Requisitos técnicos

- A rede privada de produção fica na conta de produção; as de desenvolvimento e homologação ficam na conta de não produção, separadas entre si;
- redes privadas de ambientes distintos não têm rota entre si;
- as sub-redes privadas estão em pelo menos duas zonas de disponibilidade, conforme a seção 10 do HLD geral;
- a infraestrutura é reproduzível por código, conforme o ADR-024.

## Critérios de aceite

- [ ] Existe uma rede privada por ambiente, e a de produção está na conta de produção.
- [ ] Não há rota entre redes privadas de ambientes distintos, verificado por teste de conectividade.
- [ ] Cada rede privada tem sub-redes privadas em pelo menos duas zonas de disponibilidade.
- [ ] Um recurso em sub-rede privada não recebe endereço público.
- [ ] O registro de fluxo da rede privada está ativo em cada ambiente.
- [ ] A rede está descrita em código e reproduz o ambiente do zero.

## Pendências

> **PENDENTE:** definir a faixa de endereços de cada rede privada e a forma de saída das sub-redes privadas (saída de internet da rede privada ou acesso privado aos serviços do provedor). Nenhum documento aprovado define esses valores, que afetam custo e integração futura com a rede da Rede Andrade.
