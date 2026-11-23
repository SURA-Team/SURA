---
tipo: task
status: aprovado
identificador: TASK-DOC-038
execucao: concluida
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-06
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-06
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-DOC-038 — Atualizar e completar o contrato de Estrutura Organizacional para as features do MVP

## Objetivo

Aplicar ao Contrato OpenAPI de Estrutura Organizacional as decisões aprovadas em 2026-09-23 e acrescentar as operações e os parâmetros que as Feature Specs do MVP exigem e que o contrato ainda não declara, registrando na matriz de permissões onde cada operação de usuário acontece.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional.

Esta Task incorpora o escopo da [TASK-DOC-022 — Atualizar o contrato OpenAPI de Estrutura Organizacional](task-doc-022-atualizar-contrato-estrutura-organizacional.md), que passa a obsoleta. As duas alteravam o mesmo arquivo e foram reunidas em uma única entrega.

O trabalho tem duas partes:

1. **Decisões de 2026-09-23 e revisões de 2026-10-05.** Cinco ADRs do módulo e quatro transversais incidem sobre o contrato. Como o contrato tem precedência sobre a documentação de módulo, ele é o primeiro documento a corrigir. Parte dessas decisões já está no contrato vigente; a Task inclui conferir cada uma e completar o que falta. A revisão de 2026-10-05 do ADR-017 passa o vínculo de setores da propriedade ao tipo de propriedade, e a do ADR-019 acrescenta o código `SECTOR_HAS_LINKED_USERS`.
2. **Features do MVP.** As Feature Specs pedem operações que nenhuma outra Task cobre:
   - a [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md) pede detalhe, edição e inativação de setor, que o contrato registra como não definidos;
   - a [FEAT-ORG-004 — Vínculo de cargos ao setor](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md) pede vínculo de cargos a um setor já existente;
   - a [FEAT-ORG-007 — Busca de propriedades, setores e cargos](../../03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md) pede filtro de situação e ordenação nas listagens.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-038-contrato-de-estrutura-para-as-features`
- **Branch base:** `main`

## O que deve ser feito (escopo)

### Convenções transversais

- Prefixo `/api/v1` em todos os caminhos ([ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md));
- `camelCase` em parâmetros, corpos e respostas ([ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md));
- HTTP 400 com `VALIDATION_ERROR` e rejeição de campos desconhecidos no corpo e na consulta ([ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md));
- HTTP 403 com `FORBIDDEN` e `details.requiredPermission`, e códigos alinhados ao catálogo ([ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)).

### Decisões do módulo

| Origem                                                                                  | O que aplicar                                                                                                                                                                  |
| --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)          | `photoFileId` na entrada; `photoUrl` somente leitura                                                                                                                           |
| [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) | `listPropertyLinkedUsers` apenas como consulta; nenhuma mutação sobre usuários                                                                                                 |
| [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md)              | Revisão de 2026-10-05: `presence` como lista somente leitura derivada dos tipos vinculados; `GET` e `PUT /property-types/{type}/sectors`, com `ETag`, `If-Match`, HTTP 412, HTTP 428 e HTTP 409 com `SECTOR_HAS_LINKED_USERS`; remoção de `PUT /properties/{id}/sectors`; `type` imutável, fora da edição da propriedade; `ETag` e `If-Match` em `PUT /properties/{id}` e `POST /properties/{id}/inactivate` |
| [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)                   | Revisão de 2026-10-05: `SECTOR_HAS_LINKED_USERS` no catálogo de Estrutura Organizacional |
| [ADR-018](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md)        | `exportSectorsReport` devolvendo `text/csv; charset=utf-8`, com erros em envelope JSON                                                                                         |
| [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md)            | `GET /job-titles` com ciclo completo, paginação, ordenação, busca e filtro `sectorType`; renomeação de `roleIds`, `roles` e `rolesCount`                                       |

### Features do MVP

- Declarar o detalhe, a edição e a inativação de setor, com `If-Match` na edição e na inativação, conforme o [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- declarar a operação de vínculo de cargos a um setor existente, conforme a decisão registrada na pendência da FEAT-ORG-004;
- acrescentar o filtro de situação (`status`) a `listProperties`, `listSectors` e `listJobTitles`, com inativos ocultos quando o filtro não é informado, conforme `RN-ORG-167` e `RN-ORG-168`;
- declarar a ordenação disponível em cada listagem;
- declarar o tamanho máximo de página, hoje pendente no contrato;
- declarar o código da permissão de cada operação nova em `x-sura-permissao`.

### Matriz de permissões

Registrar nota explicando que "Transferir Usuário de Propriedade", "Transferir Usuário de Setor" e "Encerrar Vínculo Organizacional" são agrupadas por função nesta matriz, mas executadas pelo Serviço de Usuários, conforme o ADR-016.

Registrar a permissão `structures.propertyTypes.sectors.update`, que altera os setores de um tipo de propriedade, conforme a revisão de 2026-10-05 do ADR-017.

## O que não deve ser feito (fora do escopo)

- Contrato de Autenticação e Acessos, tratado na [TASK-DOC-017](task-doc-017-atualizar-contrato-openapi-autenticacao.md);
- contratos do Serviço de Usuários e do Serviço de Arquivos, tratados na [TASK-DOC-030](task-doc-030-elaborar-contrato-openapi-de-usuarios.md) e na [TASK-DOC-033](task-doc-033-elaborar-contrato-openapi-de-arquivos.md);
- glossário, tratado na [TASK-DOC-023](task-doc-023-criar-glossario-do-vault.md);
- situação "Temporariamente suspensa", código interno e vários responsáveis da propriedade, que dependem de decisão registrada na [FEAT-ORG-001](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- histórico de setor e de cargo, cujo recorte é `posterior`;
- implementação, tratada nas Tasks de backend.

## Regras e referências

- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), versão vigente;
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md);
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-167` e `RN-ORG-168` (status: em revisão);
- [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md), [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), [ADR-018](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md), [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md), todos com `status: aprovado` e `decisao: aceito`; o ADR-017 e o ADR-019 nas versões revisadas em 2026-10-05.

