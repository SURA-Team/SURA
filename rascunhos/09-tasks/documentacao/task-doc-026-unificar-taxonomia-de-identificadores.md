---
tipo: task
status: rascunho
identificador: TASK-DOC-026
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-03
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-03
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

Áreas de Governança e Documentação. A [seção 12 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#12-pendências-para-evolução) registra a divergência: as [regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) usam `RB-GCA-<NN>` e agrupam Cadastros, Acessos e Arquivos como um módulo único, enquanto o [Guia para agentes de IA](../../00-governanca/guia-para-agentes-de-ia.md#10-identificadores-e-rastreabilidade) usa `RN-<MODULO>-<NN>` e o HLD trata seis módulos separados.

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

- [Guia para agentes de IA, seção 10](../../00-governanca/guia-para-agentes-de-ia.md#10-identificadores-e-rastreabilidade);
- [Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md), seção 7;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md);
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- [Casos de uso de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/casos-de-uso.md).

## Requisitos e entregáveis

- Nenhum identificador novo reaproveita número de regra removida;
- uma regra que pertença a mais de um módulo é atribuída ao módulo dono do dado, conforme o [ADR-001](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- entregáveis: regras convertidas, tabela de correspondência e documentos citantes atualizados, todos em `rascunhos/`, espelhando o caminho de destino.

## Critérios de aceite

- [x] Nenhuma regra usa o prefixo `RB-GCA` como identificador vigente.
- [x] Cada regra convertida tem módulo atribuído entre Estrutura Organizacional, Usuários e Arquivos.
- [x] A tabela de correspondência liga cada identificador antigo ao novo, sem omissão.
- [ ] Uma busca por `RB-GCA` no acervo retorna apenas a tabela de correspondência.
- [x] Matriz de permissões, casos de uso e contratos citam os identificadores novos.
- [x] Nenhuma citação a regra ficou apontando para identificador inexistente.
- [x] A seção 12 do HLD geral não lista mais a divergência de taxonomia.
- [x] O conteúdo das regras é idêntico ao anterior, verificado por comparação.

## Pendências

> **PENDENTE:** a busca por `RB-GCA` no acervo retorna a seção 25 das [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md#25-correspondência-de-identificadores) e as seis menções desta própria Task, que descrevem a conversão. O critério permanece desmarcado e a Task não recebe `execucao: concluida` até a decisão de quem aprovou a Task, Eduardo Kipper: aceitar o texto desta Task como registro histórico ou revisá-lo.

> **PENDENTE:** a matriz de permissões e os casos de uso de Estrutura Organizacional não citavam regras por identificador, nem no padrão antigo nem no novo; não havia citação a atualizar neles. O contrato de Estrutura Organizacional passou a citar `RN-ORG-<NN>` e `RN-USER-<NN>`. Acrescentar citações de regra nesses documentos seria alteração de conteúdo, fora do escopo desta Task.

> **PENDENTE:** a seção 12 do HLD geral pedia decidir a convenção de identificadores e a taxonomia de módulos. Por decisão do responsável, Guilherme Fischer, em 2026-10-03, as siglas são `ORG`, `USER` e `ARQ`, as mesmas das Tasks, com numeração sequencial por módulo e no mínimo dois dígitos. A classificação das 304 regras, 197 de Estrutura Organizacional e 107 de Usuários, foi revisada por ele na mesma data.

> **PENDENTE:** a Task pede os entregáveis em `rascunhos/`. Por decisão do responsável, as Regras de negócio e o contrato de Estrutura Organizacional, ambos `em-revisao`, foram editados no lugar, conforme o Guia de execução de tasks; o HLD geral, aprovado, passou por rascunho e promoção.

---

**Área:** [Documentação](../../00-governanca/areas/area-documentacao.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
