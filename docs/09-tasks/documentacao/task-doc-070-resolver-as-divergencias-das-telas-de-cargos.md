---
tipo: task
status: aprovado
identificador: TASK-DOC-070
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-070 — Resolver as divergências das telas de Cargos

## Objetivo

Levar a UX e a Produto as divergências entre os frames revisados de Cargos e as fontes aprovadas, e registrar cada uma como decisão nova ou como erro do frame, para destravar as partes pendentes das TASK-ORG-041 a 044.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28, página REVIEW TELAS do Figma, [seção CARGOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13767).

Divergências encontradas:

- setor no cargo e código `CAR-xxxx` visível, contra a `RN-ORG-88`, a `RN-ORG-107`, a `RN-ORG-201` e a [FEAT-ORG-005 — Catálogo de cargos e colaboradores do cargo](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md);
- cadastro sem "Perfis do cargo", contra o [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- filtro "Setor", que não existe em `listJobTitles` no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- conflito de edição (CARG 04.2), embora o cargo não tenha controle otimista (decisão de 2026-10-09, registrada na [TASK-DOC-042](../../../docs/09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md));
- reativação de cargo sem frames.

As [TASK-ORG-041](../../../docs/09-tasks/frontend/task-org-041-atualizar-a-lista-de-cargos.md) a [TASK-ORG-044](../../../docs/09-tasks/frontend/task-org-044-atualizar-a-edicao-de-cargo.md) já registram como PENDENTE o setor, o código e o conflito de edição, e mandam não implementar até a decisão. Esta Task produz essa decisão.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-070-divergencias-das-telas-de-cargos`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levar a UX e a Produto a lista de divergências do contexto e obter, para cada uma, a classificação: decisão nova (com fonte) ou erro do frame a corrigir pela UX;
- registrar o resultado na seção 7 da [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), na FEAT-ORG-005 e no [Conteúdo e Mensagens — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md), quando houver texto novo;
- se o filtro por setor for mantido, registrar no contrato o parâmetro escolhido;
- quando a decisão mudar uma regra, propor a nova versão da RN sem reutilizar identificadores.

Os documentos `aprovado` recebem nova versão em `rascunhos/`, no caminho espelhado, para aprovação do autor.

## Fora do escopo

- Alterar os frames, que é trabalho da UX;
- a implementação nas TASK-ORG-041 a 044;
- o conflito entre a [TASK-ORG-049](../../../docs/09-tasks/frontend/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos.md) e a TASK-ORG-042, tratado na TASK-DOC-079 com base nesta decisão.

## Regras e referências

- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão): `RN-ORG-88`, `RN-ORG-107` e `RN-ORG-201`;
- [FEAT-ORG-005 — Catálogo de cargos e colaboradores do cargo](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 7;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `listJobTitles`.

## Dependências

- Decisão de UX e de Produto sobre cada divergência;
- destrava as partes pendentes das [TASK-ORG-041](../../../docs/09-tasks/frontend/task-org-041-atualizar-a-lista-de-cargos.md), [TASK-ORG-042](../../../docs/09-tasks/frontend/task-org-042-atualizar-o-cadastro-de-cargo.md), [TASK-ORG-043](../../../docs/09-tasks/frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md) e [TASK-ORG-044](../../../docs/09-tasks/frontend/task-org-044-atualizar-a-edicao-de-cargo.md);
- a TASK-DOC-079 usa esta decisão para rever a TASK-ORG-049.

## Critérios de aceite

- [ ] Cada divergência do contexto está marcada na seção 7 da especificação como decisão nova, com quem decidiu e a data, ou como erro do frame a corrigir pela UX.
- [ ] O filtro de cargos está definido: `sectorType`, novo parâmetro `sectorId` no contrato ou remoção do filtro.
- [ ] Está confirmado, com fonte, se o cargo tem ou não controle otimista, e o destino do frame CARG 04.2 está registrado.
- [ ] A necessidade de frames para a reativação de cargo está registrada para a UX.
- [ ] Os documentos alterados estão em `rascunhos/`, submetidos ao autor para aprovação.

## Pendências

> **PENDENTE:** decisão de UX e de Produto sobre as divergências de Cargos. Registrar na seção 7 da Especificação de UX/UI — Estrutura Organizacional e na FEAT-ORG-005.
