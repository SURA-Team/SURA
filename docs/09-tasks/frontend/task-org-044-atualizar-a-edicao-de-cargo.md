---
tipo: task
status: aprovado
identificador: TASK-ORG-044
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

# TASK-ORG-044 — Atualizar a edição de cargo conforme a revisão de telas

## Objetivo

Atualizar no aplicativo a edição de cargo, com os estados de formulário, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) implementou as telas do catálogo de cargos no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção CARGOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13767). Esta Task leva ao aplicativo a revisão destas telas:

- [CARG 04 · Editar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13768)
- [CARG 04.1 · Editar — Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15231)
- [CARG 04.2 · Editar — Conflito de edição](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15301)
- [CARG 04.3 · Editar — Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15412)
- [CARG 07.2 · Sem permissão — Editar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15850)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-044-atualizar-a-edicao-de-cargo`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Resumo do cargo no topo (nome e situação);
- seletor "Seção da edição", começando em Dados gerais;
- edição do nome, da situação e da descrição do cargo;
- aviso de que as alterações ficam no histórico do cargo;
- barra de ação fixa com **Cancelar** e **Salvar alterações**;
- alterações salvas, conflito de edição (com **Ver alterações** e **Recarregar versão atual**), descartar alterações (com **Descartar** e **Continuar editando**) e aviso de sem permissão.

## O que não deve ser feito (fora do escopo)

- O cadastro, tratado na TASK-ORG-042;
- perfis e cargo superior do cargo, que ficam no menu Vínculos ([TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md));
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

- [ ] A edição segue o frame CARG 04.
- [ ] Salvar mostra a confirmação do frame CARG 04.1.
- [ ] Sair com alterações não salvas pede a confirmação do frame CARG 04.3.
- [ ] Quem não pode editar vê o aviso do frame CARG 07.2.

## Pendências

> **PENDENTE:** **Conflito de edição e situação na edição.** O frame CARG 04.2 mostra o conflito de edição, mas a [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) registra que a edição e a inativação de cargo não têm controle otimista; o estado de conflito vale só para o setor. O frame CARG 04 também troca a situação do cargo por um campo, enquanto o detalhe tem o fluxo próprio de inativação, com confirmação e bloqueio (TASK-ORG-043). Falta decidir se o contrato ganha controle otimista para o cargo e se a situação pode ser trocada na edição; até lá, essas duas partes não devem ser implementadas.

> **PENDENTE:** **Setor do cargo.** O frame CARG 04.1 mostra o campo "Setor vinculado" na edição. A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) registra o contrário: o cargo é do catálogo, é cadastrado sem setor e com ao menos um perfil, e pode constar da lista de cargos de vários setores (`RN-ORG-201`, [ADR-030](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)); a lista de cargos de cada setor e os perfis do cargo são alterados no menu Vínculos, na [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md), por decisão de Eduardo Kipper de 2026-10-09 registrada na [TASK-DOC-043](../../../docs/09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). Falta decidir qual vale; até lá, a parte do setor não deve ser implementada.

> **PENDENTE:** **Código do cargo na tela.** O resumo do frame CARG 04 mostra o código interno do cargo (`CAR-0012`), mas a `RN-ORG-88` diz que ele não aparece em nenhuma tela, e a [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) tem teste que confere isso. Falta decidir se a regra muda; até lá, o código não deve aparecer.