## Dependências

Bloqueada por: aprovação das revisões de 2026-10-05 do [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) e do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e da nova versão da [FEAT-ORG-002 — Vínculo de setores ao tipo de propriedade](../../03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md), que seguem na mesma branch.

Desbloqueia: [TASK-ORG-008](../backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md), [TASK-ORG-009](../backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md), [TASK-ORG-010](../backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md) e [TASK-ORG-011](../backend/task-org-011-implementar-busca-na-estrutura-organizacional.md), além das Tasks `TASK-ORG-001` a `TASK-ORG-006`, que referenciavam a TASK-DOC-022 para o contrato.

## Entregáveis

Contrato de Estrutura Organizacional atualizado em `rascunhos/04-contratos/openapi/` e matriz de permissões anotada em `rascunhos/03-modulos/estrutura-organizacional/`, ambos espelhando o caminho de destino.

## Critérios de aceite

### Decisões de 2026-09-23 e revisões de 2026-10-05

- [x] Todos os caminhos começam com `/api/v1` e nenhuma chave está em `PascalCase`.

  > **Comentário de execução:** o contrato declara `servers: /api/v1`; somado aos caminhos relativos de `paths`, o endereço público de cada operação começa com `/api/v1`, conforme o ADR-012, as convenções dos contratos OpenAPI e o precedente da TASK-DOC-017.

- [x] `PropertyInput` aceita `photoFileId` e não aceita `photoUrl`.
- [x] `Property` devolve `photoUrl` como somente leitura.
- [x] `sector.presence` é uma lista somente leitura, derivada dos tipos de propriedade vinculados ao setor.
- [x] `GET /property-types/{type}/sectors` existe e declara o header `ETag`.
- [x] `PUT /property-types/{type}/sectors` substitui a lista completa, exige `structures.propertyTypes.sectors.update`, declara `If-Match` obrigatório e as respostas 412, 428 e 409 com `SECTOR_HAS_LINKED_USERS`.
- [x] `PUT /properties/{id}/sectors` não existe no contrato.
- [x] A edição da propriedade não aceita `type`, e o cadastro continua exigindo-o.
- [x] `PUT /properties/{id}` e `POST /properties/{id}/inactivate` declaram `If-Match` obrigatório, com respostas 412 e 428.
- [x] `GET /properties/{id}` declara o header `ETag`.
- [x] `GET /job-titles` existe com paginação, ordenação, busca e filtro `sectorType`, e as operações de cadastro, edição, ativação, inativação e exclusão estão declaradas.
- [x] Nenhuma ocorrência de `roleIds`, `roles` ou `rolesCount` permanece no contrato.
- [x] `/sectors/form-options` não devolve cargos.
- [x] `exportSectorsReport` declara `text/csv; charset=utf-8` no sucesso e envelope JSON nos erros.
- [x] `listPropertyLinkedUsers` é somente consulta.
- [x] A matriz de permissões traz a nota sobre onde as três operações de usuário acontecem.
- [x] A matriz de permissões registra `structures.propertyTypes.sectors.update`.

  > **Comentário de execução:** a matriz está `em-revisao` e foi editada no lugar, em `docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md`, conforme a regra 6 de Acervo e elaboração do `AGENTS.md`.

### Features do MVP

- [x] O contrato declara detalhe, edição e inativação de setor.
- [x] A edição e a inativação de setor exigem `If-Match` e declaram as respostas 412 e 428.
- [x] A inativação de setor declara a recusa quando há vínculos ativos, com código de erro do catálogo do ADR-019.
- [x] O contrato declara o vínculo de cargos a um setor existente.
- [x] `listProperties`, `listSectors` e `listJobTitles` aceitam o filtro `status`, e a descrição registra que, sem ele, os inativos não são devolvidos.
- [x] Cada listagem declara os campos de ordenação aceitos.
- [x] O tamanho máximo de página está declarado, e o `PENDENTE` correspondente foi removido.
- [x] Toda operação nova tem `x-sura-permissao`.

