# Especificação da funcionalidade: Bloqueios de inativação e cancelamento de convites

**Branch da spec**: `docs/SPEC-010-bloqueios-de-inativacao`

**Tarefa no Suricato**: SPEC-010 — Bloqueios de inativação e cancelamento de convites

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Bloqueios de inativação e cancelamento de convites. Use como base as Tasks TASK-ORG-060, TASK-USER-009, TASK-DOC-086, TASK-UX-022 (docs/09-tasks/), a referência FEAT-ORG-001, 003, 005 e 008; FEAT-USER-012 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec descreve só o que falta. O comportamento já decidido e entregue fica nos documentos abaixo e não é copiado aqui.

- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md), [FEAT-ORG-003 — Cadastro e manutenção de setores](../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md), [FEAT-ORG-005 — Catálogo de cargos](../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) e [FEAT-ORG-008 — Vínculos](../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md), nas versões da TASK-DOC-066.
- [FEAT-USER-012 — Convite de funcionário](../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md), para a definição de convite pendente (`invited` e `invitation_expired`) e de convite cancelado (`invitation_cancelled`).
- Regras de negócio de Estrutura Organizacional: `RN-ORG-13`, `RN-ORG-84`, `RN-ORG-137` e `RN-ORG-203`. As `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-62` a `RN-ORG-64`, `RN-ORG-100` e `RN-ORG-101` ainda tratam convites e responsabilidades como impedimento; esta spec segue a TASK-DOC-066, e a conciliação das regras é da TASK-DOC-052.
- Decisões da [TASK-DOC-066](../../docs/09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), concluída: a lista fechada de impedimentos, os códigos de erro, `details.effects`, as contagens com valor zero sempre presentes, o 503 com o Serviço de Usuários indisponível, a herança do cargo superior e a retirada automática dos cargos do setor inativado.
- Decisões da aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): DOC-066, com os mesmos bloqueios, a consulta prévia de impacto (c5) e o destino de **Ver colaboradores** (a13 a a15 e b8); DEC-031 q4 e DEC-033 q4, que tiram dos textos de bloqueio a promessa de aviso a quem convidou enquanto o aviso não existir; e DEC-048, pendente (ver "Dúvidas em aberto").
- [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `inactivateProperty`, `inactivateSector`, `inactivateJobTitle`, `deleteJobTitle`, `replacePropertyTypeSectors` e `replaceSectorJobTitles`, já com a versão da TASK-DOC-066 (`AJUSTE_APROVADO`).
- [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações `cancelInvitation`, `countPropertyUserLinks` (`AJUSTE_APROVADO`, ainda sem `pendingInvitationsCount` no `users-api`) e `countSectorUserLinks` (já conta os convites pendentes, TASK-USER-012).
- [ADR-017](../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), [ADR-026](../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), [ADR-030](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) e [ADR-031 — Autenticação entre serviços e rotas internas](../../docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md).
- [Mensagens de Estrutura Organizacional](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md) e [Mensagens de Vínculos](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md), com os textos propostos em 2026-11-07 ainda por validar; [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e [Especificação de UX/UI — Vínculos](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md).

### O que já está entregue e fica fora desta spec

- A lista de impedimentos, os códigos e os `details` no contrato de Estrutura Organizacional.
- A contagem de convites pendentes por setor e propriedade em `countSectorUserLinks` (TASK-USER-012) e a consulta de vínculos e `collaboratorsCount` (TASK-USER-003).
- O envio, o reenvio, o cancelamento individual e a expiração de convites (TASK-USER-005).
- A árvore de cargos (TASK-ORG-057); a recusa `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, que ela entregou, sai do serviço nesta entrega.

## Esclarecimentos

### Sessão 2026-12-07

- P: Como a tela obtém, antes da confirmação, a quantidade de convites pendentes a cancelar? → R: Por uma consulta prévia de impacto, só leitura, para a inativação e a retirada de vínculo, que devolve o que bloqueia, os convites a cancelar e os cargos a reorganizar (DOC-066 c5, Eduardo Kipper, 2026-11-06). O desenho da operação fica no `plan.md`; se o aplicativo passa a mostrar o número nesta entrega depende da DEC-048 q2.
- P: O 409 de `inactivateSector` e a confirmação informam quantos cargos sairiam da lista do setor? → R: Sim, nos dois: à parte, em `details.effects` da recusa, e na consulta prévia. Decisão de Eduardo Kipper em 2026-12-07.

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
9. **Dado** que o Serviço de Usuários não responde, **quando** qualquer das seis operações é pedida, **então** o sistema recusa com 503 `SERVICE_UNAVAILABLE` e nada é aplicado.

---

### História de usuário 2 - Cancelar os convites pendentes afetados e avisar quem os enviou (Prioridade: P1)

Ao concluir uma inativação ou retirada sem impedimentos, os convites pendentes afetados passam à situação cancelado, com o motivo e a operação de origem registrados, e quem enviou cada convite é notificado no aplicativo, com o motivo.

**Por que esta prioridade**: sem o cancelamento, convites ficam apontando para propriedade, setor ou cargo inativo ou retirado, e quem convidou não sabe que o convite deixou de valer.

**Teste independente**: pode ser testada inativando uma propriedade sem usuários ativos e com convites pendentes, e conferindo a situação dos convites, o registro de motivo e origem e a notificação de cada remetente.

**Cenários de aceite**:

1. **Dado** uma propriedade sem usuários ativos e com convites pendentes, **quando** é inativada, **então** os convites passam a cancelado e cada remetente é notificado.
2. **Dado** um setor ou um cargo inativado, ou um setor retirado do tipo, ou um cargo retirado da lista do setor, sem impedimentos e com convites pendentes (`invited` ou `invitation_expired`), **quando** a operação é concluída, **então** os convites afetados são cancelados e notificados.
3. **Dado** convites já cancelados ou de usuários em outras situações, **quando** a operação é concluída, **então** eles não são alterados nem contados.
4. **Dado** um cancelamento em lote, **quando** ele é concluído, **então** o sistema devolve a quantidade cancelada e registra, em cada convite, o motivo e a operação de Estrutura Organizacional que o originou.
5. **Dado** uma operação que cancela convites, **quando** ela falha ou é recusada, **então** nenhum convite é cancelado nem notificado.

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

---

### História de usuário 4 - A pessoa vê o aviso de convites a cancelar e o detalhe dos bloqueios (Prioridade: P2)

Antes de confirmar, a pessoa vê quantos convites pendentes serão cancelados e que quem enviou cada um será notificado. Ao ser bloqueada, vê o motivo com as contagens que bloqueiam, separadas do que seria cancelado, e a ação que leva ao que resolve o bloqueio. É a parte de UX/UI da entrega: especificação, textos e frames.

**Por que esta prioridade**: o bloqueio e o cancelamento só são aceitáveis para a pessoa se ela entender o que vai acontecer antes de confirmar. Depende das histórias 1 e 2 para valer contra a API real.

**Teste independente**: pode ser verificada nas especificações, nas mensagens e nos frames, com os critérios de validação de cada caso novo.

**Cenários de aceite**:

1. **Dado** a confirmação de inativação de propriedade, setor ou cargo, de retirada de setor do tipo ou de retirada de cargo da lista do setor, **quando** há convites pendentes a cancelar, **então** a tela informa a quantidade, que eles serão cancelados e que quem enviou cada um será notificado no aplicativo.
2. **Dado** o bloqueio da inativação da propriedade, **quando** ele é exibido, **então** mostra os usuários e, separados, os convites que seriam cancelados.
3. **Dado** o bloqueio da inativação do setor, **quando** ele é exibido, **então** a pessoa vê os tipos de propriedade que bloquearam e a ação **Ver colaboradores**, que abre a busca de usuários filtrada pelo setor (DOC-066 a14 e b6).
4. **Dado** a retirada de setor do tipo bloqueada, **quando** o bloqueio é exibido, **então** lista as propriedades que impediram a retirada e não cita convites como impedimento.
5. **Dado** qualquer texto de bloqueio ou retirada, **quando** revisado, **então** nenhum cita convites, responsabilidades ou cargos ativos como impedimento.
6. **Dado** a confirmação da inativação de um setor com cargos na lista, **quando** ela é exibida, **então** informa quantos cargos sairão da lista do setor (decisão de Eduardo Kipper em 2026-12-07; o texto é da UX/UI).

#### Telas e estados

Frames de referência (arquivo WIREFRAME, Figma `3MlgOKlfzupVt9GX9dqxdw`); as propriedades visuais ficam no Figma e no Design System.

| Tela | Frame | Estados que se aplicam |
| --- | --- | --- |
| Bloqueio da inativação da propriedade (PROP 03.2) | [PROP 03.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9580) | preenchido (usuários e, separados, convites), erro, indisponível (503), sem permissão |
| Bloqueio da inativação do setor (SET 03.2) | [SET 03.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12862) | preenchido (por tipo de propriedade), erro, indisponível (503), sem permissão |
| Bloqueio da inativação do cargo (CARG 03.2) | [CARG 03.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15317) | preenchido, erro, indisponível (503), sem permissão |
| Bloqueio da retirada de setor do tipo (VINC 12.1) | [VINC 12.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25172) | preenchido (lista das propriedades), erro, indisponível (503), sem permissão |
| Confirmação da inativação da propriedade (PROP 03.1) | [PROP 03.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9572) | confirmação (com e sem convites a cancelar), carregamento, sucesso, erro, indisponível, sem permissão |
| Confirmação da inativação do setor (SET 03.1) | [SET 03.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12854) | confirmação (com e sem convites a cancelar, com a quantidade de cargos que saem da lista), carregamento, sucesso, erro, indisponível, sem permissão |
| Confirmação da inativação do cargo (CARG 03.1) | [CARG 03.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15309) | confirmação (com e sem convites a cancelar), carregamento, sucesso, erro, indisponível, sem permissão |
| Aviso de alcance da retirada de setor do tipo (VINC 14) | frame a identificar no Figma | confirmação (com e sem convites a cancelar), sucesso, erro |
| Retirada de cargo da lista do setor, em Vínculos → Setores | sem frame de confirmação: a Especificação de UX/UI — Vínculos não tem confirmação; o bloqueio é o VINC 12.2, ainda sem link registrado | confirmação nova a desenhar (com e sem convites a cancelar), sucesso, erro, bloqueio |

Os frames novos ou alterados entram na seção de frames que faltam desenhar de cada especificação de UX/UI, ou são desenhados no Figma com o link registrado. Os estados offline e vazio não se aplicam a essas telas, porque a operação exige conexão e a confirmação só abre com o registro carregado.

---

### Casos de borda

- Convites pendentes nas propriedades do tipo que não têm usuários ativos: o total em `details.effects.pendingInvitationsCount` da retirada de setor do tipo e de cargo do setor inclui todos os convites que seriam cancelados, inclusive os que não aparecem na lista de bloqueios.
- Propriedade, setor ou cargo desconhecido pelo Serviço de Usuários: as contagens devolvem zero, e não erro.
- Convite que expira ou é cancelado pelo remetente entre a confirmação e a conclusão: o cancelamento em lote conta só os que ainda estavam pendentes.
- Falha parcial no cancelamento em lote depois de a estrutura ser alterada: quem chama não vê estado intermediário (Premissa sobre atomicidade), e o desenho fica no `plan.md`. A falha do aviso a quem convidou depende da DEC-048 q1 (dúvida 1).
- Transferências pendentes não impedem a inativação (`RN-ORG-137`).
- Retirada de um cargo da lista do setor sem ocupantes ativos, só com convites: não bloqueia e cancela os convites.
- A mesma operação repetida depois de concluída: não cancela de novo nem notifica de novo.

## Requisitos *(obrigatório)*

### Requisitos funcionais

Estrutura Organizacional

- **FR-001**: O sistema DEVE recusar `inactivateProperty` com os usuários de vínculo ativo da propriedade (`PROPERTY_HAS_LINKED_USERS`, `RN-ORG-13`), sem tratar convites como impedimento.
- **FR-002**: O sistema DEVE recusar `inactivateSector` somente quando o setor estiver vinculado a algum tipo de propriedade (`SECTOR_HAS_LINKED_USERS`), detalhando por tipo de propriedade; usuários, convites, responsabilidades e cargos do setor NÃO DEVEM bloquear.
- **FR-003**: O sistema DEVE recusar `inactivateJobTitle` com ocupantes ativos (`JOB_TITLE_HAS_LINKED_USERS`, `RN-ORG-84`) e `deleteJobTitle` com o cargo em lista de algum setor ou com ocupantes (`JOB_TITLE_IN_USE`).
- **FR-004**: O sistema DEVE recusar `replacePropertyTypeSectors` quando o setor retirado tem usuários ativos em alguma propriedade do tipo (`SECTOR_HAS_LINKED_USERS`) e `replaceSectorJobTitles` quando o cargo retirado tem ocupantes ativos no setor (`JOB_TITLE_HAS_LINKED_USERS`, `RN-ORG-203`).
- **FR-005**: Toda recusa DEVE devolver as contagens que bloqueiam e, à parte, em `details.effects`, o que seria cancelado ou reorganizado; as contagens com valor zero DEVEM aparecer.
- **FR-006**: Toda recusa DEVE deixar o registro sem alteração, e as operações de propriedade, setor e listas de vínculo DEVEM manter o controle otimista por `If-Match` do contrato.
- **FR-007**: As operações DEVEM obter as contagens de usuários, convites e ocupantes do Serviço de Usuários; nenhum valor pode ser fixo em zero ou "sem uso". Com o Serviço de Usuários indisponível, DEVEM recusar com 503 `SERVICE_UNAVAILABLE`, sem aplicar nada.
- **FR-008**: `inactivateSector`, ao concluir, DEVE retirar todos os cargos da lista do setor, sem inativá-los nem alterá-los nos demais setores, e NÃO DEVE devolver `activeResponsibilitiesCount`. A recusa de `inactivateSector` e a consulta prévia (FR-017) DEVEM informar, à parte, quantos cargos sairiam da lista do setor.
- **FR-009**: `inactivateJobTitle` e `deleteJobTitle` DEVEM fazer cada cargo diretamente abaixo herdar o cargo superior do cargo removido, ou passar ao topo; a recusa `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` DEVE deixar de existir.

Usuários

- **FR-010**: O Serviço de Usuários DEVE devolver `pendingInvitationsCount` em cada item de `countPropertyUserLinks`, contando os usuários em `invited` ou `invitation_expired` cujo vínculo do convite está na propriedade; não conta `invitation_cancelled`, `active` nem convites em `collaboratorsCount`; propriedade sem convites ou desconhecida devolve 0.
- **FR-011**: O Serviço de Usuários DEVE contar os ocupantes ativos e os convites pendentes por cargo e por par setor e cargo, no mesmo critério de `countPropertyUserLinks` e `countSectorUserLinks`.
- **FR-012**: O Serviço de Usuários DEVE cancelar de uma vez os convites pendentes de uma propriedade, de um setor e de um cargo em um setor, devolver a quantidade cancelada e registrar em cada convite o motivo e a operação de Estrutura Organizacional de origem, para a notificação e para a auditoria.
- **FR-013**: As operações de contagem e de cancelamento em lote DEVEM ser internas, de uso exclusivo de Estrutura Organizacional, autenticadas entre serviços conforme o ADR-031, e as de contagem DEVEM ser somente leitura.
- **FR-014**: Quando uma operação de Estrutura Organizacional é concluída, o sistema DEVE cancelar os convites pendentes afetados (FR-012) e notificar, no aplicativo, quem enviou cada convite, com o motivo.
- **FR-015**: O cancelamento e a notificação NÃO DEVEM ocorrer quando a operação é recusada.

Contrato e documentação

- **FR-016**: O contrato de Usuários DEVE ganhar as operações de FR-011 e FR-012, cada uma com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`, permissão, respostas, erros e exemplos, e passar na validação OpenAPI; as seis operações do contrato de Estrutura Organizacional DEVEM citar essas operações no lugar da pendência de dependência.
- **FR-017**: O sistema DEVE oferecer ao aplicativo uma consulta prévia de impacto, só leitura, para a inativação de propriedade, setor e cargo e para a retirada de setor do tipo e de cargo da lista do setor, que devolve o que bloquearia, os convites pendentes que seriam cancelados e o que seria reorganizado (cargos inferiores que mudam de superior; cargos que sairiam da lista do setor), com as mesmas contagens da recusa (DOC-066 c5). A operação DEVE entrar no contrato de Estrutura Organizacional, no lugar da pendência de consulta prévia.

UX/UI

- **FR-018**: A UX/UI DEVE especificar, para cada ação que cancela convites (inativar propriedade, setor e cargo; retirar setor do tipo; retirar cargo da lista do setor), a confirmação com a quantidade de convites a cancelar e o aviso de que quem enviou cada um será notificado, e DEVE definir se há aviso depois da ação concluída e o texto dele.
- **FR-019**: Na recusa da inativação do setor, a pessoa DEVE ver os tipos de propriedade que bloquearam e a ação **Ver colaboradores**, que abre a busca de usuários filtrada pelo setor (DOC-066 a14 e b6); a UX/UI DEVE definir onde os tipos aparecem, na mensagem ou num detalhe (DOC-066 a11).
- **FR-020**: Os frames PROP 03.2, SET 03.2 e CARG 03.2 DEVEM ter o título "Não é possível inativar"; PROP 03.2 e CARG 03.2 DEVEM ter a ação **Ver colaboradores**; SET 03.2 NÃO DEVE citar cargos ativos como motivo; VINC 12.1 DEVE listar as propriedades que impediram a retirada e NÃO DEVE citar convites como impedimento.
- **FR-021**: As Mensagens de Estrutura Organizacional e de Vínculos DEVEM ser revistas (seções 4.4, 4.5, 5.2 e 6.2 das primeiras e 5.1 das segundas), de modo que nenhum texto de bloqueio ou retirada cite convites como impedimento, e os textos propostos em 2026-11-07 DEVEM ser validados.
- **FR-022**: O estado de cada tela da tabela "Telas e estados" DEVE estar descrito nas especificações de UX/UI, com os critérios de validação dos casos novos.

Notificação

- **FR-023**: O sistema DEVE notificar no aplicativo quem enviou cada convite cancelado, com o motivo; o canal, o serviço que envia e o texto ainda não estão decididos (ver dúvida 1).

### Entidades principais

- **Convite pendente**: usuário em `invited` ou `invitation_expired`, com o vínculo indicado no convite (propriedade, setor, cargo), o remetente e, depois de cancelado, o motivo e a operação de Estrutura Organizacional de origem.
- **Impedimento**: situação que recusa a operação: usuários com vínculo ativo, ocupantes ativos, vínculo do setor com tipo de propriedade, cargo em lista de setor.
- **Efeito**: o que a operação concluída faz sem bloquear: convites cancelados, cargos retirados da lista do setor, cargos inferiores que mudam de superior; informado à parte em `details.effects`.
- **Notificação de convite cancelado**: aviso no aplicativo ao remetente, com o motivo.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Em 100% das tentativas com um dos impedimentos da lista, a operação é recusada sem nenhuma alteração gravada, com as contagens corretas (inclusive as de valor zero).
- **SC-002**: Em 100% das operações concluídas, nenhum convite pendente do alcance da operação permanece pendente, e cada remetente recebe uma notificação por convite cancelado.
- **SC-003**: Cada cenário de aceite das histórias 1 a 3 tem ao menos um teste automatizado, e cada impedimento e cada efeito de cada uma das seis operações tem teste de contrato.
- **SC-004**: Nenhum texto de bloqueio ou de retirada nas Mensagens cita convites, responsabilidades ou cargos ativos como impedimento.
- **SC-005**: Em validação com a UX/UI, a pessoa que abre qualquer das confirmações consegue dizer, antes de confirmar, quantos convites serão cancelados e que o remetente será notificado.
- **SC-006**: Com o Serviço de Usuários indisponível, 100% das tentativas das seis operações terminam em 503, sem efeito.

## Premissas

- Os convites pendentes são os usuários em `invited` ou `invitation_expired`, como em FEAT-USER-012, `inviteUser` e `listInvitations`.
- A TASK-DOC-066, a TASK-USER-003, a TASK-USER-005, a TASK-USER-012 e a TASK-ORG-057 estão concluídas, e o contrato de Estrutura Organizacional já traz os impedimentos e `details.effects`.
- A autenticação das chamadas internas entre serviços segue o ADR-031, que cobre a pendência da TASK-DOC-086 sobre como Estrutura Organizacional se autentica no Serviço de Usuários.
- O cancelamento dos convites e a alteração da estrutura são vistos por quem chama como uma operação só, sem estado intermediário observável; o desenho (transação, ordem, compensação) é do plano.
- As telas, os fluxos e o layout são decididos pela UX/UI. Os frames PROP 03.2, SET 03.2, CARG 03.2 e VINC 12.1 foram conferidos na TASK-UX-022 em 2026-10-30; esta spec não os redesenha, só registra o que falta alterar neles.
- O destino de **Ver colaboradores** está decidido (DOC-066 a13 a a15 e b8), e a implementação dele no aplicativo fica com as specs das telas.
- Se o aviso a quem enviou o convite cancelado fica nesta spec depende da DEC-048 q1; o plano não segue às tarefas com ela em aberto.
- As telas de inativação e de retirada no aplicativo são das specs SPEC-005 (Propriedades), SPEC-006 (Setores), SPEC-007 (Cargos) e SPEC-008 (Vínculos), ainda em PR, que substituem as Tasks TASK-ORG-031, TASK-ORG-038, TASK-ORG-043, TASK-ORG-046 e TASK-ORG-047 e dependem desta entrega no backend. Se a exibição dos convites a cancelar nas confirmações fica nesta spec depende da DEC-048 q2.
- A conciliação das regras `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-62` a `RN-ORG-64`, `RN-ORG-100` e `RN-ORG-101` com a TASK-DOC-066 é da TASK-DOC-052.

## Dúvidas em aberto

As duas dúvidas são de escopo e estão com a PO na [DEC-048](https://suricatotask.lovable.app/decisoes), aberta em 2026-12-07. O planejamento pode começar: o cancelamento no backend, com o motivo e a origem gravados em cada convite (FR-012), é o mesmo com qualquer resposta.

1. [NEEDS CLARIFICATION: DEC-048 q1 — o aviso a quem enviou o convite cancelado sai desta spec e vai para a SPEC-028 (Notificações)? Recomendação: sim, como DEC-028 q3, DEC-031 q4 e DEC-033 q4. Com "sim", saem desta spec a notificação de FR-014 e da história 2, FR-023, a segunda metade de SC-002 e a entidade "Notificação de convite cancelado", e os textos de FR-018, da história 4 e de SC-005 deixam de dizer que quem enviou será notificado.]
2. [NEEDS CLARIFICATION: DEC-048 q2 — a exibição, no aplicativo, dos convites a cancelar nas confirmações fica nesta spec? Recomendação: sim. Com "sim", a história 4 passa a valer também no aplicativo, com teste de cada confirmação contra a consulta prévia (FR-017); com "não", ela continua só na especificação, nas mensagens e nos frames.]
