---
tipo: indice
status: aprovado
area: governanca
atualizado_em: 2026-09-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-29
tags:
  - tipo/indice
  - status/aprovado
  - area/governanca
---

# Rascunhos

Esta pasta guarda os documentos **em elaboração**. Nada aqui vale como decisão do SURA.

Todo documento novo nasce aqui, seja escrito por uma pessoa ou por um agente de IA, e só chega a `docs/` depois de validação humana.

Esta pasta existe apenas nas branches de trabalho. Na `main`, ela guarda somente este README: todo documento chega à `main` já aprovado e em `docs/`, conforme o [Fluxo de alteração do acervo](../docs/00-governanca/fluxo-de-alteracao-do-acervo.md).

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

Tudo acontece na branch de trabalho, antes do pull request:

1. **Elaboração** — o documento é criado aqui com `status: rascunho`.
2. **Revisão do autor** — o autor, que em uma Task é o responsável por ela, lê o documento e confere fontes, pendências e links.
3. **Ajuste** — as correções são feitas ainda nesta pasta.
4. **Aprovação** — o autor preenche `aprovado_por` e `aprovado_em`.
5. **Promoção** — o arquivo é movido para o local correspondente em `docs/`, com `status: aprovado`, e os links afetados são atualizados.
6. **Pull request** — os revisores aprovam o PR, e o revisor de merge resolve os conflitos, quando houver, e faz o merge.

Um documento que chegue a `docs/` sem os campos `aprovado_por` e `aprovado_em` preenchidos está fora do fluxo e deve ser corrigido antes do pull request.

## Correção e retirada

Como esta pasta não existe na `main`, um documento já promovido não volta para cá. A correção é feita como alteração de documento aprovado, em uma nova branch, e a retirada, pela aplicação de `status: obsoleto`, conforme a [seção 6 do Fluxo de alteração do acervo](../docs/00-governanca/fluxo-de-alteracao-do-acervo.md#6-correções-e-retiradas-depois-do-merge).

## Referências

- [Fluxo de alteração do acervo](../docs/00-governanca/fluxo-de-alteracao-do-acervo.md)
- [Guia de execução de tasks](../docs/00-governanca/guia-de-execucao-de-tasks.md)
- [Convenções do vault Obsidian](../docs/00-governanca/convencoes-do-vault-obsidian.md)
- [Guia para agentes de IA](../docs/00-governanca/guia-para-agentes-de-ia.md)
- [Instruções dos agentes](../AGENTS.md)
