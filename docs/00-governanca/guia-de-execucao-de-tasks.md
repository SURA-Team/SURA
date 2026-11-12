---
tipo: governanca
status: aprovado
area: governanca
atualizado_em: 2026-11-12
tags:
  - tipo/governanca
  - status/aprovado
  - area/governanca
---

# Guia de execução de tasks

## 1. Objetivo

Este guia mostra o ciclo de uma Task do SURA: da Task na `main` à tarefa no Suricato, à execução no GitHub e ao encerramento.

Ele cobre dois casos:

- **Task executada no `docs-sura`:** a entrega é documentação deste repositório;
- **Task executada em repositório externo:** a entrega é código ou configuração em outro repositório, como o backend `SURA` ou o aplicativo `sura-app`.

O caminho de cada documento até a `main` está no [Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md). A tarefa no Suricato está no [Guia de tarefas no Suricato](guia-de-tarefas-no-suricato.md). As regras de decisão e aprovação vêm do [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md).

## 2. Visão geral

```mermaid
flowchart TB
    T1["Task escrita em docs/09-tasks/ por PR"] --> T2["Merge pelo autor depois de 1 aprovação"]
    T2 --> C1["Tarefa no Suricato"]
    C1 --> E1["Responsável cria a branch e abre o PR em rascunho"]
    E1 --> E2{"Onde fica a entrega?"}
    E2 -- "docs-sura" --> E3["PR no docs-sura"]
    E2 -- "repositório externo" --> E4["PR de código contra a dev"]
    E3 --> F1["Merge pelo autor depois de 1 aprovação"]
    E4 --> F1
    F1 --> F2["Status atualizado no Suricato"]
```

## 3. Papéis

| Papel | O que faz neste ciclo |
| --- | --- |
| Quem pede | Confirma a prévia da tarefa no Suricato |
| Responsável | Cria a branch, abre o PR em rascunho no primeiro commit, executa, indica os revisores e faz o merge depois da aprovação, conforme a [seção 6 do Guia de tarefas no Suricato](guia-de-tarefas-no-suricato.md#6-quem-faz-o-merge) |
| Revisores | Revisam o PR e conferem a evidência de cada critério de aceite |
| Agente de IA | Ajuda a escrever e prepara a tarefa no Suricato. Não faz merge e não altera `main` nem `dev` sem pedido explícito |

## 4. Etapa 1 — Task na `main`

A Task é um documento como outro qualquer: é escrita direto em `docs/09-tasks/<categoria>/`, com o [modelo de Task](../../templates/task.md), e vale depois do merge, conforme o [Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md). Antes de começar, ela atende à [Definição de Preparado](definicoes-de-pronto-e-preparado.md#2-definição-de-preparado).

## 5. Etapa 2 — Tarefa no Suricato

A tarefa é criada conforme o [Guia de tarefas no Suricato](guia-de-tarefas-no-suricato.md). Decisão pendente não vira tarefa com pontos: vai para a aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), e a tarefa que depende dela cita o id.

## 6. Etapa 3 — Execução no `docs-sura`

1. **Criar a branch** a partir da `main`, com a chave da tarefa no nome.
2. **Abrir o PR em rascunho** no primeiro commit.
3. **Escrever** direto em `docs/`.
4. **Revisar e fazer o merge**, conforme a seção 9.

## 7. Etapa 3 — Execução em repositório externo

Use este caminho quando a entrega for código ou configuração em outro repositório.

Nos repositórios de código, a `dev` é a branch de desenvolvimento e a `main` é reservada à produção. O PR de código é aberto em rascunho contra a `dev`.

**Não existe mais PR irmão.** Entregar código não exige PR no `docs-sura` para marcar a Task como concluída:

- o status da tarefa mora no Suricato e é atualizado pelo webhook do GitHub quando o PR de código recebe merge;
- o arquivo da Task no `docs-sura` não guarda status de execução;
- só abre PR no `docs-sura` quando a entrega mudou uma regra, um contrato ou uma decisão documentada. Esse PR é independente, cita o PR de código e não precisa ter o mesmo nome de branch.

```mermaid
sequenceDiagram
    actor Resp as Responsável
    participant Ext as Repositório externo
    actor Rev as Revisores
    participant Sur as Suricato

    Resp->>Ext: cria a branch a partir da dev
    Resp->>Ext: abre o PR em rascunho no primeiro commit
    Resp->>Ext: implementa
    Rev->>Ext: revisa e aprova
    Resp->>Ext: faz o merge depois da aprovação
    Ext-->>Sur: webhook atualiza o status da tarefa
```

## 8. Conclusão da Task

A Task está concluída quando atende à [Definição de Pronto](definicoes-de-pronto-e-preparado.md#1-definição-de-pronto). A evidência de cada critério de aceite fica na descrição do PR: o arquivo, o trecho, o teste ou o PR de código que comprova o item.

Se um critério ficar travado há mais de 3 dias úteis, ele sai da Task e vira tarefa de continuação, com aprovação de quem responde pelo papel de PO num comentário.

Os critérios de aceite **não são marcados** no arquivo da Task: a comprovação vai na descrição do PR, e o status fica no Suricato. O índice das [Tasks do SURA](../09-tasks/README.md) não tem coluna de situação.

## 9. Revisão e merge

Os revisores conferem, em cada PR:

- o diff;
- se cada critério tem evidência na descrição do PR.

Depois de 1 aprovação de alguém que não seja o autor, o autor faz o merge e resolve os conflitos, em até 1 dia útil. O PR de um ADR cita a decisão de mão única já confirmada (`DEC-xxx`), e qualquer revisor o aprova conferindo que o texto corresponde a ela, conforme a decisão 2 do [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md#decisão).

## 10. Verificação antes de pedir revisão

- [ ] A branch foi criada a partir da base atualizada: `main` no `docs-sura`, `dev` nos repositórios de código.
- [ ] O PR está em rascunho e cita a chave da tarefa.
- [ ] Cada critério de aceite tem evidência na descrição do PR.
- [ ] A Definição de Pronto foi atendida.
- [ ] A descrição do PR diz quem deve aprovar.

## 11. Tasks aprovadas antes deste guia

Algumas Tasks escritas antes do [ADR-032](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md) pedem entregáveis em `rascunhos/` ou com `status: rascunho`: a `TASK-DOC-016`, a `TASK-DOC-023` e a `TASK-DOC-028`. Elas ficam como estão; quando alguém pegar uma delas, vale a regra nova: o entregável é escrito direto em `docs/`, e a aprovação é o merge.

## 12. Referências

- [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md)
- [Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md)
- [Guia de tarefas no Suricato](guia-de-tarefas-no-suricato.md)
- [Definições de Pronto e de Preparado](definicoes-de-pronto-e-preparado.md)
- [Tasks do SURA](../09-tasks/README.md)
- [Convenções do vault Obsidian](convencoes-do-vault-obsidian.md)
