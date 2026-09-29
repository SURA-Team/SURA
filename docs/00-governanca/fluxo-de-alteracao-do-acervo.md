---
tipo: governanca
status: aprovado
area: governanca
atualizado_em: 2026-09-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-29
tags:
  - tipo/governanca
  - status/aprovado
  - area/governanca
---

# Fluxo de alteração do acervo

## 1. Objetivo

Este documento define o caminho que todo documento percorre até chegar à branch `main` do repositório `SURA-Team/docs-sura`: branch de trabalho, rascunho, aprovação, promoção, pull request (PR) e merge.

Ele vale para pessoas e agentes de IA, com ou sem Task. O caminho específico das Tasks — da tarefa no ClickUp à conclusão, inclusive quando o trabalho acontece em outro repositório — está no [Guia de execução de tasks](guia-de-execucao-de-tasks.md).

## 2. Princípio

A `main` só recebe documentos prontos:

- documento novo ou alteração de documento aprovado entra na `main` **já aprovado e no caminho definitivo em `docs/`**;
- `rascunhos/` existe apenas nas branches de trabalho. Na `main`, a pasta guarda somente o próprio [README](../../rascunhos/README.md);
- documento `em-revisao` pode ser editado no lugar e continua `em-revisao`.

Como a promoção acontece **antes** do PR, o diff do PR compara o arquivo de `docs/` com a versão que está na `main`. Quem revisa vê exatamente o que mudou, linha a linha, em vez de um arquivo novo em `rascunhos/`.

## 3. Papéis e aprovações

| Papel        | Quem é                                                                        | O que faz                                                                                                                            |
| ------------ | ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| Autor        | Quem executa o trabalho. Em uma Task, é o responsável                         | Cria a branch, elabora, **aprova os próprios documentos**, promove e abre o PR                                                       |
| Revisor      | Pessoa indicada para o PR. Em uma Task, são os revisores da tarefa no ClickUp | Lê o diff, pede ajustes ou aprova o PR. Nunca é o autor. O revisor de merge, definido na seção 5.7, resolve conflitos e faz o merge   |
| Agente de IA | Codex, Claude ou outro agente                                                 | Escreve em `rascunhos/`, promove a pedido quando a aprovação já estiver registrada e nunca preenche `aprovado_por` nem `aprovado_em` |

Existem duas aprovações, e as duas são necessárias:

| Aprovação    | Quem dá | Onde fica registrada                        | O que libera                      |
| ------------ | ------- | ------------------------------------------- | --------------------------------- |
| Do documento | Autor   | Propriedades `aprovado_por` e `aprovado_em` | A promoção para `docs/` na branch |
| Do PR        | Revisor | Revisão do PR no GitHub                     | O merge na `main`                 |

Um documento aprovado pelo autor só passa a valer como decisão do projeto depois do merge. Sem Task, o autor indica no PR ao menos um revisor que não seja ele mesmo.

## 4. Caminho por situação do documento

