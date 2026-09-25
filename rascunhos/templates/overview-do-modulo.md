---
tipo: modelo
status: rascunho
area: governanca
atualizado_em: 2026-09-23
aprovado_por: Eduardo Kipper
aprovado_em:
tags:
  - tipo/modelo
  - status/rascunho
  - area/governanca
---

# Template — Overview do módulo

Use este template no `README.md` de um módulo, em `docs/03-modulos/<modulo>/`. O Overview responde **o que o módulo é**; o índice dos documentos dele fica no mapa do módulo, em `docs/00-governanca/areas/modulo-<modulo>.md`.

> **PENDENTE:** destino deste modelo é `templates/overview-do-modulo.md`, após validação humana.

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

O índice completo do módulo está em [Módulo — <Nome do Módulo>](../../00-governanca/areas/modulo-<modulo>.md).

As referências abaixo afetam o módulo e não aparecem em nenhuma outra seção deste documento:

- <link>

## Pendências

> **PENDENTE:** <informação que depende de decisão humana>

---

**Área:** [Produto](../../00-governanca/areas/area-produto.md) · **Módulo:** [<Nome do Módulo>](../../00-governanca/areas/modulo-<modulo>.md)
```

Regras de preenchimento:

- o Overview não enumera ADRs, contratos e tasks: isso é catálogo e pertence ao mapa do módulo;
- o que sustenta uma afirmação fica junto da afirmação, com o identificador citado no texto;
- cite requisitos e regras por identificador, sem reproduzir o enunciado completo;
- mantenha o documento entre 1 e 5 páginas.

---

**Área:** [Governança](../../docs/00-governanca/areas/area-governanca.md)
