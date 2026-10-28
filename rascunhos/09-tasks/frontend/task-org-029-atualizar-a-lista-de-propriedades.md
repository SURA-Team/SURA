---
tipo: task
status: rascunho
identificador: TASK-ORG-029
execucao: concluida
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-28
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
  - area/frontend
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-ORG-029 — Atualizar a lista de propriedades conforme a revisão de telas

## Objetivo

Atualizar no aplicativo a tela de lista de propriedades, com os filtros e todos os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) implementou as telas de propriedades no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção PROPRIEDADES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492). Esta Task leva ao aplicativo a revisão destas telas:

- [PROP 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8369)
- [PROP 01.1 · Lista — Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8502)
- [PROP 01.2 · Lista — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8730)
- [PROP 01.3 · Lista — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8774)
- [PROP 01.4 · Lista — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8813)
- [PROP 01.5 · Lista — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8858)
- [PROP 01.6 · Lista — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8919)
- [PROP 01.7 · Lista — Filtro de situação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8949)
- [PROP 01.8 · Lista — Filtrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9720)
- [PROP 01.9 · Filtros — Opções do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9814)
- [PROP 01.10 · Filtros — Opções de região](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10716)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-029-atualizar-a-lista-de-propriedades`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Cabeçalho com título, subtítulo, busca por propriedade e botão **Filtros**;
- total de propriedades e ordenação ("Ordenar: A–Z");
- card de cada propriedade com nome, CNPJ, avatares e quantidade de colaboradores (ou "Nenhum colaborador") e a situação, com a propriedade inativa esmaecida;
- paginação com "Mostrando X de Y propriedades" e "Mostrar mais";
- painel "Filtrar propriedades" aberto sobre a lista, com situação em chips (Todas, Ativas, Inativas), tipo de propriedade, região, **Limpar (n)** com a quantidade de filtros ativos e **Ver N propriedades** com o total que o filtro vai mostrar;
- listas de opções de filtro e de região e a lista já filtrada;
- botão fixo **Adicionar propriedade** no rodapé;
- estados de carregando, vazio, sem resultados, erro de carregamento e sem permissão.

## O que não deve ser feito (fora do escopo)

- Cadastro, detalhe e edição, tratados nas TASK-ORG-030, 031 e 032;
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

## Estado da entrega

O código está na branch `feature/task-org-029-atualizar-a-lista-de-propriedades` do `sura-app`, criada a partir da `dev`, em seis commits. O link do PR de código entra aqui quando ele for aberto.

Os critérios foram verificados por testes automatizados e, em 2026-10-28, no aplicativo rodando na web em modo mock, com tela de 390 px e o perfil RH, comparado aos frames da página REVIEW TELAS do Figma. Vazio, erro de carregamento e sem permissão não têm cenário no mock de cliente e foram verificados só pelos testes, conforme o registro da [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) sobre critérios verificados contra o mock de cliente.

## Critérios de aceite

- [x] A lista, os cards, a paginação e o botão fixo seguem o frame PROP 01.
- [x] O painel de filtros mostra situação, tipo e região, e **Ver N propriedades** mostra o total que será exibido antes de aplicar.
- [x] **Limpar (n)** mostra a quantidade de filtros ativos e limpa todos.
- [x] A lista filtrada e as listas de opções seguem os frames PROP 01.7 a 01.10.
- [x] Cada estado (carregando, vazio, sem resultados, erro de carregamento e sem permissão) aparece na situação correspondente, como nos frames PROP 01.2 a 01.6.

## Pendências

- **Registro — entrega.** Evidências dos critérios marcados, no `sura-app`:
  - critério 1: o total ("70 propriedades"), "Ordenar: A–Z", o card com a seta, o selo de situação no rodapé e a propriedade inativa esmaecida, "Mostrando X de Y propriedades", "Mostrar mais N" e o botão fixo fora da área que rola (testes `property-card.test.js`, `property-list-pages.test.js` e `property-list-states.test.js`);
  - critério 2: a situação em chips, o tipo e a região, e "Ver N propriedades" contado com a busca e as escolhas do painel antes de aplicar, sem mudar a lista (`property-list-filters.test.js` e `property-list-states.test.js`);
  - critério 3: "Limpar (n)" conta tipo, região e "Inativas", volta tudo ao padrão e aplica na lista (`property-list-filters.test.js` e `property-list-states.test.js`);
  - critério 4: os chips dos filtros aplicados com "Limpar filtros", "N propriedades encontradas" e as listas de opções de tipo e de região, conferidos no aplicativo contra o PROP 01.8 a 01.10;
  - critério 5: carregando, vazio, sem resultados, erro de carregamento e sem permissão (`property-list-states.test.js`), com a barra fixa só onde os frames a mostram.

> **Registro — decisões de execução.** Por decisão de Guilherme Fischer em 2026-10-28, responsável pela Task:
> - a lista carrega 10 propriedades por vez, e o botão diz quantas a próxima carga traz ("Mostrar mais 10"); o PROP 01 mostra 6;
> - a situação oferece só "Ativas", o padrão, e "Inativas", sem a opção "Todas" do escopo, conforme a decisão de Bianca Volpato de 2026-10-23 na seção 4.1 da [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e o contrato, que aceita uma situação por vez;
> - o card mostra a seta para o detalhe e não tem o lápis de edição, como o PROP 01 revisado; a edição fica no detalhe da propriedade;
> - "Ordenar" alterna entre A–Z e Z–A pelo nome (`sortBy=name` e `sortOrder` de `listProperties`), porque nenhum frame desenha as opções;
> - "Limpar (n)" conta só o que difere do padrão (tipo, região e "Inativas"), volta tudo ao padrão e já aplica na lista; sem nada a limpar, fica "Limpar";
> - "Ver N propriedades" considera a busca digitada.

> **Registro — critério 4.** Marcado com ressalva, por decisão de Guilherme Fischer em 2026-10-28. O PROP 01.7 desenha a situação num seletor com "Todas", substituído pelos chips do PROP 01.1, conforme o registro anterior. O PROP 01.10 desenha as opções de região como "Região — PENDENTE", e o aplicativo mantém as cinco regiões do país que já usava (Norte, Nordeste, Centro-Oeste, Sudeste e Sul).

> **PENDENTE:** vocabulário de `region`. O contrato e o PROP 01.10 ainda não definem as opções de região.
> - **O que destrava:** a definição do vocabulário de `region` no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e o desenho das opções no Figma.
> - **O que muda quando destravar:** as opções do filtro de região no aplicativo.

> **PENDENTE:** a seção 5.1 da [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) ainda cita o lápis no card, a contagem "Mostrando X–Y de Z" com paginação numerada e o painel com "Limpar" e "Aplicar filtros", que esta Task mudou. A atualização da especificação depende de decisão de UX/UI.
