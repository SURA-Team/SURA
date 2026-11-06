---
tipo: modelo
status: aprovado
area: governanca
atualizado_em: 2026-11-06
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-28
tags:
  - tipo/modelo
  - status/aprovado
  - area/governanca
---

# Template — ADR

Use este template em `docs/02-arquitetura/adrs/ADR-<NNN>-<titulo>.md` para registrar uma decisão arquitetural relevante, seu contexto e suas consequências.

Um ADR que decide algo de um módulo específico recebe `modulo` e a tag `modulo/<modulo>`. Um ADR que vale para todo o SURA permanece sem `modulo`.

Só decisões de mão única viram ADR, de 1 página. O ADR nasce com `decisao: aceito` no PR: a decisão já foi confirmada na reunião semanal de sexta, e o merge é a aceitação, conforme o [ADR-032 — Quem decide e como se aprova](../docs/02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md).

```markdown
---
tipo: adr
status: aprovado
identificador: ADR-<NNN>
decisao: aceito
modulo: <modulo, quando a decisão for de um módulo>
area: arquitetura
atualizado_em: AAAA-MM-DD
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/<modulo>
  - area/arquitetura
---

# ADR-<NNN> — <Título>

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | AAAA-MM-DD |
| Decisores | <quem decide, conforme o ADR-032> |
| Decisão na página | <id `DOC-xxx`, `ORG-xxx` ou `DEC-xxx`> na [Decisões SURA](https://claude.ai/artifact/Mq3T7q7YRgSxdLgKb13oto) |

## Contexto

<o problema, as forças em jogo e as fontes que o evidenciam>

## Decisão

<a decisão confirmada, em texto afirmativo>

## Consequências

<efeitos sobre contratos, módulos, operação e evolução>

## Alternativas consideradas

<somente as alternativas efetivamente avaliadas>

## Referências

- <documento que motivou ou que é afetado pela decisão>
```

Regras de preenchimento:

- remova a linha `modulo` quando a decisão for transversal;
- registre em "Alternativas consideradas" apenas o que foi realmente comparado; se não houve comparação, diga isso;
- ao citar uma seção de outro documento, aponte para a âncora dela.
