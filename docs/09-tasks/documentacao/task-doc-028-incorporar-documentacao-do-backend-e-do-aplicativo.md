---
tipo: task
status: aprovado
identificador: TASK-DOC-028
execucao:
area: documentacao
atualizado_em: 2026-09-25
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-25
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
---

# TASK-DOC-028 — Incorporar a documentação do backend e do aplicativo ao `docs-sura`

## Objetivo

Classificar os documentos das pastas `docs/` do backend `SURA` e do aplicativo `sura-app`, trazendo para `rascunhos/` somente o que ainda não tem equivalente no acervo, cada um com uma Task que o atualize ou o finalize.

## Contexto

Categoria: documentação. Área de origem: documentação técnica compartilhada.

Uma inspeção em 2026-09-25 encontrou 28 arquivos: 20 em `SURA/docs/`, entre eles sete diagramas em PDF, e 8 em `sura-app/docs/`. Parte desse conteúdo já está no acervo do `docs-sura` e parte está obsoleta. Cada arquivo recebe um dos tratamentos:

| Situação | Tratamento |
| --- | --- |
| Já incorporado | Não é trazido; aponta o documento de `docs/` que já o contém. |
| Obsoleto com substituto | Não é trazido; aponta o documento de `docs/` que o substitui. |
| Obsoleto sem substituto | Vai para `rascunhos/` com uma Task de atualização. |
| Vigente sem equivalente | Vai para `rascunhos/` com uma Task de finalização. |

Os documentos de origem não valem como requisito, contrato ou decisão por terem sido trazidos ao `docs-sura`.

## Escopo

- Mapear cada arquivo de `SURA/docs/` e `sura-app/docs/` com tipo documental, área, módulo quando aplicável e situação.
- Para os obsoletos, registrar o motivo, indicando o documento ou a decisão de `docs/` com que divergem.
- Criar em `rascunhos/`, no caminho espelhado do destino em `docs/`, os documentos obsoletos sem substituto e os vigentes sem equivalente, em Markdown, conforme as convenções do vault e com a proveniência: repositório, caminho de origem e data.
- Anexar os PDFs aos documentos Markdown correspondentes.
- Criar em `rascunhos/09-tasks/documentacao/` uma Task para cada documento levado a `rascunhos/` e incluí-la no índice das [Tasks do SURA](../README.md).

## Fora do escopo

- Alterar ou remover arquivos nos repositórios `SURA` e `sura-app`.
- Migrar arquivos fora das pastas `docs/` de origem.
- Resolver divergências encontradas; elas ficam registradas no mapeamento.
- Recriar diagramas editáveis a partir dos PDFs.

## Regras e referências

- [Guia para agentes de IA](../../00-governanca/guia-para-agentes-de-ia.md), com `status: em-revisao`, para criação em `rascunhos/` e tratamento de conflitos.
- [Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md), com `status: em-revisao`, para propriedades, tags, links e rodapés.
- [Tasks do SURA](../README.md), com `status: em-revisao`, para a criação das Tasks vinculadas.

## Entregáveis

- Mapeamento dos 28 arquivos, registrado como evidência de execução.
- Documentos em `rascunhos/` para os itens sem equivalente no acervo.
- Uma Task de atualização ou finalização por documento levado a `rascunhos/`.

## Critérios de aceite

- [ ] Todos os arquivos de `SURA/docs/` e `sura-app/docs/` aparecem no mapeamento com uma das quatro situações; diferenças em relação aos 28 arquivos previstos estão justificadas.
- [ ] Itens já incorporados ou obsoletos com substituto apontam o documento de `docs/` correspondente por link relativo e não têm cópia em `rascunhos/`.
- [ ] Itens obsoletos registram o motivo da obsolescência.
- [ ] Itens obsoletos sem substituto ou vigentes sem equivalente têm documento em `rascunhos/`, com propriedades, tags, rodapé e proveniência.
- [ ] Cada documento levado a `rascunhos/` tem uma Task vinculada, citada no mapeamento e incluída no índice das Tasks.
- [ ] Os sete PDFs estão anexados a documentos Markdown ou têm justificativa para outro tratamento.
- [ ] Nenhum documento de `docs/` com `status: aprovado` foi alterado e nenhum arquivo dos repositórios de origem foi modificado.

## Pendências

Nenhuma pendência registrada para esta Task.
