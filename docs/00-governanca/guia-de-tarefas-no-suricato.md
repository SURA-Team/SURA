---
tipo: governanca
status: aprovado
area: governanca
atualizado_em: 2026-11-24
tags:
  - tipo/governanca
  - status/aprovado
  - area/governanca
---

# Guia de tarefas no Suricato

## 1. Objetivo

O Suricato é o gestor de tarefas do time e substitui o ClickUp. Este guia diz como registrar trabalho nele, como nomear a branch, quando abrir o PR e quem faz o merge.

Ele vale para pessoas e agentes de IA. As regras de decisão e de aprovação estão no [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md).

## 2. Níveis de trabalho

| Nível | Quando usar | O que registrar | Critérios de aceite |
| --- | --- | --- | --- |
| Retoque | Cor, texto, espaçamento ou bug visual | Só a tarefa no Suricato, com "o quê", "onde" e "pronto quando". Sem documento e fora do Spec Kit, numa branch `fix/<chave>` | 1 |
| Tarefa técnica | Contratação ou escolha de fornecedor, provisionamento de infraestrutura e manutenção do acervo ou do repositório | A tarefa no Suricato e, quando houver, a Task em `docs/09-tasks/`. Sem spec, numa branch `chore/<chave>` | Os da Task, quando houver, ou os da tarefa no Suricato |
| Spec | Trabalho novo que muda comportamento, regra ou dado | A tarefa no Suricato, com o dev dono da spec como responsável, e a pasta `specs/NNN-nome/` do Spec Kit, conforme o [ADR-039 — Spec-Driven Development com o Spec Kit](../02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md) | Os cenários de aceite das histórias de usuário, sem limite de quantidade |
| Task em andamento | Task de `docs/09-tasks/<categoria>/` já iniciada, executada até o fim no fluxo dela. A não iniciada vira spec, ou tarefa técnica se não descrever funcionalidade | A Task e a tarefa no Suricato | Os do arquivo da Task |
| Épico | Trabalho que vira várias specs | Proposta curta e, se houver decisão de mão única, um ADR | Nenhum |

Se muda comportamento, regra ou dado, deixa de ser Retoque e vira spec. O modelo do Retoque está em [`templates/retoque.md`](../../templates/retoque.md).

Os critérios seguem as [Definições de Pronto e de Preparado](definicoes-de-pronto-e-preparado.md): o que vale para toda tarefa fica na Definição de Pronto, e o que depende de outra tarefa é dependência, não critério.

## 3. Decisão pendente não vira tarefa com pontos

Quando a tarefa depende de uma decisão que ainda não existe:

1. não crie uma tarefa de documentação com pontos para ela;
2. registre a decisão na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), que dá a ela um id `DEC-xxx` (as decisões criadas antes com outro prefixo mantêm o id);
3. a tarefa que depende dela cita o id e o link da aba.

Quem decide cada assunto, e quando a decisão libera o código, está no [ADR-032](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md). Um agente de IA não registra a decisão sozinho: ele redige título, contexto e perguntas para a pessoa registrar na aba Decisões do Suricato.

## 4. Responsável e revisores

Não há tabela de indicação. O responsável e os revisores são combinados no time, caso a caso, por quem pede a tarefa.

Ninguém revisa a própria entrega. Antes de atribuir, o agente confirma com quem pediu quem é quem no Suricato. Quem aprova e faz o merge segue a seção 6.

> **PENDENTE:** decidir se as brincadeiras por pessoa da [seção 7 do Guia de tarefas no ClickUp](guia-de-tarefas-no-clickup.md#7-brincadeiras) continuam nas tarefas do Suricato.

## 5. Branch e pull request

- O nome da branch é um prefixo (`feat/`, `fix/`, `docs/` ou `chore/`) seguido da chave da tarefa no Suricato e de um resumo curto: `feat/TASK-ORG-053-regiao`. Um Retoque também usa a chave da tarefa dele.
- O PR é aberto **em rascunho no primeiro commit** e mira a `dev` do monorepo `SURA-Team/SURA`, onde ficam o código e a documentação, conforme o [ADR-038 — Monorepo do SURA](../02-arquitetura/adrs/ADR-038-monorepo-do-sura.md). Numa spec, uma única branch `feat/<chave>-<nome>` e um único PR levam a spec, o plano, o contrato e o código, conforme o item 3 do [ADR-039 — Spec-Driven Development com o Spec Kit](../02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md). Tarefa criada à mão no Suricato não ganha chave. Enquanto isso não mudar, a chave da spec é **`SPEC-NNN`**, com o número reservado da spec: ela abre o título da tarefa no Suricato (ex.: `SPEC-005 — Propriedades`) e entra na branch (`feat/SPEC-005-propriedades`).
- O PR cita a chave da tarefa e, quando houver, o id da decisão e o link da aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes).
- A pessoa responsável cria a própria branch. O agente só cria branch quando a pessoa pedir.
- A IA não altera `main` nem `dev` e não marca PR como pronto sem pedido explícito na conversa, conforme o [ADR-032](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md).

## 6. Quem faz o merge

A aprovação é o merge do PR. Todo PR precisa de 1 aprovação de alguém que não seja o autor. Depois dela, o autor faz o merge e resolve os conflitos, em até 1 dia útil. O PR de um ADR é revisado como qualquer outro: quem revisa confere se a decisão contradiz outro ADR, um contrato ou uma regra vigente. A regra está na decisão 2 do [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md#decisão).

A IA não faz merge.

## 7. Status da tarefa

O status mora no Suricato. Ele é atualizado pelo webhook do GitHub quando o PR recebe merge. O arquivo da Task não guarda status de execução, e os critérios de aceite não são marcados nele. A comprovação de cada critério vai na descrição do PR.

O webhook reconhece a tarefa pelo identificador `TASK-…` e lê os critérios no arquivo da Task. Enquanto ele não reconhece as specs, o dev dono atualiza à mão o status da tarefa de uma spec.

Só altere `docs/` quando a entrega mudou uma regra, um contrato ou uma decisão documentada, no mesmo PR do código ou num PR próprio que cite o de código.

## 8. Fluxo do agente

1. Leia a Task ou o pedido e decida o nível, conforme a seção 2.
2. Procure no Suricato uma tarefa com a mesma chave. Se existir, não crie outra: informe e pergunte se deve ser atualizada.
3. Para uma Tarefa, confira a [Definição de Preparado](definicoes-de-pronto-e-preparado.md#2-definição-de-preparado).
4. Pergunte a quem pediu quem é o responsável e quem revisa.
5. Mostre a prévia a quem pediu, pergunte em qual lista criar e aguarde a confirmação.
6. Crie a tarefa e informe o link.

Ao reescrever uma Task para o Suricato, não acrescente, omita nem altere requisitos, critérios, dependências e pendências. Prazo e prioridade só entram quando quem pediu informar.

> **PENDENTE:** registrar a estrutura de espaços e listas do Suricato e se as Tarefas com Task são importadas do GitHub ou criadas à mão.

## 9. Referências

- [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md)
- [Definições de Pronto e de Preparado](definicoes-de-pronto-e-preparado.md)
- [Guia de execução de tasks](guia-de-execucao-de-tasks.md)
- [Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md)
- [Tasks do SURA](../09-tasks/README.md)
