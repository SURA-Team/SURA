---
tipo: task
status: rascunho
identificador: TASK-DOC-077
modulo:
  - estrutura-organizacional
  - usuarios
  - arquivos
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - modulo/arquivos
---

# TASK-DOC-077 — Atualizar as referências do Figma para a página REVIEW TELAS

## Objetivo

Atualizar os links de frame das especificações de UX/UI e do Inventário de wireframes para os frames da página REVIEW TELAS, depois que a UX confirmar que ela substitui as seções antigas.

## Contexto

Categoria: documentação. Módulos: Estrutura Organizacional, Usuários e Arquivos. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

- As especificações aprovadas de Arquivos, Estrutura Organizacional, Vínculos e Usuários e o [Inventário de páginas e frames — Wireframes](../../../docs/05-experiencia-do-usuario/figma/inventario-de-wireframes.md) apontam para node-ids antigos (`2101:*`, `2352:*`, `2013:*`, `2260:*`, `2392:3135` e `2103:667`). Alguns já não existem no arquivo do Figma.
- As Tasks visuais aprovadas em 2026-10-28 usam as seções da REVIEW TELAS: [PROPRIEDADES](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492), [SETORES](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11127), [CARGOS](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13767), [ARQUIVOS](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15862), [USUÁRIOS](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18290) e [VÍNCULOS](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22796).
- Há frames novos, como ARQ 02.14 e 02.15 e USR 01.8 e 06.7, que não constam das listas.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-077-referencias-do-figma-review-telas`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Obter da UX a confirmação de que a página REVIEW TELAS substitui as seções antigas;
- criar em `rascunhos/` novas versões das especificações de UX/UI de [Arquivos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md), [Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), [Vínculos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md) e [Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md) e do Inventário de wireframes, trocando os links de frame;
- incorporar às listas os frames novos da REVIEW TELAS.

## Fora do escopo

- Alterar o conteúdo das especificações além dos links e das listas de frames;
- as divergências de conteúdo entre frames e fontes, tratadas nas TASK-DOC-056 a 076;
- alterações no Figma.

## Regras e referências

- [Inventário de páginas e frames — Wireframes](../../../docs/05-experiencia-do-usuario/figma/inventario-de-wireframes.md);
- [Referências do Figma — SURA](../../../docs/05-experiencia-do-usuario/figma/referencias-do-figma.md);
- [TASK-UX-010](../../../docs/09-tasks/ux-ui/task-ux-010-disponibilizar-referencias-do-figma-no-repositorio.md);
- [Convenções do vault Obsidian](../../../docs/00-governanca/convencoes-do-vault-obsidian.md), seção 7.

## Dependências

- Confirmação da UX de que a página REVIEW TELAS substitui as seções antigas;
- para evitar conflito de edição, coordenar com as TASK-DOC-056 a 076 que também propõem novas versões das mesmas especificações.

## Critérios de aceite

- [ ] Nas novas versões das quatro especificações e do Inventário de wireframes, todos os links de frame apontam para nós `2541:*` da página REVIEW TELAS.
- [ ] Nenhum link aponta para os node-ids antigos listados no contexto.
- [ ] Os frames novos da REVIEW TELAS, entre eles ARQ 02.14 e 02.15 e USR 01.8 e 06.7, constam das listas de frames.
- [ ] Os documentos alterados estão em `rascunhos/`, submetidos ao autor para aprovação.

## Pendências

> **PENDENTE:** confirmação da UX de que a página REVIEW TELAS substitui as seções antigas do Figma. Registrar em Referências do Figma — SURA.
