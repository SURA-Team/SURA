---
tipo: task
status: rascunho
identificador: TASK-DOC-043
execucao: concluida
modulo:
  - estrutura-organizacional
  - usuarios
area: documentacao
atualizado_em: 2026-10-21
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-21
tags:
  - tipo/task
  - status/rascunho
  - execucao/concluida
  - area/documentacao
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-DOC-043 — Documentar o menu de Vínculos e tirar os vínculos dos cadastros

## Objetivo

Registrar no acervo o menu **Vínculos**, definido por Eduardo Kipper com Produto e UX/UI em 2026-10-09, e ajustar os cadastros de setor e de cargo, que deixam de manter vínculos. O resultado esperado é que Feature Specs, contratos, regras, Matriz de permissões, Mapa do Módulo, especificação de UX/UI e Tasks descrevam o mesmo fluxo, e que as Tasks de frontend possam implementar as telas de Vínculos sem pendência de comportamento.

## Contexto

Categoria: documentação. Módulos: Estrutura Organizacional e Usuários.

Hoje os vínculos aparecem espalhados pelos cadastros: o setor escolhe cargos no próprio cadastro e na edição, o cargo tem um campo "Setor vinculado", que contradiz o modelo de catálogo decidido em 2026-10-06 na [TASK-DOC-038](task-doc-038-completar-contrato-de-estrutura-para-as-features.md), e não há tela para os perfis de um cargo nem para a árvore de cargos do [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md).

### Decisões de Eduardo Kipper em 2026-10-09

| Tema | Decisão |
| --- | --- |
| Menu Vínculos | Nova seção no menu do aplicativo, visível para quem tem ao menos uma permissão de vínculo. Só aparecem os tipos de vínculo que a pessoa pode ver ou editar |
| Tipos de vínculo | Propriedades: escolhe o tipo (Sede ou Hotéis) e os setores do tipo. Setores: lista com filtro e os cargos do setor. Cargos: lista com filtro, os perfis do cargo e o cargo superior da árvore de cargos. Perfis: lista com filtro e as permissões do perfil |
| Botão "adicionar" | Nas listas e nas seleções, leva às telas de cadastro de setor, de cargo e de perfil que já existem |
| Cadastro de propriedade | Os setores vêm automaticamente do tipo da propriedade, conforme o [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) |
| Cadastro de setor | Não pede cargos |
| Cadastro de cargo | Não tem setor. Exige ao menos um perfil, gravado pelo aplicativo em duas etapas, conforme o ADR-030 |
| Edição | Tudo o que o cadastro define em vínculos é editável pelas telas de Vínculos |

As regras de perfis, a árvore de cargos e as travas da transferência e da inativação estão no ADR-030, revisto no PR #55.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-043-menu-de-vinculos`
- **Branch base:** `main`, depois do merge do PR #55 e do PR #58
- **Responsável:** Eduardo Kipper

## O que deve ser feito (escopo)

1. Criar a **FEAT-ORG-008 — Vínculos**, em `docs/03-modulos/estrutura-organizacional/features/`: menu, acesso por permissão, os quatro tipos de vínculo, a navegação entre lista e seleção, o botão "adicionar" e os estados de bloqueio, como a retirada de setor com usuários e a retirada de cargo com ocupantes.
2. Criar o **Fluxo do usuário — Vínculos**, em `docs/05-experiencia-do-usuario/userflows/`.
3. Feature Specs:
   - [FEAT-ORG-002](../../03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md): a alteração dos setores do tipo passa para Vínculos → Propriedades;
   - [FEAT-ORG-003](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md): o cadastro do setor não pede cargos;
   - [FEAT-ORG-004](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md): os cargos do setor passam para Vínculos → Setores;
   - [FEAT-ORG-005](../../03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md): cargo sem setor e com ao menos um perfil; perfis e cargo superior editados em Vínculos → Cargos;
   - [FEAT-USER-009](../../03-modulos/usuarios/features/feat-user-009-gestao-de-perfis.md) e [FEAT-USER-010](../../03-modulos/usuarios/features/feat-user-010-vinculo-de-permissoes-ao-perfil.md): perfis e permissões do perfil em Vínculos → Perfis;
   - [FEAT-USER-011](../../03-modulos/usuarios/features/feat-user-011-vinculo-de-perfil-ao-usuario.md): perfis da pessoa na tela do usuário, com o mínimo de dois administradores do ADR-030.