| Situação                            | O que fazer na branch                                                                                        | Como chega à `main`                                             |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------- |
| Documento novo                      | Criar em `rascunhos/`, no caminho espelhado, aprovar e promover                                              | `status: aprovado`, em `docs/`                                  |
| Alteração de documento `aprovado`   | Criar a nova versão em `rascunhos/`, no caminho espelhado, aprovar e promover substituindo a versão anterior | `status: aprovado`, em `docs/`, com o diff da alteração         |
| Alteração de documento `em-revisao` | Editar no lugar                                                                                              | `status: em-revisao`, em `docs/`                                |
| Retirada de documento               | Criar a nova versão em `rascunhos/` com `status: obsoleto`, aprovar e promover                               | `status: obsoleto`, em `docs/`                                  |
| Conclusão de Task                   | Conforme a [seção 8 do Guia de execução de tasks](guia-de-execucao-de-tasks.md#8-conclusão-da-task)          | `status: aprovado` e `execucao: concluida`, em `docs/09-tasks/` |

Pessoas podem alterar um documento `aprovado` diretamente no lugar, na branch, desde que atualizem `atualizado_em`, `aprovado_por` e `aprovado_em` antes de abrir o PR. Agentes de IA sempre usam a versão em `rascunhos/`, conforme a regra 5 do [AGENTS.md](../../AGENTS.md).

```mermaid
flowchart TD
    Inicio(["Preciso criar ou alterar um documento"]) --> Branch["Criar a branch a partir da main"]
    Branch --> Tipo{"Situação do documento"}
    Tipo -- "novo" --> Rascunho["Criar em rascunhos/ no caminho espelhado"]
    Tipo -- "aprovado" --> Copia["Criar a nova versão em rascunhos/"]
    Tipo -- "em-revisao" --> NoLugar["Editar no lugar em docs/"]
    Rascunho --> Aprova["Autor preenche aprovado_por e aprovado_em"]
    Copia --> Aprova
    Aprova --> Promove["Promover para docs/ na própria branch"]
    Promove --> Confere["Conferir a checklist da seção 7"]
    NoLugar --> Confere
    Confere --> PR["Abrir o PR com revisor indicado"]
    PR --> Revisao{"Revisor aprova?"}
    Revisao -- "pede ajustes" --> Ajuste["Autor ajusta na branch e renova a aprovação"]
    Ajuste --> PR
    Revisao -- "aprova" --> Conflito{"Há conflito com a main?"}
    Conflito -- "sim" --> Resolve["Revisor de merge resolve o conflito na branch"]
    Resolve --> Merge
    Conflito -- "não" --> Merge["Revisor de merge faz o merge na main"]
```

## 5. Passo a passo

### 5.1 Criar a branch

Parta sempre da `main` atualizada:

```bash
git checkout main
git pull
git checkout -b docs/<assunto>
```

Documentos sem Task usam `docs/<assunto>`. Tasks usam o nome informado na própria Task ou a convenção da [seção 8 do Guia de tarefas no ClickUp](guia-de-tarefas-no-clickup.md#8-repositório-e-branch).

### 5.2 Elaborar em `rascunhos/`

- Crie o arquivo espelhando o caminho de destino: um documento que vai para `docs/02-arquitetura/adrs/` nasce em `rascunhos/02-arquitetura/adrs/`.
- Preencha o bloco de propriedades conforme as [Convenções do vault Obsidian](convencoes-do-vault-obsidian.md), com `status: rascunho`, a tag `status/rascunho` e os campos de aprovação vazios.
- Escreva os links relativos a partir do caminho de destino, para que funcionem depois da promoção.

### 5.3 Aprovar

O autor relê o documento, confere fontes, pendências e links e preenche:

```yaml
aprovado_por: <nome completo do autor>
aprovado_em: <AAAA-MM-DD>
```

Quando o documento foi escrito por um agente de IA, quem aprova é a pessoa que pediu o trabalho. O agente não preenche esses campos.

### 5.4 Promover

A promoção acontece na própria branch, antes do PR:

1. mova o arquivo para o caminho espelhado em `docs/` com `git mv`, substituindo a versão anterior, quando houver;
2. aplique `status: aprovado` e a tag `status/aprovado` e remova qualquer outra tag `status/*`. Um documento com `status: obsoleto` mantém `status: obsoleto` e a tag `status/obsoleto`;
3. preserve `execucao: concluida` e a tag `execucao/concluida`, quando existirem;
4. atualize os links e os índices afetados, como as [Tasks do SURA](../09-tasks/README.md).

Um agente de IA só promove quando uma pessoa pedir e os dois campos de aprovação já estiverem preenchidos.

### 5.5 Abrir o PR

Confira a checklist da seção 7 e abra o PR contra a `main`. A descrição informa:

- o objetivo do PR, de preferência um único objetivo documental;
- os documentos criados, alterados ou retirados;
- os identificadores afetados, como `RF-...`, `RN-...`, `FEAT-...`, `TASK-...` e `ADR-...`;
- as pendências que continuam abertas;
- a Task e a tarefa do ClickUp, quando houver.

### 5.6 Revisar e ajustar

O revisor lê o diff e aprova o PR ou pede ajustes. Cada ajuste é feito na mesma branch e renova a aprovação do documento: o autor atualiza `atualizado_em` e `aprovado_em`. Um agente de IA faz o ajuste pela versão em `rascunhos/` e promove de novo depois da nova aprovação.

### 5.7 Fazer o merge

O merge é feito pelo **revisor de merge**, depois que **todos** os revisores indicados aprovarem o PR. O revisor de merge é:

- em uma Task, o revisor de código da tarefa; quando não houver revisão de código, o revisor técnico; quando também não houver revisão técnica, o revisor de Produto/UX;
- sem Task, o revisor indicado no PR ou, havendo mais de um, o primeiro indicado.

Se o PR tiver conflito com a `main`, o revisor de merge o resolve na própria branch antes do merge. Depois da resolução, ele confere se os documentos afetados continuam atendendo à checklist da seção 7, com propriedades e tags sincronizadas.

Um PR fechado sem merge não leva nada para a `main`.

```mermaid
gitGraph
    commit id: "main atual"
    branch trabalho
    checkout trabalho
    commit id: "rascunho criado"
    commit id: "aprovado pelo autor"
    commit id: "promovido para docs/"
    commit id: "ajustes da revisão"
    checkout main
    commit id: "outro PR na main"
    checkout trabalho
    merge main id: "conflito resolvido pelo revisor"
    checkout main
    merge trabalho id: "merge pelo revisor"
```

Os commits intermediários ficam no histórico da branch, mas o diff do PR mostra apenas o resultado final: o arquivo em `docs/` comparado com a `main`, sem nenhum arquivo em `rascunhos/`.

## 6. Correções e retiradas depois do merge

Não existe devolução de documento para `rascunhos/` na `main`, porque essa pasta só existe nas branches:

- **correção:** é uma alteração de documento `aprovado`, feita pelo caminho da seção 4 em uma nova branch;
- **retirada:** o documento passa a `status: obsoleto` pelo mesmo caminho e permanece em `docs/` por histórico.

Enquanto a correção não recebe merge, a versão da `main` continua valendo.

## 7. Verificação antes de abrir o PR

- [ ] A branch não contém arquivos em `rascunhos/` além do README da pasta.
- [ ] Todo documento novo ou alteração de documento aprovado está em `docs/`, com `status: aprovado`, `aprovado_por` e `aprovado_em` preenchidos e a tag `status/aprovado`.
- [ ] Documentos `em-revisao` alterados continuam com `status: em-revisao`.
- [ ] Propriedades e tags estão sincronizadas, e `atualizado_em` foi atualizado.
- [ ] Os links relativos adicionados ou afetados apontam para arquivos existentes na branch.
- [ ] Os índices afetados foram atualizados.
- [ ] Há ao menos um revisor indicado, diferente do autor.

## 8. Referências

- [Guia de execução de tasks](guia-de-execucao-de-tasks.md)
- [Guia de tarefas no ClickUp](guia-de-tarefas-no-clickup.md)
- [Convenções do vault Obsidian](convencoes-do-vault-obsidian.md)
- [Guia para agentes de IA](guia-para-agentes-de-ia.md)
- [Rascunhos](../../rascunhos/README.md)
- [Instruções dos agentes](../../AGENTS.md)

## 9. Pendências

Não há pendências abertas.
