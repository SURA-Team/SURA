---
tipo: task
status: aprovado
identificador: TASK-ORG-067
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-067 — Excluir o próprio cargo e os descendentes do seletor de cargo superior

## Objetivo

Fazer o seletor de cargo superior do menu Vínculos deixar de oferecer o próprio cargo e os cargos abaixo dele, e tratar o erro de ciclo, usando as operações do contrato, sem alteração visual.

## Contexto

Categoria: frontend (não visual). Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28, frames [VINC 05.2 · Cargos — Cargo superior](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23557) e [VINC 13.1 · Cargo superior — Forma ciclo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25063), e código do `sura-app` (`origin/dev`).

- O seletor (`src/app/links/job-titles/[id].jsx:53`) não oculta o próprio cargo nem os descendentes.
- O [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) já tem o parâmetro `descendantOf` em `listJobTitles`, a operação `updateJobTitleParent` e o erro 409 `JOB_TITLE_HIERARCHY_CYCLE`, mas o backend ainda não os implementa (TASK-ORG-057).

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-067-seletor-de-cargo-superior`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Consultar `listJobTitles` com `descendantOf` para obter os cargos abaixo do cargo editado e excluí-los das opções, junto com o próprio cargo;
- tratar a resposta 409 `JOB_TITLE_HIERARCHY_CYCLE` de `updateJobTitleParent`;
- implementar o mesmo comportamento no mock;
- testes automatizados.

## Fora do escopo

- A tela e os textos, na [TASK-ORG-048](../../../docs/09-tasks/frontend/task-org-048-atualizar-o-cargo-superior-em-vinculos.md);
- a opção "Sem cargo superior", decidida na TASK-DOC-071;
- mudanças no contrato ou no backend.

## Regras e referências

- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), `listJobTitles` (`descendantOf`) e `updateJobTitleParent`;
- [Especificação de UX/UI — Vínculos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md), seção 6.4.

## Requisitos técnicos

- O cargo é tratado como `jobTitle`, nunca como `role`, conforme o [ADR-020](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md).

## Dependências

- TASK-ORG-057, que implementa `descendantOf` e `updateJobTitleParent` no backend;
- destrava a verificação contra a API real da [TASK-ORG-048](../../../docs/09-tasks/frontend/task-org-048-atualizar-o-cargo-superior-em-vinculos.md).

## Critérios de aceite

- [ ] Ao editar o cargo superior de um cargo, as opções não incluem o próprio cargo nem nenhum cargo devolvido por `listJobTitles` com `descendantOf` igual a ele.
- [ ] Uma resposta 409 `JOB_TITLE_HIERARCHY_CYCLE` chega à tela como erro de ciclo identificável, para o estado do frame VINC 13.1 da TASK-ORG-048, e o cargo superior exibido continua o anterior.
- [ ] O mock reproduz a exclusão dos descendentes e o erro de ciclo.
- [ ] Os testes automatizados cobrem o próprio cargo, um descendente direto, um descendente indireto e o erro de ciclo.

## Pendências

Nenhuma pendência identificada.
