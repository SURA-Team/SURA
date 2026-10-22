---
tipo: task
status: rascunho
identificador: TASK-ORG-018
execucao: concluida
modulo:
  - estrutura-organizacional
  - usuarios
area: frontend
atualizado_em: 2026-10-22
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-22
tags:
  - status/rascunho
  - tipo/task
  - area/frontend
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - execucao/concluida
---

# TASK-ORG-018 — Implementar as telas de Vínculos

## Objetivo

Implementar no aplicativo o menu **Vínculos**, com as telas de lista e de seleção de Propriedades, Setores, Cargos e Perfis, conforme a FEAT-ORG-008.

## Contexto

Categoria: frontend. Módulos: Estrutura Organizacional e Usuários.

Por decisão de Eduardo Kipper com Produto e UX/UI de 2026-10-09, registrada na [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md), os setores de cada tipo de propriedade, os cargos de cada setor, os perfis e o cargo superior de cada cargo e as permissões de cada perfil são mantidos no menu Vínculos, e não nos cadastros. As telas de setores e cargos da [TASK-ORG-013](task-org-013-telas-de-setores-e-cargos.md) já nascem sem esses vínculos. A [TASK-ORG-012](task-org-012-telas-de-propriedades.md), já entregue, mantém o vínculo de setores na tela de propriedade, e esta Task o retira de lá.

Cada gravação envia a seleção completa de uma vez. Em Cargos, os perfis e o cargo superior são gravados separadamente, cada um com a própria ação de salvar, por decisão de Eduardo Kipper de 2026-10-18, registrada na TASK-DOC-043:

| Tipo | Lista | Seleção | Operações |
| --- | --- | --- | --- |
| Propriedades | Sede ou Hotéis | Setores do tipo | `getPropertyTypeSectors` e `replacePropertyTypeSectors`, com `If-Match` |
| Setores | Setores, com filtro (`listSectors`) | Cargos do setor | `getSectorJobTitles` e `replaceSectorJobTitles`, com `If-Match` |
| Cargos | Cargos, com filtro (`listJobTitles`) | Perfis do cargo e cargo superior | `getJobTitleRoles` e `replaceJobTitleRoles`, do Serviço de Usuários, para os perfis; `getJobTitle` e `updateJobTitleParent`, para o cargo superior |
| Perfis | Perfis, com filtro (`listRoles`) | Permissões do perfil | `getRole`, `listPermissions` e `replaceRolePermissions`, do Serviço de Usuários |

### Recorte do MVP para perfis

Por decisão de Eduardo Kipper de 2026-10-22, no MVP o único perfil é o `admin`. A criação e a edição de perfis, a atribuição de permissões, o vínculo de perfil a cargo e a alteração do perfil de um usuário entram a partir de 2026-10-23. Para o MVP, esta Task entrega:

- o tipo Perfis e o perfil do cargo em Vínculos só para quem tem o papel `admin`;
- um único perfil por cargo, em Vínculos → Cargos e no cadastro de cargo, enviado como lista de um item em `replaceJobTitleRoles`;
- o botão "adicionar" só para os cadastros de setor e de cargo: o cadastro de perfil não existe no MVP.

