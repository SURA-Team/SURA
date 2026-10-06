---
tipo: task
status: rascunho
identificador: TASK-DOC-030
execucao: concluida
modulo:
  - usuarios
  - estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-06
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-06
tags:
  - tipo/task
  - status/rascunho
  - execucao/concluida
  - area/documentacao
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-DOC-030 — Elaborar o contrato OpenAPI do Serviço de Usuários

## Objetivo

Elaborar o primeiro contrato OpenAPI do Serviço de Usuários, cobrindo as operações que o ADR-016 já atribuiu a esse serviço: a consulta de vínculos e contagens de colaboradores e a movimentação e a inativação de colaboradores.

## Contexto

Módulo de Usuários, com consumo pelo módulo de Estrutura Organizacional. O [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) tira de Estrutura Organizacional as mutações sobre usuários e faz esse módulo obter vínculos e contagens por consulta síncrona à API de Usuários.

O contrato não existe: as [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) registram como `PENDENTE` a publicação das rotas de movimentação e inativação do Serviço de Usuários, e o módulo não tem documentação em `docs/03-modulos/usuarios/`. Sem o contrato, a TASK-ORG-005 não sabe qual operação consultar, e a TASK-USER-003 não tem o que implementar.

## Escopo

- Operação de consulta de vínculos e de contagens de colaboradores por propriedade, somente leitura;
- `POST /users/{id}/transfer`, para transferência de propriedade ou de setor, conforme o ADR-016;
- `POST /users/{id}/inactivate`, para encerramento do vínculo, conforme o ADR-016;
- permissão exigida por operação, com as permissões da [matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) verificadas pelo Serviço de Usuários, conforme o ADR-016;
- respostas de erro conforme as convenções vigentes: `camelCase`, `/api/v1`, HTTP 400 com `VALIDATION_ERROR` e HTTP 403 com `FORBIDDEN`;
- registro do novo arquivo nas [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) e no `redocly.yaml`.

## Fora do escopo

- Demais operações de Usuários, como cadastro, consulta e atualização de dados funcionais, que dependem de documentação do módulo ainda inexistente;
- implementação da consulta, tratada na [TASK-USER-003](../backend/task-user-003-consulta-de-vinculos-e-contagens.md);
- consumo por Estrutura Organizacional, tratado na [TASK-ORG-005](../backend/task-org-005-consulta-de-vinculos-e-contagens.md);
- revogação de sessões na inativação, tratada na [TASK-AUTH-016](../../09-tasks/backend/task-auth-016-refresh-token-por-dispositivo.md);
- perfis e permissões, que entram neste mesmo contrato pela [TASK-DOC-031](task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), conforme a revisão de 2026-10-02 do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- Overview e HLD do módulo de Usuários.

## Regras e referências

- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) e [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), quanto às convenções do contrato;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `listPropertyLinkedUsers`, que consome a consulta;
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão; não constitui decisão aprovada).

## Dependências

Bloqueada por: nenhuma task.

Desbloqueia:

- [TASK-USER-003 — Expor a consulta de vínculos e contagens no Serviço de Usuários](../backend/task-user-003-consulta-de-vinculos-e-contagens.md);
- [TASK-ORG-005 — Consultar vínculos e contagens no Serviço de Usuários](../backend/task-org-005-consulta-de-vinculos-e-contagens.md);
- [TASK-DOC-031 — Registrar perfis e permissões no contrato de Usuários](task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), que acrescenta ao contrato as operações de perfis e permissões.

## Entregáveis

Contrato `usuarios.openapi.yaml` e as Convenções dos contratos OpenAPI atualizadas, ambos em `rascunhos/`, espelhando o caminho de destino em `docs/04-contratos/openapi/`.

## Critérios de aceite

- [x] O contrato declara a consulta de vínculos e de contagens de colaboradores por propriedade, sem efeito colateral.
- [x] O contrato declara `POST /users/{id}/transfer` e `POST /users/{id}/inactivate`, cada um com sua permissão em `x-sura-permissao`.
- [x] Nenhuma operação de mutação sobre usuários usa caminho sob `/properties`.
- [x] Todos os caminhos começam com `/api/v1`, e todas as chaves estão em `camelCase`.
- [x] Todo código de erro do contrato consta do catálogo do ADR-019.
- [x] O arquivo passa em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.
- [x] As Convenções dos contratos OpenAPI listam o contrato de Usuários na tabela de organização.

Evidência do critério sobre o catálogo: `VALIDATION_ERROR`, `FORBIDDEN` e `AUTH_ACCESS_TOKEN_FAILED` constam do catálogo vigente do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md); `USER_NOT_FOUND`, `USER_ALREADY_INACTIVE` e `USER_IS_LAST_PROPERTY_MANAGER` constam da revisão proposta do ADR-019; e `SERVICE_UNAVAILABLE` foi acrescentado ao catálogo do ADR-019 pela seção "Código de erro" do [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), aceito, cujo registro no texto do ADR-019 é feito pela [TASK-DOC-029](task-doc-029-registrar-service-unavailable-no-catalogo-e-no-contrato.md). A evidência pelo ADR-025 foi aceita por Eduardo Kipper em 2026-10-06.

## Pendências

A localização da consulta de vínculos e contagens foi decidida por Eduardo Kipper em 2026-10-06: as operações consumidas apenas por outros serviços ficam no contrato OpenAPI do serviço que as fornece, com a tag `Interno` e a extensão `x-sura-consumidor`, conforme as [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md). A mesma pendência continua registrada na [TASK-DOC-031](task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md) e na [TASK-DOC-033](task-doc-033-elaborar-contrato-openapi-de-arquivos.md), que podem aplicar a decisão.

O registro do contrato no `redocly.yaml`, previsto no escopo, acontece na promoção do contrato para `docs/04-contratos/openapi/`, quando o caminho de destino passa a existir.
