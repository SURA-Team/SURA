---
tipo: task
status: aprovado
identificador: TASK-INFRA-014
area: infraestrutura
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
---

# TASK-INFRA-014 — Definir e contratar o plano de suporte do provedor de nuvem

## Objetivo

Escolher e contratar o plano de suporte do provedor de nuvem adequado à operação do SURA, para que um incidente em serviço gerenciado crítico tenha canal de atendimento com tempo de resposta conhecido.

## Contexto

Área de Infraestrutura. O SURA depende de serviços gerenciados do provedor de nuvem no caminho de toda operação autorizada: com o modo *fail closed* do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e do [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md), uma indisponibilidade do Redis gerenciado interrompe o login e todo acesso. A [seção 3 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#3-direcionadores-arquiteturais) prevê operação de 24 horas, sem SLA formal, e uma equipe pequena com preferência por serviços gerenciados.

A [TASK-INFRA-005](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md) contrata o provedor de nuvem, mas não trata do plano de suporte. Sem escolha explícita, as contas ficam no plano básico, que não inclui suporte técnico por caso.

## Escopo

- Comparar os candidatos abaixo pelos critérios desta task;
- registrar a escolha e a justificativa;
- contratar o plano escolhido para as contas em que ele for necessário;
- registrar quem da equipe pode abrir casos e em qual conta.

## Fora do escopo

- Definição de SLA, RTO e RPO do SURA, pendente na seção 10 do HLD geral;
- procedimentos de resposta a incidentes;
- contratação do provedor de nuvem, tratada na TASK-INFRA-005.

## Regras e referências

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 3 e 10;
- [ADR-004 — Isolamento dos ambientes na nuvem](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e [ADR-009 — Redis para limite de requisições e cache](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md), quanto à criticidade da indisponibilidade.

## Candidatos

| Candidato | Descrição |
|---|---|
| Plano básico | Incluído em toda conta; sem suporte técnico por caso |
| Plano de desenvolvimento | Suporte técnico por e-mail em horário comercial |
| Plano de produção | Suporte técnico 24 horas, com prioridade para sistema de produção fora do ar |
| Plano com acompanhamento técnico | Suporte 24 horas com acompanhamento técnico dedicado |

## Critérios de escolha

- Tempo de resposta a caso de produção fora do ar, frente à operação de 24 horas;
- necessidade de suporte na conta de não produção, e não só na de produção;
- custo mensal, proporcional ao faturamento da conta;
- acesso a recomendações automatizadas de segurança, custo e limites de serviço;
- momento de contratação, antes ou só na entrada em produção.

## Dependências

Bloqueada por:

- [TASK-INFRA-005 — Contratar o provedor de nuvem e configurar as contas do SURA](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md).

Desbloqueia: nenhuma task. Dá sustentação à operação dos serviços críticos provisionados na [TASK-INFRA-002](task-infra-002-provisionar-redis-gerenciado.md).

## Registro da escolha

Preenchido na execução da task.

| Item | Registro |
|---|---|
| Plano por conta | — |
| Justificativa | Avaliação de cada candidato pelos critérios de escolha |
| Momento da contratação | — |
| Pessoas autorizadas a abrir casos | — |
| Custo mensal estimado | — |
| Responsável pela decisão | — |
| Data | AAAA-MM-DD |

## Critérios de aceite

- [ ] A seção Registro da escolha está preenchida e avalia os quatro candidatos por todos os critérios de escolha.
- [ ] O plano escolhido está ativo em cada conta indicada no registro.
- [ ] Uma pessoa autorizada consegue abrir um caso de teste na conta de produção.
- [ ] As pessoas autorizadas a abrir casos estão registradas.

## Pendências

Nenhuma.
