---
tipo: task
status: rascunho
identificador: TASK-ORG-045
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

# TASK-ORG-045 — Atualizar o menu e os tipos de vínculo conforme a revisão de telas

## Objetivo

Atualizar no aplicativo o item Vínculos do menu e a tela de escolha do tipo de vínculo, com os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md) implementou o menu Vínculos no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção VÍNCULOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22796). Esta Task leva ao aplicativo a revisão destas telas:

- [VINC 01 · Menu — Vínculos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22797)
- [VINC 02 · Vínculos — Tipos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22877)
- [VINC 02.1 · Vínculos — Tipos — Acesso parcial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22969)
- [VINC 02.2 · Tipos — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24258)
- [VINC 02.3 · Tipos — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24305)
- [VINC 02.4 · Tipos — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24335)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-045-atualizar-o-menu-e-os-tipos-de-vinculo`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Item **Vínculos** no menu, abaixo de Estruturas (Propriedades, Setores e Cargos);
- tela "Vínculos" com um card por tipo (Propriedades, Setores e Cargos), com a descrição, a indicação **Pode editar** ou **Só consulta** e a quantidade de itens;
- acesso parcial, mostrando só os tipos que a pessoa pode consultar ou editar, com o aviso "Você vê só os tipos que pode consultar ou editar";
- estados de carregando, vazio, erro de carregamento (com **Tentar novamente**) e sem permissão (com **Voltar ao início**) dos tipos de vínculo.

## O que não deve ser feito (fora do escopo)

- Telas de cada tipo de vínculo, tratadas nas TASK-ORG-046 a 048;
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

- [ ] O menu segue o frame VINC 01, e o item Vínculos não aparece para quem não tem nenhuma permissão de vínculo.
- [ ] A tela de tipos segue o frame VINC 02, com a indicação de edição ou consulta de cada tipo.
- [ ] Quem só pode ver parte dos tipos vê a tela do frame VINC 02.1.
- [ ] Cada estado (carregando, erro de carregamento e sem permissão) aparece na situação correspondente, como nos frames VINC 02.2 a 02.4.

## Pendências

> **PENDENTE:** **Perfis.** Os frames VINC 02 e 02.1 mostram só Propriedades, Setores e Cargos, sem o tipo Perfis. A [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md) entrega o tipo Perfis e o perfil do cargo só para o `admin`, pelo recorte do MVP decidido por Eduardo Kipper em 2026-10-22. Falta decidir se a revisão retira os perfis de Vínculos; até lá, o que já existe de perfis não deve ser removido.
