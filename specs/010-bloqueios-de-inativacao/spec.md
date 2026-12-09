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
- [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `inactivateProperty`, `inactivateSector`, `inactivateJobTitle`, `deleteJobTitle`, `replacePropertyTypeSectors` e `replaceSectorJobTitles`, já com a versão da TASK-DOC-066 (`AJUSTE_APROVADO`).
- [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações `cancelInvitation`, `countPropertyUserLinks` (`AJUSTE_APROVADO`, ainda sem `pendingInvitationsCount` no `users-api`) e `countSectorUserLinks` (já conta os convites pendentes, TASK-USER-012).
- [ADR-017](../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), [ADR-026](../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), [ADR-030](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) e [ADR-031 — Autenticação entre serviços e rotas internas](../../docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md).
- [Mensagens de Estrutura Organizacional](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md) e [Mensagens de Vínculos](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md), com os textos propostos em 2026-11-07 ainda por validar; [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e [Especificação de UX/UI — Vínculos](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md).

### O que já está entregue e fica fora desta spec

- A lista de impedimentos, os códigos e os `details` no contrato de Estrutura Organizacional.
- A contagem de convites pendentes por setor e propriedade em `countSectorUserLinks` (TASK-USER-012) e a consulta de vínculos e `collaboratorsCount` (TASK-USER-003).
- O envio, o reenvio, o cancelamento individual e a expiração de convites (TASK-USER-005).
- A árvore de cargos (TASK-ORG-057); a recusa `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, que ela entregou, sai do serviço nesta entrega.

## Telas e frames do Figma

Frames da página SPEC 010 — BLOQUEIOS E CANCELAMENTO DE CONVITES, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6271)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. A página desenha só os estados que esta spec acrescenta; os demais estados das mesmas telas (carregamento, sem permissão, erro genérico) estão nas páginas das specs de propriedade, setor, cargo e vínculos.

| Tela | Frames | Estados que se aplicam |
| --- | --- | --- |
| Inativar propriedade | [PROP 10.01 · Confirmação com convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6292), [PROP 10.02 · Confirmação sem convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6320), [PROP 10.03 · Bloqueio por usuários](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6344), [PROP 10.04 · Concluída com convites cancelados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6361), [PROP 10.05 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6423) | Confirmação (com e sem convites a cancelar), erro (bloqueio com "O que impede" e, à parte, os convites que seriam cancelados), sucesso, indisponível (503) |
| Inativar setor | [SET 10.01 · Confirmação com convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6442), [SET 10.02 · Confirmação sem convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6474), [SET 10.03 · Bloqueio por tipo de propriedade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6511), [SET 10.04 · Concluída com convites cancelados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6540), [SET 10.05 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6602) | Confirmação (com e sem convites a cancelar), erro (bloqueio por tipo de propriedade), sucesso, indisponível (503) |
| Inativar cargo | [CARG 10.01 · Confirmação com convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6621), [CARG 10.02 · Confirmação sem convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6653), [CARG 10.03 · Bloqueio por ocupantes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6681), [CARG 10.04 · Concluída com convites cancelados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6702), [CARG 10.05 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6764) | Confirmação (com e sem convites a cancelar), erro (bloqueio por ocupantes, com as contagens zero), sucesso, indisponível (503) |
| Vínculos: setores do tipo e cargos do setor | [VINC 10.01 · Setores do tipo, alcance com convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6783), [VINC 10.02 · Setores do tipo, alcance sem convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6811), [VINC 10.03 · Setores do tipo, retirada bloqueada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6823), [VINC 10.04 · Cargos do setor, confirmar retirada com convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6860), [VINC 10.05 · Cargos do setor, confirmar retirada sem convites](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6884), [VINC 10.06 · Cargos do setor, retirada bloqueada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6896), [VINC 10.07 · Salvo com convites cancelados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6910), [VINC 10.08 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6972) | Confirmação (com e sem convites a cancelar), erro (bloqueio com a lista das propriedades ou dos cargos), sucesso, indisponível (503) |
| Aviso a quem enviou o convite | [NOTIF 10.01 · Convite cancelado (proposta)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6977) | Preenchido (proposta, depende da dúvida 1) |

Os estados offline e vazio não se aplicam a essas telas, porque a operação exige conexão e a confirmação só abre com o registro carregado. As quantidades de convites nas confirmações dependem da dúvida 2, e o aviso NOTIF 10.01 é proposta que depende da dúvida 1.

> **Frame sem requisito:** a confirmação de inativação do cargo (CARG 10.01 e CARG 10.02) informa quantos cargos logo abaixo passam a responder ao cargo superior, o que pede a contagem dos cargos inferiores antes de confirmar; nenhum FR cobre essa informação na confirmação (o FR-009 trata só da herança, e o FR-017 só da quantidade de convites). A PO decide.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Inativar ou retirar o vínculo com os bloqueios corretos (Prioridade: P1)

Quem gerencia a estrutura organizacional inativa uma propriedade, um setor ou um cargo, ou retira um setor do tipo de propriedade ou um cargo da lista do setor. O sistema recusa a operação somente quando há o impedimento decidido para ela e, ao recusar, informa as contagens que bloqueiam e, à parte, o que seria cancelado ou reorganizado. Hoje o serviço de Estrutura Organizacional ainda não bloqueia a inativação da propriedade por convites, conta usuários, convites e responsabilidades do setor como zero e informa o cargo sempre sem uso, de modo que a regra decidida não vale na prática.

**Por que esta prioridade**: sem isso o sistema permite inativar ou retirar com pessoas vinculadas, ou bloqueia por motivos que o Tech Lead já retirou. É a regra central da entrega.

**Teste independente**: pode ser testada com o Serviço de Usuários real (ou os mocks do contrato) executando cada uma das seis operações, com e sem impedimento, e conferindo código, `details` e o registro inalterado. Entrega a regra de bloqueio correta mesmo sem o cancelamento dos convites.

**Cenários de aceite**:

1. **Dado** uma propriedade com usuários de vínculo ativo, **quando** a inativação é pedida, **então** o sistema recusa com `PROPERTY_HAS_LINKED_USERS`, informa em `details` os usuários que bloqueiam e, em `details.effects.pendingInvitationsCount`, os convites que seriam cancelados, e nada é alterado.
2. **Dado** um setor vinculado a algum tipo de propriedade, **quando** a inativação é pedida, **então** o sistema recusa com `SECTOR_HAS_LINKED_USERS`, detalhando por tipo de propriedade; usuários, convites, responsabilidades e cargos do setor não bloqueiam.
3. **Dado** um cargo com ocupantes ativos, **quando** a inativação é pedida, **então** o sistema recusa com `JOB_TITLE_HAS_LINKED_USERS`; cargos inferiores e convites não bloqueiam.
4. **Dado** um cargo que consta da lista de algum setor ou tem ocupantes, **quando** a exclusão é pedida, **então** o sistema recusa com `JOB_TITLE_IN_USE`.
5. **Dado** um tipo de propriedade cujo setor retirado tem usuários ativos em alguma propriedade do tipo, **quando** a lista de setores do tipo é substituída, **então** o sistema recusa com `SECTOR_HAS_LINKED_USERS` e identifica as propriedades que impediram.
6. **Dado** um cargo retirado da lista de um setor com ocupantes ativos do cargo nesse setor, **quando** a lista de cargos do setor é substituída, **então** o sistema recusa com `JOB_TITLE_HAS_LINKED_USERS` (`RN-ORG-203`).
7. **Dado** qualquer uma das operações sem impedimento, **quando** ela é pedida, **então** é concluída.
8. **Dado** qualquer recusa, **quando** a resposta é devolvida, **então** as contagens com valor zero aparecem.
9. **Dado** que o Serviço de Usuários não responde, **quando** qualquer das seis operações é pedida, **então** o sistema recusa com 503 `SERVICE_UNAVAILABLE` e nada é aplicado, e a tela mostra que nada foi alterado e nenhum convite foi cancelado (PROP 10.05, SET 10.05, CARG 10.05 e VINC 10.08).

---

### História de usuário 2 - Cancelar os convites pendentes afetados e avisar quem os enviou (Prioridade: P1)

Ao concluir uma inativação ou retirada sem impedimentos, os convites pendentes afetados passam à situação cancelado, com o motivo e a operação de origem registrados, e quem enviou cada convite é notificado no aplicativo, com o motivo.

**Por que esta prioridade**: sem o cancelamento, convites ficam apontando para propriedade, setor ou cargo inativo ou retirado, e quem convidou não sabe que o convite deixou de valer.

**Teste independente**: pode ser testada inativando uma propriedade sem usuários ativos e com convites pendentes, e conferindo a situação dos convites, o registro de motivo e origem e a notificação de cada remetente.

**Cenários de aceite**:

1. **Dado** uma propriedade sem usuários ativos e com convites pendentes, **quando** é inativada, **então** os convites passam a cancelado, cada remetente é notificado e a tela informa quantos convites foram cancelados (PROP 10.04).
2. **Dado** um setor ou um cargo inativado, ou um setor retirado do tipo, ou um cargo retirado da lista do setor, sem impedimentos e com convites pendentes (`invited` ou `invitation_expired`), **quando** a operação é concluída, **então** os convites afetados são cancelados e notificados, e a tela informa quantos foram cancelados (SET 10.04, CARG 10.04 e VINC 10.07).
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

1. **Dado** a confirmação de inativação de propriedade, setor ou cargo, de retirada de setor do tipo ou de retirada de cargo da lista do setor, **quando** há convites pendentes a cancelar, **então** a tela informa a quantidade, que eles serão cancelados e que quem enviou cada um será notificado no aplicativo (PROP 10.01, SET 10.01, CARG 10.01, VINC 10.01 e VINC 10.04); sem convites, essa linha não aparece (PROP 10.02, SET 10.02, CARG 10.02, VINC 10.02 e VINC 10.05).
2. **Dado** o bloqueio da inativação da propriedade, **quando** ele é exibido, **então** mostra os usuários e, separados, os convites que seriam cancelados (PROP 10.03).
3. **Dado** o bloqueio da inativação do setor, **quando** ele é exibido, **então** a pessoa vê os tipos de propriedade que bloquearam, a ação **Abrir Vínculos → Propriedades** leva a remover o setor do tipo, e **Ver colaboradores** se mantém (SET 10.03).
4. **Dado** a retirada de setor do tipo bloqueada, **quando** o bloqueio é exibido, **então** lista as propriedades que impediram a retirada e não cita convites como impedimento (VINC 10.03); a retirada de cargo da lista do setor bloqueada lista os cargos com pessoas ativas (VINC 10.06).
5. **Dado** qualquer texto de bloqueio ou retirada, **quando** revisado, **então** nenhum cita convites, responsabilidades ou cargos ativos como impedimento.

---

### Casos de borda

- Convites pendentes nas propriedades do tipo que não têm usuários ativos: o total em `details.effects.pendingInvitationsCount` da retirada de setor do tipo e de cargo do setor inclui todos os convites que seriam cancelados, inclusive os que não aparecem na lista de bloqueios.
- Propriedade, setor ou cargo desconhecido pelo Serviço de Usuários: as contagens devolvem zero, e não erro.
- Convite que expira ou é cancelado pelo remetente entre a confirmação e a conclusão: o cancelamento em lote conta só os que ainda estavam pendentes.
- Falha parcial no cancelamento em lote ou no envio da notificação depois de a estrutura ser alterada: o comportamento esperado não está decidido (ver dúvida 1 e a Premissa sobre atomicidade).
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
- **FR-008**: `inactivateSector`, ao concluir, DEVE retirar todos os cargos da lista do setor, sem inativá-los nem alterá-los nos demais setores, e NÃO DEVE devolver `activeResponsibilitiesCount`.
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
- **FR-017**: O contrato e a especificação DEVEM descrever como a tela obtém, antes da confirmação, a quantidade de convites a cancelar (ver dúvida 2).

UX/UI

- **FR-018**: Cada ação que cancela convites (inativar propriedade, setor e cargo; retirar setor do tipo; retirar cargo da lista do setor) tem a confirmação com a quantidade de convites a cancelar e o aviso de que quem enviou cada um será notificado (PROP 10.01, SET 10.01, CARG 10.01, VINC 10.01 e VINC 10.04) e, depois de concluída, o aviso com a quantidade de convites cancelados (PROP 10.04, SET 10.04, CARG 10.04 e VINC 10.07). A confirmação da retirada de cargo da lista do setor é a do VINC 10.04 e do VINC 10.05.
- **FR-019**: Na recusa da inativação do setor, o SET 10.03 mostra os tipos de propriedade que bloquearam e a ação **Abrir Vínculos → Propriedades**, que leva a remover o setor do tipo, junto com **Ver colaboradores**.
- **FR-020**: Os bloqueios PROP 10.03, SET 10.03 e CARG 10.03 têm o título "Não é possível inativar" e separam "O que impede" do que seria cancelado ou reorganizado, com as contagens zero; PROP 10.03 e CARG 10.03 têm a ação **Ver colaboradores**; SET 10.03 não cita cargos ativos como motivo; VINC 10.03 lista as propriedades que impediram a retirada e não cita convites como impedimento.
- **FR-021**: As Mensagens de Estrutura Organizacional e de Vínculos DEVEM ser revistas (seções 4.4, 4.5, 5.2 e 6.2 das primeiras e 5.1 das segundas), de modo que nenhum texto de bloqueio ou retirada cite convites como impedimento, e os textos propostos em 2026-11-07 DEVEM ser validados.
- **FR-022**: O estado de cada tela da seção "Telas e frames do Figma" DEVE estar descrito nas especificações de UX/UI, com os critérios de validação dos casos novos.

Notificação

- **FR-023**: O sistema DEVE notificar no aplicativo quem enviou cada convite cancelado, com o motivo; o canal, o serviço que envia e o texto ainda não estão decididos (ver dúvida 1); o NOTIF 10.01 é a proposta da UX/UI.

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
- As telas, os fluxos e o layout são decididos pela UX/UI. Os bloqueios conferidos na TASK-UX-022 em 2026-10-30 estão redesenhados na página da spec (PROP 10.03, SET 10.03, CARG 10.03 e VINC 10.03), já com o que esta spec pedia alterar neles.
- O destino da ação **Ver colaboradores** fica fora desta spec.
- O texto e o mecanismo da notificação não estão decididos; esta spec só exige que a notificação exista (FR-023), e o plano não segue às tarefas com a dúvida 1 em aberto.
- As Tasks de frontend TASK-ORG-031, TASK-ORG-038, TASK-ORG-043, TASK-ORG-046 e TASK-ORG-047 têm os critérios de bloqueio destravados por esta entrega e são tratadas fora desta spec.
- A conciliação das regras `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-62` a `RN-ORG-64`, `RN-ORG-100` e `RN-ORG-101` com a TASK-DOC-066 é da TASK-DOC-052.

## Dúvidas em aberto

1. [NEEDS CLARIFICATION: Qual é o mecanismo de notificação no aplicativo a quem enviou o convite cancelado — canal, serviço dono da notificação, texto e o que ocorre se o envio falhar depois de a estrutura ser alterada? Nenhum mecanismo de notificações está documentado e nenhuma Task o cria; ele bloqueia o cancelamento de convites (FR-014 e FR-023).]
2. [NEEDS CLARIFICATION: Como a tela obtém, antes da confirmação, a quantidade de convites pendentes a cancelar? Nenhuma operação que o aplicativo pode chamar devolve essa contagem (`countPropertyUserLinks` e `countSectorUserLinks` são internas); a TASK-DOC-066 deixou a consulta prévia PENDENTE no contrato, para ser desenhada depois da definição da UX (FR-017 e FR-018).]
3. [NEEDS CLARIFICATION: O 409 de `inactivateSector` e a confirmação informam quantos cargos seriam retirados da lista do setor? Pendência de decisão do Tech Lead registrada na TASK-ORG-060 (FR-008 e FR-018).]
