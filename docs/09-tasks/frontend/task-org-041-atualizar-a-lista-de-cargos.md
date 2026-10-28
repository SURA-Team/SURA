---
tipo: task
status: aprovado
identificador: TASK-ORG-041
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-28
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-041 — Atualizar a lista de cargos conforme a revisão de telas

## Objetivo

Atualizar no aplicativo a tela de lista de cargos, com os indicadores, os filtros e todos os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) implementou as telas do catálogo de cargos no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção CARGOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13767). Esta Task leva ao aplicativo a revisão destas telas:

- [CARG 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13999)
- [CARG 01.1 · Lista — Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14542)
- [CARG 01.2 · Lista — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14323)
- [CARG 01.3 · Lista — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14367)
- [CARG 01.4 · Lista — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14406)
- [CARG 01.5 · Lista — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14451)
- [CARG 01.6 · Lista — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14512)
- [CARG 01.7 · Lista — Filtro de situação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14816)
- [CARG 01.8 · Lista — Filtrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15427)
- [CARG 01.9 · Filtros — Opções do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15556)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-041-atualizar-a-lista-de-cargos`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Busca de cargo e botão **Filtros**;
- indicadores de cargos ativos, total de cargos, cargos inativos e colaboradores;
- "Cargos cadastrados" com a quantidade exibida e um card por cargo com nome, quantidade de colaboradores vinculados e situação;
- paginação com "Mostrando X de Y cargos" e "Mostrar mais";
- painel "Filtrar cargos" com setor e situação, **Limpar** e "Ver N cargos", opções do filtro, filtro de situação e lista filtrada com os filtros aplicados e **Limpar filtros**;
- botão fixo **Adicionar cargo** no rodapé;
- estados de carregando, vazio (com **Adicionar cargo**), sem resultados (com **Limpar busca**), erro de carregamento (com **Tentar novamente**) e sem permissão (com **Voltar ao início**).

## O que não deve ser feito (fora do escopo)

- Cadastro, detalhe, inativação e edição, tratados nas TASK-ORG-042 a 044;
- mudanças no contrato ou no backend.

## Regras e referências

- Frames revisados na página REVIEW TELAS do Figma, listados no contexto;
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md).

## Requisitos técnicos

- Reaproveitar os serviços, o mock de cliente e os componentes já criados na [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md);
- o cargo é tratado como `jobTitle`, nunca como `role`, conforme o [ADR-020](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- o código interno do cargo não aparece em nenhuma tela (`RN-ORG-88`);
- textos, cores, espaçamentos e componentes conforme os frames;
- barra de ação fixa no rodapé enquanto a tela rola, onde o frame a mostra.

## Dependências

Nenhuma Task bloqueante identificada.

## Critérios de aceite

- [ ] A lista, os cards, a paginação e o botão fixo seguem o frame CARG 01.
- [ ] Os indicadores mostram os números de cargos ativos, total, inativos e colaboradores.
- [ ] O painel de filtros, as opções e a lista filtrada seguem os frames CARG 01.1 e CARG 01.7 a 01.9, e **Limpar filtros** volta à lista completa.
- [ ] Cada estado (carregando, vazio, sem resultados, erro de carregamento e sem permissão) aparece na situação correspondente, como nos frames CARG 01.2 a 01.6.
- [ ] Nenhum card mostra o código interno do cargo.

## Pendências

> **PENDENTE:** **Indicadores e filtro por setor.** A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) deixou de fora o filtro "Setor" e os indicadores da lista de cargos, por falta de operação no contrato. Falta confirmar se o contrato já devolve esses números e permite filtrar os cargos por setor.

> **PENDENTE:** **Setor do cargo.** O card de cada cargo mostra um único setor ("Financeiro · CAR-0007"). A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) registra o contrário: o cargo é do catálogo, é cadastrado sem setor e com ao menos um perfil, e pode constar da lista de cargos de vários setores (`RN-ORG-201`, [ADR-030](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)); a lista de cargos de cada setor e os perfis do cargo são alterados no menu Vínculos, na [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md), por decisão de Eduardo Kipper de 2026-10-09 registrada na [TASK-DOC-043](../../../docs/09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). Falta decidir qual vale; até lá, a parte do setor não deve ser implementada.

> **PENDENTE:** **Código do cargo na tela.** O card do frame CARG 01 mostra o código interno do cargo (`CAR-0012`), mas a `RN-ORG-88` diz que ele não aparece em nenhuma tela, e a [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) tem teste que confere isso. Falta decidir se a regra muda; até lá, o código não deve aparecer.
