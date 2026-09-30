---
tipo: governanca
status: aprovado
area: governanca
atualizado_em: 2026-09-30
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-30
tags:
  - tipo/governanca
  - status/aprovado
  - area/governanca
---

# Guia de execução de tasks

## 1. Objetivo

Este guia mostra o ciclo completo de uma Task do SURA: da Task aprovada no repositório à tarefa no ClickUp, à execução no GitHub e ao encerramento.

Ele cobre dois casos:

- **Task executada no `docs-sura`:** a entrega é documentação deste repositório;
- **Task executada em repositório externo:** a entrega é código ou configuração em outro repositório, como o backend `SURA` ou o aplicativo `sura-app`.

O caminho de cada documento até a `main` — branch, rascunho, aprovação, promoção, PR e merge — está no [Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md). A criação da tarefa no ClickUp está no [Guia de tarefas no ClickUp](guia-de-tarefas-no-clickup.md). Este guia conecta os dois.

## 2. Visão geral

```mermaid
flowchart TB
    subgraph R1["1. Task no docs-sura"]
        T1["Task elaborada em rascunhos/ na branch"] --> T2["Autor aprova e promove para docs/09-tasks/"]
        T2 --> T3["PR revisado e merge"]
    end
    subgraph R2["2. ClickUp"]
        C1["Agente de IA monta a prévia"] --> C2["Quem pediu confirma a lista"]
        C2 --> C3["Tarefa criada com responsável e revisores"]
    end
    subgraph R3["3. Execução no GitHub"]
        E1["Responsável cria a branch"] --> E2{"Onde fica a entrega?"}
        E2 -- "docs-sura" --> E3["Documentos aprovados em docs/ e Task concluída"]
        E3 --> E4["Um PR no docs-sura"]
        E2 -- "repositório externo" --> E5["Código no repositório externo"]
        E5 --> E6["PR de código"]
        E2 -- "repositório externo" --> E7["Task concluída no docs-sura"]
        E7 --> E8["PR irmão no docs-sura"]
    end
    subgraph R4["4. Encerramento"]
        F1["Revisores aprovam"] --> F2["Revisor de merge resolve conflitos e faz o merge"]
        F2 --> F3["Responsável fecha a tarefa no ClickUp"]
    end
    T3 --> C1
    C3 --> E1
    E4 --> F1
    E6 --> F1
    E8 --> F1
```

## 3. Papéis

