---
tipo: task
status: aprovado
identificador: TASK-ORG-050
modulo:
  - estrutura-organizacional
  - usuarios
area: backend
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-ORG-050 — Aceitar status múltiplo nas listagens

## Objetivo

Fazer as listagens de propriedades, setores, cargos e usuários aceitarem a combinação de situações que a TASK-DOC-057 definir, com a paginação e o `totalItems` calculados no servidor.

## Contexto

Categoria: backend. Módulos: Estrutura Organizacional e Usuários. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

- Os frames PROP 01.1, SET 01.7 e CARG 01.7 mostram o filtro "Todas / Ativas / Inativas", e a lista de Usuários mostra "Convite pendente", que reúne `invited` e `invitation_expired`.
- Os contratos aceitam um único valor de `status` por chamada. Sem `status`, a lista de propriedades traz as ativas e as em implantação (`RN-ORG-169`).
- No `sura-app`, o filtro "Convite pendente" faz uma requisição por situação e junta as páginas no cliente (`users-service.api.js:52-78`), o que deixa o total aproximado.

A decisão sobre as opções do filtro e sobre o contrato aceitar ou não múltiplos `status` é da TASK-DOC-057.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviços `services/org-api` e `services/users-api`
- **Branch de trabalho:** `backend/task-org-050-status-multiplo-nas-listagens`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-057:

- aceitar em `listProperties`, `listSectors` e `listJobTitles` (`org-api`) e em `listUsers` (`users-api`) os valores e as combinações de `status` registrados no contrato;
- calcular a paginação e o `totalItems` sobre o resultado combinado, no servidor;
- manter o comportamento sem `status` registrado no contrato e nas regras (`RN-ORG-169`, `RN-ORG-167`, `RN-ORG-168` e `RN-ORG-170`), salvo alteração decidida na TASK-DOC-057.

## Fora do escopo

- A definição das opções do filtro e dos selos, na TASK-DOC-057;
- o uso da nova consulta no aplicativo, na TASK-USER-037;
- outros filtros das listagens.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listProperties`, `listSectors` e `listJobTitles`;
- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação `listUsers`;
- `RN-ORG-167` a `RN-ORG-170`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seção 4.1;
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Requisitos técnicos

- Respostas no envelope dos contratos (`success`, `data` com `items` e `pagination`);
- valor de `status` fora do contrato recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- testes de contrato das listagens alteradas.

## Dependências

- **Bloqueante:** TASK-DOC-057, com o contrato atualizado.
- **Destrava** a verificação contra a API real de:
  - [TASK-ORG-029](../../../docs/09-tasks/frontend/task-org-029-atualizar-a-lista-de-propriedades.md);
  - [TASK-ORG-036](../../../docs/09-tasks/frontend/task-org-036-atualizar-a-lista-de-setores.md);
  - [TASK-ORG-041](../../../docs/09-tasks/frontend/task-org-041-atualizar-a-lista-de-cargos.md);
  - [TASK-USER-023](../../../docs/09-tasks/frontend/task-user-023-atualizar-a-lista-de-usuarios.md).
- Consumida pela TASK-USER-037.

## Critérios de aceite

- [ ] `listProperties`, `listSectors`, `listJobTitles` e `listUsers` aceitam os valores e as combinações de `status` definidos na TASK-DOC-057, e cada item devolvido tem uma das situações pedidas.
- [ ] Com mais de um `status`, `totalItems` e `totalPages` são iguais à quantidade real de itens que atendem ao filtro.
- [ ] Sem `status`, cada listagem devolve as situações previstas no contrato vigente.
- [ ] Valor de `status` fora do contrato retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Os testes de contrato cobrem cada combinação de `status` aceita.

## Pendências

> **PENDENTE:** opções do filtro de situação por entidade e aceitação de múltiplos `status` no contrato, a decidir na TASK-DOC-057. Se a decisão for não aceitar múltiplos valores, esta Task deve ser revista ou cancelada.
