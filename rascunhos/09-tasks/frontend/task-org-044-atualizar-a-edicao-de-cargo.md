---
tipo: task
status: rascunho
identificador: TASK-ORG-044
execucao: concluida
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-29
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-29
tags:
  - tipo/task
  - status/rascunho
  - execucao/concluida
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

- [x] A edição segue o frame CARG 04.
- [x] Salvar mostra a confirmação do frame CARG 04.1.
- [x] Sair com alterações não salvas pede a confirmação do frame CARG 04.3.
- [x] Quem não pode editar vê o aviso do frame CARG 07.2.

## Pendências

> **PENDENTE:** **Conflito de edição e situação na edição.** O frame CARG 04.2 mostra o conflito de edição, mas a [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) registra que a edição e a inativação de cargo não têm controle otimista; o estado de conflito vale só para o setor. O frame CARG 04 também troca a situação do cargo por um campo, enquanto o detalhe tem o fluxo próprio de inativação, com confirmação e bloqueio (TASK-ORG-043). Falta decidir se o contrato ganha controle otimista para o cargo e se a situação pode ser trocada na edição; até lá, essas duas partes não devem ser implementadas.

> **PENDENTE:** **Setor do cargo.** O frame CARG 04.1 mostra o campo "Setor vinculado" na edição. A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) registra o contrário: o cargo é do catálogo, é cadastrado sem setor e com ao menos um perfil, e pode constar da lista de cargos de vários setores (`RN-ORG-201`, [ADR-030](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)); a lista de cargos de cada setor e os perfis do cargo são alterados no menu Vínculos, na [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md), por decisão de Eduardo Kipper de 2026-10-09 registrada na [TASK-DOC-043](../../../docs/09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). Falta decidir qual vale; até lá, a parte do setor não deve ser implementada.

> **PENDENTE:** **Código do cargo na tela.** O resumo do frame CARG 04 mostra o código interno do cargo (`CAR-0012`), mas a `RN-ORG-88` diz que ele não aparece em nenhuma tela, e a [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) tem teste que confere isso. Falta decidir se a regra muda; até lá, o código não deve aparecer.

- **Registro — entrega.** O código está no [SURA-Team/sura-app#55](https://github.com/SURA-Team/sura-app/pull/55), contra a `dev`. Validação: `npm test` com 895 testes, todos passando; `npx tsc --noEmit` sem erros; `npm run lint` só aponta os 8 erros anteriores em `Icon` e `AuthFlow`. Evidências dos critérios marcados, nos testes do bloco "edição de cargo revisada" de `src/features/job-titles/__tests__/job-title-screens.test.js`:
  - critério 1: resumo com nome e situação, sem código interno; "Seção da edição" começando em "Dados gerais"; textos do cabeçalho e da seção "Dados do cargo"; aviso de histórico; barra com "Cancelar" e "Salvar alterações" fora da rolagem (`src/app/job-titles/[id]/edit.jsx`). A tela também foi conferida no navegador, no modo mock, com o conteúdo rolando. Sem as partes deste critério que dependem das pendências acima;
  - critério 2: depois de salvar, "Alterações salvas" com "O histórico do cargo foi atualizado." aparece acima do resumo, e o resumo mostra o nome novo;
  - critério 3: com alterações, "Cancelar" abre "Descartar alterações?" com "Sim, descartar" e "Continuar editando", e "Sim, descartar" sai da tela; sem alterações, sai direto (`jobTitleDiscardChangesDialog`, em `src/features/job-titles/job-title-dialogs.js`);
  - critério 4: a recusa `FORBIDDEN` ao salvar mostra o pop-up "Sem permissão para esta ação" com "Entendi"; ao abrir a edição sem `structures.jobTitles.update`, aparece o cartão de estado com o mesmo texto.

> **Registro — critérios marcados com as pendências abertas.** Os critérios 1 e 4 foram marcados sem as partes que dependem das pendências desta Task: o status selecionável, o "Setor vinculado", o setor e o código no resumo e o conflito de edição (CARG 04.2). Base: comentário de Eduardo Kipper de 2026-10-28 na tarefa, segundo o qual a Task pode ser concluída com os critérios atuais, e o conflito e a situação na edição dependem da TASK-DOC-070, que, se os incluir, gera uma nova Task. Os critérios foram verificados contra o mock de cliente e por testes, como na TASK-ORG-013.

> **Registro — decisões do responsável.** Por decisão de Guilherme Fischer Mattos de 2026-10-29, tomada na execução: "Seção da edição" oferece só "Dados gerais", a única seção do frame; o pop-up de descartar é próprio do cargo, com "Sim, descartar", como no frame, sem mudar o de propriedades, setores e do cadastro de cargo; quem abre a edição sem a permissão vê o cartão de estado, e o pop-up do CARG 07.2 aparece quando o servidor recusa a gravação; as frases de ajuda "O nome é único em todo o SURA." e "Opcional." continuam abaixo dos campos, embora não estejam no frame CARG 04.

> **Registro — impacto na especificação.** A seção 7.4 da [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) ainda aponta para os frames anteriores (`2013-*` e `2238-*`), e não para os da página REVIEW TELAS (`2541-*`) usados nesta Task.

> **PENDENTE:** validação contra o backend. `updateJobTitle` está `APROVADO_NAO_IMPLEMENTADO` no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml).
