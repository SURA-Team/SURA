---
tipo: task
status: aprovado
identificador: TASK-DOC-033
execucao: concluida
modulo: arquivos
area: documentacao
atualizado_em: 2026-12-04
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-06
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
  - area/documentacao
  - modulo/arquivos
---

# TASK-DOC-033 — Elaborar o contrato OpenAPI do Serviço de Arquivos

## Objetivo

Elaborar o primeiro contrato OpenAPI do Serviço de Arquivos, com as operações e os estados que o ADR-003, o ADR-015 e o ADR-023 já decidiram, para que as tasks de implementação e de consumo do serviço tenham rotas concretas.

## Contexto

Módulo de Arquivos. A [seção 5.3 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#53-microsserviços) exige que cada serviço publique contrato OpenAPI, e a [seção 6.2](../../02-arquitetura/hld/hld-geral-sura.md#62-arquivos) remete ao contrato do módulo os tipos permitidos, o tamanho máximo, a retenção e a verificação antimalware.

O contrato não existe: as [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) registram como `PENDENTE` a publicação das rotas do Serviço de Arquivos, e a seção 12 do HLD geral lista a elaboração do contrato de Arquivos entre as pendências de evolução.

Sem ele, a TASK-ARQ-001 não tem rotas para implementar, a TASK-ARQ-002 não tem onde encontrar os limites de dimensões, e a TASK-ORG-001 não tem a operação que consulta para resolver `photoUrl`.

## Escopo

- Operação de criação do registro do arquivo, que devolve `fileId` e URL assinada de escrita, com validação de tipo e tamanho ([ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md));
- operação de emissão de URL assinada de leitura, com validade de 15 minutos ([ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md));
- estados do arquivo, incluindo quarentena, liberado e removido, e a recusa de URL de leitura a arquivo em quarentena ([ADR-023](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md));
- tipos aceitos (JPEG, PNG, WebP e HEIC), tamanho máximo de 10 MB e limites de dimensões das imagens;
- respostas de erro conforme as convenções vigentes: `camelCase`, `/api/v1`, HTTP 400 com `VALIDATION_ERROR` e HTTP 403 com `FORBIDDEN` ([ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) e [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md));
- registro do novo arquivo nas [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) e no `redocly.yaml`.

## Fora do escopo

- Implementação do serviço, tratada na [TASK-ARQ-001](../backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md) e na [TASK-ARQ-002](../backend/task-arq-002-quarentena-e-verificacao-de-conteudo.md);
- integração com o serviço de varredura, documentada na [TASK-INFRA-006](../infraestrutura/task-infra-006-definir-o-servico-de-varredura-antimalware.md);
- Overview e HLD do módulo de Arquivos;
- tipos de arquivo que ainda não existem no SURA.

## Regras e referências

- [ADR-003 — Armazenamento de arquivos em buckets privados](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md);
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) (status: em revisão; não constitui decisão aprovada);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), como referência de estrutura e de componentes compartilhados.

## Dependências

Bloqueada por: nenhuma task.

Desbloqueia:

- [TASK-ARQ-001 — Envio e ciclo de vida no Serviço de Arquivos](../backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md), que precisa das rotas;
- [TASK-ARQ-002 — Quarentena e verificação de conteúdo dos arquivos](../backend/task-arq-002-quarentena-e-verificacao-de-conteudo.md), que precisa dos limites de dimensões;
- [TASK-ORG-001 — Vincular a foto da propriedade por `photoFileId`](../backend/task-org-001-foto-da-propriedade-por-filed.md), que consulta a emissão de URL de leitura.

## Entregáveis

Contrato `arquivos.openapi.yaml` e as Convenções dos contratos OpenAPI atualizadas, ambos em `rascunhos/`, espelhando o caminho de destino em `docs/04-contratos/openapi/`.

## Critérios de aceite

- [x] O contrato declara a criação do registro, com `fileId` e URL assinada de escrita na resposta.
- [x] O contrato declara a emissão de URL assinada de leitura, com validade de 15 minutos descrita.
- [x] Os tipos aceitos e o tamanho máximo de 10 MB estão declarados, e a recusa responde HTTP 400 com `VALIDATION_ERROR`.
- [x] O estado de quarentena está declarado, e a emissão de URL de leitura para arquivo em quarentena tem resposta de erro definida.
- [x] Os limites de dimensões das imagens estão declarados com os valores aprovados.
- [x] Todos os caminhos começam com `/api/v1`, e todas as chaves estão em `camelCase`.
- [x] Todo código de erro do contrato consta do catálogo do ADR-019.
- [x] O arquivo passa em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.
- [x] As Convenções dos contratos OpenAPI listam o contrato de Arquivos na tabela de organização.

## Registro de conclusão

Executada em 2026-10-06, na branch `docs/task-doc-033-040-contrato-de-arquivos`, com as decisões de Eduardo Kipper da mesma data:

- [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml): `createFile` (`POST /files`) devolve `fileId` e `uploadUrl`, valida `contentType` (JPEG, PNG, WebP e HEIC) e `sizeBytes` (até 10 MB) com HTTP 400 e `VALIDATION_ERROR`, e declara as dimensões máximas de 8000 × 8000 px, sem mínimo, validadas na quarentena; `FileStatus` declara `quarantined`, `released` e `removed`; `issueFileReadUrl` (`GET /files/{fileId}/read-url`, tag `Interno`, `x-sura-consumidor: [estrutura-organizacional]`) emite URL de leitura válida por 15 minutos e responde HTTP 409 com `FILE_IN_QUARANTINE` para arquivo em quarentena;
- `servers` declara `/api/v1`, e todas as chaves estão em `camelCase`;
- códigos usados: `VALIDATION_ERROR`, `FORBIDDEN` e `AUTH_ACCESS_TOKEN_FAILED`, do catálogo vigente, e `FILE_NOT_FOUND` e `FILE_IN_QUARANTINE`, acrescentados na revisão de 2026-10-06 do [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- `npx @redocly/cli lint` (versão 2.58.2) valida o arquivo sem erros. Os três avisos `no-unused-components` desta etapa (`Page`, `PageSize` e `Pagination`) deixam de existir com a busca da TASK-DOC-040;
- as [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) listam o contrato de Arquivos na tabela de organização, registram a extensão `x-sura-consumidor` e a tag `Interno` e substituem a nota sobre integrações internas pela decisão de 2026-10-06.

O registro do contrato no `redocly.yaml` (`arquivos: root: docs/04-contratos/openapi/arquivos.openapi.yaml`) entra no passo de promoção, porque o caminho de destino só existe depois dela.

## Pendências

Não há pendências abertas nesta Task. As decisões de 2026-10-06 resolveram as duas anteriores: os limites de dimensões são de no máximo 8000 × 8000 px, sem mínimo, e as operações consumidas apenas por outros serviços ficam no contrato do serviço provedor, com a tag `Interno` e a extensão `x-sura-consumidor`. As lacunas que permanecem no contrato estão em `x-sura-pendencias` e `x-sura-pendencia`.
