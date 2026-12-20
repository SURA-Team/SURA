---
tipo: governanca
status: aprovado
area: governanca
atualizado_em: 2026-12-07
tags:
  - tipo/governanca
  - status/aprovado
  - area/governanca
---

# Guia de execução de tasks

## 1. Objetivo

Este guia mostra como o trabalho anda do pedido ao merge no monorepo `SURA-Team/SURA`, conforme o [ADR-038 — Monorepo do SURA](../02-arquitetura/adrs/ADR-038-monorepo-do-sura.md). Código e documentação ficam no mesmo repositório, e todo PR mira a `dev`.

Há quatro caminhos:

- **Spec:** tarefa ou funcionalidade nova, conforme o [ADR-039 — Spec-Driven Development com o Spec Kit](../02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md);
- **Task em andamento:** Task de `docs/09-tasks/` já iniciada antes do Spec Kit, executada até o fim no fluxo dela. As Tasks ainda não iniciadas não seguem este caminho: o PO abre uma spec por funcionalidade com `/speckit-specify` a partir delas, e no PR da spec as Tasks substituídas recebem `status: obsoleto`, com link para a spec;
- **Retoque:** ajuste pequeno, sem documento;
- **Tarefa técnica:** trabalho sem funcionalidade para o usuário — contratação ou escolha de fornecedor, provisionamento de infraestrutura e manutenção do acervo ou do repositório —, sem spec.

O caminho de cada documento até a `dev` está no [Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md). A tarefa no Suricato está no [Guia de tarefas no Suricato](guia-de-tarefas-no-suricato.md). As regras de decisão e aprovação vêm do [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md).

## 2. Qual caminho seguir

| Situação | Caminho | Branch | Critérios de aceite |
| --- | --- | --- | --- |
| Trabalho novo que muda comportamento, regra ou dado | Spec (seção 4) | `feat/<chave>-<nome>`, para spec, plano e implementação | Os cenários de aceite das histórias de usuário do `spec.md` |
| Task de `docs/09-tasks/` já iniciada | Task em andamento (seção 5) | `feat/`, `fix/`, `docs/` ou `chore/` mais a chave da tarefa | Os do arquivo da Task |
| Cor, texto, espaçamento ou bug visual | Retoque (seção 6) | `fix/<chave>-<nome>` | 1 |
| Contratação, provisionamento de infraestrutura ou manutenção do acervo e do repositório | Tarefa técnica (seção 7) | `chore/<chave>-<nome>` | Os do arquivo da Task, quando houver, ou os da tarefa no Suricato |

Se muda comportamento, regra ou dado, deixa de ser Retoque.

## 3. Papéis

| Papel | O que faz |
| --- | --- |
| Quem pede | Confirma a prévia da tarefa no Suricato |
| PO | Decide escopo e prioridade, cria a branch da spec, abre o PR em rascunho no primeiro commit e escreve o `spec.md` |
| UX/UI | Decide tela, fluxo e layout e os registra no `spec.md`, com os links do Figma |
| Tech Lead | Faz a revisão rápida do `spec.md`, quando o QA não a fizer. Escreve o `plan.md` e altera o contrato, gera o `tasks.md` e roda o `/speckit-analyze`, sozinho ou em par com um dev, e resolve as brechas no `plan.md` |
| QA | Faz a revisão rápida do `spec.md`, quando o Tech Lead não a fizer. Faz a revisão de código do PR da spec, homologa a entrega e confere os testes automatizados contra os cenários de aceite do `spec.md` |
| Dev dono da spec ou responsável pela Task | Na Task, cria a branch e abre o PR em rascunho no primeiro commit. Na spec, depois que o Tech Lead conclui o planejamento, implementa as tarefas do `tasks.md` com o agente de IA, escreve os testes e leva as dúvidas ao Tech Lead. Executa, marca o PR como pronto, indica os revisores e faz o merge depois da aprovação |
| Revisores | Revisam o PR e conferem a evidência de cada critério de aceite. Na spec, a revisão de código e a homologação são do QA; quando o QA não puder homologar a tempo, o Tech Lead revisa e aprova no lugar dele, e o QA confere depois do merge (item 3 do ADR-039) |
| Agente de IA | Ajuda a escrever, roda as skills do Spec Kit e prepara a tarefa no Suricato. Não faz merge e não altera `main` nem `dev` sem pedido explícito |

## 4. Spec

O ciclo, os comandos e as regras estão na seção "Spec-Driven Development" do [`AGENTS.md`](../../AGENTS.md). Em resumo:

```mermaid
flowchart TB
    S0["Tarefa no Suricato, com o dev dono como responsável"] --> S1["PO e UX/UI escrevem o spec.md (/speckit-specify e /speckit-clarify), na branch feat/chave-nome, com PR em rascunho"]
    S1 --> S1b["Tech Lead ou QA fazem a revisão rápida do spec.md"]
    S1b --> S2["Tech Lead, sozinho ou em par com um dev, escreve o plan.md, altera o contrato, gera o tasks.md e resolve as brechas do /speckit-analyze"]
    S2 --> S4["Dev dono implementa (/speckit-implement) e escreve os testes, na mesma branch"]
    S4 --> S5["PR pronto para revisão: revisão de código do QA"]
    S5 --> S5b["QA homologa a entrega e confere os testes contra o spec.md"]
    S5b --> S6["Merge na dev e status no Suricato"]
```

Tudo acontece numa branch e num PR, sem revisão nem merge intermediários, conforme o item 3 do [ADR-039 — Spec-Driven Development com o Spec Kit](../02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md). Na branch da spec, o `spec.md` e o `plan.md` já guiam a implementação. Outra spec que dependa do contrato ou da regra desta espera o merge ou se empilha na branch dela, como mostra o passo a passo abaixo.

