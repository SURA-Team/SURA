---
tipo: task
status: aprovado
identificador: TASK-DOC-046
execucao: concluida
modulo:
  - usuarios
  - estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-22
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/usuarios
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-DOC-046 — Declarar nos contratos de Usuários e de Estrutura Organizacional a contagem de vínculos por setor e os cargos distintos por propriedade

## Objetivo

Declarar no contrato de Usuários uma operação de consumo interno, somente leitura, que devolva por setor e por propriedade a quantidade de usuários ativos e de convites pendentes. Estrutura Organizacional precisa dela para recusar com `SECTOR_HAS_LINKED_USERS` a retirada de um setor do tipo de propriedade.

Declarar também uma consulta de consumo interno, somente leitura, que devolva por propriedade os cargos distintos das pessoas com vínculo oficial nela, para que Estrutura Organizacional calcule o `jobTitlesCount` da propriedade.

No contrato de Estrutura Organizacional, declarar o HTTP 503 de `replacePropertyTypeSectors` quando o Serviço de Usuários estiver indisponível e descrever o `jobTitlesCount` da propriedade conforme a base decidida nesta Task.

## Contexto

Categoria: documentação. Módulos: Usuários, a serviço de Estrutura Organizacional, e Estrutura Organizacional.

O [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) e a operação `replacePropertyTypeSectors` do [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) recusam com HTTP 409 `SECTOR_HAS_LINKED_USERS` a retirada de um setor que tem usuários ativos ou convites pendentes em alguma propriedade do tipo. A resposta informa, em `details.sectors`, cada setor bloqueado e, em `properties`, as propriedades com `linkedUsersCount` e `pendingInvitationsCount`.

Pelo [ADR-001](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), essas contagens pertencem ao Serviço de Usuários. Hoje o [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) só conta por propriedade, em `countPropertyUserLinks`. A pendência do próprio contrato registra que a contagem por setor "não é coberta por este contrato".

O `jobTitlesCount` da propriedade é o critério 5 da [TASK-ORG-010 — Implementar o vínculo de cargos ao setor](../backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md): a quantidade de cargos distintos de quem tem vínculo oficial na propriedade. O vínculo oficial e o cargo de cada pessoa pertencem ao Serviço de Usuários (ADR-016), e a situação de cada cargo pertence a Estrutura Organizacional ([ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md)). Em 2026-10-21, Guilherme Fischer decidiu que o Serviço de Usuários devolve os cargos distintos por propriedade e que o org-api retira os inativos e conta, sem filtrar pelo setor. A decisão está registrada em Pendências e passa pela revisão de Eduardo Kipper no pull request desta Task.

