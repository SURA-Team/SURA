---
tipo: task
status: aprovado
identificador: TASK-DOC-068
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-15
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-068 — Decidir as ações do setor dentro da propriedade

## Objetivo

Levar a Produto e à arquitetura a decisão sobre quais ações existem no setor dentro de uma propriedade (frames PROP 05) e registrá-la na Feature Spec, no contrato e, se houver exceção, no ADR-017, para destravar a [TASK-ORG-035](../../../docs/09-tasks/frontend/task-org-035-atualizar-o-setor-na-propriedade.md).

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28, página REVIEW TELAS do Figma, [seção PROPRIEDADES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492), frames [PROP 05 · Setor — Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8049), [PROP 05.1 · Setor — Editar — Responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8145) e [PROP 05.2 · Setor — Histórico — Versão A](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8649).

- A [TASK-ORG-035](../../../docs/09-tasks/frontend/task-org-035-atualizar-o-setor-na-propriedade.md) está aprovada, mas a própria pendência dela diz que só deveria ser aprovada depois desta decisão.
- As ações dos frames — detalhe, responsáveis, inativar nesta propriedade, exportar e histórico — não têm operação no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml).
- "Inativar setor nesta propriedade" contraria o [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), em que o setor se relaciona ao tipo de propriedade.
- No aplicativo, a tela existe só em mock (`sura-app`, `src/services/property-sectors/property-sectors-service.js:3-25`).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-068-setor-na-propriedade`
- **Branch base:** `main`
- **Responsável:** Guilherme Fischer

## Escopo

- Levar a Produto e à arquitetura a lista das ações dos frames PROP 05 a 05.2 e o conflito com o ADR-017, e obter a decisão sobre cada ação: existe no MVP, fica `posterior` ou é removida;
- registrar a decisão, com quem decidiu e a data, na [FEAT-ORG-002 — Vínculo de setores ao tipo de propriedade](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md) e na seção 5.7 da [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md);
- descrever no contrato as operações aprovadas;
- se a decisão criar exceção por propriedade, propor nova versão do ADR-017.

Os documentos são alterados no próprio arquivo, em `docs/`, num PR em rascunho, conforme o ADR-032.

## Fora do escopo

- A implementação, na TASK-ORG-063 (backend) e na TASK-ORG-066 (aplicativo);
- a revisão da TASK-ORG-035, feita na TASK-DOC-079;
- alterações visuais nos frames.

## Regras e referências

- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [FEAT-ORG-002 — Vínculo de setores ao tipo de propriedade](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md);
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 5.7;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md), que registrou a falta de operações para os frames PROP 05.

## Dependências

- Decisão de Produto e de arquitetura (Tech Lead) sobre as ações do setor na propriedade;
- destrava a [TASK-ORG-035](../../../docs/09-tasks/frontend/task-org-035-atualizar-o-setor-na-propriedade.md), a TASK-ORG-063 e a TASK-ORG-066;
- a TASK-DOC-079 revê a TASK-ORG-035 conforme esta decisão.

## Critérios de aceite

- [x] Cada ação dos frames PROP 05 a 05.2 (detalhe, responsáveis, inativar nesta propriedade, exportar e histórico) tem decisão registrada na FEAT-ORG-002, com quem decidiu e a data.
- [x] Cada ação aprovada para o MVP tem operação descrita no contrato de Estrutura Organizacional, com permissão, respostas e erros, e o arquivo passa na validação OpenAPI usada no repositório.
- [x] "Inativar setor nesta propriedade" foi removida, e a seção 5.7 da especificação registra a remoção, sem exceção ao ADR-017.
- [ ] Os documentos alterados estão em `docs/`, em PR em rascunho, para revisão de quem não é o autor.

## Pendências

Decisão de Guilherme Fischer, executor da Task, de 2026-11-13, pelo ADR-032: detalhe e responsáveis ficam no MVP; "Inativar" e "Exportar dados do Financeiro" são removidas, pelo ADR-017 e pelo ADR-018; o histórico fica como `posterior`. Registrada na seção 5.7 da especificação e na FEAT-ORG-002.

Critério 2: o contrato descreve `getPropertySector`, `getPropertySectorManagers` e `replacePropertySectorManagers`, com `structures.properties.read` na leitura e a nova `structures.sectorManagers.update` na substituição, e o filtro opcional `sectorId` em `listPropertyLinkedUsers`. Só há acréscimos, sem erro novo no catálogo. O `npx @redocly/cli lint estrutura-organizacional` passa sem erros. A Matriz de permissões foi atualizada.

> **PENDENTE:** o contrato adota desenhos provisórios, marcados em `x-sura-pendencias`, para quem pode ser responsável do setor, o limite de responsáveis, a transferência ou o desligamento do responsável e a recusa em propriedade inativa. As três primeiras são pendências da TASK-DOC-083 e aguardam o executor desta Task. Como marcar o principal e como escolher a pessoa são da UX/UI, e o contrato aceita qualquer fluxo que envie a lista completa.
