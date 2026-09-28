---
tipo: modelo
status: aprovado
area: governanca
atualizado_em: 2026-09-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-28
tags:
  - tipo/modelo
  - status/aprovado
  - area/governanca
---

# Template — Overview do módulo

Use este template no `README.md` de um módulo, em `docs/03-modulos/<modulo>/`. O Overview responde **o que o módulo é**; os documentos relacionados são localizados pela propriedade `modulo`, pela tag `modulo/<modulo>`, por identificadores e por links diretos.

```markdown
---
tipo: overview
aliases:
  - <Nome do Módulo>
  - Overview de <Nome do Módulo>
status: em-revisao
modulo: <modulo>
area: produto
atualizado_em: AAAA-MM-DD
aprovado_por:
aprovado_em:
tags:
  - tipo/overview
  - status/em-revisao
  - modulo/<modulo>
  - area/produto
---

# <Nome do Módulo>

## Objetivo

<o problema que o módulo resolve, em um parágrafo>

## Limites e responsabilidades

### Responsabilidades do módulo

- <responsabilidade>

### Fora dos limites do módulo

- <responsabilidade de outro módulo, nomeando-o>

## Conceitos principais

| Conceito | Uso no módulo | Fonte ou pendência |
| --- | --- | --- |
| <conceito> | <uso> | <`ADR-NNN` ou `PENDENTE`> |

## Funcionalidades

| Grupo | Requisitos relacionados |
| --- | --- |
| <grupo> | `RF-<MODULO>-NN` |

### Feature Specs

| Feature | Situação da implementação | Documento |
| --- | --- | --- |
| <título> | <situação> | [FEAT-<MODULO>-NNN](features/<arquivo>.md) |

## Integrações

| Dependência | Finalidade | Situação |
| --- | --- | --- |
| <módulo ou serviço> | <finalidade> | <situação ou pendência> |

## Documentos relacionados

As referências abaixo afetam o módulo e não aparecem em nenhuma outra seção deste documento:

- <link>

## Pendências

> **PENDENTE:** <informação que depende de decisão humana>
```

Regras de preenchimento:

- o Overview não precisa enumerar todos os ADRs, contratos e tasks; use propriedades, tags, identificadores e links diretos para localizar documentos relacionados;
- o que sustenta uma afirmação fica junto da afirmação, com o identificador citado no texto;
- cite requisitos e regras por identificador, sem reproduzir o enunciado completo;
- mantenha o documento entre 1 e 5 páginas.
