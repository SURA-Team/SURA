---
tipo: task
status: obsoleto
identificador: TASK-ORG-032
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-11-23
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-032 — Atualizar a edição de propriedade conforme a revisão de telas

Substituída pela spec specs/005-propriedades/ (ADR-039).

## Objetivo

Atualizar no aplicativo a edição de propriedade por seções (dados gerais, endereço, contato e foto), com os estados de formulário, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) implementou as telas de propriedades no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção PROPRIEDADES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492). Esta Task leva ao aplicativo a revisão destas telas:

- [PROP 04.1 · Editar — Dados gerais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7623)
- [PROP 04.2 · Editar — Endereço](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7768)
- [PROP 04.3 · Editar — Contato](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7908)
- [PROP 04.4 · Editar — Foto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8204)
- [PROP 04.5 · Editar — Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9295)
- [PROP 04.6 · Editar — Conflito de edição](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9369)
- [PROP 04.7 · Editar — Foto — Confirmar remoção](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9564)
- [PROP 04.8 · Editar — Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9690)
- [PROP 04.9 · Editar — Foto — Sem foto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9970)
- [PROP 07.2 · Sem permissão — Editar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10198)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-032-atualizar-a-edicao-de-propriedade`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Resumo da propriedade no topo (nome, tipo, cidade e estado, situação);
- seletor "Seção da edição" para escolher entre Dados gerais, Endereço, Contato e Foto;
- dados gerais com nome, tipo bloqueado ("O tipo não pode ser alterado depois do cadastro"), CNPJ e situação;
- edição de endereço, contato e foto, incluindo a propriedade sem foto e a confirmação para remover a foto;
- aviso de que as alterações ficam no histórico da propriedade;
- barra de ação fixa com **Cancelar** e **Salvar alterações**;
- alterações salvas, conflito de edição (com **Ver alterações** e **Recarregar versão atual**), descartar alterações e aviso de sem permissão.

## O que não deve ser feito (fora do escopo)

- O cadastro, tratado na TASK-ORG-030;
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

Nenhuma Task bloqueante identificada.

## Critérios de aceite

- [ ] A edição segue os frames PROP 04.1 a 04.4, e o seletor de seção troca entre as quatro seções.
- [ ] O tipo de propriedade aparece bloqueado, com a explicação.
- [ ] Salvar mostra a confirmação do frame PROP 04.5.
- [ ] Uma edição em conflito (HTTP 412) mostra o aviso do frame PROP 04.6 e permite recarregar a versão atual.
- [ ] Sair com alterações não salvas pede a confirmação do frame PROP 04.8.
- [ ] Remover a foto pede a confirmação do frame PROP 04.7, e a propriedade sem foto aparece como no frame PROP 04.9.
- [ ] Quem não pode editar vê o aviso do frame PROP 07.2.

## Pendências

Nenhuma.
