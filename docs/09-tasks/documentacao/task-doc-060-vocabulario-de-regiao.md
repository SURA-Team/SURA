---
tipo: task
status: obsoleto
identificador: TASK-DOC-060
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-23
tags:
  - tipo/task
  - status/obsoleto
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-060 — Definir o vocabulário de região

Substituída pela spec specs/005-propriedades/ (ADR-039).

## Objetivo

Levar ao PO a decisão sobre os valores, os rótulos e a regra de derivação da região da propriedade, e registrá-la no contrato, nas regras e na especificação de Estrutura Organizacional.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

- O frame PROP 01.10 da REVIEW TELAS mostra as opções do filtro como "Região — PENDENTE".
- O [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) tem `region` como `PENDENTE` (linhas 103 e 2416).
- O aplicativo fixa `north`, `northeast`, `midwest`, `southeast` e `south` no código (`sura-app`, `property-list-filters.js:25-43`), e o backend tem valores próprios (`SURA`, org-api, `schemas/property.py:134` e `domain/brazilian_states.py:3`), sem fonte documental.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-060-vocabulario-de-regiao`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levar ao PO as perguntas da seção Pendências e registrar as respostas, com quem decidiu e a data;
- registrar no contrato o enum de `region` ou a exposição dos valores por `form-options`, substituindo os `PENDENTE` das linhas 103 e 2416;
- registrar a regra de derivação, se houver, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), com identificador novo;
- registrar os rótulos e as opções do filtro "Região" na [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md);
- propor as novas versões dos documentos `aprovado` em `rascunhos/`, no caminho espelhado; editar as regras de negócio no lugar.

## Fora do escopo

- Adotar os valores hoje fixados no código sem decisão;
- a implementação, na TASK-ORG-053 (backend) e na TASK-ORG-065 (aplicativo).

## Regras e referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), propriedade `region` e operação de opções de formulário;
- [FEAT-ORG-007 — Busca de propriedades, setores e cargos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md);
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 5.1.

## Dependências

- Decisão do PO;
- destrava a TASK-ORG-053 e a parte de região da TASK-ORG-065;
- afeta a Task visual [TASK-ORG-029](../../../docs/09-tasks/frontend/task-org-029-atualizar-a-lista-de-propriedades.md), que já exige o filtro.

## Critérios de aceite

- [ ] Os valores de `region` e os rótulos exibidos estão registrados, com quem decidiu e a data.
- [ ] A regra de derivação (por exemplo, a partir da UF) está registrada como regra de negócio, ou a decisão de a região ser informada manualmente está registrada.
- [ ] O contrato expõe os valores como enum de `region` ou por `form-options`, sem os `PENDENTE` das linhas 103 e 2416.
- [ ] A especificação lista as opções do filtro "Região" da lista de propriedades.

## Pendências

> **PENDENTE:** valores e rótulos de região (PO). Registro no Contrato OpenAPI de Estrutura Organizacional.

> **PENDENTE:** região derivada da UF ou informada no cadastro (PO). Registro nas regras de negócio.

> **PENDENTE:** valores como enum no contrato ou expostos por `form-options` (Tech Lead).
