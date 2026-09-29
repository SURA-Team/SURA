---
tipo: task
status: aprovado
identificador: TASK-ORG-001
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-09-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-29
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-001 — Vincular a foto da propriedade por `photoFileId`

## Objetivo

Fazer Estrutura Organizacional armazenar `photoFileId` e resolver `photoUrl` junto ao Serviço de Arquivos, com a resiliência exigida para chamadas entre serviços.

## Contexto

Módulo de Estrutura Organizacional. O [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) tira o binário do domínio: a propriedade guarda apenas o identificador do arquivo, e a URL de leitura é resolvida no momento da consulta.

## Escopo

- Receber e persistir `photoFileId` no cadastro e na edição de propriedade;
- resolver `photoUrl` junto ao Serviço de Arquivos na leitura, como campo somente leitura;
- aplicar timeout, retentativa e circuit breaker na chamada;
- devolver a propriedade sem `photoUrl` quando o Serviço de Arquivos estiver indisponível, sem falhar a operação.

## Fora do escopo

- Envio, conversão e ciclo de vida do arquivo, tratados na [TASK-ARQ-001](task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md);
- telas do aplicativo, tratadas na [TASK-ORG-006](../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md);
- contrato, tratado na [TASK-DOC-022](../../09-tasks/documentacao/task-doc-022-atualizar-contrato-estrutura-organizacional.md).

## Regras e referências

- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-003 — Armazenamento de arquivos no Amazon S3](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md);
- [HLD geral do SURA, seção 5.4](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), esquemas `Property` e `PropertyInput`.

## Dependências

Bloqueada por:

- [TASK-DOC-029 — Elaborar o contrato OpenAPI do Serviço de Arquivos](../documentacao/task-doc-029-elaborar-contrato-openapi-de-arquivos.md), que define a operação consultada para resolver `photoUrl`;
- [TASK-ARQ-001 — Envio e ciclo de vida no Serviço de Arquivos](task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md), que implementa essa operação.

## Requisitos técnicos

- `photoUrl` nunca é aceita na entrada: é derivada e somente leitura;
- a URL assinada de leitura tem validade de 15 minutos e não deve ser cacheada além disso;
- a retentativa é permitida por se tratar de leitura idempotente;
- a indisponibilidade do Serviço de Arquivos degrada a resposta, e não a interrompe.

## Critérios de aceite

- [ ] Um cadastro com `photoFileId` persiste o identificador e devolve a propriedade com `photoUrl` resolvida.
- [ ] Um cadastro sem `photoFileId` é aceito e devolve a propriedade sem `photoUrl`.
- [ ] Enviar `photoUrl` na entrada retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Com o Serviço de Arquivos indisponível, a listagem de propriedades responde com sucesso e sem `photoUrl`.
- [ ] A chamada ao Serviço de Arquivos possui timeout configurado e abre o circuito após falhas sucessivas.
- [ ] Uma `photoUrl` resolvida deixa de funcionar após 15 minutos.

## Pendências

Nenhuma.
