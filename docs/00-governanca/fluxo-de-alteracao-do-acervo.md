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

# Fluxo de alteração do acervo

## 1. Objetivo

Este documento define o caminho que todo documento percorre até chegar à branch `dev` do monorepo `SURA-Team/SURA`, conforme o [ADR-038 — Monorepo do SURA](../02-arquitetura/adrs/ADR-038-monorepo-do-sura.md): branch própria, PR em rascunho, revisão e merge.

Ele vale para pessoas e agentes de IA, com ou sem tarefa. A regra vem do [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md). O caminho das Tasks está no [Guia de execução de tasks](guia-de-execucao-de-tasks.md).

## 2. Princípio

**A aprovação é o merge do PR.**

- Documento novo ou alterado é escrito direto no caminho final em `docs/`, numa branch própria.
- O PR em rascunho é o rascunho. O diff mostra exatamente o que mudou em relação à versão aprovada.
- Vale como decisão o que está em `docs/` e em `specs/` na `dev` e a resposta decidida na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), citada pelo id. PR aberto é proposta; PR fechado sem merge não vale. A exceção é a branch da própria spec, em que o `spec.md`, o `plan.md` e a alteração do contrato guiam a implementação antes do merge, conforme o item 3 do [ADR-039 — Spec-Driven Development com o Spec Kit](../02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md).
- A pasta `rascunhos/` foi descontinuada, e os campos `aprovado_por` e `aprovado_em` deixam de existir. O Git registra quem aprovou e quando.

## 3. Papéis

| Papel | O que faz |
| --- | --- |
| Autor | Cria a branch, escreve em `docs/`, abre o PR em rascunho no primeiro commit, indica os revisores e faz o merge depois da aprovação, conforme a seção 5.4 |
| Revisor | Lê o diff e pede ajustes ou aprova. Nunca é o autor |
| Agente de IA | Escreve em branch própria e abre PR em rascunho. Não faz merge, não marca PR como pronto e não altera `main` nem `dev` sem pedido explícito na conversa |

## 4. Caminho por situação do documento

| Situação | O que fazer na branch |
| --- | --- |
| Documento novo | Criar no caminho final em `docs/`, com `status: aprovado`: ele passa a valer com o merge |
| Alteração de documento existente | Editar o próprio arquivo. Na mesma edição, retirar `aprovado_por`, `aprovado_em` e `execucao` e trocar `em-revisao` ou `rascunho` por `aprovado` |
| Retirada de documento | Aplicar `status: obsoleto` e a tag `status/obsoleto`; o arquivo fica em `docs/` por histórico |
| ADR | Criar com `decisao: aceito`: o merge é a aceitação |

```mermaid
flowchart TD
    Inicio(["Preciso criar ou alterar um documento"]) --> Branch["Criar a branch a partir da dev"]
    Branch --> Escreve["Escrever direto em docs/"]
    Escreve --> PR["Abrir o PR em rascunho no primeiro commit"]
    PR --> Revisao{"Revisores aprovam?"}
    Revisao -- "pedem ajustes" --> Ajuste["Autor ajusta na branch"]
    Ajuste --> Revisao
    Revisao -- "aprovam" --> Merge["Autor faz o merge"]
```

## 5. Passo a passo

### 5.1 Criar a branch

Parta da `dev` atualizada. Com tarefa, o nome é um prefixo (`feat/`, `fix/`, `docs/` ou `chore/`) seguido da chave da tarefa no Suricato e de um resumo curto, conforme o [Guia de tarefas no Suricato](guia-de-tarefas-no-suricato.md#5-branch-e-pull-request). Sem tarefa, use `docs/<assunto>`.

### 5.2 Escrever

- Preencha o bloco de propriedades conforme as [Convenções do vault Obsidian](convencoes-do-vault-obsidian.md), sem `aprovado_por` e `aprovado_em`. Os arquivos de `specs/` seguem os modelos do Spec Kit, sem bloco de propriedades, conforme o [ADR-039 — Spec-Driven Development com o Spec Kit](../02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md).
- Use os modelos de `templates/`.
- Antes de criar um documento, pergunte: alguém vai consultar isso nos próximos 2 meses? Fora as decisões de mão única, documente depois do código. Exceção: a partir da instalação do Spec Kit, tarefa e funcionalidade novas têm `spec.md` e `plan.md` antes do código, conforme o [ADR-039 — Spec-Driven Development com o Spec Kit](../02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md).

### 5.3 Abrir o PR

Abra o PR em rascunho contra a `dev` no primeiro commit. A descrição informa:

- o objetivo, de preferência um só;
- os documentos criados, alterados ou retirados;
- os identificadores afetados (`RF-...`, `RN-...`, `FEAT-...`, `TASK-...`, `ADR-...`);
- o id da decisão e o link da aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), quando houver;
- quando uma decisão muda, os documentos que citam o arquivo alterado;
- as pendências abertas e quem deve aprovar.

### 5.4 Fazer o merge

Todo PR precisa de 1 aprovação de alguém que não seja o autor. Depois dela, o autor faz o merge e resolve os conflitos, em até 1 dia útil. O PR de um ADR é revisado como qualquer outro: quem revisa confere se a decisão contradiz outro ADR, um contrato ou uma regra vigente. A regra está na decisão 2 do [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md#decisão).

Se houver conflito com a `dev`, o autor o resolve na própria branch antes do merge.

## 6. Correções e retiradas depois do merge

- **Correção:** novo PR que altera o próprio arquivo em `docs/`.
- **Retirada:** novo PR que aplica `status: obsoleto`.

Enquanto o PR não recebe merge, a versão da `dev` continua valendo.

## 7. Verificação antes de pedir revisão

- [ ] Os documentos estão no caminho final em `docs/`, sem arquivos novos em `rascunhos/`.
- [ ] Nenhum documento novo ou alterado tem `aprovado_por`, `aprovado_em` ou `execucao`, e o `status` é `aprovado` ou `obsoleto`.
- [ ] Propriedades e tags estão sincronizadas, e `atualizado_em` foi atualizado.
- [ ] Os links relativos adicionados ou afetados apontam para arquivos existentes.
- [ ] A descrição do PR diz quem deve aprovar.

## 8. Referências

- [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md)
- [Guia de execução de tasks](guia-de-execucao-de-tasks.md)
- [Guia de tarefas no Suricato](guia-de-tarefas-no-suricato.md)
- [Convenções do vault Obsidian](convencoes-do-vault-obsidian.md)
- [Guia para agentes de IA](guia-para-agentes-de-ia.md)

## 9. Pendências

Não há pendências abertas.
