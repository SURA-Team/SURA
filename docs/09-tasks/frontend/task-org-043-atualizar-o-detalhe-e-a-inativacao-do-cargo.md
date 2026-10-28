---
tipo: task
status: aprovado
identificador: TASK-ORG-043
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

# TASK-ORG-043 — Atualizar o detalhe e a inativação de cargo conforme a revisão de telas

## Objetivo

Atualizar no aplicativo o detalhe do cargo e o fluxo de inativação, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) implementou as telas do catálogo de cargos no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção CARGOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13767). Esta Task leva ao aplicativo a revisão destas telas:

- [CARG 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13884)
- [CARG 03.1 · Inativar — Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15309)
- [CARG 03.2 · Inativar — Bloqueio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15317)
- [CARG 07 · Sem permissão — Inativar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15420)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Topo com nome, situação e o botão **Editar cargo**;
- números de colaboradores, propriedades e data da última atualização;
- "Sobre o cargo", com a descrição;
- "Colaboradores vinculados", com a quantidade, os primeiros colaboradores (nome e propriedade) e **Ver todos**;
- bloco "Inativar cargo" no fim da tela, com a explicação do efeito;
- confirmação de inativação (**Sim, inativar** e **Manter ativo**), bloqueio quando há colaboradores vinculados (com **Ver vínculos** e **Entendi**) e aviso de sem permissão.

## O que não deve ser feito (fora do escopo)

- Edição do cargo, tratada na TASK-ORG-044;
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

- [ ] O detalhe segue o frame CARG 03.
- [ ] Inativar pede a confirmação do frame CARG 03.1.
- [ ] Com colaboradores vinculados, a inativação mostra o bloqueio do frame CARG 03.2, e **Ver vínculos** leva aos vínculos do cargo.
- [ ] Quem não pode inativar vê o aviso do frame CARG 07.

## Pendências

> **PENDENTE:** **Colaboradores, propriedades e histórico do cargo.** O frame CARG 03 mostra os colaboradores vinculados, a quantidade de propriedades e o histórico recente do cargo. A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) deixou o histórico e os ocupantes do cargo de fora, com recorte `posterior`, e a quantidade de ocupantes sem operação no contrato. Falta confirmar se o contrato já tem esses dados.

> **PENDENTE:** **Setor do cargo.** O frame CARG 03 mostra um único setor do cargo ("Setor: Financeiro"). A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) registra o contrário: o cargo é do catálogo, é cadastrado sem setor e com ao menos um perfil, e pode constar da lista de cargos de vários setores (`RN-ORG-201`, [ADR-030](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)); a lista de cargos de cada setor e os perfis do cargo são alterados no menu Vínculos, na [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md), por decisão de Eduardo Kipper de 2026-10-09 registrada na [TASK-DOC-043](../../../docs/09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). Falta decidir qual vale; até lá, a parte do setor não deve ser implementada.
