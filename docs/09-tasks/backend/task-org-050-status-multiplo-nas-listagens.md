---
tipo: task
status: obsoleto
identificador: TASK-ORG-050
modulo:
  - estrutura-organizacional
area: backend
atualizado_em: 2026-11-17
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-050 — Aceitar `status=all` nas listagens de Estrutura Organizacional

Substituída pela spec specs/019-opcoes-de-filtro-do-servidor/ (ADR-039).

## Objetivo

Fazer `listProperties`, `listSectors`, `listJobTitles` e `exportSectorsReport` aceitarem o valor `all` no parâmetro `status`, que devolve os registros de todas as situações e é o que a opção "Todas", padrão das listas, envia, conforme a TASK-DOC-057 e a DEC-012 do Tech Lead.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

- Os frames PROP 01.1, SET 01.7 e CARG 01.7 mostram o filtro "Todas / Ativas / Inativas", com "Todas" como padrão.
- Pela decisão DOC-057 (q3) do Tech Lead, de 2026-10-28, o filtro aceita uma situação por vez, sem status múltiplo. Pela DEC-012 do Tech Lead, de 2026-11-16, "Todas" envia `status=all`; pela atualização da q1 em 2026-11-17, esta Task é revista no lugar, em vez de cancelada, e não inclui `listUsers`.
- O [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) define o schema `StatusFilter` (`all`, `active` e `inactive`) para as quatro operações, que estão em `AJUSTE_APROVADO` porque o `org-api` ainda não aceita `all`.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-050-status-multiplo-nas-listagens`
- **Branch base:** `dev`
- **Responsável:** definido na tarefa do Suricato

## Escopo

- Aceitar `status` com `all`, `active` ou `inactive` (schema `StatusFilter`) em `listProperties`, `listSectors`, `listJobTitles` e `exportSectorsReport`;
- com `all`, devolver os registros de todas as situações, inclusive os inativos, com a paginação e o `totalItems` calculados no servidor;
- manter o comportamento sem `status` previsto no contrato: os inativos não são devolvidos;
- fazer `exportSectorsReport` usar os mesmos filtros de `listSectors`.

## Fora do escopo

- `listUsers`, que continua com um `status` por vez; o "Convite pendente" segue com duas requisições juntadas no aplicativo;
- o uso do `status=all` no aplicativo, nas TASK-ORG-029, TASK-ORG-036 e TASK-ORG-041;
- outros filtros das listagens.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listProperties`, `listSectors`, `listJobTitles` e `exportSectorsReport` e schema `StatusFilter`;
- `RN-ORG-167` a `RN-ORG-170`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md);
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 4.1;
- [TASK-DOC-057](../../../docs/09-tasks/documentacao/task-doc-057-filtro-de-situacao-e-status-multiplo-nas-listagens.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Requisitos técnicos

- Respostas no envelope do contrato (`success`, `data` com `items` e `pagination`);
- valor de `status` fora de `StatusFilter`, ou mais de um valor, recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- `x-sura-status` das quatro operações passa a `IMPLEMENTADO` no contrato depois do merge;
- testes de contrato das listagens alteradas.

## Dependências

- **Bloqueante:** TASK-DOC-057, com o contrato atualizado (`SURA-Team/docs-sura#257`).
- **Destrava** a verificação contra a API real de:
  - [TASK-ORG-029](../../../docs/09-tasks/frontend/task-org-029-atualizar-a-lista-de-propriedades.md);
  - [TASK-ORG-036](../../../docs/09-tasks/frontend/task-org-036-atualizar-a-lista-de-setores.md);
  - [TASK-ORG-041](../../../docs/09-tasks/frontend/task-org-041-atualizar-a-lista-de-cargos.md).

## Critérios de aceite

- [ ] `listProperties`, `listSectors`, `listJobTitles` e `exportSectorsReport` com `status=all` devolvem os registros de todas as situações, inclusive os inativos.
- [ ] Com `status=all`, `totalItems` e `totalPages` são iguais à quantidade real de itens.
- [ ] Com `active` ou `inactive`, cada item devolvido tem a situação pedida; sem `status`, os inativos não são devolvidos.
- [ ] Valor de `status` fora de `StatusFilter`, ou mais de um valor, retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Os testes de contrato cobrem `all`, `active`, `inactive` e a ausência de `status` nas quatro operações.

## Pendências

> **Registro — Task revista no lugar, 2026-11-17.** O escopo anterior (aceitar a combinação de situações, com status múltiplo, em `listProperties`, `listSectors`, `listJobTitles` e `listUsers`) foi substituído pela decisão DOC-057 (q3) e pela DEC-012 do Tech Lead (q1 atualizada em 2026-11-17): a Task implementa só o `status=all` no `org-api`, sai o `users-api` e entra o `exportSectorsReport`. O título mudou de "Aceitar status múltiplo nas listagens" para o atual; o nome do arquivo e o da branch continuam os mesmos. Saiu a pendência sobre a decisão da TASK-DOC-057.
