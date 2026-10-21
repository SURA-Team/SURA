---
tipo: task
status: aprovado
identificador: TASK-ORG-013
execucao:
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-20
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-20
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-013 — Implementar as telas de setores e cargos

## Objetivo

Implementar no aplicativo as telas de setores, com relatório, e as telas do catálogo de cargos, com busca, conforme a FEAT-ORG-003, a FEAT-ORG-005 e a FEAT-ORG-007. Os cargos do setor e os perfis e o cargo superior do cargo ficam no menu Vínculos, na [TASK-ORG-018 — Implementar as telas de Vínculos](task-org-018-telas-de-vinculos.md).

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

As telas de setores e cargos existem no aplicativo React Native sobre um mock, ajustado pela [TASK-ORG-006](task-org-006-ajustes-do-aplicativo-de-estrutura.md). Esta Task as completa para as operações da [TASK-ORG-004](../backend/task-org-004-catalogo-de-cargos-em-rota-propria.md), da [TASK-ORG-009](../backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md), da [TASK-USER-010](../backend/task-user-010-manter-perfis-do-cargo.md), quanto aos perfis gravados no cadastro do cargo, e da [TASK-ORG-011](../backend/task-org-011-implementar-busca-na-estrutura-organizacional.md), conforme a especificação da [TASK-UX-011](../ux-ui/task-ux-011-especificar-telas-de-estrutura-organizacional.md).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-org-013-telas-de-setores-e-cargos`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Lista de setores com busca, filtros de presença, tipo e situação, e paginação;
- cadastro, detalhe, edição e inativação de setor, com confirmação. O cadastro exige o nome e o tipo do setor e não pede cargos (`RN-ORG-200`); o detalhe mostra os cargos do setor só para leitura;
- catálogo de cargos com busca por nome, cadastro, detalhe, edição e inativação;
- cadastro de cargo sem setor e com ao menos um perfil, sem o `admin`, gravado em duas etapas: `createJobTitle` e, em seguida, `replaceJobTitleRoles`, conforme o [ADR-030](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md). Se a segunda etapa falhar, a tela avisa e oferece concluir em Vínculos → Cargos;
- estados de carregando, vazio, nenhum resultado, erro, sem permissão e conflito de edição.

## O que não deve ser feito (fora do escopo)

- Download do relatório e renomeação de `role` para `jobTitle`, tratados na TASK-ORG-006;
- histórico e ocupantes do cargo, cujo recorte é `posterior`;
- alteração dos cargos do setor, dos perfis do cargo e do cargo superior, feita no menu Vínculos e implementada na TASK-ORG-018, por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

## Regras e referências

- [FEAT-ORG-003](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md), [FEAT-ORG-005](../../03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) e [FEAT-ORG-007](../../03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operações `listRoles` e `replaceJobTitleRoles`;
- especificação de UX/UI produzida pela TASK-UX-011;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-66`, `RN-ORG-88`, `RN-ORG-200` e `RN-ORG-201` (status: em revisão), com as decisões registradas na [TASK-DOC-042](../documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

## Requisitos técnicos

- O cargo é tratado como `jobTitle`, nunca como `role`, conforme o [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- cargos e setores inativos não aparecem para seleção em novos vínculos;
- o código interno do setor e o do cargo não aparecem em nenhuma tela (`RN-ORG-66` e `RN-ORG-88`);
- a edição e a inativação de cargo não têm controle otimista; o estado de conflito de edição vale para o setor;
- um mesmo cargo do catálogo pode constar da lista de cargos de vários setores (`RN-ORG-201`).

## Dependências

Bloqueada por: [TASK-UX-011](../ux-ui/task-ux-011-especificar-telas-de-estrutura-organizacional.md), [TASK-ORG-004](../backend/task-org-004-catalogo-de-cargos-em-rota-propria.md), [TASK-ORG-009](../backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md), [TASK-ORG-010](../backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md), quanto à consulta dos cargos no detalhe do setor, [TASK-ORG-011](../backend/task-org-011-implementar-busca-na-estrutura-organizacional.md) e [TASK-USER-010 — Manter os perfis do cargo](../backend/task-user-010-manter-perfis-do-cargo.md), quanto a `replaceJobTitleRoles`.

## Critérios de aceite

- [ ] Um setor cadastrado aparece na lista e no detalhe, com as propriedades em que está ativo.
- [ ] O cadastro de setor com nome duplicado mostra a mensagem de duplicidade.
- [ ] O cadastro de setor não é enviado sem o nome ou sem o tipo.
- [ ] A inativação de setor pede confirmação e mostra o bloqueio quando há vínculos ativos.
- [ ] O cadastro e a edição do setor não pedem nem alteram cargos; o detalhe do setor mostra os cargos do setor só para leitura.
- [ ] O cadastro do cargo não tem setor e não é enviado sem ao menos um perfil; o `admin` não é oferecido.
- [ ] Se a gravação dos perfis falhar depois de criado o cargo, a tela avisa e oferece concluir em Vínculos → Cargos.
- [ ] A edição do cargo não oferece setor, perfis nem cargo superior.
- [ ] O catálogo de cargos permite buscar por trecho do nome.
- [ ] Um cargo cadastrado aparece no catálogo, e nenhuma tela mostra o código interno do setor ou do cargo.
- [ ] Cada estado especificado na TASK-UX-011 aparece na situação correspondente.

## Pendências

> **PENDENTE:** definir o repositório e a branch base do aplicativo.

> **PENDENTE:** nenhuma Task de backend implementa `listRoles`, usada no cadastro do cargo para oferecer os perfis. A [TASK-USER-004](../backend/task-user-004-manter-perfis-e-expor-a-auth-api.md), concluída, deixa a gestão de perfis fora do escopo, e a [TASK-USER-010](../backend/task-user-010-manter-perfis-do-cargo.md) registra a mesma pendência.

O modelo do vínculo de cargos foi decidido por Eduardo Kipper em 2026-10-06, na [TASK-DOC-038](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md): catálogo de cargos e lista de cargos no setor (`RN-ORG-201`). A passagem do vínculo de cargos para o menu Vínculos e o cargo sem setor e com ao menos um perfil foram decididos em 2026-10-09 e registrados na [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).
