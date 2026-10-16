---
tipo: task
status: rascunho
identificador: TASK-ORG-011
execucao: concluida
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-15
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/rascunho
  - execucao/concluida
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-011 — Implementar a busca de propriedades, setores e cargos

## Objetivo

Implementar nas listagens de propriedades, setores e cargos a busca por texto, os filtros, o filtro de situação, a ordenação e a paginação, conforme a FEAT-ORG-007.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

A [FEAT-ORG-007 — Busca de propriedades, setores e cargos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md) faz parte do recorte do MVP. A busca por nome de cargo já está na [TASK-ORG-004](../../../docs/09-tasks/backend/task-org-004-catalogo-de-cargos-em-rota-propria.md). O filtro de situação e a ordenação entram no contrato pela [TASK-DOC-038](../../../docs/09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md).

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`
- **Branch de trabalho:** `feature/task-org-011-busca-na-estrutura-organizacional`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Busca de propriedades por nome ou CNPJ, sem diferenciar maiúsculas, acentos e máscara, com os filtros de tipo e região;
- busca de setores por texto, com os filtros de presença e tipo;
- filtro de situação em propriedades, setores e cargos, com inativos ocultos quando o filtro não é informado;
- ordenação e paginação conforme a TASK-DOC-038, devolvendo a última página quando a página pedida passa do total.

## O que não deve ser feito (fora do escopo)

- Busca por nome de cargo, já tratada na TASK-ORG-004;
- busca global entre módulos, que não faz parte do MVP e está registrada como proposta no [Discovery de busca global entre módulos](../../../docs/01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md).

## Regras e referências

- [FEAT-ORG-007 — Busca de propriedades, setores e cargos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), ` (status: em revisão);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listProperties`, `listSectors` e `listJobTitles`;
- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md).

## Requisitos técnicos

- A busca não consulta o banco de outro serviço, conforme o ADR-001;
- parâmetro desconhecido na consulta retorna HTTP 400 com `VALIDATION_ERROR`, conforme o [ADR-011](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Dependências

Bloqueada por:

- [TASK-DOC-038 — Completar o contrato de Estrutura Organizacional para as features do MVP](../../../docs/09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md);
- [TASK-ORG-008](../../../docs/09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) e [TASK-ORG-009](../../../docs/09-tasks/backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md), que implementam as listagens.

Desbloqueia: [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) e [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md).

## Estado da entrega

O código está no [SURA#56](https://github.com/SURA-Team/SURA/pull/56), contra a `dev`, na branch `feature/task-org-011-busca-na-estrutura-organizacional`. As evidências dos critérios estão na descrição desse pull request. Este rascunho **registra a conclusão**: todos os critérios da Task estão cumpridos.

## Critérios de aceite

- [x] A busca de propriedades por CNPJ encontra a propriedade com e sem a máscara.
- [x] A busca de propriedades por nome não diferencia maiúsculas nem acentos.
- [x] Sem o filtro de situação, propriedades, setores e cargos inativos não são devolvidos.
- [x] Com o filtro de situação inativa, os registros inativos são devolvidos.
- [x] A resposta informa página, tamanho de página, total de itens e total de páginas.
- [x] Uma página além da última devolve a última página.
- [x] Um parâmetro desconhecido retorna HTTP 400 com `VALIDATION_ERROR`.

## Pendências

**Vocabulário do filtro `region` (decisão do responsável pela Task).** O filtro `region` de `listProperties` aceita as cinco regiões do IBGE em inglês (`north`, `northeast`, `center_west`, `southeast` e `south`), como a resposta as devolve, e filtra pelos estados de cada região (`states_of_region`). Decisão de Guilherme Fischer, em 2026-10-15, ainda sujeita à aprovação do documento. A entrega já segue essa decisão.

> **PENDENTE:** o contrato de Estrutura Organizacional ainda não lista os valores aceitos em `region`.
> - **Proposta:** fechar o enum de `region` no contrato com as cinco regiões em inglês. Eduardo Kipper aceitou o vocabulário atual por ora, na revisão técnica do [SURA#56](https://github.com/SURA-Team/SURA/pull/56), em 2026-10-15.
> - **O que destrava:** a aprovação do vocabulário e o registro do enum nos valores de `region` do contrato de `listProperties`.
> - **O que muda quando destravar:** uma região desconhecida passa a retornar HTTP 400 `VALIDATION_ERROR`, como os demais filtros, em vez de lista vazia.

> **PENDENTE:** `sector.presence` e `propertiesCount` na resposta do setor. O filtro `presence` da listagem já usa os vínculos de setores por tipo de propriedade, mas a resposta do setor ainda sai com `presence` vazia e `propertiesCount` em 0.
> - **O que destrava:** a [TASK-ORG-015](../../../docs/09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md), que liga o cálculo da presença à resposta do setor.

> **PENDENTE:** o repositório e a branch base não constam do texto da Task. Em 03/10, Eduardo indicou o repositório `SURA` com a branch base `dev`, e a entrega seguiu essa indicação.
> - **O que destrava:** registro da definição na Task.
