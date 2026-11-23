---
tipo: task
status: aprovado
identificador: TASK-ORG-010
execucao: concluida
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-22
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-ORG-010 — Implementar o vínculo de cargos ao setor

## Objetivo

Implementar no serviço de Estrutura Organizacional o vínculo de cargos a um setor e a consulta do cargo dentro do setor, conforme a FEAT-ORG-004.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

A [FEAT-ORG-004 — Vínculo de cargos ao setor](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md) faz parte do recorte do MVP. Hoje o contrato só vincula cargos no cadastro do setor (`jobTitleIds`). A operação de vínculo a um setor existente entra no contrato pela [TASK-DOC-038](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `feature/task-org-010-vinculo-de-cargos-ao-setor`
- **Branch base:** `dev`
- **Pull requests de código:** [SURA-Team/SURA#82](https://github.com/SURA-Team/SURA/pull/82) (critérios 1 a 4) e [SURA-Team/SURA#93](https://github.com/SURA-Team/SURA/pull/93) (critério 5), com a evidência de cada critério de aceite

## O que deve ser feito (escopo)

- Implementar o vínculo de cargos a um setor existente, definido pela TASK-DOC-038;
- recusar o vínculo a setor inativo e de cargo inativo;
- devolver, no detalhe do setor, os cargos vinculados;
- emitir evento de auditoria na alteração do vínculo, conforme o [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- verificar a permissão por meio da Auth API;
- calcular o `jobTitlesCount` da propriedade como a quantidade de cargos distintos de quem tem vínculo oficial nela, em vez de devolvê-lo fixo em `0`. (Vindo da [TASK-ORG-004](task-org-004-catalogo-de-cargos-em-rota-propria.md).)

## O que não deve ser feito (fora do escopo)

- Catálogo de cargos, tratado na [TASK-ORG-004](task-org-004-catalogo-de-cargos-em-rota-propria.md);
- ocupantes do cargo, cujo recorte é `posterior`.

## Regras e referências

- [FEAT-ORG-004 — Vínculo de cargos ao setor](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-201` e `RN-ORG-105` (status: em revisão);
- [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md).

## Requisitos técnicos

- O termo `role` não é usado para cargo; o cargo usa `jobTitle`, conforme o ADR-020;
- as respostas de erro seguem o catálogo do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Dependências

Bloqueada por:

- [TASK-DOC-038 — Completar o contrato de Estrutura Organizacional para as features do MVP](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md);
- [TASK-ORG-004 — Catálogo de cargos em rota própria com ciclo completo](task-org-004-catalogo-de-cargos-em-rota-propria.md);
- [TASK-USER-012 — Contar usuários e convites por setor, consultar os cargos distintos por propriedade e bloquear a retirada de setor do tipo](task-user-012-contar-vinculos-por-setor.md), que implementa a consulta dos cargos distintos por propriedade declarada pela [TASK-DOC-046](../documentacao/task-doc-046-declarar-contagem-de-vinculos-por-setor.md), só para o critério do `jobTitlesCount`.

Desbloqueia: [TASK-ORG-013](../frontend/task-org-013-telas-de-setores-e-cargos.md).

## Critérios de aceite

- [x] Um cargo ativo vinculado a um setor ativo aparece no detalhe do setor.
- [x] O vínculo a um setor inativo é recusado.
- [x] O vínculo de um cargo inativo é recusado.
- [x] A alteração do vínculo gera evento de auditoria.
- [x] A propriedade devolve `jobTitlesCount` com a quantidade de cargos distintos de quem tem vínculo oficial nela, contando uma vez o cargo repetido, deixando de fora os cargos inativos e sem filtrar pelo setor, e não fixo em `0`. (Vindo da TASK-ORG-004; a decisão está registrada em Pendências.)

## Decisões

- **Critério 1 — detalhe do setor (Eduardo Kipper, 2026-10-22).** `getSectorJobTitles` vale como o "detalhe do setor" do critério 1: os cargos saíram de `getSector`, como prevê a [TASK-ORG-021](task-org-021-retirar-cargos-do-cadastro-de-setor.md), e o critério continua marcado. Decisão de Eduardo Kipper em 2026-10-22, registrada em [revisão de Eduardo Kipper no docs-sura#134](https://github.com/SURA-Team/docs-sura/pull/134#pullrequestreview-5616546837).
- **Critério 5 — cargo fora do catálogo (Eduardo Kipper, 2026-10-22).** Um `jobTitleId` que vem do Serviço de Usuários, mas não está no catálogo de cargos de Estrutura Organizacional, não conta no `jobTitlesCount`, porque não é possível confirmar que é um cargo ativo. Decisão de Eduardo Kipper em 2026-10-22, registrada em [revisão de Eduardo Kipper no docs-sura#134](https://github.com/SURA-Team/docs-sura/pull/134#pullrequestreview-5616546837) e na aprovação do [SURA-Team/SURA#93](https://github.com/SURA-Team/SURA/pull/93#pullrequestreview-5616427445).

## Pendências

> **PENDENTE:** ajustar a descrição de `jobTitlesCount` no [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), que hoje diz que Estrutura Organizacional "retira os cargos inativos e conta o restante" e não menciona o cargo fora do catálogo, para registrar a decisão de 2026-10-22 sobre o critério 5.
> - **O que destrava:** uma alteração do contrato, em rascunho, com aprovação humana.
> - **O que muda quando destravar:** só o texto do contrato; o código do SURA-Team/SURA#93 já segue a decisão.


**Repositório e branch base (resolvida).** A entrega foi feita no `SURA-Team/SURA`, serviço `services/org-api`, a partir da `dev`, registrada em "Repositório e branch".

**Modelo do vínculo (decidido).** Um cargo do catálogo pode constar da lista de cargos de vários setores, conforme a `RN-ORG-201`, que substitui a `RN-ORG-79` e a `RN-ORG-91` (descontinuadas por decisão de Eduardo Kipper de 2026-10-06, registrada na [TASK-DOC-038](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md)).

**Base do `jobTitlesCount` (decisão de Eduardo Kipper, informada por Guilherme Fischer em 2026-10-16).**
- **Base:** os cargos de quem tem vínculo oficial na propriedade, isto é, os cargos de quem está lotado nela, e não os cargos dos setores do tipo da propriedade.
- **Cargo repetido:** conta uma vez, ainda que várias pessoas ou vários setores o tenham.
- **Inativos:** o cargo inativo fica de fora da contagem.
- **Setor:** não entra no filtro. A parte desta decisão sobre os setores inativos foi substituída pela decisão de Guilherme Fischer de 2026-10-21, registrada na [TASK-DOC-046](../documentacao/task-doc-046-declarar-contagem-de-vinculos-por-setor.md), com a concordância de Eduardo Kipper no docs-sura#136: a inativação do setor já é recusada enquanto ele tiver pessoas ativas.

**Setor inativo (resolvida).** O setor não entra no filtro do `jobTitlesCount`, pela decisão de 2026-10-21 registrada na TASK-DOC-046.

**Cargos distintos por propriedade no Serviço de Usuários (resolvida).** A [TASK-DOC-046](../documentacao/task-doc-046-declarar-contagem-de-vinculos-por-setor.md) declarou `listPropertyJobTitles` no contrato de Usuários e descreveu o `jobTitlesCount` no contrato de Estrutura Organizacional, e a [TASK-USER-012](task-user-012-contar-vinculos-por-setor.md) implementou a consulta. O cálculo usa o cache e a degradação da contagem de colaboradores (TASK-ORG-005): sem resposta do Serviço de Usuários, a propriedade sai sem `jobTitlesCount`.
