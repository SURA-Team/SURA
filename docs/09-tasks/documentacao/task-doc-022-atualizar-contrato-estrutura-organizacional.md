---
tipo: task
status: obsoleto
identificador: TASK-DOC-022
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-05
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-05
tags:
  - tipo/task
  - status/obsoleto
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-022 — Atualizar o contrato OpenAPI de Estrutura Organizacional

> **Obsoleta.** Em 2026-10-05, o escopo e os critérios de aceite desta Task foram incorporados à [TASK-DOC-038 — Atualizar e completar o contrato de Estrutura Organizacional para as features do MVP](task-doc-038-completar-contrato-de-estrutura-para-as-features.md), porque as duas alteravam o mesmo arquivo. As referências a esta Task em outros documentos passam a ser atendidas pela TASK-DOC-038. Este documento é mantido apenas por histórico e não deve ser executado.

## Objetivo

Reescrever o contrato OpenAPI de Estrutura Organizacional conforme as decisões aprovadas em 2026-09-23, e registrar na matriz de permissões onde cada operação acontece.

## Contexto

Módulo de Estrutura Organizacional. Cinco ADRs do módulo e quatro transversais incidem sobre o mesmo contrato. Como o contrato tem precedência sobre a documentação de módulo, ele é o primeiro documento a corrigir, e as tasks `TASK-ORG-001` a `TASK-ORG-006` dependem dele.

## Escopo

### Convenções transversais

- Prefixo `/api/v1` em todos os caminhos ([ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md));
- `camelCase` em parâmetros, corpos e respostas ([ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md));
- HTTP 400 com `VALIDATION_ERROR` e rejeição de campos desconhecidos no corpo e na consulta ([ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md));
- HTTP 403 com `FORBIDDEN` e `details.requiredPermission`, e códigos alinhados ao catálogo ([ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)).

### Decisões do módulo

| Origem | O que aplicar |
|---|---|
| [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) | `photoFileId` na entrada; `photoUrl` somente leitura |
| [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) | `listPropertyLinkedUsers` apenas como consulta; nenhuma mutação sobre usuários |
| [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) | `presence` como lista somente leitura; `ETag` e `If-Match` em `PUT /properties/{id}/sectors`, `PUT /properties/{id}` e `POST /properties/{id}/inactivate`; HTTP 412 e HTTP 428 |
| [ADR-018](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) | `exportSectorsReport` devolvendo `text/csv; charset=utf-8`, com erros em envelope JSON |
| [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) | `GET /job-titles` com ciclo completo, paginação, ordenação, busca e filtro `sectorType`; renomeação de `roleIds`, `roles` e `rolesCount` |

### Matriz de permissões

Registrar nota explicando que "Transferir Usuário de Propriedade", "Transferir Usuário de Setor" e "Encerrar Vínculo Organizacional" são agrupadas por função nesta matriz, mas executadas pelo Serviço de Usuários, conforme o ADR-016.

## Fora do escopo

- Contrato de Autenticação e Acessos, tratado na [TASK-DOC-017](../documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md);
- contrato do Serviço de Usuários e do Serviço de Arquivos, que não existem;
- glossário, tratado na [TASK-DOC-023](task-doc-023-criar-glossario-do-vault.md).

## Regras e referências

- Os nove ADRs citados, todos com `status: aprovado` e `decisao: aceito`;
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md);
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), versão vigente.

## Entregáveis

Contrato atualizado e matriz de permissões anotada, ambos em `rascunhos/`, espelhando o caminho de destino.

## Critérios de aceite

- [ ] Todos os caminhos começam com `/api/v1` e nenhuma chave está em `PascalCase`.
- [ ] `PropertyInput` aceita `photoFileId` e não aceita `photoUrl`.
- [ ] `Property` devolve `photoUrl` como somente leitura.
- [ ] `sector.presence` é uma lista somente leitura.
- [ ] `PUT /properties/{id}/sectors`, `PUT /properties/{id}` e `POST /properties/{id}/inactivate` declaram `If-Match` obrigatório, com respostas 412 e 428.
- [ ] `GET /properties/{id}` declara o header `ETag`.
- [ ] `GET /job-titles` existe com paginação, ordenação, busca e filtro `sectorType`, e as operações de cadastro, edição, ativação, inativação e exclusão estão declaradas.
- [ ] Nenhuma ocorrência de `roleIds`, `roles` ou `rolesCount` permanece no contrato.
- [ ] `/sectors/form-options` não devolve cargos.
- [ ] `exportSectorsReport` declara `text/csv; charset=utf-8` no sucesso e envelope JSON nos erros.
- [ ] `listPropertyLinkedUsers` é somente consulta.
- [ ] Todo código de erro do contrato consta do catálogo do ADR-019.
- [ ] A matriz de permissões traz a nota sobre onde as três operações de usuário acontecem.
- [ ] O arquivo é válido segundo a especificação OpenAPI e os exemplos são consistentes com os schemas.

## Pendências

Nenhuma.

---

**Área:** [Documentação](../../00-governanca/areas/area-documentacao.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
