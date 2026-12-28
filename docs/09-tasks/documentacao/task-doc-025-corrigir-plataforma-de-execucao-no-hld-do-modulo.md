---
tipo: task
status: aprovado
identificador: TASK-DOC-025
execucao: concluida
modulo: autenticacao-e-acessos
area: documentacao
atualizado_em: 2026-12-04
aprovado_por: Henrique Gravi
aprovado_em: 2026-10-03
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
  - area/documentacao
  - modulo/autenticacao-e-acessos
---

# TASK-DOC-025 — Corrigir a plataforma de execução no HLD do módulo

## Objetivo

Eliminar a divergência de plataforma entre o HLD geral e o HLD do módulo de Autenticação e Acessos, confirmando contêineres gerenciados.

## Contexto

Áreas de Arquitetura e Documentação. A [seção 12 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#12-pendências-para-evolução) registra a divergência: o HLD geral descreve gateway de API e contêineres gerenciados, e o HLD do módulo descreve ALB, Nginx e EC2.

Enquanto os dois convivem, o acervo diz duas coisas contraditórias sobre onde o serviço roda, e o [ADR-002](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md) não pode ser aprovado sem que a contradição desapareça.

A decisão está tomada: **valem os contêineres gerenciados**. A descrição do HLD do módulo é legada e foi superada.

## Escopo

No [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md):

- substituir a descrição de ALB, Nginx e EC2 pela plataforma do ADR-002;
- revisar as seções que derivam dessa descrição, como implantação, escala e entrada de tráfego;
- registrar que a descrição anterior era legada, sem apagar o histórico.

No [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md):

- remover a divergência da lista da seção 12;
- revisar a menção aos clientes previstos, citada na mesma pendência.

## Fora do escopo

- Aprovação do ADR-002, que é ato humano;
- correções decorrentes dos demais ADRs, tratadas nas `TASK-DOC-019` a `TASK-DOC-021` e `TASK-DOC-024`;
- migração do que estiver rodando hoje, que é trabalho de infraestrutura.

## Regras e referências

- [ADR-002 — Execução dos microsserviços em contêineres gerenciados](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md);
- [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md);
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 5.2, 8.1 e 12;
- [Guia para agentes de IA, seção 4](../../00-governanca/guia-para-agentes-de-ia.md#4-fonte-de-verdade-e-precedência).

## Entregáveis

HLD do módulo e HLD geral atualizados, em `rascunhos/`, espelhando o caminho de destino.

## Critérios de aceite

- [x] O HLD do módulo descreve contêineres gerenciados como plataforma de execução.
- [x] Nenhuma seção do HLD do módulo cita Nginx ou EC2 como arquitetura vigente.
- [x] A seção 12 do HLD geral não lista mais a divergência de plataforma.
- [x] A menção aos clientes previstos na mesma pendência foi revisada.
- [x] Uma busca por "EC2" no acervo não retorna ocorrência que descreva a arquitetura vigente do SURA.
- [x] O histórico da descrição anterior permanece registrado, sem reescrita silenciosa.

## Registro de conclusão

Concluída em 2026-10-03 por Henrique Gravi, na branch `docs/task-doc-025-plataforma-hld`:

- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md): seção 3.1 com diagrama, componentes e subseção "Plataforma de execução" conforme o ADR-002; a descrição com ALB, Nginx e EC2 ficou registrada como histórico legado; seções 11, 13 e 15 revisadas; a pendência sobre os clientes foi encerrada;
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md): a divergência de plataforma e a menção aos clientes previstos saíram da seção 12. Na revisão do PR #27, Eduardo Kipper confirmou que os clientes do SURA são o aplicativo React Native e o futuro aplicativo desktop;
- [Overview do módulo](../../03-modulos/autenticacao-e-acessos/README.md): a dependência de gateway de API deixou de apontar a divergência como aberta.

Os três documentos estavam aprovados e passaram por rascunho, aprovação do responsável e promoção na branch, conforme o [Guia de execução de tasks](../../00-governanca/guia-de-execucao-de-tasks.md). As ocorrências restantes de "EC2" no acervo aparecem como alternativa rejeitada nos ADRs, como histórico legado ou no texto das Tasks.

## Pendências

Nenhuma.

---

**Área:** [Documentação](../../00-governanca/areas/area-documentacao.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
