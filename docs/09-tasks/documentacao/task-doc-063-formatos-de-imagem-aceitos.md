---
tipo: task
status: obsoleto
identificador: TASK-DOC-063
modulo:
  - arquivos
  - estrutura-organizacional
  - usuarios
area: documentacao
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/documentacao
  - modulo/arquivos
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-DOC-063 — Unificar os formatos de imagem aceitos

Substituída pela spec specs/001-envio-e-previa-de-arquivo/ (ADR-039).

## Objetivo

Levar à UX a divergência entre os formatos de imagem dos frames e os do acervo, e registrar uma lista única de formatos por finalidade e o comportamento da pré-visualização de HEIC.

## Contexto

Categoria: documentação. Módulos: Arquivos, Estrutura Organizacional e Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

- Os frames de Propriedade e de Usuário da REVIEW TELAS dizem "JPG ou PNG".
- Os frames de Arquivos mostram HEIC como "formato não suportado" na pré-visualização.
- O [ADR-015 — Fotos pelo Serviço de Arquivos](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) e a [FEAT-ARQ-001 — Envio de arquivo com detalhes](../../../docs/03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md) aceitam JPEG, PNG, WebP e HEIC, com HEIC convertido para JPEG.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-063-formatos-de-imagem-aceitos`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levar à UX a divergência e registrar a decisão, com quem decidiu e a data: os frames seguem o ADR-015 ou o ADR-015 muda;
- registrar a lista de formatos para foto de propriedade, foto de perfil e arquivo geral na FEAT-ARQ-001 e nas especificações de UX/UI de [Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), [Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md) e [Arquivos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md);
- registrar o comportamento da pré-visualização de HEIC na especificação de Arquivos e na [FEAT-ARQ-002 — Pré-visualização de arquivo](../../../docs/03-modulos/arquivos/features/feat-arq-002-pre-visualizacao-de-arquivo.md);
- se a lista mudar o ADR-015, propor a nova versão do ADR em `rascunhos/`;
- propor as novas versões dos documentos `aprovado` em `rascunhos/`, no caminho espelhado.

## Fora do escopo

- Escolher a lista de formatos sem decisão;
- alterar a conversão de HEIC no Serviço de Arquivos.

## Regras e referências

- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md);
- [FEAT-ARQ-001 — Envio de arquivo com detalhes](../../../docs/03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md);
- [FEAT-ARQ-002 — Pré-visualização de arquivo](../../../docs/03-modulos/arquivos/features/feat-arq-002-pre-visualizacao-de-arquivo.md);
- [Contrato OpenAPI de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml).

## Dependências

- Decisão da UX;
- afeta as Tasks visuais [TASK-ARQ-008](../../../docs/09-tasks/frontend/task-arq-008-atualizar-a-lista-e-a-busca-de-arquivos.md), [TASK-ARQ-009](../../../docs/09-tasks/frontend/task-arq-009-atualizar-o-envio-de-arquivo.md), [TASK-ARQ-010](../../../docs/09-tasks/frontend/task-arq-010-atualizar-a-pre-visualizacao-de-arquivo.md) e [TASK-USER-029](../../../docs/09-tasks/frontend/task-user-029-atualizar-o-autocadastro-no-primeiro-acesso.md).

## Critérios de aceite

- [ ] Existe uma lista única de formatos aceitos para foto de propriedade, foto de perfil e arquivo geral, registrada na FEAT-ARQ-001 e repetida, por referência, nas três especificações.
- [ ] O comportamento da pré-visualização de HEIC está registrado na especificação de Arquivos.
- [ ] Se a lista divergir do ADR-015, existe nova versão do ADR em `rascunhos/`, sem aprovação preenchida.
- [ ] Cada decisão traz quem decidiu e a data.

## Pendências

> **PENDENTE:** formatos aceitos por finalidade: seguir o ADR-015 (JPEG, PNG, WebP e HEIC) ou restringir a JPG e PNG como nos frames (UX e Tech Lead). Registro na FEAT-ARQ-001.

> **PENDENTE:** pré-visualização de HEIC: exibir a versão convertida ou mostrar "formato não suportado" (UX). Registro na especificação de Arquivos.
