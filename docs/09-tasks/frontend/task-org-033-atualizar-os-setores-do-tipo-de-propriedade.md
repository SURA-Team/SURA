---
tipo: task
status: obsoleto
identificador: TASK-ORG-033
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-033 — Atualizar a tela de setores do tipo de propriedade conforme a revisão de telas

Substituída pela spec specs/008-vinculos/ (ADR-039).

## Objetivo

Atualizar no aplicativo a tela de setores do tipo de propriedade, com os avisos e erros, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) implementou as telas de propriedades no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção PROPRIEDADES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492). Esta Task leva ao aplicativo a revisão destas telas:

- [PROP 06.1 · Tipo — Aviso de alcance](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9705)
- [PROP 06.2 · Tipo — Setor em uso (bloqueio)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9713)
- [PROP 06.3 · Tipo — Nenhum setor selecionado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10041)
- [PROP 06.4 · Tipo — Erro ao salvar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10111)
- [PROP 06.5 · Tipo — Setor inexistente](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11037)
- [PROP 06.6 · Tipo — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11117)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-033-atualizar-os-setores-do-tipo-de-propriedade`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Cabeçalho com o tipo de propriedade e a quantidade de setores disponíveis;
- lista de setores em checkbox, com "N de M selecionados" e **Limpar seleção**;
- aviso de que as alterações ficam no histórico do tipo de propriedade;
- barra de ação fixa com **Cancelar** e **Salvar alterações**;
- aviso de alcance antes de salvar (a mudança vale para todas as propriedades do tipo), bloqueio ao retirar um setor em uso, erro de nenhum setor selecionado, erro ao salvar, setor inexistente e sem permissão.

## O que não deve ser feito (fora do escopo)

- O vínculo de setores por propriedade, que o ADR-017 não prevê;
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

- [ ] A tela segue o frame PROP 06.3, com a contagem de selecionados e **Limpar seleção**.
- [ ] Salvar mostra o aviso de alcance do frame PROP 06.1 antes de aplicar a todas as propriedades do tipo.
- [ ] Retirar um setor em uso mostra o bloqueio do frame PROP 06.2.
- [ ] Salvar sem nenhum setor mostra o erro do frame PROP 06.3.
- [ ] Erro ao salvar e setor inexistente aparecem como nos frames PROP 06.4 e 06.5.
- [ ] Quem não pode alterar vê o aviso do frame PROP 06.6.

## Pendências

Nenhuma.
