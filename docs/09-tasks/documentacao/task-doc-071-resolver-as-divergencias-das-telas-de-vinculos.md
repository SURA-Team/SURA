---
tipo: task
status: obsoleto
identificador: TASK-DOC-071
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-071 — Resolver as divergências das telas de Vínculos

Substituída pela spec specs/008-vinculos/ (ADR-039).

## Objetivo

Levar a UX e a Produto as divergências entre os frames revisados de Vínculos e as fontes aprovadas, e registrar a decisão de cada uma, para destravar as partes pendentes das TASK-ORG-045 a 049 e eliminar a duplicidade com a TASK-ORG-033.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28, página REVIEW TELAS do Figma, [seção VÍNCULOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22796).

Divergências encontradas:

- o tipo **Perfis** sumiu (VINC 06, 08 e 17), contra o [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) e a [FEAT-ORG-008 — Vínculos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- o cargo superior não tem a opção "Sem cargo superior";
- "Com cargo superior" aparece no lugar da contagem de perfis;
- as telas 15 e 16 de "Adicionar" contrariam a FEAT-ORG-008, que leva ao cadastro;
- os setores do tipo de propriedade aparecem em duas fontes, com textos divergentes: VINC 03.2, na [TASK-ORG-046](../../../docs/09-tasks/frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md), e PROP 06.x, na [TASK-ORG-033](../../../docs/09-tasks/frontend/task-org-033-atualizar-os-setores-do-tipo-de-propriedade.md). Há duas Tasks aprovadas para a mesma função.

As pendências de Perfis e de "Adicionar" já estão registradas nas TASK-ORG-045 a 049.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-071-divergencias-das-telas-de-vinculos`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levar a UX e a Produto a lista de divergências do contexto e obter a decisão de cada uma;
- registrar o resultado na [Especificação de UX/UI — Vínculos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md), na FEAT-ORG-008 e no [Conteúdo e Mensagens — Vínculos](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md);
- se a ausência de Perfis for decisão, e não erro do frame, registrar o impacto no ADR-030 e propor a nova versão dele;
- registrar qual tela é a fonte única da edição dos setores do tipo de propriedade.

Os documentos `aprovado` recebem nova versão em `rascunhos/`, no caminho espelhado, para aprovação do autor.

## Fora do escopo

- Alterar os frames, que é trabalho da UX;
- a implementação nas TASK-ORG-045 a 049 e na TASK-ORG-033;
- a operação de cargo superior no backend, na TASK-ORG-057.

## Regras e referências

- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [FEAT-ORG-008 — Vínculos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- [Especificação de UX/UI — Vínculos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md), seções 5.3, 6.4 e 6.5;
- [Fluxo de vínculos](../../../docs/05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md).

## Dependências

- Decisão de UX e de Produto sobre cada divergência;
- destrava as partes pendentes das [TASK-ORG-045](../../../docs/09-tasks/frontend/task-org-045-atualizar-o-menu-e-os-tipos-de-vinculo.md), [TASK-ORG-046](../../../docs/09-tasks/frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md), [TASK-ORG-047](../../../docs/09-tasks/frontend/task-org-047-atualizar-os-cargos-do-setor-em-vinculos.md), [TASK-ORG-048](../../../docs/09-tasks/frontend/task-org-048-atualizar-o-cargo-superior-em-vinculos.md) e [TASK-ORG-049](../../../docs/09-tasks/frontend/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos.md), e da [TASK-ORG-033](../../../docs/09-tasks/frontend/task-org-033-atualizar-os-setores-do-tipo-de-propriedade.md);
- a TASK-ORG-057 usa a decisão sobre "Sem cargo superior".

## Critérios de aceite

- [ ] A ausência de Perfis nos frames VINC 06, 08 e 17 está registrada como erro do frame ou como decisão, com quem decidiu e a data; se for decisão, existe nova versão do ADR-030 em `rascunhos/`.
- [ ] A opção "Sem cargo superior" e o conteúdo do card de cargo (contagem de perfis ou "Com cargo superior") estão definidos na especificação de Vínculos.
- [ ] A fonte única da edição dos setores do tipo de propriedade está definida (VINC 03.2 ou PROP 06.x), e a outra Task aparece como a ser revista.
- [ ] O fluxo de "Adicionar" está definido: telas 15 e 16 ou ida ao cadastro, coerente com a FEAT-ORG-008.
- [ ] Os documentos alterados estão em `rascunhos/`, submetidos ao autor para aprovação.

## Pendências

> **PENDENTE:** decisão de UX e de Produto sobre as divergências de Vínculos. Registrar na Especificação de UX/UI — Vínculos e na FEAT-ORG-008.
