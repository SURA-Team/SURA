---
tipo: task
status: aprovado
identificador: TASK-ARQ-004
execucao: concluida
modulo: arquivos
area: backend
atualizado_em: 2026-12-04
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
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

- **Repositório:** `SURA-Team/SURA`, serviço `services/files-api`
- **Branch de trabalho:** `feature/task-arq-004-busca-de-arquivos`
- **Branch base:** `dev`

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
- [ADR-003 — Armazenamento de arquivos em buckets privados](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md).

## Requisitos técnicos

- A busca usa só os metadados do banco do Serviço de Arquivos, conforme o ADR-001;
- parâmetro desconhecido retorna HTTP 400 com `VALIDATION_ERROR`, conforme o [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- paginação e ordenação seguem o `searchFiles` do [contrato de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml): `pageSize` padrão 20 e máximo 100; ordenação por `name` ou `uploadedAt`, crescente ou decrescente, com padrão `uploadedAt` decrescente;
- só arquivos liberados (`released`) aparecem na busca: arquivos em verificação e removidos nunca são devolvidos (decisão de Eduardo Kipper em 2026-10-21).

## Dependências

Bloqueada por: [TASK-DOC-040](../documentacao/task-doc-040-completar-contrato-de-arquivos-para-as-features.md) e [TASK-ARQ-003](task-arq-003-registrar-detalhes-e-liberar-pre-visualizacao.md), que guarda os detalhes usados nos filtros.

Desbloqueia: [TASK-ARQ-005](../frontend/task-arq-005-telas-de-arquivos.md).

## Critérios de aceite

- [x] A busca por texto devolve os arquivos cujo nome contém o texto, sem diferenciar maiúsculas.
- [x] Cada filtro restringe o resultado ao valor escolhido.
- [x] Arquivos removidos não são devolvidos.
- [x] Um arquivo que o colaborador não pode visualizar nunca é devolvido.
- [x] A resposta informa página, tamanho de página, total de itens e total de páginas.

> **Registro de execução (Henrique Gravi, 2026-10-21):**
>
> - O `searchFiles` (`GET /api/v1/files`) busca só nos metadados do banco do Serviço de Arquivos. O texto procura no nome sem diferenciar maiúsculas, com `%` e `_` tratados como caracteres comuns. Os filtros de tipo, responsável pelo envio e período de envio (início inclusivo, fim exclusivo, ISO 8601 com fuso) se combinam.
> - Só arquivos `released` são devolvidos, e fotos de perfil nunca aparecem, nem para quem as enviou, como diz o contrato. A busca exige `files.files.read` sem escopo, resolvida pela Auth API, com a mesma regra de visualização do `getFile` (TASK-ARQ-003): como as fotos de perfil ficam de fora, todo arquivo devolvido é visível para quem pode buscar. Permissão só condicional a escopo recebe HTTP 403 (*fail closed*).
> - A paginação segue o contrato, inclusive a página além da última, que devolve a última. Sem resultados, a resposta traz `items` vazio e `totalPages` 0. Na ordenação por nome, arquivos sem nome ficam por último nos dois sentidos, e empates são desfeitos pelo identificador.
> - Os testes de contrato cobrem os critérios com a Auth API substituída por um resolvedor de teste. A busca nos repositórios SQL e em memória é testada nos dois, e um teste de integração com PostgreSQL cobre o `ILIKE` e a ordenação de nomes vazios, que no SQLite dos testes de unidade são traduzidos.

## Pendências

> **RESOLVIDA:** definir o repositório e a branch base. Em 03/10, Eduardo Kipper indicou o repositório `SURA` com a branch base `dev`, onde o Serviço de Arquivos foi criado pela TASK-ARQ-001. Texto original: definir o repositório e a branch base. O Serviço de Arquivos ainda não existe no repositório de backend.

> **RESOLVIDA:** definir campos de ordenação e tamanho máximo de página. Já estavam decididos no `searchFiles` do contrato de Arquivos (Eduardo Kipper, 2026-10-06), como confirmado por ele em 2026-10-21: `pageSize` padrão 20 e máximo 100; ordenação por `name` ou `uploadedAt`, crescente ou decrescente, com padrão `uploadedAt` decrescente. Texto original: definir campos de ordenação e tamanho máximo de página.

> **RESOLVIDA:** definir se arquivos em verificação aparecem na busca. Decisão de Eduardo Kipper em 2026-10-21: não aparecem; a busca só devolve arquivos `released`. Texto original: definir se arquivos em verificação aparecem na busca.
