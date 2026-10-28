---
tipo: task
status: aprovado
identificador: TASK-ORG-037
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

# TASK-ORG-037 — Atualizar o cadastro de setor conforme a revisão de telas

## Objetivo

Atualizar no aplicativo o cadastro de setor em etapas, com os estados de formulário, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) implementou as telas de setores no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção SETORES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11127). Esta Task leva ao aplicativo a revisão destas telas:

- [SET 02.1 · Cadastrar — Dados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11476)
- [SET 02.2 · Cadastrar — Cargos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11539)
- [SET 02.3 · Cadastrar — Revisão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11637)
- [SET 02.5 · Cadastrar — Erros de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12601)
- [SET 02.6 · Cadastrar — Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12679)
- [SET 02.7 · Cadastrar — Nome duplicado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12873)
- [SET 02.8 · Cadastrar — Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12946)
- [SET 07.1 · Sem permissão — Cadastrar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13747)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-037-atualizar-o-cadastro-de-setor`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Indicador de etapas (Dados, Cargos, Revisão) com "Etapa X de 3 · cerca de N min" e etapas concluídas marcadas;
- aviso "Rascunho salvo", guardando o que foi preenchido para retomar o cadastro;
- etapa de dados com nome e tipo do setor;
- etapa de cargos (opcional) com os cargos selecionados, **Remover** e **Adicionar cargo** — ver pendência;
- etapa de revisão com o resumo do setor e dos cargos selecionados;
- barra de ação fixa com Cancelar/Voltar e o botão da próxima etapa ou **Cadastrar setor**;
- erros de validação, envio em andamento, nome duplicado e a confirmação de cadastro concluído, com **Vincular a propriedades**, **Ver setor** e **Cadastrar outro setor**;
- aviso de sem permissão para cadastrar.

## O que não deve ser feito (fora do escopo)

- Edição do setor, tratada na TASK-ORG-039;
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

- [ ] O cadastro segue as etapas dos frames SET 02.1 a 02.3, com o indicador de etapas e o tempo estimado.
- [ ] Sair e voltar ao cadastro mantém o que foi preenchido, e o aviso "Rascunho salvo" aparece.
- [ ] O cadastro não avança sem o nome ou sem o tipo, e o campo ausente é indicado como no frame SET 02.5.
- [ ] Um nome de setor já existente mostra a mensagem de duplicidade do frame SET 02.7.
- [ ] Ao concluir, aparece a confirmação do frame SET 02.8 com as três ações.
- [ ] Quem não pode cadastrar vê o aviso do frame SET 07.1.

## Pendências

> **PENDENTE:** **Cargos no cadastro e na edição do setor.** Os frames revisados voltam a pedir os cargos no cadastro (SET 02.2) e a alterá-los na edição (SET 04.4). A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) registra o contrário: o cadastro não pede cargos (`RN-ORG-200`), e a alteração dos cargos do setor fica no menu Vínculos, implementada na [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md), por decisão de Eduardo Kipper de 2026-10-09 registrada na [TASK-DOC-043](../../../docs/09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). Falta decidir qual vale; até lá, esta parte não deve ser implementada.
