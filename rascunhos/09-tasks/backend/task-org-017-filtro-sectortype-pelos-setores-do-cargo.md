---
tipo: task
status: rascunho
identificador: TASK-ORG-017
execucao:
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-15
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/rascunho
  - modulo/estrutura-organizacional
  - area/backend
---

# TASK-ORG-017 — Filtro `sectorType` do catálogo de cargos pelos setores que listam o cargo

## Objetivo

Fazer o filtro `sectorType` de `GET /job-titles` devolver os cargos que estão na lista de cargos de algum setor do tipo informado.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

O filtro `sectorType` de `listJobTitles` é critério da [TASK-ORG-004](../../../docs/09-tasks/backend/task-org-004-catalogo-de-cargos-em-rota-propria.md). O código da ORG-004 já aceita e valida o parâmetro, mas **não filtra**: o cargo não tem tipo de setor, e o [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) deixa a base do filtro PENDENTE (pendência de `createJobTitle`). O contrato registra duas alternativas: acrescentar `sectorType` ao cadastro do cargo, ou fazer o filtro considerar os setores que listam o cargo.

Eduardo Kipper escolheu a segunda alternativa, conforme informado pelo responsável pela TASK-ORG-004, Guilherme Fischer, em 2026-10-15: o cargo **não** ganha tipo próprio e herda o tipo dos setores em que aparece. Por exemplo, um cargo listado no setor Recepção, que é do tipo Operacional, aparece no filtro `sectorType=operational`. O critério saiu da TASK-ORG-004 para esta Task, para que a ORG-004 possa ser concluída sem esperar o filtro. **O contrato ainda não registra essa base.**

A lista de cargos de cada setor é entregue pela [TASK-ORG-010](../../../docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md), que esta Task usa como fonte.

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`
- **Branch de trabalho:** `feature/task-org-017-filtro-sectortype-pelos-setores-do-cargo`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Fazer `GET /job-titles` com `sectorType` devolver somente os cargos listados por pelo menos um setor desse tipo, usando os vínculos entre cargos e setores da TASK-ORG-010;
- manter o comportamento atual de `GET /job-titles` sem o filtro;
- combinar o filtro com a busca, a situação, a ordenação e a paginação já existentes, mantendo `totalItems` e `totalPages` coerentes com o resultado filtrado.

## O que não deve ser feito (fora do escopo)

- Acrescentar `sectorType` ao cargo ou criar migration para isso: a base do filtro são os setores, e não um campo do cargo;
- a lista de cargos do setor (`getSectorJobTitles` e `replaceSectorJobTitles`), tratada na TASK-ORG-010;
- ajustes no aplicativo, tratados na [TASK-ORG-006](../../../docs/09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md) e nas telas da [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md).

## Regras e referências

- [TASK-ORG-004 — Catálogo de cargos em rota própria com ciclo completo](../../../docs/09-tasks/backend/task-org-004-catalogo-de-cargos-em-rota-propria.md);
- [TASK-ORG-010 — Implementar o vínculo de cargos ao setor](../../../docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md);
- [ADR-020 — Catálogo de cargos em rota própria](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- [ADR-010 — `camelCase` nos contratos públicos](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) e [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listJobTitles` e `createJobTitle`.

## Requisitos técnicos

- o filtro lê os vínculos entre cargos e setores do próprio serviço de Estrutura Organizacional, sem consultar outro serviço (ADR-001);
- valor inválido de `sectorType` retorna HTTP 400 com `VALIDATION_ERROR`, conforme o ADR-011;
- o parâmetro segue o `camelCase` do ADR-010.

## Dependências

Bloqueada por:

- registro da base do filtro no contrato de Estrutura Organizacional (`listJobTitles` e `createJobTitle`), por Eduardo Kipper;
- [TASK-ORG-010](../../../docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md), que entrega os vínculos entre cargos e setores;
- [TASK-ORG-004](../../../docs/09-tasks/backend/task-org-004-catalogo-de-cargos-em-rota-propria.md), com o pull request na `dev` (já mesclado em 2026-10-14).

Desbloqueia: o critério do filtro `sectorType` da TASK-ORG-004 e a seleção de cargos por tipo de setor nas telas da TASK-ORG-013.

## Critérios de aceite

- [ ] `GET /job-titles` com `sectorType` informado devolve somente os cargos listados por pelo menos um setor desse tipo.
- [ ] Um cargo listado em setores de dois tipos aparece nos filtros dos dois tipos, uma única vez em cada.
- [ ] `GET /job-titles` sem `sectorType` devolve os cargos de todos os tipos, como antes.
- [ ] Com `sectorType` combinado com `search`, `status`, ordenação e paginação, `totalItems` e `totalPages` correspondem ao resultado filtrado.
- [ ] Um `sectorType` com valor fora dos valores de `sector.type` retorna HTTP 400 com `VALIDATION_ERROR`.

## Pendências

> **PENDENTE:** registro da base do filtro no contrato. O contrato de `createJobTitle` ainda lista as duas alternativas, e a escolha de Eduardo Kipper (os setores que listam o cargo) não está registrada nele.
> - **O que destrava:** Eduardo Kipper registrar a base no contrato de Estrutura Organizacional.
> - **O que muda quando destravar:** a pendência do contrato sai, e esta Task deixa de depender de uma decisão não registrada.

> **PENDENTE:** o que acontece com o cargo que não está na lista de nenhum setor, e com o setor inativo. Com o filtro ativo, um cargo sem setor não pode ser classificado por tipo. Esta Task não decide se ele fica fora do resultado e se os setores inativos contam como base.
> - **Decisão do responsável:** o caso do cargo sem setor fica para depois, sem bloquear esta Task (Guilherme Fischer, 2026-10-15, ainda sujeita à aprovação do documento). Observação: o cadastro de cargo do contrato (`JobTitleInput`) não traz setor, e o vínculo do cargo ao setor é da TASK-ORG-010, então um cargo novo pode existir sem setor até esse vínculo ser feito.
> - **O que destrava:** decisão de Eduardo Kipper no contrato e nas regras de negócio.
> - **O que muda quando destravar:** a consulta do filtro e os critérios de aceite.

> **PENDENTE:** o identificador `TASK-ORG-017` e o nome da branch devem ser conferidos no índice de Tasks na hora da promoção. O número `TASK-ORG-016` não é reutilizado, porque já foi usado por um rascunho descartado (o `sectorType` no próprio cargo).
