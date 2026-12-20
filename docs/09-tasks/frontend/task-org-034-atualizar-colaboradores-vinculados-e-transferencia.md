---
tipo: task
status: obsoleto
identificador: TASK-ORG-034
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-034 — Atualizar os colaboradores vinculados e a transferência conforme a revisão de telas

Substituída pela [SPEC-018 — Transferência de colaboradores](../../../specs/018-transferencia-de-colaboradores/spec.md) (ADR-039).

## Objetivo

Atualizar no aplicativo a tela de colaboradores vinculados à propriedade e a transferência deles para outra propriedade, usada antes de inativar, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) implementou as telas de propriedades no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção PROPRIEDADES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492). Esta Task leva ao aplicativo a revisão destas telas:

- [PROP 09 · Colaboradores vinculados — Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10212)
- [PROP 09.1 · Transferir — Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10332)
- [PROP 09.2 · Transferir — Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10340)
- [PROP 09.3 · Colaboradores vinculados — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10359)
- [PROP 09.4 · Colaboradores vinculados — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10411)
- [PROP 09.5 · Colaboradores vinculados — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10445)
- [PROP 09.6 · Colaboradores vinculados — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10484)
- [PROP 09.7 · Colaboradores vinculados — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10519)
- [PROP 10 · Colaboradores vinculados — Transferir](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10267)
- [PROP 10.1 · Transferir — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10555)
- [PROP 10.2 · Transferir — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10607)
- [PROP 10.3 · Transferir — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10646)
- [PROP 10.4 · Transferir — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10681)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-034-atualizar-colaboradores-vinculados-e-transferencia`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Lista de colaboradores ativos ou com convite pendente da propriedade, com explicação de que é preciso transferir todos para poder inativar;
- busca de colaborador, seleção por checkbox, "N de M selecionados" e paginação;
- escolha da propriedade de destino (uma só, com busca e a propriedade atual desabilitada), mantendo o cargo e o setor atuais;
- barra de ação fixa com **Transferir (N)**;
- confirmação e conclusão da transferência, com **Voltar para a propriedade**;
- estados de carregando, vazio, sem resultados, erro de carregamento e sem permissão nas duas telas.

## O que não deve ser feito (fora do escopo)

- O bloqueio da inativação no detalhe, tratado na TASK-ORG-031;
- mudanças no contrato ou no backend.

## Regras e referências

- Frames revisados na página REVIEW TELAS do Figma, listados no contexto;
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md).

## Requisitos técnicos

- Reaproveitar os serviços, o mock de cliente e os componentes já criados na [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md);
- textos, cores, espaçamentos e componentes conforme os frames;
- barra de ação fixa no rodapé enquanto a tela rola, onde o frame a mostra.

## Dependências

Relacionada a: [TASK-USER-018](../../../docs/09-tasks/frontend/task-user-018-transferir-usuario-no-aplicativo.md).

## Critérios de aceite

- [ ] A lista segue o frame PROP 09, com busca, seleção e contagem de selecionados.
- [ ] A escolha de destino segue o frame PROP 10 e não deixa escolher a propriedade atual.
- [ ] Transferir pede a confirmação do frame PROP 09.1 e, ao concluir, mostra o frame PROP 09.2.
- [ ] Os colaboradores transferidos saem da lista da propriedade de origem.
- [ ] Cada estado das duas telas aparece na situação correspondente, como nos frames PROP 09.3 a 09.7 e 10.1 a 10.4.

## Pendências

> **PENDENTE:** **Relação com a transferência de usuário.** A [TASK-USER-018](../../../docs/09-tasks/frontend/task-user-018-transferir-usuario-no-aplicativo.md) já leva a transferência de usuário para o aplicativo. Falta confirmar se esta tela reaproveita aquela operação para vários colaboradores de uma vez ou se precisa de uma operação em lote no contrato.
