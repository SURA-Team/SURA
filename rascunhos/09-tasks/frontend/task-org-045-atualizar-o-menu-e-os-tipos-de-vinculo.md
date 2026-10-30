---
tipo: task
status: rascunho
identificador: TASK-ORG-045
execucao: concluida
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-30
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - execucao/concluida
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

- [x] O menu segue o frame VINC 01, e o item Vínculos não aparece para quem não tem nenhuma permissão de vínculo.
- [x] A tela de tipos segue o frame VINC 02, com a indicação de edição ou consulta de cada tipo.
- [x] Quem só pode ver parte dos tipos vê a tela do frame VINC 02.1.
- [x] Cada estado (carregando, erro de carregamento e sem permissão) aparece na situação correspondente, como nos frames VINC 02.2 a 02.4.

## Pendências

> **PENDENTE:** **Perfis.** Os frames VINC 02 e 02.1 mostram só Propriedades, Setores e Cargos, sem o tipo Perfis. A [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md) entrega o tipo Perfis e o perfil do cargo só para o `admin`, pelo recorte do MVP decidido por Eduardo Kipper em 2026-10-22. Falta decidir se a revisão retira os perfis de Vínculos; até lá, o que já existe de perfis não deve ser removido.

> **Registro — entrega.** O código está na branch `feature/task-org-045-atualizar-o-menu-e-os-tipos-de-vinculo` do `SURA-Team/sura-app`, a partir da `dev`. **PENDENTE:** abrir o PR de código contra a `dev` e registrar aqui o link dele. Validação de 2026-10-30 no commit `78b98f1`: `npm test` com 896 testes, todos passando (887 na `dev`); `npx tsc --noEmit` sem erros; `npm run lint` só aponta os 8 erros anteriores em `src/components/ui/Icon/index.jsx` e `src/features/auth/components/AuthFlow/index.jsx`, e nenhum nos arquivos alterados. Evidências dos critérios marcados:
>
> - critério 1: o item Vínculos, da TASK-ORG-018, fica abaixo de Estruturas, com Propriedades, Setores e Cargos, e só aparece com ao menos uma permissão de vínculo (`LINK_MENU_PERMISSIONS`; teste "mostra Vínculos só com ao menos uma permissão de vínculo", em `src/features/links/__tests__/link-screens.test.js`). Os tamanhos, os espaçamentos e as cores do menu foram ajustados ao frame VINC 01 (`src/components/layout/AppHeader/index.jsx` e `src/theme/colors.js`, commit `e9e33f1`; teste "Vínculos fica abaixo de Estruturas, selecionado e com o ícone de 24 px"). A estrutura do menu (itens, ordem, ícones, item selecionado, marca e cartão do usuário) foi comparada com o frame em 2026-10-30;
> - critério 2: cartão de cada tipo com ícone, título, descrição, seta, selo **Pode editar** com lápis ou **Só consulta** com cadeado e a quantidade de itens (`src/features/links/components/LinkCard/index.jsx`, `src/features/links/link-presentation.js` e `src/app/links/index.jsx`); testes em `src/features/links/__tests__/link-card.test.js`, `src/components/ui/__tests__/status-badge.test.js` e "cada cartão de tipo tem o ícone, a descrição, o selo com ícone e a contagem", em `link-screens.test.js`;
> - critério 3: só os tipos que a pessoa pode consultar ou editar, com "Só consulta" e o aviso "Você vê só os tipos que pode consultar ou editar."; testes "mostra ao gerente só Propriedades e Setores, para consulta e sem o aviso" e "no acesso parcial, "Só consulta" tem o cadeado", em `link-screens.test.js`;
> - critério 4: carregando com cinco cartões e "Carregando os tipos de vínculo…" (teste "enquanto carrega, mostra cinco cartões e "Carregando os tipos de vínculo…""); sem permissão com "Você não tem acesso a esta área" e **Voltar ao início** (teste "mostra "Você não tem acesso a esta área" sem nenhuma permissão de vínculo"); erro de carregamento com "Não foi possível carregar os tipos de vínculo" e **Tentar novamente**, que recarrega os tipos (teste "na falha ao carregar as permissões, mostra o erro com "Tentar novamente", que recarrega os tipos"). Os textos dos três estados foram comparados com os frames VINC 02.2 a 02.4 em 2026-10-30.

> **Registro — ressalvas dos critérios 2 e 3.** Pela pendência "Perfis" desta Task, a tela mantém o tipo Perfis para o `admin`, que os frames VINC 02 e 02.1 não mostram, e a descrição de Cargos continua "Perfis e cargo superior de cada cargo", da Especificação de UX/UI — Vínculos, e não "Cargo superior de cada cargo", do frame. As duas diferenças dependem da decisão sobre Perfis em Vínculos, na TASK-DOC-071.

> **Registro — estado vazio.** O escopo cita o estado vazio dos tipos de vínculo, mas os frames revisados não trazem esse estado, e os critérios de aceite não o exigem. Nada foi implementado para ele.
