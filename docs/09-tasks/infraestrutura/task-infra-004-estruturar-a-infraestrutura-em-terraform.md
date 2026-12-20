---
tipo: task
status: aprovado
identificador: TASK-INFRA-004
area: infraestrutura
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
---

# TASK-INFRA-004 — Estruturar a infraestrutura em Terraform

## Objetivo

Estabelecer a base de Terraform do SURA — estado remoto, organização por ambiente e fluxo de revisão do plano — antes de qualquer recurso ser provisionado.

## Contexto

Área de Infraestrutura. O [ADR-024](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md) escolhe Terraform e o [ADR-004](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md) exige infraestrutura reproduzível por código.

Esta task depende da [TASK-INFRA-005](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md), que contrata o provedor de nuvem e cria as contas onde o estado remoto vive.

Esta task vem **antes** das demais tasks que provisionam recursos na nuvem. A [TASK-INFRA-001](task-infra-001-arquivar-auditoria-com-retencao-imutavel.md) contém uma operação irreversível — a retenção imutável (WORM) — e exige validar em não produção antes de criar o bucket de produção. Essa validação só é confiável se o ambiente for reproduzível.

## Escopo

- Estado remoto em bucket privado com bloqueio de concorrência, um por conta;
- estado versionado, criptografado e com acesso restrito;
- um conjunto de configuração por ambiente: desenvolvimento, homologação e produção;
- módulos compartilhados entre ambientes, com valores distintos por ambiente;
- fluxo de revisão do plano antes de aplicar, integrado ao processo de entrega;
- documentação de como executar plano e aplicação em cada ambiente.

## Fora do escopo

- Provisionamento dos recursos em si, tratado nas `TASK-INFRA-001` e `TASK-INFRA-002`;
- ambiente de desenvolvimento local, que pelo [ADR-022](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md) não é provisionado por Terraform;
- pipeline completo de CI/CD.

## Regras e referências

- [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md);
- [ADR-004 — Isolamento dos ambientes na nuvem](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-002 — Execução dos microsserviços em contêineres gerenciados](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md);
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md), quanto ao recurso irreversível;
- [HLD geral do SURA, seção 8](../../02-arquitetura/hld/hld-geral-sura.md#8-arquitetura-de-implantação).

## Dependências

Bloqueada por:

- [TASK-INFRA-005 — Contratar o provedor de nuvem e configurar as contas do SURA](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md), onde o estado remoto vive;
- [TASK-INFRA-013 — Definir e contratar a plataforma de repositórios e CI/CD](task-infra-013-definir-repositorio-e-ci-cd.md), onde o fluxo de revisão do plano é integrado ao processo de entrega.

Desbloqueia:

- [TASK-INFRA-001](task-infra-001-arquivar-auditoria-com-retencao-imutavel.md), [TASK-INFRA-002](task-infra-002-provisionar-redis-gerenciado.md), [TASK-INFRA-008](task-infra-008-provisionar-a-rede-dos-ambientes.md), [TASK-INFRA-009](task-infra-009-provisionar-gateway-de-api-e-waf.md) e [TASK-INFRA-010](task-infra-010-provisionar-buckets-de-arquivos.md), que provisionam recursos por código.

## Requisitos técnicos

- O estado de produção vive na conta de produção, e o de não produção na conta de não produção;
- nenhum recurso de produção é criado ou alterado pelo console;
- o plano é revisado antes de aplicar, e destruição em produção exige confirmação explícita;
- recursos irreversíveis são aplicados primeiro em não produção, com prazo curto;
- o estado pode conter valores sensíveis e é tratado como ativo crítico.

## Critérios de aceite

- [ ] Existe um bucket de estado por conta, com versionamento, criptografia e bloqueio de concorrência.
- [ ] O estado de produção não é acessível a partir da conta de não produção.
- [ ] Existe um conjunto de configuração por ambiente, compartilhando módulos e variando apenas valores.
- [ ] Aplicar a configuração de desenvolvimento não altera recurso de outro ambiente.
- [ ] O plano é gerado e revisado antes da aplicação, com registro do que foi revisado.
- [ ] Uma destruição de recurso de produção não é aplicada sem confirmação explícita.
- [ ] A execução está documentada a ponto de outra pessoa reproduzir um ambiente do zero.
- [ ] Nenhum valor sensível é versionado no repositório.

## Pendências

Nenhuma.
