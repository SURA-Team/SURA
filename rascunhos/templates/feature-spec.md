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

# Template — Feature Spec

Use este template em `docs/03-modulos/<modulo>/features/feat-<modulo>-<NNN>-<titulo>.md`. A Feature Spec descreve **o comportamento de uma funcionalidade**, não sua implementação.

Antes de criar, pesquise o maior número já usado no prefixo `FEAT-<MODULO>-` e continue a sequência. Não reutilize identificadores removidos.

> **PENDENTE:** destino deste modelo é `templates/feature-spec.md`, após validação humana.

```markdown
---
tipo: feature
status: em-revisao
identificador: FEAT-<MODULO>-<NNN>
modulo: <modulo>
area: produto
atualizado_em: AAAA-MM-DD
aprovado_por:
aprovado_em:
tags:
  - tipo/feature
  - status/em-revisao
  - modulo/<modulo>
  - area/produto
---

# FEAT-<MODULO>-<NNN> — <Título>

## Objetivo

## Atores

## Pré-condições

## Fluxo principal

## Fluxos alternativos e exceções

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-<MODULO>-NN` | <como a regra se aplica aqui> |

## Estados e validações

## Critérios de aceite

- [ ] <condição objetiva e verificável>
- [ ] <condição de erro relevante>

## Referências

- [Contrato OpenAPI de <Módulo>](../../../04-contratos/openapi/<arquivo>.yaml), operação `<operationId>`
- [Overview de <Módulo>](../README.md)
- [HLD do módulo de <Módulo>, seção N](../hld-do-modulo.md#n-titulo)
- [ADR-NNN — <Título>](../../../02-arquitetura/adrs/<arquivo>.md) (status: Proposto)

## Pendências

> **PENDENTE:** <informação que depende de decisão humana>

---

**Área:** [Produto](../../../00-governanca/areas/area-produto.md) · **Módulo:** [<Nome do Módulo>](../../../00-governanca/areas/modulo-<modulo>.md)
```

Regras de preenchimento:

- critérios de aceite são checklist, objetivos e verificáveis: evite "funcionar corretamente" ou "ter boa performance";
- não reproduza o enunciado completo de uma regra: cite `RN-<MODULO>-NN` e acrescente só o que muda nesta feature;
- detalhes de arquitetura e de implementação ficam no HLD, no contrato ou na task;
- ao citar uma seção de outro documento, aponte para a âncora dela.

---

**Área:** [Governança](../../docs/00-governanca/areas/area-governanca.md)
