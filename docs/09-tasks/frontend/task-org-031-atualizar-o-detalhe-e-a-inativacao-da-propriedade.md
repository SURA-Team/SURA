---
tipo: task
status: obsoleto
identificador: TASK-ORG-031
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-11-23
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-031 — Atualizar o detalhe e a inativação de propriedade conforme a revisão de telas

Substituída pela spec specs/005-propriedades/ (ADR-039).

## Objetivo

Atualizar no aplicativo o detalhe da propriedade e o fluxo de inativação, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) implementou as telas de propriedades no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção PROPRIEDADES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492). Esta Task leva ao aplicativo a revisão destas telas:

- [PROP 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7494)
- [PROP 03.1 · Inativar — Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9572)
- [PROP 03.2 · Inativar — Bloqueio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9580)
- [PROP 03.3 · Inativar — Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10349)
- [PROP 07 · Sem permissão — Inativar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9698)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-031-atualizar-o-detalhe-e-a-inativacao-da-propriedade`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Topo com a foto da propriedade, nome, situação, tipo, cidade e estado, e o botão **Editar propriedade**;
- "Resumo organizacional" com a quantidade de colaboradores, cargos e setores;
- "Informações cadastrais" agrupadas em Identificação (CNPJ e tipo), Localização (endereço, cidade e estado) e Contato (responsável, telefone e e-mail, com telefone e e-mail clicáveis);
- "Setores vinculados" em chips, com "+N setores" quando passar do limite;
- bloco "Inativar propriedade" no fim da tela, com a explicação do efeito;
- confirmação de inativação, bloqueio quando ainda há colaboradores (com **Ver colaboradores**, que leva à tela da TASK-ORG-034), inativação concluída e aviso de sem permissão.

## O que não deve ser feito (fora do escopo)

- A tela de colaboradores vinculados e a transferência, tratadas na TASK-ORG-034;
- o detalhe do setor dentro da propriedade, tratado na TASK-ORG-035.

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

- [ ] O detalhe segue o frame PROP 03, com o resumo organizacional e as informações cadastrais agrupadas.
- [ ] Telefone e e-mail do contato abrem a ligação e o e-mail.
- [ ] Inativar pede a confirmação do frame PROP 03.1.
- [ ] Com colaboradores vinculados, a inativação mostra o bloqueio do frame PROP 03.2, e **Ver colaboradores** abre a lista de colaboradores vinculados.
- [ ] Depois de inativar, aparece a confirmação do frame PROP 03.3.
- [ ] Quem não pode inativar vê o aviso do frame PROP 07.

## Pendências

> **PENDENTE:** **Quantidade de cargos no resumo.** O frame PROP 03 mostra a quantidade de cargos da propriedade. Falta confirmar se o contrato devolve esse número.
