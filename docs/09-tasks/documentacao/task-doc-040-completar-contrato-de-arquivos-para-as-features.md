---
tipo: task
status: aprovado
identificador: TASK-DOC-040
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

# TASK-DOC-040 — Completar o contrato de Arquivos para as features do MVP

## Objetivo

Acrescentar ao contrato do Serviço de Arquivos os detalhes do arquivo no envio, o acesso de pré-visualização e a busca de arquivos, exigidos pelas Feature Specs do MVP.

## Contexto

Categoria: documentação. Módulo: Arquivos.

A [TASK-DOC-033](task-doc-033-elaborar-contrato-openapi-de-arquivos.md) cria o contrato com o envio em duas etapas e o ciclo de vida das fotos. As Feature Specs do MVP pedem:

- [FEAT-ARQ-001 — Envio de arquivo com detalhes](../../03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md): detalhes do arquivo, responsável pelo envio e data, e situação distinguível entre em verificação, liberado e removido;
- [FEAT-ARQ-002 — Pré-visualização de arquivo](../../03-modulos/arquivos/features/feat-arq-002-pre-visualizacao-de-arquivo.md): acesso temporário de leitura com verificação de permissão;
- [FEAT-ARQ-007 — Busca de arquivos](../../03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md): busca paginada com filtros.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-040-contrato-de-arquivos-para-as-features`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Acrescentar ao registro do arquivo os detalhes definidos na FEAT-ARQ-001, o responsável pelo envio, a data de envio e a situação;
- declarar a consulta do detalhe do arquivo;
- declarar a obtenção do acesso temporário de leitura, com validade de 15 minutos, recusado para arquivo em verificação, conforme o [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) e o [ADR-023](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md);
- declarar a busca paginada de arquivos, com texto e os filtros de tipo, responsável pelo envio e data de envio;
- declarar a permissão de cada operação em `x-sura-permissao`.

## O que não deve ser feito (fora do escopo)

- Alteração, exclusão, pastas, etiquetas, histórico e permissões por pasta, cujo recorte é `posterior`;
- filtros por propriedade, setor e etiqueta, que dependem de decisões ainda abertas;
- implementação, tratada nas Tasks de backend.

## Regras e referências

- [ADR-003 — Armazenamento de arquivos em buckets privados](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md);
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) e os ADR-010, ADR-011, ADR-012 e ADR-019.

## Dependências

Bloqueada por: [TASK-DOC-033 — Elaborar o contrato OpenAPI do Serviço de Arquivos](task-doc-033-elaborar-contrato-openapi-de-arquivos.md), que cria o arquivo.

Desbloqueia: [TASK-ARQ-003](../backend/task-arq-003-registrar-detalhes-e-liberar-pre-visualizacao.md) e [TASK-ARQ-004](../backend/task-arq-004-implementar-busca-de-arquivos.md).

## Entregáveis

Contrato do Serviço de Arquivos atualizado em `rascunhos/04-contratos/openapi/`, espelhando o caminho de destino.

## Critérios de aceite

- [x] O registro do arquivo declara os detalhes, o responsável pelo envio, a data de envio e a situação.
- [x] A situação do arquivo distingue em verificação, liberado e removido.
- [x] O contrato declara a consulta do detalhe do arquivo.
- [x] O acesso temporário de leitura declara validade de 15 minutos e recusa para arquivo em verificação.
- [x] A busca é paginada e aceita texto e os filtros de tipo, responsável pelo envio e data de envio.
- [x] Toda operação tem `x-sura-permissao`, e todo código de erro consta do catálogo do ADR-019.
- [x] O arquivo passa em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.

## Registro de conclusão

Executada em 2026-10-06, na branch `docs/task-doc-033-040-contrato-de-arquivos`, junto com a TASK-DOC-033, com as decisões de Eduardo Kipper da mesma data, no [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml):

- o schema `File` declara `name` e `contentType` (detalhes informados), `uploadedById` (responsável pelo envio, obtido do access token), `uploadedAt` (data de envio) e `status`; `createFile` recebe `name` em `CreateFileInput`;
- `FileStatus` distingue `quarantined` (em verificação), `released` (liberado) e `removed` (removido);
- `getFile` (`GET /files/{fileId}`) declara a consulta do detalhe, atendida em qualquer situação;
- `getFilePreviewUrl` (`GET /files/{fileId}/preview-url`) emite o acesso de leitura válido por 15 minutos, verifica `files.files.read` e responde HTTP 409 com `FILE_IN_QUARANTINE` para arquivo em verificação. Ela devolve o mesmo `ReadUrl` da operação interna `issueFileReadUrl`, da TASK-DOC-033, e difere dela apenas em quem é autorizado: o usuário, e não o serviço consumidor;
- `searchFiles` (`GET /files`) é paginada (`page`, `pageSize` padrão 20 e máximo 100) e aceita `search` e os filtros `contentType`, `uploadedById`, `uploadedFrom` e `uploadedTo`, com ordenação por `name` ou `uploadedAt`, padrão `uploadedAt` decrescente;
- todas as operações declaram `x-sura-permissao`: `files.files.create` em `createFile`, `files.files.read` em `searchFiles`, `getFile` e `getFilePreviewUrl`, e, em `issueFileReadUrl`, de consumo interno, a ausência de permissão de usuário e a pendência da autenticação entre serviços;
- códigos usados: `VALIDATION_ERROR`, `FORBIDDEN` e `AUTH_ACCESS_TOKEN_FAILED`, do catálogo vigente, e `FILE_NOT_FOUND` e `FILE_IN_QUARANTINE`, da revisão de 2026-10-06 do [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- `npx @redocly/cli lint` (versão 2.58.2) valida o arquivo sem erros nem avisos.

## Pendências

> **PENDENTE:** definir quais detalhes são obrigatórios no envio e os tipos aceitos além de fotos. Item `INV-001` do [Inventário de anotações da TASK-DOC-027](inventario-task-doc-027.md).

> **PENDENTE:** definir quem pode visualizar cada arquivo enquanto as permissões por pasta, com recorte `posterior`, não existem.
