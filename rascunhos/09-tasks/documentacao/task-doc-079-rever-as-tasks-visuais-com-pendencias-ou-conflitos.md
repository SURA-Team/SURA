---
tipo: task
status: rascunho
identificador: TASK-DOC-079
modulo:
  - estrutura-organizacional
  - usuarios
  - arquivos
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - modulo/arquivos
---

# TASK-DOC-079 — Rever as Tasks visuais aprovadas com pendências resolvidas ou conflitantes

## Objetivo

Criar em `rascunhos/09-tasks/frontend/` novas versões das Tasks visuais aprovadas cujas pendências já foram resolvidas, cujos critérios conflitam com fontes aprovadas ou cujas dependências não estão declaradas, para reaprovação pela pessoa responsável por cada uma.

## Contexto

Categoria: documentação. Módulos: Estrutura Organizacional, Usuários e Arquivos. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

**Tasks com pendência resolvida ou critério em conflito:**

- [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md): mantém "Vincular setores agora", contra o [ADR-017](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [TASK-ORG-031](../../../docs/09-tasks/frontend/task-org-031-atualizar-o-detalhe-e-a-inativacao-da-propriedade.md): tem como PENDENTE a quantidade de cargos, mas `Property.jobTitlesCount` já existe no contrato;
- [TASK-ORG-033](../../../docs/09-tasks/frontend/task-org-033-atualizar-os-setores-do-tipo-de-propriedade.md): o critério "salvar sem setor mostra erro" contraria o contrato, que aceita lista vazia;
- [TASK-ORG-035](../../../docs/09-tasks/frontend/task-org-035-atualizar-o-setor-na-propriedade.md): aprovada antes da decisão que a própria pendência exige;
- [TASK-ORG-036](../../../docs/09-tasks/frontend/task-org-036-atualizar-a-lista-de-setores.md): manda seguir o filtro "Todas";
- [TASK-ORG-040](../../../docs/09-tasks/frontend/task-org-040-atualizar-o-relatorio-de-setores.md): conflita com o [ADR-018](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md).

**Tasks de 2026-10-28 que dizem "Nenhuma Task bloqueante identificada", mas têm dependência:**

- [TASK-ORG-048](../../../docs/09-tasks/frontend/task-org-048-atualizar-o-cargo-superior-em-vinculos.md) depende de `updateJobTitleParent` (TASK-ORG-057), como a própria pendência admite;
- [TASK-USER-027](../../../docs/09-tasks/frontend/task-user-027-implementar-a-edicao-do-usuario.md) está inteiramente bloqueada pela TASK-DOC-072 e pela TASK-USER-031;
- o critério do último responsável da [TASK-USER-028](../../../docs/09-tasks/frontend/task-user-028-atualizar-a-inativacao-do-usuario.md) e o caso com permissão de dados pessoais da [TASK-USER-026](../../../docs/09-tasks/frontend/task-user-026-atualizar-o-detalhe-do-usuario.md) dependem da TASK-USER-032;
- os campos travados pelo escopo da [TASK-USER-024](../../../docs/09-tasks/frontend/task-user-024-atualizar-o-convite-de-colaborador.md) dependem da TASK-USER-033; hoje o escopo chega vazio;
- os critérios de bloqueio das [TASK-ORG-043](../../../docs/09-tasks/frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md), [TASK-ORG-046](../../../docs/09-tasks/frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md) e [TASK-ORG-047](../../../docs/09-tasks/frontend/task-org-047-atualizar-os-cargos-do-setor-em-vinculos.md) dependem da TASK-ORG-060;
- um critério da [TASK-ORG-041](../../../docs/09-tasks/frontend/task-org-041-atualizar-a-lista-de-cargos.md) (indicadores) contradiz a pendência dela e depende da TASK-DOC-065 e da TASK-ORG-059;
- a [TASK-ORG-049](../../../docs/09-tasks/frontend/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos.md) conflita com as [TASK-ORG-037](../../../docs/09-tasks/frontend/task-org-037-atualizar-o-cadastro-de-setor.md), [TASK-ORG-039](../../../docs/09-tasks/frontend/task-org-039-atualizar-a-edicao-de-setor.md) e [TASK-ORG-042](../../../docs/09-tasks/frontend/task-org-042-atualizar-o-cadastro-de-cargo.md) e não cita a `RN-ORG-88`, embora o VINC 07.4 mostre o código `CAR-0021`;
- o rascunho exigido nas TASK-ORG-042 e 049, [TASK-ARQ-009](../../../docs/09-tasks/frontend/task-arq-009-atualizar-o-envio-de-arquivo.md) e TASK-USER-024 depende da TASK-DOC-056 e da TASK-ORG-064.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-079-rever-tasks-visuais`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Para cada Task citada no contexto, criar a nova versão em `rascunhos/09-tasks/frontend/`, no mesmo nome de arquivo, conforme a regra 5 do [AGENTS.md](../../../AGENTS.md);
- ajustar os critérios e as pendências conforme as decisões das TASK-DOC-056, 057, 065, 066, 067, 068, 070 e 072, à medida que forem aprovadas;
- preencher o campo "Dependências" de cada Task com as tasks de backend e de aplicativo de que os critérios dependem;
- a parte das Tasks de 2026-10-28 que só declara dependências pode começar já, sem esperar as decisões.

## Fora do escopo

- Alterar o escopo visual das Tasks além do que a UX definir;
- preencher a aprovação das novas versões, que é da pessoa responsável por cada Task;
- as tasks de backend e de aplicativo citadas como dependência.

## Regras e referências

- [Guia de execução de tasks](../../../docs/00-governanca/guia-de-execucao-de-tasks.md);
- [Fluxo de alteração do acervo](../../../docs/00-governanca/fluxo-de-alteracao-do-acervo.md);
- [Tasks do SURA](../../../docs/09-tasks/README.md);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), `RN-ORG-88`.

## Dependências

- TASK-DOC-057, TASK-DOC-066, TASK-DOC-067 e TASK-DOC-068, para os ajustes de critérios;
- coerência com as TASK-DOC-056, TASK-DOC-065, TASK-DOC-070 e TASK-DOC-072;
- a declaração de dependências das Tasks de 2026-10-28 não depende de decisão.

## Critérios de aceite

- [ ] Cada Task citada no contexto tem nova versão em `rascunhos/09-tasks/frontend/`, coerente com as decisões aprovadas das TASK-DOC-056, 057, 065, 066, 067, 068, 070 e 072.
- [ ] O campo "Dependências" de cada nova versão lista as tasks de backend ou de aplicativo de que os critérios dependem, por identificador.
- [ ] Nenhum critério de aceite fica inverificável contra a API real sem que a dependência esteja declarada na própria Task.
- [ ] Nenhuma nova versão altera o escopo visual além do que a UX definiu.
- [ ] As novas versões têm `status: rascunho` e `aprovado_por` e `aprovado_em` vazios, submetidas à pessoa responsável por cada Task para reaprovação.

## Pendências

> **PENDENTE:** decisões das TASK-DOC-057, 066, 067 e 068, que definem os critérios das TASK-ORG-030, 031, 033, 035, 036, 037, 039, 040, 042 e 049.
