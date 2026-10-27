---
tipo: task
status: aprovado
identificador: TASK-ORG-029
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-27
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-27
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-029 — Atualizar a lista de propriedades conforme a revisão de telas

## Objetivo

Atualizar no aplicativo a tela de lista de propriedades, com os filtros e todos os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) implementou as telas de propriedades no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção PROPRIEDADES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492). Esta Task leva ao aplicativo a revisão destas telas:

- [PROP 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8369)
- [PROP 01.1 · Lista — Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8502)
- [PROP 01.2 · Lista — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8730)
- [PROP 01.3 · Lista — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8774)
- [PROP 01.4 · Lista — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8813)
- [PROP 01.5 · Lista — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8858)
- [PROP 01.6 · Lista — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8919)
- [PROP 01.7 · Lista — Filtro de situação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8949)
- [PROP 01.8 · Lista — Filtrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9720)
- [PROP 01.9 · Filtros — Opções do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9814)
- [PROP 01.10 · Filtros — Opções de região](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10716)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-029-atualizar-a-lista-de-propriedades`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Cabeçalho com título, subtítulo, busca por propriedade e botão **Filtros**;
- total de propriedades e ordenação ("Ordenar: A–Z");
- card de cada propriedade com nome, CNPJ, avatares e quantidade de colaboradores (ou "Nenhum colaborador") e a situação, com a propriedade inativa esmaecida;
- paginação com "Mostrando X de Y propriedades" e "Mostrar mais";
- painel "Filtrar propriedades" aberto sobre a lista, com situação em chips (Todas, Ativas, Inativas), tipo de propriedade, região, **Limpar (n)** com a quantidade de filtros ativos e **Ver N propriedades** com o total que o filtro vai mostrar;
- listas de opções de filtro e de região e a lista já filtrada;
- botão fixo **Adicionar propriedade** no rodapé;
- estados de carregando, vazio, sem resultados, erro de carregamento e sem permissão.

## O que não deve ser feito (fora do escopo)

- Cadastro, detalhe e edição, tratados nas TASK-ORG-030, 031 e 032;
- mudanças no contrato ou no backend.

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

- [ ] A lista, os cards, a paginação e o botão fixo seguem o frame PROP 01.
- [ ] O painel de filtros mostra situação, tipo e região, e **Ver N propriedades** mostra o total que será exibido antes de aplicar.
- [ ] **Limpar (n)** mostra a quantidade de filtros ativos e limpa todos.
- [ ] A lista filtrada e as listas de opções seguem os frames PROP 01.7 a 01.10.
- [ ] Cada estado (carregando, vazio, sem resultados, erro de carregamento e sem permissão) aparece na situação correspondente, como nos frames PROP 01.2 a 01.6.

## Pendências

Nenhuma.
