---
tipo: governanca
status: aprovado
area: governanca
atualizado_em: 2026-11-23
tags:
  - tipo/governanca
  - status/aprovado
  - area/governanca
---

# Definições de Pronto e de Preparado

Duas listas curtas que valem para toda Tarefa. O que está aqui não se repete nos critérios de aceite de cada Tarefa.

## 1. Definição de Pronto

Uma Tarefa está pronta quando:

- [ ] os testes e o CI estão verdes;
- [ ] o contrato está sincronizado com o código;
- [ ] numa spec, cada cenário de aceite tem teste automatizado ou, quando não der, a verificação manual descrita na descrição do PR;
- [ ] o PR recebeu 1 aprovação de alguém que não é o autor e o merge do autor, conforme o [ADR-032 — Quem decide e como se aprova](../02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md);
- [ ] o documento de referência foi atualizado, se uma regra mudou.

## 2. Definição de Preparado

Uma Tarefa pode começar quando:

- [ ] as dependências estão concluídas;
- [ ] os critérios de aceite podem ser comprovados no ambiente que existe hoje;
- [ ] numa spec, o `spec.md` e o `plan.md` já receberam merge na `dev`, sem `[NEEDS CLARIFICATION]` em aberto.

## 3. Critérios de aceite

- Na spec, são os cenários de aceite das histórias de usuário, sem limite de quantidade, conforme o [ADR-039 — Spec-Driven Development com o Spec Kit](../02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md). Na Task em andamento, são os do arquivo da Task. Na tarefa técnica, os da Task, quando houver, ou os da tarefa no Suricato. No Retoque, 1; no Épico, nenhum.
- Critério que depende de outra tarefa é dependência, não critério.
- Use o formato Dado / Quando / Então quando couber.
- Critério travado há mais de 3 dias úteis sai da Task ou da spec e vira tarefa ou spec de continuação, com aprovação de quem responde pelo papel de PO num comentário.

## 4. Referências

- [Guia de tarefas no Suricato](guia-de-tarefas-no-suricato.md)
- [Modelo de Task](../../templates/task.md)
- [Modelo de Retoque](../../templates/retoque.md)