Em 2026-10-15, Guilherme Fischer decidiu que o contrato de Usuários vai trazer essa contagem. A decisão está registrada na [TASK-ORG-005](../../09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md). Sem a operação, o org-api usa um adaptador que sempre informa "sem vínculos", e a retirada de setor nunca é bloqueada.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-046-contagem-de-vinculos-por-setor`
- **Branch base:** `main`
- **Responsável:** Guilherme Fischer

## O que deve ser feito (escopo)

- Declarar no contrato de Usuários uma operação de consumo interno, somente leitura e idempotente, que receba setores e propriedades e devolva, para cada par setor e propriedade, a quantidade de usuários ativos e de convites pendentes;
- definir a contagem de usuários com o mesmo critério de colaborador de `countPropertyUserLinks`: vínculo oficial vigente no setor e na propriedade, com situação `active`, `registration_pending` ou `blocked`;
- definir a contagem de convites pendentes com o mesmo sentido de `pendingInvitationsCount` de `countPropertyUserLinks`: usuários em `invited` ou `invitation_expired` cujo vínculo indicado no convite está no setor e na propriedade, sem os convites em `invitation_cancelled`;
- definir o resultado para setor ou propriedade sem vínculos ou desconhecidos pelo Serviço de Usuários: contagem zero, e não erro;
- declarar uma consulta de consumo interno, somente leitura e idempotente, que receba propriedades e devolva, para cada uma, os identificadores distintos de cargo (`jobTitleId`) das pessoas com vínculo oficial vigente nela, com o mesmo critério de colaborador de `countPropertyUserLinks`, sem filtrar pela situação do cargo nem do setor;
- definir o resultado da consulta de cargos para propriedade sem vínculos ou desconhecida: lista vazia, e não erro;
- declarar a permissão em `x-sura-permissao`, `x-sura-consumidor: estrutura-organizacional` e `x-sura-status: APROVADO_NAO_IMPLEMENTADO` nas operações declaradas;
- substituir no contrato de Usuários a pendência que diz que a contagem por setor não é coberta;
- declarar no contrato de Estrutura Organizacional, em `replacePropertyTypeSectors`, o HTTP 503 com `SERVICE_UNAVAILABLE` da substituição que retira algum setor quando o Serviço de Usuários estiver indisponível, sem alteração de vínculos, conforme a decisão registrada na [TASK-USER-012](../backend/task-user-012-contar-vinculos-por-setor.md);
- descrever no contrato de Estrutura Organizacional o `jobTitlesCount` da propriedade conforme a base decidida nesta Task, no lugar de "Quantidade de cargos".

## O que não deve ser feito (fora do escopo)

- A implementação no Serviço de Usuários e o consumo pelo org-api, tratados na [TASK-USER-012](../backend/task-user-012-contar-vinculos-por-setor.md);
- `Sector.collaboratorsCount`, a métrica `collaborators` do ranking de presença e a coluna Colaboradores do relatório de setores ([TASK-ORG-003](../../09-tasks/backend/task-org-003-exportacao-csv-localizada.md)), que também dependem de contagem por setor, mas não do par setor e propriedade;
- o bloqueio da inativação de setor por vínculos (`RN-ORG-61` a `RN-ORG-64`), tratado na [TASK-ORG-015](../../09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md);
- as responsabilidades ativas (`activeResponsibilitiesCount`) do `SECTOR_HAS_LINKED_USERS` da inativação de setor;
- `pendingInvitationsCount` por propriedade em `countPropertyUserLinks`, tratado na TASK-USER-009, sem Task aprovada;
- a retirada dos cargos inativos e o cálculo do `jobTitlesCount`, feitos pelo org-api na TASK-ORG-010, porque a situação do cargo pertence a Estrutura Organizacional;
- as demais operações do contrato de Estrutura Organizacional.

## Regras e referências

- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) e [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) e [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), quanto às convenções do contrato;
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operação `countPropertyUserLinks` e pendências do documento;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `replacePropertyTypeSectors`, respostas 409 e 503, e o campo `jobTitlesCount` da propriedade;
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md).

## Dependências

Bloqueada por: nenhuma task.

Desbloqueia: [TASK-USER-012 — Contar usuários e convites por setor, consultar os cargos distintos por propriedade e bloquear a retirada de setor do tipo](../backend/task-user-012-contar-vinculos-por-setor.md) e, por ela, o critério 5 da TASK-ORG-010.

## Entregáveis

Contratos `usuarios.openapi.yaml` e `estrutura-organizacional.openapi.yaml` atualizados, em `rascunhos/04-contratos/openapi/`, aprovados e promovidos para `docs/04-contratos/openapi/` na branch.

## Critérios de aceite

- [x] O contrato de Usuários declara a operação de contagem por setor e propriedade, somente leitura, com `x-sura-consumidor: estrutura-organizacional`.
- [x] A operação devolve, para cada par setor e propriedade, a contagem de usuários ativos e a de convites pendentes, com os critérios de contagem descritos no contrato.
- [x] O contrato define que setor ou propriedade sem vínculos ou desconhecidos devolve contagem zero, e não erro.
- [x] O contrato declara a consulta que devolve, por propriedade, os `jobTitleId` distintos das pessoas com vínculo oficial, com `x-sura-consumidor: estrutura-organizacional`, sem filtrar pela situação do cargo nem do setor.
- [x] O contrato define que propriedade sem vínculos ou desconhecida devolve lista vazia de cargos, e não erro.
- [x] A operação declara a permissão em `x-sura-permissao`, e os códigos de erro constam do catálogo do ADR-019.
- [x] O caminho começa com `/api/v1`, e todas as chaves estão em `camelCase`.
- [x] A pendência do contrato de Usuários que dizia que a contagem por setor não é coberta foi substituída.
- [x] O contrato de Estrutura Organizacional declara em `replacePropertyTypeSectors` o HTTP 503 com `SERVICE_UNAVAILABLE` para a substituição que retira algum setor com o Serviço de Usuários indisponível.
- [x] O contrato de Estrutura Organizacional descreve `jobTitlesCount` como a quantidade de cargos distintos de quem tem vínculo oficial na propriedade, sem os cargos inativos.
- [x] Os dois arquivos passam em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.

## Pendências

Nenhuma.

## Decisões

Decisões de Guilherme Fischer, responsável pela Task, em 2026-10-22, na elaboração dos contratos, sob a revisão de Eduardo Kipper no pull request:

- **Contagem por setor e propriedade:** operação própria, `countSectorUserLinks` (`GET /api/v1/users/sector-link-counts`), que recebe setores e propriedades, até 100 de cada por chamada, e devolve um item por par setor e propriedade. Quando o tipo de propriedade tiver mais de 100 propriedades, Estrutura Organizacional faz mais de uma chamada.
- **Cargos distintos por propriedade:** operação própria, `listPropertyJobTitles` (`GET /api/v1/users/property-job-titles`), que recebe até 100 propriedades por chamada e devolve, para cada uma, a lista de `jobTitleId` distintos.
- **Permissão:** as duas operações exigem `users.links.read`, a mesma de `countPropertyUserLinks`, com o mesmo consumidor.

**Base do `jobTitlesCount` (decisão de Guilherme Fischer em 2026-10-21, sob revisão de Eduardo Kipper no pull request desta Task).**
- **Base:** os cargos de quem tem vínculo oficial na propriedade, com o mesmo critério de colaborador de `countPropertyUserLinks`.
- **Cargo repetido:** conta uma vez.
- **Cargo inativo:** fica de fora, e quem o retira é o org-api, porque a situação do cargo pertence a Estrutura Organizacional (ADR-020).
- **Setor:** não entra no filtro, porque a inativação do setor já é recusada enquanto ele tiver pessoas ativas. Esta decisão substitui a parte dos setores inativos da decisão de 2026-10-16 registrada na [TASK-ORG-010](../backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md), cujo critério 5 e cuja pendência sobre o setor inativo já foram revistos na versão promovida pelo pull request #136 do `docs-sura`.
