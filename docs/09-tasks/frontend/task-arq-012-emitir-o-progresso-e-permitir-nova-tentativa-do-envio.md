---
tipo: task
status: obsoleto
identificador: TASK-ARQ-012
modulo: arquivos
area: frontend
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/arquivos
---

# TASK-ARQ-012 — Emitir o progresso do envio de arquivo e permitir nova tentativa

Substituída pela spec specs/001-envio-e-previa-de-arquivo/ (ADR-039).

## Objetivo

Fazer o cliente de envio de arquivo emitir eventos de progresso e permitir nova tentativa após falha sem perder os dados preenchidos, conforme decidido na TASK-DOC-076, sem alteração visual.

## Contexto

Categoria: frontend (não visual). Módulo: Arquivos. Origem: levantamento de impactos da revisão de telas de 2026-10-28, página REVIEW TELAS do Figma, frames [ARQ 02.8 · Enviar — Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17638) e [ARQ 02.12 · Enviar — Falha no envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17712).

- O frame ARQ 02.8 mostra o progresso do envio com bytes e tempo restante, mas o `PUT` na URL assinada (`src/services/files/files-service.api.js`) não emite progresso.
- O frame ARQ 02.12 oferece nova tentativa. A TASK-DOC-076 define se a nova tentativa reaproveita ou recria o registro do arquivo.
- A [TASK-ARQ-007](../../../docs/09-tasks/frontend/task-arq-007-ler-o-arquivo-local-no-envio.md) implementou a leitura do arquivo local e o `PUT`.

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-arq-012-progresso-e-nova-tentativa-do-envio`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Emitir eventos de progresso do envio, com a porcentagem e os bytes enviados e totais;
- implementar a nova tentativa após falha conforme a TASK-DOC-076, mantendo os dados preenchidos;
- reproduzir o progresso e a falha no mock;
- testes automatizados.

## Fora do escopo

- A exibição do progresso e da falha, na [TASK-ARQ-009](../../../docs/09-tasks/frontend/task-arq-009-atualizar-o-envio-de-arquivo.md);
- o cálculo de tempo restante, se a TASK-DOC-076 não o mantiver;
- mudanças no contrato ou no backend.

## Regras e referências

- TASK-DOC-076, decisões sobre o envio;
- [FEAT-ARQ-001 — Envio de arquivo com detalhes](../../../docs/03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md);
- [Especificação de UX/UI — Arquivos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md), seção 5;
- [Contrato OpenAPI de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml);
- [ADR-003 — Armazenamento de arquivos em buckets privados](../../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md).

## Requisitos técnicos

- Os eventos de progresso fazem parte do serviço de envio, e não da tela;
- a parte da nova tentativa só é implementada depois da decisão da TASK-DOC-076; a emissão de progresso não depende dela.

## Dependências

- TASK-DOC-076;
- destrava a verificação contra a API real dos critérios de progresso e falha da [TASK-ARQ-009](../../../docs/09-tasks/frontend/task-arq-009-atualizar-o-envio-de-arquivo.md).

## Critérios de aceite

- [ ] Durante o `PUT` na URL assinada, o serviço de envio emite eventos com a porcentagem e os bytes enviados e totais, e o último evento corresponde a 100%.
- [ ] Após uma falha no envio, uma nova tentativa reaproveita ou recria o registro do arquivo conforme a TASK-DOC-076, sem perder os dados preenchidos.
- [ ] O mock emite progresso e simula falha.
- [ ] Os testes automatizados cobrem o progresso, a falha e a nova tentativa.

## Pendências

> **PENDENTE:** decisão da TASK-DOC-076 sobre a nova tentativa (reaproveitar ou recriar o registro) e sobre o tempo restante.
