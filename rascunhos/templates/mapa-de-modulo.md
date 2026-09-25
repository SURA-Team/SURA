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

# Template — Mapa de módulo

Use este template ao criar a sub-área de um módulo, conforme a [seção 5.1 das Convenções do vault Obsidian](../../docs/00-governanca/convencoes-do-vault-obsidian.md#51-sub-áreas-por-módulo). O arquivo fica em `docs/00-governanca/areas/modulo-<modulo>.md`.

O mapa é um índice: ele diz **onde está cada coisa**. O que o módulo é fica no Overview, em `docs/03-modulos/<modulo>/README.md`. Não repita conteúdo entre os dois.

Crie o mapa junto com o primeiro documento do módulo, mesmo que quase tudo esteja faltando: as lacunas viram `PENDENTE` e o mapa passa a servir de checklist da documentação do módulo.

> **PENDENTE:** destino deste modelo é `templates/mapa-de-modulo.md`, após validação humana.

```markdown
---
tipo: indice
aliases:
  - Módulo — <Nome do Módulo>
  - Mapa de <Nome do Módulo>
status: em-revisao
modulo: <modulo>
area: governanca
atualizado_em: AAAA-MM-DD
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/em-revisao
  - area/governanca
  - modulo/<modulo>
---

# Módulo — <Nome do Módulo>

Reúne todos os documentos do módulo, incluindo os que vivem fora de `docs/03-modulos/`: decisões arquiteturais, requisitos não funcionais, contratos, experiência do usuário e tasks.

Este mapa diz **onde está cada coisa**. O que o módulo é está no [Overview de <Nome do Módulo>](../../03-modulos/<modulo>/README.md).

Busca sempre atualizada: `tag:#modulo/<modulo>`

## Por onde começar

| Se você precisa | Abra |
| --- | --- |
| Entender o que o módulo faz | <link> |
| Entender como ele é construído | <link> |
| Implementar uma funcionalidade | <link da Feature Spec> |
| Integrar um cliente | <link do contrato> |

## Documentos do módulo

| Documento | Para que serve | Quando consultar |
| --- | --- | --- |
| <link> | <uma linha> | <uma linha> |

## Feature Specs

| Feature | Situação da implementação |
| --- | --- |
| <link> | <situação> |

## Decisões arquiteturais

| ADR | Assunto |
| --- | --- |
| <link> | <assunto> |

Decisões transversais do SURA que este módulo aplica:

| ADR | Efeito sobre o módulo |
| --- | --- |
| <link> | <efeito> |

## Contratos

- <link>

## Experiência do usuário

- <link>

## Tasks

- <link>

## Arquitetura de referência

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md)

## Mapas vizinhos

- <link de outro mapa de módulo relacionado>
- [Mapa das áreas](README.md)
```

Regras de preenchimento:

- o primeiro alias é igual ao H1;
- seções sem documento permanecem com `PENDENTE`, em vez de serem removidas: a ausência é informação;
- separe as decisões do módulo das decisões transversais que ele apenas aplica;
- o mapa não tem rodapé de área, como os demais mapas;
- registre o mapa novo em [Mapa das áreas](../../docs/00-governanca/areas/README.md).

---

**Área:** [Governança](../../docs/00-governanca/areas/area-governanca.md)
