---
tipo: task
status: rascunho
identificador: TASK-INFRA-004
area: infraestrutura
atualizado_em: 2026-09-25
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/infraestrutura
---

# TASK-INFRA-004 — Estruturar a infraestrutura em Terraform

## Objetivo

Estabelecer a base de Terraform do SURA — estado remoto, organização por ambiente e fluxo de revisão do plano — antes de qualquer recurso ser provisionado.

## Contexto

Área de Infraestrutura. O [ADR-024](../../../docs/02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md) escolhe Terraform e o [ADR-004](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md) exige infraestrutura reproduzível por código.

Esta task depende da [TASK-INFRA-005](task-infra-005-contratar-a-aws-e-configurar-as-contas.md), que contrata a AWS e cria as contas onde o estado remoto vive.

Esta task vem **antes** das demais tasks que provisionam recursos na AWS. A [TASK-INFRA-001](task-infra-001-arquivar-auditoria-em-s3-com-object-lock.md) contém uma operação irreversível — o Object Lock em modo *compliance* — e exige validar em não produção antes de criar o bucket de produção. Essa validação só é confiável se o ambiente for reproduzível.

## Escopo

- Estado remoto em bucket S3 com bloqueio de concorrência, um por conta;
- estado versionado, criptografado e com acesso restrito;
- um conjunto de configuração por ambiente: desenvolvimento, homologação e produção;
- módulos compartilhados entre ambientes, com valores distintos por ambiente;
- fluxo de revisão do plano antes de aplicar, integrado ao processo de entrega;
- documentação de como executar plano e aplicação em cada ambiente.

## Fora do escopo

- Provisionamento dos recursos em si, tratado nas `TASK-INFRA-001` e `TASK-INFRA-002`;
- ambiente de desenvolvimento local, que pelo [ADR-022](../../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md) não é provisionado por Terraform;
- pipeline completo de CI/CD.

## Regras e referências

- [ADR-024 — Infraestrutura como código com Terraform](../../../docs/02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md);
- [ADR-004 — Isolamento dos ambientes AWS](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md);
- [ADR-002 — Execução dos microsserviços no ECS com Fargate](../../../docs/02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md), quanto ao recurso irreversível;
- [HLD geral do SURA, seção 8](../../../docs/02-arquitetura/hld/hld-geral-sura.md#8-arquitetura-de-implantação).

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

---

**Área:** [Infraestrutura](../../../docs/00-governanca/areas/area-infraestrutura.md)
