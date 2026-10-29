---
tipo: task
status: aprovado
identificador: TASK-ORG-036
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

# TASK-ORG-036 — Atualizar a lista de setores conforme a revisão de telas

## Objetivo

Atualizar no aplicativo a tela de lista de setores, com o painel de presença, os filtros e todos os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) implementou as telas de setores no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção SETORES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11127). Esta Task leva ao aplicativo a revisão destas telas:

- [SET 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11281)
- [SET 01.1 · Lista — Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12174)
- [SET 01.2 · Lista — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11935)
- [SET 01.3 · Lista — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11984)
- [SET 01.4 · Lista — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12028)
- [SET 01.5 · Lista — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12078)
- [SET 01.6 · Lista — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12144)
- [SET 01.7 · Lista — Filtro de situação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12383)
- [SET 01.8 · Lista — Filtrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13361)
- [SET 01.9 · Filtros — Opções do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13514)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-036-atualizar-a-lista-de-setores`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Painel "Presença nos hotéis e sedes", que alterna entre Propriedades e Colaboradores, com o setor de maior alcance destacado e uma barra por setor;
- busca de setor, botão **Filtros** e **Exportar relatório**;
- total de setores e ordenação ("Ordenar: A–Z");
- card de cada setor com nome, situação, onde está presente (hotéis, sedes ou os dois), quantidade de hotéis e sedes e de colaboradores;
- paginação com "Mostrando X de Y setores" e "Mostrar mais";
- painel de filtros, opções do filtro, filtro de situação e lista filtrada;
- botão fixo **Adicionar setor** no rodapé;
- estados de carregando, vazio, sem resultados, erro de carregamento e sem permissão.

## O que não deve ser feito (fora do escopo)

- Cadastro, detalhe, edição e relatório, tratados nas TASK-ORG-037 a 040;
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

- [ ] A lista, os cards, a paginação e o botão fixo seguem o frame SET 01.
- [ ] O painel de presença alterna entre Propriedades e Colaboradores e mostra uma barra por setor.
- [ ] **Exportar relatório** abre o relatório de setores da TASK-ORG-040.
- [ ] O painel de filtros, as opções e a lista filtrada seguem os frames SET 01.1 e SET 01.7 a 01.9.
- [ ] Cada estado (carregando, vazio, sem resultados, erro de carregamento e sem permissão) aparece na situação correspondente, como nos frames SET 01.2 a 01.6.

## Pendências

> **PENDENTE:** **Dados do painel de presença.** O painel compara o alcance de cada setor por propriedades e por colaboradores. Falta confirmar se o contrato já devolve esses números para todos os setores numa única consulta.