### Validação

- [x] Todo código de erro do contrato consta do catálogo do ADR-019.

  > **Comentário de execução:** os códigos de setor e de cargo acrescentados pelo contrato — `SECTOR_NOT_FOUND`, `SECTOR_ALREADY_INACTIVE`, `JOB_TITLE_NOT_FOUND`, `JOB_TITLE_ALREADY_EXISTS`, `JOB_TITLE_ALREADY_ACTIVE`, `JOB_TITLE_ALREADY_INACTIVE`, `JOB_TITLE_HAS_LINKED_USERS` e `JOB_TITLE_IN_USE` — constam da revisão de 2026-10-06 do ADR-019, proposta na mesma branch. O critério depende da aprovação dessa revisão.

- [x] O arquivo passa em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.

## Pendências

As quatro pendências desta Task foram resolvidas por decisões de Eduardo Kipper, responsável pela Task, em 2026-10-06:

| Pendência | Decisão |
| --- | --- |
| Modelo do vínculo de cargos | Catálogo de cargos e lista de cargos no setor: o setor escolhe vários cargos do catálogo por `jobTitleIds`, e um setor existente tem a lista mantida por `GET` e `PUT /sectors/{id}/job-titles`, com `ETag`, `If-Match`, HTTP 412 e HTTP 428 e a permissão `structures.sectors.jobTitles.update`. Diverge de `RN-ORG-79` e `RN-ORG-91`, em revisão |
| Tamanho de página e ordenação | `pageSize` com padrão 20 e máximo 100; ordenação por `name` ou `createdAt`, em `asc` ou `desc`, com padrão `name` em `asc`, em `listProperties`, `listSectors` e `listJobTitles` |
| Rotas e permissões das mutações de cargo | `POST /job-titles` com `structures.jobTitles.create`; `GET` e `PUT /job-titles/{id}` com `structures.jobTitles.read` e `structures.jobTitles.update`; `POST /job-titles/{id}/activate` e `POST /job-titles/{id}/inactivate` com `structures.jobTitles.update`; `DELETE /job-titles/{id}` com `structures.jobTitles.delete`; detalhe, edição e inativação de setor com `structures.sectors.read` e `structures.sectors.update` |
| Exclusão de cargo em uso | Recusada quando o cargo consta da lista de algum setor ou tem ocupantes, com HTTP 409 e `JOB_TITLE_IN_USE`; para tirar de uso, inativa-se o cargo. Diverge de `RN-ORG-96`, em revisão |

A inativação de setor com vínculos ativos usa `SECTOR_HAS_LINKED_USERS`, já presente no catálogo do ADR-019.

Pendências que permanecem no contrato e não bloqueiam os critérios desta Task estão registradas em `x-sura-pendencia` e `x-sura-pendencias`. As escolhas abaixo foram feitas de forma provisória na execução e aguardam decisão do responsável; o contrato mantém o desenho provisório:

> **PENDENTE:** definir se o cargo registra o tipo de setor (`sectorType`), base do filtro de `listJobTitles`, ou se o filtro considera os setores que listam o cargo. Registrada em `createJobTitle`.

> **PENDENTE:** decidir entre os códigos `SECTOR_ALREADY_INACTIVE`, `JOB_TITLE_ALREADY_ACTIVE` e `JOB_TITLE_ALREADY_INACTIVE`, com HTTP 409, e operações idempotentes de ativação e inativação. Registrada em `inactivateSector`, `activateJobTitle`, `inactivateJobTitle` e na revisão do ADR-019.

> **PENDENTE:** decidir entre `JOB_TITLE_HAS_LINKED_USERS` e a reutilização de `JOB_TITLE_IN_USE` na inativação de cargo com ocupantes e na retirada do cargo da lista do setor. Registrada em `inactivateJobTitle`, `replaceSectorJobTitles` e na revisão do ADR-019.

> **PENDENTE:** decidir entre `SECTOR_ALREADY_INACTIVE` e um código próprio, como `SECTOR_INACTIVE`, na recusa do vínculo de cargos a setor inativo. Registrada em `replaceSectorJobTitles` e na revisão do ADR-019.

> **PENDENTE:** decidir se o tipo do setor é editável, como no desenho provisório, ou imutável depois do cadastro. Registrada em `updateSector`.

> **PENDENTE:** confirmar a permissão de `GET /sectors/{id}/job-titles`: `structures.sectors.read`, no desenho provisório, ou `structures.jobTitles.read`. Registrada em `getSectorJobTitles`.

> **PENDENTE:** decidir se a inativação de setor e a ativação e inativação de cargo mantêm a permissão de edição (`*.update`) ou recebem permissão própria, para preservar a distinção de perfis da Matriz de permissões de Estrutura Organizacional. Registrada em `inactivateSector`, `activateJobTitle` e `inactivateJobTitle`.
