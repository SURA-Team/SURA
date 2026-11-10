---
tipo: task
status: rascunho
identificador: TASK-ORG-056
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-11-10
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/estrutura-organizacional
  - execucao/concluida
execucao: concluida
---

# TASK-ORG-056 — Adequar o org-api ao contrato de Propriedades

## Objetivo

Corrigir as diferenças entre o `org-api` e o contrato aprovado de Estrutura Organizacional nas operações de propriedade, e implementar `listPropertyLinkedUsers`, que o contrato já define.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28, a partir do relatório do backend.

Na `dev` do `SURA`, em 2026-10-28:

- `present_property` (`api/presenters.py:10-42`) não devolve `managerName` nem `sectors`, e omite `collaboratorsCount` quando o valor é `None`, embora o schema `Property` o declare obrigatório;
- `PropertyUpdateInput` aceita `managerId` opcional (`api/schemas/property.py:41`), mas o contrato o exige em `PropertyUpdateInput`;
- `GET /properties/{id}/linked-users` (`listPropertyLinkedUsers`) não existe em `api/routes/properties.py`;
- `_ensure_manager_candidate` (`application/property_service.py:371-396`) lê no máximo o limite de candidatos de `listPropertyManagerCandidates` e responde HTTP 503 quando a lista vem cheia sem o `managerId`, enquanto o contrato prevê 503 só sem resposta do Serviço de Usuários.

O contrato não precisa de decisão para os três primeiros pontos. O quarto depende de uma lacuna do contrato de Usuários (ver Pendências).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-056-conformidade-do-org-api-com-o-contrato-de-propriedades`
- **Branch base:** `dev`
- **Responsável:** Henrique Gravi

## Escopo

- `getProperty` devolve `managerName` quando a propriedade tem `managerId`, e `sectors` (lista de `SectorRef` dos setores do tipo da propriedade, ADR-017);
- `listProperties` e `getProperty` devolvem `collaboratorsCount`, como o schema `Property` exige;
- `updateProperty` recusa o corpo sem `managerId` com HTTP 400 e `VALIDATION_ERROR`, conforme `PropertyUpdateInput`, exceto na propriedade inativa, que fica sem responsável (`RN-ORG-21`), por decisão de Eduardo Kipper de 2026-11-05;
- `listPropertyLinkedUsers` (`GET /properties/{id}/linked-users`): paginação por `page` e `pageSize`, itens `LinkedUser` com `email` presente só para quem tem `users.personalData.read` e sem `cpf`, que sai do `LinkedUser` por decisão de Eduardo Kipper de 2026-11-05, permissão `structures.properties.read`, 404 `PROPERTY_NOT_FOUND`; a fonte é `listPropertyUserLinks`, do contrato de Usuários (ADR-016).

## Fora do escopo

- `Property.history`, na TASK-ORG-058;
- o comportamento de `collaboratorsCount` com o Serviço de Usuários indisponível (ver Pendências);
- a conferência do responsável sem o limite de candidatos, enquanto o contrato de Usuários não tiver a consulta por identificador (ver Pendências);
- a atualização de `x-sura-status` no contrato, na TASK-DOC-078.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `getProperty`, `listProperties`, `updateProperty` e `listPropertyLinkedUsers` e schemas `Property`, `PropertyUpdateInput`, `SectorRef` e `LinkedUser`;
- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações `listPropertyUserLinks` e `listPropertyManagerCandidates`;
- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- `updateProperty` mantém o controle otimista por `If-Match` (ADR-017);
- campos ausentes ou desconhecidos recusados com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- `email` de `LinkedUser` ausente do objeto sem `users.personalData.read`, e não nulo nem mascarado;
- testes de contrato das quatro operações.

## Dependências

- **Relacionada:** TASK-DOC-078, que sincroniza `x-sura-status` e lista as operações não implementadas.
- **Destrava** a verificação contra a API real de:
  - [TASK-ORG-031](../../../docs/09-tasks/frontend/task-org-031-atualizar-o-detalhe-e-a-inativacao-da-propriedade.md);
  - [TASK-ORG-034](../../../docs/09-tasks/frontend/task-org-034-atualizar-colaboradores-vinculados-e-transferencia.md).

## Critérios de aceite

- [x] `getProperty` de uma propriedade com responsável devolve `managerName` igual ao nome do usuário de `managerId` quando o responsável está entre os 50 primeiros candidatos de `listPropertyManagerCandidates` e o Serviço de Usuários responde; nos demais casos, a resposta continua HTTP 200, sem o `managerName`, até a consulta por identificador da TASK-DOC-084.
- [x] `getProperty` devolve `sectors` com os setores do tipo da propriedade, no formato `SectorRef`.
- [x] Com o Serviço de Usuários disponível, `getProperty` e `listProperties` sempre trazem `collaboratorsCount`.
- [x] `PUT /properties/{id}` de uma propriedade `active` ou em `implementation` sem `managerId` retorna HTTP 400 com `VALIDATION_ERROR` e `details.field` igual a `managerId`, sem alterar a propriedade; na propriedade inativa, o corpo sem `managerId` é aceito, e um `managerId` informado retorna HTTP 400 com `VALIDATION_ERROR` e `details.field` igual a `managerId`, sem alterar a propriedade.
- [x] `GET /properties/{id}/linked-users` devolve a página de colaboradores com `pagination`; com `users.personalData.read`, os itens trazem `email`; sem ela, o campo não existe no objeto; os itens não trazem `cpf`.
- [x] `GET /properties/{id}/linked-users` de propriedade inexistente retorna HTTP 404 com `PROPERTY_NOT_FOUND`, e sem `structures.properties.read` retorna HTTP 403.
- [x] Os testes de contrato cobrem os casos acima.

## Pendências

> **PENDENTE:** o schema `Property` declara `collaboratorsCount` obrigatório e não anulável, e o contrato não define a resposta quando o Serviço de Usuários não responde (para `Sector`, o campo é `null`). O comportamento deve ser decidido na TASK-DOC-065 e registrado no contrato antes de ser implementado.

> **PENDENTE:** `listPropertyManagerCandidates` aceita `limit` de 1 a 50 e não busca por identificador. Por decisão de Eduardo Kipper de 2026-11-05, o contrato de Usuários ganha uma consulta de usuário por identificador(es) para Estrutura Organizacional. Até ela existir, conferir um responsável fora dos 50 primeiros candidatos responde HTTP 503, e `managerName` fica ausente quando o responsável não está entre os 50 primeiros, quando deixou de ser candidato ou quando o Serviço de Usuários não responde. Documento de destino: contrato de Usuários, na TASK-DOC-084 (rascunho em SURA-Team/docs-sura#236).

> **Registro — decisão de 2026-11-06.** Na edição de uma propriedade inativa, um `managerId` informado é recusado com HTTP 400 `VALIDATION_ERROR` em `managerId`, sem consultar o Serviço de Usuários: para definir um responsável, a propriedade é reativada (`activateProperty`). Decisão de Eduardo Kipper de 2026-11-06, registrada no Suricato (decisão ORG-056, item b1) e aplicada no `org-api` (SURA-Team/SURA#119) e no `PropertyUpdateInput` do contrato de Estrutura Organizacional.
