---
tipo: task
status: aprovado
identificador: TASK-ORG-013
execucao: concluida
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-22
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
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

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-013-telas-de-setores-e-cargos`
- **Branch base:** `dev`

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

- [x] Um setor cadastrado aparece na lista e no detalhe, com as propriedades em que está ativo.
- [x] O cadastro de setor com nome duplicado mostra a mensagem de duplicidade.
- [x] O cadastro de setor não é enviado sem o nome ou sem o tipo.
- [x] A inativação de setor pede confirmação e mostra o bloqueio quando há vínculos ativos.
- [x] O cadastro e a edição do setor não pedem nem alteram cargos; o detalhe do setor mostra os cargos do setor só para leitura.
- [x] O cadastro do cargo não tem setor e não é enviado sem ao menos um perfil; o `admin` não é oferecido.
- [x] Se a gravação dos perfis falhar depois de criado o cargo, a tela avisa e oferece concluir em Vínculos → Cargos.
- [x] A edição do cargo não oferece setor, perfis nem cargo superior.
- [x] O catálogo de cargos permite buscar por trecho do nome.
- [x] Um cargo cadastrado aparece no catálogo, e nenhuma tela mostra o código interno do setor ou do cargo.
- [x] Cada estado especificado na TASK-UX-011 aparece na situação correspondente.

## Pendências

- **Registro — entrega.** O código está no [SURA-Team/sura-app#37](https://github.com/SURA-Team/sura-app/pull/37), contra a `dev`. Validação: `npm test` com 659 testes, dos quais 658 passaram na última execução completa; o `home-navigation.test.js`, que a entrega não altera, falhou uma vez nessa execução e passa sozinho. `npx tsc --noEmit` sem erros; `npm run lint` só aponta os erros anteriores em `AuthFlow`, `HomeDashboard` e `Icon`. Evidências dos critérios marcados:
  - critério 1: o cadastro aparece na lista e no detalhe (`src/app/sectors/`; teste `sectors-maintenance.test.js`), e o detalhe lista as propriedades dos tipos da presença por `listProperties` com o filtro `type`, como manda `getSector`, em todas as páginas (`src/app/sectors/[id]/index.jsx`; teste `sector-screens.test.js`);
  - critério 2: `SECTOR_ALREADY_EXISTS` volta à etapa "Dados" com "Já existe um setor com este nome." no campo Nome (`src/features/sectors/sector-form-model.js`; testes `sector-form-model.test.js` e `sector-screens.test.js`);
  - critério 3: nome e tipo obrigatórios antes de avançar (`validateSectorForm`; testes `sector-form-model.test.js` e `sector-screens.test.js`);
  - critério 4: "Inativar setor?" e, com `SECTOR_HAS_LINKED_USERS`, "Não é possível inativar", com o texto da seção 5.2 das Mensagens (`src/features/sectors/sector-dialogs.js`); os testes de tela conferem os dois pop-ups e a inativação depois da confirmação (`sector-screens.test.js`), e o mock, o bloqueio com o que o causou (`sectors-maintenance.test.js`);
  - critério 5: o cadastro e a edição do setor enviam só `name` e `type`, sem `jobTitleIds`, e o detalhe mostra "Cargos do setor" só para leitura, por `getSectorJobTitles` (`src/features/sectors/components/SectorDetails/index.jsx`; teste `sector-screens.test.js`);
  - critério 6: o cadastro do cargo não tem setor e oferece os perfis de `listRoles` sem os protegidos, como o `admin`; sem perfil, mostra "Selecione ao menos um perfil." e não avança (`src/features/job-titles/job-title-form-model.js` e `src/app/job-titles/new.jsx`; teste `job-title-screens.test.js`);
  - critério 7: com a falha de `replaceJobTitleRoles` depois de `createJobTitle`, o cargo fica criado e a tela mostra "Cargo cadastrado sem perfis", que pede concluir em Vínculos → Cargos (`jobTitleRolesNotSavedDialog`; testes `job-title-screens.test.js` e `job-title-roles-service.test.js`, com o cenário `Falha nos perfis` do mock). O pop-up indica o caminho, mas não oferece uma ação que leve até a tela; ver o registro do aviso de perfis não gravados;
  - critério 8: a edição do cargo só tem nome e descrição e envia só `name` e `description`. O cargo superior não vai no `JobTitleInput`, que tem `additionalProperties: false`: ele tem rota própria, `PUT /job-titles/{id}/parent` (`updateJobTitleParent`, ADR-030), desde a [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). O mock recusa o campo como o contrato (`src/app/job-titles/[id]/edit.jsx` e `src/features/job-titles/job-title-form-model.js`; testes `job-title-screens.test.js`, `job-titles-maintenance.test.js` e `job-titles-service.test.js`);
  - critério 9: a busca por trecho do nome ignora caixa e acento (`src/app/job-titles/index.jsx`; testes `job-title-screens.test.js` e `job-titles-maintenance.test.js`);
  - critério 10: o cargo cadastrado aparece na busca do catálogo, e os testes de tela conferem que nenhum texto exibido tem `SET-` ou `CAR-` (`sector-card.test.js`, `sector-screens.test.js` e `job-title-screens.test.js`);
  - critério 11: as listas de setores e de cargos têm carregando, vazio, nenhum resultado com "Limpar busca", erro com "Tentar novamente" e sem permissão; os formulários têm validação, "Enviando…", "Alterações salvas", "Descartar alterações?" e "Sem permissão para esta ação"; a edição e a inativação de setor têm "Edição em conflito" com HTTP 412, conferido nos testes de tela das duas (testes `sector-screens.test.js`, `job-title-screens.test.js` e `sectors-maintenance.test.js`). O conflito não foi conferido no navegador.

> **Registro — critérios verificados contra o mock de cliente.** Como na [TASK-ORG-006](task-org-006-ajustes-do-aplicativo-de-estrutura.md) e na [TASK-ORG-012](task-org-012-telas-de-propriedades.md), por decisão de Eduardo Kipper de 2026-10-20, um critério sobre o comportamento do aplicativo é marcado quando verificado contra o mock de cliente e por testes. Essa decisão foi registrada para aquelas duas Tasks; este registro a estende à TASK-ORG-013, e a extensão fica coberta pela aprovação desta conclusão pelo responsável. O fluxo do setor (cadastro, validação, detalhe e inativação), o catálogo de cargos e a validação do cadastro do cargo com perfis também foram conferidos no navegador, no modo mock.

> **Registro — aviso de perfis não gravados.** O texto do aviso é provisório até a [TASK-UX-016](../ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md). Como a tela de Vínculos → Cargos é da TASK-ORG-018 e ainda não existe no aplicativo, o pop-up indica o caminho, sem abrir a tela; o botão que a abre fica para a TASK-ORG-018. Por isso o critério 7 está marcado com ressalva: a tela avisa e indica onde concluir, mas não oferece uma ação que leve até lá, como pede o texto literal do critério. A marcação com essa ressalva é decisão de Eduardo Kipper de 2026-10-22, tomada na revisão do [SURA-Team/sura-app#37](https://github.com/SURA-Team/sura-app/pull/37).

> **Registro — pontos da especificação ainda pendentes.** Ficaram de fora, por falta de definição ou de operação no contrato: o filtro "Propriedade" da lista de setores, implementado como `presence` ("Presente em"); o filtro "Setor" e os indicadores da lista de cargos; os "Responsáveis por hotel" do detalhe do setor e a quantidade de ocupantes de cada cargo; o pop-up "Antes de confirmar" (SET 04), cuja ação não está definida; "Ver vínculos" nos bloqueios; e a apresentação de "Ver alterações", com texto provisório. Os botões de editar e inativar ficam no detalhe do setor, como no detalhe da propriedade, até haver frame.

> **PENDENTE:** validação contra o backend. Todas as operações de setores, cargos e perfis do cargo usadas pela tela estão `APROVADO_NAO_IMPLEMENTADO` nos contratos, e nenhuma Task de backend implementa `listRoles`, conforme a [TASK-USER-004](../backend/task-user-004-manter-perfis-e-expor-a-auth-api.md) e a [TASK-USER-010](../backend/task-user-010-manter-perfis-do-cargo.md).

O modelo do vínculo de cargos foi decidido por Eduardo Kipper em 2026-10-06, na [TASK-DOC-038](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md): catálogo de cargos e lista de cargos no setor (`RN-ORG-201`). A passagem do vínculo de cargos para o menu Vínculos e o cargo sem setor e com ao menos um perfil foram decididos em 2026-10-09 e registrados na [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).
