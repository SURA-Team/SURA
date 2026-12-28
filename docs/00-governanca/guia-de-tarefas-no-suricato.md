---
tipo: governanca
status: aprovado
area: governanca
atualizado_em: 2026-12-24
tags:
  - tipo/governanca
  - status/aprovado
  - area/governanca
---

# Guia de tarefas no Suricato

O [Suricato](https://suricatotask.lovable.app) é o gestor de tarefas do time. Este guia diz só como o trabalho aparece nele. Quando precisa de spec, quem faz cada parte e como o PR entra na `dev` estão no [AGENTS.md](../../AGENTS.md).

## 1. Chaves e listas

| Trabalho | Chave | Onde fica |
| --- | --- | --- |
| Spec | `SPEC-042` | Lista "Specs", na pasta "SURA" |
| Parte de uma spec | `SPEC-042-4` | Subtarefa da spec |
| Ajuste no que já existe | `AJUSTE-015` | Lista "Ajustes e melhorias", na pasta "SURA" |
| Task antiga ainda aberta | `TASK-INFRA-005` | A lista em que já está |

A chave abre o título da tarefa e o do PR e entra no nome da branch: `SPEC-042-4 — Servidor das conversas` e `feat/SPEC-042-4-servidor`.

## 2. Status

| Status | Numa parte ou num ajuste | Numa spec |
| --- | --- | --- |
| Bloqueado | Espera outra parte | — |
| A fazer | Livre para começar | Nenhuma parte começou |
| Em andamento | O PR está aberto, ou a tela está sendo desenhada | Ao menos uma parte começou |
| Em validação | — | Todas as partes terminaram, e falta a jornada do grupo |
| Concluído | O PR entrou na `dev`, ou a tela está pronta no Figma | A jornada do grupo foi homologada |

A spec tem um dev responsável. As partes dela podem ser de devs diferentes: quem começa uma parte põe o próprio nome nela.

## 3. Criar tarefas

1. **Procure antes.** Se já houver uma tarefa com a chave, atualize a que existe.
2. **Spec:** não crie à mão, para não gerar duplicata. A tarefa da spec nasce sozinha, com as partes 1 e 2, no primeiro PR com a chave `SPEC-042-1` no título ou na branch. As outras partes vêm da tabela do `tasks.md`, quando o plano entra na `dev`, com o que cada uma usa.
3. **Ajuste:** o quê, em uma frase; onde, com a tela ou o arquivo; e pronto quando, com uma condição que dê para conferir.
4. **Pela IA:** ela mostra a prévia do conjunto e cria depois de um ok. Prazo e prioridade só entram se quem pediu informar.

O número do ajuste é o próximo livre da lista.

## 4. Decisões

A decisão que espera resposta fica na aba [Decisões](https://suricatotask.lovable.app/decisoes), que dá a ela um id `DEC-…`. Escreva em até 5 linhas, sem termo técnico: o que está em jogo, o que você recomenda, por quê, e qual parte fica parada até a resposta. A IA redige, e a pessoa confirma antes do registro.

Decisão pendente não vira tarefa. A parte que depende dela cita o id.
