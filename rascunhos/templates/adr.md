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

# Template — ADR

Use este template em `docs/02-arquitetura/adrs/ADR-<NNN>-<titulo>.md` para registrar uma decisão arquitetural relevante, seu contexto e suas consequências.

Um ADR que decide algo de um módulo específico recebe `modulo` e entra no mapa daquele módulo. Um ADR que vale para todo o SURA permanece sem `modulo`.

Nunca registre a decisão como `Aceito` sem confirmação ou evidência de aprovação: `status` diz se o documento foi validado, e `decisao` diz se a decisão foi aceita.

> **PENDENTE:** destino deste modelo é `templates/adr.md`, após validação humana.

```markdown
---
tipo: adr
status: em-revisao
identificador: ADR-<NNN>
decisao: proposto
modulo: <modulo, quando a decisão for de um módulo>
area: arquitetura
atualizado_em: AAAA-MM-DD
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - modulo/<modulo>
  - area/arquitetura
---

# ADR-<NNN> — <Título>

| Campo | Valor |
| --- | --- |
| Status | Proposto |
| Data | AAAA-MM-DD |
| Decisores | PENDENTE |

## Contexto

<o problema, as forças em jogo e as fontes que o evidenciam>

## Decisão

<a decisão proposta, em texto afirmativo>

> **PENDENTE:** aprovar a decisão proposta acima.

## Consequências

<efeitos sobre contratos, módulos, operação e evolução>

## Alternativas consideradas

<somente as alternativas efetivamente avaliadas>

## Referências

- <documento que motivou ou que é afetado pela decisão>

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [<Nome do Módulo>](../../00-governanca/areas/modulo-<modulo>.md)
```

Regras de preenchimento:

- remova a linha `modulo` e o rodapé de módulo quando a decisão for transversal;
- registre em "Alternativas consideradas" apenas o que foi realmente comparado; se não houve comparação, diga isso;
- ao citar uma seção de outro documento, aponte para a âncora dela;
- registre o ADR novo no [mapa de Arquitetura](../../docs/00-governanca/areas/area-arquitetura.md) e, quando houver módulo, no mapa do módulo.

---

**Área:** [Governança](../../docs/00-governanca/areas/area-governanca.md)
