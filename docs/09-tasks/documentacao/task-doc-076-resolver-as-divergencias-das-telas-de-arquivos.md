---
tipo: task
status: obsoleto
identificador: TASK-DOC-076
modulo: arquivos
area: documentacao
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/documentacao
  - modulo/arquivos
---

# TASK-DOC-076 — Resolver as divergências das telas de Arquivos

Substituída pela spec specs/001-envio-e-previa-de-arquivo/ (ADR-039).

## Objetivo

Levar a UX e a Produto as divergências entre os frames revisados de Arquivos e as fontes aprovadas, e registrar as decisões na especificação, nas Feature Specs e no contrato de Arquivos.

## Contexto

Categoria: documentação. Módulo: Arquivos. Origem: levantamento de impactos da revisão de telas de 2026-10-28, página REVIEW TELAS do Figma, [seção ARQUIVOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15862).

Divergências encontradas:

- "Ordenar" e página de 6 itens;
- "Enviar nova versão", que sugere versionamento, enquanto a [FEAT-ARQ-003](../../../docs/03-modulos/arquivos/features/feat-arq-003-alteracao-e-exclusao-de-arquivo.md) e a [FEAT-ARQ-006](../../../docs/03-modulos/arquivos/features/feat-arq-006-historico-do-arquivo.md) são `posterior`;
- "Você será avisado", sem mecanismo de notificação definido;
- "Solicitar novo acesso";
- progresso do envio com bytes e tempo restante (ARQ 02.8);
- "Enviado por <nome>": o [Contrato OpenAPI de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml) só tem `uploadedById`, e o aplicativo devolve `[]` em `getFileUploaderOptions`, deixando vazio o filtro "Responsável pelo envio" no modo API;
- a verificação de quarentena não é disparada ao fim do envio, só pelos jobs (`services/files-api/src/files_api/application/quarantine.py:14` e `services/files-api/src/files_api/jobs/verify_quarantine.py:14`);
- "Ver N arquivos", com contagem prévia.

As [TASK-ARQ-008](../../../docs/09-tasks/frontend/task-arq-008-atualizar-a-lista-e-a-busca-de-arquivos.md) a [TASK-ARQ-010](../../../docs/09-tasks/frontend/task-arq-010-atualizar-a-pre-visualizacao-de-arquivo.md) já registram tipos aceitos, ordenação, detalhes do envio, aviso, "nova versão" e HEIC. Não registram o filtro "Responsável pelo envio" vazio no modo API, o progresso do envio nem a contagem prévia.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-076-divergencias-das-telas-de-arquivos`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levar a UX e a Produto as divergências do contexto e obter a decisão de cada uma;
- registrar as decisões na [Especificação de UX/UI — Arquivos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md), na [FEAT-ARQ-001 — Envio de arquivo com detalhes](../../../docs/03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md) e na [FEAT-ARQ-007 — Busca de arquivos](../../../docs/03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md);
- descrever no contrato de Arquivos o nome do responsável pelo envio ou a operação de opções do filtro "Responsável", e o disparo da verificação ao fim do envio;
- registrar o comportamento de nova tentativa após falha no envio: reaproveitar ou recriar o registro do arquivo.

O tamanho de página, a ordenação e a contagem prévia seguem o padrão transversal definido na TASK-DOC-056. Os documentos `aprovado` recebem nova versão em `rascunhos/`, no caminho espelhado, para aprovação do autor.

## Fora do escopo

- Os formatos de imagem aceitos, na TASK-DOC-063;
- a implementação, na TASK-ARQ-011 (backend) e na TASK-ARQ-012 (aplicativo);
- alterações visuais nos frames.

## Regras e referências

- [FEAT-ARQ-001 — Envio de arquivo com detalhes](../../../docs/03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md);
- [FEAT-ARQ-007 — Busca de arquivos](../../../docs/03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md);
- [Especificação de UX/UI — Arquivos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md), seções 5, 8 e 11.2;
- [ADR-023 — Verificação de conteúdo e antimalware](../../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md);
- [Contrato OpenAPI de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml), operações `searchFiles` e `getFile`.

## Dependências

- TASK-DOC-056, para paginação, ordenação e contagem prévia;
- decisão de UX e de Produto sobre as divergências;
- destrava a TASK-ARQ-011 e a TASK-ARQ-012, que permitem verificar contra a API real os critérios da [TASK-ARQ-008](../../../docs/09-tasks/frontend/task-arq-008-atualizar-a-lista-e-a-busca-de-arquivos.md) e da [TASK-ARQ-009](../../../docs/09-tasks/frontend/task-arq-009-atualizar-o-envio-de-arquivo.md).

## Critérios de aceite

- [ ] "Enviar nova versão" está definida como reenvio simples ou versionamento, com quem decidiu e a data.
- [ ] O mecanismo de aviso da liberação do arquivo ("Você será avisado") está definido ou a frase está marcada para remoção pela UX.
- [ ] O nome do responsável pelo envio e as opções do filtro "Responsável" estão descritos no contrato de Arquivos, e o arquivo passa na validação OpenAPI usada no repositório.
- [ ] O disparo da verificação de conteúdo ao fim do envio está documentado na FEAT-ARQ-001 e no contrato.
- [ ] O comportamento de nova tentativa após falha no envio está registrado na especificação de Arquivos.
- [ ] Os documentos alterados estão em `rascunhos/`, submetidos ao autor para aprovação.

## Pendências

> **PENDENTE:** decisão de UX e de Produto sobre as divergências de Arquivos. Registrar na Especificação de UX/UI — Arquivos e nas FEAT-ARQ-001 e 007.

> **PENDENTE:** "Solicitar novo acesso" não tem fonte nem Feature Spec. Falta decidir se fica no MVP.
