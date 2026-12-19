# Especificação da funcionalidade: Bloqueios de inativação e cancelamento de convites

**Branch da spec**: `feat/SPEC-010-bloqueios-de-inativacao`

**Tarefa no Suricato**: SPEC-010 — Bloqueios de inativação e cancelamento de convites

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Bloqueios de inativação e cancelamento de convites. Use como base as Tasks TASK-ORG-060, TASK-USER-009, TASK-DOC-086, TASK-UX-022 (docs/09-tasks/), a referência FEAT-ORG-001, 003, 005 e 008; FEAT-USER-012 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec descreve só o que falta. O comportamento já decidido e entregue fica nos documentos abaixo e não é copiado aqui.

- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md), [FEAT-ORG-003 — Cadastro e manutenção de setores](../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md), [FEAT-ORG-005 — Catálogo de cargos](../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) e [FEAT-ORG-008 — Vínculos](../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md), nas versões da TASK-DOC-066.
- [FEAT-USER-012 — Convite de funcionário](../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md), para a definição de convite pendente (`invited` e `invitation_expired`) e de convite cancelado (`invitation_cancelled`).
- Regras de negócio de Estrutura Organizacional: `RN-ORG-13`, `RN-ORG-84`, `RN-ORG-137` e `RN-ORG-203`. As `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-62` a `RN-ORG-64`, `RN-ORG-100` e `RN-ORG-101` ainda tratam convites e responsabilidades como impedimento; esta spec segue a TASK-DOC-066, e a conciliação das regras é da TASK-DOC-052.
- Decisões da [TASK-DOC-066](../../docs/09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), concluída: a lista fechada de impedimentos, os códigos de erro, `details.effects`, as contagens com valor zero sempre presentes, o 503 com o Serviço de Usuários indisponível, a herança do cargo superior e a retirada automática dos cargos do setor inativado.
- Decisões da aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): DOC-066, com os mesmos bloqueios, a consulta prévia de impacto (c5) e o destino de **Ver colaboradores** (a13 a a15 e b8); DEC-031 q4 e DEC-033 q4, que tiram dos textos de bloqueio a promessa de aviso a quem convidou enquanto o aviso não existir; DEC-048 q1 e q2, que tiram desta spec o aviso a quem enviou o convite cancelado e deixam nela a exibição da quantidade de convites a cancelar nas confirmações; DEC-060, que leva esse aviso para a SPEC-040 — Notificações do SURA; DEC-061 q2, que acrescenta a quantidade de convites cancelados na conclusão das cinco ações; DEC-033 q5, que deixa as retiradas bloqueadas em Vínculos só com **Entendi**; e DEC-083, que fecha os frames sem requisito e os pontos de UX/UI da passada de 2026-12-09 (ver "Esclarecimentos").
- [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `inactivateProperty`, `inactivateSector`, `inactivateJobTitle`, `deleteJobTitle`, `replacePropertyTypeSectors` e `replaceSectorJobTitles`, já com a versão da TASK-DOC-066 (`AJUSTE_APROVADO`).
- [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações `cancelInvitation`, `countPropertyUserLinks` (`AJUSTE_APROVADO`, ainda sem `pendingInvitationsCount` no `users-api`) e `countSectorUserLinks` (já conta os convites pendentes, TASK-USER-012).
- [ADR-017](../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), [ADR-026](../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), [ADR-030](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), [ADR-031 — Autenticação entre serviços e rotas internas](../../docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md) e [ADR-052 — Bloqueios de inativação e de retirada de vínculo](../../docs/02-arquitetura/adrs/ADR-052-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md).
- [Mensagens de Estrutura Organizacional](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md) e [Mensagens de Vínculos](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md), com os textos propostos em 2026-11-07 ainda por validar; [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e [Especificação de UX/UI — Vínculos](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md).

### O que já está entregue e fica fora desta spec

- A lista de impedimentos, os códigos e os `details` no contrato de Estrutura Organizacional.
- A contagem de convites pendentes por setor e propriedade em `countSectorUserLinks` (TASK-USER-012) e a consulta de vínculos e `collaboratorsCount` (TASK-USER-003).
- O envio, o reenvio, o cancelamento individual e a expiração de convites (TASK-USER-005).
- A árvore de cargos (TASK-ORG-057); a recusa `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, que ela entregou, sai do serviço nesta entrega.

## Esclarecimentos

### Sessão 2026-12-07

- P: Como a tela obtém, antes da confirmação, a quantidade de convites pendentes a cancelar? → R: Por uma consulta prévia de impacto, só leitura, para a inativação e a retirada de vínculo, que devolve o que bloqueia, os convites a cancelar e os cargos a reorganizar (DOC-066 c5, Eduardo Kipper, 2026-11-06). O desenho da operação fica no `plan.md`.
- P: O 409 de `inactivateSector` e a confirmação informam quantos cargos sairiam da lista do setor? → R: Sim, nos dois: à parte, em `details.effects` da recusa, e na consulta prévia. Decisão de Eduardo Kipper em 2026-12-07.
- P: O aviso a quem enviou o convite cancelado fica nesta spec? → R: Não. Esta spec cancela os convites e guarda em cada um o motivo e a ação que o cancelou; o aviso vai para a SPEC-040 — Notificações do SURA (DEC-060). Até lá, as telas não dizem que quem convidou será avisado (DEC-048 q1, Bee, 2026-12-07; destino definido pela DEC-060, sessão 2026-12-09).
- P: A exibição, no aplicativo, da quantidade de convites que serão cancelados fica nesta spec? → R: Sim. Esta spec entrega a consulta prévia e mostra a quantidade nas cinco confirmações: inativar propriedade, setor ou cargo, retirar setor do tipo e retirar cargo da lista do setor (DEC-048 q2, Bee, 2026-12-07).

### Sessão 2026-12-08

- P: Como a alteração da estrutura e o cancelamento dos convites, feitos em serviços diferentes, aparecem a quem chama como uma operação só? → R: A operação só é concluída depois de o Serviço de Usuários confirmar o cancelamento; se ele falhar ou não responder, a operação é recusada com 503 e nada é aplicado, como o contrato já prevê e as SPEC-005 a SPEC-008 seguem. Exceção rara: se a gravação final da estrutura falhar depois de os convites terem sido cancelados, os convites ficam cancelados e a estrutura fica sem alteração; o caso fica registrado, com a operação de origem e o identificador de correlação, para correção manual. Decisão de Eduardo Kipper em 2026-12-08. Opções não escolhidas: cancelar primeiro e desfazer o cancelamento se a estrutura falhar, que devolveria o convite de cancelado a pendente e tocaria na credencial temporária do ADR-026; e cancelar depois de concluir, por nova tentativa, rotina ou fila, que mudaria o 503 do contrato e o que as SPEC-005 a SPEC-008 já seguem. O desenho fica no `plan.md`.

### Sessão 2026-12-09

- P: Para qual spec vai o aviso a quem enviou o convite cancelado? → R: Para a SPEC-040 — Notificações do SURA, que entra depois da SPEC-028 e usa o push dela. Até lá, as telas desta spec não prometem aviso (DEC-060 q1 e q2, Bee, 2026-12-09).
- P: A quantidade de convites cancelados aparece também depois de a ação ser concluída? → R: Sim, na conclusão das cinco ações (inativar propriedade, setor e cargo; retirar setor do tipo; retirar cargo da lista do setor), onde houver frame de conclusão (DEC-061 q2, Bee, 2026-12-09).
- P: As retiradas bloqueadas em Vínculos (setor do tipo e cargo do setor) oferecem **Ver colaboradores**? → R: Não, só **Entendi**, como nos frames da página da spec (DEC-033 q5, Bee, 2026-12-09). A DOC-066 b8, de Eduardo Kipper, ainda diz que todo bloqueio por usuários vinculados tem **Ver colaboradores**; o ajuste dela é pedido a ele.

### Sessão 2026-12-10

- P: O que a confirmação mostra quando a consulta prévia falha, estado sem frame? → R: O padrão do estado indisponível (PROP, SET, CARG e VINC 10.05), com **Tentar novamente** e **Fechar**, sem permitir confirmar a ação (DEC-083 q1, Bee, 2026-12-10).
- P: O título do CARG 10.05 fica "Não foi possível salvar", como no frame? → R: Não. Passa a "Não foi possível inativar agora", igual ao PROP 10.05 e ao SET 10.05 (DEC-083 q2, Bee, 2026-12-10).
- P: A confirmação da inativação do cargo mostra quantos cargos logo abaixo passam ao cargo superior (CARG 10.01 e CARG 10.02)? → R: Sim, no FR-024 (DEC-083 q3, Bee, 2026-12-10).
- P: O bloqueio da inativação do setor tem a ação **Abrir Vínculos → Propriedades** (SET 10.03)? → R: Sim, no FR-019, porque é o caminho que desfaz o bloqueio do setor (DEC-083 q4, Bee, 2026-12-10).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Inativar ou retirar o vínculo com os bloqueios corretos (Prioridade: P1)

Quem gerencia a estrutura organizacional inativa uma propriedade, um setor ou um cargo, ou retira um setor do tipo de propriedade ou um cargo da lista do setor. O sistema recusa a operação somente quando há o impedimento decidido para ela e, ao recusar, informa as contagens que bloqueiam e, à parte, o que seria cancelado ou reorganizado. Hoje o serviço de Estrutura Organizacional ainda não bloqueia a inativação da propriedade por convites, conta usuários, convites e responsabilidades do setor como zero e informa o cargo sempre sem uso, de modo que a regra decidida não vale na prática.

**Por que esta prioridade**: sem isso o sistema permite inativar ou retirar com pessoas vinculadas, ou bloqueia por motivos que o Tech Lead já retirou. É a regra central da entrega.

**Teste independente**: pode ser testada com o Serviço de Usuários real (ou os mocks do contrato) executando cada uma das seis operações, com e sem impedimento, e conferindo código, `details` e o registro inalterado. Entrega a regra de bloqueio correta mesmo sem o cancelamento dos convites.

**Cenários de aceite**:

1. **Dado** uma propriedade com usuários de vínculo ativo, **quando** a inativação é pedida, **então** o sistema recusa com `PROPERTY_HAS_LINKED_USERS`, informa em `details` os usuários que bloqueiam e, em `details.effects.pendingInvitationsCount`, os convites que seriam cancelados, e nada é alterado.
2. **Dado** um setor vinculado a algum tipo de propriedade, **quando** a inativação é pedida, **então** o sistema recusa com `SECTOR_HAS_LINKED_USERS`, detalhando por tipo de propriedade, e informa em `details.effects` os convites que seriam cancelados e quantos cargos sairiam da lista do setor; usuários, convites, responsabilidades e cargos do setor não bloqueiam.
3. **Dado** um cargo com ocupantes ativos, **quando** a inativação é pedida, **então** o sistema recusa com `JOB_TITLE_HAS_LINKED_USERS`; cargos inferiores e convites não bloqueiam.
4. **Dado** um cargo que consta da lista de algum setor ou tem ocupantes, **quando** a exclusão é pedida, **então** o sistema recusa com `JOB_TITLE_IN_USE`.
5. **Dado** um tipo de propriedade cujo setor retirado tem usuários ativos em alguma propriedade do tipo, **quando** a lista de setores do tipo é substituída, **então** o sistema recusa com `SECTOR_HAS_LINKED_USERS` e identifica as propriedades que impediram.
6. **Dado** um cargo retirado da lista de um setor com ocupantes ativos do cargo nesse setor, **quando** a lista de cargos do setor é substituída, **então** o sistema recusa com `JOB_TITLE_HAS_LINKED_USERS` (`RN-ORG-203`).
7. **Dado** qualquer uma das operações sem impedimento, **quando** ela é pedida, **então** é concluída.
8. **Dado** qualquer recusa, **quando** a resposta é devolvida, **então** as contagens com valor zero aparecem.
9. **Dado** que o Serviço de Usuários não responde, **quando** qualquer das seis operações é pedida, **então** o sistema recusa com 503 `SERVICE_UNAVAILABLE` e nada é aplicado; a substituição da lista de setores do tipo ou de cargos do setor que só acrescenta itens não depende do Serviço de Usuários e é concluída, como o contrato já prevê.

---

### História de usuário 2 - Cancelar os convites pendentes afetados (Prioridade: P1)

Ao concluir uma inativação ou retirada sem impedimentos, os convites pendentes afetados passam à situação cancelado, com o motivo e a operação de origem registrados, para que o aviso a quem enviou cada convite, da SPEC-040, use esses dados depois (DEC-048 q1 e DEC-060).

**Por que esta prioridade**: sem o cancelamento, convites ficam apontando para propriedade, setor ou cargo inativo ou retirado, e não fica registrado por que o convite deixou de valer.

**Teste independente**: pode ser testada inativando uma propriedade sem usuários ativos e com convites pendentes, e conferindo a situação dos convites, e o registro de motivo e origem.

**Cenários de aceite**:

1. **Dado** uma propriedade sem usuários ativos e com convites pendentes, **quando** é inativada, **então** os convites passam a cancelado, com o motivo e a origem registrados.
2. **Dado** um setor ou um cargo inativado, ou um setor retirado do tipo, ou um cargo retirado da lista do setor, sem impedimentos e com convites pendentes (`invited` ou `invitation_expired`), **quando** a operação é concluída, **então** os convites afetados são cancelados.
3. **Dado** convites já cancelados ou de usuários em outras situações, **quando** a operação é concluída, **então** eles não são alterados nem contados.
4. **Dado** um cancelamento em lote, **quando** ele é concluído, **então** o sistema devolve a quantidade cancelada e registra, em cada convite, o motivo e a operação de Estrutura Organizacional que o originou.
5. **Dado** uma operação que cancela convites, **quando** ela falha ou é recusada, **então** nenhum convite é cancelado, salvo a exceção da gravação final da estrutura (Esclarecimentos, sessão 2026-12-08).

---

### História de usuário 3 - Efeitos que não bloqueiam: lista do setor e herança do cargo superior (Prioridade: P2)

Inativar um setor retira todos os cargos da lista dele, sem inativá-los nem alterá-los nos demais setores. Inativar ou excluir um cargo faz cada cargo diretamente abaixo herdar o cargo superior do cargo removido, ou passar ao topo quando o removido estava no topo.

**Por que esta prioridade**: são efeitos já decididos que o serviço ainda não aplica; não impedem o uso, mas deixam a estrutura inconsistente.

**Teste independente**: pode ser testada com um setor com cargos na lista e um cargo com cargos inferiores, sem outros impedimentos.

**Cenários de aceite**:

1. **Dado** um setor com cargos na lista e sem impedimento, **quando** é inativado, **então** a lista de cargos do setor fica vazia e cada cargo continua ativo e nas listas dos demais setores.
2. **Dado** um cargo com cargos inferiores ativos, **quando** é inativado ou excluído, **então** a operação é concluída sem `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, e cada cargo diretamente abaixo passa a ter como superior o cargo superior do removido.
3. **Dado** um cargo no topo da árvore, **quando** é inativado ou excluído, **então** os cargos diretamente abaixo passam ao topo.
4. **Dado** a inativação de um setor, **quando** ela é concluída, **então** a resposta não devolve `activeResponsibilitiesCount`.
5. **Dado** um setor inativado que perde a lista de cargos, **quando** a inativação é concluída, **então** o item de vínculos é gravado no histórico do setor e no de cada cargo retirado; **dado** um cargo inativado ou excluído com cargos diretamente abaixo, **quando** a operação é concluída, **então** cada cargo religado ganha o item de vínculos no próprio histórico (FR-025; veio da SPEC-012 pela DEC-122 q1).

---

### História de usuário 4 - A pessoa vê o aviso de convites a cancelar e o detalhe dos bloqueios (Prioridade: P2)

Antes de confirmar, a pessoa vê no aplicativo quantos convites pendentes serão cancelados, pela consulta prévia (FR-017), e, depois de concluir, quantos foram cancelados. Ao ser bloqueada, vê o motivo com as contagens que bloqueiam, separadas do que seria cancelado, e a ação que leva ao que resolve o bloqueio. Inclui a especificação de UX/UI, os textos e os frames, e a exibição da quantidade de convites nas cinco confirmações (DEC-048 q2) e nas conclusões (DEC-061 q2) do aplicativo.

**Por que esta prioridade**: o bloqueio e o cancelamento só são aceitáveis para a pessoa se ela entender o que vai acontecer antes de confirmar. Depende das histórias 1 e 2 para valer contra a API real.

**Teste independente**: no aplicativo, abrindo cada uma das cinco confirmações com a consulta prévia (real ou o mock do contrato, ADR-021) e conferindo a quantidade mostrada; nas especificações, nas mensagens e nos frames, com os critérios de validação de cada caso novo.

**Cenários de aceite**:

1. **Dado** a confirmação de inativação de propriedade, setor ou cargo, de retirada de setor do tipo ou de retirada de cargo da lista do setor, **quando** há convites pendentes a cancelar, **então** o aplicativo informa a quantidade, obtida da consulta prévia, e que eles serão cancelados, sem dizer que quem enviou será avisado (DEC-048 q1 e q2, DEC-060; PROP 10.01, SET 10.01, CARG 10.01, VINC 10.01 e VINC 10.04); sem convites, essa linha não aparece (PROP 10.02, SET 10.02, CARG 10.02, VINC 10.02 e VINC 10.05).
2. **Dado** o bloqueio da inativação da propriedade, **quando** ele é exibido, **então** mostra os usuários em "O que impede" e, separados, os convites que seriam cancelados, com **Ver colaboradores** e **Entendi** (PROP 10.03).
3. **Dado** o bloqueio da inativação do setor, **quando** ele é exibido, **então** a pessoa vê os tipos de propriedade que bloquearam, a ação **Ver colaboradores**, que abre a busca de usuários filtrada pelo setor (DOC-066 a14 e b6), e a ação **Abrir Vínculos → Propriedades** (DEC-083 q4; SET 10.03).
4. **Dado** a retirada de setor do tipo bloqueada, **quando** o bloqueio é exibido, **então** lista as propriedades que impediram a retirada, com as pessoas ativas de cada uma, não cita convites como impedimento e oferece só **Entendi** (VINC 10.03; DEC-033 q5); a retirada de cargo da lista do setor bloqueada lista os cargos com pessoas ativas no setor, também só com **Entendi** (VINC 10.06).
5. **Dado** qualquer texto de bloqueio ou retirada, **quando** revisado, **então** nenhum cita convites, responsabilidades ou cargos ativos como impedimento.
6. **Dado** a confirmação da inativação de um setor com cargos na lista, **quando** ela é exibida, **então** informa que os cargos saem da lista do setor e continuam ativos nos demais (decisão de Eduardo Kipper em 2026-12-07; SET 10.01 e SET 10.02).
7. **Dado** qualquer uma das cinco ações concluída com convites cancelados, **quando** a pessoa volta ao detalhe, **então** o aviso de sucesso informa quantos convites pendentes foram cancelados (DEC-061 q2; PROP 10.04, SET 10.04, CARG 10.04 e VINC 10.07, este para as duas listas de Vínculos); sem convites cancelados, vale o aviso de sucesso das specs das telas.
8. **Dado** que o Serviço de Usuários não responde, **quando** a pessoa confirma qualquer das cinco ações, **então** a tela informa que nada foi alterado e nenhum convite foi cancelado, com **Tentar novamente** e **Fechar** (PROP 10.05, SET 10.05, CARG 10.05 e VINC 10.08); na inativação, o título é "Não foi possível inativar agora", também no CARG 10.05 (DEC-083 q2).
9. **Dado** a abertura de qualquer das cinco confirmações, **quando** a consulta prévia falha, **então** a confirmação não é oferecida e a tela segue o padrão do estado indisponível (10.05), com **Tentar novamente** e **Fechar** (DEC-083 q1).

#### Dependências entre specs

Specs sem merge na `dev` que este `spec.md` declara como base das telas (Premissas: as telas de inativação e de retirada são delas, e esta spec ajusta a elas os bloqueios, o erro 503 e os avisos de sucesso):

- SPEC-005 — Propriedades: a confirmação, o bloqueio e o detalhe da inativação de propriedade (PROP 10.01 a PROP 10.05) (confirmar na trilha de specs).
- SPEC-006 — Setores: a confirmação, o bloqueio e o detalhe da inativação de setor (SET 10.01 a SET 10.05) (confirmar na trilha de specs).
- SPEC-007 — Cargos: a confirmação, o bloqueio e o detalhe da inativação de cargo (CARG 10.01 a CARG 10.05) (confirmar na trilha de specs).
- SPEC-008 — Vínculos: as listas de setores do tipo e de cargos do setor, com a confirmação, o bloqueio e o salvamento (VINC 10.01 a VINC 10.08) (confirmar na trilha de specs).

#### Telas e estados

Frames da página [SPEC 010 — BLOQUEIOS E CANCELAMENTO DE CONVITES](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6271), seção Mobile, do arquivo WIREFRAME (Figma `3MlgOKlfzupVt9GX9dqxdw`), no lugar dos PROP, SET e CARG 03.x e dos VINC 12.1 e 14 da página REVIEW TELAS, que não é mais usada. Os frames trazem os textos e os estados de cada tela; as propriedades visuais ficam no Figma e no Design System. A página desenha só os estados que esta spec acrescenta; os demais estados das mesmas telas (carregamento, sem permissão, erro genérico) estão nas páginas das SPEC-005 a SPEC-008.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Inativar propriedade | [PROP 10.01 · Confirmação com convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6292), [PROP 10.02 · Confirmação sem convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6320), [PROP 10.03 · Bloqueio por usuários](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6344), [PROP 10.04 · Concluída com convites cancelados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6361), [PROP 10.05 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6423) | Confirmação (com e sem convites a cancelar), erro (bloqueio com "O que impede" e, à parte, os convites que seriam cancelados), sucesso (com a quantidade cancelada), indisponível (503) | SPEC-005 (confirmar na trilha) |
| Inativar setor | [SET 10.01 · Confirmação com convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6442), [SET 10.02 · Confirmação sem convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6474), [SET 10.03 · Bloqueio por tipo de propriedade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6511), [SET 10.04 · Concluída com convites cancelados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6540), [SET 10.05 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6602) | Confirmação (com e sem convites a cancelar, com a saída dos cargos da lista), erro (bloqueio por tipo de propriedade), sucesso (com a quantidade cancelada), indisponível (503) | SPEC-006 (confirmar na trilha) |
| Inativar cargo | [CARG 10.01 · Confirmação com convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6621), [CARG 10.02 · Confirmação sem convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6653), [CARG 10.03 · Bloqueio por ocupantes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6681), [CARG 10.04 · Concluída com convites cancelados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6702), [CARG 10.05 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6764) | Confirmação (com e sem convites a cancelar), erro (bloqueio por ocupantes, com as contagens zero do que não impede), sucesso (com a quantidade cancelada), indisponível (503) | SPEC-007 (confirmar na trilha) |
| Vínculos: setores do tipo e cargos do setor | [VINC 10.01 · Setores do tipo, alcance com convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6783), [VINC 10.02 · Setores do tipo, alcance sem convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6811), [VINC 10.03 · Setores do tipo, retirada bloqueada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6823), [VINC 10.04 · Cargos do setor, confirmar retirada com convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6860), [VINC 10.05 · Cargos do setor, confirmar retirada sem convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6884), [VINC 10.06 · Cargos do setor, retirada bloqueada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6896), [VINC 10.07 · Salvo com convites cancelados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6910), [VINC 10.08 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6972) | Confirmação (com e sem convites a cancelar), erro (bloqueio com a lista das propriedades ou dos cargos, só com **Entendi**), sucesso (com a quantidade cancelada), indisponível (503) | SPEC-008 (confirmar na trilha) |

Os estados offline e vazio não se aplicam a essas telas, porque a operação exige conexão e a confirmação só abre com o registro carregado.

> **Fora desta spec:** o NOTIF 10.01 (aviso a quem enviou o convite cancelado, proposta) é da SPEC-040 (DEC-060) e não é implementado aqui.
>
> **Decididos na DEC-083 (2026-12-10):** os cargos logo abaixo que passam ao cargo superior, no CARG 10.01 e no CARG 10.02, entram no FR-024 (q3); a ação **Abrir Vínculos → Propriedades** do SET 10.03 entra no FR-019 (q4); a falha da consulta prévia, sem frame, segue o padrão do 10.05 (q1, FR-018); e o título do CARG 10.05 passa a "Não foi possível inativar agora" (q2, FR-018). O frame do CARG 10.05 já traz o título decidido (2026-12-10).

---

### Casos de borda

- Convites pendentes nas propriedades do tipo que não têm usuários ativos: o total em `details.effects.pendingInvitationsCount` da retirada de setor do tipo e de cargo do setor inclui todos os convites que seriam cancelados, inclusive os que não aparecem na lista de bloqueios.
- Propriedade, setor ou cargo desconhecido pelo Serviço de Usuários: as contagens devolvem zero, e não erro.
- Convite que expira ou é cancelado pelo remetente entre a confirmação e a conclusão: o cancelamento em lote conta só os que ainda estavam pendentes.
- Falha no cancelamento em lote: a operação é recusada com 503 e a estrutura fica sem alteração. Estrutura não gravada depois do cancelamento, por falha na gravação final ou na confirmação do Serviço de Usuários: os convites ficam cancelados, e o caso fica registrado para correção manual (Esclarecimentos, sessão 2026-12-08).
- Transferências pendentes não impedem a inativação (`RN-ORG-137`).
- Retirada de um cargo da lista do setor sem ocupantes ativos, só com convites: não bloqueia e cancela os convites.
- A mesma operação repetida depois de concluída: não cancela de novo.
- Quantidade da consulta prévia diferente da cancelada na conclusão, porque um convite expirou, foi aceito ou foi cancelado entre as duas: vale o cancelamento da conclusão, e o aviso de sucesso mostra a quantidade de fato cancelada (DEC-061 q2).

## Requisitos *(obrigatório)*

### Requisitos funcionais

Estrutura Organizacional

- **FR-001**: O sistema DEVE recusar `inactivateProperty` com os usuários de vínculo ativo da propriedade (`PROPERTY_HAS_LINKED_USERS`, `RN-ORG-13`), sem tratar convites como impedimento.
- **FR-002**: O sistema DEVE recusar `inactivateSector` somente quando o setor estiver vinculado a algum tipo de propriedade (`SECTOR_HAS_LINKED_USERS`), detalhando por tipo de propriedade; usuários, convites, responsabilidades e cargos do setor NÃO DEVEM bloquear.
- **FR-003**: O sistema DEVE recusar `inactivateJobTitle` com ocupantes ativos (`JOB_TITLE_HAS_LINKED_USERS`, `RN-ORG-84`) e `deleteJobTitle` com o cargo em lista de algum setor ou com ocupantes (`JOB_TITLE_IN_USE`).
- **FR-004**: O sistema DEVE recusar `replacePropertyTypeSectors` quando o setor retirado tem usuários ativos em alguma propriedade do tipo (`SECTOR_HAS_LINKED_USERS`) e `replaceSectorJobTitles` quando o cargo retirado tem ocupantes ativos no setor (`JOB_TITLE_HAS_LINKED_USERS`, `RN-ORG-203`).
- **FR-005**: Toda recusa DEVE devolver as contagens que bloqueiam e, à parte, em `details.effects`, o que seria cancelado ou reorganizado; as contagens com valor zero DEVEM aparecer.
- **FR-006**: Toda recusa DEVE deixar o registro sem alteração, e as operações de propriedade, setor e listas de vínculo DEVEM manter o controle otimista por `If-Match` do contrato.
- **FR-007**: As operações DEVEM obter as contagens de usuários, convites e ocupantes do Serviço de Usuários; nenhum valor pode ser fixo em zero ou "sem uso". Com o Serviço de Usuários indisponível, DEVEM recusar com 503 `SERVICE_UNAVAILABLE`, sem aplicar nada, exceto a substituição de lista que só acrescenta itens, que não depende dele.
- **FR-008**: `inactivateSector`, ao concluir, DEVE retirar todos os cargos da lista do setor, sem inativá-los nem alterá-los nos demais setores, e NÃO DEVE devolver `activeResponsibilitiesCount`. A recusa de `inactivateSector` e a consulta prévia (FR-017) DEVEM informar, à parte, quantos cargos sairiam da lista do setor.
- **FR-009**: `inactivateJobTitle` e `deleteJobTitle` DEVEM fazer cada cargo diretamente abaixo herdar o cargo superior do cargo removido, ou passar ao topo; a recusa `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` DEVE deixar de existir.

Usuários

- **FR-010**: O Serviço de Usuários DEVE devolver `pendingInvitationsCount` em cada item de `countPropertyUserLinks`, contando os usuários em `invited` ou `invitation_expired` cujo vínculo do convite está na propriedade; não conta `invitation_cancelled`, `active` nem convites em `collaboratorsCount`; propriedade sem convites ou desconhecida devolve 0.
- **FR-011**: O Serviço de Usuários DEVE contar os ocupantes ativos e os convites pendentes por cargo e por par setor e cargo, no mesmo critério de `countPropertyUserLinks` e `countSectorUserLinks`.
- **FR-012**: O Serviço de Usuários DEVE cancelar de uma vez os convites pendentes no alcance de cada operação: de uma propriedade (inativar propriedade); de um setor, em todas as propriedades (inativar setor); de um cargo, em todos os setores (inativar cargo); de um setor nas propriedades de um tipo (retirar setor do tipo); e de um cargo em um setor (retirar cargo da lista do setor). DEVE devolver a quantidade cancelada e registrar em cada convite o motivo e a operação de Estrutura Organizacional de origem, para a auditoria e para o aviso a quem enviou, da SPEC-040 (DEC-048 q1 e DEC-060).
- **FR-013**: As operações de contagem e de cancelamento em lote DEVEM ser internas, de uso exclusivo de Estrutura Organizacional, autenticadas entre serviços conforme o ADR-031, e as de contagem DEVEM ser somente leitura.
- **FR-014**: Quando uma operação de Estrutura Organizacional é concluída, o sistema DEVE cancelar os convites pendentes afetados (FR-012).
- **FR-015**: O cancelamento NÃO DEVE ocorrer quando a operação é recusada.

Contrato e documentação

- **FR-016**: O contrato de Usuários DEVE ganhar as operações de FR-011 e FR-012, cada uma com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`, permissão, respostas, erros e exemplos, e passar na validação OpenAPI; as seis operações do contrato de Estrutura Organizacional DEVEM citar essas operações no lugar da pendência de dependência.
- **FR-017**: O sistema DEVE oferecer ao aplicativo uma consulta prévia de impacto, só leitura, para a inativação de propriedade, setor e cargo e para a retirada de setor do tipo e de cargo da lista do setor, que devolve o que bloquearia, os convites pendentes que seriam cancelados e o que seria reorganizado (cargos inferiores que mudam de superior; cargos que sairiam da lista do setor), com as mesmas contagens da recusa (DOC-066 c5). A operação DEVE entrar no contrato de Estrutura Organizacional, no lugar da pendência de consulta prévia.

UX/UI

- **FR-018**: Cada ação que cancela convites (inativar propriedade, setor e cargo; retirar setor do tipo; retirar cargo da lista do setor) tem a confirmação com a quantidade de convites a cancelar (PROP 10.01, SET 10.01, CARG 10.01, VINC 10.01 e VINC 10.04) e sem ela (PROP 10.02, SET 10.02, CARG 10.02, VINC 10.02 e VINC 10.05) e, depois de concluída, o aviso com a quantidade de convites cancelados (PROP 10.04, SET 10.04, CARG 10.04 e VINC 10.07). A confirmação da retirada de cargo da lista do setor é a do VINC 10.04 e do VINC 10.05. Quando a consulta prévia falha, a confirmação NÃO DEVE ser oferecida, e a tela DEVE seguir o padrão do estado indisponível (10.05), com **Tentar novamente** e **Fechar** (DEC-083 q1). O estado indisponível da inativação DEVE ter o título "Não foi possível inativar agora" na propriedade, no setor e no cargo (PROP 10.05, SET 10.05 e CARG 10.05; DEC-083 q2). Até o aviso da SPEC-040 existir, nenhum texto DEVE dizer que quem enviou o convite será avisado (DEC-048 q1 e DEC-060).
- **FR-019**: Na recusa da inativação do setor, a pessoa DEVE ver os tipos de propriedade que bloquearam, em "O que impede", a ação **Ver colaboradores**, que abre a busca de usuários filtrada pelo setor (DOC-066 a11, a14 e b6), e a ação **Abrir Vínculos → Propriedades**, que leva à retirada do setor dos tipos de propriedade (DEC-083 q4; SET 10.03).
- **FR-020**: Os bloqueios PROP 10.03, SET 10.03 e CARG 10.03 têm o título "Não é possível inativar" e separam "O que impede" do que seria cancelado ou reorganizado, com as contagens zero; PROP 10.03 e CARG 10.03 têm a ação **Ver colaboradores**; SET 10.03 não cita cargos ativos como motivo. VINC 10.03 lista as propriedades que impediram a retirada do setor do tipo, e VINC 10.06 os cargos com pessoas ativas no setor; os dois não citam convites como impedimento e têm só **Entendi** (DEC-033 q5).
- **FR-021**: As Mensagens de Estrutura Organizacional e de Vínculos DEVEM ser revistas (seções 4.4, 4.5, 5.2 e 6.2 das primeiras e 5.1 das segundas), de modo que nenhum texto de bloqueio ou retirada cite convites como impedimento, e os textos propostos em 2026-11-07 DEVEM ser validados.
- **FR-022**: O estado de cada tela da tabela "Telas e estados" DEVE estar descrito nas especificações de UX/UI, com os critérios de validação dos casos novos.

Aplicativo

- **FR-023**: *(retirado: o aviso a quem enviou o convite cancelado vai para a SPEC-040, DEC-048 q1 e DEC-060.)*
- **FR-024**: O aplicativo DEVE mostrar, nas cinco confirmações (inativar propriedade, setor e cargo; retirar setor do tipo; retirar cargo da lista do setor), a quantidade de convites pendentes que serão cancelados, obtida da consulta prévia (FR-017), nos estados definidos pela UX/UI (FR-018) (DEC-048 q2), e, no aviso de sucesso de cada uma, a quantidade de convites de fato cancelados, que volta na resposta da própria operação concluída, e não na consulta prévia (DEC-061 q2; PROP 10.04, SET 10.04, CARG 10.04 e VINC 10.07). Na confirmação da inativação do cargo, o aplicativo DEVE mostrar também quantos cargos logo abaixo passam a responder ao cargo superior, obtidos da consulta prévia (DEC-083 q3; CARG 10.01 e CARG 10.02).
- **FR-025**: Os efeitos de FR-008 e FR-009 DEVEM gravar o item de vínculos no histórico da SPEC-012, com a origem do efeito: no histórico do setor inativado e no de cada cargo retirado da lista dele, e no histórico de cada cargo religado ao superior do removido ou ao topo. A gravação faz parte da operação: se ela falhar, nada é aplicado e nenhum convite é cancelado. (Veio do FR-013 da SPEC-012 pela DEC-122 q1.)

### Entidades principais

- **Convite pendente**: usuário em `invited` ou `invitation_expired`, com o vínculo indicado no convite (propriedade, setor, cargo), o remetente e, depois de cancelado, o motivo e a operação de Estrutura Organizacional de origem.
- **Impedimento**: situação que recusa a operação: usuários com vínculo ativo, ocupantes ativos, vínculo do setor com tipo de propriedade, cargo em lista de setor.
- **Efeito**: o que a operação concluída faz sem bloquear: convites cancelados, cargos retirados da lista do setor, cargos inferiores que mudam de superior; informado à parte em `details.effects` na recusa e na consulta prévia. Na operação concluída, a quantidade de convites de fato cancelados volta na resposta da própria operação (DEC-061 q2).

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Em 100% das tentativas com um dos impedimentos da lista, a operação é recusada sem nenhuma alteração gravada, com as contagens corretas (inclusive as de valor zero).
- **SC-002**: Em 100% das operações concluídas, nenhum convite pendente do alcance da operação permanece pendente, e cada convite cancelado tem o motivo e a origem registrados.
- **SC-003**: Cada cenário de aceite das histórias 1 a 3 e os cenários 1 a 4 e 6 a 9 da história 4, no aplicativo, tem ao menos um teste automatizado, e cada impedimento e cada efeito de cada uma das seis operações tem teste de contrato.
- **SC-004**: Nenhum texto de bloqueio ou de retirada nas Mensagens cita convites, responsabilidades ou cargos ativos como impedimento.
- **SC-005**: Em validação com a UX/UI, a pessoa que abre qualquer das confirmações consegue dizer, antes de confirmar, quantos convites serão cancelados.
- **SC-006**: Com o Serviço de Usuários indisponível, 100% das tentativas das seis operações terminam em 503, sem efeito, exceto a substituição de lista que só acrescenta itens.

## Premissas

- Os convites pendentes são os usuários em `invited` ou `invitation_expired`, como em FEAT-USER-012, `inviteUser` e `listInvitations`.
- A TASK-DOC-066, a TASK-USER-003, a TASK-USER-005, a TASK-USER-012 e a TASK-ORG-057 estão concluídas, e o contrato de Estrutura Organizacional já traz os impedimentos e `details.effects`.
- A autenticação das chamadas internas entre serviços segue o ADR-031, que cobre a pendência da TASK-DOC-086 sobre como Estrutura Organizacional se autentica no Serviço de Usuários.
- O cancelamento dos convites e a alteração da estrutura são vistos por quem chama como uma operação só: a operação só é concluída depois de o cancelamento ser confirmado, com a exceção rara da gravação final da estrutura (Esclarecimentos, sessão 2026-12-08); o desenho é do plano.
- As telas, os fluxos e o layout são decididos pela UX/UI. Os bloqueios conferidos na TASK-UX-022 em 2026-10-30 (PROP 03.2, SET 03.2, CARG 03.2 e VINC 12.1) estão redesenhados na página da spec (PROP 10.03, SET 10.03, CARG 10.03 e VINC 10.03), já com o que esta spec pedia alterar neles.
- O destino de **Ver colaboradores** está decidido (DOC-066 a13 a a15 e b8), e a implementação dele no aplicativo fica com as specs das telas.
- O aviso a quem enviou o convite cancelado é da SPEC-040, que entra depois da SPEC-028 (DEC-048 q1 e DEC-060); esta spec só deixa gravados o motivo e a origem de cada cancelamento.
- As telas de inativação e de retirada no aplicativo são das specs SPEC-005 (Propriedades), SPEC-006 (Setores), SPEC-007 (Cargos) e SPEC-008 (Vínculos), ainda em PR, que substituem as Tasks TASK-ORG-031, TASK-ORG-038, TASK-ORG-043, TASK-ORG-046 e TASK-ORG-047 e dependem desta entrega no backend. A exibição dos convites a cancelar nas cinco confirmações (DEC-048 q2) e dos convites cancelados nas conclusões (DEC-061 q2) é desta spec. A quantidade de cargos que saem da lista na confirmação do setor também é exigida pela SPEC-006 (FR-013), contada pela lista do detalhe; aqui ela vem da consulta prévia.
- Esta spec confere e ajusta aos frames 10.x os bloqueios, o erro 503 e os avisos de sucesso que as SPEC-005 a SPEC-008 entregarem nas mesmas telas.
- A conciliação das regras `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-62` a `RN-ORG-64`, `RN-ORG-100` e `RN-ORG-101` com a TASK-DOC-066 é da TASK-DOC-052.

## Dúvidas em aberto

As dúvidas de 2026-11-23 foram resolvidas na sessão de esclarecimento de 2026-12-07. Os pontos da passada dos frames de 2026-12-09 foram resolvidos na DEC-083 (sessão de esclarecimento de 2026-12-10). Não há dúvida em aberto.
