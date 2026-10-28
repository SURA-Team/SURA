---
tipo: task
status: aprovado
identificador: TASK-ORG-038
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

# TASK-ORG-038 — Atualizar o detalhe e a inativação de setor conforme a revisão de telas

## Objetivo

Atualizar no aplicativo o detalhe do setor, os cargos do setor e o fluxo de inativação, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) implementou as telas de setores no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção SETORES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11127). Esta Task leva ao aplicativo a revisão destas telas:

- [SET 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11741)
- [SET 03 · Detalhes — Setor sem cargos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11887)
- [SET 03.3 · Detalhes — Cargos do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12971)
- [SET 03.1 · Inativar — Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12854)
- [SET 03.2 · Inativar — Bloqueio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12862)
- [SET 07 · Sem permissão — Inativar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12964)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-038-atualizar-o-detalhe-e-a-inativacao-do-setor`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Topo com nome, situação, tipo de gestão, quantidade de hotéis e de colaboradores e o botão **Editar setor**;
- "Responsáveis por hotel", com busca, filtros e um card por hotel com o gerente responsável e o tamanho da equipe, e paginação;
- cargos do setor, e o setor sem cargos;
- bloco "Inativar setor" no fim da tela, com a explicação do efeito;
- confirmação de inativação, bloqueio quando há vínculos (com **Ver vínculos**) e aviso de sem permissão.

## O que não deve ser feito (fora do escopo)

- Edição dos cargos do setor, ver a pendência da TASK-ORG-037;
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

- [ ] O detalhe segue o frame SET 03, e o setor sem cargos aparece como no frame correspondente.
- [ ] Os cargos do setor aparecem como no frame SET 03.3.
- [ ] Inativar pede a confirmação do frame SET 03.1.
- [ ] Com vínculos ativos, a inativação mostra o bloqueio do frame SET 03.2, e **Ver vínculos** leva aos vínculos do setor.
- [ ] Quem não pode inativar vê o aviso do frame SET 07.

## Pendências

> **PENDENTE:** **Responsável e equipe por hotel.** O frame SET 03 mostra, para cada hotel, o gerente responsável pelo setor e o tamanho da equipe. Como nas telas de setor na propriedade (TASK-ORG-035), falta confirmar se o contrato tem essa informação por propriedade.
