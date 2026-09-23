---
tipo: task
status: rascunho
identificador: TASK-DOC-025
modulo: autenticacao-e-acessos
area: documentacao
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/autenticacao-e-acessos
---

# TASK-DOC-025 — Corrigir a plataforma de execução no HLD do módulo

## Objetivo

Eliminar a divergência de plataforma entre o HLD geral e o HLD do módulo de Autenticação e Acessos, confirmando ECS com Fargate.

## Contexto

Áreas de Arquitetura e Documentação. A [seção 12 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#12-pendências-para-evolução) registra a divergência: o HLD geral descreve API Gateway e ECS com Fargate, e o HLD do módulo descreve ALB, Nginx e EC2.

Enquanto os dois convivem, o acervo diz duas coisas contraditórias sobre onde o serviço roda, e o [ADR-002](../../../docs/02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md) não pode ser aprovado sem que a contradição desapareça.

A decisão está tomada: **vale ECS com Fargate**. A descrição do HLD do módulo é legada e foi superada.

## Escopo

No [HLD do módulo de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md):

- substituir a descrição de ALB, Nginx e EC2 pela plataforma do ADR-002;
- revisar as seções que derivam dessa descrição, como implantação, escala e entrada de tráfego;
- registrar que a descrição anterior era legada, sem apagar o histórico.

No [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md):

- remover a divergência da lista da seção 12;
- revisar a menção aos clientes previstos, citada na mesma pendência.

## Fora do escopo

- Aprovação do ADR-002, que é ato humano;
- correções decorrentes dos demais ADRs, tratadas nas `TASK-DOC-019` a `TASK-DOC-021` e `TASK-DOC-024`;
- migração do que estiver rodando hoje, que é trabalho de infraestrutura.

## Regras e referências

- [ADR-002 — Execução dos microsserviços no ECS com Fargate](../../../docs/02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md);
- [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md), ainda em elaboração;
- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md), seções 5.2, 8.1 e 12;
- [Guia para agentes de IA, seção 4](../../../docs/00-governanca/guia-para-agentes-de-ia.md#4-fonte-de-verdade-e-precedência).

## Entregáveis

HLD do módulo e HLD geral atualizados, em `rascunhos/`, espelhando o caminho de destino.

## Critérios de aceite

- [ ] O HLD do módulo descreve ECS com Fargate como plataforma de execução.
- [ ] Nenhuma seção do HLD do módulo cita Nginx ou EC2 como arquitetura vigente.
- [ ] A seção 12 do HLD geral não lista mais a divergência de plataforma.
- [ ] A menção aos clientes previstos na mesma pendência foi revisada.
- [ ] Uma busca por "EC2" no acervo não retorna ocorrência que descreva a arquitetura vigente do SURA.
- [ ] O histórico da descrição anterior permanece registrado, sem reescrita silenciosa.

## Pendências

Nenhuma.

---

**Área:** [Documentação](../../../docs/00-governanca/areas/area-documentacao.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
