---
tipo: task
status: rascunho
identificador: TASK-ORG-017
execucao: concluida
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-22
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/rascunho
  - modulo/estrutura-organizacional
  - area/backend
  - execucao/concluida
---

# TASK-ORG-017 — Filtro `sectorType` do catálogo de cargos pelos setores que listam o cargo

## Objetivo

Fazer o filtro `sectorType` de `GET /job-titles` devolver os cargos que estão na lista de cargos de algum setor do tipo informado.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

O filtro `sectorType` de `listJobTitles` é critério da [TASK-ORG-004](task-org-004-catalogo-de-cargos-em-rota-propria.md). O código da ORG-004 já aceita e valida o parâmetro, mas **não filtra**: o cargo não tem tipo de setor, e o [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) deixa a base do filtro PENDENTE (pendência de `createJobTitle`). O contrato registra duas alternativas: acrescentar `sectorType` ao cadastro do cargo, ou fazer o filtro considerar os setores que listam o cargo.

Eduardo Kipper escolheu a segunda alternativa, conforme informado pelo responsável pela TASK-ORG-004, Guilherme Fischer, em 2026-10-15: o cargo **não** ganha tipo próprio e herda o tipo dos setores em que aparece. Por exemplo, um cargo listado no setor Recepção, que é do tipo Operacional, aparece no filtro `sectorType=operational`. O critério saiu da TASK-ORG-004 para esta Task, para que a ORG-004 possa ser concluída sem esperar o filtro. A base passa a ser registrada no contrato de Estrutura Organizacional junto com a conclusão desta Task, por decisão de Guilherme Fischer em 2026-10-22 (ver Decisões).

A lista de cargos de cada setor é entregue pela [TASK-ORG-010](task-org-010-implementar-vinculo-de-cargos-ao-setor.md), que esta Task usa como fonte.

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`
- **Branch de trabalho:** `feature/task-org-017-filtro-sectortype-pelos-setores-do-cargo`
- **Branch base:** `dev`
- **Pull request de código:** [SURA-Team/SURA#94](https://github.com/SURA-Team/SURA/pull/94), com a evidência de cada critério de aceite

## O que deve ser feito (escopo)

- Fazer `GET /job-titles` com `sectorType` devolver somente os cargos listados por pelo menos um setor desse tipo, usando os vínculos entre cargos e setores da TASK-ORG-010;
- manter o comportamento atual de `GET /job-titles` sem o filtro;
- combinar o filtro com a busca, a situação, a ordenação e a paginação já existentes, mantendo `totalItems` e `totalPages` coerentes com o resultado filtrado.

## O que não deve ser feito (fora do escopo)

- Acrescentar `sectorType` ao cargo ou criar migration para isso: a base do filtro são os setores, e não um campo do cargo;
- a lista de cargos do setor (`getSectorJobTitles` e `replaceSectorJobTitles`), tratada na TASK-ORG-010;
- ajustes no aplicativo, tratados na [TASK-ORG-006](../frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md) e nas telas da [TASK-ORG-013](../frontend/task-org-013-telas-de-setores-e-cargos.md).

## Regras e referências

- [TASK-ORG-004 — Catálogo de cargos em rota própria com ciclo completo](task-org-004-catalogo-de-cargos-em-rota-propria.md);
- [TASK-ORG-010 — Implementar o vínculo de cargos ao setor](task-org-010-implementar-vinculo-de-cargos-ao-setor.md);
- [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- [ADR-010 — `camelCase` nos contratos públicos](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) e [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listJobTitles` e `createJobTitle`.

## Requisitos técnicos

- o filtro lê os vínculos entre cargos e setores do próprio serviço de Estrutura Organizacional, sem consultar outro serviço (ADR-001);
- valor inválido de `sectorType` retorna HTTP 400 com `VALIDATION_ERROR`, conforme o ADR-011;
- o parâmetro segue o `camelCase` do ADR-010.

## Dependências

Bloqueada por:

- registro da base do filtro no contrato de Estrutura Organizacional (`listJobTitles` e `createJobTitle`), feito no mesmo pull request da conclusão desta Task (ver Decisões);
- [TASK-ORG-010](task-org-010-implementar-vinculo-de-cargos-ao-setor.md), que entrega os vínculos entre cargos e setores;
- [TASK-ORG-004](task-org-004-catalogo-de-cargos-em-rota-propria.md), com o pull request na `dev` (já mesclado em 2026-10-14).

Desbloqueia: o critério do filtro `sectorType` da TASK-ORG-004 e a seleção de cargos por tipo de setor nas telas da TASK-ORG-013.

## Critérios de aceite

- [x] `GET /job-titles` com `sectorType` informado devolve somente os cargos listados por pelo menos um setor desse tipo.
- [x] Um cargo listado em setores de dois tipos aparece nos filtros dos dois tipos, uma única vez em cada.
- [x] `GET /job-titles` sem `sectorType` devolve os cargos de todos os tipos, como antes.
- [x] Com `sectorType` combinado com `search`, `status`, ordenação e paginação, `totalItems` e `totalPages` correspondem ao resultado filtrado.
- [x] Um `sectorType` com valor fora dos valores de `sector.type` retorna HTTP 400 com `VALIDATION_ERROR`.

## Decisões

- **Base do filtro (Guilherme Fischer, 2026-10-22).** O filtro `sectorType` considera os setores que listam o cargo (a segunda alternativa do contrato), porque está de acordo com o modelo atual, em que o cargo não pertence a um setor, e com as telas atuais, que não têm tipo de setor no cadastro do cargo. É a mesma alternativa atribuída a Eduardo Kipper no Contexto. O registro no contrato de Estrutura Organizacional (`listJobTitles` e `createJobTitle`) acompanha esta Task.
- **Setor inativo (Guilherme Fischer, 2026-10-22).** Só os setores ativos entram na base do filtro: um cargo listado apenas por setores inativos do tipo não aparece no filtro desse tipo.

## Pendências

**Registro da base no contrato (resolvida).** A base decidida em 2026-10-22 entra no contrato de Estrutura Organizacional pelo pull request da conclusão desta Task, com a retirada da pendência de `createJobTitle`.

> **PENDENTE:** o cargo que não está na lista de nenhum setor ativo. Pela base decidida, ele não aparece com o filtro `sectorType` e continua aparecendo sem o filtro; é o que esta Task implementa. A decisão de 2026-10-15 deixou o caso para depois, sem bloquear esta Task.
> - **O que destrava:** confirmação de Eduardo Kipper, e o registro nas regras de negócio, se ele quiser outro comportamento.
> - **O que muda quando destravar:** a consulta do filtro, se o comportamento mudar.

**Identificador e branch (resolvida).** `TASK-ORG-017` está no índice de Tasks, e a branch `feature/task-org-017-filtro-sectortype-pelos-setores-do-cargo` foi usada no código e no `docs-sura`. O número `TASK-ORG-016` não foi reutilizado.
