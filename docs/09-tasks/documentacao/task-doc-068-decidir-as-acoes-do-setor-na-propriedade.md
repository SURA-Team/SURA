---
tipo: task
status: aprovado
identificador: TASK-DOC-068
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-17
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

Os documentos são alterados no próprio arquivo, em `docs/`, num PR, conforme o ADR-032.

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

- [ ] Cada ação dos frames PROP 05 a 05.2 (detalhe, responsáveis, inativar nesta propriedade, exportar e histórico) tem decisão registrada na FEAT-ORG-002, com quem decidiu e a data.
- [ ] Cada ação aprovada para o MVP tem operação descrita no contrato de Estrutura Organizacional, com permissão, respostas e erros, e o arquivo passa na validação OpenAPI usada no repositório.
- [ ] "Inativar setor nesta propriedade" foi removida, e a seção 5.7 da especificação registra a remoção, sem exceção ao ADR-017.
- [ ] Os documentos alterados estão em `docs/`, em PR, para revisão de quem não é o autor.

## Pendências

As ações do setor na propriedade estão decididas na [DOC-068](https://suricatotask.lovable.app/decisoes) do Suricato, do Tech Lead (perguntas q1 a q19): detalhe, troca de responsáveis e histórico, com exportação em CSV, no MVP; "Inativar setor nesta propriedade" e a exportação de dados do setor não existem. A decisão está registrada na seção 5.7 da especificação, na FEAT-ORG-002 e no Contrato OpenAPI de Estrutura Organizacional, sem exceção ao ADR-017.

As permissões dos responsáveis do setor estão no [ADR-036 — Permissões dos responsáveis do setor na propriedade](../../02-arquitetura/adrs/ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md).

Decisões do executor da Task, pelo ADR-032, registradas no contrato: escopo `property` da permissão `structures.propertySectorManagers.update`, encerramento da responsabilidade pela saída do setor, operação própria para o histórico do setor na propriedade e colunas do CSV (2026-11-17); `PROPERTY_ALREADY_INACTIVE` na propriedade inativa e `userId` repetido recusado (2026-11-15).

> **PENDENTE:** como marcar o principal, como escolher a pessoa e como ver todos os colaboradores do setor são da UX/UI. A proposta está na seção 5.7 da especificação; o contrato aceita qualquer fluxo que envie a lista completa.
