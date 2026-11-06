---
tipo: governanca
status: aprovado
area: governanca
atualizado_em: 2026-11-06
tags:
  - tipo/governanca
  - status/aprovado
  - area/governanca
---

# Guia de tarefas no Suricato

## 1. Objetivo

O Suricato é o gestor de tarefas do time e substitui o ClickUp. Este guia diz como registrar trabalho nele, como nomear a branch, quando abrir o PR e quem faz o merge.

Ele vale para pessoas e agentes de IA. As regras de decisão e de aprovação estão no [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md).

## 2. Três níveis de trabalho

| Nível | Quando usar | O que registrar | Critérios de aceite |
| --- | --- | --- | --- |
| Retoque | Cor, texto, espaçamento ou bug visual | Só a tarefa no Suricato, com "o quê", "onde" e "pronto quando". Sem documento | 1 |
| Tarefa | Entrega curta e verificável que muda comportamento, regra ou dado | Task em `docs/09-tasks/<categoria>/`, conforme o [modelo de Task](../../templates/task.md), e a tarefa no Suricato | No máximo 5 |
| Épico | Trabalho que vira várias tarefas | Proposta curta e, se houver decisão de mão única, um ADR | Nenhum |

Se muda comportamento, regra ou dado, deixa de ser Retoque e vira Tarefa. O modelo do Retoque está em [`templates/retoque.md`](../../templates/retoque.md).

Os critérios seguem as [Definições de Pronto e de Preparado](definicoes-de-pronto-e-preparado.md): o que vale para toda tarefa fica na Definição de Pronto, e o que depende de outra tarefa é dependência, não critério.

## 3. Decisão pendente não vira tarefa com pontos

Quando a tarefa depende de uma decisão que ainda não existe:

1. não crie uma tarefa de documentação com pontos para ela;
2. registre a decisão na página [Decisões SURA](https://claude.ai/artifact/Mq3T7q7YRgSxdLgKb13oto), que dá a ela um id (`DOC-xxx`, `ORG-xxx` ou `DEC-xxx`);
3. a tarefa que depende dela cita o id e o link da página.

Quem decide cada assunto, e quando a decisão libera o código, está no [ADR-032](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md). Um agente de IA não escreve na página: ele redige título, contexto e perguntas para a pessoa colar.

## 4. Responsável e revisores

Trazido do Guia de tarefas no ClickUp, que ficou obsoleto.

| Pessoa | Função |
| --- | --- |
| Bianca Volpato | Designer UX/UI e Produto |
| Eduardo Kipper | Tech Lead e Dev Fullstack |
| Guilherme Fischer | Code Review, Qualidade e Dev Backend |
| Henrique Gravi | Code Review, DevOps e Dev Backend |
| João Emanuel | Dev Backend |

| Categoria | Responsável indicado | Revisão de código | Revisão técnica | Produto/UX |
| --- | --- | --- | --- | --- |
| `backend/` | João ou Eduardo; Guilherme ou Henrique quando o escopo for pequeno | João, se o responsável for Eduardo; Guilherme ou Henrique, se for João; um revisa o outro, se for Guilherme ou Henrique | Eduardo, quando não for o responsável | Bianca, se houver impacto visível |
| `frontend/` | Eduardo | Guilherme ou Henrique | — | Bianca |
| `testes/` | Guilherme | Henrique | Eduardo, quando necessário | — |
| `infraestrutura/` | Henrique | Guilherme | Eduardo | — |
| `ux-ui/` | Bianca | — | Eduardo, se afetar contratos ou implementação | Eduardo |
| `documentacao/` de Produto | Bianca | — | Eduardo | Eduardo |
| `documentacao/` técnica | Quem responde pelo assunto: arquitetura e contratos, Eduardo; infraestrutura, Henrique; qualidade, Guilherme; backend, João | João, quando não for o responsável; Guilherme ou Henrique, quando for | Eduardo, quando não for o responsável; Bianca, quando for | — |

Desempate: complexidade (arquitetura, segurança, autorização e contratos vão para Eduardo ou João com revisão de Eduardo), continuidade na mesma cadeia de tarefas, menor carga no Suricato e, em empate, o trainee com revisão técnica de Eduardo. Registre na prévia, em uma frase, por que a pessoa foi escolhida.

Ninguém revisa a própria entrega. Antes de atribuir, o agente confirma com quem pediu quem é quem no Suricato. Quem faz o merge segue a seção 6, e não mais o "revisor de merge".

> **PENDENTE:** decidir se as brincadeiras por pessoa da [seção 7 do Guia de tarefas no ClickUp](guia-de-tarefas-no-clickup.md#7-brincadeiras) continuam nas tarefas do Suricato.

## 5. Branch e pull request

- O nome da branch é um prefixo (`feat/`, `fix/`, `docs/` ou `chore/`) seguido da chave da tarefa no Suricato e de um resumo curto: `feat/TASK-ORG-053-regiao`. Um Retoque também usa a chave da tarefa dele.
- O PR é aberto **em rascunho no primeiro commit**. No `docs-sura`, ele mira a `main`; nos repositórios de código (`SURA` e `sura-app`), a `dev`.
- O PR cita a chave da tarefa e, quando houver, o id da decisão e o link da página [Decisões SURA](https://claude.ai/artifact/Mq3T7q7YRgSxdLgKb13oto).
- A pessoa responsável cria a própria branch. O agente só cria branch quando a pessoa pedir.
- A IA não altera `main` nem `dev` e não marca PR como pronto sem pedido explícito na conversa, conforme o [ADR-032](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md).

## 6. Quem faz o merge

A aprovação é o merge do PR. Quem faz o merge é quem decide o assunto:

| Assunto | Quem faz o merge |
| --- | --- |
| ADR e decisão de mão única | Eduardo Kipper |
| Tela, fluxo e layout | Bianca Volpato |
| Escopo, regra e critérios de aceite | Papel de PO: Eduardo (perguntas técnicas) ou Bianca (não técnicas) |
| O resto | Qualquer revisor que não seja o autor |

A IA não faz merge.

## 7. Status da tarefa

O status mora no Suricato. Ele é atualizado pelo webhook do GitHub quando o PR de código recebe merge. O arquivo da Task no `docs-sura` não guarda status de execução, os critérios de aceite não são marcados nele, e entregar código não exige PR no `docs-sura`. A comprovação de cada critério vai na descrição do PR.

Só abre PR no `docs-sura` quando a entrega mudou uma regra, um contrato ou uma decisão documentada. Esse PR é independente, cita o PR de código e não precisa ter o mesmo nome de branch.

## 8. Fluxo do agente

1. Leia a Task ou o pedido e decida o nível, conforme a seção 2.
2. Procure no Suricato uma tarefa com a mesma chave. Se existir, não crie outra: informe e pergunte se deve ser atualizada.
3. Para uma Tarefa, confira a [Definição de Preparado](definicoes-de-pronto-e-preparado.md#2-definição-de-preparado).
4. Escolha responsável e revisores, conforme a seção 4.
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
