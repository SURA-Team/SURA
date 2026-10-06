---
tipo: task
status: aprovado
identificador: TASK-DOC-038
execucao:
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-05
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-05
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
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

- [ ] Todos os caminhos começam com `/api/v1` e nenhuma chave está em `PascalCase`.
- [ ] `PropertyInput` aceita `photoFileId` e não aceita `photoUrl`.
- [ ] `Property` devolve `photoUrl` como somente leitura.
- [ ] `sector.presence` é uma lista somente leitura, derivada dos tipos de propriedade vinculados ao setor.
- [ ] `GET /property-types/{type}/sectors` existe e declara o header `ETag`.
- [ ] `PUT /property-types/{type}/sectors` substitui a lista completa, exige `structures.propertyTypes.sectors.update`, declara `If-Match` obrigatório e as respostas 412, 428 e 409 com `SECTOR_HAS_LINKED_USERS`.
- [ ] `PUT /properties/{id}/sectors` não existe no contrato.
- [ ] A edição da propriedade não aceita `type`, e o cadastro continua exigindo-o.
- [ ] `PUT /properties/{id}` e `POST /properties/{id}/inactivate` declaram `If-Match` obrigatório, com respostas 412 e 428.
- [ ] `GET /properties/{id}` declara o header `ETag`.
- [ ] `GET /job-titles` existe com paginação, ordenação, busca e filtro `sectorType`, e as operações de cadastro, edição, ativação, inativação e exclusão estão declaradas.
- [ ] Nenhuma ocorrência de `roleIds`, `roles` ou `rolesCount` permanece no contrato.
- [ ] `/sectors/form-options` não devolve cargos.
- [ ] `exportSectorsReport` declara `text/csv; charset=utf-8` no sucesso e envelope JSON nos erros.
- [ ] `listPropertyLinkedUsers` é somente consulta.
- [ ] A matriz de permissões traz a nota sobre onde as três operações de usuário acontecem.
- [ ] A matriz de permissões registra `structures.propertyTypes.sectors.update`.

### Features do MVP

- [ ] O contrato declara detalhe, edição e inativação de setor.
- [ ] A edição e a inativação de setor exigem `If-Match` e declaram as respostas 412 e 428.
- [ ] A inativação de setor declara a recusa quando há vínculos ativos, com código de erro do catálogo do ADR-019.
- [ ] O contrato declara o vínculo de cargos a um setor existente.
- [ ] `listProperties`, `listSectors` e `listJobTitles` aceitam o filtro `status`, e a descrição registra que, sem ele, os inativos não são devolvidos.
- [ ] Cada listagem declara os campos de ordenação aceitos.
- [ ] O tamanho máximo de página está declarado, e o `PENDENTE` correspondente foi removido.
- [ ] Toda operação nova tem `x-sura-permissao`.

### Validação

- [ ] Todo código de erro do contrato consta do catálogo do ADR-019.
- [ ] O arquivo passa em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.

## Pendências

> **PENDENTE:** decidir o modelo do vínculo de cargos. As regras dizem que o cargo pertence a um único setor e não muda de setor; o contrato vincula cargos pelo cadastro do setor e filtra o catálogo por tipo de setor. A decisão está registrada na FEAT-ORG-004 e precisa existir antes do critério de vínculo.

> **PENDENTE:** definir o tamanho máximo de página e os campos de ordenação de cada listagem.

> **PENDENTE:** definir as rotas, os campos de entrada e os códigos de permissão das mutações de cargo. O ADR-020 exige o ciclo completo e "permissões próprias por ação", mas não nomeia rotas nem permissões; o contrato vigente declara apenas `GET /job-titles`.

> **PENDENTE:** definir a condição e o código de erro da recusa de exclusão de cargo em uso. A TASK-ORG-004 remete às regras de negócio do módulo, que estão em revisão.
