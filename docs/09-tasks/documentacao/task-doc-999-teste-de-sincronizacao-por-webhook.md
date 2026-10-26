---
tipo: task
status: aprovado
identificador: TASK-DOC-999
area: documentacao
atualizado_em: 2026-10-26
tags:
  - tipo/task
  - area/documentacao
  - status/aprovado
---

# TASK-DOC-999 — Teste da sincronização por webhook com o Suricato

> **Task de teste.** Serve só para verificar que uma Task nova na `main` aparece no Suricato pelo webhook, sem GitHub Actions. Deve ser removida depois do teste: ao sair do repositório, ela é cancelada no Suricato automaticamente.

## Objetivo

Confirmar que a sincronização por webhook cria, atualiza e cancela tarefas no Suricato.

## Critérios de aceite

- [ ] Depois do merge deste PR, a TASK-DOC-999 aparece no Suricato, na lista Documentação da pasta docs-sura.
- [ ] Alterar este arquivo na `main` atualiza o título ou a descrição da tarefa no Suricato.
- [ ] Remover este arquivo da `main` cancela a tarefa no Suricato.