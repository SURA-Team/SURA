---
tipo: task
status: rascunho
identificador: TASK-ORG-048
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

# TASK-ORG-048 — Atualizar o cargo superior em Vínculos conforme a revisão de telas

## Objetivo

Atualizar no aplicativo as telas de Vínculos → Cargos, com a lista de cargos, a escolha do cargo superior, os erros e os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md) implementou o menu Vínculos no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção VÍNCULOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22796). Esta Task leva ao aplicativo a revisão destas telas:

- [VINC 05.1 · Cargos — Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23387)
- [VINC 05.1.1 · Cargos — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24040)
- [VINC 05.1.2 · Cargos — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24101)
- [VINC 05.1.3 · Cargos — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24140)
- [VINC 05.1.4 · Cargos — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24184)
- [VINC 05.1.5 · Cargos — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24228)
- [VINC 05.2 · Cargos — Cargo superior](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23557)
- [VINC 05.2.1 · Cargo superior — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24799)
- [VINC 05.2.2 · Cargo superior — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24851)
- [VINC 05.2.4 · Cargo superior — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24885)
- [VINC 05.2.5 · Cargo superior — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24920)
- [VINC 13.1 · Cargo superior — Forma ciclo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25063)
- [VINC 13.2 · Cargo superior — Cargo inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25095)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-048-atualizar-o-cargo-superior-em-vinculos`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Lista de cargos com busca, **Filtros**, um card por cargo com o nome, o cargo superior (ou "Sem cargo superior"), a situação e a quantidade de perfis, paginação e o botão fixo **Adicionar cargo**;
- tela "Cargo superior — <cargo>", com o bloco "Árvore de cargos" e o seletor do cargo superior;
- barra de ação fixa com **Cancelar** e **Salvar alterações (N)**;
- erros de escolha: cargo que forma ciclo ("Este já está acima do cargo que você está editando") e cargo inativo, com o botão de salvar desabilitado;
- estados de carregando, vazio (com **Adicionar cargo**), sem resultados (com **Limpar busca**), erro de carregamento e sem permissão da lista e do cargo superior.

## O que não deve ser feito (fora do escopo)

- Cadastro de cargo, aberto por **Adicionar cargo**, tratado na TASK-ORG-049;
- mudanças no contrato ou no backend.

## Regras e referências

- Frames revisados na página REVIEW TELAS do Figma, listados no contexto;
- [FEAT-ORG-008](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- [Fluxo do Usuário — Vínculos](../../../docs/05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md);
- [Especificação de UX/UI — Vínculos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md);
- [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md), seção 6;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml).

## Requisitos técnicos

- Reaproveitar os serviços, o mock de cliente e os componentes já criados na [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md);
- o cargo é tratado como `jobTitle`, e o perfil como `role`, conforme o [ADR-020](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- as seleções enviam sempre a lista completa;
- textos, cores, espaçamentos e componentes conforme os frames;
- barra de ação fixa no rodapé enquanto a tela rola, onde o frame a mostra.

## Dependências

Nenhuma Task bloqueante identificada.

## Critérios de aceite

- [ ] A lista segue o frame VINC 05.1, e a escolha do cargo superior segue o frame VINC 05.2.
- [ ] Escolher um cargo que forma ciclo mostra o erro do frame VINC 13.1 e não deixa salvar.
- [ ] Escolher um cargo inativo mostra o erro do frame VINC 13.2 e não deixa salvar.
- [ ] Salvar o cargo superior não envia os perfis nem o nome do cargo.
- [ ] Cada estado aparece na situação correspondente, como nos frames VINC 05.1.1 a 05.1.5 e VINC 05.2.1 a 05.2.5.

## Pendências

> **PENDENTE:** **Perfis.** Os frames VINC 05.1 e 05.2 só tratam do cargo superior; a lista mostra a quantidade de perfis, mas não há tela para escolher o perfil do cargo. A [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md) entrega o tipo Perfis e o perfil do cargo só para o `admin`, pelo recorte do MVP decidido por Eduardo Kipper em 2026-10-22. Falta decidir se a revisão retira os perfis de Vínculos; até lá, o que já existe de perfis não deve ser removido.

> **PENDENTE:** **Backend da árvore de cargos.** Como registrado na [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md), nenhuma Task de backend implementa `updateJobTitleParent` e os erros `JOB_TITLE_HIERARCHY_CYCLE` e de cargo inativo. O ciclo e o cargo inativo podem ser recusados na tela, mas a validação contra o backend depende dessa Task.
