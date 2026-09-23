---
tipo: indice
status: rascunho
area: governanca
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/rascunho
  - area/governanca
---

# Rascunhos

Esta pasta guarda os documentos **em elaboração**. Nada aqui vale como decisão do SURA.

Todo documento novo nasce aqui, seja escrito por uma pessoa ou por um agente de IA, e só chega a `docs/` depois de validação humana.

## Regra curta

| Pasta | O que é | Como os agentes de IA devem usar |
| --- | --- | --- |
| `docs/` | Acervo do projeto, sob curadoria | **Fonte de contexto.** Respeitar o `status` de cada documento |
| `rascunhos/` | Documentos em elaboração | **Destino da escrita.** Nunca usar como fonte de decisão |

Um agente **não** deve citar um documento desta pasta como se fosse requisito, regra, contrato ou decisão aprovada.

## Organização

Espelhe o caminho de destino dentro de `docs/`, para que a promoção seja apenas um movimento de arquivo:

```text
rascunhos/
└── 03-modulos/
    └── autenticacao-e-acessos/
        └── features/
            └── feat-auth-009-<titulo>.md
```

Quando o destino ainda não estiver definido, deixe o arquivo na raiz de `rascunhos/` e registre o destino pretendido como `PENDENTE` no próprio documento.

## Fluxo de aprovação

1. **Elaboração** — o documento é criado aqui com `status: rascunho`.
2. **Revisão humana** — uma pessoa responsável lê o documento, confere fontes, pendências e links.
3. **Ajuste** — as correções são feitas ainda nesta pasta.
4. **Aprovação** — a pessoa preenche `aprovado_por` e `aprovado_em` e altera `status` para `aprovado`.
5. **Promoção** — o arquivo é movido para o local correspondente em `docs/` e os links afetados são atualizados.

Um documento que chegue a `docs/` sem os campos `aprovado_por` e `aprovado_em` preenchidos está fora do fluxo e deve ser corrigido ou devolvido.

## Devolução

Um documento reprovado volta para `rascunhos/` com `status: rascunho`, mantendo o histórico no Git. O motivo da devolução deve ser registrado no próprio documento, em `Pendências`.

## Referências

- [Convenções do vault Obsidian](../docs/00-governanca/convencoes-do-vault-obsidian.md)
- [Guia para agentes de IA](../docs/00-governanca/guia-para-agentes-de-ia.md)
- [Instruções dos agentes](../AGENTS.md)

---

**Área:** [Governança](../docs/00-governanca/areas/area-governanca.md)
