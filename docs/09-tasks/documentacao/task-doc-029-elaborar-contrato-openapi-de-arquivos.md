---
tipo: task
status: aprovado
identificador: TASK-DOC-029
modulo: arquivos
area: documentacao
atualizado_em: 2026-09-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-29
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/arquivos
---

# TASK-DOC-029 — Elaborar o contrato OpenAPI do Serviço de Arquivos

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

- [ADR-003 — Armazenamento de arquivos no Amazon S3](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md);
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

- [ ] O contrato declara a criação do registro, com `fileId` e URL assinada de escrita na resposta.
- [ ] O contrato declara a emissão de URL assinada de leitura, com validade de 15 minutos descrita.
- [ ] Os tipos aceitos e o tamanho máximo de 10 MB estão declarados, e a recusa responde HTTP 400 com `VALIDATION_ERROR`.
- [ ] O estado de quarentena está declarado, e a emissão de URL de leitura para arquivo em quarentena tem resposta de erro definida.
- [ ] Os limites de dimensões das imagens estão declarados com os valores aprovados.
- [ ] Todos os caminhos começam com `/api/v1`, e todas as chaves estão em `camelCase`.
- [ ] Todo código de erro do contrato consta do catálogo do ADR-019.
- [ ] O arquivo passa em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.
- [ ] As Convenções dos contratos OpenAPI listam o contrato de Arquivos na tabela de organização.

## Pendências

> **PENDENTE:** decidir os limites de dimensões aceitos para imagens (largura e altura máximas, e mínimas se houver). O ADR-023 exige a validação, mas não fixa os valores. O contrato só pode declará-los depois dessa decisão humana.

> **PENDENTE:** decidir onde ficam as operações consumidas apenas por outros serviços, como a emissão de URL de leitura usada por Estrutura Organizacional. As [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) dizem que integrações internas "não pertencem ao contrato público", enquanto a seção 5.3 do HLD geral exige contrato OpenAPI para as interfaces REST e o [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) gera os mocks a partir dele. A mesma decisão afeta a TASK-DOC-030 e a TASK-DOC-031.
