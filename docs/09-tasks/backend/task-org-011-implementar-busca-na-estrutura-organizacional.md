---
tipo: task
status: aprovado
identificador: TASK-ORG-011
execucao:
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-03
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-011 — Implementar a busca de propriedades, setores e cargos

## Objetivo

Implementar nas listagens de propriedades, setores e cargos a busca por texto, os filtros, o filtro de situação, a ordenação e a paginação, conforme a FEAT-ORG-007.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

A [FEAT-ORG-007 — Busca de propriedades, setores e cargos](../../03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md) faz parte do recorte do MVP. A busca por nome de cargo já está na [TASK-ORG-004](task-org-004-catalogo-de-cargos-em-rota-propria.md). O filtro de situação e a ordenação entram no contrato pela [TASK-DOC-038](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-org-011-busca-na-estrutura-organizacional`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Busca de propriedades por nome ou CNPJ, sem diferenciar maiúsculas, acentos e máscara, com os filtros de tipo e região;
- busca de setores por texto, com os filtros de presença e tipo;
- filtro de situação em propriedades, setores e cargos, com inativos ocultos quando o filtro não é informado;
- ordenação e paginação conforme a TASK-DOC-038, devolvendo a última página quando a página pedida passa do total.

## O que não deve ser feito (fora do escopo)

- Busca por nome de cargo, já tratada na TASK-ORG-004;
- busca global entre módulos, que não faz parte do MVP e está registrada como proposta no [Discovery de busca global entre módulos](../../01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md).

## Regras e referências

- [FEAT-ORG-007 — Busca de propriedades, setores e cargos](../../03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RB-GCA-113-F` a `RB-GCA-113-I` (status: em revisão);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listProperties`, `listSectors` e `listJobTitles`;
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md).

## Requisitos técnicos

- A busca não consulta o banco de outro serviço, conforme o ADR-001;
- parâmetro desconhecido na consulta retorna HTTP 400 com `VALIDATION_ERROR`, conforme o [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Dependências

Bloqueada por:

- [TASK-DOC-038 — Completar o contrato de Estrutura Organizacional para as features do MVP](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md);
- [TASK-ORG-008](task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) e [TASK-ORG-009](task-org-009-implementar-cadastro-e-manutencao-de-setores.md), que implementam as listagens.

Desbloqueia: [TASK-ORG-012](../frontend/task-org-012-telas-de-propriedades.md) e [TASK-ORG-013](../frontend/task-org-013-telas-de-setores-e-cargos.md).

## Critérios de aceite

- [ ] A busca de propriedades por CNPJ encontra a propriedade com e sem a máscara.
- [ ] A busca de propriedades por nome não diferencia maiúsculas nem acentos.
- [ ] Sem o filtro de situação, propriedades, setores e cargos inativos não são devolvidos.
- [ ] Com o filtro de situação inativa, os registros inativos são devolvidos.
- [ ] A resposta informa página, tamanho de página, total de itens e total de páginas.
- [ ] Uma página além da última devolve a última página.
- [ ] Um parâmetro desconhecido retorna HTTP 400 com `VALIDATION_ERROR`.

## Pendências

> **PENDENTE:** definir o repositório e a branch base. O serviço de Estrutura Organizacional ainda não existe no repositório de backend.

> **PENDENTE:** definir o comportamento do texto de busca de setores e os campos de ordenação, que a TASK-DOC-038 registra no contrato.
