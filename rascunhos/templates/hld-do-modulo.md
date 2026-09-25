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

# Template — HLD do módulo

Use este template em `docs/03-modulos/<modulo>/hld-do-modulo.md`. O HLD é de **arquitetura**, ainda que fique na pasta do módulo: `area: arquitetura` e sub-área `modulo: <modulo>`.

Os títulos são numerados de propósito: outros documentos citam "seção 6.1" e apontam para a âncora correspondente. Ao renumerar, revise as âncoras que apontam para este documento.

> **PENDENTE:** destino deste modelo é `templates/hld-do-modulo.md`, após validação humana.

```markdown
---
tipo: hld
aliases:
  - HLD do módulo — <Nome do Módulo>
  - HLD <forma curta>
status: em-revisao
modulo: <modulo>
area: arquitetura
atualizado_em: AAAA-MM-DD
aprovado_por:
aprovado_em:
tags:
  - tipo/hld
  - status/em-revisao
  - modulo/<modulo>
  - area/arquitetura
---

# HLD do módulo — <Nome do Módulo>

## Controle do documento

| Campo | Valor |
| --- | --- |
| Documento | High-Level Design (HLD) do módulo de <Nome do Módulo> |
| Versão | 0.1 |
| Status | Em revisão |
| Data da revisão | AAAA-MM-DD |
| Fonte inicial | <origem do conteúdo> |
| Público-alvo | <quem lê> |

## 1. Objetivo

Este documento apresenta a arquitetura de alto nível do serviço de <Nome do Módulo>.

Ele complementa o [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md) e não substitui o [Overview de <Nome do Módulo>](README.md), os requisitos, as regras, os ADRs ou os contratos.

## 2. Escopo

### Incluído

- <item>

### Fora do escopo

- <item>

## 3. Componentes

### 3.1 Visão lógica

## 4. Dados em alto nível

## 5. <Assunto próprio do módulo>

## 6. Fluxos principais

### 6.1 <Fluxo>

## 7. Interfaces

## 8. Segurança

## 9. Autorização

## 10. Auditoria e observabilidade

## 11. Disponibilidade e desempenho

## 12. Decisões relacionadas

| ADR | Assunto | Status |
| --- | --- | --- |
| [ADR-NNN](../../02-arquitetura/adrs/<arquivo>.md) | <assunto> | <Proposto> |

## 13. Riscos

## 14. Evoluções previstas

## 15. Pendências

> **PENDENTE:** <informação que depende de decisão humana>

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [<Nome do Módulo>](../../00-governanca/areas/modulo-<modulo>.md)
```

Regras de preenchimento:

- não inclua payloads completos, regras detalhadas de feature nem instruções de implementação: isso pertence aos contratos, às regras de negócio e às tasks;
- mantenha o documento em até 10 páginas;
- ao citar uma seção de outro documento, aponte para a âncora dela.

---

**Área:** [Governança](../../docs/00-governanca/areas/area-governanca.md)