| Papel | Quem é | O que faz neste ciclo |
| --- | --- | --- |
| Quem pede | Pessoa que solicita a criação da tarefa no ClickUp | Confirma a prévia e escolhe a lista de destino |
| Responsável | Uma pessoa, escolhida conforme a [seção 4 do Guia de tarefas no ClickUp](guia-de-tarefas-no-clickup.md#4-escolha-do-responsável-e-dos-revisores) | Cria as branches, executa, aprova os próprios documentos, marca os critérios de aceite, conclui a Task, abre os PRs e fecha a tarefa no ClickUp depois do merge |
| Revisores | Revisão de código, revisão técnica e Produto/UX, conforme a tarefa | Revisam os PRs, conferem se cada critério marcado tem evidência e aprovam ou pedem ajustes |
| Revisor de merge | Um dos revisores, conforme a [seção 5.7 do Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md#57-fazer-o-merge) | Resolve os conflitos com a `main`, quando houver, e faz o merge depois que todos os revisores aprovarem |
| Agente de IA | Codex, Claude ou outro agente | Cria a tarefa no ClickUp, ajuda a redigir em `rascunhos/`, prepara a versão concluída da Task e promove a pedido. Não cria branch, não preenche aprovação e não faz merge |

O responsável aprova os documentos que produziu. Os revisores aprovam a entrada desses documentos na `main`, pela aprovação do PR.

## 4. Etapa 1 — Task aprovada na `main`

A Task é um documento como outro qualquer e segue o [Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md):

1. nasce em `rascunhos/09-tasks/<categoria>/`, na branch de trabalho, com a estrutura das [Tasks do SURA](../09-tasks/README.md);
2. é aprovada por quem a escreveu e promovida para `docs/09-tasks/<categoria>/`;
3. entra no índice das [Tasks do SURA](../09-tasks/README.md) no mesmo PR;
4. chega à `main` depois da revisão e do merge.

A Task informa, na seção `Repositório e branch`, onde a entrega acontece. Quando a entrega for em repositório externo, a Task informa esse repositório; a branch irmã no `docs-sura` segue a seção 7.

## 5. Etapa 2 — Tarefa no ClickUp

O agente de IA cria a tarefa conforme o [Guia de tarefas no ClickUp](guia-de-tarefas-no-clickup.md), somente a partir de Task aprovada na `main` e ainda não concluída. Em resumo:

1. lê a Task e confere se ela pode virar tarefa;
2. procura tarefa com o mesmo identificador no ClickUp;
3. escolhe o responsável e os revisores;
4. mostra a prévia a quem pediu, pergunta a lista de destino e aguarda confirmação;
5. cria a tarefa e informa o link.

O ClickUp e o repositório não se sincronizam. Nada que acontece no ClickUp altera a Task, e vice-versa.

## 6. Etapa 3 — Execução no `docs-sura`

Use este caminho quando toda a entrega da Task for documentação deste repositório.

1. **Criar a branch.** O responsável cria a própria branch a partir da `main`, com o nome indicado na tarefa.
2. **Produzir os documentos.** Cada documento novo ou alteração de documento aprovado passa por rascunho, aprovação do responsável e promoção **na branch**, conforme a [seção 5 do Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md#5-passo-a-passo). Documentos `em-revisao` são editados no lugar.
3. **Concluir a Task.** O responsável marca os critérios de aceite e registra a conclusão, conforme a seção 8.
4. **Abrir o PR.** Um único PR leva os documentos entregues, a Task concluída e o índice atualizado.
5. **Revisar e fazer o merge.** Conforme a seção 9.

```mermaid
sequenceDiagram
    actor Resp as Responsável
    participant Br as Branch no docs-sura
    participant PR as PR no GitHub
    actor Rev as Revisores
    participant CU as ClickUp

    Resp->>Br: cria a branch a partir da main
    Resp->>Br: elabora os documentos em rascunhos/
    Resp->>Br: aprova e promove para docs/
    Resp->>Br: marca os critérios e conclui a Task
    Resp->>PR: abre o PR com entregáveis, Task concluída e índice
    Rev->>PR: revisa o diff e as evidências
    alt ajustes pedidos
        Rev-->>Resp: pede ajustes
        Resp->>Br: ajusta e renova a aprovação
        Rev->>PR: revisa novamente
    end
    Rev->>PR: aprova o PR
    opt conflito com a main
        Rev->>Br: resolve o conflito
    end
    Rev->>PR: faz o merge na main
    Resp->>CU: fecha a tarefa
```

## 7. Etapa 3 — Execução em repositório externo

Use este caminho quando a entrega for código ou configuração em outro repositório. A Task continua no `docs-sura`, e a conclusão dela precisa chegar à `main` deste repositório. Por isso, o trabalho gera **dois PRs irmãos**.

Nos repositórios de código, a `dev` é a branch de desenvolvimento e a `main` é reservada à produção. O PR de código é aberto contra a `dev`; a promoção da `dev` para a `main` não faz parte deste ciclo. No `docs-sura`, a `main` continua sendo a fonte de verdade dos documentos.

| | PR de código | PR irmão |
| --- | --- | --- |
| Repositório | Informado na Task, como `SURA` ou `sura-app` | `SURA-Team/docs-sura` |
| Branch | Nome indicado na tarefa, criado a partir da `dev` | O mesmo nome, criado a partir da `main` do `docs-sura` |
| Destino do PR | `dev` | `main` |
| Conteúdo | A implementação | A Task concluída, o índice das Tasks atualizado e, quando a Task pedir, documentos do acervo afetados |
| Descrição | Link para o PR irmão | Link para o PR de código |
| Merge | Primeiro | Somente depois do merge do PR de código |

Passo a passo:

1. **Criar as duas branches.** Uma no repositório externo, a partir da `dev`, e outra no `docs-sura`, a partir da `main`, com o mesmo nome.
2. **Implementar.** O código segue as regras do repositório externo.
3. **Concluir a Task.** No `docs-sura`, o responsável marca os critérios de aceite e registra a conclusão, conforme a seção 8. A evidência de cada critério aponta para o PR de código.
4. **Abrir os dois PRs** e colocar em cada descrição o link do outro.
5. **Revisar os dois em conjunto.** Os revisores da tarefa revisam o código e conferem, no PR irmão, se os critérios marcados correspondem ao que foi implementado.
6. **Fazer o merge na ordem.** O revisor de merge resolve os conflitos de cada PR, quando houver, e faz o merge primeiro do PR de código e depois do PR irmão.

Se o PR de código for fechado sem merge, o PR irmão também é fechado sem merge. Se a revisão do código mudar o que foi entregue, o responsável revisa os critérios marcados no PR irmão antes do merge.

```mermaid
sequenceDiagram
    actor Resp as Responsável
    participant Ext as Repositório externo
    participant Doc as docs-sura
    actor Rev as Revisores
    participant CU as ClickUp

    Resp->>Ext: cria a branch e implementa
    Resp->>Doc: cria a branch irmã e conclui a Task
    Resp->>Ext: abre o PR de código com link do PR irmão
    Resp->>Doc: abre o PR irmão com link do PR de código
    Rev->>Ext: revisa o código
    Rev->>Doc: confere os critérios marcados
    Rev->>Ext: aprova o PR de código
    Rev->>Doc: aprova o PR irmão
    Rev->>Ext: resolve conflitos e faz o merge do PR de código
    Rev->>Doc: resolve conflitos e faz o merge do PR irmão
    Resp->>CU: fecha a tarefa
```

## 8. Conclusão da Task

A conclusão é responsabilidade do responsável pela Task e viaja no PR, para ser revisada junto com a entrega.

### 8.1 O que muda na Task

| Item | Valor na conclusão |
| --- | --- |
| Critérios de aceite | Cada item marcado com `[x]`, somente quando houver evidência |
| `execucao` | `concluida` |
| Tag | `execucao/concluida` |
| `status` | Continua `aprovado` |
| `aprovado_por` e `aprovado_em` | Nome do responsável e data em que ele aprovou a versão concluída |
| `atualizado_em` | Data da conclusão |

A aprovação anterior da Task continua registrada no histórico do Git.

A evidência de cada critério fica na descrição do PR: o arquivo, o trecho, o teste ou o PR de código que comprova o item. O revisor confere essa relação antes de aprovar.

Se algum critério não puder ser cumprido, ele não é marcado e a Task não recebe `execucao: concluida`. O responsável informa o bloqueio na tarefa do ClickUp e aguarda a decisão de quem pediu a Task.

### 8.2 Como registrar

**Pela pessoa responsável:** edita a Task no lugar, na branch, e aplica os valores da seção 8.1.

**Com agente de IA:** o agente não altera a Task aprovada diretamente. Ele segue este caminho:

1. cria em `rascunhos/09-tasks/<categoria>/`, com o mesmo nome de arquivo, uma cópia da Task com os critérios marcados, `execucao: concluida` e a tag `execucao/concluida`;
2. deixa a cópia com `status: rascunho`, a tag `status/rascunho` e os campos de aprovação vazios;
3. o responsável confere a cópia e preenche `aprovado_por` e `aprovado_em`;
4. a pedido do responsável, o agente promove a cópia, substituindo a Task em `docs/09-tasks/<categoria>/`, com `status: aprovado`, a tag `status/aprovado` e `execucao: concluida` preservada.

```mermaid
flowchart LR
    A["Task aprovada em docs/09-tasks/"] --> B["Agente cria a cópia em rascunhos/ com critérios marcados"]
    B --> C["Responsável confere e preenche a aprovação"]
    C --> D["Agente promove a cópia como concluída"]
    D --> E["Task concluída em docs/09-tasks/ na branch"]
    E --> F["Vai no PR para revisão"]
```

Nos dois casos, o índice das [Tasks do SURA](../09-tasks/README.md) é atualizado no mesmo PR, com a situação `aprovado · execução concluida`.

## 9. Revisão, merge e encerramento

Os revisores da tarefa conferem, em cada PR:

- o diff dos documentos em `docs/`;
- se cada critério marcado tem evidência na descrição do PR;
- se a branch não leva arquivos para `rascunhos/`;
- no PR irmão, se o PR de código já foi aprovado.

Depois que **todos** os revisores aprovarem:

1. o revisor de merge resolve os conflitos com a `main`, quando houver, na própria branch;
2. o revisor de merge faz o merge — no caso externo, primeiro o PR de código e depois o PR irmão;
3. o responsável fecha a tarefa no ClickUp.

```mermaid
stateDiagram-v2
    [*] --> Rascunho: Task elaborada na branch
    Rascunho --> Aprovada: aprovada, promovida e com merge na main
    Aprovada --> EmExecucao: tarefa criada no ClickUp
    EmExecucao --> PRAberto: PR aberto com a Task concluída
    PRAberto --> EmExecucao: revisores pedem ajustes
    PRAberto --> Concluida: revisores aprovam e o revisor de merge faz o merge
    Concluida --> [*]: tarefa fechada no ClickUp

    Aprovada: Aprovada na main
    EmExecucao: Em execução
    PRAberto: PR aberto
    Concluida: Concluída na main
```

## 10. Verificação antes de abrir os PRs

### 10.1 Todos os casos

- [ ] A branch do `docs-sura` foi criada pelo responsável a partir da `main` atualizada.
- [ ] Cada critério de aceite marcado tem evidência na descrição do PR.
- [ ] A Task tem `execucao: concluida`, a tag `execucao/concluida`, `status: aprovado` e a aprovação do responsável.
- [ ] O índice das [Tasks do SURA](../09-tasks/README.md) mostra a Task como concluída.
- [ ] A checklist da [seção 7 do Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md#7-verificação-antes-de-abrir-o-pr) foi atendida.
- [ ] Os revisores da tarefa do ClickUp foram indicados no PR.

### 10.2 Repositório externo

- [ ] A branch do repositório externo foi criada a partir da `dev` atualizada, e o PR de código tem a `dev` como destino.
- [ ] As branches do repositório externo e do `docs-sura` têm o mesmo nome.
- [ ] Cada PR traz na descrição o link do outro.
- [ ] O PR irmão só vai receber merge depois do merge do PR de código.

## 11. Tasks aprovadas antes deste guia

Muitas Tasks aprovadas descrevem os entregáveis como "em `rascunhos/`, espelhando o caminho de destino". Nesta forma de trabalho, isso indica **onde o documento nasce na branch**: ele passa por aprovação e promoção antes do PR, como qualquer outro.

> **PENDENTE:** algumas Tasks aprovadas e não concluídas exigem que o entregável **permaneça** como rascunho, o que contradiz a seção 2 do [Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md#2-princípio). São elas: a `TASK-DOC-016`, que pede a Visão do Produto com `status: rascunho` e "sem antecipar a aprovação"; a `TASK-DOC-023`, cujo critério exige o glossário em `rascunhos/00-governanca/glossario.md`; e a `TASK-DOC-028`, que leva documentos a `rascunhos/` para serem finalizados por outras Tasks. Definir se essas Tasks serão revisadas antes da execução ou se prevalece o fluxo deste guia.

## 12. Referências

- [Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md)
- [Guia de tarefas no ClickUp](guia-de-tarefas-no-clickup.md)
- [Tasks do SURA](../09-tasks/README.md)
- [Convenções do vault Obsidian](convencoes-do-vault-obsidian.md)
- [Guia para agentes de IA](guia-para-agentes-de-ia.md)