4. [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml): `jobTitleIds` deixa de ser aceito no cadastro de setor, e a lista de cargos do setor é mantida só por `PUT /sectors/{id}/job-titles`.
5. [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (em revisão, edição no lugar): cadastro do setor sem cargos e cargo sem setor.
6. [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (em revisão): ações de Vínculos e a permissão de cada tipo de vínculo.
7. [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md) (em revisão): item Vínculos no menu, na navegação e nas ações por área.
8. [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e [Conteúdo e Mensagens — Estrutura Organizacional](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md): tirar dos cadastros a etapa de cargos do setor e o setor do cargo, e remeter os vínculos para Vínculos. A especificação das telas de Vínculos e os frames ficam na Task de UX/UI abaixo.
9. Tasks:
   - criar a Task de UX/UI de especificação e mensagens das telas de Vínculos. Os frames em alta fidelidade estão na [TASK-UX-015 — Criar as telas de Vínculos em alta fidelidade](../ux-ui/task-ux-015-criar-as-telas-de-vinculos-em-alta-fidelidade.md);
   - criar a Task de frontend das telas de Vínculos;
   - [TASK-ORG-010](../backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md): substituir a pendência do modelo do vínculo pela decisão da TASK-DOC-038 e retirar o vínculo no cadastro do setor;
   - [TASK-ORG-012](../frontend/task-org-012-telas-de-propriedades.md) e [TASK-ORG-013](../frontend/task-org-013-telas-de-setores-e-cargos.md): retirar os vínculos dos cadastros e remeter à Task de frontend de Vínculos;
   - [TASK-USER-004](../backend/task-user-004-manter-perfis-e-expor-a-auth-api.md): perfis do cargo como modelo, mínimo de dois administradores e travas da transferência e da inativação, conforme o ADR-030.

Os documentos com `status: aprovado` são alterados por rascunho e promoção, conforme o [Fluxo de alteração do acervo](../../00-governanca/fluxo-de-alteracao-do-acervo.md). A especificação de UX/UI e o Conteúdo e Mensagens têm como autora Bianca Volpato, que aprova as novas versões deles.

## O que não deve ser feito (fora do escopo)

- Desenhar os frames das telas de Vínculos, que ficam na TASK-UX-015;
- definir quais perfis podem inativar uma propriedade, que fica para a homologação;
- campos obrigatórios, código interno e situação da propriedade, tratados na [TASK-DOC-042](task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md);
- implementação no backend e no aplicativo.

## Regras e referências

- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), na versão revista no PR #55;
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) e [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- [TASK-DOC-038](task-doc-038-completar-contrato-de-estrutura-para-as-features.md), seção Pendências, quanto ao modelo do vínculo de cargos;
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operações `getJobTitleRoles`, `replaceJobTitleRoles`, `replaceRolePermissions` e `replaceUserRoles`.

## Dependências

- Merge do PR #55 (ADR-030 revisto e operações de perfis) e do PR #58 (especificação de UX/UI de Estrutura Organizacional);
- aprovação de Bianca Volpato para as novas versões da especificação de UX/UI e do Conteúdo e Mensagens.

## Entregáveis

- FEAT-ORG-008 e Fluxo do usuário — Vínculos;
- novas versões promovidas das Feature Specs, da especificação de UX/UI, do Conteúdo e Mensagens e das Tasks listadas no escopo;
- contrato de Estrutura Organizacional, regras, Matriz de permissões e Mapa do Módulo atualizados;
- a Task de UX/UI e a Task de frontend de Vínculos;
- um pull request.

## Critérios de aceite

- [x] A FEAT-ORG-008 descreve o menu Vínculos, o acesso por permissão e os quatro tipos de vínculo, com critérios de aceite.
- [x] O Fluxo do usuário — Vínculos cobre a navegação de cada tipo de vínculo e o botão "adicionar".
- [x] A FEAT-ORG-003 não pede cargos no cadastro do setor, e o contrato de Estrutura Organizacional não aceita `jobTitleIds` no `createSector`.
- [x] A FEAT-ORG-005 não tem setor no cadastro do cargo e exige ao menos um perfil.
- [x] Nenhuma Feature Spec, especificação de UX/UI ou Task ainda não entregue descreve a edição de setores do tipo, de cargos do setor, de perfis do cargo ou de permissões do perfil fora do menu Vínculos; nas Tasks já entregues, a retirada no código está na TASK-ORG-021 e na TASK-ORG-018.
- [x] A Matriz de permissões e o Mapa do Módulo têm o menu Vínculos e a permissão de cada tipo de vínculo.
- [x] A TASK-ORG-010 não tem pendência sobre o modelo do vínculo de cargos.
- [x] Existem a Task de UX/UI de especificação e a Task de frontend das telas de Vínculos, em `rascunhos/` ou promovidas, e ambas citam os frames da TASK-UX-015.
- [x] O contrato de Estrutura Organizacional passa em `npx @redocly/cli lint`.

## Execução

Entregue no [docs-sura#92](https://github.com/SURA-Team/docs-sura/pull/92), em 2026-10-21.

- **Criados:** [FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md), [Fluxo do Usuário — Vínculos](../../05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md), [TASK-UX-016](../ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md), [TASK-ORG-018](../frontend/task-org-018-telas-de-vinculos.md) e [TASK-ORG-021](../backend/task-org-021-retirar-cargos-do-cadastro-de-setor.md).
- **Promovidos:** FEAT-ORG-002, FEAT-ORG-003, FEAT-ORG-004, FEAT-ORG-005, FEAT-USER-009, FEAT-USER-010 e FEAT-USER-011; Contrato OpenAPI de Estrutura Organizacional, com o cargo superior em rota própria (`updateJobTitleParent`), por decisão de Eduardo Kipper de 2026-10-18; Especificação de UX/UI e Conteúdo e Mensagens de Estrutura Organizacional; TASK-ORG-013; Glossário; e o Inventário de funcionalidades.
- **Editados no lugar (`em-revisao`):** Regras de negócio, Matriz de permissões, Mapa do Módulo e Fluxos principais de Estrutura Organizacional.
- **Não alterados, por já estarem entregues:** TASK-ORG-009, TASK-ORG-010, TASK-ORG-012, TASK-ORG-015 e TASK-USER-004, por decisão de Eduardo Kipper de 2026-10-21. O ajuste do código ficou na TASK-ORG-021 (backend) e na TASK-ORG-018 (frontend). Os perfis do cargo, que o escopo atribuía à TASK-USER-004, estão na [TASK-USER-010 — Manter os perfis do cargo](../backend/task-user-010-manter-perfis-do-cargo.md).

**Critério 5, reescrito.** Por decisão de Eduardo Kipper de 2026-10-21, o critério passou a excluir as Tasks já entregues. Três delas ainda descrevem vínculos editados fora do menu Vínculos e não foram alteradas:
- a [TASK-ORG-012](../frontend/task-org-012-telas-de-propriedades.md), com a edição dos setores na tela de propriedade, cuja retirada no código está na TASK-ORG-018;
- a [TASK-ORG-009](../backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md) e a [TASK-ORG-015](../backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md), com `jobTitleIds` aceito no cadastro de setor, cuja retirada no código está na TASK-ORG-021.

O texto original do critério era: "Nenhuma Feature Spec, especificação de UX/UI ou Task descreve a edição de setores do tipo, de cargos do setor, de perfis do cargo ou de permissões do perfil fora do menu Vínculos."

## Pendências

**Aprovação de Bianca Volpato (resolvida).** Bianca Volpato, autora, aprovou as novas versões da especificação de UX/UI e do Conteúdo e Mensagens em 2026-10-21, na revisão do [docs-sura#92](https://github.com/SURA-Team/docs-sura/pull/92).

> **PENDENTE:** nenhuma Task de backend implementa a árvore de cargos (`updateJobTitleParent`), a gestão de perfis (`listRoles`, `getRole`, `listPermissions` e `replaceRolePermissions`) nem o mínimo de dois administradores do ADR-030, que a [TASK-USER-004](../backend/task-user-004-manter-perfis-e-expor-a-auth-api.md), concluída, deixa fora do escopo. As duas primeiras constam das pendências da TASK-ORG-013 e da TASK-ORG-018.
