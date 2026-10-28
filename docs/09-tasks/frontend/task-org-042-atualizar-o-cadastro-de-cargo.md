---
tipo: task
status: aprovado
identificador: TASK-ORG-042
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

# TASK-ORG-042 — Atualizar o cadastro de cargo conforme a revisão de telas

## Objetivo

Atualizar no aplicativo o cadastro de cargo em etapas, com os estados de formulário, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) implementou as telas do catálogo de cargos no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção CARGOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13767). Esta Task leva ao aplicativo a revisão destas telas:

- [CARG 02.1 · Cadastrar — Dados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13826)
- [CARG 02.2 · Cadastrar — Revisão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14259)
- [CARG 02.5 · Cadastrar — Erros de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15099)
- [CARG 02.6 · Cadastrar — Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15169)
- [CARG 02.7 · Cadastrar — Nome duplicado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15328)
- [CARG 02.8 · Cadastrar — Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15402)
- [CARG 07.1 · Sem permissão — Cadastrar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15843)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-042-atualizar-o-cadastro-de-cargo`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Indicador de etapas (Dados, Revisão) com "Etapa X de 2 · cerca de 1 min" e etapas concluídas marcadas;
- aviso "Rascunho salvo", guardando o que foi preenchido para retomar o cadastro;
- etapa de dados com nome e descrição do cargo;
- etapa de revisão com o resumo do cargo, a situação e a descrição;
- barra de ação fixa com Cancelar/Voltar e **Continuar: Revisão** ou **Cadastrar cargo**;
- erros de validação, envio em andamento ("Enviando…"), nome duplicado e a confirmação de cargo cadastrado, com **Ver cargo**, **Voltar à lista** e **Cadastrar outro cargo**;
- aviso de sem permissão para cadastrar.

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

- [ ] O cadastro segue as etapas dos frames CARG 02.1 e 02.2, com o indicador de etapas e o tempo estimado.
- [ ] Sair e voltar ao cadastro mantém o que foi preenchido, e o aviso "Rascunho salvo" aparece.
- [ ] O cadastro não avança sem o nome, e o campo é indicado como no frame CARG 02.5.
- [ ] Um nome de cargo já existente mostra a mensagem de duplicidade do frame CARG 02.7.
- [ ] Durante o envio, o botão mostra "Enviando…" como no frame CARG 02.6.
- [ ] Ao concluir, aparece a confirmação do frame CARG 02.8 com as três ações.
- [ ] Quem não pode cadastrar vê o aviso do frame CARG 07.1.

## Pendências

> **PENDENTE:** **Setor do cargo.** Os frames pedem o setor no cadastro ("Informe o nome e o setor", o campo "Setor vinculado" do frame CARG 02.7, "Setor: Operações" na revisão e "Ele foi criado no setor Financeiro" na confirmação) e não pedem os perfis do cargo. A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) registra o contrário: o cargo é do catálogo, é cadastrado sem setor e com ao menos um perfil, e pode constar da lista de cargos de vários setores (`RN-ORG-201`, [ADR-030](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)); a lista de cargos de cada setor e os perfis do cargo são alterados no menu Vínculos, na [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md), por decisão de Eduardo Kipper de 2026-10-09 registrada na [TASK-DOC-043](../../../docs/09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). Falta decidir qual vale; até lá, a parte do setor não deve ser implementada.

> **PENDENTE:** **Código do cargo na tela.** A revisão do frame CARG 02.2 mostra o código interno do cargo (`CAR-0012`), mas a `RN-ORG-88` diz que ele não aparece em nenhuma tela, e a [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) tem teste que confere isso. Falta decidir se a regra muda; até lá, o código não deve aparecer.
