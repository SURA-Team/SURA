---
tipo: task
status: aprovado
identificador: TASK-DOC-052
modulo:
  - estrutura-organizacional
  - usuarios
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-DOC-052 — Finalizar as Regras de negócio da Estrutura Organizacional

## Objetivo

Revisar as [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão) até que não contradigam o ADR-017, tenham as pendências da seção 23 resolvidas ou com dono e incorporem as regras decididas nas tasks de documentação deste lote, para que possam ser submetidas ao autor para aprovação.

## Contexto

Categoria: revisão de documento. Módulos: Estrutura Organizacional e Usuários, porque o arquivo também contém as `RN-USER`. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

Situação do documento:

- a seção 23 lista pendências de hierarquia, metadados, estado Bloqueado, casos de uso e revisão editorial;
- há `PENDENTE` na linha 1557, sobre exportação em Excel e PDF;
- a seção 4.2, as `RN-ORG-17` a `RN-ORG-20` e as `RN-ORG-55` a `RN-ORG-60` ainda tratam de vínculo por propriedade, contra o [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-052-regras-de-negocio-da-estrutura`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Editar o documento no lugar, mantendo `status: em-revisao`;
- descontinuar ou reescrever as regras em conflito com o ADR-017, sem reutilizar identificadores (guia para agentes de IA, seção 10);
- resolver cada item da seção 23 e o `PENDENTE` da linha 1557, ou mantê-los como `PENDENTE` com dono e documento de destino;
- incorporar as regras novas decididas nas TASK-DOC-057 a TASK-DOC-072, com identificadores a partir do próximo número livre, pesquisado no momento da edição;
- atualizar a seção 25 (Correspondência de identificadores) com as regras descontinuadas;
- submeter a revisão ao autor para aprovação, sem preencher `aprovado_por` nem `aprovado_em`.

## Fora do escopo

- Tomar as decisões das TASK-DOC-057 a TASK-DOC-072; esta task só incorpora as que já estiverem registradas;
- separar as `RN-USER` em arquivo próprio do módulo de Usuários, que exige decisão à parte.

## Regras e referências

- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [FEAT-ORG-002 — Vínculo de setores ao tipo de propriedade](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md);
- [FEAT-ORG-008 — Vínculos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- [Guia para agentes de IA](../../../docs/00-governanca/guia-para-agentes-de-ia.md), seção 10.

## Dependências

- TASK-DOC-057, TASK-DOC-059, TASK-DOC-062 e TASK-DOC-066, que devem gerar regras novas;
- as demais tasks de documentação deste lote, até a TASK-DOC-072, quando gerarem regras;
- as TASK-DOC-050 e TASK-DOC-055 dependem desta task.

## Critérios de aceite

- [ ] A seção 4.2, as `RN-ORG-17` a `RN-ORG-20` e as `RN-ORG-55` a `RN-ORG-60` foram descontinuadas ou reescritas conforme o ADR-017, e nenhum identificador foi reutilizado.
- [ ] Cada item da seção 23 e o `PENDENTE` da linha 1557 estão resolvidos, com quem decidiu e a data, ou registrados como `PENDENTE` com dono.
- [ ] As regras decididas nas TASK-DOC-057 a TASK-DOC-072 que já estavam registradas foram incorporadas com identificadores novos e sequenciais.
- [ ] A seção 25 lista as regras descontinuadas nesta revisão.
- [ ] O documento continua `em-revisao`, com `aprovado_por` e `aprovado_em` vazios, e a revisão foi submetida ao autor.

## Pendências

> **PENDENTE:** identificar o autor do documento, que fará a aprovação.

> **PENDENTE:** definir se esta revisão espera todas as TASK-DOC-057 a TASK-DOC-072 ou se é feita em etapas, conforme as decisões forem registradas.
