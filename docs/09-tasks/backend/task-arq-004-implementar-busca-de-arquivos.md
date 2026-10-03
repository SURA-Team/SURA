---
tipo: task
status: aprovado
identificador: TASK-ARQ-004
execucao:
modulo: arquivos
area: backend
atualizado_em: 2026-10-03
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/arquivos
---

# TASK-ARQ-004 — Implementar a busca de arquivos

## Objetivo

Implementar no Serviço de Arquivos a busca paginada de arquivos por texto e filtros, devolvendo apenas os arquivos que o colaborador pode visualizar, conforme a FEAT-ARQ-007.

## Contexto

Categoria: backend. Módulo: Arquivos.

A [FEAT-ARQ-007 — Busca de arquivos](../../03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md) faz parte do recorte do MVP, conforme confirmação de Eduardo Kipper em 2026-10-03. A operação entra no contrato pela [TASK-DOC-040](../documentacao/task-doc-040-completar-contrato-de-arquivos-para-as-features.md).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-arq-004-busca-de-arquivos`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Implementar a busca paginada por texto no nome do arquivo;
- aplicar os filtros de tipo, responsável pelo envio e data de envio;
- não devolver arquivos removidos nem arquivos que o colaborador não pode visualizar;
- verificar a permissão por meio da Auth API.

## O que não deve ser feito (fora do escopo)

- Filtros por propriedade, setor e etiqueta, que dependem de decisões ainda abertas;
- busca no conteúdo do arquivo;
- busca global entre módulos, que não faz parte do MVP e está registrada como proposta no [Discovery de busca global entre módulos](../../01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md);
- exportação do resultado.

## Regras e referências

- [FEAT-ARQ-007 — Busca de arquivos](../../03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [ADR-003 — Armazenamento de arquivos no Amazon S3](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md).

## Requisitos técnicos

- A busca usa só os metadados do banco do Serviço de Arquivos, conforme o ADR-001;
- parâmetro desconhecido retorna HTTP 400 com `VALIDATION_ERROR`, conforme o [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Dependências

Bloqueada por: [TASK-DOC-040](../documentacao/task-doc-040-completar-contrato-de-arquivos-para-as-features.md) e [TASK-ARQ-003](task-arq-003-registrar-detalhes-e-liberar-pre-visualizacao.md), que guarda os detalhes usados nos filtros.

Desbloqueia: [TASK-ARQ-005](../frontend/task-arq-005-telas-de-arquivos.md).

## Critérios de aceite

- [ ] A busca por texto devolve os arquivos cujo nome contém o texto, sem diferenciar maiúsculas.
- [ ] Cada filtro restringe o resultado ao valor escolhido.
- [ ] Arquivos removidos não são devolvidos.
- [ ] Um arquivo que o colaborador não pode visualizar nunca é devolvido.
- [ ] A resposta informa página, tamanho de página, total de itens e total de páginas.

## Pendências

> **PENDENTE:** definir o repositório e a branch base. O Serviço de Arquivos ainda não existe no repositório de backend.

> **PENDENTE:** definir campos de ordenação e tamanho máximo de página.

> **PENDENTE:** definir se arquivos em verificação aparecem na busca.
