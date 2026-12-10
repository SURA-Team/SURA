---
tipo: feature
status: aprovado
identificador: FEAT-ORG-008
modulo:
  - estrutura-organizacional
  - usuarios
area: produto
atualizado_em: 2026-12-07
tags:
  - status/aprovado
  - tipo/feature
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - area/produto
---

# FEAT-ORG-008 — Vínculos

## Objetivo

Reunir num único menu, **Vínculos**, a manutenção das relações entre os cadastros: os setores de cada tipo de propriedade, os cargos de cada setor, os perfis e o cargo superior de cada cargo, e as permissões de cada perfil. Os cadastros de propriedade, setor, cargo e perfil deixam de manter essas relações, conforme a decisão do Tech Lead com Produto e UX/UI de 2026-10-09, registrada na [TASK-DOC-043](../../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

## Atores

- Colaborador com ao menos uma permissão de vínculo, conforme a seção 6 da [Matriz de permissões de Estrutura Organizacional](../matriz-de-permissoes.md) (status: em revisão).
- Serviço de Estrutura Organizacional, dono dos setores do tipo, dos cargos do setor e da árvore de cargos.
- Serviço de Usuários, dono dos perfis do cargo e das permissões do perfil, conforme o [ADR-030](../../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md).

## Pré-condições

- O colaborador está autenticado e tem ao menos uma das permissões do menu.

## Fluxo principal

### Entrada no menu

1. O colaborador abre **Vínculos** no menu do aplicativo. O item só aparece para quem tem ao menos uma permissão de vínculo.
2. O sistema mostra os tipos de vínculo que o colaborador pode ver ou editar, entre Propriedades, Setores, Cargos e Perfis.
3. O colaborador escolhe um tipo, abre a tela de lista e, nela, um item, que abre a tela de seleção.

### Tipos de vínculo

| Tipo | Tela de lista | Tela de seleção | Botão "adicionar" |
| --- | --- | --- | --- |
| Propriedades | Tipo de propriedade: Sede ou Hotéis | Setores do tipo | Na seleção, leva à lista completa dos setores, de onde se chega ao cadastro de setor |
| Setores | Setores, com filtro | Cargos do setor | Na lista, leva ao cadastro de setor; na seleção, à lista completa dos cargos, de onde se chega ao cadastro de cargo |
| Cargos | Cargos, com filtro | Perfis do cargo e cargo superior na árvore de cargos | Na lista, leva ao cadastro de cargo; na seleção, ao cadastro de perfil |
| Perfis | Perfis, com filtro | Permissões do perfil, com o escopo de cada uma | Na lista, leva ao cadastro de perfil |

O botão "adicionar" leva às telas de cadastro de setor, de cargo e de perfil que já existem, diretamente ou pela lista completa, descrita abaixo. A divisão do botão entre lista e seleção segue os esboços de 2026-10-09, resumidos na [TASK-UX-015](../../../09-tasks/ux-ui/task-ux-015-criar-as-telas-de-vinculos-em-alta-fidelidade.md).

Nos setores do tipo e nos cargos do setor, a seleção mostra só os itens vinculados, e o botão abre a lista completa dos setores ou dos cargos ativos, com busca, em que os já vinculados aparecem marcados e travados. O colaborador escolhe um ou mais itens e volta à seleção com eles acrescentados e marcados, sem perder o que já tinha marcado; a lista só é gravada quando ele salva. A lista completa tem o "+ Cadastrar novo setor" ou o "+ Cadastrar novo cargo", com a permissão de cadastro: ao concluir o cadastro, o colaborador volta à lista completa com o item recém-cadastrado já escolhido; ao cancelar, volta sem nada novo escolhido. Pela UX/UI (Bee) em 2026-12-07, na [DEC-045](https://suricatotask.lovable.app/decisoes) do Suricato, com os frames VINC 15, 16 e 16.1 ([SPEC-008 — Vínculos](../../../../specs/008-vinculos/spec.md), FR-002 e FR-018). A decisão revê a q4 da DOC-071, de 2026-11-10, que levava o botão da seleção direto ao cadastro; o VINC 17 continua fora.

### Propriedades

1. O colaborador escolhe Sede ou Hotéis e vê os setores do tipo.
2. Para editar, marca e desmarca setores ativos e confirma, ciente de que a lista vale para todas as propriedades do tipo.
3. O sistema substitui de uma vez a lista de setores do tipo, conforme a [FEAT-ORG-002](feat-org-002-vinculo-de-setores-a-propriedade.md) e o [ADR-017](../../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).

A edição dos setores do tipo fica só em Vínculos → Propriedades: a tela da propriedade não edita setores, por decisão da UX/UI de 2026-11-10, na DOC-071 do Suricato (q5), e pelo FR-019 da [SPEC-008 — Vínculos](../../../../specs/008-vinculos/spec.md).

### Setores

1. O colaborador filtra a lista de setores e abre um setor.
2. Para editar, marca e desmarca cargos ativos do catálogo e confirma.
3. O sistema substitui a lista de cargos do setor, conforme a [FEAT-ORG-004](feat-org-004-vinculo-de-cargos-ao-setor.md).

### Cargos

1. O colaborador filtra a lista de cargos e abre um cargo.
2. Para editar os perfis, marca e desmarca perfis, mantendo ao menos um. O perfil `admin` não é oferecido.
3. Para editar o cargo superior, escolhe um cargo ativo ou deixa o cargo no topo da árvore.
4. Os perfis e o cargo superior são salvos separadamente, cada um com a própria ação de salvar: os perfis do cargo no Serviço de Usuários e o cargo superior em Estrutura Organizacional, conforme o ADR-030 e a [FEAT-ORG-005](feat-org-005-catalogo-de-cargos.md). Uma gravação não depende da outra, por decisão do Tech Lead de 2026-10-18, registrada na [TASK-DOC-043](../../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).
5. Os perfis do cargo valem só para convites e transferências futuros: quem já ocupa o cargo mantém os perfis que tem.

### Perfis

1. O colaborador filtra a lista de perfis e abre um perfil.
2. Para editar, marca as permissões e define, para cada uma, se é irrestrita ou um dos escopos que ela aceita.
3. O sistema substitui as permissões do perfil, conforme a [FEAT-USER-010](../../usuarios/features/feat-user-010-vinculo-de-permissoes-ao-perfil.md), e as permissões passam a valer na requisição seguinte dos usuários do perfil.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Colaborador sem nenhuma permissão de vínculo | O item Vínculos não aparece no menu |
| Colaborador que só pode ver um tipo de vínculo | O tipo aparece sem as ações de edição |
| Retirada de setor com usuários ativos em alguma propriedade do tipo | Nada é alterado, e o colaborador vê quais propriedades impediram a retirada, com "Ver colaboradores", que abre a lista de usuários filtrada pelo setor, e "Entendi" |
| Retirada de cargo com ocupantes ativos no setor, em qualquer propriedade em que ele está presente | Nada é alterado, e o colaborador vê quais cargos impediram a retirada, com a quantidade de ocupantes de cada um, com "Ver colaboradores", que abre a lista de usuários filtrada pelo cargo, e "Entendi" |
| Retirada de setor ou de cargo com convites pendentes | A retirada não é bloqueada: os convites são cancelados, e quem enviou cada convite é notificado no aplicativo, com o motivo |
| Transferência pendente envolvendo o setor ou o cargo retirado | Não impede a retirada (`RN-ORG-137`) |
| Setor inativo | Não recebe cargos |
| Setores do tipo ou cargos do setor alterados por outra pessoa durante a edição | A edição não é salva; o colaborador recarrega e vê o que mudou |
| Cargo sem nenhum perfil na seleção | Não é possível salvar; o cargo nunca fica sem perfil |
| Cargo superior que é o próprio cargo, está abaixo dele na árvore ou está inativo | A alteração é recusada, e nada muda |
| Perfil `admin` | Não é oferecido aos cargos, e as permissões dele não são editáveis |
| Permissão com escopo que ela não aceita | Não é oferecida para seleção |
| Serviço indisponível na gravação | A gravação que falhou não é aplicada, e o colaborador pode tentar de novo. Em Cargos, a falha de uma das duas gravações não desfaz a outra |
| Cargo que ficou sem perfil porque a segunda etapa do cadastro falhou | É concluído em Vínculos → Cargos; enquanto não tiver perfil, não recebe convite |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-017 | Setores vinculados ao tipo de propriedade, de uma vez e com controle otimista de concorrência |
| `RN-ORG-201` (em revisão) | O cargo é do catálogo e pode constar da lista de cargos de vários setores |
| `RN-ORG-200` e `RN-ORG-107` (em revisão) | Os cadastros de setor e de cargo não mantêm vínculos |
| `RN-ORG-55` a `RN-ORG-58` (em revisão) | Usuários ativos e convites pendentes bloqueiam a retirada do setor do tipo |
| `RN-ORG-203` (em revisão) | Ocupantes ativos no setor bloqueiam a retirada do cargo da lista do setor; convites pendentes são cancelados |
| `RN-ORG-137` (em revisão) | Transferências pendentes não impedem as retiradas |
| ADR-030 | Perfis do cargo como modelo, cargo com ao menos um perfil, `admin` fora dos cargos e árvore de cargos sem ciclo |
| ADR-007 | Permissões do perfil com escopo opcional, entre os aceitos pela permissão |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Menu | Visível com ao menos uma permissão de vínculo |
| Tipos de vínculo | Só os que o colaborador pode ver ou editar |
| Alterações | Cada gravação é feita por inteiro: ou a seleção completa é aplicada, ou nada muda. Em Cargos, os perfis e o cargo superior são duas gravações independentes |
| Itens selecionáveis | Só setores, cargos e cargos superiores ativos |
| Estados de tela | Carregando, vazio, nenhum resultado, erro, sem permissão, alterações salvas e descartar alterações; nos setores do tipo e nos cargos do setor, também conflito de edição |

## Critérios de aceite

- [ ] O item Vínculos não aparece para quem não tem nenhuma das permissões da seção 6 da Matriz de permissões.
- [ ] O menu mostra só os tipos de vínculo que o colaborador pode ver ou editar.
- [ ] Quem só pode ver um tipo de vínculo não vê as ações de edição dele.
- [ ] Em Propriedades, a confirmação dos setores de Sede ou Hotéis vale para todas as propriedades do tipo.
- [ ] Em Setores, um cargo marcado passa a constar da lista de cargos do setor.
- [ ] Em Cargos, não é possível salvar um cargo sem nenhum perfil, e o `admin` não é oferecido.
- [ ] Em Cargos, um cargo superior que forma ciclo, é o próprio cargo ou está inativo é recusado.
- [ ] Em Cargos, salvar os perfis não altera o cargo superior, e salvar o cargo superior não altera os perfis.
- [ ] Mudar os perfis de um cargo não altera os perfis de quem já o ocupa.
- [ ] Em Perfis, as permissões do `admin` não são editáveis, e cada permissão só oferece os escopos que aceita.
- [ ] A retirada de setor com usuários ativos nas propriedades do tipo é bloqueada, e o colaborador vê as propriedades que a impediram.
- [ ] A retirada de setor ou de cargo com convites pendentes é concluída, e esses convites passam à situação cancelado.
- [ ] A retirada de cargo com ocupantes ativos no setor é bloqueada, sem alterar a lista, e o colaborador vê os cargos que a impediram, com a quantidade de ocupantes de cada um.
- [ ] Uma edição dos setores do tipo ou dos cargos do setor feita sobre uma versão desatualizada é recusada.
- [ ] O botão "adicionar" de cada tela leva ao cadastro de setor, de cargo ou de perfil correspondente; nos setores do tipo e nos cargos do setor, leva à lista completa, que tem o cadastro.

## Referências

- [Fluxo do Usuário — Vínculos](../../../05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md)
- [Matriz de permissões de Estrutura Organizacional](../matriz-de-permissoes.md), seção 6 (status: em revisão)
- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `getPropertyTypeSectors`, `replacePropertyTypeSectors`, `getSectorJobTitles`, `replaceSectorJobTitles`, `listJobTitles`, `getJobTitle` e `updateJobTitleParent`
- [Contrato OpenAPI de Usuários](../../../04-contratos/openapi/usuarios.openapi.yaml), operações `getJobTitleRoles`, `replaceJobTitleRoles`, `listRoles`, `getRole`, `listPermissions` e `replaceRolePermissions`
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)
- [TASK-UX-015 — Criar as telas de Vínculos em alta fidelidade](../../../09-tasks/ux-ui/task-ux-015-criar-as-telas-de-vinculos-em-alta-fidelidade.md)
- [TASK-UX-016 — Especificar as telas de Vínculos](../../../09-tasks/ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md)
- [TASK-ORG-018 — Telas de Vínculos](../../../09-tasks/frontend/task-org-018-telas-de-vinculos.md)

## Pendências

Os convites pendentes não impedem a retirada de setor do tipo nem a de cargo da lista do setor: são cancelados automaticamente, e quem enviou cada convite é notificado no aplicativo, com o motivo, por decisões do Tech Lead de 2026-10-31, registradas na [TASK-DOC-066](../../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opção não escolhida: os convites pendentes impedirem as retiradas, como na versão anterior do ADR-017 e na decisão do responsável pela Task de 2026-10-31. A retirada de cargo segue a `RN-ORG-203`, com a quantidade de ocupantes por cargo, por decisões do Tech Lead e do responsável pela Task de 2026-10-31. Opção não escolhida: quantidades por cargo e por propriedade. O texto da retirada bloqueada de setor do tipo segue a seção 4.5 do Conteúdo e Mensagens — Estrutura Organizacional, com a lista das propriedades que impediram a retirada, e o frame VINC 12.1 deve ser alinhado a ela, por decisão da UX/UI de 2026-10-30. Opção não escolhida: a seção 4.5 adotar o texto do VINC 12.1.

As retiradas bloqueadas por usuários vinculados têm "Ver colaboradores" e "Entendi", por decisão do Tech Lead de 2026-11-05, na DOC-066 do Suricato (b6, b7 e b8), registrada na [TASK-DOC-066](../../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opção não escolhida: só "Entendi".

A notificação do cancelamento dos convites vai, no aplicativo, para quem enviou cada convite, por decisão do Tech Lead de 2026-11-05, registrada na [TASK-DOC-066](../../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas: por e-mail, ou por e-mail e no aplicativo.

> **PENDENTE:** o mecanismo de notificações no aplicativo, o texto da notificação e o serviço que a envia ainda não estão documentados.

> **PENDENTE:** as `RN-ORG-55` a `RN-ORG-58` ainda descrevem o vínculo Setor × Propriedade. Reescrevê-las para o vínculo por tipo ou criar regra nova aguarda decisão do Tech Lead, registrada como pendência na [TASK-DOC-066](../../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md).

> **PENDENTE:** a contagem de ocupantes por setor e cargo e o cancelamento de convites por setor e cargo, necessários à `RN-ORG-203`, não existem no Contrato OpenAPI de Usuários e ficam para Task própria, conforme a TASK-ORG-060.

> **PENDENTE:** definir os filtros das listas de setores, de cargos e de perfis. Os esboços de 2026-10-09 mostram filtro nas três listas, sem dizer por quais campos.

> **PENDENTE:** definir o que Vínculos → Cargos mostra a quem tem só uma das leituras do tipo, `structures.jobTitles.read` ou `users.roles.read`, como registrado na Matriz de permissões.

> **PENDENTE:** os frames de Vínculos do arquivo WIREFRAME do Figma (seção VÍNCULOS, `2392:3135`), conferidos em 2026-10-18, não têm o tipo Perfis (VINC 02 mostra só Propriedades, Setores e Cargos), nem os perfis do cargo em Vínculos → Cargos (VINC 05.2 mostra só o cargo superior), nem a escolha de perfis no cadastro do cargo (VINC 07.3). A [TASK-UX-015](../../../09-tasks/ux-ui/task-ux-015-criar-as-telas-de-vinculos-em-alta-fidelidade.md), concluída, registra esses frames como feitos. Confirmar com a UX/UI se eles estão em outro arquivo ou se ainda faltam; esta Feature Spec mantém os quatro tipos e os perfis do cargo, exigidos pelo ADR-030.
