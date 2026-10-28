---
tipo: task
status: rascunho
identificador: TASK-ORG-039
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-28
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-039 — Atualizar a edição de setor conforme a revisão de telas

## Objetivo

Atualizar no aplicativo a edição de setor por seções, com os estados de formulário, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) implementou as telas de setores no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção SETORES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11127). Esta Task leva ao aplicativo a revisão destas telas:

- [SET 04.1 · Editar — Dados gerais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11128)
- [SET 04.4 · Editar — Cargos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11195)
- [SET 04 · Editar — Pop-up Atenção](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11729)
- [SET 04.5 · Editar — Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12773)
- [SET 04.6 · Editar — Conflito de edição](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12846)
- [SET 04.7 · Editar — Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12956)
- [SET 07.2 · Sem permissão — Editar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13754)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-039-atualizar-a-edicao-de-setor`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Resumo do setor no topo (nome, quantidade de colaboradores e de cargos);
- seletor "Seção da edição" para escolher entre Dados gerais e Cargos;
- edição dos dados gerais;
- edição dos cargos vinculados, com a quantidade de colaboradores de cada cargo, **Remover** e **Adicionar cargo** — ver pendência;
- aviso "Antes de confirmar" (a troca fica no histórico e pode alterar fluxos em andamento), com **Confirmar mesmo assim** e **Cancelar**;
- aviso de que as alterações ficam no histórico do setor;
- alterações salvas, conflito de edição (com **Ver alterações** e **Recarregar versão atual**), descartar alterações e aviso de sem permissão.

## O que não deve ser feito (fora do escopo)

- O cadastro, tratado na TASK-ORG-037;
- mudanças no contrato ou no backend.

## Regras e referências

- Frames revisados na página REVIEW TELAS do Figma, listados no contexto;
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md).

## Requisitos técnicos

- Reaproveitar os serviços, o mock de cliente e os componentes já criados na [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md);
- o código interno do setor não aparece em nenhuma tela (`RN-ORG-66`);
- textos, cores, espaçamentos e componentes conforme os frames;
- barra de ação fixa no rodapé enquanto a tela rola, onde o frame a mostra.

## Dependências

Nenhuma Task bloqueante identificada.

## Critérios de aceite

- [ ] A edição segue o frame SET 04.1, e o seletor de seção troca entre as seções.
- [ ] Confirmar uma troca mostra antes o aviso do frame SET 04.
- [ ] Salvar mostra a confirmação do frame SET 04.5.
- [ ] Uma edição em conflito (HTTP 412) mostra o aviso do frame SET 04.6 e permite recarregar a versão atual.
- [ ] Sair com alterações não salvas pede a confirmação do frame SET 04.7.
- [ ] Quem não pode editar vê o aviso do frame SET 07.2.

## Pendências

> **PENDENTE:** **Cargos no cadastro e na edição do setor.** Os frames revisados voltam a pedir os cargos no cadastro (SET 02.2) e a alterá-los na edição (SET 04.4). A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) registra o contrário: o cadastro não pede cargos (`RN-ORG-200`), e a alteração dos cargos do setor fica no menu Vínculos, implementada na [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md), por decisão de Eduardo Kipper de 2026-10-09 registrada na [TASK-DOC-043](../../../docs/09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). Falta decidir qual vale; até lá, esta parte não deve ser implementada.