A decisão diverge da FEAT-ORG-008, da seção 6 da Matriz de permissões e do ADR-030 (ver Pendências).

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-018-telas-de-vinculos`
- **Branch base:** `dev`
- **Responsável:** Eduardo Kipper

## O que deve ser feito (escopo)

- Item Vínculos no menu, exibido só para quem tem ao menos uma permissão de vínculo, e escolha do tipo de vínculo, com só os tipos que a pessoa pode ver ou editar;
- telas de lista e de seleção dos quatro tipos de vínculo, somente para consulta a quem não tem a permissão de edição do tipo; Perfis e o perfil do cargo só para o `admin`, conforme o recorte do MVP;
- em Propriedades, o aviso de que a lista vale para todas as propriedades do tipo antes de salvar;
- em Cargos, um único perfil, sem o `admin`, e a escolha do cargo superior entre os cargos ativos ou o topo da árvore, com uma ação de salvar para o perfil e outra para o cargo superior;
- em Perfis, as permissões agrupadas pelo módulo que as declarou e o escopo de cada uma, só entre os escopos que a permissão aceita (`allowedScopes`), e o `admin` sem edição;
- botão "adicionar" que abre os cadastros de setor e de cargo, só para quem tem a permissão de cadastro;
- estados de carregando, vazio, nenhum resultado, erro, sem permissão, alterações salvas e descartar alterações; nos setores do tipo e nos cargos do setor, o conflito de edição;
- bloqueios da retirada de setor e de cargo, com as propriedades ou os cargos que impediram a retirada;
- retirada da edição dos setores na tela de propriedade entregue pela TASK-ORG-012: o detalhe da propriedade mostra os setores só para leitura, e a alteração passa a Vínculos → Propriedades.

## O que não deve ser feito (fora do escopo)

- Cadastros de setor e de cargo, abertos pelo botão "adicionar", que estão na TASK-ORG-013;
- cadastro de perfil, que não entra no MVP, conforme o recorte do MVP;
- perfis de uma pessoa e transferência de usuário, que pertencem às telas de Usuários;
- operações de backend.

## Regras e referências

- [FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md), [FEAT-ORG-002](../../03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md), [FEAT-ORG-004](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md), [FEAT-USER-009](../../03-modulos/usuarios/features/feat-user-009-gestao-de-perfis.md) e [FEAT-USER-010](../../03-modulos/usuarios/features/feat-user-010-vinculo-de-permissoes-ao-perfil.md);
- [Fluxo do Usuário — Vínculos](../../05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md);
- especificação de UX/UI produzida pela [TASK-UX-016](../ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md), com os frames da [TASK-UX-015](../ux-ui/task-ux-015-criar-as-telas-de-vinculos-em-alta-fidelidade.md);
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md), seção 6 (status: em revisão);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) e [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md).

## Requisitos técnicos

- O cargo é tratado como `jobTitle`, e o perfil como `role`, conforme o [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- as seleções enviam sempre a lista completa;
- em Cargos, o cargo superior é gravado só por `updateJobTitleParent`, que não altera nome nem descrição; `updateJobTitle` não é usado nesta tela;
- ao receber HTTP 412 nos setores do tipo ou nos cargos do setor, o aplicativo recarrega a lista e mostra o que mudou antes de nova tentativa, sem repetir o envio, conforme a [TASK-ORG-006](task-org-006-ajustes-do-aplicativo-de-estrutura.md);
- com HTTP 503 do Serviço de Usuários ou da Auth API, nada é dado como salvo, e o colaborador pode tentar de novo;
- a mensagem de falta de permissão não mostra o nome técnico da permissão, conforme o [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Dependências

Bloqueada por:

- [TASK-UX-016 — Especificar as telas de Vínculos](../ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md);
- [TASK-ORG-002 — Controle otimista e vínculo atômico de setores](../backend/task-org-002-controle-otimista-e-vinculo-de-setores.md), para Propriedades;
- [TASK-ORG-010 — Implementar o vínculo de cargos ao setor](../backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md), para Setores;
- Task de backend da árvore de cargos, para o cargo superior (ver Pendências);
- [TASK-USER-010 — Manter os perfis do cargo](../backend/task-user-010-manter-perfis-do-cargo.md), para os perfis do cargo;
- Task de backend da gestão de perfis, para as permissões do perfil (ver Pendências).

## Critérios de aceite

- [x] O item Vínculos não aparece para quem não tem nenhuma das permissões da seção 6 da Matriz de permissões.
- [x] Só aparecem os tipos de vínculo que o colaborador pode ver ou editar, e quem só pode ver um tipo não vê as ações de edição dele.
- [x] Em Propriedades, a gravação só acontece depois do aviso de alcance, e a lista enviada é a completa.
- [x] Em Setores, a retirada bloqueada de cargo mostra os cargos que a impediram, e a lista não muda.
- [x] Em Propriedades, a retirada bloqueada de setor mostra as propriedades que a impediram, e a lista não muda.
- [x] Em Cargos, não é possível salvar sem nenhum perfil, e o `admin` não é oferecido.
- [x] Em Cargos, a escolha de um cargo superior que forma ciclo mostra a recusa, e nada muda.
- [x] Em Cargos, salvar os perfis não envia o cargo superior, e salvar o cargo superior não envia os perfis nem o nome do cargo.
- [x] Em Perfis, cada permissão só oferece os escopos que aceita, e as permissões do `admin` não são editáveis.
- [x] Uma edição sobre versão desatualizada dos setores do tipo ou dos cargos do setor recarrega a lista, sem sobrescrever a alteração de outra pessoa.
- [x] A tela de propriedade não oferece a edição dos setores, e o detalhe da propriedade mostra os setores só para leitura.
- [x] O botão "adicionar" abre o cadastro de setor ou de cargo correspondente e não aparece para quem não tem a permissão de cadastro.
- [x] Cada estado especificado na TASK-UX-016 aparece na situação correspondente.

## Pendências

> **PENDENTE:** registrar o recorte do MVP para perfis (seção "Recorte do MVP para perfis") na FEAT-ORG-008, na seção 6 da Matriz de permissões e no ADR-030, que hoje ligam Perfis e o perfil do cargo às permissões, e não ao papel `admin`, e pedem "ao menos um" perfil por cargo. A revisão fica para depois do MVP.

> **PENDENTE:** nenhuma Task de backend implementa a árvore de cargos do contrato de Estrutura Organizacional: `updateJobTitleParent`, `getJobTitleAncestors`, o filtro `descendantOf` e os erros `JOB_TITLE_HIERARCHY_CYCLE` e `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`. A [TASK-ORG-004](../backend/task-org-004-catalogo-de-cargos-em-rota-propria.md), concluída, não inclui o cargo superior. Definir a Task que o implementa.

> **PENDENTE:** nenhuma Task de backend implementa a gestão de perfis do contrato de Usuários, usada em Vínculos → Perfis: `listRoles`, `getRole`, `listPermissions` e `replaceRolePermissions`. A [TASK-USER-004](../backend/task-user-004-manter-perfis-e-expor-a-auth-api.md), concluída, deixa essas operações fora do escopo, e a [TASK-USER-010](../backend/task-user-010-manter-perfis-do-cargo.md) registra a mesma pendência. Definir a Task que as implementa.

> **PENDENTE:** como as duas Tasks de backend acima não existem, o cargo superior e as permissões do perfil (critérios 7, 8 e 9) foram validados só sobre o mock do aplicativo. A validação contra o backend fica para quando essas Tasks forem entregues.

> **PENDENTE:** os frames de Vínculos da TASK-UX-015 no Figma não têm o tipo Perfis nem os perfis do cargo, conforme a pendência da FEAT-ORG-008.

> **PENDENTE:** pendências encontradas na implementação, registradas no [sura-app#39](https://github.com/SURA-Team/sura-app/pull/39):
>
> - a seção 4 da [Especificação de UX/UI — Vínculos](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md) usa os nomes antigos das permissões dos setores do tipo e dos cargos do setor; o aplicativo segue o contrato e o ADR-017 (`structures.propertyTypeSectors.update` e `structures.sectorJobTitles.update`);
> - os filtros das listas de setores, de cargos e de perfis continuam pendentes na FEAT-ORG-008; o aplicativo usa os do contrato, e a lista de perfis não tem busca, porque `listRoles` não a tem;
> - o "adicionar" nas seleções: a FEAT-ORG-008 leva ao cadastro, e os frames VINC 15 a 17 desenham outra tela; o aplicativo segue a FEAT-ORG-008. O retorno do cadastro e o item recém-cadastrado já marcado também continuam pendentes;
> - o destino do link "Ver perfis" do aviso de administrador único continua pendente, e o link não aparece;
> - a fonte da quantidade de propriedades do tipo (VINC 03.1 e 14) continua pendente, e o cartão não a mostra;
> - se o seletor do cargo superior oculta o próprio cargo e os cargos abaixo dele continua pendente; o aplicativo oferece todos os ativos, recusa o próprio cargo na tela e o ciclo pelo servidor;
> - os textos do VINC 14 e do VINC 12.1 divergem da seção 4.5 do Conteúdo e Mensagens — Estrutura Organizacional; o aplicativo usa a seção 4.5;
> - o escopo inicial de uma permissão marcada em Perfis é "Sem restrição"; a especificação não define o padrão (decisão de UX/UI e de Produto);
> - o aplicativo usa textos provisórios, sem frame nem Mensagens, para a falha ao recarregar a lista, o setor, o cargo ou o perfil não encontrado, a seleção vazia de cargos do setor e a troca dos perfis de um cargo que já tem mais de um.