- A UX/UI e quem escreve a spec podem consultar as telas pelo MCP do Figma no Claude. O `spec.md` guarda o link do frame, e não copia as propriedades visuais. Quem implementa uma tela abre o frame antes do código e confere a tela pronta contra ele, conforme a conferência com o Figma do item 8 de [Spec-Driven Development](../../AGENTS.md#spec-driven-development) do `AGENTS.md`.
- Tarefa criada à mão no Suricato não ganha chave. Enquanto isso não mudar, a chave da spec é **`SPEC-NNN`**, com o número reservado da spec: ela abre o título da tarefa no Suricato (ex.: `SPEC-005 — Propriedades`) e entra na branch (`feat/SPEC-005-propriedades`).
- O webhook do Suricato reconhece só as chaves `TASK-…`. Enquanto ele não reconhece as specs, o dev dono atualiza o status da tarefa à mão.

### Branch empilhada

Quando a spec depende de outra que ainda não recebeu merge, ela pode começar sobre a branch da outra, conforme o item 3 do ADR-039:

1. **Confira as duas condições.** O planejamento da spec de base está concluído, com o `plan.md` e a alteração do contrato na branch dela, e a base não está empilhada sobre outra spec sem merge.
2. **Traga a base para a sua branch:** `git fetch origin` e, na branch da sua spec, `git merge origin/<branch da base>`. Nunca use rebase.
3. **Mantenha o PR em rascunho, mirando a `dev`.** Até o merge da base, o diff mostra também os commits dela.
4. **Repita o merge da base sempre que ela mudar**, inclusive depois da revisão do QA. Se o QA mudar o contrato ou o plano da base, ajuste a sua spec na sua branch.
5. **Depois do merge da base**, traga a `dev` (`git merge origin/dev`) e siga o fluxo normal: o PR passa a pronto para revisão quando a implementação termina.

## 5. Task em andamento

1. **Criar a branch** a partir da `dev` atualizada, com a chave da tarefa no nome.
2. **Abrir o PR em rascunho** no primeiro commit, contra a `dev`.
3. **Executar** no código e, se a entrega mudou uma regra, um contrato ou uma decisão documentada, em `docs/`, no mesmo PR.
4. **Comprovar** cada critério de aceite na descrição do PR: o arquivo, o trecho ou o teste que comprova o item. Os critérios **não são marcados** no arquivo da Task, e o índice das [Tasks do SURA](../09-tasks/README.md) não tem coluna de situação.
5. **Revisar e fazer o merge**, conforme a seção 8. O status da tarefa é atualizado no Suricato pelo webhook do GitHub.

A Task está concluída quando atende à [Definição de Pronto](definicoes-de-pronto-e-preparado.md#1-definição-de-pronto). Se um critério ficar travado há mais de 3 dias úteis, ele sai da Task e vira tarefa de continuação, com aprovação de quem responde pelo papel de PO num comentário.

## 6. Retoque

O Retoque fica fora do Spec Kit. Ele tem só a tarefa no Suricato, com "o quê", "onde" e "pronto quando", conforme o [modelo de Retoque](../../templates/retoque.md), e vai numa branch `fix/<chave>-<nome>`, com 1 critério de aceite comprovado na descrição do PR.

## 7. Tarefa técnica

Trabalho sem funcionalidade para o usuário — contratação ou escolha de fornecedor, provisionamento de infraestrutura e manutenção do acervo ou do repositório — fica fora do Spec Kit. Ele tem a tarefa no Suricato e vai numa branch `chore/<chave>-<nome>`. Uma Task não iniciada que seja tarefa técnica segue no próprio arquivo, com os critérios dele; sem Task, os critérios ficam na tarefa no Suricato. A comprovação vai na descrição do PR.

## 8. Revisão e merge

Os revisores conferem, em cada PR:

- o diff;
- se cada critério tem evidência na descrição do PR.

Depois de 1 aprovação de alguém que não seja o autor, o autor faz o merge e resolve os conflitos, em até 1 dia útil. O PR de um ADR é revisado como qualquer outro: quem revisa confere se a decisão contradiz outro ADR, um contrato ou uma regra vigente, conforme a decisão 2 do [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md#decisão).

## 9. Verificação antes de pedir revisão

- [ ] A branch foi criada a partir da `dev` atualizada.
- [ ] O PR está em rascunho, mira a `dev` e cita a chave da tarefa.
- [ ] Cada critério de aceite tem evidência na descrição do PR.
- [ ] A Definição de Pronto foi atendida.
- [ ] A descrição do PR diz quem deve aprovar.

## 10. Tasks aprovadas antes do ADR-032

Algumas Tasks escritas antes do [ADR-032](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md) pedem entregáveis em `rascunhos/` ou com `status: rascunho`: a `TASK-DOC-016`, a `TASK-DOC-023` e a `TASK-DOC-028`. Elas ficam como estão; quando alguém pegar uma delas, vale a regra nova: o entregável é escrito direto em `docs/`, e a aprovação é o merge.

## 11. Referências

- [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md)
- [ADR-038 — Monorepo do SURA](../02-arquitetura/adrs/ADR-038-monorepo-do-sura.md)
- [ADR-039 — Spec-Driven Development com o Spec Kit](../02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md)
- [Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md)
- [Guia de tarefas no Suricato](guia-de-tarefas-no-suricato.md)
- [Definições de Pronto e de Preparado](definicoes-de-pronto-e-preparado.md)
- [Tasks do SURA](../09-tasks/README.md)
- [Convenções do vault Obsidian](convencoes-do-vault-obsidian.md)
