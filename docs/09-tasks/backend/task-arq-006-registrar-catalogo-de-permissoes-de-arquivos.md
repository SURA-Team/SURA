---
tipo: task
status: aprovado
identificador: TASK-ARQ-006
modulo: arquivos
area: backend
execucao: concluida
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/arquivos
  - execucao/concluida
---

# TASK-ARQ-006 — Registrar o catálogo de permissões de Arquivos

## Objetivo

Registrar no Serviço de Usuários as permissões `files.files.read` e `files.files.create`, para que o perfil `admin` passe a recebê-las e o módulo de Arquivos e o envio da foto da propriedade deixem de ser recusados com `FORBIDDEN`.

## Contexto

Categoria: backend. Módulo: Arquivos.

Pelo [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), o `admin` recebe todas as permissões registradas, e cada serviço registra as próprias em `registerPermissionCatalog`, do [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml). O [Contrato OpenAPI — Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml) declara duas permissões, por decisão de Eduardo Kipper em 2026-10-06:

- `files.files.create` — criar o registro de um arquivo e obter a URL de escrita;
- `files.files.read` — consultar e buscar arquivos e obter o acesso de leitura.

Na `dev` do `SURA`, em 2026-10-23, o `files-api` não registra esse catálogo, e a composição só tem o registro de Estrutura Organizacional (`org-api-catalogo`, TASK-ORG-020). Com a Auth API real resolvendo as permissões (TASK-INFRA-019), o administrador não recebe nenhuma `files.*`, e o `files-api` recusa `createFile`, `searchFiles` e as demais operações. No teste manual de 2026-10-22, isso apareceu como "módulo de arquivos não permitido para o admin" e impediu o envio da foto da propriedade.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/files-api`
- **Branch de trabalho:** `backend/task-arq-006-registrar-catalogo-de-permissoes-de-arquivos`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Declarar no `files-api` o catálogo `files`, com código, descrição e escopos aceitos das duas permissões;
- criar o comando de implantação que envia o catálogo completo a `registerPermissionCatalog` (`PUT /permission-catalogs/files`), idempotente, como o `org_api.register_permission_catalog` da TASK-ORG-020;
- incluir na composição local um serviço que roda o comando uma vez, depois de o `users-api` ficar saudável, sem impedir o `files-api` de subir quando falhar;
- atualizar o `README.md` do `files-api` com o comando.

## Fora do escopo

- Avaliação de escopo nas operações de Arquivos;
- o catálogo de Usuários, na [TASK-USER-014](task-user-014-registrar-catalogo-de-permissoes-de-usuarios.md);
- a ligação do `files-api` à Auth API real, na [TASK-INFRA-019](../infraestrutura/task-infra-019-servicos-reais-no-ambiente-local.md).

## Regras e referências

- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), seção "Registro do catálogo de permissões";
- [Contrato OpenAPI — Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml), descrição geral (permissões);
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operação `registerPermissionCatalog`;
- [TASK-ORG-020](../../09-tasks/backend/task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md), como referência do comando e do serviço `org-api-catalogo`;
- [HLD geral do SURA, seção 5.4](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços).

## Requisitos técnicos

- O comando usa timeout e retentativa na chamada ao Serviço de Usuários, conforme a seção 5.4 do HLD geral;
- o comando termina com código de saída diferente de zero quando o registro falha, e registra o motivo em log estruturado;
- repetir o comando não altera o catálogo.

## Critérios de aceite

- [x] Depois do comando, o Serviço de Usuários tem `files.files.read` e `files.files.create` registradas, com os escopos aceitos definidos.
- [x] Rodar o comando duas vezes não descontinua nenhuma permissão.
- [x] Com o Serviço de Usuários fora do ar, o comando termina com código de saída 1 e o motivo no log.
- [x] Com o catálogo registrado e a TASK-INFRA-019 aplicada, o administrador local recebe HTTP 201 em `createFile` e HTTP 200 em `searchFiles` pelo ponto de entrada. (Pontos 1 e 2 do teste, 2026-10-23: `GET /api/v1/files` 200 para `admin@sura.local`; `POST /api/v1/files` 201 pelo aplicativo no aparelho, no envio da foto da propriedade.)
- [x] Na composição local, o registro roda a cada subida, depois de o `users-api` ficar saudável. (Subidas da composição nos Pontos 2 e 3, 2026-10-23: `files-api-catalogo` rodou em cada `up`, depois do `users-api` saudável, e terminou com código 0.)

## Pendências

> **PENDENTE:** Arquivos não tem matriz de permissões, e o contrato não informa os escopos aceitos. Proposta, a confirmar: registrar as duas sem escopo (`allowedScopes: []`), como o `org-api` fez na TASK-ORG-020.

> **PENDENTE — invalidação ao incluir permissões:** o `admin` recebe todas as permissões registradas, mas o [ADR-030](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), seção "Invalidação do cache de autorização", e a operação `registerPermissionCatalog` só invalidam o cache quando o registro **descontinua** uma permissão. A entrada do cache não expira. No teste de 2026-10-22, depois de registrar os catálogos `users` e `files`, o administrador só recebeu as permissões novas quando a chave do cache foi apagada à mão. Proposta, a confirmar: o registro que **inclui** permissões invalida o cache dos usuários com o `admin`. A mudança exige revisar o ADR-030 e o contrato de Usuários antes da implementação. Sem ela, numa base em que o administrador já tem cache, os critérios que dependem das permissões `files.*` só passam depois de invalidar o cache manualmente.
