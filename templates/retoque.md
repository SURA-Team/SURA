---
tipo: modelo
status: aprovado
area: governanca
atualizado_em: 2026-11-06
tags:
  - tipo/modelo
  - status/aprovado
  - area/governanca
---

# Template — Retoque

Use este template para um ajuste pequeno de cor, texto, espaçamento ou bug visual. O Retoque fica só na tarefa do Suricato: não gera documento em `docs/`.

Se a mudança altera comportamento, regra ou dado, ela deixa de ser Retoque e vira Tarefa, com o [modelo de Task](task.md).

```markdown
**O quê:** <o ajuste, em uma frase>

**Onde:** <tela, componente ou arquivo>

**Pronto quando:**

- [ ] <uma única condição verificável>
```

Regras de preenchimento:

- exatamente 1 critério em "Pronto quando";
- o que vale para toda tarefa está na [Definição de Pronto](../docs/00-governanca/definicoes-de-pronto-e-preparado.md) e não se repete aqui;
- o restante segue o [Guia de tarefas no Suricato](../docs/00-governanca/guia-de-tarefas-no-suricato.md).
