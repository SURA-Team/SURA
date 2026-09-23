---
tipo: task
status: rascunho
identificador: TASK-DOC-026
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-026 — Unificar a taxonomia de identificadores

## Objetivo

Converter as regras de negócio de Estrutura Organizacional do padrão `RB-GCA-<NN>` para o padrão `RN-<MODULO>-<NN>` do guia, preservando uma tabela de correspondência.

## Contexto

Áreas de Governança e Documentação. A [seção 12 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#12-pendências-para-evolução) registra a divergência: as [regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) usam `RB-GCA-<NN>` e agrupam Cadastros, Acessos e Arquivos como um módulo único, enquanto o [Guia para agentes de IA](../../../docs/00-governanca/guia-para-agentes-de-ia.md#10-identificadores-e-rastreabilidade) usa `RN-<MODULO>-<NN>` e o HLD trata seis módulos separados.

Convivendo, os dois padrões obrigam quem busca uma regra a conhecer as duas formas — e a busca por identificador é justamente o mecanismo que o acervo usa para ligar afirmação e fonte.

A decisão está tomada: **vale o padrão do guia**.

## Escopo

- Converter cada regra `RB-GCA-<NN>` para `RN-<MODULO>-<NN>`, atribuindo o módulo correto entre Estrutura Organizacional, Usuários e Arquivos;
- produzir tabela de correspondência do identificador antigo para o novo, mantida no próprio documento de regras;
- atualizar todas as citações a `RB-GCA` no acervo, incluindo matriz de permissões, casos de uso e contratos;
- remover a divergência da lista da seção 12 do HLD geral.

## Fora do escopo

- Alterar o conteúdo das regras: esta é uma conversão de identificador, não uma revisão de regra;
- criar regras para os módulos que ainda não têm documentação;
- glossário, tratado na [TASK-DOC-023](task-doc-023-criar-glossario-do-vault.md).

## Regras e referências

- [Guia para agentes de IA, seção 10](../../../docs/00-governanca/guia-para-agentes-de-ia.md#10-identificadores-e-rastreabilidade);
- [Convenções do vault Obsidian](../../../docs/00-governanca/convencoes-do-vault-obsidian.md), seção 7;
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md);
- [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- [Casos de uso de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/casos-de-uso.md).

## Requisitos e entregáveis

- Nenhum identificador novo reaproveita número de regra removida;
- uma regra que pertença a mais de um módulo é atribuída ao módulo dono do dado, conforme o [ADR-001](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- entregáveis: regras convertidas, tabela de correspondência e documentos citantes atualizados, todos em `rascunhos/`, espelhando o caminho de destino.

## Critérios de aceite

- [ ] Nenhuma regra usa o prefixo `RB-GCA` como identificador vigente.
- [ ] Cada regra convertida tem módulo atribuído entre Estrutura Organizacional, Usuários e Arquivos.
- [ ] A tabela de correspondência liga cada identificador antigo ao novo, sem omissão.
- [ ] Uma busca por `RB-GCA` no acervo retorna apenas a tabela de correspondência.
- [ ] Matriz de permissões, casos de uso e contratos citam os identificadores novos.
- [ ] Nenhuma citação a regra ficou apontando para identificador inexistente.
- [ ] A seção 12 do HLD geral não lista mais a divergência de taxonomia.
- [ ] O conteúdo das regras é idêntico ao anterior, verificado por comparação.

## Pendências

Nenhuma.

---

**Área:** [Documentação](../../../docs/00-governanca/areas/area-documentacao.md) · **Módulo:** [Estrutura Organizacional](../../../docs/00-governanca/areas/modulo-estrutura-organizacional.md)
