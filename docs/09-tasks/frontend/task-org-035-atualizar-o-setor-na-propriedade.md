---
tipo: task
status: obsoleto
identificador: TASK-ORG-035
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-035 — Atualizar as telas de setor na propriedade conforme a revisão de telas

Substituída pela spec specs/009-setor-na-propriedade/ (ADR-039).

## Objetivo

Atualizar no aplicativo o detalhe do setor dentro de uma propriedade, a troca do responsável e o histórico, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) implementou as telas de propriedades no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção PROPRIEDADES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492). Esta Task leva ao aplicativo a revisão destas telas:

- [PROP 05 · Setor — Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8049)
- [PROP 05.1 · Setor — Editar — Responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8145)
- [PROP 05.2 · Setor — Histórico — Versão A](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8649)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-035-atualizar-o-setor-na-propriedade`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Detalhe do setor na propriedade selecionada, com situação, quantidade de colaboradores e de cargos ativos e **Editar setor**;
- responsável pelo setor e lista de colaboradores do setor;
- **Exportar dados** do setor;
- bloco "Inativar setor nesta propriedade", com a explicação de que os colaboradores precisam ser transferidos antes;
- troca do responsável pelo setor e histórico do setor.

## O que não deve ser feito (fora do escopo)

- Mudanças no contrato ou no backend.

## Regras e referências

- Frames revisados na página REVIEW TELAS do Figma, listados no contexto;
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md).

## Requisitos técnicos

- Reaproveitar os serviços, o mock de cliente e os componentes já criados na [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md);
- textos, cores, espaçamentos e componentes conforme os frames;
- barra de ação fixa no rodapé enquanto a tela rola, onde o frame a mostra.

## Dependências

Nenhuma Task bloqueante identificada.

## Critérios de aceite

- [ ] O detalhe segue o frame PROP 05.
- [ ] A troca do responsável segue o frame PROP 05.1.
- [ ] O histórico segue o frame PROP 05.2.

## Pendências

> **PENDENTE:** **Decisão de produto.** A [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) registrou que estas telas não têm operações no contrato e que a inativação do setor numa única propriedade contraria o [ADR-017](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md). Esta Task só deve ser aprovada depois dessa decisão.
