---
tipo: modelo
status: em-revisao
area: governanca
atualizado_em: 2026-09-21
aprovado_por:
aprovado_em:
tags:
  - tipo/modelo
  - status/em-revisao
  - area/governanca
---

# Template — Requisito não funcional

Use este template para registrar **uma única qualidade ou restrição técnica**. Separe disponibilidade, desempenho, segurança, privacidade, auditoria e outras dimensões que possam ser medidas ou decididas independentemente.

```markdown
### RNF-<CATEGORIA>-<NN> — <Qualidade ou restrição>

<Componente ou processo> deve <uma única qualidade ou restrição verificável>.

Medição: <métrica, percentil, carga, ambiente ou método aplicável>.

Referência relacionada: [<Documento ou ADR>](<caminho-relativo>).

> **PENDENTE:** <métrica, limite ou decisão necessária ainda não definida>.
```

Remova linhas de medição, referência ou pendência quando não forem aplicáveis. Quando a métrica ainda não estiver aprovada, mantenha-a como `PENDENTE` em vez de assumir um valor.

---

**Área:** [Governança](../docs/00-governanca/areas/area-governanca.md)
